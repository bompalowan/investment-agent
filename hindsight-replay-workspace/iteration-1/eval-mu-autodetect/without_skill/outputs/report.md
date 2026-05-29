# Hindsight Replay Report: MU

- **Ticker:** MU
- **Company:** Micron Technology, Inc.
- **Data source:** Yahoo Finance via `yfinance`
- **Price data through:** 2026-05-28 (freshness vs system date: 1 day(s))
- **Analysis scope:** automatically detect the strongest MU buy windows in the trailing 365 calendar days
- **Latest close in dataset:** $923.52

## Executive summary

Using daily price/volume history, quarterly statements available before each date, QQQ for relative strength, and VIX for macro stress, the model selected three useful hindsight entry moments: **2026-03-18**, **2025-08-28**, **2025-11-05**. The top-ranked setup is the strongest recent continuation signal, while the older entries have enough follow-through data to validate how the signal behaved after the fact.

| Rank | Date | Window | Score | Price | Pattern | Stage | 6M fwd return |
|---|---|---|---:|---:|---|---|---:|
| 1 | 2026-03-18 | 2026-03-17 → 2026-03-18 | 80.7 | $461.54 | Pivot retest / flat-base edge | Stage 2 uptrend | n/a |
| 2 | 2025-08-28 | 2025-08-28 → 2025-08-28 | 56.1 | $121.82 | Pivot retest / flat-base edge | Stage 2 uptrend | 238.6% |
| 3 | 2025-11-05 | 2025-11-05 → 2025-11-05 | 55.3 | $237.30 | Pivot retest / flat-base edge | Stage 2 uptrend | 214.7% |

One-line reads:
- **2026-03-18** — score **80.7/100** (Elite hindsight setup); price **$461.54**, stage **Stage 2 uptrend**, pattern **Pivot retest / flat-base edge**, 6M forward return **n/a**.
- **2025-08-28** — score **56.1/100** (Workable buy window); price **$121.82**, stage **Stage 2 uptrend**, pattern **Pivot retest / flat-base edge**, 6M forward return **238.6%**.
- **2025-11-05** — score **55.3/100** (Workable buy window); price **$237.30**, stage **Stage 2 uptrend**, pattern **Pivot retest / flat-base edge**, 6M forward return **214.7%**.

## Method used

- **SEPA / trend quality (30 pts):** 8-rule trend template using 50/150/200-day averages, 52-week range, and 12M outperformance vs QQQ.
- **Fundamentals (25 pts):** latest reported quarter and trailing up-to-4-quarter sums available before the date; emphasis on revenue growth, EPS growth, FCF, and margin direction.
- **Sentiment divergence (25 pts):** distance below 52-week high, EPS anchor, up-volume vs down-volume, and VIX regime.
- **Pattern quality (20 pts):** volatility contraction, volume dry-up, and closeness to a pivot/high within the recent base.
- **Clustering:** consecutive qualifying days were grouped into windows; the highest-scoring day in each window became the representative entry.

## Best detected entry points

## Entry 1: 2026-03-18 (window 2026-03-17 to 2026-03-18)

**Key signal:** Elite hindsight setup; composite 80.7/100, driven by SEPA 30.0/30 + fundamentals 25/25 + sentiment 16.7/25 + pattern 9/20.

**Hindsight validation:** 3M forward return n/a; 6M forward return n/a; 12M forward return n/a.

### What the market context looked like then
- MU close: **$461.54**
- 52-week range position: **614.8% above low**, **0.0% below high**
- QQQ relative strength: 3M **96.9%**, 6M **190.1%**, 12M **325.4%**
- VIX: **25.1**
- Pattern read: **Pivot retest / flat-base edge**
- Stage read: **Stage 2 uptrend**

### Company snapshot at that moment
- Company: **Micron Technology, Inc.**
- Sector / industry: **Technology / Semiconductors**
- Market cap (current yfinance field, not point-in-time): **$1.04T**
- Price vs moving averages: close **$461.54**, 50DMA **$396.75**, 150DMA **$265.62**, 200DMA **$228.18**
- Estimated pivot: **$461.54**; distance to pivot: **0.0%**

### Financial snapshot visible before that date
- Latest reported quarter-end available: **2026-02-28**
- TTM-style revenue (sum of last up to 4 reported quarters): **$58.12B** across **4 quarter(s)**
- TTM-style diluted EPS: **21.18**
- TTM free cash flow: **$10.28B**
- Latest reported revenue growth vs year-ago quarter: **196.3%**
- Latest reported EPS growth vs year-ago quarter: **756.0%**
- Gross margin: **74.4%** (change vs year-ago quarter: **37.6%**)
- Operating margin: **67.6%** (change vs year-ago quarter: **45.6%**)
- Debt / equity: **0.15**

### Composite score breakdown
- SEPA score: **30.0/30**
- Fundamental score: **25/25**
- Sentiment-divergence score: **16.7/25**
- Technical-pattern score: **9/20**
- Total: **80.7/100**

### SEPA checklist
| Rule | Result |
|---|---|
| Price > 150DMA and 200DMA | ✅ |
| 150DMA > 200DMA | ✅ |
| 200DMA rising vs 1 month ago | ✅ |
| 50DMA > 150DMA and 200DMA | ✅ |
| Price > 50DMA | ✅ |
| Price at least 30% above 52-week low | ✅ |
| Price within 25% of 52-week high | ✅ |
| 12M total return > QQQ | ✅ |

### What the crowd likely saw
the stock was already near a breakout level, so late buyers likely felt they had missed the easy part; macro nerves were elevated (VIX 25.1); yet up-day volume was already beating down-day volume, hinting institutions were accumulating.

### What a disciplined growth investor could have seen
SEPA passed 8/8 rules; TTM free cash flow was $10.28B; latest reported revenue growth was 196.3%; latest reported EPS growth was 756.0%; 6M relative strength vs QQQ was 190.1%; the base sat only 0.0% under the estimated pivot.

### Why this entry worked in hindsight
the setup already had 190.1% relative strength vs QQQ on a backward-looking 6M basis; the pattern quality was pivot retest / flat-base edge.

## Entry 2: 2025-08-28 (window 2025-08-28 to 2025-08-28)

**Key signal:** Workable buy window; composite 56.1/100, driven by SEPA 30.0/30 + fundamentals 5/25 + sentiment 7.1/25 + pattern 14/20.

**Hindsight validation:** 3M forward return 88.9%; 6M forward return 238.6%; 12M forward return n/a.

### What the market context looked like then
- MU close: **$121.82**
- 52-week range position: **88.7% above low**, **4.5% below high**
- QQQ relative strength: 3M **15.0%**, 6M **17.5%**, 12M **1.8%**
- VIX: **14.4**
- Pattern read: **Pivot retest / flat-base edge**
- Stage read: **Stage 2 uptrend**

### Company snapshot at that moment
- Company: **Micron Technology, Inc.**
- Sector / industry: **Technology / Semiconductors**
- Market cap (current yfinance field, not point-in-time): **$1.04T**
- Price vs moving averages: close **$121.82**, 50DMA **$118.06**, 150DMA **$100.19**, 200DMA **$99.82**
- Estimated pivot: **$127.60**; distance to pivot: **4.5%**

### Financial snapshot visible before that date
- Latest reported quarter-end available: **2025-05-31**
- TTM-style revenue (sum of last up to 4 reported quarters): **$17.35B** across **3 quarter(s)**
- TTM-style diluted EPS: **3.09**
- TTM free cash flow: **$1.56B**
- Latest reported revenue growth vs year-ago quarter: **n/a**
- Latest reported EPS growth vs year-ago quarter: **n/a**
- Gross margin: **37.7%** (change vs year-ago quarter: **n/a**)
- Operating margin: **23.3%** (change vs year-ago quarter: **n/a**)
- Debt / equity: **0.32**

### Composite score breakdown
- SEPA score: **30.0/30**
- Fundamental score: **5/25**
- Sentiment-divergence score: **7.1/25**
- Technical-pattern score: **14/20**
- Total: **56.1/100**

### SEPA checklist
| Rule | Result |
|---|---|
| Price > 150DMA and 200DMA | ✅ |
| 150DMA > 200DMA | ✅ |
| 200DMA rising vs 1 month ago | ✅ |
| 50DMA > 150DMA and 200DMA | ✅ |
| Price > 50DMA | ✅ |
| Price at least 30% above 52-week low | ✅ |
| Price within 25% of 52-week high | ✅ |
| 12M total return > QQQ | ✅ |

### What the crowd likely saw
the stock was already near a breakout level, so late buyers likely felt they had missed the easy part; macro stress was moderate rather than euphoric (VIX 14.4); yet up-day volume was already beating down-day volume, hinting institutions were accumulating.

### What a disciplined growth investor could have seen
SEPA passed 8/8 rules; TTM free cash flow was $1.56B; 6M relative strength vs QQQ was 17.5%; the base sat only 4.5% under the estimated pivot.

### Why this entry worked in hindsight
3M follow-through was 88.9%; 6M follow-through was 238.6%; the setup already had 17.5% relative strength vs QQQ on a backward-looking 6M basis; the pattern quality was pivot retest / flat-base edge.

## Entry 3: 2025-11-05 (window 2025-11-05 to 2025-11-05)

**Key signal:** Workable buy window; composite 55.3/100, driven by SEPA 30.0/30 + fundamentals 5/25 + sentiment 8.3/25 + pattern 12/20.

**Hindsight validation:** 3M forward return 66.3%; 6M forward return 214.7%; 12M forward return n/a.

### What the market context looked like then
- MU close: **$237.30**
- 52-week range position: **267.5% above low**, **0.0% below high**
- QQQ relative strength: 3M **102.8%**, 6M **158.7%**, 12M **110.6%**
- VIX: **18.0**
- Pattern read: **Pivot retest / flat-base edge**
- Stage read: **Stage 2 uptrend**

### Company snapshot at that moment
- Company: **Micron Technology, Inc.**
- Sector / industry: **Technology / Semiconductors**
- Market cap (current yfinance field, not point-in-time): **$1.04T**
- Price vs moving averages: close **$237.30**, 50DMA **$176.40**, 150DMA **$127.27**, 200DMA **$119.11**
- Estimated pivot: **$237.30**; distance to pivot: **0.0%**

### Financial snapshot visible before that date
- Latest reported quarter-end available: **2025-08-31**
- TTM-style revenue (sum of last up to 4 reported quarters): **$28.67B** across **4 quarter(s)**
- TTM-style diluted EPS: **5.92**
- TTM free cash flow: **$1.63B**
- Latest reported revenue growth vs year-ago quarter: **n/a**
- Latest reported EPS growth vs year-ago quarter: **n/a**
- Gross margin: **44.7%** (change vs year-ago quarter: **n/a**)
- Operating margin: **32.6%** (change vs year-ago quarter: **n/a**)
- Debt / equity: **0.28**

### Composite score breakdown
- SEPA score: **30.0/30**
- Fundamental score: **5/25**
- Sentiment-divergence score: **8.3/25**
- Technical-pattern score: **12/20**
- Total: **55.3/100**

### SEPA checklist
| Rule | Result |
|---|---|
| Price > 150DMA and 200DMA | ✅ |
| 150DMA > 200DMA | ✅ |
| 200DMA rising vs 1 month ago | ✅ |
| 50DMA > 150DMA and 200DMA | ✅ |
| Price > 50DMA | ✅ |
| Price at least 30% above 52-week low | ✅ |
| Price within 25% of 52-week high | ✅ |
| 12M total return > QQQ | ✅ |

### What the crowd likely saw
the stock was already near a breakout level, so late buyers likely felt they had missed the easy part; macro stress was moderate rather than euphoric (VIX 18.0); yet up-day volume was already beating down-day volume, hinting institutions were accumulating.

### What a disciplined growth investor could have seen
SEPA passed 8/8 rules; TTM free cash flow was $1.63B; 6M relative strength vs QQQ was 158.7%; the base sat only 0.0% under the estimated pivot.

### Why this entry worked in hindsight
3M follow-through was 66.3%; 6M follow-through was 214.7%; the setup already had 158.7% relative strength vs QQQ on a backward-looking 6M basis; the pattern quality was pivot retest / flat-base edge.

## Cross-entry analysis

| Common trait | What showed up repeatedly | Why it mattered |
|---|---|---|
| Trend quality | All three windows passed 8/8 SEPA rules | MU was already in a confirmed uptrend before the best moves accelerated. |
| Base quality | Each entry sat at or just below a recent pivot | The stock did not need a heroic reversal; it needed only a clean breakout or continuation. |
| Capital discipline | TTM free cash flow stayed positive in every selected window | That kept the growth story supported by cash generation instead of pure narrative. |
| Relative strength | MU was not lagging QQQ on a 12M basis | The stock was acting like a leader, not a speculative catch-up trade. |

## Master checklist for spotting MU-like opportunities again

1. Wait for **all 8 SEPA rules** to pass, especially a rising 200DMA and price above all major moving averages.
2. Prefer entries where MU is **inside 10% of a recent pivot** rather than far extended above it.
3. Demand **positive free cash flow** and at least stable margins from the latest visible quarter.
4. Look for **up-day volume beating down-day volume**; that was present in each selected window.
5. The best setups happened when the market was **not fully euphoric** yet; mild fear or skepticism helped.
6. For hindsight ranking, prioritize dates that combine **trend alignment + strong pattern contraction**, not just deep pullbacks.

## Important limitations

- Quarterly statement columns in yfinance are period-end dates, not filing timestamps, so this replay uses the latest quarter-end visible before each date as a **practical proxy**.
- Market cap in the company snapshot comes from the current `info` field and is **not point-in-time historical**.
- This is a hindsight study for research, not investment advice.

## Source note

- Prices, volume, company metadata, and financial statements: Yahoo Finance via `yfinance`.
- Benchmark and macro context: QQQ and ^VIX via `yfinance`.
