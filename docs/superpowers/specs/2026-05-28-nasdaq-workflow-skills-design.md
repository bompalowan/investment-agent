# NASDAQ Workflow Skills — Design Spec

**Date:** 2026-05-28
**Status:** Approved
**Scope:** 5 new workflow-level skills for NASDAQ investment research

---

## Overview

Replace the existing 24 individual finance skills with 5 purpose-built workflow skills that map directly to the AGENTS.md research funnel:

```
research-pipeline (orchestrator)
    ├── nasdaq-universe    → Phase 1+2: Scan & Map
    ├── sector-analysis    → Phase 3: Sector Growth
    ├── stock-deep-dive    → Phase 4: Individual Analysis
    └── entry-decision     → Phase 4b: Valuation Verdict
```

**Core data source:** yfinance (always available)
**Optional enhancers:** funda-data, tradingview-reader, social readers (twitter/discord/telegram/linkedin/opencli)
**Output format:** Markdown reports saved to `reports/` directory
**Verdict tags:** 🟢 BUY | 🟡 WATCH | 🔴 PASS | ⚪ NEUTRAL

---

## Dropped Skills (Not Aligned with NASDAQ Equity Workflow)

| Skill | Reason |
|---|---|
| `hormuz-strait` | Geopolitical niche, not core equity research |
| `startup-analysis` | Private companies, not NASDAQ-listed equities |
| `saas-valuation-compression` | VC funding round analysis, not public markets |
| `yc-reader` | Startup ecosystem, not equity research |
| `skill-creator` | Meta/utility, not research |

---

## Absorption Map

Shows where each original skill's functionality lives in the new workflow:

| Original Skill | Absorbed Into | Role |
|---|---|---|
| `yfinance-data` | All skills | Core data layer |
| `company-valuation` | `entry-decision` | DCF + comps + SOTP |
| `earnings-preview` | `stock-deep-dive` | Step 4 (earnings status) |
| `earnings-recap` | `stock-deep-dive` | Step 4 (earnings status) |
| `estimate-analysis` | `stock-deep-dive` | Step 3 (estimates & revisions) |
| `sepa-strategy` | `stock-deep-dive` + `entry-decision` | Steps 5-6 (technicals) + Step 5 (entry timing) |
| `finance-sentiment` | `stock-deep-dive` | Step 7 (sentiment) |
| `stock-correlation` | `sector-analysis` | Peer co-movement analysis |
| `stock-liquidity` | `sector-analysis` + `stock-deep-dive` | Tradability filter |
| `options-payoff` | `entry-decision` | Step 7 (options overlay) |
| `etf-premium` | `entry-decision` | Optional ETF context |
| `twitter-reader` | `stock-deep-dive` | Optional social enhancer |
| `discord-reader` | `stock-deep-dive` | Optional social enhancer |
| `telegram-reader` | `stock-deep-dive` | Optional social enhancer |
| `linkedin-reader` | `stock-deep-dive` | Optional social enhancer |
| `opencli-reader` | `stock-deep-dive` | Optional social enhancer |
| `funda-data` | All skills | Optional data source |
| `tradingview-reader` | `stock-deep-dive` + `entry-decision` | Optional market data |
| `generative-ui` | Not used | Output is markdown files |

---

## Skill 1: `nasdaq-universe`

### Metadata

```yaml
name: nasdaq-universe
description: >
  Scan and map the full NASDAQ stock universe by sector, industry, and market cap tier.
  Use this skill whenever the user asks to map NASDAQ, scan all NASDAQ stocks, see sector
  breakdowns, market cap distributions, or explore the NASDAQ universe.
  Triggers: "map NASDAQ", "NASDAQ universe", "scan all NASDAQ stocks", "sector breakdown",
  "market cap tiers", "which sectors are on NASDAQ", "show me all NASDAQ tickers",
  "NASDAQ market map", "how many stocks on NASDAQ".
```

### Steps

| Step | Action | Data Source |
|---|---|---|
| 1 | Ensure yfinance installed | pip check |
| 2 | Fetch all NASDAQ tickers via `yf.Screener` + `yf.EquityQuery` with exchange filter | yfinance |
| 3 | For each ticker: pull sector, industry, market cap, current price, YTD return | `ticker.info` / `ticker.fast_info` |
| 4 | Classify market cap tiers: Mega (>$200B), Large ($10–200B), Mid ($2–10B), Small ($300M–2B), Micro (<$300M) | Computed |
| 5 | Group by GICS sector → sub-industry → tier | Computed |
| 6 | Calculate sector aggregates: stock count, avg P/E, median market cap, avg YTD return | Computed |
| 7 | Save to `reports/nasdaq-universe-YYYY-MM-DD.md` | File output |

### Output Structure

```markdown
# NASDAQ Universe Map — YYYY-MM-DD

## Summary
- Total tickers scanned: X
- Data date: YYYY-MM-DD (source: Yahoo Finance)

## Sector × Market Cap Matrix
| Sector | Mega | Large | Mid | Small | Micro | Total |
|---|---|---|---|---|---|---|

## Sector Metrics
| Sector | Count | Avg P/E | Median MCap | Avg YTD % |
|---|---|---|---|---|

## Full Ticker List by Sector
### Technology
| Ticker | Company | Industry | MCap Tier | Price | YTD % |
...
```

### Error Handling

- If screener returns partial results, note the count and flag as incomplete
- If individual ticker `info` fails, skip and log
- Rate limiting: batch requests, add 0.5s delays between batches of 50

### Optional Enhancements

- `funda-data`: Real-time quotes for price accuracy
- `tradingview-reader`: Screener rankings overlay

---

## Skill 2: `sector-analysis`

### Metadata

```yaml
name: sector-analysis
description: >
  Deep-dive into a specific NASDAQ sector or industry — rank stocks by growth, valuation,
  and momentum. Identifies sector leaders and emerging breakout candidates.
  Use this skill for sector rotation analysis, comparing stocks within an industry,
  finding the best-performing NASDAQ sector, or screening for growth within a sector.
  Triggers: "analyze NASDAQ tech sector", "semiconductor analysis", "which sector is
  growing fastest", "compare stocks in [sector]", "sector rotation", "best NASDAQ sector",
  "rank [industry] stocks", "sector growth analysis", "sector vs QQQ".
```

### Input

- **Required:** Sector or industry name (e.g., "Technology", "Semiconductors")
- **Optional:** Market cap filter, minimum liquidity threshold
- **Accepts:** Output from `nasdaq-universe` (pre-filtered ticker list)

### Steps

| Step | Action | Data Source |
|---|---|---|
| 1 | Pull all NASDAQ tickers in target sector via screener | yfinance |
| 2 | For each ticker: fetch revenue growth (YoY), EPS growth (YoY), forward P/E, EV/EBITDA, P/S, gross margin | `ticker.info` + `ticker.income_stmt` |
| 3 | Calculate sector benchmarks: median revenue growth, median P/E, median EV/EBITDA, avg gross margin | Computed |
| 4 | Rank stocks by composite score: (a) revenue growth 40%, (b) EPS growth 30%, (c) estimate revision trend 30% | Computed |
| 5 | Compare sector performance vs QQQ (YTD, 3M, 6M, 12M) | `yf.download([sector_etf, "QQQ"])` |
| 6 | Identify sector leaders: top quintile on composite growth + reasonable valuation (P/E < 2× sector median) | Computed |
| 7 | SEPA quick screen: flag stocks where price > 50MA > 150MA > 200MA and 200MA rising | `ticker.history()` + MA calc |
| 8 | Macro context: tailwinds/headwinds for the sector | Web search (optional) |
| 9 | Save to `reports/sector-[name]-YYYY-MM-DD.md` | File output |

### Output Structure

```markdown
# Sector Analysis: [Sector Name] — YYYY-MM-DD

## Sector Overview
- Stocks analyzed: X
- Median market cap: $X
- Data date: YYYY-MM-DD (source: Yahoo Finance)

## Performance vs QQQ
| Period | Sector | QQQ | Relative |
|---|---|---|---|
| YTD | +X% | +Y% | +/-Z% |
...

## Valuation Summary
| Metric | Sector Median | QQQ | vs QQQ |
|---|---|---|---|

## Top 20 Stocks by Growth Rank
| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | EV/EBITDA | Score |
|---|---|---|---|---|---|---|---|

## SEPA-Qualifying Stocks
| Ticker | Price | 50MA | 150MA | 200MA | Stage | Pattern |
|---|---|---|---|---|---|---|

## Sector Leaders Shortlist
Top 5–10 names with brief thesis for each.

## Macro Context
- Tailwinds: ...
- Headwinds: ...
```

### Error Handling

- If fewer than 10 stocks in sector, note small sample size
- If any ticker financial data is sparse, exclude from ranking and note
- For sector ETF comparison, use the closest sector ETF (e.g., XLK for Tech, SMH for Semis)

### Optional Enhancements

- `stock-correlation`: Co-movement clusters within sector
- `stock-liquidity`: Filter out illiquid names (avg volume < 100K)
- `funda-data`: Earnings calendar overlay for upcoming catalysts

---

## Skill 3: `stock-deep-dive`

### Metadata

```yaml
name: stock-deep-dive
description: >
  Full 8-step individual stock analysis combining fundamentals, technicals, estimates,
  sentiment, and earnings context. Produces a comprehensive research report with a
  verdict (BUY/WATCH/PASS/NEUTRAL).
  Use this skill for any request to analyze, research, or deep-dive into a specific
  NASDAQ-listed stock.
  Triggers: "deep dive on AAPL", "analyze NVDA", "full analysis of [ticker]",
  "research [ticker]", "tell me about MSFT", "[ticker] analysis", "is [ticker] worth
  looking at", "what do you think of [ticker]", any ticker in context of wanting a
  comprehensive analysis.
```

### Input

- **Required:** Ticker symbol(s)
- **Optional:** Account size (for position sizing context), specific focus areas
- **Accepts:** Output from `sector-analysis` (shortlisted tickers)

### Steps

| Step | Action | Absorbed From | Data Source |
|---|---|---|---|
| 1 | **Company snapshot** — name, sector, industry, market cap, price, 52w range, beta, YTD return, shares outstanding | `yfinance-data` | `ticker.info` |
| 2 | **Financials** — 3yr annual + TTM: revenue, EBITDA, EPS, FCF, gross/operating/net margins, debt/equity, current ratio, interest coverage | `yfinance-data` | `ticker.income_stmt`, `ticker.quarterly_income_stmt`, `ticker.cashflow`, `ticker.balance_sheet` |
| 3 | **Estimates & revisions** — current/next FY EPS & revenue consensus, 30d/60d/90d revision trend, number of analysts, high/low range | `estimate-analysis` | `ticker.earnings_estimate`, `ticker.revenue_estimate` |
| 4 | **Earnings status** — check `ticker.calendar` for next earnings date. If within 14 days: provide preview (consensus, beat/miss history last 4Q, implied move). If just reported (within 14 days past): recap (actual vs estimate, surprise %, 1-day price reaction) | `earnings-preview`, `earnings-recap` | `ticker.calendar`, `ticker.earnings_history` |
| 5 | **Technical setup (SEPA)** — 8-condition trend template checklist, stage analysis (1–4), base count if Stage 2, MA alignment (50/150/200), volume trend (20d avg vs recent) | `sepa-strategy` | `ticker.history(period="1y")`, computed MAs |
| 6 | **Relative strength** — 3M/6M/12M total return vs QQQ, percentile rank within sector (if sector data available) | `sepa-strategy` | `yf.download()` |
| 7 | **Sentiment & coverage** — analyst rating breakdown (strong buy/buy/hold/sell/strong sell), consensus price target vs current price, recent upgrades/downgrades (last 90 days) | `finance-sentiment` | `ticker.recommendations`, `ticker.analyst_price_targets`, `ticker.upgrades_downgrades` |
| 8 | **Risk flags** — insider transactions (net buy/sell last 6 months), short interest (% of float if available), concentration risk (top holder %), upcoming catalysts or risks | `yfinance-data` | `ticker.insider_transactions`, `ticker.institutional_holders`, `ticker.info` |

### Output Structure

```markdown
# Stock Deep Dive: [TICKER] — [Company Name]
**Date:** YYYY-MM-DD | **Source:** Yahoo Finance | **Verdict:** 🟢/🟡/🔴/⚪

## 1-Line Summary
[Verdict] at $X — [brief rationale in one sentence]

## Company Snapshot
| Metric | Value |
|---|---|
| Sector / Industry | |
| Market Cap | |
| Price / 52W Range | |
| Beta | |
| YTD Return | |

## Financial Summary
| Metric | FY-2 | FY-1 | FY0 (TTM) | Trend |
|---|---|---|---|---|
| Revenue | | | | ↑/↓/→ |
| EBITDA | | | | |
| EPS | | | | |
| FCF | | | | |
| Gross Margin | | | | |
| Operating Margin | | | | |
| Net Margin | | | | |
| Debt/Equity | | | | |

## Estimates & Revisions
| Period | EPS Consensus | Rev Consensus | 30d Revision | Analysts |
|---|---|---|---|---|
| Current FY | | | ↑/↓ | |
| Next FY | | | ↑/↓ | |

## Earnings Status
[Preview or Recap section based on timing]

## SEPA Technical Scorecard
| # | Condition | Status | Value |
|---|---|---|---|
| 1 | Price > 150MA & 200MA | ✅/❌ | |
| 2 | 150MA > 200MA | ✅/❌ | |
| 3 | 200MA rising ≥1 month | ✅/❌ | |
| 4 | 50MA > 150MA & 200MA | ✅/❌ | |
| 5 | Price > 50MA | ✅/❌ | |
| 6 | Price ≥30% above 52W low | ✅/❌ | |
| 7 | Price within 25% of 52W high | ✅/❌ | |
| 8 | RS rank > 70th percentile | ✅/❌/❓ | |
**Stage:** [1/2/3/4] | **SEPA Score:** X/8 | **Pattern:** [VCP/Cup/Flat/Flag/None]

## Relative Strength
| Period | [TICKER] | QQQ | Relative |
|---|---|---|---|

## Analyst Sentiment
| Rating | Count |
|---|---|
| Strong Buy | |
| Buy | |
| Hold | |
| Sell | |
| Strong Sell | |
**Consensus Target:** $X (Y% upside/downside)

## Risk Flags
- [3-5 bullet points]

## Verdict
**[🟢 BUY / 🟡 WATCH / 🔴 PASS / ⚪ NEUTRAL]**
[2-3 sentence rationale covering fundamentals, technicals, and key catalyst/risk]
```

### Verdict Criteria

| Verdict | Criteria |
|---|---|
| 🟢 BUY | SEPA ≥ 6/8, Stage 2, EPS growth ≥ 20%, estimates revising up, valid pattern forming |
| 🟡 WATCH | SEPA 4–5/8 OR Stage 2 but no pattern yet OR strong fundamentals but extended |
| 🔴 PASS | SEPA < 4/8 OR Stage 3/4 OR negative EPS growth OR estimates declining |
| ⚪ NEUTRAL | Mixed signals — some strong, some weak, no clear edge |

### Error Handling

- If `ticker.info` returns minimal data, note "limited data" and proceed with available fields
- If earnings history is empty, skip earnings status section
- If recommendations data is empty, note "no analyst coverage"
- If any step fails, log the error and continue to the next step — never abort the full report

### Optional Enhancements

- Social readers (twitter/discord/telegram/linkedin/opencli): Add "Social Buzz" section with mention volume and sentiment
- `funda-data`: Enrich with SEC filing references, transcript highlights, supply chain data
- `tradingview-reader`: Add IV percentile, options OI distribution, unusual activity

---

## Skill 4: `entry-decision`

### Metadata

```yaml
name: entry-decision
description: >
  Valuation synthesis + entry timing — produces an actionable verdict with fair value
  estimate, price target range, position sizing, and risk parameters.
  Combines DCF, relative comps, and SOTP (if applicable) into a blended implied price,
  then overlays SEPA entry mechanics for timing.
  Triggers: "what is AAPL worth", "fair value of NVDA", "DCF for MSFT", "should I buy
  [ticker]", "entry point for [ticker]", "valuation of [ticker]", "is [ticker] overvalued",
  "price target for [ticker]", "position size for [ticker]", "implied share price",
  "intrinsic value", "build a DCF", "peer comparison valuation".
```

### Input

- **Required:** Ticker symbol
- **Optional:** Account size, risk tolerance (%), peer override list
- **Accepts:** Output from `stock-deep-dive` (can skip redundant data fetching)

### Steps

| Step | Action | Absorbed From | Data Source |
|---|---|---|---|
| 1 | **Data collection** — financials, estimates, price, shares, debt, cash, beta | `company-valuation` | `ticker.info`, `ticker.income_stmt`, `ticker.cashflow`, `ticker.balance_sheet` |
| 2 | **Risk-free rate** — fetch live 10Y UST yield via `yf.Ticker("^TNX")`, fallback to 4.5% | `company-valuation` | yfinance |
| 3 | **DCF valuation** — 5yr FCFF projection (revenue growth fades from consensus/hist to terminal 2.5%), 3yr median margins, WACC (CAPM + debt cost), terminal value (Gordon + exit multiple midpoint), EV-to-equity bridge | `company-valuation` | Computed |
| 4 | **Relative valuation** — auto-select 4–6 peers by industry, compute median fwd P/E, EV/Revenue, EV/EBITDA, apply to target. Adjust ±10-30% if growth/margin diverges materially | `company-valuation` | Peer `ticker.info` |
| 5 | **SOTP** (conditional) — only if company reports 2+ operating segments with distinct economics. Value each at pure-play peer multiples, subtract unallocated costs and net debt | `company-valuation` | User-supplied or filing data |
| 6 | **Triangulate** — blend (no SOTP: DCF 50% / Relative 50%; with SOTP: DCF 40% / Relative 30% / SOTP 30%), produce 5×5 sensitivity grid (WACC ±1% × g 1.5–3.5%), bull/base/bear scenarios (revenue ±300bps, margin ±200bps, WACC ∓100bps) | `company-valuation` | Computed |
| 7 | **Entry timing** — check SEPA pattern status: is stock in buy zone (pivot to +5%)? Volume confirmation needed? Earnings proximity warning (within 14 days)? | `sepa-strategy` | Price + MA data |
| 8 | **Position sizing** — if account size provided: calculate shares = (account × risk%) / (entry − stop), show exact position. Default risk: 1% (bull market), 0.5% (choppy). Stop: entry −7-8% or below pattern low | `sepa-strategy` | User input + computed |
| 9 | **Options overlay** (optional) — if options chain available: IV percentile, suggest strategy (covered call if overvalued, protective put if entering, spread for defined risk) | `options-payoff` | `ticker.option_chain()` |
| 10 | **Final verdict** — synthesize into recommendation with confidence level | All | Computed |

### Output Structure

```markdown
# Entry Decision: [TICKER] — [Company Name]
**Date:** YYYY-MM-DD | **Source:** Yahoo Finance

## Headline
Blended fair value ≈ $X vs current $Y → Z% upside/downside.
Most bullish method: [DCF/Relative/SOTP] at $A. Most bearish: [method] at $B.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | $X | 50% | WACC X%, terminal g X% |
| Relative | $Y | 50% | Median of N peers |
| SOTP | $Z | —% | [if applicable] |
| **Blended** | **$W** | **100%** | |

## DCF Build
### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | X% | Consensus / hist CAGR |
| Terminal growth | 2.5% | Long-run GDP |
| EBIT margin | X% | 3yr median |
| WACC | X% | CAPM (rf=X%, β=X, ERP=5.5%) |
| Tax rate | X% | 3yr median effective |

### 5-Year FCFF Projection
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|

### EV-to-Equity Bridge
| Component | Value |
|---|---|
| PV of FCFF | |
| PV of Terminal Value | |
| Enterprise Value | |
| + Cash | |
| − Debt | |
| Equity Value | |
| ÷ Shares | |
| **Implied Price** | |

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
| [4-6 peers] | | | | | |
| **Median** | | | | | |
| **[TICKER]** | | | | | |
| Premium/Discount | | | | | |

## Sensitivity Matrix (Implied Price)
| WACC ↓ \ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
| W-1.0% | | | | | |
| W-0.5% | | | | | |
| **W (base)** | | | **$X** | | |
| W+0.5% | | | | | |
| W+1.0% | | | | | |

## Scenarios
| Scenario | Rev Growth | EBIT Margin | WACC | Terminal g | Implied Price |
|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | −1% | 3.0% | $X |
| 📊 Base | base | base | base | 2.5% | $Y |
| 🐻 Bear | −3% | −2% | +1% | 1.5% | $Z |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | $X |
| Buy Zone | $A – $B (pivot to +5%) |
| Stop Loss | $C (−7-8% or below pattern low) |
| Position Size | X shares ($Y = Z% of account) |
| Risk Per Trade | $W (X% of account) |
| Reward/Risk | X:1 |
| Earnings Proximity | ⚠️/✅ (X days away) |

## Options Strategy (if available)
[IV percentile, suggested strategy, key strikes]

## Verdict
**[🟢 BUY / 🟡 WATCH / 🔴 PASS]**
**Confidence:** High / Medium / Low
[2-3 sentence synthesis: fair value vs price, technical readiness, key catalyst, primary risk]

## Key Risks
1. [Most impactful assumption risk]
2. [Business/industry risk]
3. [Technical/timing risk]
4. [Macro/external risk]

## Caveats
- TTM data may lag; peer multiples reflect current sentiment
- DCF is sensitive to assumptions — sensitivity table matters more than point estimate
- yfinance data is unofficial; cross-check decisions with primary filings
- Not financial advice
```

### Error Handling

| Condition | Action |
|---|---|
| Beta missing | Use sector-default (Tech 1.2, Healthcare 0.9, Utilities 0.5) |
| Negative EBITDA | Skip EV/EBITDA multiple, use EV/Revenue + DCF only |
| Negative EPS | Skip P/E, use forward P/E if positive, else skip |
| Growth > WACC in Gordon model | Cap g = WACC − 0.5%, flag in output |
| < 3 years financial history | Use available data, flag "low confidence" |
| Peer data fetch fails | Drop peer from median, note in output |
| No segment data for SOTP | Skip SOTP, use DCF 50% / Relative 50% |
| No options chain | Skip options overlay section |

---

## Skill 5: `research-pipeline` (Orchestrator)

### Metadata

```yaml
name: research-pipeline
description: >
  Orchestrates the 4 phase skills into an end-to-end NASDAQ research pipeline.
  Chains universe scanning, sector analysis, stock deep dives, and entry decisions
  into a single workflow with configurable scope.
  Triggers: "research NASDAQ semiconductors", "full pipeline", "scan and pick best
  NASDAQ stocks", "run the research workflow", "find me NASDAQ growth stocks to buy",
  "pipeline for [sector]", "end-to-end analysis", "top picks from NASDAQ",
  "run all phases", "complete NASDAQ scan".
```

### Modes

| Mode | User Says | Pipeline Steps |
|---|---|---|
| **Full Scan** | "scan NASDAQ and find best picks" | `nasdaq-universe` → `sector-analysis` (top sectors) → `stock-deep-dive` (top N per sector) → `entry-decision` (top N) |
| **Sector Focus** | "research NASDAQ semis" | `sector-analysis` → `stock-deep-dive` (top N) → `entry-decision` (top N) |
| **Stock Focus** | "full analysis on AAPL" | `stock-deep-dive` → `entry-decision` |
| **Watchlist Refresh** | "refresh my watchlist: AAPL, NVDA, MSFT" | `stock-deep-dive` (batch) → `entry-decision` (batch) |

### Configuration

| Parameter | Default | Description |
|---|---|---|
| `top_n` | 5 | Stocks carried forward from sector → deep dive |
| `report_dir` | `reports/` | Directory for all output files |
| `min_market_cap` | $1B | Filter out micro-caps |
| `min_avg_volume` | 500K | Liquidity floor |
| `skip_phases` | [] | Phases to skip (e.g., skip universe if already mapped recently) |
| `sectors_to_scan` | top 3 by momentum | Number of sectors in full scan mode |

### Steps

| Step | Action |
|---|---|
| 1 | Parse user request → determine mode + inputs + configuration |
| 2 | Execute phase skills in sequence, passing output (ticker lists, shortlists) to next phase |
| 3 | At each phase transition, apply filters: market cap ≥ min, avg volume ≥ min, growth > 0 |
| 4 | Track funnel metrics: how many stocks at each phase, how many passed filters |
| 5 | Generate pipeline summary report linking to all individual reports |
| 6 | Save summary to `reports/pipeline-[topic]-YYYY-MM-DD.md` |

### Output Structure

```markdown
# Research Pipeline: [Topic] — YYYY-MM-DD

## Parameters
| Setting | Value |
|---|---|
| Mode | [Full Scan / Sector Focus / Stock Focus / Watchlist] |
| Sectors | [list] |
| Top N | X |
| Filters | MCap ≥ $XB, Vol ≥ XK |

## Research Funnel
| Phase | Input | Passed | Filtered Out |
|---|---|---|---|
| Universe Scan | X,XXX tickers | X,XXX | — |
| Sector Analysis | X sectors, XXX stocks | XX leaders | XXX |
| Deep Dive | XX stocks | X actionable | XX |
| Entry Decision | X stocks | X with entry | X no entry |

## Final Shortlist
| Rank | Ticker | Company | Verdict | Fair Value | Current | Upside | SEPA | Entry |
|---|---|---|---|---|---|---|---|---|
| 1 | | | 🟢/🟡/🔴 | $X | $Y | Z% | X/8 | Ready/Watch |

## Top 3 Ideas
### 1. [TICKER] — [Company Name]
**Verdict:** 🟢 BUY | **Fair Value:** $X (+Y% upside) | **Entry:** $A–$B
[2-3 sentence thesis]
📄 [Full Report](reports/stock-TICKER-YYYY-MM-DD.md) | [Entry Analysis](reports/entry-TICKER-YYYY-MM-DD.md)

### 2. ...
### 3. ...

## Individual Reports Generated
- [links to all reports created during this pipeline run]
```

### Error Handling

- If a phase fails for a specific ticker, log the error and continue with remaining tickers
- If an entire phase fails (e.g., screener down), stop and report what was completed
- Rate limiting: add delays between ticker batches, report progress to user
- If pipeline would generate > 20 deep-dive reports, ask user to narrow scope first

---

## File Structure

```
custom-skills/
└── invest-workflow/
    ├── nasdaq-universe/
    │   └── SKILL.md
    ├── sector-analysis/
    │   └── SKILL.md
    ├── stock-deep-dive/
    │   ├── SKILL.md
    │   └── references/
    │       ├── sepa-trend-template.md
    │       ├── sepa-patterns.md
    │       └── earnings-analysis.md
    ├── entry-decision/
    │   ├── SKILL.md
    │   └── references/
    │       ├── dcf.md
    │       ├── relative-valuation.md
    │       ├── sotp.md
    │       ├── wacc-erp-rates.md
    │       └── position-sizing.md
    └── research-pipeline/
        └── SKILL.md

reports/                          (generated output)
├── nasdaq-universe-YYYY-MM-DD.md
├── sector-[name]-YYYY-MM-DD.md
├── stock-[TICKER]-YYYY-MM-DD.md
├── entry-[TICKER]-YYYY-MM-DD.md
└── pipeline-[topic]-YYYY-MM-DD.md
```

### Reference Files

Reference files from the original `finance-skill/` that should be carried over to the new skills:

Copy these reference files verbatim from the original `finance-skill/` directory — they contain detailed methodology and formulas that the new skills depend on. Do not rewrite or summarize them.

| New Skill | References to Copy From |
|---|---|
| `stock-deep-dive` | `sepa-strategy/references/` (stage-analysis, trend-template, fundamentals, patterns, entry-rules, position-sizing, market-environment) |
| `entry-decision` | `company-valuation/references/` (dcf, relative-valuation, sotp, wacc-erp-rates) + `sepa-strategy/references/` (entry-rules, position-sizing) |
| `nasdaq-universe` | `yfinance-data/references/` (api-reference — screener section) |
| `sector-analysis` | `yfinance-data/references/` (api-reference — download/screener sections) |

---

## AGENTS.md Update

After skills are built, update AGENTS.md to reflect the new skill set:

- Replace the "Available Skills" section with the 5 new workflow skills
- Update "Standard Workflows" to reference the new skill names
- Remove references to dropped skills
- Add `research-pipeline` modes to the workflows section

---

## Constraints

- **Core dependency:** yfinance only — all skills must work with yfinance alone
- **Optional deps:** funda-data, tradingview-reader, social readers — degrade gracefully when absent
- **Output:** Markdown files in `reports/` — no generative-ui dependency
- **Skill format:** Follow the SKILL.md frontmatter + step-based structure from existing skills
- **Error philosophy:** Never abort a full report for a single data failure — log and continue
- **Data attribution:** Every report must state data date and source
