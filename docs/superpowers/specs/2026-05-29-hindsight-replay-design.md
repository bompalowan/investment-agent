# Hindsight Replay — Design Spec

**Date:** 2026-05-29
**Skill Name:** `hindsight-replay`
**Location:** `custom-skills/invest-workflow/hindsight-replay/SKILL.md`
**Author:** Agent + User collaborative design

---

## Problem Statement

When a stock drops, fear prevents most investors from buying. When it recovers, it looks too expensive. The optimal entry window — where fundamentals remain strong but price reflects fear — is hard to recognize in real-time because the emotional pressure overrides analytical thinking.

This skill addresses that gap by **reconstructing historical optimal entry moments** for a specific stock, showing what the data actually looked like at that moment (no hindsight), and distilling a reusable framework for recognizing similar setups in the future.

**Example:** MU in April 2025 — price was beaten down on DRAM cycle fears, but EPS was still growing, estimates hadn't collapsed, and the technical structure was forming a base. The skill would reconstruct that exact moment and teach the user what signals to watch for.

---

## Core Concept

A "time machine" that:
1. **Finds** the top 3 optimal historical entry points for a stock (auto-detect mode)
2. **Reconstructs** the full data state as it existed on each date — no future data
3. **Narrates** a mentor-style analysis in present tense ("It's April 7, 2025...")
4. **Distills** a reusable checklist for recognizing similar setups in the future

One stock at a time. Each run produces a single comprehensive report.

---

## Modes

| Mode | Trigger | Behavior |
|---|---|---|
| **Auto-detect** | "hindsight replay MU", "find past buy moments for AAPL" | Scans lookback window, finds top 3 entries by composite score |
| **Manual date** | "hindsight replay MU on 2025-04-07" | Reconstructs analysis at the specified date |

**Lookback window:** Default 1 year, user-configurable (e.g., "hindsight replay MU last 2 years").

---

## Architecture: Two-Phase Hybrid

### Phase 1: Detection Engine

Algorithmic scan across the lookback window at daily resolution. For each trading day, compute a composite score:

#### Composite Score (0–100)

| Component | Weight | Measures | Scoring Logic |
|---|---|---|---|
| **SEPA Alignment** | 30% | Trend template conditions met on that date | Score = (conditions_met / 8) × 30. Compute all 8 SEPA conditions using price/MA data up to that date. |
| **Fundamental Strength** | 25% | EPS growth, revenue growth from most recent quarterly filing before that date | Score based on: EPS growth ≥20% (+10), revenue growth ≥15% (+8), positive FCF (+4), margins stable/expanding (+3) |
| **Sentiment Divergence** | 25% | Gap between price action (fear) and fundamental reality (strength) | See "Fear vs. Reality" section below |
| **Technical Pattern** | 20% | Base formation quality near that date | Volatility contraction (+8), volume dry-up on pullbacks (+6), proximity to pivot point (+6) |

#### Sentiment Divergence — "Fear vs. Reality" Signal

This is the skill's unique differentiator. It captures moments where the market is scared but the data says otherwise.

**Inputs measured on the target date:**

1. **Price displacement** — How far is price below the rolling 52W high? Further = more fear.
   - >30% below → 8 points (significant fear)
   - 20–30% below → 6 points
   - 10–20% below → 4 points
   - <10% below → 1 point (no real fear discount)

2. **Fundamental anchor** — Is TTM EPS still growing despite the price drop?
   - EPS growth ≥20% → 6 points (strong anchor)
   - EPS growth 5–20% → 4 points
   - EPS growth 0–5% → 2 points
   - EPS declining → 0 points (fear may be justified)

3. **Volume signature** — Selling exhaustion pattern.
   - Average volume on down days (last 20) < average volume on up days → 4 points (accumulation)
   - Otherwise → 1 point

4. **Analyst gap** — Is consensus target price still well above current price?
   - Target >30% above current → 4 points
   - Target 15–30% above → 3 points
   - Target <15% above → 1 point
   - No analyst data → 2 points (neutral)

5. **VIX context** — Market-wide fear level.
   - VIX >25 → 3 points (elevated fear)
   - VIX 18–25 → 2 points
   - VIX <18 → 1 point (complacent)

**Sentiment Divergence Score** = sum of above (max 25 points, maps to 25% weight).

#### Detection Algorithm

```
For each trading day in lookback window:
    1. Compute price data: close, MAs (50/150/200), 52W high/low, volume
    2. Evaluate 8 SEPA conditions → SEPA score
    3. Look up most recent quarterly financials filed before this date
    4. Compute sentiment divergence signals
    5. Evaluate technical pattern quality (base formation)
    6. Compute composite score (0-100)

Filter: composite score ≥ 50 (threshold for "meaningful setup")
Cluster: Group consecutive qualifying days into "entry windows"
Rank: Select top 3 entry windows by peak composite score
Pick: Representative date = highest-score day within each window
```

**Clustering:** If multiple consecutive days score ≥50, treat them as one entry window (they represent the same setup). Pick the peak-score day as the representative.

**Performance note:** The scan runs ~252 iterations per year of lookback. SEPA and volume calculations use rolling windows on pre-fetched price history. Fundamental data is fetched once and mapped by date. Total: 1 yfinance `history()` call + 1 financials fetch + 1 QQQ history + 1 VIX history. Should complete in <30 seconds.

---

### Phase 2: Moment Reconstruction

For each of the top 3 dates (or the user-specified date in manual mode), reconstruct the complete data state using ONLY information available on or before that date.

#### Point-in-Time Data Reconstruction

| Data Point | Method | Source |
|---|---|---|
| **Price & Close** | `t.history()` filtered to end on target date | yfinance |
| **Moving Averages** | Computed from price slice ending on target date | computed from yfinance |
| **SEPA Scorecard** | All 8 conditions evaluated from historical price slice | computed |
| **Stage (1–4)** | MA alignment analysis at target date | computed |
| **Pattern** | VCP/cup/flat/flag detection from price shape ending at target date | computed |
| **52W High/Low** | Min/max of close prices in 252 trading days ending at target date | computed |
| **Relative Strength** | Stock return vs QQQ return for 3M/6M/12M ending at target date | yfinance (both tickers) |
| **Financials** | Most recent annual + quarterly reports with filing dates BEFORE target date | yfinance `income_stmt`, `cashflow`, `balance_sheet` — filter columns by date |
| **Revenue/EPS Growth** | YoY growth from the two most recent annual reports before target date | computed |
| **Volume Pattern** | 20-day average volume, up-day vs down-day volume ratio | computed from yfinance |
| **VIX Level** | `^VIX` close on target date | yfinance |
| **QQQ Level** | QQQ close + MA alignment on target date | yfinance |

#### Known Limitations

| Data | Limitation | Mitigation |
|---|---|---|
| **Consensus estimates** | yfinance only provides current estimates, not historical | Use actual reported earnings as the "what analysts expected" proxy. Flag this clearly in the report. |
| **Analyst targets** | Same — only current targets available | Note that historical targets may have differed. If available via optional enhancers, use those. |
| **News/headlines** | yfinance doesn't provide historical news | Use web search (if available) to find news from around the target date. Otherwise, infer from price action and sector context. |
| **Insider transactions** | yfinance shows dates but historical context may be incomplete | Include what's available, flag gaps. |

#### Narrative Analysis Structure

For each entry point, the skill writes a mentor-style analysis in **present tense**, as if the reader is standing at that moment:

**Section 1: "The Moment"**
Set the scene — date, price, how far it's fallen, what the market environment looks like (VIX, QQQ trend). Written like a mentor talking to you.

**Section 2: "What the Crowd Sees"**
The bearish narrative. Why people are afraid. Sector headwinds, price decline, negative sentiment signals. This is what makes people NOT buy.

**Section 3: "What the Data Actually Shows"**
The counterargument from data:
- SEPA scorecard (full 8-condition table with values)
- Financial summary (latest quarterly — revenue, EPS, margins, growth)
- Sentiment divergence signals (price displacement, fundamental anchor, volume signature)
- Relative strength vs QQQ

**Section 4: "The Divergence"**
Where fear and reality disconnect. The specific gap between what the price implies and what the fundamentals show. This is the analytical core.

**Section 5: "The Setup"**
Technical pattern forming (if any), where the pivot point would be, what the buy zone looks like, what confirmation signals to watch for. Actionable entry mechanics.

**Section 6: "The Framework"**
Why these signals together constitute a strong entry. The causal reasoning — not just "these numbers are good" but "here's WHY this combination of signals tends to precede a move higher." Connects the dots.

**Section 7: "Reusable Checklist"**
Stock-specific conditions distilled into a numbered checklist for this entry point.

---

## Report Format

### File Convention

- **Report:** `reports/hindsight-[TICKER]-YYYY-MM-DD.md`
- Named with today's date (the analysis date), not the historical dates.

### Report Template

```markdown
# Hindsight Replay: [TICKER] — [Company Name]
**Analysis Date:** YYYY-MM-DD | **Lookback:** [start date] to [end date]
**Source:** Yahoo Finance via yfinance
**Mode:** Auto-detect / Manual ([specified date])

---

## Summary

Found [N] optimal entry points for [TICKER] in the past [X] months.

| Rank | Date | Price | Composite Score | Key Signal |
|---|---|---|---|---|
| #1 | YYYY-MM-DD | $X.XX | XX/100 | [one-line signal summary] |
| #2 | YYYY-MM-DD | $X.XX | XX/100 | [one-line signal summary] |
| #3 | YYYY-MM-DD | $X.XX | XX/100 | [one-line signal summary] |

---

## Entry Point #1: [YYYY-MM-DD] — Score: XX/100

### The Moment

[Present-tense narrative. 2-3 paragraphs setting the scene.]

> "It's [date]. [TICKER] is trading at $XX, down XX% from its [month] high of $XX.
> The [sector] is under pressure because [context]. Headlines are [negative tone].
> Most investors are staying away..."

### What the Crowd Sees

[The bearish narrative driving fear. 3-5 bullet points of why people are afraid.]

- [Bearish point 1 — sector/macro headwind]
- [Bearish point 2 — price action/chart damage]
- [Bearish point 3 — sentiment/news tone]

### What the Data Actually Shows

#### SEPA Scorecard (as of [date])
| # | Condition | Status | Value |
|---|---|---|---|
| 1 | Price > 150MA & 200MA | ✅/❌ | $X vs $Y, $Z |
| 2 | 150MA > 200MA | ✅/❌ | $X vs $Y |
| 3 | 200MA rising ≥1 month | ✅/❌ | slope: +/-X% |
| 4 | 50MA > 150MA & 200MA | ✅/❌ | $X vs $Y, $Z |
| 5 | Price > 50MA | ✅/❌ | $X vs $Y |
| 6 | Price ≥30% above 52W low | ✅/❌ | +X% from $Y |
| 7 | Price within 25% of 52W high | ✅/❌ | -X% from $Y |
| 8 | RS > QQQ (12M) | ✅/❌ | +X% vs QQQ +Y% |

**SEPA Score:** X/8 | **Stage:** X | **Pattern:** [name or "forming"]

#### Financial Snapshot (most recent filing before [date])
| Metric | Value | YoY Change |
|---|---|---|
| Revenue (TTM) | $X.XB | +/-X% |
| EPS (TTM) | $X.XX | +/-X% |
| Gross Margin | X.X% | +/-Xbps |
| Operating Margin | X.X% | +/-Xbps |
| FCF (TTM) | $X.XB | +/-X% |
| Debt/Equity | X.X | |

#### Sentiment Divergence Signals
| Signal | Value | Reading |
|---|---|---|
| Price vs 52W High | -X% | [Fear level: Extreme/High/Moderate/Low] |
| EPS Growth (TTM) | +X% | [Anchor: Strong/Moderate/Weak/Broken] |
| Volume Pattern | [Dry-up/Normal/Heavy selling] | [Exhaustion/Neutral/Distribution] |
| Up-day vs Down-day Volume | X.Xx ratio | [Accumulation/Distribution] |
| VIX | X.X | [Market fear: Elevated/Normal/Complacent] |
| RS vs QQQ (3M) | +/-X% | [Outperforming/Lagging] |

**Divergence Assessment:** [1-2 sentences on the fear-vs-reality gap]

### The Divergence

[2-3 paragraphs explaining the specific disconnect between price action (fear)
and fundamental reality (strength). This is the analytical core of the entry.]

### The Setup

[Technical setup description: what pattern is forming, where is the pivot,
what is the buy zone, what confirmation signals to watch for.]

- **Pattern:** [VCP / Cup / Flat Base / Flag / Early basing]
- **Pivot Point:** ~$X.XX (based on [how determined])
- **Buy Zone:** $X.XX – $X.XX
- **Volume Confirmation:** Watch for X.Xx+ average on breakout day
- **Stop Level:** $X.XX (-X% from pivot)

### The Framework

[WHY this combination of signals works for this type of stock.
Not just "numbers are good" but the causal reasoning.
3-4 paragraphs connecting the dots.]

### Entry #1 Checklist
```
✅ Conditions present at this entry:
1. [Condition 1 with specific threshold]
2. [Condition 2 with specific threshold]
3. [Condition 3 with specific threshold]
4. [Condition 4 with specific threshold]
5. [Condition 5 with specific threshold]
6. [Condition 6 — stock-specific signal]
7. [Condition 7 — stock-specific signal]
```

---

## Entry Point #2: [YYYY-MM-DD] — Score: XX/100
[Same full structure as Entry #1]

---

## Entry Point #3: [YYYY-MM-DD] — Score: XX/100
[Same full structure as Entry #1]

---

## Cross-Entry Pattern Analysis

### What Was Common Across All 3 Entries

[Compare the 3 entries side by side. What signals appeared every time?
What was different? What's the repeating pattern?]

| Signal | Entry #1 | Entry #2 | Entry #3 | Pattern |
|---|---|---|---|---|
| Price vs 52W High | -X% | -X% | -X% | [consistent range?] |
| SEPA Score | X/8 | X/8 | X/8 | [minimum threshold?] |
| EPS Growth | +X% | +X% | +X% | [always positive?] |
| Volume Pattern | [type] | [type] | [type] | [consistent?] |
| VIX | X.X | X.X | X.X | [elevated?] |
| Stage | X | X | X | [which stage?] |

### Key Insight

[1-2 paragraphs: the meta-lesson from comparing all 3 entries.
What is the "signature" of a [TICKER] buy moment?]

---

## Master Checklist for [TICKER]

Synthesized from all entry points — the unified framework for recognizing
future buy moments in [TICKER]:

```
🎯 [TICKER] Buy Signal Checklist:

FEAR SIGNALS (the setup):
□ 1. Price is [X-Y]% below 52W high
□ 2. Sector narrative is [type of fear]
□ 3. Volume declining on pullback days (selling exhaustion)

REALITY ANCHORS (the confirmation):
□ 4. TTM EPS growth ≥ [X]%
□ 5. Revenue growth still positive (≥ [X]%)
□ 6. Margins stable or expanding
□ 7. No significant estimate revision collapse

TECHNICAL STRUCTURE (the timing):
□ 8. SEPA score ≥ [X]/8
□ 9. Stage [X] — [description]
□ 10. [Pattern type] forming near pivot
□ 11. Volume confirmation on any breakout attempt

MARKET CONTEXT:
□ 12. VIX [range] (fear present but not panic)
□ 13. QQQ [condition — above/below 200MA, etc.]

STOCK-SPECIFIC:
□ 14. [Industry-specific signal, e.g., "DRAM spot prices stabilizing"]
□ 15. [Company-specific signal, e.g., "CapEx cycle positioning"]

MINIMUM: [X] of [Y] conditions should be present for a high-confidence entry.
```

---

## Data Limitations

- **Historical consensus estimates:** yfinance only provides current estimates.
  Historical estimates at each entry date are not available. Actual reported
  earnings are used as a proxy for what was known.
- **Analyst targets:** Current targets shown; historical targets may have differed.
- **News/headlines:** Inferred from price action and sector context unless web
  search data is available.
- [Any other gaps encountered during this specific analysis]

---

## Disclaimer

Research and educational output only. Not financial advice. This is a hindsight
analysis using historical data reconstruction — past patterns do not guarantee
future results. The framework is designed to build analytical muscle, not to
provide trading signals. Always do your own due diligence.

**Source:** Yahoo Finance via yfinance | **Analysis Date:** YYYY-MM-DD
```

---

## Trigger Phrases

| Trigger | Mode |
|---|---|
| "hindsight replay [TICKER]" | Auto-detect, default 1yr lookback |
| "hindsight [TICKER]" | Auto-detect, default 1yr lookback |
| "replay [TICKER]" | Auto-detect, default 1yr lookback |
| "find past buy moments for [TICKER]" | Auto-detect |
| "when should I have bought [TICKER]" | Auto-detect |
| "best entry points for [TICKER] in the past" | Auto-detect |
| "optimal buy history [TICKER]" | Auto-detect |
| "hindsight replay [TICKER] on [DATE]" | Manual date |
| "replay [TICKER] [DATE]" | Manual date |
| "what did [TICKER] look like on [DATE]" | Manual date |
| "reconstruct [TICKER] on [DATE]" | Manual date |
| "hindsight replay [TICKER] last [N] months/years" | Auto-detect, custom lookback |
| "time machine [TICKER]" | Auto-detect |

---

## Data Dependencies

| Source | Required? | Usage |
|---|---|---|
| **yfinance** | Required | Price history, financials, MAs, volume, basic info |
| **yfinance (^VIX)** | Required | Market fear gauge at target date |
| **yfinance (QQQ)** | Required | Benchmark for relative strength |
| **Web search** | Optional | Historical news/headlines around target date for "What the Crowd Sees" section |
| **funda-data** | Optional | SEC filings, historical estimates if available |

All skills degrade gracefully — yfinance alone produces a complete analysis.

---

## Error Handling

| Condition | Action |
|---|---|
| Price history < 1 year | Adjust lookback to available data, flag in report |
| No qualifying entries found (all scores <50) | Report "No high-confidence entry points found in this window" with explanation of what was missing |
| Financial data missing for a date | Use most recent available, note the gap |
| VIX data unavailable for date | Skip VIX from sentiment divergence, adjust max score |
| Manual date is a non-trading day | Snap to nearest prior trading day |
| Manual date is before available price history | Error: "Date [X] is before available price history (earliest: [Y])" |
| Ticker not found | Error: "Ticker [X] not found on NASDAQ" |
| < 3 qualifying entries | Show as many as found (could be 1 or 2), adjust Cross-Entry section |

---

## Integration with Existing Skills

This skill is **standalone** but complements the existing workflow:

- **After `hindsight-replay`:** User can run `stock-deep-dive` for current-state analysis, then `entry-decision` for current valuation — comparing past optimal entries to current conditions.
- **In `research-pipeline`:** Could be added as an optional Phase 4c overlay after deep dive, to provide historical context for any stock being analyzed.
- **Relationship to `entry-decision`:** `entry-decision` answers "should I buy NOW?" while `hindsight-replay` answers "when SHOULD I have bought, and what did that look like?"

---

## Performance Expectations

| Metric | Target |
|---|---|
| Auto-detect (1yr lookback) | <60 seconds |
| Manual date reconstruction | <30 seconds |
| yfinance API calls | ~5-7 per run (ticker history, financials, QQQ, VIX, info) |
| Report length | ~800-1500 lines depending on entry count |
