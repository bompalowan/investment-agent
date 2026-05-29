---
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
  comprehensive view, "stock report", "company analysis".
---

# Stock Deep Dive

Full 8-step individual stock analysis. Combines fundamentals, technicals (SEPA methodology), estimates, earnings context, and sentiment into a single comprehensive research report with a clear verdict.

**Disclaimer:** Research/educational output only. Not financial advice. Data sourced from Yahoo Finance via yfinance.

---

## Step 1: Ensure yfinance Is Available

```
!`python3 -c "import yfinance; print('yfinance ' + yfinance.__version__ + ' installed')" 2>/dev/null || echo "YFINANCE_NOT_INSTALLED"`
```

If `YFINANCE_NOT_INSTALLED`:

```python
import subprocess, sys
subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "yfinance"])
```

---

## Step 2: Company Snapshot

```python
import yfinance as yf

TICKER = "AAPL"  # replace with user's ticker
t = yf.Ticker(TICKER)
info = t.info

snapshot = {
    "name": info.get("longName") or info.get("shortName"),
    "sector": info.get("sector"),
    "industry": info.get("industry"),
    "market_cap": info.get("marketCap"),
    "price": info.get("currentPrice") or info.get("regularMarketPrice"),
    "52w_high": info.get("fiftyTwoWeekHigh"),
    "52w_low": info.get("fiftyTwoWeekLow"),
    "beta": info.get("beta"),
    "shares_out": info.get("sharesOutstanding"),
    "avg_volume": info.get("averageVolume"),
    "forward_pe": info.get("forwardPE"),
    "trailing_pe": info.get("trailingPE"),
    "ev_ebitda": info.get("enterpriseToEbitda"),
    "ps_ttm": info.get("priceToSalesTrailing12Months"),
    "dividend_yield": info.get("dividendYield"),
}
```

Calculate YTD return from price history if not directly available.

---

## Step 3: Financial Summary (3-Year + TTM)

```python
income_a = t.income_stmt           # Annual
income_q = t.quarterly_income_stmt # Quarterly
cashflow_a = t.cashflow
cashflow_q = t.quarterly_cashflow
balance_a = t.balance_sheet

# Key metrics to extract per year
metrics = {
    "Revenue": income_a.loc["Total Revenue"],
    "EBITDA": None,  # computed below
    "EPS": income_a.loc["Diluted EPS"],
    "Net Income": income_a.loc["Net Income"],
}

# EBITDA = Operating Income + D&A
try:
    ebit = income_a.loc["Operating Income"]
    da = cashflow_a.loc["Depreciation And Amortization"]
    metrics["EBITDA"] = ebit + da
except:
    pass

# FCF = Operating Cash Flow - CapEx
try:
    ocf = cashflow_a.loc["Operating Cash Flow"]
    capex = cashflow_a.loc["Capital Expenditure"]  # negative
    metrics["FCF"] = ocf + capex
except:
    pass

# Margins
try:
    rev = income_a.loc["Total Revenue"]
    gp = income_a.loc["Gross Profit"]
    oi = income_a.loc["Operating Income"]
    ni = income_a.loc["Net Income"]
    metrics["Gross Margin"] = gp / rev
    metrics["Operating Margin"] = oi / rev
    metrics["Net Margin"] = ni / rev
except:
    pass

# Balance sheet health
try:
    total_debt = info.get("totalDebt", 0)
    total_equity = balance_a.loc["Stockholders Equity"].iloc[0]
    metrics["Debt/Equity"] = total_debt / total_equity if total_equity > 0 else None
    metrics["Current Ratio"] = info.get("currentRatio")
except:
    pass
```

For TTM calculations, sum the last 4 quarters of quarterly data.

Present as a trend table with ↑/↓/→ indicators showing direction of change.

---

## Step 4: Estimates & Revisions

```python
earnings_est = t.earnings_estimate    # Current/next quarter/year consensus
revenue_est = t.revenue_estimate      # Revenue consensus
growth_est = t.growth_estimates       # Growth projections
```

Extract:
- **Current FY & Next FY:** EPS consensus, revenue consensus, number of analysts
- **Revision trend:** Compare current estimate vs 30/60/90 days ago (from `earnings_estimate` columns)
- **High/Low spread:** Range of analyst estimates (conviction indicator)

Flag:
- ↑ Revisions up in last 30 days = bullish signal
- ↓ Revisions down = bearish signal
- Wide high/low spread = uncertainty

---

## Step 5: Earnings Status

```python
calendar = t.calendar               # Next earnings date
earnings_history = t.earnings_history # Historical beat/miss
```

**Check proximity:**
- If next earnings within 14 days → **PREVIEW MODE**
- If last earnings within 14 days → **RECAP MODE**
- Otherwise → **NEUTRAL** (show last 4Q beat/miss history)

### Preview Mode
- Next earnings date
- EPS consensus + revenue consensus
- Beat/miss track record (last 4 quarters)
- Average surprise magnitude
- "Approaching earnings — elevated risk. Consider position sizing."

### Recap Mode
- Actual EPS vs consensus → surprise %
- Actual revenue vs consensus → surprise %
- 1-day price reaction after report
- Key takeaway

### Beat/Miss History (Always)
| Quarter | EPS Est | EPS Actual | Surprise | Rev Est | Rev Actual | Surprise |
|---|---|---|---|---|---|---|

---

## Step 6: Technical Setup (SEPA)

Full SEPA trend template analysis. See `references/trend-template.md` for detailed rules.

```python
hist = t.history(period="1y")
close = hist["Close"]
volume = hist["Volume"]

# Moving averages
ma50 = close.rolling(50).mean()
ma150 = close.rolling(150).mean()
ma200 = close.rolling(200).mean()

price = float(close.iloc[-1])
ma50_val = float(ma50.iloc[-1])
ma150_val = float(ma150.iloc[-1])
ma200_val = float(ma200.iloc[-1])

# 200MA slope check
ma200_1m = float(ma200.iloc[-22]) if len(ma200) > 22 else None
ma200_5m = float(ma200.iloc[-110]) if len(ma200) > 110 else None

# 52-week extremes
high_52w = float(close.max())
low_52w = float(close.min())

# 8 conditions
conditions = {
    1: price > ma150_val and price > ma200_val,
    2: ma150_val > ma200_val,
    3: ma200_val > ma200_1m if ma200_1m else False,
    4: ma50_val > ma150_val and ma50_val > ma200_val,
    5: price > ma50_val,
    6: (price - low_52w) / low_52w >= 0.30,
    7: (high_52w - price) / high_52w <= 0.25,
    8: None,  # RS rating — compute relative strength below
}
```

### Relative Strength (Condition 8)

```python
# 12-month relative performance vs QQQ
qqq = yf.download("QQQ", period="1y")["Close"]
stock_return = (close.iloc[-1] / close.iloc[0]) - 1
qqq_return = (qqq.iloc[-1] / qqq.iloc[0]) - 1
relative_perf = stock_return - qqq_return
# Approximate RS rank — above QQQ = pass, well above = strong
conditions[8] = relative_perf > 0  # simplified; ideally percentile rank
```

### Stage Analysis

Determine current stage (1–4). See `references/stage-analysis.md`.
- **Stage 1 (Basing):** MAs tangled, flat, low volume
- **Stage 2 (Advancing):** Bullish MA alignment, higher highs/lows — ONLY STAGE TO BUY
- **Stage 3 (Topping):** Wide swings at highs, false breakouts
- **Stage 4 (Declining):** Below all MAs, bearish alignment

### Pattern Recognition

If Stage 2, identify consolidation pattern. See `references/patterns.md`.
- VCP (Volatility Contraction Pattern)
- Cup with Handle
- Flat Base
- Bull Flag
- High Tight Flag

---

## Step 7: Analyst Sentiment & Coverage

```python
recommendations = t.recommendations           # Buy/hold/sell breakdown
price_targets = t.analyst_price_targets        # Mean, median, high, low targets
upgrades = t.upgrades_downgrades               # Recent changes
```

Extract:
- Rating distribution: Strong Buy / Buy / Hold / Sell / Strong Sell (counts)
- Consensus price target vs current price → % upside/downside
- Recent upgrades/downgrades (last 90 days) — firm, action, from/to rating

---

## Step 8: Risk Flags

```python
insider_txns = t.insider_transactions         # Insider buys/sells
inst_holders = t.institutional_holders        # Top holders
```

Check for:
1. **Insider activity:** Net buying (bullish) vs net selling (bearish) over last 6 months
2. **Short interest:** % of float (from `info.get("shortPercentOfFloat")`) — >10% = elevated
3. **Concentration risk:** Top institutional holder % — >15% single holder = risk
4. **Upcoming catalysts:** Earnings date, ex-dividend date, product launches (from news/calendar)
5. **Debt concerns:** Debt/equity > 2 or interest coverage < 3 = flag

---

## Step 9: Determine Verdict

Apply these criteria:

| Verdict | Criteria |
|---|---|
| 🟢 BUY | SEPA ≥ 6/8, Stage 2, EPS growth ≥ 20%, estimates revising ↑, valid pattern forming or in buy zone |
| 🟡 WATCH | SEPA 4–5/8 OR Stage 2 but no pattern yet OR strong fundamentals but price extended beyond buy zone |
| 🔴 PASS | SEPA < 4/8 OR Stage 3/4 OR negative EPS growth OR estimates declining significantly |
| ⚪ NEUTRAL | Mixed signals — some factors strong, some weak, no clear edge in either direction |

---

## Step 10: Generate Report

Save to `reports/stock-[TICKER]-YYYY-MM-DD.md`:

```markdown
# Stock Deep Dive: [TICKER] — [Company Name]
**Date:** YYYY-MM-DD | **Source:** Yahoo Finance via yfinance | **Verdict:** 🟢/🟡/🔴/⚪

## 1-Line Summary
[Verdict emoji] at $X — [brief rationale in one sentence]

## Company Snapshot
| Metric | Value |
|---|---|
| Sector / Industry | [sector] / [industry] |
| Market Cap | $X.XB |
| Price | $X.XX |
| 52W Range | $X.XX – $X.XX |
| Beta | X.XX |
| YTD Return | +/-X.X% |
| Avg Daily Volume | X.XM |

## Financial Summary
| Metric | FY-2 | FY-1 | FY0 (TTM) | Trend |
|---|---|---|---|---|
| Revenue ($B) | X.X | X.X | X.X | ↑/↓/→ |
| EBITDA ($B) | X.X | X.X | X.X | |
| EPS | $X.XX | $X.XX | $X.XX | |
| FCF ($B) | X.X | X.X | X.X | |
| Gross Margin | X.X% | X.X% | X.X% | |
| Operating Margin | X.X% | X.X% | X.X% | |
| Net Margin | X.X% | X.X% | X.X% | |
| Debt/Equity | X.X | X.X | X.X | |

## Estimates & Revisions
| Period | EPS Consensus | Rev Consensus ($B) | 30d Revision | # Analysts |
|---|---|---|---|---|
| Current FY | $X.XX | $X.X | ↑/↓ X% | X |
| Next FY | $X.XX | $X.X | ↑/↓ X% | X |

## Earnings Status
[Preview / Recap / History section]

### Beat/Miss History (Last 4Q)
| Quarter | EPS Est | EPS Actual | Surprise | Rev Est | Rev Actual | Surprise |
|---|---|---|---|---|---|---|

## SEPA Technical Scorecard
| # | Condition | Status | Value |
|---|---|---|---|
| 1 | Price > 150MA & 200MA | ✅/❌ | $X > $Y & $Z |
| 2 | 150MA > 200MA | ✅/❌ | $X > $Y |
| 3 | 200MA rising ≥1 month | ✅/❌ | $X → $Y (+Z%) |
| 4 | 50MA > 150MA & 200MA | ✅/❌ | $X > $Y & $Z |
| 5 | Price > 50MA | ✅/❌ | $X > $Y |
| 6 | Price ≥30% above 52W low | ✅/❌ | +X% above $Y |
| 7 | Price within 25% of 52W high | ✅/❌ | -X% from $Y |
| 8 | RS > QQQ (12M) | ✅/❌/❓ | +X% vs QQQ +Y% |

**Stage:** [1/2/3/4] | **SEPA Score:** X/8 | **Base Count:** X (if Stage 2)
**Pattern:** [VCP / Cup-Handle / Flat Base / Flag / None]

## Relative Strength
| Period | [TICKER] | QQQ | Relative |
|---|---|---|---|
| 3M | +/-X% | +/-Y% | +/-Z% |
| 6M | | | |
| 12M | | | |

## Analyst Sentiment
| Rating | Count |
|---|---|
| Strong Buy | X |
| Buy | X |
| Hold | X |
| Sell | X |
| Strong Sell | X |

**Consensus Target:** $X.XX (Y% upside/downside from current $Z.ZZ)

### Recent Upgrades/Downgrades (90 days)
| Date | Firm | Action | From → To |
|---|---|---|---|

## Risk Flags
- [Insider activity summary]
- [Short interest level]
- [Concentration risk if any]
- [Upcoming catalyst or risk event]
- [Balance sheet concern if any]

## Verdict
**[🟢 BUY / 🟡 WATCH / 🔴 PASS / ⚪ NEUTRAL]**
[2-3 sentence rationale covering: fundamental quality, technical readiness, estimate momentum, and primary risk/catalyst]
```

---

## Error Handling

| Condition | Action |
|---|---|
| `ticker.info` returns minimal data | Note "limited data available", proceed with what exists |
| Financial statements empty | Skip financial summary, note "no financial data" |
| Earnings history empty | Skip earnings status section entirely |
| Recommendations data empty | Note "no analyst coverage" in sentiment section |
| Price history < 200 days | Cannot compute 200MA — note partial SEPA check, skip conditions 1-4 |
| Any individual step fails | Log error, continue to next step — never abort full report |

---

## Optional Enhancements

| Enhancement | Source | What It Adds |
|---|---|---|
| Social buzz | twitter-reader, discord-reader, telegram-reader, linkedin-reader | "Social Sentiment" section with mention volume and tone |
| SEC filings | funda-data (MCP) | Filing references, transcript highlights |
| Supply chain | funda-data (MCP) | Key suppliers/customers mapping |
| Options data | tradingview-reader or funda-data | IV percentile, unusual options activity |
| News flow | opencli-reader | Recent headlines and sentiment |

If any enhancer is available, add its section after Risk Flags and before Verdict.

---

## Reference Files

- `references/stage-analysis.md` — Four-stage theory, transition signals, base counting
- `references/trend-template.md` — Detailed 8-condition explanations and memory aids
- `references/fundamentals.md` — EPS, revenue, margins, institutional holdings, catalysts
- `references/patterns.md` — VCP, cup-with-handle, flat base, flag, high tight flag identification
- `references/entry-rules.md` — Pivot point mechanics, buy zone, breakout quality
- `references/position-sizing.md` — Position size formula, stop loss evolution
- `references/market-environment.md` — Bull/choppy/bear criteria
