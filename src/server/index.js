const express = require('express');
const { spawn } = require('node:child_process');
const { MongoClient } = require('mongodb');
const path = require('node:path');
const app = express();
try { process.loadEnvFile(path.join(__dirname, '..', '..', '.env')); }
catch (e) { if (e.code !== 'ENOENT') throw e; }
app.use(express.json({ limit: '64kb' }));
app.post('/api/chat', async (req, res) => {
  const {messages, valuation} = req.body || {};
  if (!Array.isArray(messages) || !messages.length || messages.length > 7 ||
      messages.some(m => !m || !['user','assistant'].includes(m.role) || typeof m.content !== 'string' || m.content.length > 8000))
    return res.status(400).json({error:'Invalid conversation.'});
  if (!process.env.GROQ_API_KEY) return res.status(503).json({error:'Set GROQ_API_KEY on the server to enable chat.'});
  try {
    const response = await fetch('https://api.groq.com/openai/v1/chat/completions', {
      method:'POST', signal:AbortSignal.timeout(25000),
      headers:{Authorization:'Bearer '+process.env.GROQ_API_KEY,'Content-Type':'application/json'},
      body:JSON.stringify({model:process.env.GROQ_MODEL || 'openai/gpt-oss-20b', max_completion_tokens:1500,
        messages:[{role:'system',content:'Explain fixed-rate bonds briefly in the language used by the user. Use supplied engine numbers; do not invent prices. No trade recommendations.'},
          {role:'user',content:'Current valuation data: '+JSON.stringify(valuation ?? null)},...messages.map(({role,content})=>({role,content}))]})
    });
    if (!response.ok) throw new Error();
    const reply = (await response.json()).choices?.[0]?.message?.content;
    if (!reply) throw new Error();
    res.json({reply});
  } catch { res.status(502).json({error:'Groq could not reply. Check the server key, model or quota and try again.'}); }
});
const PORT = Number(process.env.PORT || 3000);
const PYTHON = process.env.PYTHON || 'python';
let collection = null;
const recent = [];

if (process.env.MONGO_URI) {
  const client = new MongoClient(process.env.MONGO_URI, { serverSelectionTimeoutMS: 1500 });
  client.connect().then(() => { collection = client.db(process.env.MONGO_DB || 'bond_lab').collection('valuations'); })
    .catch((e) => console.error('MongoDB unavailable; keeping this run in memory:', e.message));
}

let activeWorker;
function runEngine(payload) {
  if (!activeWorker) {
    const child = spawn(PYTHON, [path.join(__dirname, '..', 'engine', 'price.py'), '--worker'], {stdio:['pipe','pipe','inherit']});
    const worker = {child, pending:[]};
    activeWorker = worker;
    function fail() {
      if (activeWorker === worker) activeWorker = undefined;
      for (const request of worker.pending.splice(0)) request.reject(new Error('Pricing worker unavailable'));
      child.kill();
    }
    child.on('error', fail);
    child.on('close', fail);
    child.stdin.on('error', fail);
    require('node:readline').createInterface({input:child.stdout}).on('line', line => {
      let reply;
      try { reply = JSON.parse(line); } catch { fail(); return; }
      const request = worker.pending.shift();
      if (!request) return;
      if (reply.error) request.reject(new Error(reply.error));
      else request.resolve(reply.value);
    });
  }
  const worker = activeWorker;
  if (worker.pending.length >= 128) return Promise.reject(new Error('Pricing queue full'));
  return new Promise((resolve,reject) => {
    worker.pending.push({resolve,reject});
    worker.child.stdin.write(JSON.stringify(payload) + '\n');
  });
}

app.post('/api/price/batch', async (req,res) => {
  const bonds = req.body?.bonds;
  if (!Array.isArray(bonds) || !bonds.length || bonds.length > 32)
    return res.status(400).json({error:'Supply 1 to 32 bonds'});
  try {
    const results = [];
    for (const bond of bonds) results.push(await runEngine(bond));
    res.json({results});
  } catch (e) { res.status(e.message === 'Pricing queue full' ? 503 : 400).json({error:e.message}); }
});

app.get('/api/health', (_req, res) => res.json({ ok: true, persistence: collection ? 'mongo' : 'memory' }));
app.post('/api/price', async (req, res) => {
  try {
    const result = await runEngine(req.body || {});
    const record = { createdAt: new Date(), input: req.body, result };
    if (collection) await collection.insertOne(record);
    recent.unshift(record); recent.length = Math.min(recent.length, 100);
    res.json(result);
  } catch (e) { res.status(400).json({ error: e.message }); }
});
app.get('/api/history', async (_req, res) => {
  try {
    const items = collection ? await collection.find({}, { projection: { input: 1, createdAt: 1, 'result.clean_price': 1, 'result.dirty_price': 1 } }).sort({ createdAt: -1 }).limit(25).toArray() : recent;
    res.json(items.map(x => ({ createdAt: x.createdAt, input: x.input, clean_price: x.result?.clean_price, dirty_price: x.result?.dirty_price })));
  } catch (e) { res.status(500).json({ error: e.message }); }
});
app.use(express.static(path.join(__dirname, '..', '..', 'dist')));
const server = app.listen(PORT, () => console.log(`API listening on http://localhost:${server.address().port}`));
server.on('close', () => activeWorker?.child.kill());
module.exports = server;
