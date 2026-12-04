const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const {once} = require('node:events');
const path = require('node:path');
const root = path.join(__dirname, '..');
const bond = {settlement_date:'2026-12-03', maturity_date:'2031-12-03', coupon_rate:6,
  frequency:2, day_count:'ACT/ACT ISDA', yield_pct:5.4};

async function test() {
  const server = spawn(process.execPath, ['src/server/index.js'], {
    cwd:root, env:{...process.env, PORT:'0', MONGO_URI:''}, stdio:['ignore','pipe','inherit']
  });
  try {
    const [banner] = await once(server.stdout, 'data');
    const base = 'http://127.0.0.1:' + String(banner).match(/localhost:(\d+)/)[1];
    const post = (route, body) => fetch(base + route, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
    assert.equal((await post('/api/price', {...bond,frequency:true})).status,400);
    const sample = await (await post('/api/price',bond)).json();
    assert.equal(sample.clean_price,'102.60');
    const batch = await (await post('/api/price/batch',{bonds:[bond,{...bond,yield_pct:6}]})).json();
    assert.deepEqual(batch.results.map(x=>x.clean_price), ['102.60','100.00']);
    assert.equal((await post('/api/price/batch',{bonds:[]})).status,400);
    const times = [];
    for(let i=0;i<55;i++) {
      const start = performance.now();
      assert.deepEqual(await (await post('/api/price',bond)).json(),sample);
      if(i>=5) times.push(performance.now()-start);
    }
    const rate = 50000/times.reduce((a,b)=>a+b,0);
    times.sort((a,b)=>a-b);
    console.log('HTTP sample p50/p95/p99 ms:', ...[24,47,49].map(i=>times[i].toFixed(2)), 'bonds/s:',rate.toFixed(2));
  } finally {server.kill();}
}
test().catch(error=>{console.error(error);process.exitCode=1;});
