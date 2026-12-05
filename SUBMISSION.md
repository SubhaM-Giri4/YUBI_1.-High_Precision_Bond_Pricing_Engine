# Problem 1: High-Precision Bond Pricing Engine

**Candidate Name:** Subham Kumar Giri  
**Institution & Roll Identifier:** Vellore Institute of Technology, Vellore | 23BCB0088  
**GitHub Repository Link:** [Bond Pricing Engine](https://github.com/SubhaM-Giri4/YUBI_1.-High_Precision_Bond_Pricing_Engine)  
**Target Commit Hash:** [2bffa0409e959fa6470ba32f81fc8131ff359c4e](https://github.com/SubhaM-Giri4/YUBI_1.-High_Precision_Bond_Pricing_Engine/tree/2bffa0409e959fa6470ba32f81fc8131ff359c4e) (frozen evaluation snapshot, including the tested application, README and report)

## 1. Problem Definition

A bond promises interest payments and a final repayment. The question is: what are those future payments worth on the settlement date? The engine answers this for a bond with fixed interest and a regular payment schedule. It quotes the price per 100 of face value and shows how much each payment contributes.

## 2. Solution Approach and Use Case

Consider a five year bond that pays 6% interest in two equal payments each year. The buyer receives 3 every six months and gets 100 back at maturity. If the market requires a return of only 5.4%, those payments are worth more than 100 today. For settlement on 3 December 2026 and maturity on 3 December 2031, the engine gives a price of **102.60**. It lists all ten payments so the buyer can check the result.

## 3. User Interface Design

The API accepts bond details and returns the result as structured data. In the dashboard, the user enters the dates, coupon rate, yield and payment frequency, then selects **Calculate bond price**. The price appears first, followed by the payment schedule. An optional AI assistant explains the result in English or Hinglish. It does not set the price.

## 4. System Architecture and Technical Approach

Express passes the request to Python. The engine counts backward from maturity to find each payment date. It uses decimal arithmetic to convert future payments into their value on the settlement date. Their sum is the **dirty price**, the amount including interest already earned. Subtracting that earned interest gives the **clean price**, the quoted amount.

Three day counting rules are supported: ACT/ACT ISDA, ACT/365F and US 30/360. The engine also shows what happens if yield changes by 0.01 percentage points. A separate demand estimate uses a chosen price elasticity; it is an illustration, not observed market demand.

## 5. Invariants, Concurrency and Edge Conditions

The engine counts only payments after settlement and returns principal exactly once. On a coupon date, accrued interest is zero. If coupon rate and yield also match, the price is 100. Displayed clean price is rounded dirty price less rounded accrued interest. Eleven tests cover the original invariants, a reference bond, invalid inputs, risk measures and 160 seeded cases checked twice. HTTP checks cover single and batch pricing.

## 6. Empirical Benchmarks and Performance Metrics

On an AMD Ryzen 5 3550H, Windows build 26300, Node.js 22.14.0 and Python 3.13.1, the HTTP test priced the sample above 50 times sequentially after five warmups. Median latency was 4.19 ms, p95 was 6.01 ms and p99 was 8.66 ms. Throughput was 225.39 valuations per second over localhost with in-memory history. This measures one warm workload, not peak throughput.

## 7. Tradeoffs and Scalability Limits

Express sends requests to one persistent Python worker. Up to 128 requests can wait on the worker; batches accept at most 32 bonds. This avoids starting Python for every bond but CPU work is still serial. At ten times the workload, test a bounded worker pool with mixed maturities. Dates are unadjusted; holidays and irregular coupons are outside this model.

## 8. AI Assistance Audit Log

Claude provided review feedback on rounding, validation and throughput. OpenAI Codex helped check sample inputs and pricing calculations and documentation. An early calculation used calendar year fractions directly as coupon periods. Those periods can have different lengths, causing a bond priced on a coupon date to miss 100 even when coupon and yield match. The corrected calculation counts whole coupon periods and adjusts only for the part already elapsed. A test checks this case. The local assistant uses GPT OSS 20B through Groq for explanations only.
