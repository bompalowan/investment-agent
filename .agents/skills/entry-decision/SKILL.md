---
name: entry-decision
description: >
  Valuation synthesis + entry timing — produces an actionable verdict with fair value
  estimate, price target range, position sizing, and risk parameters.
  Combines DCF, relative comps, and SOTP (if applicable) into a blended implied price,
  then overlays SEPA entry mechanics for timing.
  Triggers: "what is AAPL worth", "fair value of NVDA", "DCF for MSFT", "should I buy
  [ticker]", "entry point for [ticker]", "valuation of [ticker]", "is [ticker] overvalued",
  "price target for [ticker]", "position size for [ticker]", "implied share price",
  "intrinsic value", "build a DCF", "peer comparison valuation", "discounted cash flow",
  "WACC", "terminal value", "relative valuation", "EV/EBITDA target",
  "how much is [company] worth", "upside to fair value", "is X undervalued".
  Default to running ALL methods (DCF + relative + SOTP-if-applicable) and presenting
  a blended implied price with sensitivity table. Do not answer valuation questions
  from memory — always run the workflow.
---

# Entry Decision

Triangulates intrinsic value via three methods (DCF, Relative Comps, SOTP), then overlays SEPA entry timing mechanics to produce an actionable verdict with position sizing.

**Disclaimer:** Research/educational output only. Not financial advice.

---

## Step 1: Data Collection

```python
import yfinance as yf
import numpy as np
import pandas as pd

TICKER = "AAPL"  # replace
t = yf.Ticker(TICKER)

info       = t.info
income_a   = t.income_stmt
cashflow_a = t.cashflow
balance_a  = t.balance_sheet
income_q   = t.quarterly_income_stmt
cashflow_q = t.quarterly_cashflow

earnings_est = t.earnings_estimate
revenue_est  = t.revenue_estimate

price       = info.get("currentPrice") or info.get("regularMarketPrice")
market_cap  = info.get("marketCap")
shares_out  = info.get("sharesOutstanding")
total_debt  = info.get("totalDebt") or 0
cash        = info.get("totalCash") or 0
beta        = info.get("beta") or 1.0
sector      = info.get("sector")
industry    = info.get("industry")
```

---

## Step 2: Risk-Free Rate

```python
# Fetch live 10Y UST yield
try:
    tnx = yf.Ticker("^TNX")
    rf = tnx.fast_info["lastPrice"] / 100
    rf_source = "live 10Y UST"
except:
    rf = 0.045
    rf_source = "default (4.5%)"
```

---

## Step 3: DCF Valuation

Full methodology in `references/dcf.md`.

### 3a. Revenue Growth Path

```python
# Fade from Y1 (consensus or historical CAGR) to terminal
rev = income_a.loc["Total Revenue"]
hist_cagr = (float(rev.iloc[0]) / float(rev.iloc[-1])) ** (1 / (len(rev)-1)) - 1

# Use consensus if available
try:
    y1_growth = float(revenue_est.loc["+1y", "growth"])
except:
    y1_growth = hist_cagr

g_terminal = 0.025  # 2.5% long-run GDP
growth_path = np.linspace(y1_growth, g_terminal + 0.01, 5)
```

### 3b. Margins (3-Year Median)

```python
ebit_margin = float((income_a.loc["Operating Income"] / income_a.loc["Total Revenue"]).iloc[:3].median())
da_pct = float((cashflow_a.loc["Depreciation And Amortization"] / income_a.loc["Total Revenue"]).iloc[:3].median())
capex_pct = float((cashflow_a.loc["Capital Expenditure"].abs() / income_a.loc["Total Revenue"]).iloc[:3].median())
nwc_pct = float((cashflow_a.loc["Change In Working Capital"].abs() / income_a.loc["Total Revenue"]).iloc[:3].median())

# Tax rate: 3yr median effective, floored 15%, capped 30%
try:
    tax_expense = income_a.loc["Tax Provision"]
    pretax = income_a.loc["Pretax Income"]
    tax_rate = max(0.15, min(0.30, float((tax_expense / pretax).iloc[:3].median())))
except:
    tax_rate = 0.21
```

### 3c. FCFF Projection (5 Years)

```python
rev_t = [float(income_a.loc["Total Revenue"].iloc[0])]
fcff = []
for g in growth_path:
    rev_t.append(rev_t[-1] * (1 + g))
    ebit = rev_t[-1] * ebit_margin
    nopat = ebit * (1 - tax_rate)
    fcff.append(nopat + rev_t[-1]*da_pct - rev_t[-1]*capex_pct - rev_t[-1]*nwc_pct)
```

### 3d. WACC

```python
erp = 0.055  # Equity risk premium (Damodaran mid-range)
ke = rf + beta * erp

# Cost of debt
try:
    int_exp = abs(float(income_a.loc["Interest Expense"].iloc[0]))
    kd = int_exp / total_debt if total_debt > 0 else 0.055
except:
    kd = 0.055

e_v = market_cap / (market_cap + total_debt)
d_v = 1 - e_v
wacc = e_v * ke + d_v * kd * (1 - tax_rate)
```

See `references/wacc_erp_rates.md` for sector benchmarks and sanity checks.

### 3e. Terminal Value

```python
# Gate: wacc must exceed g_terminal
if wacc <= g_terminal:
    g_terminal = wacc - 0.005  # cap and flag

tv_gordon = fcff[-1] * (1 + g_terminal) / (wacc - g_terminal)

# Exit multiple method — use peer median EV/EBITDA
ebitda_y5 = rev_t[-1] * ebit_margin + rev_t[-1] * da_pct
tv_exit = ebitda_y5 * 15  # replace 15 with actual peer median

tv_base = 0.5 * (tv_gordon + tv_exit)
```

### 3f. EV-to-Equity Bridge

```python
pv_fcff = sum(f / (1+wacc)**(i+1) for i, f in enumerate(fcff))
pv_tv = tv_base / (1+wacc)**5
ev = pv_fcff + pv_tv
equity = ev + cash - total_debt
implied_price_dcf = equity / shares_out
```

**Gates:**
- If `pv_tv / ev > 0.85` → flag high terminal value dependency
- If `pv_tv / ev < 0.45` → flag unusually low, verify assumptions
- If WACC outside sector band → note in output

---

## Step 4: Relative Valuation

Full methodology in `references/relative_valuation.md`.

```python
# Auto-select peers by industry
PEERS = []  # populate 4-6 by matching industry
# Fallback: use info["industry"] to find similar companies

multiples = {}
for p in PEERS:
    pi = yf.Ticker(p).info
    multiples[p] = {
        "pe_fwd": pi.get("forwardPE"),
        "ev_rev": pi.get("enterpriseToRevenue"),
        "ev_ebitda": pi.get("enterpriseToEbitda"),
        "gross_margin": pi.get("grossMargins"),
        "rev_growth": pi.get("revenueGrowth"),
    }

med_pe = np.nanmedian([v["pe_fwd"] for v in multiples.values()])
med_ev_rev = np.nanmedian([v["ev_rev"] for v in multiples.values()])
med_ev_eb = np.nanmedian([v["ev_ebitda"] for v in multiples.values()])

# Apply multiples to target
eps_fwd = info.get("forwardEps") or float(income_q.loc["Diluted EPS"].iloc[:4].sum())
rev_ttm = float(income_q.loc["Total Revenue"].iloc[:4].sum())

try:
    ebitda_ttm = float(income_q.loc["EBIT"].iloc[:4].sum()) + float(cashflow_q.loc["Depreciation And Amortization"].iloc[:4].sum())
except:
    ebitda_ttm = None

net_debt = total_debt - cash

implied_pe = med_pe * eps_fwd if med_pe and eps_fwd and eps_fwd > 0 else None
implied_ev_rev = (med_ev_rev * rev_ttm - net_debt) / shares_out if med_ev_rev else None
implied_ev_ebitda = (med_ev_eb * ebitda_ttm - net_debt) / shares_out if med_ev_eb and ebitda_ttm and ebitda_ttm > 0 else None

valid_implied = [x for x in [implied_pe, implied_ev_rev, implied_ev_ebitda] if x is not None]
implied_price_rel = np.median(valid_implied) if valid_implied else None
```

Adjust peer median ±10-30% if target growth or margin diverges materially from peers. Always state the adjustment and reason.

---

## Step 5: SOTP (Multi-Segment Only)

Skip unless the company reports 2+ operating segments with distinct economics. Full methodology in `references/sotp.md`.

yfinance does NOT expose segment data — this requires user input or SEC filing data. If user provides segment data or `funda-data` is available to pull it:

1. Identify segments + pure-play peer for each
2. Apply peer median EV/EBITDA (or EV/Rev for growth segments)
3. Subtract unallocated corporate costs (2-5% of total revenue if unknown)
4. Subtract net debt, minority interest; divide by shares

If no segment data available, skip and proceed with DCF + Relative only.

---

## Step 6: Triangulate & Scenarios

```python
# Blended implied price
if sotp_price is not None:
    blended = 0.4 * implied_price_dcf + 0.3 * implied_price_rel + 0.3 * sotp_price
else:
    blended = 0.5 * implied_price_dcf + 0.5 * implied_price_rel

# Sensitivity grid: 5x5 WACC × terminal growth
wacc_grid = [wacc + dx for dx in (-0.01, -0.005, 0, 0.005, 0.01)]
g_grid = [0.015, 0.020, 0.025, 0.030, 0.035]
sensitivity = {}
for w in wacc_grid:
    for g in g_grid:
        if w <= g:
            sensitivity[(w, g)] = "N/A"
            continue
        tv = fcff[-1] * (1 + g) / (w - g)
        pv = sum(f / (1+w)**(i+1) for i, f in enumerate(fcff)) + tv / (1+w)**5
        sensitivity[(w, g)] = (pv + cash - total_debt) / shares_out

# Bull / Base / Bear scenarios
# Bull: rev growth +3%, margin +2%, WACC -1%, g=3.0%
# Base: as computed
# Bear: rev growth -3%, margin -2%, WACC +1%, g=1.5%
```

---

## Step 7: Entry Timing (SEPA Overlay)

```python
hist = t.history(period="1y")
close = hist["Close"]

ma50 = float(close.rolling(50).mean().iloc[-1])
ma150 = float(close.rolling(150).mean().iloc[-1])
ma200 = float(close.rolling(200).mean().iloc[-1])

# Is stock in buy zone?
# Buy zone = pivot point (recent consolidation high) to +5% above pivot
recent_high = float(close.iloc[-20:].max())  # approximate pivot
buy_zone_low = recent_high
buy_zone_high = recent_high * 1.05

in_buy_zone = buy_zone_low <= price <= buy_zone_high
extended = price > buy_zone_high

# Volume confirmation
avg_vol_20d = float(hist["Volume"].iloc[-20:].mean())
today_vol = float(hist["Volume"].iloc[-1])
vol_ratio = today_vol / avg_vol_20d

# Earnings proximity warning
calendar = t.calendar
# Check if earnings within 14 days
```

### Stop Loss & Position Sizing

If account size is provided (or ask user):

```python
account_size = 100000  # user-provided
risk_pct = 0.01        # 1% risk per trade (bull market default)

stop_price = price * 0.92  # 8% below entry, or below pattern low
stop_distance = price - stop_price
shares_to_buy = int((account_size * risk_pct) / stop_distance)
position_value = shares_to_buy * price
position_pct = position_value / account_size

# Reward/risk ratio
target_1 = price * 1.15  # first target +15%
target_2 = price * 1.30  # second target +30%
rr_ratio = (target_1 - price) / stop_distance
```

See `references/position-sizing.md` for the full 3-phase stop loss evolution and pyramiding rules.

---

## Step 8: Options Overlay (Optional)

If options data is available:

```python
try:
    options_dates = t.options
    if options_dates:
        nearest_expiry = options_dates[0]
        chain = t.option_chain(nearest_expiry)
        calls = chain.calls
        puts = chain.puts
        # Find ATM options for IV estimate
        atm_strike = round(price / 5) * 5
        atm_call = calls[calls["strike"] == atm_strike]
        iv = float(atm_call["impliedVolatility"].iloc[0]) if not atm_call.empty else None
except:
    iv = None
```

If IV available, suggest strategy based on valuation + direction:
- **Undervalued + bullish technical:** Bull call spread or cash-secured put
- **Fairly valued + bullish:** Covered call
- **Overvalued:** Protective put or bear put spread

---

## Step 9: Final Verdict

Synthesize all inputs:

| Signal | Bullish | Bearish |
|---|---|---|
| Valuation | Blended > current price by >10% | Blended < current price |
| DCF vs Relative | Both agree on direction | Methods disagree significantly |
| SEPA | In buy zone, volume confirming | Extended or Stage 3/4 |
| Estimates | Revising up | Revising down |
| Entry timing | Clear stop, R:R > 2:1 | No clear entry, earnings imminent |

**Verdict:**
- 🟢 **BUY** — undervalued + good entry + estimates rising + manageable risk
- 🟡 **WATCH** — undervalued but extended, or fairly valued with good setup forming
- 🔴 **PASS** — overvalued, poor technicals, declining estimates, or no clear entry

Include confidence level: **High** (all signals align) / **Medium** (most align) / **Low** (mixed signals)

---

## Step 10: Generate Report

Save to `reports/entry-[TICKER]-YYYY-MM-DD.md`:

```markdown
# Entry Decision: [TICKER] — [Company Name]
**Date:** YYYY-MM-DD | **Source:** Yahoo Finance via yfinance

## Headline
Blended fair value ≈ $X vs current $Y → Z% upside/downside.
Most bullish method: [DCF/Relative/SOTP] at $A. Most bearish: [method] at $B.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | $X.XX | 50% | WACC X.X%, terminal g X.X% |
| Relative | $X.XX | 50% | Median of N peers |
| SOTP | $X.XX | —% | [if applicable] |
| **Blended** | **$X.XX** | **100%** | |

**vs Current Price ($X.XX):** +/-X.X% upside/downside

## DCF Build

### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | X.X% | Consensus / hist CAGR |
| Revenue growth Y5 | X.X% | Faded to near-terminal |
| Terminal growth | 2.5% | Long-run GDP |
| EBIT margin | X.X% | 3yr median |
| D&A % of revenue | X.X% | 3yr median |
| CapEx % of revenue | X.X% | 3yr median |
| WACC | X.X% | CAPM (rf=X.X%, β=X.X, ERP=5.5%) |
| Risk-free rate | X.X% | [live/default] |
| Cost of equity | X.X% | CAPM |
| Cost of debt | X.X% | Effective rate |
| Tax rate | X.X% | 3yr median effective |

### 5-Year FCFF Projection ($M)
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|
| Y1 | | | | | | | |
| Y2 | | | | | | | |
| Y3 | | | | | | | |
| Y4 | | | | | | | |
| Y5 | | | | | | | |

### EV-to-Equity Bridge ($M)
| Component | Value |
|---|---|
| PV of FCFF | |
| PV of Terminal Value | |
| Terminal Value % of EV | X% |
| Enterprise Value | |
| + Cash | |
| − Total Debt | |
| Equity Value | |
| ÷ Shares Outstanding | |
| **Implied Price** | **$X.XX** |

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
| [peer 1] | | | | | |
| [peer 2] | | | | | |
| [peer 3] | | | | | |
| [peer 4] | | | | | |
| **Peer Median** | | | | | |
| **[TICKER]** | | | | | |
| **Premium/Discount** | | | | | |

## Sensitivity Matrix (Implied Share Price)
| WACC ↓ \ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
| X.X% (W-1.0%) | $X | $X | $X | $X | $X |
| X.X% (W-0.5%) | $X | $X | $X | $X | $X |
| **X.X% (Base)** | $X | $X | **$X** | $X | $X |
| X.X% (W+0.5%) | $X | $X | $X | $X | $X |
| X.X% (W+1.0%) | $X | $X | $X | $X | $X |

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | −1% | 3.0% | $X.XX | +X% |
| 📊 Base | — | — | — | 2.5% | $X.XX | +/-X% |
| 🐻 Bear | −3% | −2% | +1% | 1.5% | $X.XX | -X% |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | $X.XX |
| Buy Zone | $X.XX – $X.XX |
| In Buy Zone? | ✅ Yes / ❌ No (extended) / ⏳ Not yet |
| Stop Loss | $X.XX (−X.X% from entry) |
| Position Size | X shares ($X,XXX = X.X% of $X account) |
| Risk Per Trade | $X,XXX (X% of account) |
| Target 1 (+15%) | $X.XX |
| Target 2 (+30%) | $X.XX |
| Reward/Risk | X.X:1 |
| Earnings Proximity | ✅ Clear / ⚠️ X days away |
| Volume Confirmation | ✅ X.Xx avg / ❌ Below avg |

## Options Strategy
[If options data available — IV percentile, suggested strategy, key strikes]
[If not available — "Options data not available"]

## Verdict
**[🟢 BUY / 🟡 WATCH / 🔴 PASS]**
**Confidence:** High / Medium / Low

[2-3 sentence synthesis: valuation gap, technical readiness, estimate direction, primary catalyst and risk]

## Key Risks
1. [Most impactful assumption — which DCF input moves the answer most]
2. [Business/industry risk — competitive, regulatory, cyclical]
3. [Technical/timing risk — extended, late base, earnings proximity]
4. [Macro/external risk — rates, sector rotation, geopolitical]

## Caveats
- TTM data may lag real-time; peer multiples reflect current market sentiment
- DCF sensitivity table matters more than the point estimate
- yfinance data is unofficial; cross-check any decision with primary SEC filings
- Not financial advice — research and educational purposes only
```

---

## Error Handling

| Condition | Action |
|---|---|
| Beta missing | Use sector default: Tech 1.2, Healthcare 0.9, Financials 1.0, Utilities 0.5, Other 1.0 |
| Negative EBITDA | Skip EV/EBITDA multiple, use EV/Revenue + DCF only |
| Negative EPS (TTM & forward) | Skip P/E multiple entirely |
| Growth > WACC in Gordon model | Cap g = WACC − 0.5%, flag in output |
| < 3 years financial history | Use available data, flag confidence as "Low" |
| Peer data fetch fails | Drop peer, note fewer than ideal (< 4 peers = flag) |
| No segment data for SOTP | Skip SOTP, use DCF 50% / Relative 50% |
| No options chain | Skip options overlay section |
| Account size not provided | Show formula only, note "provide account size for exact sizing" |

---

## Reference Files

- `references/dcf.md` — DCF methodology, industry-specific guidance (software, retail, financials, healthcare, energy, manufacturing, CPG, telecom, REITs, streaming)
- `references/relative_valuation.md` — Peer selection, multiple adjustment rules, Rule of 40, peer sets by theme
- `references/sotp.md` — Sum-of-parts methodology, conglomerate discount detection
- `references/wacc_erp_rates.md` — Risk-free rates, equity risk premiums, sector WACC benchmarks, sector-default betas
- `references/entry-rules.md` — Pivot point mechanics, buy zone, breakout quality checks
- `references/position-sizing.md` — Position size formula, stop loss 3-phase evolution, pyramiding rules
