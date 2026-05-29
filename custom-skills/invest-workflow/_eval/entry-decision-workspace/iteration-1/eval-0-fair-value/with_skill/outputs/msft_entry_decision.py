from __future__ import annotations

import json
import math
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

TICKER = "MSFT"
AS_OF_DATE = "2026-05-29"
BASE_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/entry-decision-workspace/iteration-1/eval-0-fair-value/with_skill/outputs")
REPORTS_DIR = BASE_DIR / "reports"
REPORT_PATH = REPORTS_DIR / f"entry-{TICKER}-{AS_OF_DATE}.md"
JSON_PATH = BASE_DIR / f"entry-{TICKER}-{AS_OF_DATE}.json"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def first_row(df: pd.DataFrame, *names: str) -> pd.Series:
    for name in names:
        if name in df.index:
            return df.loc[name]
    raise KeyError(f"Missing rows: {names}")



def to_float(value, default=np.nan):
    if value is None:
        return default
    try:
        if pd.isna(value):
            return default
    except Exception:
        pass
    try:
        return float(value)
    except Exception:
        return default



def fmt_money(value: float | str | None, decimals: int = 2) -> str:
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    if isinstance(value, str):
        return value
    return f"${value:,.{decimals}f}"



def fmt_m(value: float | str | None, decimals: int = 1) -> str:
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    if isinstance(value, str):
        return value
    return f"{value/1_000_000:,.{decimals}f}"



def fmt_pct(value: float | str | None, decimals: int = 1) -> str:
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    if isinstance(value, str):
        return value
    return f"{value*100:.{decimals}f}%"



def fmt_mult(value: float | str | None, decimals: int = 1) -> str:
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    if isinstance(value, str):
        return value
    return f"{value:.{decimals}f}x"



def pct_diff(a: float, b: float) -> float:
    if any(math.isnan(x) for x in (a, b)) or b == 0:
        return np.nan
    return a / b - 1



def median_valid(values):
    vals = [to_float(v) for v in values]
    vals = [v for v in vals if not math.isnan(v)]
    return float(np.median(vals)) if vals else np.nan



def clean_scalar(x):
    if isinstance(x, (np.floating, np.integer)):
        x = float(x)
    if isinstance(x, float):
        if math.isnan(x) or math.isinf(x):
            return None
    return x



t = yf.Ticker(TICKER)
info = t.info
income_a = t.income_stmt
cashflow_a = t.cashflow
balance_a = t.balance_sheet
income_q = t.quarterly_income_stmt
cashflow_q = t.quarterly_cashflow
revenue_est = t.revenue_estimate
earnings_est = t.earnings_estimate
calendar = t.calendar

price = to_float(info.get("currentPrice") or info.get("regularMarketPrice"))
market_cap = to_float(info.get("marketCap"))
shares_out = to_float(info.get("sharesOutstanding"))
total_debt = to_float(info.get("totalDebt"), 0.0)
cash = to_float(info.get("totalCash"), 0.0)
beta = to_float(info.get("beta"))
sector = info.get("sector") or "Technology"
industry = info.get("industry") or "Software"
company_name = info.get("shortName") or TICKER

if math.isnan(beta):
    beta = 1.15 if sector == "Technology" else 1.0

hist_1m = t.history(period="1mo", auto_adjust=False)
last_hist_date = hist_1m.index[-1].date().isoformat() if not hist_1m.empty else AS_OF_DATE

try:
    rf = to_float(yf.Ticker("^TNX").fast_info["lastPrice"]) / 100
    rf_source = "live 10Y UST via ^TNX"
except Exception:
    rf = 0.045
    rf_source = "default (4.5%)"

total_revenue = first_row(income_a, "Total Revenue")
operating_income = first_row(income_a, "Operating Income", "Total Operating Income As Reported")
revenue_vals = total_revenue.iloc[:4].astype(float)
rev_base = float(revenue_vals.iloc[0])
hist_cagr = (float(revenue_vals.iloc[0]) / float(revenue_vals.iloc[-1])) ** (1 / (len(revenue_vals) - 1)) - 1

y1_growth_source = "historical CAGR"
try:
    y1_growth = float(revenue_est.loc["+1y", "growth"])
    y1_growth_source = "consensus revenue estimate"
except Exception:
    y1_growth = hist_cagr

g_terminal = 0.025
growth_path = np.linspace(y1_growth, g_terminal + 0.01, 5)

da_row = first_row(cashflow_a, "Depreciation And Amortization", "Depreciation Amortization Depletion", "Depreciation")
capex_row = first_row(cashflow_a, "Capital Expenditure")
nwc_row = first_row(cashflow_a, "Change In Working Capital", "Change In Other Working Capital")
interest_row = first_row(income_a, "Interest Expense", "Interest Expense Non Operating")

ebit_margin = float((operating_income / total_revenue).iloc[:3].median())
da_pct = float((da_row / total_revenue).iloc[:3].median())
capex_pct = float((capex_row.abs() / total_revenue).iloc[:3].median())
nwc_pct = float((nwc_row.abs() / total_revenue).iloc[:3].median())

try:
    tax_expense = first_row(income_a, "Tax Provision")
    pretax = first_row(income_a, "Pretax Income")
    tax_rate = max(0.15, min(0.30, float((tax_expense / pretax).iloc[:3].median())))
except Exception:
    tax_rate = 0.21

erp = 0.055
ke = rf + beta * erp
try:
    int_exp = abs(float(interest_row.iloc[0]))
    kd = int_exp / total_debt if total_debt > 0 else 0.055
except Exception:
    kd = 0.055

e_v = market_cap / (market_cap + total_debt)
d_v = 1 - e_v
wacc = e_v * ke + d_v * kd * (1 - tax_rate)

peer_tickers = ["ORCL", "CRM", "NOW", "SAP", "WDAY"]
peer_data = []
for peer in peer_tickers:
    try:
        pi = yf.Ticker(peer).info
        peer_data.append(
            {
                "ticker": peer,
                "name": pi.get("shortName") or peer,
                "market_cap": to_float(pi.get("marketCap")),
                "pe_fwd": to_float(pi.get("forwardPE")),
                "ev_rev": to_float(pi.get("enterpriseToRevenue")),
                "ev_ebitda": to_float(pi.get("enterpriseToEbitda")),
                "gross_margin": to_float(pi.get("grossMargins")),
                "operating_margin": to_float(pi.get("operatingMargins")),
                "rev_growth": to_float(pi.get("revenueGrowth")),
            }
        )
    except Exception:
        pass

raw_med_pe = median_valid([p["pe_fwd"] for p in peer_data])
raw_med_ev_rev = median_valid([p["ev_rev"] for p in peer_data])
raw_med_ev_ebitda = median_valid([p["ev_ebitda"] for p in peer_data])
peer_med_growth = median_valid([p["rev_growth"] for p in peer_data])
peer_med_gross = median_valid([p["gross_margin"] for p in peer_data])
peer_med_op_margin = median_valid([p["operating_margin"] for p in peer_data])
peer_med_mcap = median_valid([p["market_cap"] for p in peer_data])

target_rev_growth = to_float(info.get("revenueGrowth"))
target_gross_margin = to_float(info.get("grossMargins"))
target_op_margin = to_float(info.get("operatingMargins"))

adjustment = 1.0
adjustment_reasons = []
if not math.isnan(target_rev_growth) and not math.isnan(peer_med_growth) and target_rev_growth - peer_med_growth > 0.05:
    adjustment += 0.10
    adjustment_reasons.append(
        f"revenue growth ({fmt_pct(target_rev_growth)}) is >500 bps above peer median ({fmt_pct(peer_med_growth)})"
    )
if not math.isnan(target_op_margin) and not math.isnan(peer_med_op_margin) and target_op_margin - peer_med_op_margin > 0.03:
    adjustment += 0.10
    adjustment_reasons.append(
        f"operating margin ({fmt_pct(target_op_margin)}) is >300 bps above peer median ({fmt_pct(peer_med_op_margin)})"
    )
if total_debt - cash < 0:
    adjustment += 0.05
    adjustment_reasons.append("net cash balance sheet supports a modest premium")
if not math.isnan(market_cap) and not math.isnan(peer_med_mcap) and market_cap > peer_med_mcap * 2:
    adjustment += 0.05
    adjustment_reasons.append("dominant platform scale and moat support above-median trading multiples")

adjustment = max(0.75, min(1.20, adjustment))
adj_med_pe = raw_med_pe * adjustment if not math.isnan(raw_med_pe) else np.nan
adj_med_ev_rev = raw_med_ev_rev * adjustment if not math.isnan(raw_med_ev_rev) else np.nan
adj_med_ev_ebitda = raw_med_ev_ebitda * adjustment if not math.isnan(raw_med_ev_ebitda) else np.nan

rev_t = [rev_base]
fcff = []
projection_rows = []
for i, g in enumerate(growth_path, start=1):
    next_rev = rev_t[-1] * (1 + g)
    rev_t.append(next_rev)
    ebit = next_rev * ebit_margin
    nopat = ebit * (1 - tax_rate)
    da = next_rev * da_pct
    capex = next_rev * capex_pct
    nwc = next_rev * nwc_pct
    fcff_val = nopat + da - capex - nwc
    fcff.append(fcff_val)
    projection_rows.append(
        {
            "year": f"Y{i}",
            "revenue": next_rev,
            "ebit": ebit,
            "nopat": nopat,
            "da": da,
            "capex": capex,
            "nwc": nwc,
            "fcff": fcff_val,
        }
    )

exit_multiple = raw_med_ev_ebitda if not math.isnan(raw_med_ev_ebitda) else 15.0
if wacc <= g_terminal:
    g_terminal = wacc - 0.005
    growth_cap_flag = True
else:
    growth_cap_flag = False

ebitda_y5 = rev_t[-1] * ebit_margin + rev_t[-1] * da_pct
tv_gordon = fcff[-1] * (1 + g_terminal) / (wacc - g_terminal)
tv_exit = ebitda_y5 * exit_multiple
tv_base = 0.5 * (tv_gordon + tv_exit)
pv_fcff = sum(f / (1 + wacc) ** (i + 1) for i, f in enumerate(fcff))
pv_tv = tv_base / (1 + wacc) ** 5
ev = pv_fcff + pv_tv
equity_value = ev + cash - total_debt
implied_price_dcf = equity_value / shares_out
terminal_value_pct = pv_tv / ev

revenue_q = first_row(income_q, "Total Revenue").iloc[:4].astype(float)
ebit_q = first_row(income_q, "EBIT", "Operating Income").iloc[:4].astype(float)
da_q = first_row(cashflow_q, "Depreciation And Amortization", "Depreciation Amortization Depletion", "Depreciation").iloc[:4].astype(float)
rev_ttm = float(revenue_q.sum())
ebitda_ttm = float(ebit_q.sum() + da_q.sum())
eps_fwd = to_float(info.get("forwardEps"))
net_debt = total_debt - cash

implied_pe = adj_med_pe * eps_fwd if not math.isnan(adj_med_pe) and not math.isnan(eps_fwd) and eps_fwd > 0 else np.nan
implied_ev_rev = (adj_med_ev_rev * rev_ttm - net_debt) / shares_out if not math.isnan(adj_med_ev_rev) else np.nan
implied_ev_ebitda = (adj_med_ev_ebitda * ebitda_ttm - net_debt) / shares_out if not math.isnan(adj_med_ev_ebitda) and ebitda_ttm > 0 else np.nan

relative_components = [x for x in [implied_pe, implied_ev_rev, implied_ev_ebitda] if not math.isnan(x)]
implied_price_rel = float(np.median(relative_components)) if relative_components else np.nan
sotp_price = np.nan
blended = 0.5 * implied_price_dcf + 0.5 * implied_price_rel

wacc_grid = [wacc + dx for dx in (-0.01, -0.005, 0, 0.005, 0.01)]
g_grid = [0.015, 0.020, 0.025, 0.030, 0.035]
sensitivity = []
for w in wacc_grid:
    row = []
    for g in g_grid:
        if w <= g:
            row.append(None)
        else:
            tv = fcff[-1] * (1 + g) / (w - g)
            pv = sum(f / (1 + w) ** (i + 1) for i, f in enumerate(fcff)) + tv / (1 + w) ** 5
            row.append((pv + cash - total_debt) / shares_out)
    sensitivity.append((w, row))


def scenario_price(growth_shift: float, margin_shift: float, wacc_shift: float, terminal_g: float) -> float:
    growths = growth_path + growth_shift
    revenue = rev_base
    fcffs = []
    margin = ebit_margin + margin_shift
    for g in growths:
        revenue = revenue * (1 + g)
        ebit = revenue * margin
        nopat = ebit * (1 - tax_rate)
        da = revenue * da_pct
        capex = revenue * capex_pct
        nwc = revenue * nwc_pct
        fcffs.append(nopat + da - capex - nwc)
    w = wacc + wacc_shift
    if w <= terminal_g:
        terminal_g = w - 0.005
    ebitda = revenue * margin + revenue * da_pct
    tv = 0.5 * (fcffs[-1] * (1 + terminal_g) / (w - terminal_g) + ebitda * exit_multiple)
    pv = sum(f / (1 + w) ** (i + 1) for i, f in enumerate(fcffs)) + tv / (1 + w) ** 5
    dcf_price = (pv + cash - total_debt) / shares_out
    return 0.5 * dcf_price + 0.5 * implied_price_rel

bull_price = scenario_price(0.03, 0.02, -0.01, 0.03)
base_price = blended
bear_price = scenario_price(-0.03, -0.02, 0.01, 0.015)

hist = t.history(period="1y", auto_adjust=False)
close = hist["Close"]
ma50 = float(close.rolling(50).mean().iloc[-1])
ma150 = float(close.rolling(150).mean().iloc[-1])
ma200 = float(close.rolling(200).mean().iloc[-1])
recent_high = float(close.iloc[-20:].max())
buy_zone_low = recent_high
buy_zone_high = recent_high * 1.05
in_buy_zone = buy_zone_low <= price <= buy_zone_high
extended = price > buy_zone_high
avg_vol_20d = float(hist["Volume"].iloc[-20:].mean())
today_vol = float(hist["Volume"].iloc[-1])
vol_ratio = today_vol / avg_vol_20d if avg_vol_20d else np.nan
entry_status = "✅ Yes" if in_buy_zone else ("❌ No (extended)" if extended else "⏳ Not yet")

entry_price = price if in_buy_zone else buy_zone_low
stop_pct = 0.07
stop_price = entry_price * (1 - stop_pct)
stop_distance = entry_price - stop_price
target_1 = entry_price * 1.15
target_2 = entry_price * 1.30
rr_ratio = (target_1 - entry_price) / stop_distance if stop_distance else np.nan

# Earnings proximity
next_earnings_date = None
if isinstance(calendar, dict):
    earnings_item = calendar.get("Earnings Date")
    if isinstance(earnings_item, list) and earnings_item:
        next_earnings_date = earnings_item[0]
    elif isinstance(earnings_item, (date, datetime)):
        next_earnings_date = earnings_item.date() if isinstance(earnings_item, datetime) else earnings_item
elif hasattr(calendar, "to_dict"):
    cal_dict = calendar.to_dict()
    earnings_item = cal_dict.get("Earnings Date")
    if isinstance(earnings_item, list) and earnings_item:
        next_earnings_date = earnings_item[0]

as_of_dt = date.fromisoformat(AS_OF_DATE)
earnings_days = None
if next_earnings_date:
    if isinstance(next_earnings_date, pd.Timestamp):
        next_earnings_date = next_earnings_date.date()
    earnings_days = (next_earnings_date - as_of_dt).days

if earnings_days is None:
    earnings_line = "✅ Clear"
elif earnings_days > 14:
    earnings_line = f"✅ Clear ({earnings_days} days away)"
else:
    earnings_line = f"⚠️ {earnings_days} days away"

if math.isnan(vol_ratio):
    vol_line = "N/A"
elif vol_ratio >= 1.5:
    vol_line = f"✅ {vol_ratio:.2f}x avg"
else:
    vol_line = f"❌ {vol_ratio:.2f}x avg"

options_text = "Options data not available"
try:
    options_dates = t.options
    if options_dates:
        nearest_expiry = options_dates[0]
        chain = t.option_chain(nearest_expiry)
        calls = chain.calls
        atm_strike = round(price / 5) * 5
        calls["strike_diff"] = (calls["strike"] - price).abs()
        atm_call = calls.sort_values("strike_diff").iloc[0]
        iv = to_float(atm_call.get("impliedVolatility"))
        if blended / price - 1 > 0.10 and not extended:
            strategy = f"Bull call spread or cash-secured put near ${buy_zone_low:,.0f} if willing to own shares"
        elif blended / price - 1 >= 0:
            strategy = f"Cash-secured put near the pivot (${buy_zone_low:,.0f}) is preferable to chasing; covered calls fit existing holders"
        else:
            strategy = "Protective put or bear put spread if hedging downside"
        options_text = (
            f"Nearest expiry {nearest_expiry}; ATM strike ≈ {fmt_money(float(atm_call['strike']), 0)} with implied volatility around {fmt_pct(iv, 1)}. "
            f"Historical IV percentile is not available from yfinance. Suggested strategy: {strategy}."
        )
except Exception:
    pass

methods = {"DCF": implied_price_dcf, "Relative": implied_price_rel}
most_bullish_method = max(methods, key=methods.get)
most_bearish_method = min(methods, key=methods.get)
upside = blended / price - 1
methods_agree = (implied_price_dcf - price) * (implied_price_rel - price) >= 0
cons_eps_growth = to_float(earnings_est.loc["+1y", "growth"]) if "+1y" in earnings_est.index else np.nan
cons_rev_growth = to_float(revenue_est.loc["+1y", "growth"]) if "+1y" in revenue_est.index else np.nan
positive_estimates = (not math.isnan(cons_eps_growth) and cons_eps_growth > 0) and (not math.isnan(cons_rev_growth) and cons_rev_growth > 0)

if upside > 0.10 and in_buy_zone and vol_ratio >= 1.5 and rr_ratio >= 2.0 and (earnings_days is None or earnings_days > 14) and positive_estimates and methods_agree:
    verdict = "🟢 BUY"
    confidence = "High"
elif upside < 0 or extended or (earnings_days is not None and earnings_days <= 14 and upside <= 0.10):
    verdict = "🔴 PASS"
    confidence = "Medium" if not methods_agree else "High"
else:
    verdict = "🟡 WATCH"
    confidence = "Medium" if methods_agree else "Low"

peer_rows = []
for p in peer_data:
    peer_rows.append(
        f"| {p['ticker']} | {fmt_mult(p['pe_fwd'])} | {fmt_mult(p['ev_rev'])} | {fmt_mult(p['ev_ebitda'])} | {fmt_pct(p['gross_margin'])} | {fmt_pct(p['rev_growth'])} |"
    )
peer_rows.append(
    f"| **Peer Median** | **{fmt_mult(raw_med_pe)}** | **{fmt_mult(raw_med_ev_rev)}** | **{fmt_mult(raw_med_ev_ebitda)}** | **{fmt_pct(peer_med_gross)}** | **{fmt_pct(peer_med_growth)}** |"
)
peer_rows.append(
    f"| **{TICKER}** | **{fmt_mult(info.get('forwardPE'))}** | **{fmt_mult(info.get('enterpriseToRevenue'))}** | **{fmt_mult(info.get('enterpriseToEbitda'))}** | **{fmt_pct(target_gross_margin)}** | **{fmt_pct(target_rev_growth)}** |"
)
peer_rows.append(
    f"| **Premium/Discount** | **{fmt_pct(pct_diff(to_float(info.get('forwardPE')), raw_med_pe))}** | **{fmt_pct(pct_diff(to_float(info.get('enterpriseToRevenue')), raw_med_ev_rev))}** | **{fmt_pct(pct_diff(to_float(info.get('enterpriseToEbitda')), raw_med_ev_ebitda))}** | **{fmt_pct(pct_diff(target_gross_margin, peer_med_gross))}** | **{fmt_pct(pct_diff(target_rev_growth, peer_med_growth))}** |"
)

sensitivity_rows = []
for i, (w, row) in enumerate(sensitivity):
    label = f"{w*100:.1f}%"
    if i == 0:
        label += " (W-1.0%)"
    elif i == 1:
        label += " (W-0.5%)"
    elif i == 2:
        label = f"**{w*100:.1f}% (Base)**"
    elif i == 3:
        label += " (W+0.5%)"
    else:
        label += " (W+1.0%)"
    cells = []
    for j, val in enumerate(row):
        cell = "N/A" if val is None else fmt_money(val, 0)
        if i == 2 and j == 2 and val is not None:
            cell = f"**{fmt_money(val, 0)}**"
        cells.append(cell)
    sensitivity_rows.append(f"| {label} | " + " | ".join(cells) + " |")

adjustment_note = "No premium/discount adjustment applied to peer medians."
if adjustment_reasons:
    adjustment_note = (
        f"Relative valuation applies a {(adjustment - 1) * 100:+.0f}% adjustment to raw peer medians because "
        + "; ".join(adjustment_reasons)
        + "."
    )

position_size_line = (
    f"Formula: Shares = (Account × 1%) ÷ ({fmt_money(entry_price)} − {fmt_money(stop_price)}) = (Account × 1%) ÷ {fmt_money(stop_distance)}; provide account size for exact sizing"
)
risk_per_trade_line = "1.0% of account value (e.g. $1,000 on a $100,000 account)"

verdict_text = (
    f"Blended valuation points to {fmt_money(blended)} versus the {last_hist_date} price of {fmt_money(price)}, implying {upside*100:.1f}% {'upside' if upside >= 0 else 'downside'}. "
    f"Consensus remains constructive (FY+1 revenue growth {fmt_pct(cons_rev_growth)}, EPS growth {fmt_pct(cons_eps_growth)}), but yfinance does not expose revision-history tables. "
    f"Technically, MSFT is {('inside' if in_buy_zone else 'below' if not extended else 'above')} the pivot-based buy zone with volume at {vol_ratio:.2f}x 20-day average, so timing is {'actionable now' if in_buy_zone else 'better on a confirmed breakout' if not extended else 'too extended right now'}.'"
)

if verdict == "🔴 PASS":
    verdict_text = verdict_text.replace(".'", ".")
else:
    verdict_text = verdict_text.replace(".'", ".")

report = f"""# Entry Decision: {TICKER} — {company_name}
**Date:** {AS_OF_DATE} | **Source:** Yahoo Finance via yfinance

## Headline
Blended fair value ≈ {fmt_money(blended)} vs current {fmt_money(price)} → {upside*100:.1f}% {'upside' if upside >= 0 else 'downside'}.
Most bullish method: {most_bullish_method} at {fmt_money(methods[most_bullish_method])}. Most bearish: {most_bearish_method} at {fmt_money(methods[most_bearish_method])}.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | {fmt_money(implied_price_dcf)} | 50% | WACC {fmt_pct(wacc)}, terminal g {fmt_pct(g_terminal)} |
| Relative | {fmt_money(implied_price_rel)} | 50% | Median of {len(peer_data)} peers, adjusted by {(adjustment - 1) * 100:+.0f}% |
| SOTP | N/A | — | No segment data in yfinance; skipped per skill |
| **Blended** | **{fmt_money(blended)}** | **100%** | |

**vs Current Price ({fmt_money(price)}):** {upside*100:+.1f}% {'upside' if upside >= 0 else 'downside'}

## DCF Build

### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | {fmt_pct(y1_growth)} | {y1_growth_source} |
| Revenue growth Y5 | {fmt_pct(growth_path[-1])} | Faded to near-terminal |
| Terminal growth | {fmt_pct(g_terminal)} | Long-run GDP |
| EBIT margin | {fmt_pct(ebit_margin)} | 3yr median |
| D&A % of revenue | {fmt_pct(da_pct)} | 3yr median |
| CapEx % of revenue | {fmt_pct(capex_pct)} | 3yr median |
| WACC | {fmt_pct(wacc)} | CAPM (rf={fmt_pct(rf)}, β={beta:.2f}, ERP=5.5%) |
| Risk-free rate | {fmt_pct(rf)} | {rf_source} |
| Cost of equity | {fmt_pct(ke)} | CAPM |
| Cost of debt | {fmt_pct(kd)} | Effective rate |
| Tax rate | {fmt_pct(tax_rate)} | 3yr median effective |

### 5-Year FCFF Projection ($M)
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|
{chr(10).join(f"| {row['year']} | {fmt_m(row['revenue'])} | {fmt_m(row['ebit'])} | {fmt_m(row['nopat'])} | {fmt_m(row['da'])} | {fmt_m(row['capex'])} | {fmt_m(row['nwc'])} | {fmt_m(row['fcff'])} |" for row in projection_rows)}

### EV-to-Equity Bridge ($M)
| Component | Value |
|---|---|
| PV of FCFF | {fmt_m(pv_fcff)} |
| PV of Terminal Value | {fmt_m(pv_tv)} |
| Terminal Value % of EV | {terminal_value_pct*100:.1f}% |
| Enterprise Value | {fmt_m(ev)} |
| + Cash | {fmt_m(cash)} |
| − Total Debt | {fmt_m(total_debt)} |
| Equity Value | {fmt_m(equity_value)} |
| ÷ Shares Outstanding | {shares_out/1_000_000:,.1f}M |
| **Implied Price** | **{fmt_money(implied_price_dcf)}** |

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
{chr(10).join(peer_rows)}

{adjustment_note}

## Sensitivity Matrix (Implied Share Price)
| WACC ↓ \\ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
{chr(10).join(sensitivity_rows)}

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | −1% | 3.0% | {fmt_money(bull_price)} | {bull_price/price - 1:+.1%} |
| 📊 Base | — | — | — | 2.5% | {fmt_money(base_price)} | {base_price/price - 1:+.1%} |
| 🐻 Bear | −3% | −2% | +1% | 1.5% | {fmt_money(bear_price)} | {bear_price/price - 1:+.1%} |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | {fmt_money(price)} |
| Buy Zone | {fmt_money(buy_zone_low)} – {fmt_money(buy_zone_high)} |
| In Buy Zone? | {entry_status} |
| Stop Loss | {fmt_money(stop_price)} ({-stop_pct*100:.1f}% from entry) |
| Position Size | {position_size_line} |
| Risk Per Trade | {risk_per_trade_line} |
| Target 1 (+15%) | {fmt_money(target_1)} |
| Target 2 (+30%) | {fmt_money(target_2)} |
| Reward/Risk | {rr_ratio:.2f}:1 |
| Earnings Proximity | {earnings_line} |
| Volume Confirmation | {vol_line} |

## Options Strategy
{options_text}

## Verdict
**{verdict}**
**Confidence:** {confidence}

{verdict_text}

## Key Risks
1. Terminal value still drives {terminal_value_pct*100:.1f}% of DCF EV, so WACC/terminal-growth assumptions can move fair value materially.
2. Microsoft's premium multiple depends on sustained Azure and AI monetization; any cloud deceleration or heavier AI capex burden could compress margins and valuation.
3. Technical timing risk remains real because the stock is {('within' if in_buy_zone else 'outside')} the pivot buy zone and current breakout volume is only {vol_ratio:.2f}x 20-day average.
4. Higher long-end Treasury yields or a rotation out of mega-cap software could pressure both the DCF discount rate and peer multiples simultaneously.

## Caveats
- TTM data may lag real-time; peer multiples reflect current market sentiment
- DCF sensitivity table matters more than the point estimate
- yfinance data is unofficial; cross-check any decision with primary SEC filings
- Not financial advice — research and educational purposes only
"""

REPORT_PATH.write_text(report)

output = {
    "ticker": TICKER,
    "company_name": company_name,
    "as_of_date": AS_OF_DATE,
    "last_price_date": last_hist_date,
    "price": clean_scalar(price),
    "rf": clean_scalar(rf),
    "wacc": clean_scalar(wacc),
    "beta": clean_scalar(beta),
    "tax_rate": clean_scalar(tax_rate),
    "ebit_margin": clean_scalar(ebit_margin),
    "da_pct": clean_scalar(da_pct),
    "capex_pct": clean_scalar(capex_pct),
    "nwc_pct": clean_scalar(nwc_pct),
    "implied_price_dcf": clean_scalar(implied_price_dcf),
    "implied_price_relative": clean_scalar(implied_price_rel),
    "blended_price": clean_scalar(blended),
    "bull_price": clean_scalar(bull_price),
    "bear_price": clean_scalar(bear_price),
    "buy_zone_low": clean_scalar(buy_zone_low),
    "buy_zone_high": clean_scalar(buy_zone_high),
    "entry_status": entry_status,
    "verdict": verdict,
    "confidence": confidence,
    "adjustment_factor": clean_scalar(adjustment),
    "adjustment_reasons": adjustment_reasons,
    "peer_tickers": [p["ticker"] for p in peer_data],
    "growth_cap_flag": growth_cap_flag,
}
JSON_PATH.write_text(json.dumps(output, indent=2))

print(f"Wrote report to {REPORT_PATH}")
print(f"Wrote data to {JSON_PATH}")
print(json.dumps(output, indent=2))
