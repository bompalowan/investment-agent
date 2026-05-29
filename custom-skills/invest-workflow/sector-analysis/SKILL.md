---
name: sector-analysis
description: >
  Deep-dive into a specific NASDAQ sector or industry — rank stocks by growth, valuation,
  and momentum. Identifies sector leaders and emerging breakout candidates.
  Use this skill for sector rotation analysis, comparing stocks within an industry,
  finding the best-performing NASDAQ sector, or screening for growth within a sector.
  Triggers: "analyze NASDAQ tech sector", "semiconductor analysis", "which sector is
  growing fastest", "compare stocks in [sector]", "sector rotation", "best NASDAQ sector",
  "rank [industry] stocks", "sector growth analysis", "sector vs QQQ",
  "sector leaders", "top NASDAQ sector", "industry breakdown", "sector screening".
---

# NASDAQ Sector Analysis

Deep-dive into a specific NASDAQ sector or industry. Ranks stocks by growth, valuation, and momentum. Identifies sector leaders, emerging breakout candidates, and stocks meeting SEPA technical criteria.

**Disclaimer:** Research/educational output only. Not financial advice.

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

## Step 2: Identify Target Sector

Determine which sector/industry to analyze from the user's request.

**Valid GICS sectors on NASDAQ:**
- Technology
- Health Care
- Consumer Discretionary
- Communication Services
- Financials
- Industrials
- Consumer Staples
- Energy
- Real Estate
- Materials
- Utilities

If the user specifies a sub-industry (e.g., "Semiconductors", "Biotech", "Cloud Software"), use that as the industry filter within the broader sector.

If the user asks "which sector is best" without specifying, run a quick scan of all sectors first (avg YTD return, avg revenue growth) and recommend the top 3 before deep-diving.

---

## Step 3: Pull Sector Tickers

```python
import yfinance as yf

# Use screener to filter by sector + exchange
eq = yf.EquityQuery("and",
    yf.EquityQuery("eq", ["exchange", "NMS"]),
    yf.EquityQuery("eq", ["sector", "Technology"])  # replace with target sector
)
sc = yf.Screener()
sc.set_default_body(eq, size=250)
tickers = [q["symbol"] for q in sc.response.get("quotes", [])]
```

Apply minimum filters:
- Market cap ≥ $300M (exclude micro-caps unless user requests)
- Average daily volume ≥ 100K shares

---

## Step 4: Fetch Growth & Valuation Metrics

For each ticker, collect:

| Metric | Source | Purpose |
|---|---|---|
| Revenue (annual, last 2 years) | `ticker.income_stmt` | YoY revenue growth |
| EPS (annual, last 2 years) | `ticker.income_stmt` | YoY EPS growth |
| Revenue (quarterly, last 2Q) | `ticker.quarterly_income_stmt` | QoQ momentum |
| Forward P/E | `ticker.info["forwardPE"]` | Valuation |
| EV/EBITDA | `ticker.info["enterpriseToEbitda"]` | Valuation |
| P/S (TTM) | `ticker.info["priceToSalesTrailing12Months"]` | Valuation |
| Gross Margin | `ticker.info["grossMargins"]` | Quality |
| Analyst Target Price | `ticker.info["targetMeanPrice"]` | Consensus upside |
| Earnings Estimate Revisions | `ticker.earnings_estimate` | Revision momentum |

### Growth Calculations

```python
# Revenue YoY growth
rev = ticker.income_stmt.loc["Total Revenue"]
rev_growth = (float(rev.iloc[0]) / float(rev.iloc[1])) - 1 if len(rev) >= 2 else None

# EPS YoY growth
eps = ticker.income_stmt.loc["Diluted EPS"]
eps_growth = (float(eps.iloc[0]) / float(eps.iloc[1])) - 1 if len(eps) >= 2 and float(eps.iloc[1]) > 0 else None
```

---

## Step 5: Rank by Composite Score

Calculate a composite growth score for each stock:

| Component | Weight | Metric |
|---|---|---|
| Revenue growth (YoY) | 40% | Higher is better |
| EPS growth (YoY) | 30% | Higher is better |
| Estimate revision trend | 30% | Positive revisions score higher |

Normalize each component to 0–100 within the sector, then apply weights.

```python
# Percentile rank within sector
import numpy as np
def pct_rank(series):
    return series.rank(pct=True) * 100

scores["composite"] = (
    pct_rank(scores["rev_growth"]) * 0.4 +
    pct_rank(scores["eps_growth"]) * 0.3 +
    pct_rank(scores["estimate_revision"]) * 0.3
)
```

---

## Step 6: Sector Performance vs QQQ Benchmark

```python
import yfinance as yf
import pandas as pd

# Compare sector ETF (or equal-weight basket) vs QQQ
# Use relevant sector ETF if available
sector_etfs = {
    "Technology": "XLK",
    "Health Care": "XLV",
    "Consumer Discretionary": "XLY",
    "Communication Services": "XLC",
    "Financials": "XLF",
    "Industrials": "XLI",
    "Consumer Staples": "XLP",
    "Energy": "XLE",
    "Real Estate": "XLRE",
    "Materials": "XLB",
    "Utilities": "XLU",
}

etf = sector_etfs.get(sector_name, None)
if etf:
    data = yf.download([etf, "QQQ"], period="1y")["Close"]
    # Calculate returns for YTD, 3M, 6M, 12M
```

---

## Step 7: SEPA Quick Screen

For the top 20 stocks by composite score, run a quick SEPA trend template check:

```python
hist = ticker.history(period="1y")
close = hist["Close"]

ma50 = close.rolling(50).mean().iloc[-1]
ma150 = close.rolling(150).mean().iloc[-1]
ma200 = close.rolling(200).mean().iloc[-1]
price = close.iloc[-1]

# Check MA alignment: price > 50MA > 150MA > 200MA
ma_aligned = price > ma50 > ma150 > ma200

# Check 200MA rising (current vs 1 month ago)
ma200_1m = close.rolling(200).mean().iloc[-22] if len(close) > 222 else None
ma200_rising = ma200 > ma200_1m if ma200_1m else False

# 52-week high/low position
high_52w = close.max()
low_52w = close.min()
pct_above_low = (price - low_52w) / low_52w
pct_from_high = (high_52w - price) / high_52w

sepa_pass = (
    ma_aligned and
    ma200_rising and
    pct_above_low >= 0.30 and
    pct_from_high <= 0.25
)
```

Flag stocks that pass all SEPA conditions — these are the strongest technical setups.

---

## Step 8: Identify Sector Leaders

**Sector leader criteria** (must meet at least 3 of 4):
1. Top quintile composite growth score
2. Forward P/E < 2× sector median (not excessively overvalued)
3. SEPA trend template pass (bullish MA alignment)
4. Positive analyst estimate revisions in last 30 days

Shortlist the top 5–10 stocks that best combine growth, reasonable valuation, and technical strength.

---

## Step 9: Macro Context (Optional)

If web search is available, briefly assess:
- **Tailwinds:** favorable regulation, demand trends, innovation cycles
- **Headwinds:** rate sensitivity, competitive threats, supply chain risks

If web search is not available, skip this section and note it.

---

## Step 10: Generate Report

Save to `reports/sector-[name]-YYYY-MM-DD.md`:

```markdown
# Sector Analysis: [Sector Name] — YYYY-MM-DD

## Sector Overview
- Stocks analyzed: X (after filters: MCap ≥ $300M, Avg Vol ≥ 100K)
- Median market cap: $X.XB
- Data date: YYYY-MM-DD (source: Yahoo Finance via yfinance)

## Performance vs QQQ
| Period | [Sector ETF] | QQQ | Relative |
|---|---|---|---|
| YTD | +X.X% | +Y.Y% | +/-Z.Z% |
| 3M | | | |
| 6M | | | |
| 12M | | | |

## Sector Valuation Summary
| Metric | Sector Median | QQQ | Premium/Discount |
|---|---|---|---|
| Forward P/E | | | |
| EV/EBITDA | | | |
| P/S (TTM) | | | |
| Gross Margin | | | |

## Top 20 Stocks by Growth Rank
| Rank | Ticker | Company | Rev Growth | EPS Growth | Est Rev | Fwd P/E | EV/EBITDA | Score |
|---|---|---|---|---|---|---|---|---|
| 1 | NVDA | NVIDIA Corp | +122% | +168% | ↑ | 35.2 | 42.1 | 98 |
| ... | | | | | | | | |

## SEPA-Qualifying Stocks
| Ticker | Price | 50MA | 150MA | 200MA | 200MA Rising | % Above 52W Low | % From 52W High | Pass |
|---|---|---|---|---|---|---|---|---|

## Sector Leaders Shortlist

### 1. [TICKER] — [Company Name]
- **Growth:** Rev +X%, EPS +X%, estimates revising ↑
- **Valuation:** Fwd P/E X (vs sector median X)
- **Technical:** SEPA X/8, Stage 2, [pattern if any]
- **Thesis:** [1-2 sentences]

### 2. ...
[Repeat for top 5-10]

## Macro Context
### Tailwinds
- [bullet points]

### Headwinds
- [bullet points]
```

---

## Error Handling

| Condition | Action |
|---|---|
| Sector has < 10 stocks after filtering | Note small sample, lower MCap filter to $100M |
| Ticker financial data missing/sparse | Exclude from ranking, note in skipped list |
| Sector ETF not available | Use equal-weight basket of top 20 sector stocks as proxy |
| All tickers fail enrichment | Report error, suggest trying a different sector |
| Rate limiting | Add 0.5-1s delay between tickers, retry failed ones |

---

## Reference Files

- `api_reference.md` — yfinance API reference with screener, download, and financial statement examples
