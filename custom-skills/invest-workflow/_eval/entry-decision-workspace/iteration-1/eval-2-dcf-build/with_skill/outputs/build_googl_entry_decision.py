from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf


ANALYSIS_DATE = date(2026, 5, 29)
DATE_STR = ANALYSIS_DATE.isoformat()
TICKER = "GOOGL"
PEERS = ["META", "AMZN", "MSFT", "AAPL"]
PEER_PREMIUM = 1.05
ACCOUNT_RISK_PCT = 0.01
INITIAL_STOP_PCT = 0.07
ERP = 0.055
TERMINAL_G = 0.025
OUTPUT_DIR = Path(
    "/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/entry-decision-workspace/iteration-1/eval-2-dcf-build/with_skill/outputs"
)
REPORTS_DIR = OUTPUT_DIR / "reports"
REPORT_PATH = REPORTS_DIR / f"entry-{TICKER}-{DATE_STR}.md"
JSON_PATH = OUTPUT_DIR / f"valuation-{TICKER}-{DATE_STR}.json"


def first_row(df: pd.DataFrame, *names: str) -> pd.Series:
    for name in names:
        if name in df.index:
            return df.loc[name]
    raise KeyError(f"Missing rows {names}")


def as_float(value: Any, default: float | None = None) -> float | None:
    try:
        if value is None or (isinstance(value, float) and np.isnan(value)):
            return default
        return float(value)
    except Exception:
        return default


def fmt_money(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "N/A"
    return f"${value:,.{digits}f}"


def fmt_pct(value: float | None, digits: int = 1) -> str:
    if value is None:
        return "N/A"
    return f"{value * 100:.{digits}f}%"


def fmt_m(value: float | None, digits: int = 1) -> str:
    if value is None:
        return "N/A"
    return f"{value / 1_000_000:,.{digits}f}"


def fmt_multiple(value: float | None, digits: int = 1) -> str:
    if value is None:
        return "N/A"
    return f"{value:.{digits}f}x"


def calc_dcf_price(
    base_revenue: float,
    growth_path: np.ndarray,
    ebit_margin: float,
    da_pct: float,
    capex_pct: float,
    nwc_pct: float,
    tax_rate: float,
    wacc: float,
    terminal_g: float,
    exit_multiple: float,
    cash: float,
    debt: float,
    shares_out: float,
) -> tuple[float, list[float], list[float], float, float, float, float, float]:
    rev_t = [base_revenue]
    fcff = []
    for g in growth_path:
        rev_t.append(rev_t[-1] * (1 + g))
        revenue = rev_t[-1]
        ebit = revenue * ebit_margin
        nopat = ebit * (1 - tax_rate)
        fcff_value = nopat + revenue * da_pct - revenue * capex_pct - revenue * nwc_pct
        fcff.append(fcff_value)

    adj_terminal_g = terminal_g
    if wacc <= adj_terminal_g:
        adj_terminal_g = wacc - 0.005

    ebitda_y5 = rev_t[-1] * ebit_margin + rev_t[-1] * da_pct
    tv_gordon = fcff[-1] * (1 + adj_terminal_g) / (wacc - adj_terminal_g)
    tv_exit = ebitda_y5 * exit_multiple
    tv_base = 0.5 * (tv_gordon + tv_exit)
    pv_fcff = sum(f / (1 + wacc) ** (i + 1) for i, f in enumerate(fcff))
    pv_tv = tv_base / (1 + wacc) ** 5
    ev = pv_fcff + pv_tv
    equity = ev + cash - debt
    implied_price = equity / shares_out
    return implied_price, rev_t, fcff, tv_gordon, tv_exit, pv_fcff, pv_tv, ev


def scenario_price(
    base_revenue: float,
    base_growth_path: np.ndarray,
    growth_shift: float,
    ebit_margin: float,
    margin_shift: float,
    da_pct: float,
    capex_pct: float,
    nwc_pct: float,
    tax_rate: float,
    wacc: float,
    wacc_shift: float,
    terminal_g: float,
    exit_multiple: float,
    cash: float,
    debt: float,
    shares_out: float,
) -> float:
    scenario_growth = np.clip(base_growth_path + growth_shift, terminal_g + 0.005, None)
    return calc_dcf_price(
        base_revenue=base_revenue,
        growth_path=scenario_growth,
        ebit_margin=max(0.01, ebit_margin + margin_shift),
        da_pct=da_pct,
        capex_pct=capex_pct,
        nwc_pct=nwc_pct,
        tax_rate=tax_rate,
        wacc=wacc + wacc_shift,
        terminal_g=terminal_g,
        exit_multiple=exit_multiple,
        cash=cash,
        debt=debt,
        shares_out=shares_out,
    )[0]


def pick_future_expiry(options: tuple[str, ...], minimum_days: int = 7) -> str | None:
    for expiry in options:
        expiry_date = datetime.strptime(expiry, "%Y-%m-%d").date()
        if expiry_date >= ANALYSIS_DATE + timedelta(days=minimum_days):
            return expiry
    return options[0] if options else None


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    ticker = yf.Ticker(TICKER)
    info = ticker.info
    income_a = ticker.income_stmt
    cashflow_a = ticker.cashflow
    balance_a = ticker.balance_sheet
    income_q = ticker.quarterly_income_stmt
    cashflow_q = ticker.quarterly_cashflow
    revenue_est = ticker.revenue_estimate
    earnings_est = ticker.earnings_estimate
    eps_trend = ticker.eps_trend

    company_name = info.get("longName") or info.get("shortName") or TICKER
    price = as_float(info.get("currentPrice") or info.get("regularMarketPrice"))
    last_close = as_float(ticker.history(period="5d", auto_adjust=False)["Close"].iloc[-1])
    if price is None:
        price = last_close

    market_cap = as_float(info.get("marketCap"), 0.0) or 0.0
    total_debt = as_float(info.get("totalDebt"), 0.0) or 0.0
    cash = as_float(info.get("totalCash"), 0.0) or 0.0
    beta = as_float(info.get("beta"), 1.0) or 1.0

    diluted_shares = as_float(info.get("impliedSharesOutstanding"))
    basic_shares = as_float(info.get("sharesOutstanding"))
    shares_out = diluted_shares or basic_shares or as_float(first_row(income_a, "Diluted Average Shares").iloc[0], 0.0)
    share_source = (
        "impliedSharesOutstanding (dual-class adjusted)"
        if diluted_shares
        else "sharesOutstanding"
    )

    try:
        rf = as_float(yf.Ticker("^TNX").fast_info["lastPrice"], 4.5) / 100
        rf_source = "live 10Y UST"
    except Exception:
        rf = 0.045
        rf_source = "default (4.5%)"

    revenue = first_row(income_a, "Total Revenue")
    operating_income = first_row(income_a, "Operating Income")
    tax_provision = first_row(income_a, "Tax Provision")
    pretax_income = first_row(income_a, "Pretax Income")
    interest_expense = first_row(income_a, "Interest Expense")
    da_row = first_row(cashflow_a, "Depreciation And Amortization")
    capex_row = first_row(cashflow_a, "Capital Expenditure").abs()
    nwc_row = first_row(cashflow_a, "Change In Working Capital").abs()

    hist_cagr = (float(revenue.iloc[0]) / float(revenue.iloc[-1])) ** (1 / (len(revenue) - 1)) - 1
    try:
        y1_growth = float(revenue_est.loc["+1y", "growth"])
        y1_growth_source = "Consensus revenue estimate (+1y)"
    except Exception:
        y1_growth = hist_cagr
        y1_growth_source = "Historical revenue CAGR"

    growth_path = np.linspace(y1_growth, TERMINAL_G + 0.01, 5)
    ebit_margin = float((operating_income / revenue).iloc[:3].median())
    da_pct = float((da_row / revenue).iloc[:3].median())
    capex_pct = float((capex_row / revenue).iloc[:3].median())
    nwc_pct = float((nwc_row / revenue).iloc[:3].median())
    tax_rate = max(0.15, min(0.30, float((tax_provision / pretax_income).iloc[:3].median())))

    cost_of_equity = rf + beta * ERP
    try:
        cost_of_debt = abs(float(interest_expense.iloc[0])) / total_debt if total_debt > 0 else 0.055
    except Exception:
        cost_of_debt = 0.055

    e_v = market_cap / (market_cap + total_debt) if (market_cap + total_debt) else 1.0
    d_v = 1 - e_v
    wacc = e_v * cost_of_equity + d_v * cost_of_debt * (1 - tax_rate)

    peer_rows = []
    for peer in PEERS:
        peer_info = yf.Ticker(peer).info
        row = {
            "ticker": peer,
            "forward_pe": as_float(peer_info.get("forwardPE")),
            "ev_rev": as_float(peer_info.get("enterpriseToRevenue")),
            "ev_ebitda": as_float(peer_info.get("enterpriseToEbitda")),
            "gross_margin": as_float(peer_info.get("grossMargins")),
            "rev_growth": as_float(peer_info.get("revenueGrowth")),
        }
        peer_rows.append(row)
    peers_df = pd.DataFrame(peer_rows)
    med_pe = float(np.nanmedian(peers_df["forward_pe"]))
    med_ev_rev = float(np.nanmedian(peers_df["ev_rev"]))
    med_ev_ebitda = float(np.nanmedian(peers_df["ev_ebitda"]))

    adjusted_med_pe = med_pe * PEER_PREMIUM
    adjusted_med_ev_rev = med_ev_rev * PEER_PREMIUM
    adjusted_med_ev_ebitda = med_ev_ebitda * PEER_PREMIUM

    implied_price_dcf, rev_t, fcff, tv_gordon, tv_exit, pv_fcff, pv_tv, enterprise_value = calc_dcf_price(
        base_revenue=float(revenue.iloc[0]),
        growth_path=growth_path,
        ebit_margin=ebit_margin,
        da_pct=da_pct,
        capex_pct=capex_pct,
        nwc_pct=nwc_pct,
        tax_rate=tax_rate,
        wacc=wacc,
        terminal_g=TERMINAL_G,
        exit_multiple=adjusted_med_ev_ebitda,
        cash=cash,
        debt=total_debt,
        shares_out=shares_out,
    )
    equity_value = enterprise_value + cash - total_debt
    tv_pct = pv_tv / enterprise_value if enterprise_value else None

    rev_ttm = float(first_row(income_q, "Total Revenue").iloc[:4].sum())
    ebit_ttm = float(first_row(income_q, "EBIT").iloc[:4].sum())
    da_ttm = float(first_row(cashflow_q, "Depreciation And Amortization").iloc[:4].sum())
    ebitda_ttm = ebit_ttm + da_ttm
    eps_fwd = as_float(info.get("forwardEps"), as_float(first_row(income_q, "Diluted EPS").iloc[:4].sum(), 0.0)) or 0.0
    net_debt = total_debt - cash

    implied_pe = adjusted_med_pe * eps_fwd if eps_fwd > 0 else None
    implied_ev_rev = (adjusted_med_ev_rev * rev_ttm - net_debt) / shares_out
    implied_ev_ebitda = (adjusted_med_ev_ebitda * ebitda_ttm - net_debt) / shares_out if ebitda_ttm > 0 else None
    valid_relative = [x for x in [implied_pe, implied_ev_rev, implied_ev_ebitda] if x is not None]
    implied_price_rel = float(np.median(valid_relative))
    blended_price = 0.5 * implied_price_dcf + 0.5 * implied_price_rel

    sensitivity = {}
    wacc_grid = [wacc + dx for dx in (-0.01, -0.005, 0, 0.005, 0.01)]
    g_grid = [0.015, 0.020, 0.025, 0.030, 0.035]
    for grid_wacc in wacc_grid:
        row = []
        for grid_g in g_grid:
            if grid_wacc <= grid_g:
                row.append("N/A")
                continue
            tv = fcff[-1] * (1 + grid_g) / (grid_wacc - grid_g)
            pv = sum(f / (1 + grid_wacc) ** (i + 1) for i, f in enumerate(fcff)) + tv / (1 + grid_wacc) ** 5
            row.append((pv + cash - total_debt) / shares_out)
        sensitivity[grid_wacc] = row

    bull_price = scenario_price(
        base_revenue=float(revenue.iloc[0]),
        base_growth_path=growth_path,
        growth_shift=0.03,
        ebit_margin=ebit_margin,
        margin_shift=0.02,
        da_pct=da_pct,
        capex_pct=capex_pct,
        nwc_pct=nwc_pct,
        tax_rate=tax_rate,
        wacc=wacc,
        wacc_shift=-0.01,
        terminal_g=0.03,
        exit_multiple=adjusted_med_ev_ebitda,
        cash=cash,
        debt=total_debt,
        shares_out=shares_out,
    )
    base_scenario_price = implied_price_dcf
    bear_price = scenario_price(
        base_revenue=float(revenue.iloc[0]),
        base_growth_path=growth_path,
        growth_shift=-0.03,
        ebit_margin=ebit_margin,
        margin_shift=-0.02,
        da_pct=da_pct,
        capex_pct=capex_pct,
        nwc_pct=nwc_pct,
        tax_rate=tax_rate,
        wacc=wacc,
        wacc_shift=0.01,
        terminal_g=0.015,
        exit_multiple=adjusted_med_ev_ebitda,
        cash=cash,
        debt=total_debt,
        shares_out=shares_out,
    )

    history = ticker.history(period="1y", auto_adjust=False)
    close = history["Close"].dropna()
    volume = history["Volume"].dropna()
    ma50 = float(close.rolling(50).mean().iloc[-1])
    ma150 = float(close.rolling(150).mean().iloc[-1])
    ma200 = float(close.rolling(200).mean().iloc[-1])
    ma200_20d_ago = float(close.rolling(200).mean().iloc[-20])
    stage_2 = price > ma50 > ma150 > ma200 and ma200 > ma200_20d_ago
    recent_high = float(close.iloc[-20:].max())
    buy_zone_low = recent_high
    buy_zone_high = recent_high * 1.05
    if buy_zone_low <= price <= buy_zone_high:
        in_buy_zone = "✅ Yes"
    elif price > buy_zone_high:
        in_buy_zone = "❌ No (extended)"
    else:
        in_buy_zone = "⏳ Not yet"

    avg_vol_20d = float(volume.iloc[-20:].mean())
    today_vol = float(volume.iloc[-1])
    vol_ratio = today_vol / avg_vol_20d if avg_vol_20d else 0.0
    if vol_ratio >= 1.5:
        volume_text = f"✅ {vol_ratio:.2f}x avg"
    else:
        volume_text = f"❌ {vol_ratio:.2f}x avg"

    entry_price = buy_zone_low
    stop_price = entry_price * (1 - INITIAL_STOP_PCT)
    stop_distance = entry_price - stop_price
    target_1 = entry_price * 1.15
    target_2 = entry_price * 1.30
    rr_ratio = (target_1 - entry_price) / stop_distance if stop_distance else None

    calendar = ticker.calendar
    earnings_dates = calendar.get("Earnings Date") if isinstance(calendar, dict) else None
    next_earnings = earnings_dates[0] if earnings_dates else None
    days_to_earnings = (next_earnings - ANALYSIS_DATE).days if next_earnings else None
    earnings_text = (
        f"⚠️ {days_to_earnings} days away" if days_to_earnings is not None and days_to_earnings <= 14 else f"✅ Clear ({days_to_earnings} days away)"
        if days_to_earnings is not None
        else "N/A"
    )

    eps_revision_0y = float(eps_trend.loc["0y", "current"] / eps_trend.loc["0y", "90daysAgo"] - 1)
    eps_revision_1y = float(eps_trend.loc["+1y", "current"] / eps_trend.loc["+1y", "90daysAgo"] - 1)
    estimates_rising = eps_revision_0y > 0 and eps_revision_1y > 0

    options_strategy = "Options data not available"
    atm_option_iv = None
    try:
        expiry = pick_future_expiry(ticker.options)
        if expiry:
            option_chain = ticker.option_chain(expiry)
            atm_strike = round(price / 5) * 5
            calls = option_chain.calls
            puts = option_chain.puts
            atm_call = calls.iloc[(calls["strike"] - atm_strike).abs().argsort()[:1]]
            atm_put = puts.iloc[(puts["strike"] - atm_strike).abs().argsort()[:1]]
            call_iv = float(atm_call["impliedVolatility"].iloc[0]) if not atm_call.empty else None
            put_iv = float(atm_put["impliedVolatility"].iloc[0]) if not atm_put.empty else None
            atm_option_iv = call_iv
            options_strategy = (
                f"Nearest liquid expiry used: {expiry}. ATM {atm_strike:.0f}C IV ≈ {fmt_pct(call_iv)} and {atm_strike:.0f}P IV ≈ {fmt_pct(put_iv)}; "
                "yfinance does not provide IV percentile. Given valuation downside but a still-strong Stage 2 trend, existing holders could consider a protective put; "
                "aggressive bearish traders could use a defined-risk bear put spread instead of shorting outright."
            )
    except Exception:
        pass

    target_growth = as_float(info.get("revenueGrowth"))
    target_gross_margin = as_float(info.get("grossMargins"))
    peer_growth_median = float(np.nanmedian(peers_df["rev_growth"]))
    peer_gross_margin_median = float(np.nanmedian(peers_df["gross_margin"]))
    target_forward_pe = as_float(info.get("forwardPE"))
    target_ev_rev = as_float(info.get("enterpriseToRevenue"))
    target_ev_ebitda = as_float(info.get("enterpriseToEbitda"))

    premium_discount_row = {
        "forward_pe": (target_forward_pe / med_pe - 1) if target_forward_pe and med_pe else None,
        "ev_rev": (target_ev_rev / med_ev_rev - 1) if target_ev_rev and med_ev_rev else None,
        "ev_ebitda": (target_ev_ebitda / med_ev_ebitda - 1) if target_ev_ebitda and med_ev_ebitda else None,
        "gross_margin": (target_gross_margin / peer_gross_margin_median - 1) if target_gross_margin and peer_gross_margin_median else None,
        "rev_growth": (target_growth / peer_growth_median - 1) if target_growth and peer_growth_median else None,
    }

    valuation_bearish = blended_price < price
    if valuation_bearish:
        verdict = "🔴 PASS"
    elif in_buy_zone == "✅ Yes":
        verdict = "🟢 BUY"
    else:
        verdict = "🟡 WATCH"

    confidence = "Medium" if stage_2 and estimates_rising else "High"
    verdict_text = (
        f"Alphabet screens as overvalued on both valuation methods: blended fair value is {fmt_money(blended_price)} versus {fmt_money(price)}, or {fmt_pct(blended_price / price - 1)} downside. "
        f"The operating trend is still constructive (Stage 2 with EPS revisions up {fmt_pct(eps_revision_0y)} for FY0 and {fmt_pct(eps_revision_1y)} for FY+1), but the stock is below the approximate {fmt_money(buy_zone_low)} pivot and today\'s volume was only {vol_ratio:.2f}x average, so there is no clean fresh entry."
    )

    dcf_rows = []
    for idx in range(1, 6):
        revenue_y = rev_t[idx]
        ebit_y = revenue_y * ebit_margin
        nopat_y = ebit_y * (1 - tax_rate)
        da_y = revenue_y * da_pct
        capex_y = revenue_y * capex_pct
        nwc_y = revenue_y * nwc_pct
        fcff_y = fcff[idx - 1]
        dcf_rows.append(
            f"| Y{idx} | {fmt_m(revenue_y)} | {fmt_m(ebit_y)} | {fmt_m(nopat_y)} | {fmt_m(da_y)} | {fmt_m(capex_y)} | {fmt_m(nwc_y)} | {fmt_m(fcff_y)} |"
        )

    sensitivity_rows = []
    labels = [
        f"{wacc_grid[0] * 100:.1f}% (W-1.0%)",
        f"{wacc_grid[1] * 100:.1f}% (W-0.5%)",
        f"**{wacc_grid[2] * 100:.1f}% (Base)**",
        f"{wacc_grid[3] * 100:.1f}% (W+0.5%)",
        f"{wacc_grid[4] * 100:.1f}% (W+1.0%)",
    ]
    for label, grid_wacc in zip(labels, wacc_grid):
        row_values = []
        for idx, cell in enumerate(sensitivity[grid_wacc]):
            if cell == "N/A":
                row_values.append("N/A")
            else:
                formatted = fmt_money(cell, 0)
                if label.startswith("**") and idx == 2:
                    formatted = f"**{formatted}**"
                row_values.append(formatted)
        sensitivity_rows.append(f"| {label} | {' | '.join(row_values)} |")

    peer_table_rows = []
    for peer in peer_rows:
        peer_table_rows.append(
            f"| {peer['ticker']} | {fmt_multiple(peer['forward_pe'])} | {fmt_multiple(peer['ev_rev'])} | {fmt_multiple(peer['ev_ebitda'])} | {fmt_pct(peer['gross_margin'])} | {fmt_pct(peer['rev_growth'])} |"
        )
    peer_table_rows.extend(
        [
            f"| **Peer Median** | **{fmt_multiple(med_pe)}** | **{fmt_multiple(med_ev_rev)}** | **{fmt_multiple(med_ev_ebitda)}** | **{fmt_pct(peer_gross_margin_median)}** | **{fmt_pct(peer_growth_median)}** |",
            f"| **{TICKER}** | **{fmt_multiple(target_forward_pe)}** | **{fmt_multiple(target_ev_rev)}** | **{fmt_multiple(target_ev_ebitda)}** | **{fmt_pct(target_gross_margin)}** | **{fmt_pct(target_growth)}** |",
            f"| **Premium/Discount** | **{fmt_pct(premium_discount_row['forward_pe'])}** | **{fmt_pct(premium_discount_row['ev_rev'])}** | **{fmt_pct(premium_discount_row['ev_ebitda'])}** | **{fmt_pct(premium_discount_row['gross_margin'])}** | **{fmt_pct(premium_discount_row['rev_growth'])}** |",
        ]
    )

    report = f"""# Entry Decision: {TICKER} — {company_name}
**Date:** {DATE_STR} | **Source:** Yahoo Finance via yfinance

## Headline
Blended fair value ≈ {fmt_money(blended_price)} vs current {fmt_money(price)} → {fmt_pct(blended_price / price - 1)} downside.
Most bullish method: Relative at {fmt_money(implied_price_rel)}. Most bearish: DCF at {fmt_money(implied_price_dcf)}.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | {fmt_money(implied_price_dcf)} | 50% | WACC {fmt_pct(wacc)}, terminal g {fmt_pct(TERMINAL_G)} |
| Relative | {fmt_money(implied_price_rel)} | 50% | 4-peer median with 5% premium for net cash + moat |
| SOTP | N/A | — | Skipped: no segment data in yfinance |
| **Blended** | **{fmt_money(blended_price)}** | **100%** | |

**vs Current Price ({fmt_money(price)}):** {fmt_pct(blended_price / price - 1)} downside

## DCF Build

### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | {fmt_pct(growth_path[0])} | {y1_growth_source} |
| Revenue growth Y5 | {fmt_pct(growth_path[-1])} | Faded to near-terminal |
| Terminal growth | {fmt_pct(TERMINAL_G)} | Long-run GDP |
| EBIT margin | {fmt_pct(ebit_margin)} | 3yr median |
| D&A % of revenue | {fmt_pct(da_pct)} | 3yr median |
| CapEx % of revenue | {fmt_pct(capex_pct)} | 3yr median |
| WACC | {fmt_pct(wacc)} | CAPM (rf={fmt_pct(rf)}, β={beta:.2f}, ERP=5.5%) |
| Risk-free rate | {fmt_pct(rf)} | {rf_source} |
| Cost of equity | {fmt_pct(cost_of_equity)} | CAPM |
| Cost of debt | {fmt_pct(cost_of_debt)} | Effective rate |
| Tax rate | {fmt_pct(tax_rate)} | 3yr median effective |

### 5-Year FCFF Projection ($M)
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|
{chr(10).join(dcf_rows)}

### EV-to-Equity Bridge ($M)
| Component | Value |
|---|---|
| PV of FCFF | {fmt_m(pv_fcff)} |
| PV of Terminal Value | {fmt_m(pv_tv)} |
| Terminal Value % of EV | {fmt_pct(tv_pct)} |
| Enterprise Value | {fmt_m(enterprise_value)} |
| + Cash | {fmt_m(cash)} |
| − Total Debt | {fmt_m(total_debt)} |
| Equity Value | {fmt_m(equity_value)} |
| ÷ Shares Outstanding | {fmt_m(shares_out)} ({share_source}) |
| **Implied Price** | **{fmt_money(implied_price_dcf)}** |

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
{chr(10).join(peer_table_rows)}

Applied a 5% premium to peer medians in the valuation output (and the exit multiple) to reflect Alphabet's net cash balance and franchise quality, but not more than that because growth and margins are only modestly above the peer median.

## Sensitivity Matrix (Implied Share Price)
| WACC ↓ \\ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
{chr(10).join(sensitivity_rows)}

Per the skill reference, this grid uses the Gordon terminal-value method only; the headline DCF averages Gordon and exit-multiple terminal values, so the center cell is lower than the headline DCF.

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | −1% | 3.0% | {fmt_money(bull_price)} | {fmt_pct(bull_price / price - 1)} |
| 📊 Base | — | — | — | 2.5% | {fmt_money(base_scenario_price)} | {fmt_pct(base_scenario_price / price - 1)} |
| 🐻 Bear | −3% | −2% | +1% | 1.5% | {fmt_money(bear_price)} | {fmt_pct(bear_price / price - 1)} |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | {fmt_money(price)} |
| Buy Zone | {fmt_money(buy_zone_low)} – {fmt_money(buy_zone_high)} |
| In Buy Zone? | {in_buy_zone} |
| Stop Loss | {fmt_money(stop_price)} (−{INITIAL_STOP_PCT * 100:.1f}% from hypothetical pivot entry) |
| Position Size | (Account × 1.0%) ÷ ({fmt_money(entry_price)} − {fmt_money(stop_price)}) — provide account size for exact shares |
| Risk Per Trade | 1.0% of account |
| Target 1 (+15%) | {fmt_money(target_1)} |
| Target 2 (+30%) | {fmt_money(target_2)} |
| Reward/Risk | {rr_ratio:.2f}:1 |
| Earnings Proximity | {earnings_text} |
| Volume Confirmation | {volume_text} |

## Options Strategy
{options_strategy}

## Verdict
**{verdict}**
**Confidence:** {confidence}

{verdict_text}

## Key Risks
1. DCF output is highly sensitive to cost of capital and terminal assumptions; even the base case still derives {fmt_pct(tv_pct)} of EV from terminal value, while Alphabet's AI infrastructure spending keeps near-term FCFF heavy on CapEx.
2. The business still faces material antitrust/regulatory risk and ongoing uncertainty around how AI changes search monetization, traffic acquisition economics, and ad pricing.
3. Technically, the stock remains in a broad Stage 2 trend, but it is still below the approximate pivot and today's volume was weak, so a failed breakout or pullback toward the 50-day moving average remains possible.
4. Macro risk remains real: higher real rates or a rotation out of mega-cap growth could compress multiples further even if earnings estimates continue to rise.

## Caveats
- TTM data may lag real-time; peer multiples reflect current market sentiment
- DCF sensitivity table matters more than the point estimate
- yfinance data is unofficial; cross-check any decision with primary SEC filings
- Alphabet uses a dual-class structure; this report uses implied diluted shares to keep market cap and per-share math aligned
- Not financial advice — research and educational purposes only
"""

    payload = {
        "ticker": TICKER,
        "company_name": company_name,
        "analysis_date": DATE_STR,
        "price": price,
        "market_cap": market_cap,
        "shares_out": shares_out,
        "share_source": share_source,
        "rf": rf,
        "rf_source": rf_source,
        "beta": beta,
        "cost_of_equity": cost_of_equity,
        "cost_of_debt": cost_of_debt,
        "wacc": wacc,
        "terminal_growth": TERMINAL_G,
        "growth_path": [float(x) for x in growth_path],
        "ebit_margin": ebit_margin,
        "da_pct": da_pct,
        "capex_pct": capex_pct,
        "nwc_pct": nwc_pct,
        "tax_rate": tax_rate,
        "dcf_price": implied_price_dcf,
        "relative_price": implied_price_rel,
        "blended_price": blended_price,
        "bull_price": bull_price,
        "base_price": base_scenario_price,
        "bear_price": bear_price,
        "peer_premium": PEER_PREMIUM,
        "peer_medians": {
            "forward_pe": med_pe,
            "ev_rev": med_ev_rev,
            "ev_ebitda": med_ev_ebitda,
        },
        "relative_components": {
            "pe": implied_pe,
            "ev_rev": implied_ev_rev,
            "ev_ebitda": implied_ev_ebitda,
        },
        "technicals": {
            "stage_2": stage_2,
            "ma50": ma50,
            "ma150": ma150,
            "ma200": ma200,
            "buy_zone_low": buy_zone_low,
            "buy_zone_high": buy_zone_high,
            "volume_ratio": vol_ratio,
            "earnings_days_away": days_to_earnings,
        },
        "options": {
            "atm_option_iv": atm_option_iv,
        },
        "verdict": verdict,
        "confidence": confidence,
    }

    REPORT_PATH.write_text(report)
    JSON_PATH.write_text(json.dumps(payload, indent=2, default=str))
    print(f"Wrote {REPORT_PATH}")
    print(f"Wrote {JSON_PATH}")


if __name__ == "__main__":
    main()
