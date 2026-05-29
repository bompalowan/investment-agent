---
name: research-pipeline
description: >
  Orchestrates the 4 phase skills (nasdaq-universe, sector-analysis, stock-deep-dive,
  entry-decision) into an end-to-end NASDAQ research pipeline. Chains any combination
  of phases based on user intent — from full universe scan to single-stock analysis.
  Triggers: "research NASDAQ semiconductors", "full pipeline", "scan and pick best
  NASDAQ stocks", "run the research workflow", "find me NASDAQ growth stocks to buy",
  "pipeline for [sector]", "end-to-end analysis", "top picks from NASDAQ",
  "run all phases", "complete NASDAQ scan", "best NASDAQ stocks right now",
  "scan NASDAQ and give me entry points", "refresh my watchlist",
  "research [sector] and find top picks".
---

# Research Pipeline

Orchestrates the 4 phase skills into an end-to-end NASDAQ research pipeline. One request → full funnel from universe scan to actionable entry decisions.

**Disclaimer:** Research/educational output only. Not financial advice.

---

## Step 1: Parse Request & Determine Mode

Analyze the user's request to determine which pipeline mode to run:

| Mode | User Intent Examples | Pipeline |
|---|---|---|
| **Full Scan** | "scan NASDAQ and find best picks", "best NASDAQ stocks right now" | `nasdaq-universe` → `sector-analysis` (top sectors) → `stock-deep-dive` (top N) → `entry-decision` (top N) |
| **Sector Focus** | "research NASDAQ semis", "analyze tech sector and pick winners" | `sector-analysis` → `stock-deep-dive` (top N) → `entry-decision` (top N) |
| **Stock Focus** | "full analysis on AAPL", "deep dive and entry for NVDA" | `stock-deep-dive` → `entry-decision` |
| **Watchlist Refresh** | "refresh: AAPL, NVDA, MSFT", "update my watchlist" | `stock-deep-dive` (batch) → `entry-decision` (batch) |

### Mode Detection Rules

1. If user provides specific ticker(s) → **Stock Focus** or **Watchlist Refresh** (if multiple)
2. If user mentions a sector/industry → **Sector Focus**
3. If user asks broadly about "NASDAQ" or "best stocks" → **Full Scan**
4. If user says "refresh" or "update" with tickers → **Watchlist Refresh**

---

## Step 2: Set Configuration

| Parameter | Default | Override |
|---|---|---|
| `top_n` | 5 | User can specify "top 3" or "top 10" |
| `report_dir` | `reports/` | User can specify custom directory |
| `min_market_cap` | $1B | User can lower for small-cap focus |
| `min_avg_volume` | 500K | User can adjust |
| `skip_phases` | [] | User can say "skip universe, I know the sector" |
| `sectors_to_scan` | Top 3 by momentum | User can specify or request all |

---

## Step 3: Execute Pipeline

### Full Scan Mode

```
Phase 1: nasdaq-universe
├── Scan all NASDAQ tickers
├── Group by sector and market cap
├── Calculate sector-level metrics
└── Output: reports/nasdaq-universe-YYYY-MM-DD.md

    ↓ Filter: Top 3 sectors by composite momentum (YTD + revenue growth)

Phase 2: sector-analysis (run for each top sector)
├── Rank stocks within each sector
├── Apply SEPA quick screen
├── Identify sector leaders
└── Output: reports/sector-[name]-YYYY-MM-DD.md (per sector)

    ↓ Filter: Top N stocks per sector by composite score, MCap ≥ min, Vol ≥ min

Phase 3: stock-deep-dive (run for each shortlisted stock)
├── Full 8-step analysis
├── Generate verdict (BUY/WATCH/PASS/NEUTRAL)
└── Output: reports/stock-[TICKER]-YYYY-MM-DD.md (per stock)

    ↓ Filter: Only stocks with 🟢 BUY or 🟡 WATCH verdict

Phase 4: entry-decision (run for each qualified stock)
├── DCF + Relative + SOTP valuation
├── Entry timing + position sizing
├── Final actionable verdict
└── Output: reports/entry-[TICKER]-YYYY-MM-DD.md (per stock)
```

### Sector Focus Mode

Skip Phase 1. Start at Phase 2 with the specified sector.

### Stock Focus Mode

Skip Phases 1-2. Run Phase 3 + Phase 4 for the specified ticker(s).

### Watchlist Refresh Mode

Skip Phases 1-2. Run Phase 3 + Phase 4 in batch for all provided tickers.

---

## Step 4: Apply Transition Filters

At each phase transition, apply these filters to determine which stocks move forward:

### Universe → Sector Analysis
- Select top 3 sectors by: (avg revenue growth × 0.4 + avg YTD return × 0.3 + stock count × 0.3)
- Or user-specified sector(s)

### Sector Analysis → Stock Deep Dive
- Composite growth score ≥ top quintile within sector
- Market cap ≥ `min_market_cap`
- Average volume ≥ `min_avg_volume`
- Take top N stocks (default 5 per sector)

### Stock Deep Dive → Entry Decision
- Only stocks with verdict 🟢 BUY or 🟡 WATCH
- SEPA score ≥ 4/8
- Skip 🔴 PASS and ⚪ NEUTRAL (unless user explicitly requests all)

---

## Step 5: Track Funnel Metrics

Throughout the pipeline, track:

```python
funnel = {
    "universe": {"input": 0, "passed": 0, "filtered": 0},
    "sector": {"input": 0, "passed": 0, "filtered": 0},
    "deep_dive": {"input": 0, "buy": 0, "watch": 0, "pass": 0, "neutral": 0},
    "entry": {"input": 0, "actionable": 0},
}
```

---

## Step 6: Generate Pipeline Summary Report

Save to `reports/pipeline-[topic]-YYYY-MM-DD.md`:

```markdown
# Research Pipeline: [Topic] — YYYY-MM-DD

## Parameters
| Setting | Value |
|---|---|
| Mode | [Full Scan / Sector Focus / Stock Focus / Watchlist] |
| Sector(s) | [list or "all"] |
| Top N per Sector | X |
| Min Market Cap | $XB |
| Min Avg Volume | XK |
| Data Date | YYYY-MM-DD |
| Source | Yahoo Finance via yfinance |

## Research Funnel
| Phase | Input | Passed Filters | Filtered Out |
|---|---|---|---|
| 1. Universe Scan | X,XXX tickers | X sectors selected | — |
| 2. Sector Analysis | X sectors, XXX stocks | XX leaders shortlisted | XXX filtered |
| 3. Stock Deep Dive | XX stocks | X actionable (BUY/WATCH) | XX (PASS/NEUTRAL) |
| 4. Entry Decision | X stocks | X with clear entry | X no entry yet |

## Verdicts Summary
| Ticker | Company | Sector | Deep Dive Verdict | Fair Value | Current | Upside | SEPA | Entry Status |
|---|---|---|---|---|---|---|---|---|
| NVDA | NVIDIA | Technology | 🟢 BUY | $150 | $130 | +15% | 7/8 | In buy zone |
| AVGO | Broadcom | Technology | 🟡 WATCH | $180 | $175 | +3% | 5/8 | Extended |
| ... | | | | | | | | |

## Top 3 Actionable Ideas

### 1. [TICKER] — [Company Name]
**Verdict:** 🟢 BUY | **Fair Value:** $X (+Y% upside) | **SEPA:** X/8 | **Entry:** $A–$B
[2-3 sentence investment thesis]
- 📊 [Full Analysis](reports/stock-TICKER-YYYY-MM-DD.md)
- 💰 [Entry Decision](reports/entry-TICKER-YYYY-MM-DD.md)

### 2. [TICKER] — [Company Name]
...

### 3. [TICKER] — [Company Name]
...

## Watch List (Not Yet Actionable)
| Ticker | Company | Why Watch | What Would Change It |
|---|---|---|---|
| | | | |

## All Reports Generated
| Report | File |
|---|---|
| Universe Map | `reports/nasdaq-universe-YYYY-MM-DD.md` |
| Sector: Technology | `reports/sector-Technology-YYYY-MM-DD.md` |
| Stock: NVDA | `reports/stock-NVDA-YYYY-MM-DD.md` |
| Entry: NVDA | `reports/entry-NVDA-YYYY-MM-DD.md` |
| ... | |

## Pipeline Execution Log
| Phase | Duration | Tickers Processed | Errors |
|---|---|---|---|
| Universe | Xs | X | X skipped |
| Sector (Tech) | Xs | X | X skipped |
| Deep Dive | Xs | X | X failed |
| Entry | Xs | X | X failed |
```

---

## Error Handling

| Condition | Action |
|---|---|
| Single ticker fails in any phase | Log error, continue with remaining tickers |
| Entire phase fails (e.g., screener down) | Stop pipeline, report what was completed, save partial results |
| Pipeline would generate > 20 deep-dive reports | Cap at 20, warn user, suggest narrowing scope |
| Rate limiting during batch processing | Add progressive delays (1s → 2s → 5s), retry failed tickers once |
| No stocks pass a transition filter | Report the best near-misses, explain why none qualified |
| User provides invalid sector name | Suggest closest match from valid GICS sectors |

---

## Efficiency Notes

- **Batch yfinance calls** where possible using `yf.download()` for price data
- **Cache results** — if nasdaq-universe was run today, reuse instead of rescanning
- **Progress updates** — for long pipelines, report progress after each phase completion
- **Parallel processing** — if multiple tickers need deep dives, note that yfinance may rate-limit; process sequentially with delays

---

## Invoking Sub-Skills

This skill orchestrates the other 4 skills. When invoking each:

1. **nasdaq-universe** — invoke with no additional parameters
2. **sector-analysis** — invoke with sector name from Phase 1 output
3. **stock-deep-dive** — invoke with ticker from Phase 2 shortlist
4. **entry-decision** — invoke with ticker from Phase 3 BUY/WATCH list

Each sub-skill generates its own report file. This pipeline skill generates the summary that ties them together.
