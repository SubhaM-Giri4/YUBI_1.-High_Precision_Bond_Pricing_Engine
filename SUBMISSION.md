# Problem 1: High-Precision Bond Pricing Engine

**Candidate Name:** Subham Kumar Giri  
**Institution & Roll Identifier:** Vellore Institute of Technology, Vellore | 23BCB0088  
**GitHub Repository Link:** [Bond Pricing Engine](https://github.com/SubhaM-Giri4/YUBI_1.-High_Precision_Bond_Pricing_Engine)  
**Target Commit Hash:** [14fcd27533d2761bf11ec9f3912df9dac039479d](https://github.com/SubhaM-Giri4/YUBI_1.-High_Precision_Bond_Pricing_Engine/commit/14fcd27533d2761bf11ec9f3912df9dac039479d) (tested application source; the following commit adds only this report)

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

The engine counts only payments after settlement and returns principal exactly once. On a coupon date, accrued interest is zero. If coupon rate and yield also match, the price is 100. Seven automated tests passed, covering these checks, the effect of rising yield, leap years, February month end and rejection of settlement at maturity. Each request uses its own Python process, so calculations do not share working data.

## 6. Empirical Benchmarks and Performance Metrics

On an AMD Ryzen 5 3550H running Windows build 26300, Node.js 22.14.0 and Python 3.13.1, the sample above was priced five times to warm up, then 50 times in sequence. Every run returned 102.60. Median time was **182 ms**; the 95th and 99th percentiles were **210 ms** and **214 ms**. Throughput was **5.88 valuations per second**. Times include starting Python for each request but exclude HTTP, browser and database work.

## 7. Tradeoffs and Scalability Limits

A fresh Python process keeps each calculation independent but adds startup time. At ten times the workload, the first change to test would be reusing a small pool of Python workers and limiting the number of waiting requests. The current engine does not adjust payment dates for holidays or support irregular coupons.

## 8. AI Assistance Audit Log

OpenAI Codex helped check sample inputs and pricing calculations and documentation. An early calculation used calendar year fractions directly as coupon periods. Those periods can have different lengths, causing a bond priced on a coupon date to miss 100 even when coupon and yield match. The corrected calculation counts whole coupon periods and adjusts only for the part already elapsed. A test checks this case. The local assistant uses GPT OSS 20B through Groq for explanations only.
