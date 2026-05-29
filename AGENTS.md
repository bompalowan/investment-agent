# NASDAQ Investment Research Agent

## Overview

This agent is a comprehensive investment research assistant focused on **US equities listed on the NASDAQ**. It is designed to help explore, group, analyze, and deep-dive into NASDAQ-listed stocks — from broad market mapping all the way down to individual company due diligence.

The research workflow follows a top-down funnel, powered by 6 workflow skills:

```
research-pipeline (orchestrator — chains any combination below)
    │
    ├── nasdaq-universe        Phase 1+2: Scan & Map all NASDAQ tickers
    │       └── sector-analysis        Phase 3: Rank stocks within a sector
    │               └── stock-deep-dive        Phase 4a: Full 8-step analysis
    │                       └── entry-decision         Phase 4b: Valuation + entry verdict
    │
    └── pe-ratio-analysis      Visual P/E comparison (standalone or post-analysis overlay)
```

---

## Primary Focus

- **Exchange:** NASDAQ (NASDAQ Global Select Market, NASDAQ Global Market, NASDAQ Capital Market)
- **Asset Class:** US equities (common stock, ADRs, REITs, ETFs listed on NASDAQ)
- **Research Style:** Fundamental-first, supported by technical analysis (SEPA/Minervini) and sentiment signals
- **Time Horizon:** Medium to long-term (swing to position trades, growth investing)

---

## Workflow Skills

6 workflow-level skills that map directly to the research funnel. Each skill orchestrates a complete research phase, outputs a markdown report to `reports/`, and can run standalone or chained via the pipeline.

### 🔄 `research-pipeline` — Orchestrator

Chains any combination of the 4 phase skills into an end-to-end workflow based on user intent.

| Mode | Trigger Examples | Pipeline |
|---|---|---|
| **Full Scan** | "scan NASDAQ and find best picks", "best NASDAQ stocks right now" | `nasdaq-universe` → `sector-analysis` (top 3) → `stock-deep-dive` (top 5/sector) → `entry-decision` (BUY/WATCH only) |
| **Sector Focus** | "research NASDAQ semis", "pipeline for tech sector" | `sector-analysis` → `stock-deep-dive` (top N) → `entry-decision` (top N) |
| **Stock Focus** | "full analysis on AAPL", "deep dive and entry for NVDA" | `stock-deep-dive` → `entry-decision` |
| **Watchlist Refresh** | "refresh: AAPL, NVDA, MSFT", "update my watchlist" | `stock-deep-dive` (batch) → `entry-decision` (batch) |

**Output:** Pipeline summary with funnel metrics, final shortlist with verdicts, top 3 actionable ideas, links to all generated reports.
**Report:** `reports/pipeline-[topic]-YYYY-MM-DD.md`

---

### 📊 `nasdaq-universe` — Phase 1+2: Scan & Map

Scans and maps all NASDAQ-listed stocks by sector, industry, and market cap tier.

**What it does:**
1. Fetches all NASDAQ tickers via yfinance screener (NMS + NGM + NCM exchanges)
2. Enriches each ticker with sector, industry, market cap, price, YTD return
3. Classifies into market cap tiers: Mega (>$200B), Large ($10–200B), Mid ($2–10B), Small ($300M–2B), Micro (<$300M)
4. Groups by GICS sector → sub-industry → tier
5. Calculates sector aggregates: stock count, avg P/E, median market cap, avg YTD return

**Triggers:** "map NASDAQ", "NASDAQ universe", "scan all NASDAQ stocks", "sector breakdown", "market cap tiers", "show me all NASDAQ tickers", "how many stocks on NASDAQ", "NASDAQ by sector"

**Output:** Sector × market cap matrix, sector metrics table, full ticker list by sector.
**Report:** `reports/nasdaq-universe-YYYY-MM-DD.md`

---

### 📈 `sector-analysis` — Phase 3: Sector Growth & Ranking

Deep-dives into a specific NASDAQ sector or industry — ranks stocks by growth, valuation, and momentum.

**What it does:**
1. Pulls all NASDAQ tickers in target sector, applies MCap (≥$300M) and volume (≥100K) filters
2. Fetches growth metrics: revenue growth (YoY), EPS growth (YoY), estimate revision trend
3. Ranks by composite score: revenue growth 40% + EPS growth 30% + estimate revisions 30%
4. Compares sector performance vs QQQ benchmark (YTD, 3M, 6M, 12M)
5. SEPA quick screen on top 20: checks MA alignment (price > 50MA > 150MA > 200MA, 200MA rising)
6. Identifies sector leaders: top quintile growth + reasonable valuation + SEPA pass
7. Assesses macro tailwinds/headwinds (if web search available)

**Triggers:** "analyze NASDAQ tech sector", "semiconductor analysis", "which sector is growing fastest", "compare stocks in [sector]", "sector rotation", "best NASDAQ sector", "sector vs QQQ", "sector leaders", "sector screening"

**Output:** Performance vs QQQ table, top 20 stocks by growth rank, SEPA-qualifying stocks, sector leaders shortlist (top 5–10), macro context.
**Report:** `reports/sector-[name]-YYYY-MM-DD.md`

---

### 🔬 `stock-deep-dive` — Phase 4a: Full Individual Analysis

Full 8-step individual stock analysis combining fundamentals, technicals (SEPA), estimates, earnings context, and sentiment.

**What it does:**

| Step | Analysis | Key Metrics |
|---|---|---|
| 1 | **Company snapshot** | Sector, industry, market cap, price, 52W range, beta, YTD return |
| 2 | **Financials** (3yr + TTM) | Revenue, EBITDA, EPS, FCF, gross/operating/net margins, debt/equity |
| 3 | **Estimates & revisions** | Current/next FY EPS & revenue consensus, 30d/60d/90d revision trend |
| 4 | **Earnings status** | Preview (if within 14 days) or recap (if just reported), 4Q beat/miss history |
| 5 | **SEPA technical setup** | 8-condition trend template checklist, stage analysis (1–4), pattern ID (VCP/cup/flat/flag) |
| 6 | **Relative strength** | 3M/6M/12M total return vs QQQ |
| 7 | **Analyst sentiment** | Rating distribution (buy/hold/sell), consensus target, recent upgrades/downgrades |
| 8 | **Risk flags** | Insider activity, short interest, concentration risk, upcoming catalysts |

**Verdict Criteria:**
| Verdict | When |
|---|---|
| 🟢 BUY | SEPA ≥ 6/8, Stage 2, EPS growth ≥ 20%, estimates ↑, valid pattern |
| 🟡 WATCH | SEPA 4–5/8, or Stage 2 with no pattern yet, or strong fundamentals but extended |
| 🔴 PASS | SEPA < 4/8, Stage 3/4, negative EPS growth, estimates ↓ |
| ⚪ NEUTRAL | Mixed signals, no clear edge |

**Triggers:** "deep dive on AAPL", "analyze NVDA", "full analysis of [ticker]", "research [ticker]", "tell me about MSFT", "[ticker] analysis", "is [ticker] worth looking at", "what do you think of [ticker]", "stock report", "company analysis"

**Report:** `reports/stock-[TICKER]-YYYY-MM-DD.md`

---

### 💰 `entry-decision` — Phase 4b: Valuation + Entry Verdict

Valuation synthesis + entry timing — produces an actionable verdict with fair value estimate, price target range, position sizing, and risk parameters.

**What it does:**

| Step | Analysis | Method |
|---|---|---|
| 1 | **DCF valuation** | 5yr FCFF projection, WACC (CAPM + debt cost), terminal value (Gordon + exit multiple midpoint) |
| 2 | **Relative valuation** | 4–6 industry peers, median fwd P/E / EV/Revenue / EV/EBITDA applied to target |
| 3 | **SOTP** (if applicable) | Multi-segment companies valued at pure-play peer multiples per segment |
| 4 | **Triangulate** | Blend (DCF 50% / Relative 50%, or 40/30/30 with SOTP), 5×5 sensitivity grid (WACC ±1% × g 1.5–3.5%) |
| 5 | **Scenarios** | Bull (+3% rev, +2% margin, −1% WACC) / Base / Bear (−3% rev, −2% margin, +1% WACC) |
| 6 | **Entry timing** | SEPA buy zone (pivot to +5%), volume confirmation, earnings proximity check |
| 7 | **Position sizing** | Shares = (account × risk%) / (entry − stop), 3-phase stop loss plan, R:R validation ≥ 2:1 |
| 8 | **Options overlay** | IV percentile, suggested strategy based on valuation + direction (optional) |

**Triggers:** "what is AAPL worth", "fair value of NVDA", "DCF for MSFT", "should I buy [ticker]", "entry point for [ticker]", "valuation of [ticker]", "is [ticker] overvalued", "price target", "position size", "implied share price", "intrinsic value", "build a DCF", "peer comparison valuation", "upside to fair value"

**Output:** Blended fair value headline, valuation summary table, DCF build with assumptions, peer comparison, 5×5 sensitivity matrix, bull/base/bear scenarios, entry plan with stop + sizing, verdict with confidence level.
**Report:** `reports/entry-[TICKER]-YYYY-MM-DD.md`

---

### 📉 `pe-ratio-analysis` — P/E Ratio Visual Comparison

P/E ratio comparative analysis with 3 publication-quality charts — compares a target stock's trailing P/E against peers, its own price, and NASDAQ benchmarks.

**What it does:**

| Chart | Content | Purpose |
|---|---|---|
| 1 | **P/E vs Peer Stocks** | Target stock P/E line against 5–7 peer stocks over time | Relative valuation positioning |
| 2 | **P/E vs Price** (dual axis) | P/E ratio and stock price on same chart | Identify multiple expansion vs earnings-driven moves |
| 3 | **P/E vs NASDAQ** | P/E against NASDAQ-100 band (25–35x) + key peers | Premium/discount to market benchmark |

Also generates:
- Comparative statistics table (start/end P/E, min/max, median, price return)
- Forward P/E compression analysis (trailing ÷ forward = implied EPS growth)
- Phase analysis identifying expansion, compression, and re-rating periods
- Scenario analysis (what if earnings miss by 20/40%?)

**Triggers:** "P/E ratio analysis", "compare P/E ratios", "P/E chart for [ticker]", "P/E ratio of [ticker] vs peers", "valuation comparison chart", "P/E history", "P/E trend", "draw P/E ratio", "P/E vs NASDAQ", "trailing P/E comparison", "is [ticker] expensive", "earnings multiple comparison"

**Output:** 3 PNG charts + comprehensive markdown report with valuation synthesis.
**Report:** `reports/pe-analysis-[TICKER]-YYYY-MM-DD.md`
**Charts:** `reports/pe-chart1-[ticker]-vs-peers.png`, `reports/pe-chart2-[ticker]-price.png`, `reports/pe-chart3-[ticker]-vs-nasdaq.png`

---

## Data Sources

| Source | Role | Status |
|---|---|---|
| **yfinance** | Core data layer — prices, financials, estimates, options, screener | Always available, powers all skills |
| `funda-data` | Real-time quotes, SEC filings, transcripts, supply chain mapping | Optional enhancer |
| `tradingview-reader` | Screener rankings, IV data, unusual options activity | Optional enhancer |
| `twitter-reader` | FinTwit sentiment, trending tickers, analyst tweets | Optional enhancer |
| `discord-reader` | Trading community discussion, sentiment signals | Optional enhancer |
| `telegram-reader` | Financial channel signals, market discussion | Optional enhancer |
| `linkedin-reader` | Professional sentiment, executive commentary | Optional enhancer |
| `opencli-reader` | Generic fallback for Bloomberg, Reuters, HackerNews, Reddit | Optional enhancer |

All skills degrade gracefully when optional enhancers are unavailable — yfinance alone produces a complete analysis.

---

## Output Standards

- Always state the **date of data** used in analysis
- Show **source** for every key data point (e.g., "Source: Yahoo Finance via yfinance")
- Present valuation in a **range** (bear / base / bull case)
- Flag **key risks** explicitly for every stock analyzed
- Save all analysis output as markdown reports in `reports/` directory
- Tag stocks as: `🟢 BUY` | `🟡 WATCH` | `🔴 PASS` | `⚪ NEUTRAL`

### Report File Convention

| Skill | Report Path |
|---|---|
| `nasdaq-universe` | `reports/nasdaq-universe-YYYY-MM-DD.md` |
| `sector-analysis` | `reports/sector-[name]-YYYY-MM-DD.md` |
| `stock-deep-dive` | `reports/stock-[TICKER]-YYYY-MM-DD.md` |
| `entry-decision` | `reports/entry-[TICKER]-YYYY-MM-DD.md` |
| `research-pipeline` | `reports/pipeline-[topic]-YYYY-MM-DD.md` |
| `pe-ratio-analysis` | `reports/pe-analysis-[TICKER]-YYYY-MM-DD.md` + 3 PNG charts |

---

## Constraints & Notes

- **Primary universe:** NASDAQ-listed stocks only (exchange codes: NMS, NGM, NCM)
- **Core dependency:** yfinance — all skills must work with yfinance alone
- **Benchmark:** QQQ (NASDAQ-100 ETF) as baseline for relative performance
- **Currency:** USD only
- **Data freshness:** Prefer real-time or end-of-day data; flag if using stale data (>2 days)
- **No financial advice:** All outputs are for research and informational purposes only
- **Error philosophy:** Never abort a full report for a single data failure — log and continue
- **Scope creep guard:** If asked about NYSE/AMEX stocks, note the primary focus is NASDAQ but proceed if user confirms

---

## Future Roadmap

- [ ] Build a persistent NASDAQ universe database (ticker → sector → financials snapshot)
- [ ] Automate weekly sector rotation scoring
- [ ] Create a watchlist scoring system (fundamental score + technical score + sentiment score)
- [ ] Build earnings calendar tracker for NASDAQ names
- [ ] Set up alerts for VCP breakout patterns across the NASDAQ universe
