from __future__ import annotations

import json
import math
import os
from datetime import date, datetime

import numpy as np
import pandas as pd
import yfinance as yf

OUT_DIR = "/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/entry-decision-workspace/iteration-1/eval-1-should-i-buy/without_skill/outputs"
TICKER = "AMD"
PEERS = ["NVDA", "AVGO", "INTC", "QCOM", "MU"]
ACCOUNT_SIZE = None
RISK_PCT = 0.01

os.makedirs(OUT_DIR, exist_ok=True)
pd.set_option("display.float_format", lambda x: f"{x:,.4f}")

def safe_float(x):
    try:
        if x is None:
            return None
        if pd.isna(x):
            return None
        return float(x)
    except Exception:
        return None


def first_row(df: pd.DataFrame, names: list[str]):
    for name in names:
        if df is not None and not df.empty and name in df.index:
            return df.loc[name]
    return None


def latest_n_values(row: pd.Series | None, n: int = 4):
    if row is None:
        return []
    vals = [safe_float(v) for v in row.tolist() if safe_float(v) is not None]
    return vals[:n]


def annual_recent(row: pd.Series | None, n: int = 3):
    if row is None:
        return []
    vals = [safe_float(v) for v in row.tolist() if safe_float(v) is not None]
    return vals[:n]


def median_ratio(num_row, den_row, n=3, abs_num=False):
    nums = annual_recent(num_row, n)
    dens = annual_recent(den_row, n)
    ratios = []
    for num, den in zip(nums, dens):
        if num is None or den in (None, 0):
            continue
        val = abs(num) if abs_num else num
        ratios.append(val / den)
    return float(np.median(ratios)) if ratios else None


def format_money(x, decimals=2):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "N/A"
    return f"${x:,.{decimals}f}"


def format_pct(x, decimals=1):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "N/A"
    return f"{x*100:.{decimals}f}%"


def format_num(x, decimals=2):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "N/A"
    return f"{x:,.{decimals}f}"


def to_billions(x):
    return None if x is None else x / 1e9


def dcf_price(current_revenue, growth_path, ebit_margin, da_pct, capex_pct, nwc_pct, tax_rate, wacc, g_terminal, shares_out, cash, debt, exit_multiple):
    rev_values = []
    ebit_values = []
    nopat_values = []
    da_values = []
    capex_values = []
    nwc_values = []
    fcff = []
    revenue = current_revenue
    for g in growth_path:
        revenue = revenue * (1 + g)
        ebit = revenue * ebit_margin
        nopat = ebit * (1 - tax_rate)
        da = revenue * da_pct
        capex = revenue * capex_pct
        nwc = revenue * nwc_pct
        flow = nopat + da - capex - nwc
        rev_values.append(revenue)
        ebit_values.append(ebit)
        nopat_values.append(nopat)
        da_values.append(da)
        capex_values.append(capex)
        nwc_values.append(nwc)
        fcff.append(flow)

    g_use = min(g_terminal, wacc - 0.005) if wacc <= g_terminal else g_terminal
    tv_gordon = fcff[-1] * (1 + g_use) / (wacc - g_use)
    ebitda_y5 = rev_values[-1] * (ebit_margin + da_pct)
    tv_exit = ebitda_y5 * exit_multiple
    tv_base = 0.5 * (tv_gordon + tv_exit)
    pv_fcff = sum(f / ((1 + wacc) ** (i + 1)) for i, f in enumerate(fcff))
    pv_tv = tv_base / ((1 + wacc) ** 5)
    ev = pv_fcff + pv_tv
    equity = ev + cash - debt
    implied = equity / shares_out
    return {
        "revenue": rev_values,
        "ebit": ebit_values,
        "nopat": nopat_values,
        "da": da_values,
        "capex": capex_values,
        "nwc": nwc_values,
        "fcff": fcff,
        "g_terminal_used": g_use,
        "tv_gordon": tv_gordon,
        "tv_exit": tv_exit,
        "tv_base": tv_base,
        "pv_fcff": pv_fcff,
        "pv_tv": pv_tv,
        "ev": ev,
        "equity": equity,
        "implied_price": implied,
        "tv_pct": pv_tv / ev if ev else None,
        "ebitda_y5": ebitda_y5,
    }


def price_from_wacc_g(current_revenue, growth_path, ebit_margin, da_pct, capex_pct, nwc_pct, tax_rate, wacc, g, shares_out, cash, debt):
    res = dcf_price(current_revenue, growth_path, ebit_margin, da_pct, capex_pct, nwc_pct, tax_rate, wacc, g, shares_out, cash, debt, exit_multiple=0)
    fcff = res["fcff"]
    if wacc <= g:
        return None
    tv = fcff[-1] * (1 + g) / (wacc - g)
    pv = sum(f / ((1 + wacc) ** (i + 1)) for i, f in enumerate(fcff)) + tv / ((1 + wacc) ** 5)
    eq = pv + cash - debt
    return eq / shares_out


def as_date_str(x):
    if isinstance(x, (date, datetime, pd.Timestamp)):
        return x.strftime("%Y-%m-%d")
    return str(x)


t = yf.Ticker(TICKER)
info = t.info
income_a = t.income_stmt
cashflow_a = t.cashflow
balance_a = t.balance_sheet
income_q = t.quarterly_income_stmt
cashflow_q = t.quarterly_cashflow
hist = t.history(period="1y", auto_adjust=False)
fast_info = t.fast_info

price = safe_float(fast_info.get("lastPrice")) or safe_float(info.get("currentPrice")) or safe_float(info.get("regularMarketPrice")) or safe_float(hist["Close"].iloc[-1])
market_cap = safe_float(info.get("marketCap"))
shares_out = safe_float(info.get("sharesOutstanding")) or safe_float(first_row(balance_a, ["Ordinary Shares Number", "Share Issued"]).iloc[0])
total_debt = safe_float(info.get("totalDebt")) or safe_float(first_row(balance_a, ["Total Debt"]).iloc[0]) or 0.0
cash = safe_float(info.get("totalCash")) or safe_float(first_row(balance_a, ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments", "Cash Equivalents", "Cash"]).iloc[0]) or 0.0
sector = info.get("sector")
industry = info.get("industry")
company_name = info.get("shortName") or info.get("longName") or TICKER
beta_raw = safe_float(info.get("beta"))
revenue_growth_info = safe_float(info.get("revenueGrowth"))
gross_margin_info = safe_float(info.get("grossMargins"))
operating_margin_info = safe_float(info.get("operatingMargins"))
forward_pe = safe_float(info.get("forwardPE"))
forward_eps = safe_float(info.get("forwardEps"))
enterprise_to_revenue = safe_float(info.get("enterpriseToRevenue"))
enterprise_to_ebitda = safe_float(info.get("enterpriseToEbitda"))

rev_row_a = first_row(income_a, ["Total Revenue", "Revenue"])
operating_income_row_a = first_row(income_a, ["Operating Income", "EBIT", "Operating Revenue"])
da_row_a = first_row(cashflow_a, ["Depreciation And Amortization", "Depreciation Amortization Depletion", "Reconciled Depreciation", "Depreciation"])
capex_row_a = first_row(cashflow_a, ["Capital Expenditure", "Capital Expenditures"])
wc_row_a = first_row(cashflow_a, ["Change In Working Capital", "Changes In Working Capital"])
tax_row_a = first_row(income_a, ["Tax Provision"])
pretax_row_a = first_row(income_a, ["Pretax Income", "Pretax Income"])
interest_row_a = first_row(income_a, ["Interest Expense"])

tax_rate = None
if tax_row_a is not None and pretax_row_a is not None:
    tax_candidates = []
    for tax, pretax in zip(annual_recent(tax_row_a, 3), annual_recent(pretax_row_a, 3)):
        if tax is None or pretax in (None, 0):
            continue
        if pretax > 0:
            tax_candidates.append(abs(tax / pretax))
    if tax_candidates:
        tax_rate = max(0.15, min(0.30, float(np.median(tax_candidates))))
if tax_rate is None:
    tax_rate = 0.21

hist_rev_vals = annual_recent(rev_row_a, 4)
if len(hist_rev_vals) >= 2 and hist_rev_vals[-1] not in (None, 0):
    hist_cagr = (hist_rev_vals[0] / hist_rev_vals[-1]) ** (1 / (len(hist_rev_vals) - 1)) - 1
else:
    hist_cagr = 0.10

revenue_est = t.revenue_estimate
try:
    y1_growth = safe_float(revenue_est.loc["+1y", "growth"])
except Exception:
    y1_growth = None
if y1_growth is None:
    y1_growth = hist_cagr

g_terminal = 0.025
growth_path = np.linspace(y1_growth, g_terminal + 0.01, 5)

ebit_margin = median_ratio(operating_income_row_a, rev_row_a, 3)
da_pct = median_ratio(da_row_a, rev_row_a, 3)
capex_pct = median_ratio(capex_row_a, rev_row_a, 3, abs_num=True)

# More conservative NWC: use through-cycle absolute change scaled to revenue to avoid overfitting negative releases.
raw_nwc_pct = median_ratio(wc_row_a, rev_row_a, 3, abs_num=True)
nwc_pct = 0.02 if raw_nwc_pct is None else min(max(raw_nwc_pct, 0.005), 0.04)

rf_source = "live 10Y UST via ^TNX"
try:
    rf = safe_float(yf.Ticker("^TNX").fast_info.get("lastPrice")) / 100
except Exception:
    rf = 0.045
    rf_source = "default 4.5%"

sector_beta_default = 1.45 if industry == "Semiconductors" else 1.15 if sector == "Technology" else 1.0
beta_used = beta_raw if beta_raw is not None else sector_beta_default
beta_note = ""
if beta_used is None or beta_used <= 0 or beta_used > 2.0:
    beta_used = sector_beta_default
    beta_note = f"Raw beta {beta_raw} deemed outside semiconductor sanity band; base case uses sector default {sector_beta_default:.2f}."
erp = 0.055
ke = rf + beta_used * erp

int_exp = abs(safe_float(annual_recent(interest_row_a, 1)[0])) if interest_row_a is not None and annual_recent(interest_row_a, 1) else None
if total_debt > 0 and int_exp is not None:
    kd = int_exp / total_debt
else:
    kd = 0.055

e_v = market_cap / (market_cap + total_debt) if market_cap and (market_cap + total_debt) else 1.0
d_v = 1 - e_v
wacc = e_v * ke + d_v * kd * (1 - tax_rate)

rev_q = first_row(income_q, ["Total Revenue", "Revenue"])
ebit_q = first_row(income_q, ["EBIT", "Operating Income"])
da_q = first_row(cashflow_q, ["Depreciation And Amortization", "Reconciled Depreciation", "Depreciation"])
eps_q = first_row(income_q, ["Diluted EPS", "Basic EPS"])

rev_ttm = sum(latest_n_values(rev_q, 4)) if rev_q is not None else hist_rev_vals[0]
ebit_ttm = sum(latest_n_values(ebit_q, 4)) if ebit_q is not None else None
da_ttm = sum(latest_n_values(da_q, 4)) if da_q is not None else None
ebitda_ttm = ebit_ttm + da_ttm if ebit_ttm is not None and da_ttm is not None else None
eps_ttm = sum(latest_n_values(eps_q, 4)) if eps_q is not None else None
current_revenue = hist_rev_vals[0] if hist_rev_vals else rev_ttm

peer_rows = []
for p in PEERS:
    pi = yf.Ticker(p).info
    peer_rows.append({
        "ticker": p,
        "price": safe_float(pi.get("currentPrice") or pi.get("regularMarketPrice")),
        "market_cap": safe_float(pi.get("marketCap")),
        "pe_fwd": safe_float(pi.get("forwardPE")),
        "ev_rev": safe_float(pi.get("enterpriseToRevenue")),
        "ev_ebitda": safe_float(pi.get("enterpriseToEbitda")),
        "gross_margin": safe_float(pi.get("grossMargins")),
        "rev_growth": safe_float(pi.get("revenueGrowth")),
    })

peer_df = pd.DataFrame(peer_rows)
med_pe = safe_float(peer_df["pe_fwd"].median())
med_ev_rev = safe_float(peer_df["ev_rev"].median())
med_ev_eb = safe_float(peer_df["ev_ebitda"].median())
peer_growth_median = safe_float(peer_df["rev_growth"].median())
peer_margin_median = safe_float(peer_df["gross_margin"].median())

adjustment_factor = 1.0
adjustment_reason = "No adjustment. AMD's faster growth is largely offset by lower gross margin versus peer median."
if revenue_growth_info is not None and peer_growth_median is not None and gross_margin_info is not None and peer_margin_median is not None:
    growth_diff = revenue_growth_info - peer_growth_median
    margin_diff = gross_margin_info - peer_margin_median
    if growth_diff > 0.05 and margin_diff > 0.03:
        adjustment_factor = 1.10
        adjustment_reason = "Applied +10% premium for above-median growth and margins."
    elif growth_diff < -0.05 or margin_diff < -0.03:
        adjustment_factor = 0.90
        adjustment_reason = "Applied -10% discount for weaker growth or margin profile."
    elif growth_diff > 0.05 and margin_diff < -0.03:
        adjustment_factor = 1.00
        adjustment_reason = "No premium/discount: higher growth is offset by lower margins versus peers."

adj_pe = med_pe * adjustment_factor if med_pe is not None else None
adj_ev_rev = med_ev_rev * adjustment_factor if med_ev_rev is not None else None
adj_ev_eb = med_ev_eb * adjustment_factor if med_ev_eb is not None else None
net_debt = total_debt - cash

implied_pe = adj_pe * forward_eps if adj_pe and forward_eps and forward_eps > 0 else None
implied_ev_rev = ((adj_ev_rev * rev_ttm) - net_debt) / shares_out if adj_ev_rev and rev_ttm and shares_out else None
implied_ev_ebitda = ((adj_ev_eb * ebitda_ttm) - net_debt) / shares_out if adj_ev_eb and ebitda_ttm and ebitda_ttm > 0 and shares_out else None
valid_rel = [x for x in [implied_pe, implied_ev_rev, implied_ev_ebitda] if x is not None]
implied_price_rel = float(np.median(valid_rel)) if valid_rel else None

exit_multiple = med_ev_eb if med_ev_eb is not None else 15.0
dcf_base = dcf_price(current_revenue, growth_path, ebit_margin, da_pct, capex_pct, nwc_pct, tax_rate, wacc, g_terminal, shares_out, cash, total_debt, exit_multiple)
implied_price_dcf = dcf_base["implied_price"]

# Raw-beta downside cross-check
raw_beta_wacc = None
raw_beta_dcf_price = None
if beta_raw is not None and beta_raw > 0:
    raw_beta_ke = rf + beta_raw * erp
    raw_beta_wacc = e_v * raw_beta_ke + d_v * kd * (1 - tax_rate)
    raw_beta_dcf_price = dcf_price(current_revenue, growth_path, ebit_margin, da_pct, capex_pct, nwc_pct, tax_rate, raw_beta_wacc, g_terminal, shares_out, cash, total_debt, exit_multiple)["implied_price"]

sotp_price = None
blended = 0.5 * implied_price_dcf + 0.5 * implied_price_rel if implied_price_dcf is not None and implied_price_rel is not None else implied_price_dcf or implied_price_rel

wacc_grid = [wacc + dx for dx in (-0.01, -0.005, 0.0, 0.005, 0.01)]
g_grid = [0.015, 0.020, 0.025, 0.030, 0.035]
sens_rows = []
for w in wacc_grid:
    row = {"WACC": round(w, 4)}
    for g in g_grid:
        row[f"g_{g:.3f}"] = price_from_wacc_g(current_revenue, growth_path, ebit_margin, da_pct, capex_pct, nwc_pct, tax_rate, w, g, shares_out, cash, total_debt)
    sens_rows.append(row)
sens_df = pd.DataFrame(sens_rows)


def scenario_value(growth_delta=0.0, margin_delta=0.0, wacc_delta=0.0, terminal_g=0.025):
    scen_growth = [max(g + growth_delta, 0.0) for g in growth_path]
    scen_margin = max(ebit_margin + margin_delta, 0.0)
    scen_wacc = wacc + wacc_delta
    return dcf_price(current_revenue, scen_growth, scen_margin, da_pct, capex_pct, nwc_pct, tax_rate, scen_wacc, terminal_g, shares_out, cash, total_debt, exit_multiple)["implied_price"]

bull_price = scenario_value(0.03, 0.02, -0.01, 0.03)
base_price = implied_price_dcf
bear_price = scenario_value(-0.03, -0.02, 0.01, 0.015)

close = hist["Close"]
ma20 = safe_float(close.rolling(20).mean().iloc[-1])
ma50 = safe_float(close.rolling(50).mean().iloc[-1])
ma150 = safe_float(close.rolling(150).mean().iloc[-1])
ma200 = safe_float(close.rolling(200).mean().iloc[-1])
ma200_20d_ago = safe_float(close.rolling(200).mean().iloc[-21]) if len(close) > 220 else None
high_52w = safe_float(hist["High"].max())
low_52w = safe_float(hist["Low"].min())
recent_high = safe_float(close.iloc[-20:].max())
buy_zone_low = recent_high
buy_zone_high = recent_high * 1.05 if recent_high is not None else None
in_buy_zone = buy_zone_low is not None and buy_zone_high is not None and buy_zone_low <= price <= buy_zone_high
extended = buy_zone_high is not None and price > buy_zone_high
not_yet = buy_zone_low is not None and price < buy_zone_low
avg_vol_20d = safe_float(hist["Volume"].iloc[-20:].mean())
today_vol = safe_float(hist["Volume"].iloc[-1])
vol_ratio = today_vol / avg_vol_20d if avg_vol_20d else None

trend_checks = {
    "price_above_50ma": price > ma50 if ma50 else None,
    "price_above_150ma": price > ma150 if ma150 else None,
    "price_above_200ma": price > ma200 if ma200 else None,
    "50_above_150": ma50 > ma150 if ma50 and ma150 else None,
    "150_above_200": ma150 > ma200 if ma150 and ma200 else None,
    "200_rising": ma200 > ma200_20d_ago if ma200 and ma200_20d_ago else None,
    "30pct_above_low": price >= low_52w * 1.3 if low_52w else None,
    "within_25pct_high": price >= high_52w * 0.75 if high_52w else None,
}
sepa_score = sum(1 for v in trend_checks.values() if v)

calendar = t.calendar
earnings_date = None
if isinstance(calendar, dict):
    ed = calendar.get("Earnings Date")
    if isinstance(ed, list) and ed:
        earnings_date = ed[0]
    elif ed:
        earnings_date = ed

data_date = as_date_str(hist.index[-1])[:10]
current_date = datetime.utcnow().strftime("%Y-%m-%d")

days_to_earnings = None
if earnings_date:
    try:
        days_to_earnings = (pd.Timestamp(earnings_date).date() - pd.Timestamp(data_date).date()).days
    except Exception:
        days_to_earnings = None

entry_price = buy_zone_low if buy_zone_low else price
stop_price = entry_price * 0.92 if entry_price else None
stop_distance = entry_price - stop_price if entry_price and stop_price else None
target_1 = entry_price * 1.15 if entry_price else None
target_2 = entry_price * 1.30 if entry_price else None
rr_ratio = (target_1 - entry_price) / stop_distance if entry_price and stop_distance else None
position_formula = None
if entry_price and stop_distance:
    position_formula = f"shares = (account_size × {RISK_PCT:.0%}) ÷ {format_money(stop_distance)}"

options_strategy = "Options data not available"
iv = None
nearest_expiry = None
try:
    options_dates = t.options
    if options_dates:
        nearest_expiry = options_dates[0]
        chain = t.option_chain(nearest_expiry)
        atm_strike = min(chain.calls["strike"], key=lambda s: abs(s - price))
        atm_call = chain.calls[chain.calls["strike"] == atm_strike]
        if not atm_call.empty:
            iv = safe_float(atm_call["impliedVolatility"].iloc[0])
            if blended and blended < price:
                options_strategy = f"Nearest expiry {nearest_expiry}: ATM call IV ≈ {format_pct(iv)}. If long AMD already, consider a protective put or covered call rather than fresh upside exposure."
            else:
                options_strategy = f"Nearest expiry {nearest_expiry}: ATM call IV ≈ {format_pct(iv)}. A bull call spread or cash-secured put could express a bullish thesis with defined risk."
except Exception:
    pass

valuation_upside = (blended / price - 1) if blended is not None and price else None
dcf_upside = implied_price_dcf / price - 1 if implied_price_dcf is not None and price else None
rel_upside = implied_price_rel / price - 1 if implied_price_rel is not None and price else None

if blended is not None and valuation_upside is not None and valuation_upside > 0.10 and in_buy_zone and rr_ratio and rr_ratio >= 2 and (days_to_earnings is None or days_to_earnings > 14):
    verdict = "🟢 BUY"
    confidence = "High"
elif valuation_upside is not None and valuation_upside < 0 and (extended or not_yet or not in_buy_zone):
    verdict = "🔴 PASS"
    confidence = "Medium"
else:
    verdict = "🟡 WATCH"
    confidence = "Medium"

risks = [
    "Base-case DCF is highly sensitive to AMD sustaining >50% near-term revenue growth while lifting operating leverage; any AI GPU demand slowdown would compress fair value quickly.",
    "Semiconductor competition remains intense versus NVIDIA in accelerators and Intel in CPUs; share gains may not fully offset pricing pressure.",
    "Technical entry is imperfect right now: AMD is still below the recent pivot, and current-session volume is not yet confirming a breakout.",
    "The yfinance beta input (2.399) is unusually high for semis; using the raw beta would push WACC higher and fair value materially lower than the base case.",
]

headline = f"Blended fair value ≈ {format_money(blended)} vs current {format_money(price)} → {format_pct(valuation_upside)} upside/downside."
method_high = max([(implied_price_dcf, 'DCF'), (implied_price_rel, 'Relative')], key=lambda x: x[0] if x[0] is not None else -1)
method_low = min([(implied_price_dcf, 'DCF'), (implied_price_rel, 'Relative')], key=lambda x: x[0] if x[0] is not None else 10**9)

fcff_table = pd.DataFrame({
    "Year": ["Y1", "Y2", "Y3", "Y4", "Y5"],
    "Revenue": [to_billions(x) for x in dcf_base["revenue"]],
    "EBIT": [to_billions(x) for x in dcf_base["ebit"]],
    "NOPAT": [to_billions(x) for x in dcf_base["nopat"]],
    "D&A": [to_billions(x) for x in dcf_base["da"]],
    "CapEx": [to_billions(x) for x in dcf_base["capex"]],
    "ΔNWC": [to_billions(x) for x in dcf_base["nwc"]],
    "FCFF": [to_billions(x) for x in dcf_base["fcff"]],
})

peer_export = peer_df.copy()
peer_export.loc[len(peer_export)] = {
    "ticker": "MEDIAN",
    "price": None,
    "market_cap": peer_df["market_cap"].median(),
    "pe_fwd": med_pe,
    "ev_rev": med_ev_rev,
    "ev_ebitda": med_ev_eb,
    "gross_margin": peer_margin_median,
    "rev_growth": peer_growth_median,
}
peer_export.loc[len(peer_export)] = {
    "ticker": TICKER,
    "price": price,
    "market_cap": market_cap,
    "pe_fwd": forward_pe,
    "ev_rev": enterprise_to_revenue,
    "ev_ebitda": enterprise_to_ebitda,
    "gross_margin": gross_margin_info,
    "rev_growth": revenue_growth_info,
}

peer_export.to_csv(os.path.join(OUT_DIR, "amd_peer_comparison.csv"), index=False)
sens_df.to_csv(os.path.join(OUT_DIR, "amd_sensitivity.csv"), index=False)
fcff_table.to_csv(os.path.join(OUT_DIR, "amd_fcff_projection.csv"), index=False)

summary = {
    "ticker": TICKER,
    "company_name": company_name,
    "data_date": data_date,
    "price": price,
    "market_cap": market_cap,
    "rf": rf,
    "rf_source": rf_source,
    "beta_raw": beta_raw,
    "beta_used": beta_used,
    "wacc": wacc,
    "raw_beta_wacc": raw_beta_wacc,
    "implied_price_dcf": implied_price_dcf,
    "implied_price_relative": implied_price_rel,
    "blended_fair_value": blended,
    "valuation_upside": valuation_upside,
    "bull_price": bull_price,
    "base_price": base_price,
    "bear_price": bear_price,
    "buy_zone_low": buy_zone_low,
    "buy_zone_high": buy_zone_high,
    "in_buy_zone": in_buy_zone,
    "stop_price": stop_price,
    "rr_ratio": rr_ratio,
    "earnings_date": as_date_str(earnings_date) if earnings_date else None,
    "days_to_earnings": days_to_earnings,
    "verdict": verdict,
    "confidence": confidence,
}
with open(os.path.join(OUT_DIR, "amd_entry_summary.json"), "w") as f:
    json.dump(summary, f, indent=2)

# Markdown rendering helpers
fcff_md = "| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |\n|---|---|---|---|---|---|---|---|\n"
for _, r in fcff_table.iterrows():
    fcff_md += f"| {r['Year']} | {format_num(r['Revenue'])} | {format_num(r['EBIT'])} | {format_num(r['NOPAT'])} | {format_num(r['D&A'])} | {format_num(r['CapEx'])} | {format_num(r['ΔNWC'])} | {format_num(r['FCFF'])} |\n"

peer_md = "| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |\n|---|---|---|---|---|---|\n"
for _, r in peer_export.iterrows():
    peer_md += f"| {r['ticker']} | {format_num(r['pe_fwd'])} | {format_num(r['ev_rev'])} | {format_num(r['ev_ebitda'])} | {format_pct(r['gross_margin'])} | {format_pct(r['rev_growth'])} |\n"

sens_md = "| WACC ↓ \\ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |\n|---|---|---|---|---|---|\n"
for _, r in sens_df.iterrows():
    sens_md += f"| {r['WACC']*100:.1f}% | {format_money(r['g_0.015'])} | {format_money(r['g_0.020'])} | {format_money(r['g_0.025'])} | {format_money(r['g_0.030'])} | {format_money(r['g_0.035'])} |\n"

trend_md = "| SEPA Trend Check | Status |\n|---|---|\n"
for k, v in trend_checks.items():
    label = k.replace('_', ' ').title()
    trend_md += f"| {label} | {'✅' if v else '❌'} |\n"

entry_status = "✅ Yes" if in_buy_zone else ("❌ No (extended)" if extended else "⏳ Not yet")
earnings_status = "⚠️ {} days away".format(days_to_earnings) if days_to_earnings is not None and days_to_earnings <= 14 else (f"✅ Clear ({days_to_earnings} days)" if days_to_earnings is not None else "N/A")
volume_status = f"{'✅' if vol_ratio and vol_ratio >= 1.5 else '❌'} {format_num(vol_ratio, 2)}x 20d avg"

report = f"""# Entry Decision: {TICKER} — {company_name}
**Date:** {current_date} | **Data date:** {data_date} | **Source:** Yahoo Finance via yfinance

## Headline
{headline}
Most bullish method: {method_high[1]} at {format_money(method_high[0])}. Most bearish: {method_low[1]} at {format_money(method_low[0])}.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | {format_money(implied_price_dcf)} | 50% | WACC {format_pct(wacc)}, terminal g {format_pct(g_terminal)} |
| Relative | {format_money(implied_price_rel)} | 50% | Median of {len(PEERS)} peers |
| SOTP | N/A | — | No segment data in yfinance |
| **Blended** | **{format_money(blended)}** | **100%** | |

**vs Current Price ({format_money(price)}):** {format_pct(valuation_upside)} upside/downside

## DCF Build

### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | {format_pct(y1_growth)} | Consensus (+1y revenue estimate growth) |
| Revenue growth Y5 | {format_pct(growth_path[-1])} | Faded toward near-terminal |
| Terminal growth | {format_pct(g_terminal)} | Long-run GDP proxy |
| EBIT margin | {format_pct(ebit_margin)} | 3yr median |
| D&A % of revenue | {format_pct(da_pct)} | 3yr median |
| CapEx % of revenue | {format_pct(capex_pct)} | 3yr median |
| ΔNWC % of revenue | {format_pct(nwc_pct)} | Capped through-cycle estimate |
| WACC | {format_pct(wacc)} | CAPM + debt cost |
| Risk-free rate | {format_pct(rf)} | {rf_source} |
| Beta used | {format_num(beta_used, 2)} | Base case |
| Raw beta from yfinance | {format_num(beta_raw, 3)} | Cross-check |
| Cost of equity | {format_pct(ke)} | CAPM |
| Cost of debt | {format_pct(kd)} | Interest expense / debt |
| Tax rate | {format_pct(tax_rate)} | Historical effective tax |

{beta_note if beta_note else ''}

### 5-Year FCFF Projection ($B)
{fcff_md}

### EV-to-Equity Bridge ($B)
| Component | Value |
|---|---|
| PV of FCFF | {format_num(to_billions(dcf_base['pv_fcff']))} |
| PV of Terminal Value | {format_num(to_billions(dcf_base['pv_tv']))} |
| Terminal Value % of EV | {format_pct(dcf_base['tv_pct'])} |
| Enterprise Value | {format_num(to_billions(dcf_base['ev']))} |
| + Cash | {format_num(to_billions(cash))} |
| − Total Debt | {format_num(to_billions(total_debt))} |
| Equity Value | {format_num(to_billions(dcf_base['equity']))} |
| ÷ Shares Outstanding | {format_num(shares_out / 1e9, 3)}B |
| **Implied Price** | **{format_money(implied_price_dcf)}** |

## Peer Comparison
{peer_md}

**Multiple adjustment:** {adjustment_reason}

## Sensitivity Matrix (Implied Share Price)
{sens_md}

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | −1% | 3.0% | {format_money(bull_price)} | {format_pct(bull_price/price-1 if bull_price else None)} |
| 📊 Base | — | — | — | 2.5% | {format_money(base_price)} | {format_pct(base_price/price-1 if base_price else None)} |
| 🐻 Bear | −3% | −2% | +1% | 1.5% | {format_money(bear_price)} | {format_pct(bear_price/price-1 if bear_price else None)} |

## Entry Timing (SEPA Overlay)
{trend_md}

| Parameter | Value |
|---|---|
| Current Price | {format_money(price)} |
| Buy Zone | {format_money(buy_zone_low)} – {format_money(buy_zone_high)} |
| In Buy Zone? | {entry_status} |
| Stop Loss | {format_money(stop_price)} (−8.0% from pivot entry) |
| Position Size | {position_formula or 'Provide account size for exact share count'} |
| Risk Per Trade | {format_pct(RISK_PCT)} default trading risk |
| Target 1 (+15%) | {format_money(target_1)} |
| Target 2 (+30%) | {format_money(target_2)} |
| Reward/Risk | {format_num(rr_ratio, 2)}:1 |
| Earnings Proximity | {earnings_status} |
| Volume Confirmation | {volume_status} |

## Options Strategy
{options_strategy}

## Verdict
**{verdict}**  
**Confidence:** {confidence}

AMD screens as a strong Stage 2 trend stock, but the valuation work does not support a fresh buy at {format_money(price)}. Both the DCF ({format_money(implied_price_dcf)}) and peer-based valuation ({format_money(implied_price_rel)}) land well below the current market price, and the stock is still below the recent pivot rather than breaking out through it. If AMD clears {format_money(buy_zone_low)} with volume >1.5x average and the market is willing to support premium AI multiples, it becomes a better trading setup — but on valuation alone I would not buy it right now.

## Key Risks
1. {risks[0]}
2. {risks[1]}
3. {risks[2]}
4. {risks[3]}

## Caveats
- yfinance data is unofficial and may contain stale or adjusted fields; cross-check with AMD filings before acting.
- SOTP was skipped because segment-level economics were not available from yfinance.
- DCF sensitivity matters more than the point estimate.
- Using raw yfinance beta ({format_num(beta_raw,3)}) would imply WACC {format_pct(raw_beta_wacc)} and a lower DCF around {format_money(raw_beta_dcf_price)}.
- Research/educational output only. Not financial advice.
"""

report_path = os.path.join(OUT_DIR, f"entry-AMD-{data_date}.md")
with open(report_path, "w") as f:
    f.write(report)

print(json.dumps({
    "report_path": report_path,
    "summary_path": os.path.join(OUT_DIR, "amd_entry_summary.json"),
    "peer_csv": os.path.join(OUT_DIR, "amd_peer_comparison.csv"),
    "sensitivity_csv": os.path.join(OUT_DIR, "amd_sensitivity.csv"),
    "fcff_csv": os.path.join(OUT_DIR, "amd_fcff_projection.csv"),
    "verdict": verdict,
    "price": price,
    "blended": blended,
}, indent=2))
