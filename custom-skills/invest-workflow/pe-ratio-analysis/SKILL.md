---
name: pe-ratio-analysis
description: >
  P/E ratio comparative analysis with visual charts — compares a target stock's trailing
  P/E ratio against peer stocks, its own price, and NASDAQ/market benchmarks over a
  configurable time range. Generates 3 publication-quality charts and a comprehensive
  markdown report with valuation synthesis.
  Triggers: "P/E ratio analysis", "compare P/E ratios", "P/E chart for [ticker]",
  "P/E ratio of [ticker] vs peers", "valuation comparison chart", "P/E history",
  "P/E trend for [ticker]", "how expensive is [ticker] vs peers",
  "draw P/E ratio", "P/E ratio with price", "P/E vs NASDAQ",
  "trailing P/E comparison", "is [ticker] expensive", "P/E multiple analysis",
  "earnings multiple comparison", "valuation multiple chart".
---

# P/E Ratio Analysis

Generates a 3-chart P/E ratio comparative analysis with a comprehensive markdown report. Compares a target stock against AI/sector peers, its own price trajectory, and NASDAQ benchmarks.

**Disclaimer:** Research/educational output only. Not financial advice.

---

## Step 1: Ensure Dependencies

```
!`python3 -c "import yfinance, matplotlib; print('OK')" 2>/dev/null || echo "DEPS_MISSING"`
```

If `DEPS_MISSING`:

```python
import subprocess, sys
subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "yfinance", "matplotlib"])
```

---

## Step 2: Parse Parameters

Extract from the user's request:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `TICKER` | *(required)* | Target stock ticker to analyze |
| `PEERS` | Auto-select by sector | Comparison stocks (3–8 tickers) |
| `START_DATE` | `"2024-01-01"` | Start of analysis period |
| `END_DATE` | Today's date | End of analysis period |

### Auto-Peer Selection

If the user does not specify peer stocks, select peers based on the target stock's sector:

| Sector / Theme | Default Peers |
|----------------|---------------|
| **AI / Semiconductors** | NVDA, AMD, AVGO, GOOGL, TSLA, QCOM |
| **Cloud / Software** | MSFT, GOOGL, AMZN, CRM, NOW, SNOW |
| **Consumer Tech** | AAPL, MSFT, GOOGL, META, AMZN, NFLX |
| **Biotech / Healthcare** | AMGN, GILD, VRTX, REGN, BIIB, MRNA |
| **Fintech** | V, MA, PYPL, SQ, COIN, HOOD |
| **Custom** | Use whatever the user specifies |

If the user names specific comparison stocks, use those instead of defaults.

---

## Step 3: Fetch P/E Data

Use `earnings_dates` from yfinance for deep historical EPS data (goes back 3+ years), not `quarterly_financials` which is limited to ~4-6 quarters.

```python
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime

def get_pe_series(ticker, start, end):
    """
    Compute weekly trailing P/E ratio series using earnings_dates for TTM EPS.
    
    Returns: (dates_list, pe_list, price_list) or (None, None, None)
    """
    stock = yf.Ticker(ticker)
    
    # --- Get reported EPS history from earnings_dates ---
    ed = stock.earnings_dates
    if ed is None or ed.empty:
        return None, None, None
    
    ed = ed.dropna(subset=["Reported EPS"])
    ed = ed.sort_index(ascending=True)
    ed.index = ed.index.tz_localize(None)
    
    reported_eps = ed["Reported EPS"].values
    dates_eps = ed.index.values
    
    # --- Build TTM EPS at each earnings date (sum last 4 quarters) ---
    ttm_eps_points = []
    for i in range(3, len(reported_eps)):
        ttm = sum(reported_eps[i-3:i+1])
        dt = dates_eps[i]
        if ttm > 0:  # P/E only meaningful for positive earnings
            ttm_eps_points.append((pd.Timestamp(dt), ttm))
    
    if len(ttm_eps_points) < 2:
        return None, None, None
    
    eps_df = pd.DataFrame(ttm_eps_points, columns=["date", "ttm_eps"])
    eps_df = eps_df.set_index("date").sort_index()
    
    # --- Get weekly price history ---
    hist = stock.history(start=start, end=end, interval="1wk")
    if hist.empty:
        return None, None, None
    
    price_dates = hist.index.tz_localize(None)
    prices = hist["Close"].values
    
    # --- Compute P/E for each week by forward-filling latest TTM EPS ---
    pe_values, pe_dates, price_values = [], [], []
    
    for dt, price in zip(price_dates, prices):
        valid = eps_df[eps_df.index <= dt]
        if len(valid) > 0:
            eps = valid.iloc[-1]["ttm_eps"]
            if eps > 0:
                pe = price / eps
                pe_values.append(pe)
                pe_dates.append(dt)
                price_values.append(price)
    
    return pe_dates, pe_values, price_values
```

### Fetch All Tickers

```python
all_tickers = [TICKER] + PEERS
all_data = {}

for t in all_tickers:
    dates, pes, prices = get_pe_series(t, START_DATE, END_DATE)
    if dates:
        all_data[t] = {"dates": dates, "pe": pes, "prices": prices}
        print(f"  ✓ {t}: {len(dates)} pts, latest P/E = {pes[-1]:.1f}x")
    else:
        print(f"  ✗ {t}: skipped (no data or negative earnings)")
```

### Important Notes

- **ETFs (QQQ, SPY)** do not have `earnings_dates` — they cannot be plotted as P/E lines. Use them as shaded reference bands instead.
- **Negative TTM EPS** makes P/E meaningless — skip those periods. Note which tickers were excluded and why.
- **P/E spikes** above 500x usually indicate near-zero earnings — cap the Y-axis for readability and annotate outliers.

---

## Step 4: Generate Chart 1 — P/E Ratio vs Peer Stocks

**Purpose:** Compare the target stock's P/E trajectory against peer stocks to assess relative valuation.

```python
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

fig, ax = plt.subplots(figsize=(16, 9))

# Color palette — target stock gets a distinct bold color
colors = {
    "MU": "#0066CC", "NVDA": "#76B900", "AMD": "#ED1C24",
    "AVGO": "#CC6600", "GOOGL": "#4285F4", "TSLA": "#E31937",
    "MSFT": "#00A4EF", "AAPL": "#555555", "META": "#1877F2",
    "AMZN": "#FF9900", "QCOM": "#3253DC", "CRM": "#00A1E0",
}
# Assign default colors for any unlisted ticker
import itertools
default_colors = itertools.cycle(["#E91E63", "#9C27B0", "#009688", "#FF5722", "#795548"])

Y_CAP = 250  # Cap Y-axis for readability

for t in all_tickers:
    if t not in all_data:
        continue
    d = all_data[t]
    
    is_target = (t == TICKER)
    lw = 3.5 if is_target else 1.8
    color = colors.get(t, next(default_colors))
    linestyle = "-" if is_target else ("--" if d["pe"][-1] > Y_CAP else "-")
    
    pes_clipped = [min(p, Y_CAP) for p in d["pe"]]
    latest = d["pe"][-1]
    label = f"{t} (latest: {latest:.1f}x)"
    if latest > Y_CAP:
        label += " ⬆"
    
    ax.plot(d["dates"], pes_clipped, label=label,
            color=color, linewidth=lw, linestyle=linestyle,
            alpha=1.0 if is_target else 0.8,
            marker="o" if is_target else None, markersize=2.5,
            zorder=10 if is_target else 5)
    
    # Annotate latest value at right edge
    y_display = min(latest, Y_CAP)
    ax.annotate(f"{latest:.0f}x", xy=(d["dates"][-1], y_display),
                xytext=(10, 0), textcoords="offset points",
                fontsize=11, fontweight="bold", color=color, va="center")

# Reference line
ax.axhline(y=25, color="gray", linestyle=":", alpha=0.5)
ax.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=15), 27,
        "S&P 500 Avg ~25x", fontsize=9, color="gray", alpha=0.7)

# Cap note if any ticker exceeds Y_CAP
ax.text(0.98, 0.97, "⬆ = values exceed chart scale (capped at 250x)",
        transform=ax.transAxes, fontsize=9, color="gray",
        ha="right", va="top", style="italic")

ax.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
ax.set_ylim(0, Y_CAP + 10)
ax.set_title(f"Chart 1: Trailing P/E Ratio — {TICKER} vs Peer Stocks\n({START_DATE} – {END_DATE})",
             fontsize=16, fontweight="bold", pad=15)
ax.set_xlabel("Date", fontsize=12)
ax.set_ylabel("Trailing P/E Ratio (TTM)", fontsize=12)
ax.legend(fontsize=11, loc="upper left", framealpha=0.9)
ax.grid(True, alpha=0.3, linestyle="--")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
fig.autofmt_xdate(rotation=30)
plt.tight_layout()
plt.savefig(f"reports/pe-chart1-{TICKER.lower()}-vs-peers.png", dpi=150, bbox_inches="tight")
plt.close()
```

---

## Step 5: Generate Chart 2 — P/E Ratio with Price (Dual Axis)

**Purpose:** Show the relationship between P/E expansion/compression and stock price movement. Reveals whether price is driven by earnings growth or multiple expansion.

```python
target = all_data[TICKER]
fig, ax1 = plt.subplots(figsize=(16, 9))

# Left axis: P/E Ratio
color_pe = "#0066CC"
ax1.set_ylabel("Trailing P/E Ratio (TTM)", fontsize=13, color=color_pe)
line1 = ax1.plot(target["dates"], target["pe"], color=color_pe, linewidth=2.5,
                  label="P/E Ratio", marker="o", markersize=3, zorder=5)
ax1.tick_params(axis="y", labelcolor=color_pe)
ax1.fill_between(target["dates"], target["pe"], alpha=0.08, color=color_pe)

# Annotate P/E peak and trough
pe_arr = np.array(target["pe"])
dates_arr = target["dates"]
max_idx = np.argmax(pe_arr)
min_idx = np.argmin(pe_arr)

ax1.annotate(f"Peak: {pe_arr[max_idx]:.1f}x", xy=(dates_arr[max_idx], pe_arr[max_idx]),
             xytext=(0, 15), textcoords="offset points", fontsize=10, fontweight="bold",
             color=color_pe, ha="center",
             arrowprops=dict(arrowstyle="->", color=color_pe, lw=1.5))
ax1.annotate(f"Low: {pe_arr[min_idx]:.1f}x", xy=(dates_arr[min_idx], pe_arr[min_idx]),
             xytext=(0, -20), textcoords="offset points", fontsize=10, fontweight="bold",
             color=color_pe, ha="center",
             arrowprops=dict(arrowstyle="->", color=color_pe, lw=1.5))

# Right axis: Stock Price
ax2 = ax1.twinx()
color_price = "#FF6600"
ax2.set_ylabel("Stock Price ($)", fontsize=13, color=color_price)
line2 = ax2.plot(target["dates"], target["prices"], color=color_price, linewidth=2.5,
                  label="Stock Price", linestyle="--", zorder=4)
ax2.tick_params(axis="y", labelcolor=color_price)

# Annotate latest price
ax2.annotate(f"${target['prices'][-1]:.0f}", xy=(target["dates"][-1], target["prices"][-1]),
             xytext=(10, 0), textcoords="offset points", fontsize=11,
             fontweight="bold", color=color_price, va="center")

# Market average reference
ax1.axhline(y=25, color="gray", linestyle=":", alpha=0.4)
ax1.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=15), 27,
         "Market Avg ~25x", fontsize=9, color="gray", alpha=0.6)

# Combined legend
lines = line1 + line2
labels = [l.get_label() for l in lines]
ax1.legend(lines, labels, fontsize=12, loc="upper left", framealpha=0.9)

ax1.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
ax1.set_title(f"Chart 2: {TICKER} — Trailing P/E Ratio vs Stock Price\n({START_DATE} – {END_DATE})",
              fontsize=16, fontweight="bold", pad=15)
ax1.set_xlabel("Date", fontsize=12)
ax1.grid(True, alpha=0.2, linestyle="--")
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax1.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
fig.autofmt_xdate(rotation=30)
plt.tight_layout()
plt.savefig(f"reports/pe-chart2-{TICKER.lower()}-price.png", dpi=150, bbox_inches="tight")
plt.close()
```

### Interpretation Guide for Chart 2

| Pattern | Meaning |
|---------|---------|
| P/E ↑ + Price ↑ | **Multiple expansion** — market paying higher premium, often hype-driven |
| P/E ↓ + Price ↑ | **Earnings-driven rally** — best kind of price appreciation |
| P/E ↑ + Price ↓ | **Earnings collapse** — dangerous, earnings falling faster than price |
| P/E ↓ + Price ↓ | **De-rating** — market reducing both price and earnings expectations |

---

## Step 6: Generate Chart 3 — P/E Ratio vs NASDAQ Benchmarks

**Purpose:** Show how the target stock's valuation compares to the broader NASDAQ market over time.

```python
fig, ax = plt.subplots(figsize=(16, 9))

# Target stock P/E
target = all_data[TICKER]
ax.plot(target["dates"], target["pe"], color="#0066CC", linewidth=3,
        label=f"{TICKER} P/E (latest: {target['pe'][-1]:.1f}x)",
        marker="o", markersize=3, zorder=10)
ax.fill_between(target["dates"], target["pe"], alpha=0.08, color="#0066CC")

# Add 1-2 key peers for context (largest by market cap from peer list)
context_peers = [p for p in PEERS[:2] if p in all_data]
peer_colors = ["#76B900", "#4285F4"]
for i, p in enumerate(context_peers):
    d = all_data[p]
    ax.plot(d["dates"], d["pe"], color=peer_colors[i], linewidth=1.5,
            label=f"{p} P/E (latest: {d['pe'][-1]:.1f}x)", alpha=0.6, zorder=3,
            linestyle="--" if i == 1 else "-")

# NASDAQ-100 P/E reference band (typical range 25-35x)
ax.axhspan(25, 35, alpha=0.06, color="green", label="NASDAQ-100 typical P/E range (25–35x)")
ax.axhline(y=30, color="green", linestyle=":", alpha=0.4)
ax.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=15), 31,
        "NASDAQ-100 median ~30x", fontsize=9, color="green", alpha=0.7)

# Try to get current NASDAQ-100 P/E for annotation
try:
    qqq_info = yf.Ticker("QQQ").info
    qqq_pe = qqq_info.get("trailingPE")
    if qqq_pe:
        ax.text(0.98, 0.03, f"QQQ current P/E: {qqq_pe:.1f}x",
                transform=ax.transAxes, fontsize=10, color="green",
                ha="right", va="bottom", fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="green", alpha=0.8))
except:
    pass

# Annotate target latest
ax.annotate(f"{TICKER}: {target['pe'][-1]:.1f}x",
            xy=(target["dates"][-1], target["pe"][-1]),
            xytext=(10, 5), textcoords="offset points", fontsize=12,
            fontweight="bold", color="#0066CC", va="center")

ax.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
ax.set_ylim(0, max(target["pe"]) * 1.15)
ax.set_title(f"Chart 3: {TICKER} Trailing P/E vs NASDAQ & Market Benchmarks\n({START_DATE} – {END_DATE})",
             fontsize=16, fontweight="bold", pad=15)
ax.set_xlabel("Date", fontsize=12)
ax.set_ylabel("Trailing P/E Ratio (TTM)", fontsize=12)
ax.legend(fontsize=10, loc="upper left", framealpha=0.9)
ax.grid(True, alpha=0.3, linestyle="--")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
fig.autofmt_xdate(rotation=30)
plt.tight_layout()
plt.savefig(f"reports/pe-chart3-{TICKER.lower()}-vs-nasdaq.png", dpi=150, bbox_inches="tight")
plt.close()
```

### NASDAQ-100 P/E Reference Values

Since QQQ is an ETF and doesn't have `earnings_dates`, use these reference values:

| Period | NASDAQ-100 P/E (approx) | Context |
|--------|------------------------|---------|
| Jan 2024 | ~33x | AI rally beginning |
| Mid 2024 | ~35x | Peak AI enthusiasm |
| End 2024 | ~32x | Slight normalization |
| Mid 2025 | ~28x | Earnings catching up |
| Current | Check `QQQ.info["trailingPE"]` | Real-time |

Display as a **shaded band (25–35x)** with the median line at 30x. If the target stock's P/E is within this band, it trades "in line with NASDAQ." Above = premium. Below = discount.

---

## Step 7: Compute Statistics

```python
stats = {}
for t in all_tickers:
    if t in all_data:
        d = all_data[t]
        pe_arr = np.array(d["pe"])
        price_arr = np.array(d["prices"])
        
        stats[t] = {
            "latest_pe": pe_arr[-1],
            "start_pe": pe_arr[0],
            "pe_change": pe_arr[-1] - pe_arr[0],
            "min_pe": pe_arr.min(),
            "max_pe": pe_arr.max(),
            "avg_pe": pe_arr.mean(),
            "median_pe": np.median(pe_arr),
            "latest_price": price_arr[-1],
            "start_price": price_arr[0],
            "price_return_pct": ((price_arr[-1] / price_arr[0]) - 1) * 100,
        }
```

Also fetch forward P/E for valuation synthesis:

```python
for t in all_tickers:
    if t in stats:
        try:
            info = yf.Ticker(t).info
            stats[t]["forward_pe"] = info.get("forwardPE")
            stats[t]["trailing_to_forward"] = (
                stats[t]["latest_pe"] / stats[t]["forward_pe"]
                if stats[t]["forward_pe"] and stats[t]["forward_pe"] > 0
                else None
            )
        except:
            pass
```

---

## Step 8: Generate Report

Save to `reports/pe-analysis-[TICKER]-YYYY-MM-DD.md`:

```markdown
# [TICKER] P/E Ratio Analysis Report

**Date:** YYYY-MM-DD | **Source:** Yahoo Finance via yfinance | **Period:** [START] – [END]

> *Research/educational only. Not financial advice.*

---

## Executive Summary

[2-3 paragraph summary of the key findings:
- Where does the target stock sit in the P/E spectrum vs peers?
- Is the current valuation driven by earnings growth or multiple expansion?
- How does it compare to the NASDAQ-100 benchmark?
- What does the forward P/E imply about expected earnings growth?]

---

## Chart 1: P/E Ratio — [TICKER] vs Peer Stocks

![Chart 1](pe-chart1-[ticker]-vs-peers.png)

### Comparative P/E Table

| Ticker | Start P/E | Latest P/E | Change | Min | Max | Median | Price Return |
|--------|-----------|------------|--------|-----|-----|--------|-------------|
| **[TICKER]** | Xx | Xx | ±Xx | Xx | Xx | Xx | ±X% |
| [PEER1] | ... | ... | ... | ... | ... | ... | ... |

### Analysis
[Interpret the relative positioning — which stocks are expensive, cheap,
compressing, expanding. Group into valuation tiers.]

---

## Chart 2: [TICKER] P/E Ratio vs Stock Price

![Chart 2](pe-chart2-[ticker]-price.png)

### Phase Analysis

| Phase | Period | P/E Range | Price Range | Interpretation |
|-------|--------|-----------|-------------|----------------|
| [Name] | [dates] | Xx → Xx | $X → $X | [Multiple expansion / Earnings-driven / etc.] |

### Critical Insight
[What does the P/E-to-price divergence tell us about the stock's current position?
When was the optimal entry point based on P/E compression?]

---

## Chart 3: [TICKER] P/E vs NASDAQ & Market Benchmarks

![Chart 3](pe-chart3-[ticker]-vs-nasdaq.png)

### Benchmark Comparison

| Metric | [TICKER] | NASDAQ-100 | Premium/Discount |
|--------|----------|-----------|------------------|
| Current P/E | Xx | ~Xx | ±X% |
| Median P/E | Xx | ~30x | ±X% |
| Forward P/E | Xx | ~25x | ±X% |

---

## Valuation Synthesis

### Forward P/E Comparison

| Ticker | Trailing P/E | Forward P/E | Compression Ratio | Implied EPS Growth |
|--------|-------------|-------------|-------------------|--------------------|
| **[TICKER]** | Xx | Xx | X.Xx | ~X% |

### Risk: What If Earnings Disappoint?

| Scenario | Implied P/E at Current Price | Assessment |
|----------|------------------------------|------------|
| Consensus met | Xx | [Interpretation] |
| 20% miss | Xx | [Interpretation] |
| 40% miss | Xx | [Interpretation] |
| EPS flat | Xx | [Interpretation] |

---

## Key Takeaways

### 🟢 Bull Case
- [Points supporting the valuation]

### 🟡 Caution Signals
- [Points suggesting risk or overvaluation]

### 🔴 What Would Change the Thesis
- [Key risks that would invalidate the analysis]

---

## Appendix: Data Sources

- **Price & Earnings Data:** Yahoo Finance via yfinance (weekly intervals)
- **P/E Calculation:** Trailing 12-month EPS from last 4 reported quarterly earnings
- **NASDAQ-100 P/E:** QQQ ETF trailing P/E from yfinance info
- **Forward P/E:** From yfinance company info

### Report Files

| Chart | File |
|-------|------|
| Chart 1 | `reports/pe-chart1-[ticker]-vs-peers.png` |
| Chart 2 | `reports/pe-chart2-[ticker]-price.png` |
| Chart 3 | `reports/pe-chart3-[ticker]-vs-nasdaq.png` |
| Report  | `reports/pe-analysis-[TICKER]-YYYY-MM-DD.md` |
```

---

## Error Handling

| Condition | Action |
|-----------|--------|
| `earnings_dates` empty or None | Skip ticker, note "no earnings data — likely an ETF or pre-revenue company" |
| All TTM EPS periods negative | Skip ticker, note "[TICKER] excluded: negative trailing earnings throughout period" |
| `earnings_dates` too shallow (< 4 quarters before start date) | P/E series starts late — note truncated range in chart |
| matplotlib not installed | Auto-install with `--break-system-packages` flag |
| Single peer fails | Continue with remaining peers — never abort for one failure |
| Price history unavailable | Skip ticker entirely |
| P/E > 500x | Cap at Y_CAP for display, annotate with ⬆ and show real value in legend |

---

## Reference Files

- `references/pe-interpretation.md` — P/E ratio interpretation guide, sector benchmarks, cyclical vs growth considerations
- `references/peer-universes.md` — Default peer groups by sector/theme for auto-selection

---

## Integration with Other Skills

This skill integrates with the investment workflow:

| Skill | Integration |
|-------|-------------|
| `stock-deep-dive` | P/E analysis can follow a deep dive to add visual valuation context |
| `entry-decision` | P/E charts complement DCF/relative valuation with historical perspective |
| `sector-analysis` | Can run P/E comparison across all sector leaders identified by sector-analysis |
| `research-pipeline` | Can be chained after any phase for visual valuation overlay |
