const assert = require('node:assert/strict');
const { once } = require('node:events');
const server = require('./index');

async function evaluate() {
  if (!server.listening) await once(server, 'listening');
  const base = 'http://127.0.0.1:' + server.address().port;
  const dashboard = await fetch(base);
  assert.equal(dashboard.status, 200);
  assert.match(await dashboard.text(), /id="root"/);
  const response = await fetch(base + '/api/price', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      settlement_date: '2026-12-03', maturity_date: '2031-12-03',
      coupon_rate: '6', yield_pct: '5.4', frequency: 2, day_count: 'ACT/ACT ISDA'
    }),
    signal: AbortSignal.timeout(15000)
  });
  assert.equal(response.status, 200);
  const result = await response.json();
  assert.equal(result.clean_price, '102.60');
  assert.equal(result.accrued_interest, '0.00');
  assert.equal(result.cash_flows.length, 10);
  console.log('Sample passed: clean price 102.60, accrued interest 0.00, 10 payments.');
}

evaluate().catch(error => {
  console.error('Sample evaluation failed:', error.message);
  process.exit(1);
});
