# Bond Pricing Engine (Problem 1)

A deterministic fixed-rate bond pricer with a MERN-style dashboard and a Python calculation core. Python `Decimal` owns every valuation number. The RAG helper retrieves convention notes for explanation only; retrieved text never changes calculations.

## Run

With Docker Compose installed, Docker running and port 3000 available, run this single command from the repository root:

```sh
docker compose up --build
```

It builds the dashboard, starts the API, and submits a sample bond to the Python engine. Wait for **Sample passed: clean price 102.60, accrued interest 0.00, 10 payments.** Then open http://localhost:3000. No database, API key or host Python installation is needed for pricing. The first build needs network access to download the pinned images and packages.

The Dockerfile pins Node 22.14.0 and Python 3.13.1 by image digest. Keep the npm lockfile in version control and use `npm ci` in builds. Python pricing uses only the standard library. After updating a dependency, test from a clean checkout and time the command from launch until the sample passes; the evaluation target is under 180 seconds including the build.

## Explain the flow

1. React sends the term sheet, settlement date and yield to Express.
2. Express validates the request and invokes the Python engine with JSON.
3. Python builds a backward coupon schedule, applies the selected day-count convention, discounts each cash flow with decimal arithmetic, and separates dirty, accrued and clean price.
4. Python computes +/-1 bp sensitivity and the explicitly assumed constant-elasticity demand curve.
5. A local retrieval helper returns relevant convention excerpts as evidence. It does not take part in pricing.
6. Express returns and optionally persists the result; the dashboard displays price, cash flows, sensitivity and demand.

## Model assumptions and limits

Face value is 100. Supported coupon frequencies are annual, semiannual, quarterly and monthly. Supported conventions are ACT/ACT ISDA, ACT/365F and 30/360 US. Dates are unadjusted calendar dates; business-day calendars, holidays, floating rates, amortization, calls, odd stubs and tax treatment are outside this demo. Yield is a nominal annual yield compounded at coupon frequency. Demand is illustrative: Q(P)=Q0*(P/P0)^(-elasticity), with user-supplied Q0, P0 and elasticity; it is not a trading recommendation.

## Verification

Single pricing: POST a term sheet to `/api/price`. For batch pricing, POST `{"bonds":[...]}` to `/api/price/batch` (1 to 32 term sheets). Results follow input order. A bad item fails the batch; batch requests do not write valuation history.

Each result includes modified duration and convexity, computed from the discounted cash flows and expressed against a change in annual yield as a decimal. Supply optional `target_clean_price` to solve for a nominal annual yield in percent. Supported scenario bounds are 0 to 100% coupon, −10 to 100% yield and at most 100 years to maturity. Displayed clean price is reconciled to the cent; risk measures use unrounded values.

Run `node tests/api.cjs` after installing dependencies for HTTP regression checks and the warm sequential benchmark. The report records the measured environment.

`python -m unittest discover -s tests -v` runs the invariant and edge-case suite. Sample inputs are included in the dashboard. Benchmarks must be measured on the evaluator's machine; no performance figures are claimed here.

