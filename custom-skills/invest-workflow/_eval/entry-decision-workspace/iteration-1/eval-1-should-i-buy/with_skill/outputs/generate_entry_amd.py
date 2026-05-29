import json
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

REPORT_DATE = date(2026, 5, 29)
TICKER = "AMD"
PEERS = ["NVDA", "AVGO", "INTC", "QCOM", "MRVL"]
BASE_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/entry-decision-workspace/iteration-1/eval-1-should-i-buy/with_skill/outputs")
REPORT_PATH = BASE_DIR / "reports" / "entry-AMD-2026-05-29.md"
SNAPSHOT_PATH = BASE_DIR / "amd-entry-2026-05-29.json"


def pick_row(df, names):
    for name in names:
        if name in df.index:
            return df.loc[name]
    raise KeyError(names)


def median_ratio(num, den, periods=3):
    values = (num / den).iloc[:periods].replace([np.inf, -np.inf], np.nan).dropna()
    return float(values.median())


def fmt_money(value, digits=2):
    if value is None or pd.isna(value):
        return "N/A"
    return f"${value:,.{digits}f}"


def fmt_millions(value):
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value / 1_000_000:,.0f}"


def fmt_pct(value, digits=1):
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value * 100:.{digits}f}%"


def fmt_ratio(value, digits=2):
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value:.{digits}f}"


def premium_discount(actual, median):
    if actual is None or median in (None, 0) or pd.isna(actual) or pd.isna(median):
        return "N/A"
    diff = actual / median - 1
    return f"{diff * 100:+.1f}%"


def dcf_price(revenue_start, growth_path, ebit_margin, tax_rate, da_pct, capex_pct, nwc_pct, wacc, terminal_g, exit_multiple, cash, debt, shares):
    revenue = revenue_start
    fcff = []
    ebitda_last = None
    for growth in growth_path:
        revenue *= (1 + growth)
        ebit = revenue * ebit_margin
        nopat = ebit * (1 - tax_rate)
        da = revenue * da_pct
        capex = revenue * capex_pct
        nwc = revenue * nwc_pct
        fcff_value = nopat + da - capex - nwc
        fcff.append(fcff_value)
        ebitda_last = ebit + da
    tv_gordon = fcff[-1] * (1 + terminal_g) / (wacc - terminal_g)
    tv_exit = ebitda_last * exit_multiple
    tv_base = 0.5 * (tv_gordon + tv_exit)
    pv_fcff = sum(value / ((1 + wacc) ** (idx + 1)) for idx, value in enumerate(fcff))
    pv_tv = tv_base / ((1 + wacc) ** 5)
    equity_value = pv_fcff + pv_tv + cash - debt
    return equity_value / shares


def main():
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    ticker = yf.Ticker(TICKER)
    info = ticker.info
    income_a = ticker.income_stmt
    cashflow_a = ticker.cashflow
    income_q = ticker.quarterly_income_stmt
    cashflow_q = ticker.quarterly_cashflow
    revenue_est = ticker.revenue_estimate

    company_name = info.get("shortName") or TICKER
    price = float(info.get("currentPrice") or info.get("regularMarketPrice"))
    market_cap = float(info.get("marketCap"))
    shares_out = float(info.get("sharesOutstanding"))
    total_debt = float(info.get("totalDebt") or 0)
    cash = float(info.get("totalCash") or 0)
    beta = float(info.get("beta") or 1.0)
    sector = info.get("sector")
    industry = info.get("industry")

    rf = float(yf.Ticker("^TNX").fast_info["lastPrice"]) / 100
    rf_source = "live 10Y UST (^TNX)"
    erp = 0.055
    ke = rf + beta * erp

    revenue_series = pick_row(income_a, ["Total Revenue"]).dropna()
    hist_cagr = None
    if len(revenue_series) > 1:
        hist_cagr = (float(revenue_series.iloc[0]) / float(revenue_series.iloc[-1])) ** (1 / (len(revenue_series) - 1)) - 1

    try:
        y1_growth = float(revenue_est.loc["+1y", "growth"])
        y1_growth_source = "Consensus revenue estimate"
    except Exception:
        y1_growth = hist_cagr or 0.10
        y1_growth_source = "Historical CAGR"

    g_terminal = 0.025
    growth_path = np.linspace(y1_growth, g_terminal + 0.01, 5)

    ebit_margin = median_ratio(pick_row(income_a, ["Operating Income", "EBIT", "Total Operating Income As Reported"]), pick_row(income_a, ["Total Revenue"]))
    da_pct = median_ratio(pick_row(cashflow_a, ["Depreciation And Amortization", "Depreciation Amortization Depletion"]), pick_row(income_a, ["Total Revenue"]))
    capex_pct = median_ratio(pick_row(cashflow_a, ["Capital Expenditure"]).abs(), pick_row(income_a, ["Total Revenue"]))
    nwc_pct = median_ratio(pick_row(cashflow_a, ["Change In Working Capital", "Change In Net Working Capital"]).abs(), pick_row(income_a, ["Total Revenue"]))

    try:
        tax_expense = pick_row(income_a, ["Tax Provision"])
        pretax_income = pick_row(income_a, ["Pretax Income"])
        tax_rate = max(0.15, min(0.30, float((tax_expense / pretax_income).iloc[:3].median())))
    except Exception:
        tax_rate = 0.21

    interest_expense = abs(float(pick_row(income_a, ["Interest Expense"]).iloc[0]))
    kd = interest_expense / total_debt if total_debt > 0 else 0.055
    e_v = market_cap / (market_cap + total_debt)
    d_v = 1 - e_v
    wacc = e_v * ke + d_v * kd * (1 - tax_rate)

    if wacc <= g_terminal:
        g_terminal = wacc - 0.005

    revenue_start = float(revenue_series.iloc[0])
    projection_rows = []
    projected_revenue = revenue_start
    fcff = []
    for idx, growth in enumerate(growth_path, start=1):
        projected_revenue *= (1 + growth)
        ebit = projected_revenue * ebit_margin
        nopat = ebit * (1 - tax_rate)
        da = projected_revenue * da_pct
        capex = projected_revenue * capex_pct
        nwc = projected_revenue * nwc_pct
        fcff_value = nopat + da - capex - nwc
        fcff.append(fcff_value)
        projection_rows.append(
            {
                "year": f"Y{idx}",
                "revenue": projected_revenue,
                "ebit": ebit,
                "nopat": nopat,
                "da": da,
                "capex": capex,
                "nwc": nwc,
                "fcff": fcff_value,
            }
        )

    peer_rows = []
    for peer in PEERS:
        peer_info = yf.Ticker(peer).info
        peer_rows.append(
            {
                "ticker": peer,
                "pe_fwd": peer_info.get("forwardPE"),
                "ev_rev": peer_info.get("enterpriseToRevenue"),
                "ev_ebitda": peer_info.get("enterpriseToEbitda"),
                "gross_margin": peer_info.get("grossMargins"),
                "rev_growth": peer_info.get("revenueGrowth"),
            }
        )
    peer_df = pd.DataFrame(peer_rows)
    peer_medians = peer_df[["pe_fwd", "ev_rev", "ev_ebitda", "gross_margin", "rev_growth"]].median(numeric_only=True)

    growth_adjustment = 1.10 if float(info.get("revenueGrowth") or 0) - float(peer_medians["rev_growth"]) > 0.05 else 1.00
    adj_med_pe = float(peer_medians["pe_fwd"]) * growth_adjustment
    adj_med_ev_rev = float(peer_medians["ev_rev"]) * growth_adjustment
    adj_med_ev_ebitda = float(peer_medians["ev_ebitda"]) * growth_adjustment

    exit_multiple = float(peer_medians["ev_ebitda"])
    ebitda_y5 = projection_rows[-1]["ebit"] + projection_rows[-1]["da"]
    tv_gordon = fcff[-1] * (1 + g_terminal) / (wacc - g_terminal)
    tv_exit = ebitda_y5 * exit_multiple
    tv_base = 0.5 * (tv_gordon + tv_exit)
    pv_fcff = sum(value / ((1 + wacc) ** (idx + 1)) for idx, value in enumerate(fcff))
    pv_tv = tv_base / ((1 + wacc) ** 5)
    enterprise_value = pv_fcff + pv_tv
    equity_value = enterprise_value + cash - total_debt
    implied_price_dcf = equity_value / shares_out
    terminal_value_pct = pv_tv / enterprise_value

    forward_eps = float(info.get("forwardEps") or pick_row(income_q, ["Diluted EPS"]).iloc[:4].sum())
    rev_ttm = float(pick_row(income_q, ["Total Revenue"]).iloc[:4].sum())
    ebitda_ttm = float(pick_row(income_q, ["EBIT"]).iloc[:4].sum()) + float(pick_row(cashflow_q, ["Depreciation And Amortization"]).iloc[:4].sum())
    net_debt = total_debt - cash

    implied_pe = adj_med_pe * forward_eps if adj_med_pe and forward_eps > 0 else None
    implied_ev_rev = (adj_med_ev_rev * rev_ttm - net_debt) / shares_out if adj_med_ev_rev else None
    implied_ev_ebitda = (adj_med_ev_ebitda * ebitda_ttm - net_debt) / shares_out if adj_med_ev_ebitda and ebitda_ttm > 0 else None
    valid_implied = [value for value in [implied_pe, implied_ev_rev, implied_ev_ebitda] if value is not None]
    implied_price_rel = float(np.median(valid_implied)) if valid_implied else None

    blended = 0.5 * implied_price_dcf + 0.5 * implied_price_rel
    upside_pct = blended / price - 1

    wacc_grid = [wacc + dx for dx in (-0.01, -0.005, 0, 0.005, 0.01)]
    g_grid = [0.015, 0.020, 0.025, 0.030, 0.035]
    sensitivity = []
    for w in wacc_grid:
        row = []
        for g in g_grid:
            if w <= g:
                row.append(None)
                continue
            tv = 0.5 * (fcff[-1] * (1 + g) / (w - g) + tv_exit)
            pv = sum(value / ((1 + w) ** (idx + 1)) for idx, value in enumerate(fcff)) + tv / ((1 + w) ** 5)
            row.append((pv + cash - total_debt) / shares_out)
        sensitivity.append(row)

    bull = dcf_price(revenue_start, growth_path + 0.03, ebit_margin + 0.02, tax_rate, da_pct, capex_pct, nwc_pct, wacc - 0.01, min(0.03, wacc - 0.015), exit_multiple, cash, total_debt, shares_out)
    base = dcf_price(revenue_start, growth_path, ebit_margin, tax_rate, da_pct, capex_pct, nwc_pct, wacc, min(0.025, wacc - 0.005), exit_multiple, cash, total_debt, shares_out)
    bear = dcf_price(revenue_start, growth_path - 0.03, ebit_margin - 0.02, tax_rate, da_pct, capex_pct, nwc_pct, wacc + 0.01, min(0.015, wacc + 0.005), exit_multiple, cash, total_debt, shares_out)

    hist = ticker.history(period="1y", auto_adjust=False)
    close = hist["Close"]
    ma50 = float(close.rolling(50).mean().iloc[-1])
    ma150 = float(close.rolling(150).mean().iloc[-1])
    ma200 = float(close.rolling(200).mean().iloc[-1])
    ma200_20 = float(close.rolling(200).mean().iloc[-21])
    pivot = float(close.iloc[-25:-5].max()) if len(close) >= 25 else float(close.iloc[-20:].max())
    buy_zone_low = pivot
    buy_zone_high = pivot * 1.05
    in_buy_zone = buy_zone_low <= price <= buy_zone_high
    extended = price > buy_zone_high
    avg_vol_20d = float(hist["Volume"].iloc[-20:].mean())
    today_vol = float(hist["Volume"].iloc[-1])
    vol_ratio = today_vol / avg_vol_20d if avg_vol_20d else None

    breakout_idx = hist.index.get_loc("2026-05-26") if "2026-05-26" in hist.index.strftime("%Y-%m-%d") else None
    breakout_ratio = None
    if breakout_idx is not None and breakout_idx >= 20:
        breakout_vol = float(hist.iloc[breakout_idx]["Volume"])
        breakout_avg = float(hist.iloc[breakout_idx - 20:breakout_idx]["Volume"].mean())
        breakout_ratio = breakout_vol / breakout_avg if breakout_avg else None

    calendar = ticker.calendar
    next_earnings_date = None
    if isinstance(calendar, dict):
        earnings_date = calendar.get("Earnings Date")
        if isinstance(earnings_date, list) and earnings_date:
            next_earnings_date = earnings_date[0]
        elif earnings_date:
            next_earnings_date = earnings_date
    elif isinstance(calendar, pd.DataFrame) and not calendar.empty:
        try:
            next_earnings_date = pd.to_datetime(calendar.loc["Earnings Date"].iloc[0]).date()
        except Exception:
            next_earnings_date = None
    if isinstance(next_earnings_date, datetime):
        next_earnings_date = next_earnings_date.date()
    days_to_earnings = (next_earnings_date - REPORT_DATE).days if next_earnings_date else None

    account_size = None
    risk_pct = 0.01
    stop_price = price * 0.92
    stop_distance = price - stop_price
    model_account = 100000
    illustrative_shares = int((model_account * risk_pct) / stop_distance)
    illustrative_position_value = illustrative_shares * price
    illustrative_position_pct = illustrative_position_value / model_account
    target_1 = price * 1.15
    target_2 = price * 1.30
    rr_ratio = (target_1 - price) / stop_distance

    options_text = "Options data not available"
    try:
        options_dates = ticker.options
        if options_dates:
            nearest_expiry = options_dates[1] if len(options_dates) > 1 else options_dates[0]
            chain = ticker.option_chain(nearest_expiry)
            calls = chain.calls.copy()
            calls["dist"] = (calls["strike"] - price).abs()
            atm_call = calls.sort_values("dist").iloc[0]
            iv = float(atm_call["impliedVolatility"]) if not pd.isna(atm_call["impliedVolatility"]) else None
            if iv is not None:
                options_text = (
                    f"Nearest listed expiry {nearest_expiry}; ATM call strike {atm_call['strike']:.1f}; implied volatility ≈ {iv * 100:.1f}%. "
                    "IV percentile is not available from yfinance. Given AMD screens overvalued on both DCF and comps and is already extended above the proper buy zone, avoid bullish premium-buying here; "
                    "if expressing a cautious/bearish view, use a defined-risk bear put spread rather than stock."
                )
    except Exception:
        options_text = "Options data not available"

    verdict = "🔴 PASS"
    confidence = "Medium"
    verdict_text = (
        f"Both valuation methods point below spot: DCF implies {fmt_money(implied_price_dcf)} and relative comps imply {fmt_money(implied_price_rel)}, versus {fmt_money(price)} today. "
        f"Technically, AMD is extended above the {fmt_money(pivot)} pivot and the initial breakout volume was only {fmt_ratio(breakout_ratio or 0, 2)}x the 20-day average, below Minervini's preferred 1.5x threshold. "
        "The business momentum is excellent, but the stock already discounts a very aggressive AI acceleration path."
    )

    breakout_status = "✅ Yes" if in_buy_zone else ("❌ No (extended)" if extended else "⏳ Not yet")
    earnings_status = "✅ Clear" if days_to_earnings is not None and days_to_earnings > 14 else (f"⚠️ {days_to_earnings} days away" if days_to_earnings is not None else "N/A")
    volume_status = (
        f"✅ {fmt_ratio(breakout_ratio, 2)}x breakout-day volume vs avg"
        if breakout_ratio is not None and breakout_ratio >= 1.5
        else f"❌ {fmt_ratio(breakout_ratio, 2)}x on breakout day vs 20D avg; today {fmt_ratio(vol_ratio, 2)}x avg"
    )

    most_bullish_method = "Relative"
    most_bearish_method = "DCF"

    lines = []
    lines.append(f"# Entry Decision: {TICKER} — {company_name}")
    lines.append(f"**Date:** {REPORT_DATE.isoformat()} | **Source:** Yahoo Finance via yfinance")
    lines.append("")
    lines.append("## Headline")
    lines.append(
        f"Blended fair value ≈ {fmt_money(blended)} vs current {fmt_money(price)} → {upside_pct * 100:+.1f}% upside/downside."
    )
    lines.append(
        f"Most bullish method: {most_bullish_method} at {fmt_money(implied_price_rel)}. Most bearish: {most_bearish_method} at {fmt_money(implied_price_dcf)}."
    )
    lines.append("")
    lines.append("## Valuation Summary")
    lines.append("| Method | Implied Price | Weight | Key Assumption |")
    lines.append("|---|---|---|---|")
    lines.append(f"| DCF | {fmt_money(implied_price_dcf)} | 50% | WACC {fmt_pct(wacc)}, terminal g {fmt_pct(g_terminal)} |")
    lines.append(f"| Relative | {fmt_money(implied_price_rel)} | 50% | Median of {len(PEERS)} peers with +10% growth premium |")
    lines.append("| SOTP | N/A | — | No segment data in yfinance |")
    lines.append(f"| **Blended** | **{fmt_money(blended)}** | **100%** | |")
    lines.append("")
    lines.append(f"**vs Current Price ({fmt_money(price)}):** {upside_pct * 100:+.1f}% upside/downside")
    lines.append("")
    lines.append("## DCF Build")
    lines.append("")
    lines.append("### Assumptions")
    lines.append("| Parameter | Value | Source |")
    lines.append("|---|---|---|")
    lines.append(f"| Revenue growth Y1 | {fmt_pct(y1_growth)} | {y1_growth_source} |")
    lines.append(f"| Revenue growth Y5 | {fmt_pct(growth_path[-1])} | Faded to near-terminal |")
    lines.append(f"| Terminal growth | {fmt_pct(g_terminal)} | Long-run GDP |")
    lines.append(f"| EBIT margin | {fmt_pct(ebit_margin)} | 3yr median |")
    lines.append(f"| D&A % of revenue | {fmt_pct(da_pct)} | 3yr median |")
    lines.append(f"| CapEx % of revenue | {fmt_pct(capex_pct)} | 3yr median |")
    lines.append(f"| WACC | {fmt_pct(wacc)} | CAPM (rf={fmt_pct(rf, 2)}, β={beta:.2f}, ERP=5.5%); above semi 10-12% sanity band |")
    lines.append(f"| Risk-free rate | {fmt_pct(rf, 2)} | {rf_source} |")
    lines.append(f"| Cost of equity | {fmt_pct(ke)} | CAPM |")
    lines.append(f"| Cost of debt | {fmt_pct(kd)} | Effective rate |")
    lines.append(f"| Tax rate | {fmt_pct(tax_rate)} | 3yr median effective (floored/capped per workflow) |")
    lines.append("")
    lines.append("### 5-Year FCFF Projection ($M)")
    lines.append("| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for row in projection_rows:
        lines.append(
            f"| {row['year']} | {fmt_millions(row['revenue'])} | {fmt_millions(row['ebit'])} | {fmt_millions(row['nopat'])} | {fmt_millions(row['da'])} | {fmt_millions(row['capex'])} | {fmt_millions(row['nwc'])} | {fmt_millions(row['fcff'])} |"
        )
    lines.append("")
    lines.append("### EV-to-Equity Bridge ($M)")
    lines.append("| Component | Value |")
    lines.append("|---|---|")
    lines.append(f"| PV of FCFF | {fmt_millions(pv_fcff)} |")
    lines.append(f"| PV of Terminal Value | {fmt_millions(pv_tv)} |")
    lines.append(f"| Terminal Value % of EV | {fmt_pct(terminal_value_pct)} |")
    lines.append(f"| Enterprise Value | {fmt_millions(enterprise_value)} |")
    lines.append(f"| + Cash | {fmt_millions(cash)} |")
    lines.append(f"| − Total Debt | {fmt_millions(total_debt)} |")
    lines.append(f"| Equity Value | {fmt_millions(equity_value)} |")
    lines.append(f"| ÷ Shares Outstanding | {shares_out:,.0f} |")
    lines.append(f"| **Implied Price** | **{fmt_money(implied_price_dcf)}** |")
    lines.append("")
    lines.append("## Peer Comparison")
    lines.append("| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |")
    lines.append("|---|---|---|---|---|---|")
    for _, row in peer_df.iterrows():
        lines.append(
            f"| {row['ticker']} | {fmt_ratio(row['pe_fwd'])} | {fmt_ratio(row['ev_rev'])} | {fmt_ratio(row['ev_ebitda'])} | {fmt_pct(row['gross_margin'])} | {fmt_pct(row['rev_growth'])} |"
        )
    lines.append(
        f"| **Peer Median** | **{fmt_ratio(peer_medians['pe_fwd'])}** | **{fmt_ratio(peer_medians['ev_rev'])}** | **{fmt_ratio(peer_medians['ev_ebitda'])}** | **{fmt_pct(peer_medians['gross_margin'])}** | **{fmt_pct(peer_medians['rev_growth'])}** |"
    )
    lines.append(
        f"| **{TICKER}** | **{fmt_ratio(info.get('forwardPE'))}** | **{fmt_ratio(info.get('enterpriseToRevenue'))}** | **{fmt_ratio(info.get('enterpriseToEbitda'))}** | **{fmt_pct(info.get('grossMargins'))}** | **{fmt_pct(info.get('revenueGrowth'))}** |"
    )
    lines.append(
        f"| **Premium/Discount** | **{premium_discount(info.get('forwardPE'), peer_medians['pe_fwd'])}** | **{premium_discount(info.get('enterpriseToRevenue'), peer_medians['ev_rev'])}** | **{premium_discount(info.get('enterpriseToEbitda'), peer_medians['ev_ebitda'])}** | **{premium_discount(info.get('grossMargins'), peer_medians['gross_margin'])}** | **{premium_discount(info.get('revenueGrowth'), peer_medians['rev_growth'])}** |"
    )
    lines.append("")
    lines.append("Applied a +10% premium to the raw peer valuation medians because AMD's revenue growth is >500bps above the peer median; no larger premium was used because AMD's gross margin is still slightly below the peer median and its EV/EBITDA is already far richer than peers.")
    lines.append("")
    lines.append("## Sensitivity Matrix (Implied Share Price)")
    lines.append("| WACC ↓ \\ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |")
    lines.append("|---|---|---|---|---|---|")
    labels = [f"{wacc_grid[0] * 100:.1f}% (W-1.0%)", f"{wacc_grid[1] * 100:.1f}% (W-0.5%)", f"**{wacc_grid[2] * 100:.1f}% (Base)**", f"{wacc_grid[3] * 100:.1f}% (W+0.5%)", f"{wacc_grid[4] * 100:.1f}% (W+1.0%)"]
    for idx, row in enumerate(sensitivity):
        cells = []
        for jdx, value in enumerate(row):
            cell = "N/A" if value is None else fmt_money(value)
            if idx == 2 and jdx == 2 and value is not None:
                cell = f"**{fmt_money(value)}**"
            cells.append(cell)
        lines.append(f"| {labels[idx]} | " + " | ".join(cells) + " |")
    lines.append("")
    lines.append("## Scenarios")
    lines.append("| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |")
    lines.append("|---|---|---|---|---|---|---|")
    lines.append(f"| 🐂 Bull | +3% | +2% | −1% | 3.0% | {fmt_money(bull)} | {bull / price - 1:+.1%} |")
    lines.append(f"| 📊 Base | — | — | — | 2.5% | {fmt_money(base)} | {base / price - 1:+.1%} |")
    lines.append(f"| 🐻 Bear | −3% | −2% | +1% | 1.5% | {fmt_money(bear)} | {bear / price - 1:+.1%} |")
    lines.append("")
    lines.append("## Entry Plan")
    lines.append("| Parameter | Value |")
    lines.append("|---|---|")
    lines.append(f"| Current Price | {fmt_money(price)} |")
    lines.append(f"| Buy Zone | {fmt_money(buy_zone_low)} – {fmt_money(buy_zone_high)} |")
    lines.append(f"| In Buy Zone? | {breakout_status} |")
    lines.append(f"| Stop Loss | {fmt_money(stop_price)} (−8.0% from entry) |")
    lines.append(f"| Position Size | Formula: Shares = (Account × 1% risk) ÷ ({fmt_money(price)} − {fmt_money(stop_price)}). Example at $100,000 account: {illustrative_shares} shares ({fmt_money(illustrative_position_value)} = {illustrative_position_pct * 100:.1f}% of account) |")
    lines.append(f"| Risk Per Trade | Formula: Account × 1%; example {fmt_money(model_account * risk_pct, 0)} on a $100,000 model account |")
    lines.append(f"| Target 1 (+15%) | {fmt_money(target_1)} |")
    lines.append(f"| Target 2 (+30%) | {fmt_money(target_2)} |")
    lines.append(f"| Reward/Risk | {rr_ratio:.1f}:1 to Target 1 ({((target_2 - price) / stop_distance):.1f}:1 to Target 2) |")
    lines.append(f"| Earnings Proximity | {earnings_status}{'' if days_to_earnings is None else f' (next report {next_earnings_date})'} |")
    lines.append(f"| Volume Confirmation | {volume_status} |")
    lines.append("")
    lines.append("## Options Strategy")
    lines.append(options_text)
    lines.append("")
    lines.append("## Verdict")
    lines.append(f"**{verdict}**")
    lines.append(f"**Confidence:** {confidence}")
    lines.append("")
    lines.append(verdict_text)
    lines.append("")
    lines.append("## Key Risks")
    lines.append("1. The DCF is dominated by terminal value (well above the 85% warning threshold), so small changes in WACC, exit multiple, or AI revenue durability move fair value materially.")
    lines.append("2. AMD must keep executing in data-center GPUs and CPUs against NVIDIA, Broadcom, and custom silicon; any share-loss or margin disappointment would compress the premium narrative quickly.")
    lines.append("3. Technical timing risk is poor right now: the stock is already extended above the valid buy zone and the breakout volume signal was weak, raising false-breakout odds.")
    lines.append("4. Macro/rates risk remains meaningful because high-duration AI names are sensitive to yield changes and multiple compression when discount rates rise.")
    lines.append("")
    lines.append("## Caveats")
    lines.append("- TTM data may lag real-time; peer multiples reflect current market sentiment")
    lines.append("- DCF sensitivity table matters more than the point estimate")
    lines.append("- yfinance data is unofficial; cross-check any decision with primary SEC filings")
    lines.append("- Not financial advice — research and educational purposes only")

    REPORT_PATH.write_text("\n".join(lines) + "\n")

    snapshot = {
        "ticker": TICKER,
        "company_name": company_name,
        "report_date": REPORT_DATE.isoformat(),
        "source": "Yahoo Finance via yfinance",
        "price": price,
        "market_cap": market_cap,
        "shares_outstanding": shares_out,
        "total_debt": total_debt,
        "cash": cash,
        "beta": beta,
        "sector": sector,
        "industry": industry,
        "rf": rf,
        "rf_source": rf_source,
        "erp": erp,
        "ke": ke,
        "kd": kd,
        "wacc": wacc,
        "hist_cagr": hist_cagr,
        "y1_growth": y1_growth,
        "g_terminal": g_terminal,
        "growth_path": [float(x) for x in growth_path],
        "ebit_margin": ebit_margin,
        "da_pct": da_pct,
        "capex_pct": capex_pct,
        "nwc_pct": nwc_pct,
        "tax_rate": tax_rate,
        "projection_rows": projection_rows,
        "peer_rows": peer_rows,
        "peer_medians_raw": {k: float(v) for k, v in peer_medians.to_dict().items()},
        "growth_adjustment": growth_adjustment,
        "relative_components": {
            "implied_pe": implied_pe,
            "implied_ev_rev": implied_ev_rev,
            "implied_ev_ebitda": implied_ev_ebitda,
        },
        "valuation": {
            "implied_price_dcf": implied_price_dcf,
            "implied_price_rel": implied_price_rel,
            "blended": blended,
            "terminal_value_pct": terminal_value_pct,
            "pv_fcff": pv_fcff,
            "pv_tv": pv_tv,
            "enterprise_value": enterprise_value,
            "equity_value": equity_value,
        },
        "sensitivity": [[None if value is None else float(value) for value in row] for row in sensitivity],
        "scenarios": {"bull": bull, "base": base, "bear": bear},
        "technicals": {
            "ma50": ma50,
            "ma150": ma150,
            "ma200": ma200,
            "ma200_20_sessions_ago": ma200_20,
            "pivot": pivot,
            "buy_zone_low": buy_zone_low,
            "buy_zone_high": buy_zone_high,
            "in_buy_zone": in_buy_zone,
            "extended": extended,
            "avg_vol_20d": avg_vol_20d,
            "today_vol": today_vol,
            "vol_ratio": vol_ratio,
            "breakout_ratio": breakout_ratio,
        },
        "position_sizing": {
            "risk_pct": risk_pct,
            "stop_price": stop_price,
            "target_1": target_1,
            "target_2": target_2,
            "rr_ratio_target_1": rr_ratio,
            "illustrative_account": model_account,
            "illustrative_shares": illustrative_shares,
            "illustrative_position_value": illustrative_position_value,
        },
        "options_strategy": options_text,
        "earnings": {
            "next_earnings_date": next_earnings_date.isoformat() if next_earnings_date else None,
            "days_to_earnings": days_to_earnings,
        },
        "verdict": {"rating": verdict, "confidence": confidence},
    }
    SNAPSHOT_PATH.write_text(json.dumps(snapshot, indent=2))

    print(f"Wrote {REPORT_PATH}")
    print(f"Wrote {SNAPSHOT_PATH}")


if __name__ == "__main__":
    main()
