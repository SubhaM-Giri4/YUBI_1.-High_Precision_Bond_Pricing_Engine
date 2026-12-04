const express = require('express');
const { spawn } = require('node:child_process');
const { MongoClient } = require('mongodb');
const path = require('node:path');
const app = express();
app.use(express.json({ limit: '64kb' }));
const PORT = Number(process.env.PORT || 3000);
const PYTHON = process.env.PYTHON || 'python';
let collection = null;
const recent = [];

if (process.env.MONGO_URI) {
  const client = new MongoClient(process.env.MONGO_URI, { serverSelectionTimeoutMS: 1500 });
  client.connect().then(() => { collection = client.db(process.env.MONGO_DB || 'bond_lab').collection('valuations'); })
    .catch((e) => console.error('MongoDB unavailable; keeping this run in memory:', e.message));
}

function runEngine(payload) {
  return new Promise((resolve, reject) => {
    const child = spawn(PYTHON, [path.join(__dirname, '..', 'engine', 'price.py')], { stdio: ['pipe', 'pipe', 'pipe'] });
    let out = ''; let err = '';
    child.stdout.setEncoding('utf8'); child.stderr.setEncoding('utf8');
    child.stdout.on('data', (d) => out += d); child.stderr.on('data', (d) => err += d);
    child.on('error', reject);
    child.on('close', (code) => {
      if (code !== 0) return reject(new Error(err || `Python exited ${code}`));
      try { resolve(JSON.parse(out)); } catch { reject(new Error('Engine returned invalid JSON')); }
    });
    child.stdin.end(JSON.stringify(payload));
  });
}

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
app.listen(PORT, () => console.log(`API listening on http://localhost:${PORT}`));
