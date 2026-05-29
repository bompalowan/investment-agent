---
name: hindsight-replay
description: >
  Historical "time machine" that finds optimal past buy moments for a specific stock
  and reconstructs the full analysis as it existed on that date — no future data, pure
  in-the-moment perspective. Combines SEPA technical setup, fundamental strength, and
  sentiment divergence (fear vs. reality) into a composite score to detect the best
  historical entries. Produces a mentor-style narrative teaching the user what signals
  aligned and why, plus a reusable checklist for recognizing similar setups in the future.
  Triggers: "hindsight replay [ticker]", "hindsight [ticker]", "replay [ticker]",
  "when should I have bought [ticker]", "find past buy moments for [ticker]",
  "best entry points for [ticker] in the past", "optimal buy history [ticker]",
  "time machine [ticker]", "what did [ticker] look like on [date]",
  "reconstruct [ticker] on [date]", "hindsight replay [ticker] on [date]",
  "replay [ticker] [date]", "hindsight replay [ticker] last [N] months/years",
  "teach me when to buy [ticker]", "show me the best time to have bought [ticker]",
  "past opportunities for [ticker]", "historical entry analysis [ticker]".
  Use this skill whenever the user wants to understand past buying opportunities,
  learn from historical setups, or build pattern recognition for a specific stock.
  This skill analyzes one stock at a time.
---

# Hindsight Replay

Find optimal historical buy moments for a stock, reconstruct the full data state as it existed on that date, and teach the user the analytical framework for recognizing similar setups in real-time.

**Disclaimer:** Research/educational output only. Not financial advice. Past patterns do not guarantee future results.

---

## Step 1: Parse User Input

Extract from the user's request:
- **TICKER** — the stock symbol (required)
- **MODE** — auto-detect or manual date
- **LOOKBACK** — how far back to scan (default: 1 year)
- **DATE** — specific date if manual mode

**Mode detection:**
- If user provides a specific date → **Manual mode** (reconstruct that single date)
- Otherwise → **Auto-detect mode** (find top 3 entry points in lookback window)

**Lookback parsing:**
- "last 6 months", "past 6 months" → 6 months
- "last 2 years", "past 2 years" → 2 years
- No mention → default 1 year

---

## Step 2: Ensure Dependencies

```python
import subprocess, sys

for pkg in ["yfinance", "numpy", "pandas"]:
    try:
        __import__(pkg)
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", pkg])
```

---

## Step 3: Fetch All Required Data

Fetch everything upfront — price history, financials, benchmark data. This minimizes API calls and lets the scanner iterate efficiently.

```python
import yfinance as yf
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

TICKER = "MU"  # replace with user's ticker
LOOKBACK_DAYS = 365  # adjust based on user input

end_date = datetime.now()
# Fetch extra history for MA computation (need 200 days before lookback start)
fetch_start = end_date - timedelta(days=LOOKBACK_DAYS + 300)

t = yf.Ticker(TICKER)
info = t.info

# Price history — long enough for 200MA at every point in the lookback window
hist = t.history(start=fetch_start.strftime("%Y-%m-%d"), end=end_date.strftime("%Y-%m-%d"))
if hist.empty:
    raise ValueError(f"No price history found for {TICKER}")

# Financials (annual + quarterly) — for point-in-time fundamental lookups
income_a = t.income_stmt
income_q = t.quarterly_income_stmt
cashflow_a = t.cashflow
cashflow_q = t.quarterly_cashflow
balance_a = t.balance_sheet

# Benchmarks
qqq_hist = yf.download("QQQ", start=fetch_start.strftime("%Y-%m-%d"),
                        end=end_date.strftime("%Y-%m-%d"), progress=False)
vix_hist = yf.download("^VIX", start=fetch_start.strftime("%Y-%m-%d"),
                        end=end_date.strftime("%Y-%m-%d"), progress=False)

# Analyst data (current only — flag as limitation)
try:
    price_targets = t.analyst_price_targets
except:
    price_targets = None

print(f"Fetched {len(hist)} days of {TICKER} history")
print(f"Financials: {len(income_a.columns) if income_a is not None else 0} annual periods")
```

---

## Step 4: Define the Composite Scoring Engine

This is the detection core. For any given date within the lookback window, it computes a 0–100 composite score from four components.

### 4a: SEPA Alignment Score (30 points max)

Evaluate all 8 trend template conditions using price data up to the target date.

```python
def score_sepa(close_slice):
    """Compute SEPA conditions using price history ending on target date.
    Returns (score_out_of_30, conditions_dict, details_dict)."""
    if len(close_slice) < 200:
        return 0, {}, {"error": "Insufficient history for 200MA"}

    ma50 = close_slice.rolling(50).mean()
    ma150 = close_slice.rolling(150).mean()
    ma200 = close_slice.rolling(200).mean()

    price = float(close_slice.iloc[-1])
    ma50_v = float(ma50.iloc[-1])
    ma150_v = float(ma150.iloc[-1])
    ma200_v = float(ma200.iloc[-1])

    # 200MA slope (1 month ago)
    ma200_1m = float(ma200.iloc[-22]) if len(ma200) > 22 else ma200_v

    # 52W high/low from this slice (last 252 trading days or available)
    lookback_252 = close_slice.iloc[-min(252, len(close_slice)):]
    high_52w = float(lookback_252.max())
    low_52w = float(lookback_252.min())

    conditions = {
        1: price > ma150_v and price > ma200_v,
        2: ma150_v > ma200_v,
        3: ma200_v > ma200_1m,
        4: ma50_v > ma150_v and ma50_v > ma200_v,
        5: price > ma50_v,
        6: low_52w > 0 and (price - low_52w) / low_52w >= 0.30,
        7: high_52w > 0 and (high_52w - price) / high_52w <= 0.25,
        8: None,  # RS — computed separately
    }

    details = {
        "price": price, "ma50": ma50_v, "ma150": ma150_v, "ma200": ma200_v,
        "ma200_1m": ma200_1m, "high_52w": high_52w, "low_52w": low_52w,
    }

    passed = sum(1 for k, v in conditions.items() if v is True)
    # Score: each condition = 30/8 ≈ 3.75 points
    return round(passed * 30 / 8, 1), conditions, details
```

### 4b: Fundamental Strength Score (25 points max)

Look up the most recent quarterly/annual financials filed BEFORE the target date. Financial data from yfinance has column dates representing the period end. Only use reports whose dates are before the target date.

```python
def score_fundamentals(target_date, income_a, income_q, cashflow_a):
    """Score fundamental strength using filings available before target_date.
    Returns (score_out_of_25, metrics_dict)."""
    score = 0
    metrics = {}

    # Filter to filings before target date
    if income_a is not None and not income_a.empty:
        valid_cols = [c for c in income_a.columns if c.date() <= target_date.date()
                      if hasattr(c, 'date') else True]
        if len(valid_cols) >= 2:
            try:
                rev_recent = float(income_a.loc["Total Revenue", valid_cols[0]])
                rev_prior = float(income_a.loc["Total Revenue", valid_cols[1]])
                rev_growth = (rev_recent - rev_prior) / abs(rev_prior) if rev_prior != 0 else 0
                metrics["rev_growth"] = rev_growth

                if rev_growth >= 0.15: score += 8
                elif rev_growth >= 0.05: score += 5
                elif rev_growth >= 0: score += 2
            except:
                pass

            try:
                eps_recent = float(income_a.loc["Diluted EPS", valid_cols[0]])
                eps_prior = float(income_a.loc["Diluted EPS", valid_cols[1]])
                eps_growth = (eps_recent - eps_prior) / abs(eps_prior) if eps_prior != 0 else 0
                metrics["eps_growth"] = eps_growth

                if eps_growth >= 0.20: score += 10
                elif eps_growth >= 0.10: score += 7
                elif eps_growth >= 0: score += 3
            except:
                pass

            try:
                ocf = float(cashflow_a.loc["Operating Cash Flow", valid_cols[0]])
                capex = float(cashflow_a.loc["Capital Expenditure", valid_cols[0]])
                fcf = ocf + capex  # capex is negative
                metrics["fcf"] = fcf
                if fcf > 0: score += 4
            except:
                pass

            try:
                rev = float(income_a.loc["Total Revenue", valid_cols[0]])
                oi = float(income_a.loc["Operating Income", valid_cols[0]])
                op_margin = oi / rev if rev > 0 else 0
                metrics["op_margin"] = op_margin
                if op_margin > 0.15: score += 3
                elif op_margin > 0.05: score += 1
            except:
                pass

    return min(score, 25), metrics
```

### 4c: Sentiment Divergence Score — "Fear vs. Reality" (25 points max)

This is the skill's unique signal. It captures moments where the price says "fear" but the fundamentals say "strength."

```python
def score_sentiment_divergence(close_slice, volume_slice, target_date,
                                fundamental_metrics, vix_on_date, analyst_target=None):
    """Score the gap between price-implied fear and fundamental reality.
    Returns (score_out_of_25, signals_dict)."""
    score = 0
    signals = {}
    price = float(close_slice.iloc[-1])

    # 1. Price displacement from 52W high (max 8 points)
    lookback_252 = close_slice.iloc[-min(252, len(close_slice)):]
    high_52w = float(lookback_252.max())
    displacement = (high_52w - price) / high_52w if high_52w > 0 else 0
    signals["price_vs_52w_high"] = -displacement

    if displacement >= 0.30:
        score += 8  # Significant fear
    elif displacement >= 0.20:
        score += 6
    elif displacement >= 0.10:
        score += 4
    else:
        score += 1  # No real fear discount

    # 2. Fundamental anchor — is EPS still growing despite price drop? (max 6 points)
    eps_growth = fundamental_metrics.get("eps_growth", None)
    if eps_growth is not None:
        if eps_growth >= 0.20:
            score += 6
            signals["fundamental_anchor"] = "Strong"
        elif eps_growth >= 0.05:
            score += 4
            signals["fundamental_anchor"] = "Moderate"
        elif eps_growth >= 0:
            score += 2
            signals["fundamental_anchor"] = "Weak"
        else:
            signals["fundamental_anchor"] = "Broken"
    else:
        score += 1
        signals["fundamental_anchor"] = "Unknown"

    # 3. Volume signature — selling exhaustion (max 4 points)
    if len(close_slice) >= 20 and len(volume_slice) >= 20:
        recent_close = close_slice.iloc[-20:]
        recent_vol = volume_slice.iloc[-20:]
        daily_returns = recent_close.pct_change().dropna()

        up_days = daily_returns > 0
        down_days = daily_returns <= 0

        vol_up = float(recent_vol[up_days.values[-len(recent_vol):]].mean()) if up_days.any() else 0
        vol_down = float(recent_vol[down_days.values[-len(recent_vol):]].mean()) if down_days.any() else 1

        vol_ratio = vol_up / vol_down if vol_down > 0 else 1.0
        signals["volume_ratio_up_vs_down"] = vol_ratio

        if vol_ratio > 1.2:
            score += 4  # Accumulation pattern
            signals["volume_pattern"] = "Accumulation"
        elif vol_ratio > 0.8:
            score += 2
            signals["volume_pattern"] = "Neutral"
        else:
            score += 0
            signals["volume_pattern"] = "Distribution"

    # 4. Analyst gap (max 4 points) — only available as current, not historical
    if analyst_target is not None and price > 0:
        gap = (analyst_target - price) / price
        signals["analyst_gap"] = gap
        if gap > 0.30: score += 4
        elif gap > 0.15: score += 3
        else: score += 1
    else:
        score += 2  # Neutral when unavailable
        signals["analyst_gap"] = None

    # 5. VIX context (max 3 points)
    if vix_on_date is not None:
        signals["vix"] = vix_on_date
        if vix_on_date > 25:
            score += 3  # Elevated fear
        elif vix_on_date > 18:
            score += 2
        else:
            score += 1

    return min(score, 25), signals
```

### 4d: Technical Pattern Score (20 points max)

Evaluate base formation quality: volatility contraction, volume dry-up on pullbacks, proximity to a consolidation pivot.

```python
def score_technical_pattern(close_slice, volume_slice):
    """Score base formation quality ending on target date.
    Returns (score_out_of_20, pattern_details)."""
    score = 0
    details = {}

    if len(close_slice) < 60:
        return 0, {"error": "Insufficient data for pattern analysis"}

    price = float(close_slice.iloc[-1])

    # Volatility contraction: compare recent 10-day range to prior 30-day range
    recent_range = (close_slice.iloc[-10:].max() - close_slice.iloc[-10:].min()) / price
    prior_range = (close_slice.iloc[-40:-10].max() - close_slice.iloc[-40:-10].min()) / price

    if prior_range > 0:
        contraction_ratio = recent_range / prior_range
        details["volatility_contraction"] = contraction_ratio
        if contraction_ratio < 0.4:
            score += 8  # Strong contraction
        elif contraction_ratio < 0.6:
            score += 5
        elif contraction_ratio < 0.8:
            score += 2

    # Volume dry-up: is recent volume below average? (sellers exhausted)
    if len(volume_slice) >= 50:
        vol_20d = float(volume_slice.iloc[-20:].mean())
        vol_50d = float(volume_slice.iloc[-50:].mean())
        vol_ratio = vol_20d / vol_50d if vol_50d > 0 else 1
        details["volume_dryup_ratio"] = vol_ratio
        if vol_ratio < 0.6:
            score += 6  # Significant dry-up
        elif vol_ratio < 0.8:
            score += 3

    # Proximity to pivot (recent consolidation high)
    consol_high = float(close_slice.iloc[-30:].max())
    distance_to_pivot = (consol_high - price) / consol_high if consol_high > 0 else 1
    details["distance_to_pivot"] = distance_to_pivot
    details["pivot_estimate"] = consol_high

    if distance_to_pivot <= 0.05:
        score += 6  # Near pivot — actionable
    elif distance_to_pivot <= 0.10:
        score += 3
    elif distance_to_pivot <= 0.15:
        score += 1

    return min(score, 20), details
```

### 4e: Relative Strength (used by SEPA condition 8)

```python
def compute_rs_vs_qqq(stock_close_slice, qqq_close_slice, periods=[63, 126, 252]):
    """Compute relative strength vs QQQ over multiple periods.
    Returns dict of period → relative performance."""
    rs = {}
    for p in periods:
        label = {63: "3M", 126: "6M", 252: "12M"}[p]
        if len(stock_close_slice) > p and len(qqq_close_slice) > p:
            stock_ret = float(stock_close_slice.iloc[-1] / stock_close_slice.iloc[-p] - 1)
            qqq_ret = float(qqq_close_slice.iloc[-1] / qqq_close_slice.iloc[-p] - 1)
            rs[label] = {"stock": stock_ret, "qqq": qqq_ret, "relative": stock_ret - qqq_ret}
    return rs
```

---

## Step 5: Run the Scanner (Auto-Detect Mode)

Iterate through each trading day in the lookback window. Compute the composite score. Cluster consecutive qualifying days. Pick the top 3.

```python
def scan_for_entries(hist, qqq_hist, vix_hist, income_a, income_q, cashflow_a,
                     lookback_days, analyst_target=None):
    """Scan the lookback window for optimal entry points.
    Returns list of (date, composite_score, component_scores, details)."""

    close = hist["Close"]
    volume = hist["Volume"]
    qqq_close = qqq_hist["Close"] if "Close" in qqq_hist.columns else qqq_hist[("Close", "QQQ")]

    # Determine lookback start
    all_dates = close.index
    lookback_start = all_dates[-1] - pd.Timedelta(days=lookback_days)
    scan_dates = [d for d in all_dates if d >= lookback_start]

    candidates = []

    for target_date in scan_dates:
        # Slice data up to (and including) target_date
        mask = close.index <= target_date
        close_slice = close[mask]
        vol_slice = volume[mask]

        if len(close_slice) < 200:
            continue

        # QQQ slice
        qqq_mask = qqq_close.index <= target_date
        qqq_slice = qqq_close[qqq_mask]

        # VIX on date
        vix_val = None
        if vix_hist is not None:
            vix_close = vix_hist["Close"] if "Close" in vix_hist.columns else vix_hist[("Close", "^VIX")]
            vix_on = vix_close[vix_close.index <= target_date]
            if not vix_on.empty:
                vix_val = float(vix_on.iloc[-1])

        # Score each component
        sepa_score, sepa_conds, sepa_details = score_sepa(close_slice)

        # Add RS to SEPA (condition 8)
        rs_data = compute_rs_vs_qqq(close_slice, qqq_slice)
        if "12M" in rs_data and rs_data["12M"]["relative"] > 0:
            sepa_conds[8] = True
            sepa_score = round(sum(1 for v in sepa_conds.values() if v is True) * 30 / 8, 1)
        else:
            sepa_conds[8] = False
        sepa_details["rs"] = rs_data

        fund_score, fund_metrics = score_fundamentals(
            target_date, income_a, income_q, cashflow_a)

        sent_score, sent_signals = score_sentiment_divergence(
            close_slice, vol_slice, target_date, fund_metrics, vix_val, analyst_target)

        pat_score, pat_details = score_technical_pattern(close_slice, vol_slice)

        composite = sepa_score + fund_score + sent_score + pat_score

        if composite >= 50:  # Threshold for "meaningful setup"
            candidates.append({
                "date": target_date,
                "composite": composite,
                "sepa_score": sepa_score,
                "fund_score": fund_score,
                "sent_score": sent_score,
                "pat_score": pat_score,
                "sepa_conditions": sepa_conds,
                "sepa_details": sepa_details,
                "fund_metrics": fund_metrics,
                "sent_signals": sent_signals,
                "pat_details": pat_details,
            })

    # Cluster consecutive qualifying days (within 5 trading days = same setup)
    if not candidates:
        return []

    clusters = []
    current_cluster = [candidates[0]]
    for c in candidates[1:]:
        if (c["date"] - current_cluster[-1]["date"]).days <= 7:
            current_cluster.append(c)
        else:
            clusters.append(current_cluster)
            current_cluster = [c]
    clusters.append(current_cluster)

    # Pick peak-score day from each cluster
    representatives = []
    for cluster in clusters:
        best = max(cluster, key=lambda x: x["composite"])
        representatives.append(best)

    # Return top 3 by composite score
    representatives.sort(key=lambda x: x["composite"], reverse=True)
    return representatives[:3]
```

For **manual mode**, skip the scan — just compute the composite score for the user-specified date directly.

---

## Step 6: Reconstruct the Moment

For each selected entry point (top 3 from auto-detect, or 1 from manual mode), reconstruct the full data state. All data computed from Step 4 scoring functions is already available. Supplement with:

### Additional Reconstruction Data

```python
def reconstruct_moment(entry, hist, qqq_hist, vix_hist, info, income_a, cashflow_a, balance_a):
    """Build the full data package for narrative generation."""
    target_date = entry["date"]
    close = hist["Close"]
    close_slice = close[close.index <= target_date]
    price = float(close_slice.iloc[-1])

    # Stage analysis
    ma50 = float(close_slice.rolling(50).mean().iloc[-1])
    ma150 = float(close_slice.rolling(150).mean().iloc[-1])
    ma200 = float(close_slice.rolling(200).mean().iloc[-1])

    if price > ma50 > ma150 > ma200:
        stage = 2
    elif ma200 > float(close_slice.rolling(200).mean().iloc[-22]):
        stage = 1  # Basing, MA starting to rise
    elif price < ma150 and price < ma200:
        stage = 4
    else:
        stage = 3

    # Financial snapshot (most recent annual before date)
    fin_snapshot = {}
    if income_a is not None and not income_a.empty:
        valid_cols = [c for c in income_a.columns
                      if hasattr(c, 'date') and c.date() <= target_date.date()]
        if valid_cols:
            col = valid_cols[0]
            for metric in ["Total Revenue", "Operating Income", "Net Income",
                           "Diluted EPS", "Gross Profit"]:
                try:
                    fin_snapshot[metric] = float(income_a.loc[metric, col])
                except:
                    pass
            if "Total Revenue" in fin_snapshot and fin_snapshot["Total Revenue"] > 0:
                if "Gross Profit" in fin_snapshot:
                    fin_snapshot["Gross Margin"] = fin_snapshot["Gross Profit"] / fin_snapshot["Total Revenue"]
                if "Operating Income" in fin_snapshot:
                    fin_snapshot["Operating Margin"] = fin_snapshot["Operating Income"] / fin_snapshot["Total Revenue"]

    return {
        **entry,
        "stage": stage,
        "financial_snapshot": fin_snapshot,
        "company_name": info.get("longName") or info.get("shortName", TICKER),
        "sector": info.get("sector", "Unknown"),
        "industry": info.get("industry", "Unknown"),
        "market_cap": info.get("marketCap"),
    }
```

---

## Step 7: Generate the Narrative

This is where the skill's educational value lives. For each reconstructed entry point, write the analysis in present tense — as if the reader is standing at that moment with no knowledge of the future.

The narrative has 7 sections per entry point. Write them with these guidelines:

### Section 1: "The Moment"
Set the scene. Date, price, how far it's fallen from recent highs, market environment (VIX level, QQQ trend). Use present tense throughout.

> *"It's [date]. [TICKER] is trading at $XX, down XX% from its [month] high. The VIX is at XX, reflecting [elevated/moderate] market anxiety..."*

### Section 2: "What the Crowd Sees"
The bearish narrative. Why most investors are afraid. This requires understanding the stock's sector and what headwinds typically drive fear. Use the price action, sector context, and displacement data to infer the fear narrative. If web search is available, search for news from around that date for specific headlines.

3–5 bullet points of specific bearish arguments investors would be making.

### Section 3: "What the Data Actually Shows"
Present the hard data — SEPA scorecard, financial snapshot, sentiment divergence signals. Use the exact tables from the report template (see Step 8). Let the data speak.

### Section 4: "The Divergence"
The analytical core. Connect the dots between what the price implies (fear) and what the fundamentals show (strength). Where exactly does the disconnect live? Why is the fear narrative not fully supported by the data?

Be specific: "The stock is pricing in a XX% earnings decline, but TTM EPS actually grew XX%. The market is extrapolating [fear scenario] but the data shows [reality]."

### Section 5: "The Setup"
Technical structure. What pattern is forming (or not)? Where would the pivot be? What's the buy zone? What confirmation signals should the investor watch for?

### Section 6: "The Framework"
The meta-lesson. Why does this combination of signals work for this type of stock? Connect the specific setup to general principles: supply exhaustion, institutional accumulation, mean reversion of sentiment, fundamental anchoring.

This section teaches the user HOW to think, not just WHAT to see.

### Section 7: "Entry Checklist"
Distill the conditions present at this entry into a numbered checklist with specific thresholds. These should be concrete enough to check in real-time on a future setup.

---

## Step 8: Cross-Entry Pattern Analysis

After writing all 3 entry narratives, compare them:

1. Build a comparison table showing key signals across all entries
2. Identify what was **always true** (the non-negotiable conditions)
3. Identify what **varied** (the context-dependent factors)
4. Synthesize a **Master Checklist** — the unified framework for this stock

The Master Checklist should have three sections:
- **FEAR SIGNALS** — what creates the opportunity (price displacement, sector narrative, volume)
- **REALITY ANCHORS** — what confirms the fear is overblown (EPS growth, margins, estimates)
- **TECHNICAL STRUCTURE** — what times the entry (SEPA score, stage, pattern, volume)

Include a minimum threshold: "At least X of Y conditions should be present."

---

## Step 9: Generate Report

Save to `reports/hindsight-[TICKER]-YYYY-MM-DD.md` using the template in `references/report-template.md`.

The report structure:

```markdown
# Hindsight Replay: [TICKER] — [Company Name]
**Analysis Date:** YYYY-MM-DD | **Lookback:** [start] to [end]
**Source:** Yahoo Finance via yfinance
**Mode:** Auto-detect / Manual ([date])

## Summary
[Table of top entries with dates, prices, composite scores, key signals]

## Entry Point #1: [Date] — Score: XX/100
### The Moment
### What the Crowd Saw
### What the Data Actually Shows
#### SEPA Scorecard (as of [date])
#### Financial Snapshot (most recent filing before [date])
#### Sentiment Divergence Signals
### The Divergence
### The Setup
### The Framework
### Entry #1 Checklist

## Entry Point #2: [Date] — Score: XX/100
[Same structure]

## Entry Point #3: [Date] — Score: XX/100
[Same structure]

## Cross-Entry Pattern Analysis
### What Was Common Across All Entries
### Key Insight

## Master Checklist for [TICKER]
[FEAR SIGNALS / REALITY ANCHORS / TECHNICAL STRUCTURE / STOCK-SPECIFIC]

## Data Limitations
## Disclaimer
```

---

## Error Handling

| Condition | Action |
|---|---|
| Price history < 1 year | Adjust lookback to available data, flag in report |
| No entries score ≥50 | Report "No high-confidence entries found" with the highest-scoring date and what was missing |
| Financial data missing | Use available data, note gaps in each entry's financial snapshot |
| VIX data unavailable | Skip VIX from sentiment score, note in limitations |
| Manual date is non-trading day | Snap to nearest prior trading day |
| Manual date is before available history | Error with earliest available date |
| Ticker not found | Error: "Ticker [X] not found" |
| < 3 qualifying entries | Show as many as found, adjust Cross-Entry section accordingly |
| Any single component fails | Log error, score that component as 0, continue with remaining components |

---

## Reference Files

- `references/report-template.md` — Full report template with all sections and formatting
- Shared references from `stock-deep-dive` skill:
  - `../stock-deep-dive/references/trend-template.md` — 8 SEPA conditions
  - `../stock-deep-dive/references/stage-analysis.md` — Stage 1–4 definitions
  - `../stock-deep-dive/references/patterns.md` — VCP, cup, flat base, flag patterns

---

## Optional Enhancements

| Enhancement | Source | What It Adds |
|---|---|---|
| Historical news | Web search | Actual headlines from around the entry date for "What the Crowd Sees" |
| Social sentiment | twitter-reader | FinTwit sentiment at that moment |
| Historical estimates | funda-data | Actual consensus estimates at entry date (eliminates biggest limitation) |

When optional enhancers are available, use them to enrich the narrative. Without them, the skill produces a complete analysis using yfinance alone.
