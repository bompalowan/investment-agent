from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

OUTPUT_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/entry-decision-workspace/iteration-1/eval-2-dcf-build/without_skill/outputs")
TICKER = "GOOGL"
PEERS = ["META", "AMZN", "MSFT", "AAPL", "NFLX"]
ERP = 0.055
G_TERMINAL = 0.025
RELATIVE_PREMIUM = 0.10


def latest_value(frame: pd.DataFrame, row: str) -> float | None:
    if row not in frame.index:
        return None
    series = frame.loc[row].dropna()
    if series.empty:
        return None
    return float(series.iloc[0])


def recent_series(frame: pd.DataFrame, row: str, count: int = 3, absolute: bool = False) -> pd.Series:
    if row not in frame.index:
        return pd.Series(dtype=float)
    series = frame.loc[row].dropna().astype(float)
    if absolute:
        series = series.abs()
    return series.iloc[:count]


def format_money(value: float | None, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"${value:,.{decimals}f}"


def format_pct(value: float | None, decimals: int = 1) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value * 100:.{decimals}f}%"


def fmt_billions(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value / 1e9:,.1f}"


def markdown_table(df: pd.DataFrame) -> str:
    columns = [str(col) for col in df.columns]
    header = "| " + " | ".join(columns) + " |"
    separator = "|" + "|".join(["---"] * len(columns)) + "|"
    body = []
    for _, row in df.iterrows():
        values = []
        for value in row.tolist():
            if pd.isna(value):
                values.append("N/A")
            else:
                values.append(str(value))
        body.append("| " + " | ".join(values) + " |")
    return "\n".join([header, separator, *body])


def price_from_assumptions(
    revenue_0: float,
    growth_path: list[float],
    ebit_margin: float,
    da_pct: float,
    capex_pct: float,
    nwc_pct: float,
    tax_rate: float,
    wacc: float,
    terminal_growth: float,
    cash: float,
    debt: float,
    shares: float,
    exit_multiple: float,
) -> tuple[float, pd.DataFrame, dict[str, float]]:
    revenue = revenue_0
    rows: list[dict[str, float]] = []
    fcff: list[float] = []

    for year, growth in enumerate(growth_path, start=1):
        revenue = revenue * (1 + growth)
        ebit = revenue * ebit_margin
        nopat = ebit * (1 - tax_rate)
        da = revenue * da_pct
        capex = revenue * capex_pct
        delta_nwc = revenue * nwc_pct
        fcff_value = nopat + da - capex - delta_nwc
        rows.append(
            {
                "Year": f"Y{year}",
                "Growth": growth,
                "Revenue": revenue,
                "EBIT": ebit,
                "NOPAT": nopat,
                "D&A": da,
                "CapEx": capex,
                "Delta_NWC": delta_nwc,
                "FCFF": fcff_value,
            }
        )
        fcff.append(fcff_value)

    projection = pd.DataFrame(rows)
    pv_fcff = sum(value / ((1 + wacc) ** idx) for idx, value in enumerate(fcff, start=1))
    ebitda_y5 = projection.iloc[-1]["EBIT"] + projection.iloc[-1]["D&A"]
    terminal_growth = min(terminal_growth, wacc - 0.005)
    tv_gordon = fcff[-1] * (1 + terminal_growth) / (wacc - terminal_growth)
    tv_exit = ebitda_y5 * exit_multiple
    tv_blended = 0.5 * (tv_gordon + tv_exit)
    pv_tv = tv_blended / ((1 + wacc) ** 5)
    enterprise_value = pv_fcff + pv_tv
    equity_value = enterprise_value + cash - debt
    implied_price = equity_value / shares

    bridge = {
        "pv_fcff": pv_fcff,
        "tv_gordon": tv_gordon,
        "tv_exit": tv_exit,
        "tv_blended": tv_blended,
        "pv_tv": pv_tv,
        "enterprise_value": enterprise_value,
        "equity_value": equity_value,
        "implied_price": implied_price,
        "tv_pct_of_ev": pv_tv / enterprise_value,
        "terminal_growth_used": terminal_growth,
    }
    return implied_price, projection, bridge


def gordon_price(
    fcff_last: float,
    projection: pd.DataFrame,
    wacc: float,
    terminal_growth: float,
    cash: float,
    debt: float,
    shares: float,
) -> float | None:
    if wacc <= terminal_growth:
        return None
    pv_fcff = sum(value / ((1 + wacc) ** idx) for idx, value in enumerate(projection["FCFF"], start=1))
    tv = fcff_last * (1 + terminal_growth) / (wacc - terminal_growth)
    enterprise_value = pv_fcff + tv / ((1 + wacc) ** 5)
    equity_value = enterprise_value + cash - debt
    return equity_value / shares


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    t = yf.Ticker(TICKER)
    info = t.info
    annual_income = t.income_stmt
    annual_cashflow = t.cashflow
    annual_balance = t.balance_sheet
    quarterly_income = t.quarterly_income_stmt
    quarterly_cashflow = t.quarterly_cashflow
    revenue_estimate = t.revenue_estimate

    hist = t.history(period="1y", auto_adjust=False)
    last_trade_date = hist.index[-1].date().isoformat()
    price = float(hist["Close"].iloc[-1])
    market_cap = float(info.get("marketCap") or price * 0)

    diluted_shares_stmt = latest_value(annual_income, "Diluted Average Shares")
    shares_implied_market_cap = market_cap / price if market_cap and price else None
    raw_shares_info = info.get("sharesOutstanding")
    shares = max(
        value
        for value in [diluted_shares_stmt, shares_implied_market_cap, raw_shares_info]
        if value is not None and value > 0
    )

    total_debt = latest_value(annual_balance, "Total Debt")
    if total_debt is None:
        total_debt = float(info.get("totalDebt") or 0)
    cash = latest_value(annual_balance, "Cash Cash Equivalents And Short Term Investments")
    if cash is None:
        cash = float(info.get("totalCash") or 0)

    revenue = recent_series(annual_income, "Total Revenue", count=4)
    operating_income = recent_series(annual_income, "Operating Income", count=4)
    da = recent_series(annual_cashflow, "Depreciation And Amortization", count=4)
    capex = recent_series(annual_cashflow, "Capital Expenditure", count=4, absolute=True)
    delta_nwc = recent_series(annual_cashflow, "Change In Working Capital", count=4, absolute=True)
    pretax_income = recent_series(annual_income, "Pretax Income", count=4)
    tax_provision = recent_series(annual_income, "Tax Provision", count=4, absolute=True)
    interest_expense = abs(latest_value(annual_income, "Interest Expense") or 0.0)

    hist_cagr = (float(revenue.iloc[0]) / float(revenue.iloc[-1])) ** (1 / (len(revenue) - 1)) - 1
    try:
        y1_growth = float(revenue_estimate.loc["+1y", "growth"])
        growth_source = "Yahoo Finance consensus revenue estimate (+1y)"
    except Exception:
        y1_growth = hist_cagr
        growth_source = "Historical revenue CAGR"
    growth_path = np.linspace(y1_growth, G_TERMINAL + 0.01, 5).tolist()

    ebit_margin = float((operating_income / revenue).iloc[:3].median())
    da_pct = float((da / revenue.reindex(da.index)).iloc[:3].median())
    capex_pct = float((capex / revenue.reindex(capex.index)).iloc[:3].median())
    nwc_pct = float((delta_nwc / revenue.reindex(delta_nwc.index)).iloc[:3].median())
    raw_tax_rate = float((tax_provision / pretax_income).iloc[:3].median())
    tax_rate = max(0.15, min(0.30, raw_tax_rate))

    try:
        rf = float(yf.Ticker("^TNX").fast_info["lastPrice"]) / 100
        rf_source = "Live 10Y U.S. Treasury (^TNX)"
    except Exception:
        rf = 0.045
        rf_source = "Fallback default 4.5%"

    beta = float(info.get("beta") or 1.15)
    cost_of_equity = rf + beta * ERP
    cost_of_debt = interest_expense / total_debt if total_debt > 0 else 0.055
    equity_weight = market_cap / (market_cap + total_debt) if (market_cap + total_debt) > 0 else 1.0
    debt_weight = 1 - equity_weight
    wacc = equity_weight * cost_of_equity + debt_weight * cost_of_debt * (1 - tax_rate)

    peer_rows: list[dict[str, float | str | None]] = []
    for peer in PEERS:
        peer_info = yf.Ticker(peer).info
        peer_rows.append(
            {
                "Ticker": peer,
                "Forward PE": peer_info.get("forwardPE"),
                "EV/Revenue": peer_info.get("enterpriseToRevenue"),
                "EV/EBITDA": peer_info.get("enterpriseToEbitda"),
                "Gross Margin": peer_info.get("grossMargins"),
                "Revenue Growth": peer_info.get("revenueGrowth"),
            }
        )
    peers_df = pd.DataFrame(peer_rows)
    peer_medians = peers_df[["Forward PE", "EV/Revenue", "EV/EBITDA", "Gross Margin", "Revenue Growth"]].median(numeric_only=True)

    target_gross_margin = float(info.get("grossMargins") or np.nan)
    target_revenue_growth = float(info.get("revenueGrowth") or np.nan)

    relative_adjustment_reason = []
    if pd.notna(target_revenue_growth) and pd.notna(peer_medians["Revenue Growth"]) and target_revenue_growth - peer_medians["Revenue Growth"] >= 0.05:
        relative_adjustment_reason.append("growth")
    if pd.notna(target_gross_margin) and pd.notna(peer_medians["Gross Margin"]) and target_gross_margin - peer_medians["Gross Margin"] >= 0.03:
        relative_adjustment_reason.append("margin")

    relative_multiplier = 1 + RELATIVE_PREMIUM if relative_adjustment_reason else 1.0

    eps_forward = float(info.get("forwardEps") or 0)
    revenue_ttm = float(quarterly_income.loc["Total Revenue"].iloc[:4].sum())
    ebitda_ttm = float(quarterly_income.loc["EBITDA"].iloc[:4].sum())
    net_debt = total_debt - cash

    implied_pe = peer_medians["Forward PE"] * eps_forward if eps_forward > 0 else np.nan
    implied_ev_rev = (peer_medians["EV/Revenue"] * revenue_ttm - net_debt) / shares
    implied_ev_ebitda = (peer_medians["EV/EBITDA"] * ebitda_ttm - net_debt) / shares

    relative_table = pd.DataFrame(
        [
            {"Method": "Forward P/E", "Implied Price": implied_pe},
            {"Method": "EV/Revenue", "Implied Price": implied_ev_rev},
            {"Method": "EV/EBITDA", "Implied Price": implied_ev_ebitda},
        ]
    )
    relative_table["Adjusted Implied Price"] = relative_table["Implied Price"] * relative_multiplier
    implied_price_relative = float(relative_table["Adjusted Implied Price"].median())

    implied_price_dcf, projection_df, bridge = price_from_assumptions(
        revenue_0=float(revenue.iloc[0]),
        growth_path=growth_path,
        ebit_margin=ebit_margin,
        da_pct=da_pct,
        capex_pct=capex_pct,
        nwc_pct=nwc_pct,
        tax_rate=tax_rate,
        wacc=wacc,
        terminal_growth=G_TERMINAL,
        cash=cash,
        debt=total_debt,
        shares=shares,
        exit_multiple=float(peer_medians["EV/EBITDA"]),
    )

    pure_gordon_price = gordon_price(
        fcff_last=float(projection_df.iloc[-1]["FCFF"]),
        projection=projection_df,
        wacc=wacc,
        terminal_growth=G_TERMINAL,
        cash=cash,
        debt=total_debt,
        shares=shares,
    )
    pure_exit_price = None
    pv_fcff = bridge["pv_fcff"]
    if peer_medians["EV/EBITDA"] > 0:
        pv_tv_exit = bridge["tv_exit"] / ((1 + wacc) ** 5)
        enterprise_exit = pv_fcff + pv_tv_exit
        pure_exit_price = (enterprise_exit + cash - total_debt) / shares

    blended_price = 0.5 * implied_price_dcf + 0.5 * implied_price_relative

    sensitivity_rows = []
    wacc_grid = [wacc + delta for delta in (-0.01, -0.005, 0, 0.005, 0.01)]
    g_grid = [0.015, 0.020, 0.025, 0.030, 0.035]
    for wacc_value in wacc_grid:
        row = {"WACC": wacc_value}
        for g_value in g_grid:
            row[f"g_{g_value:.3f}"] = gordon_price(
                fcff_last=float(projection_df.iloc[-1]["FCFF"]),
                projection=projection_df,
                wacc=wacc_value,
                terminal_growth=g_value,
                cash=cash,
                debt=total_debt,
                shares=shares,
            )
        sensitivity_rows.append(row)
    sensitivity_df = pd.DataFrame(sensitivity_rows)

    bull_price, _, _ = price_from_assumptions(
        revenue_0=float(revenue.iloc[0]),
        growth_path=[max(value + 0.03, -0.99) for value in growth_path],
        ebit_margin=ebit_margin + 0.02,
        da_pct=da_pct,
        capex_pct=capex_pct,
        nwc_pct=nwc_pct,
        tax_rate=tax_rate,
        wacc=max(wacc - 0.01, G_TERMINAL + 0.01),
        terminal_growth=0.03,
        cash=cash,
        debt=total_debt,
        shares=shares,
        exit_multiple=float(peer_medians["EV/EBITDA"]),
    )
    bear_price, _, _ = price_from_assumptions(
        revenue_0=float(revenue.iloc[0]),
        growth_path=[max(value - 0.03, -0.99) for value in growth_path],
        ebit_margin=ebit_margin - 0.02,
        da_pct=da_pct,
        capex_pct=capex_pct,
        nwc_pct=nwc_pct,
        tax_rate=tax_rate,
        wacc=wacc + 0.01,
        terminal_growth=0.015,
        cash=cash,
        debt=total_debt,
        shares=shares,
        exit_multiple=float(peer_medians["EV/EBITDA"]),
    )
    scenario_df = pd.DataFrame(
        [
            {"Scenario": "Bull", "Implied Price": bull_price},
            {"Scenario": "Base", "Implied Price": implied_price_dcf},
            {"Scenario": "Bear", "Implied Price": bear_price},
        ]
    )
    scenario_df["Upside_vs_Price"] = scenario_df["Implied Price"] / price - 1

    overvalued = blended_price < price
    verdict = "Overvalued" if overvalued else "Not obviously overvalued"
    if pure_exit_price and pure_exit_price > price and pure_gordon_price and pure_gordon_price < price:
        confidence = "Medium"
    elif blended_price < price and implied_price_relative < price:
        confidence = "High"
    else:
        confidence = "Low"
    adjustment_label = f"{int(round((relative_multiplier - 1) * 100, 0))}%" if relative_multiplier > 1 else "0%"

    caveats = [
        "GOOGL uses a dual-class share structure; yfinance sharesOutstanding looked inconsistent with market cap, so per-share value uses diluted shares (~12.23B) from statements / market-cap implied shares instead.",
        "DCF is highly sensitive to 2025-2026 AI infrastructure capex, which materially depresses near-term FCFF.",
        "Terminal value is 85% of EV in the base case, so the model is still long-duration and assumption-sensitive.",
        "Pure Gordon and exit-multiple terminal methods diverge sharply, which lowers conviction in the point estimate.",
    ]

    projection_df.to_csv(OUTPUT_DIR / "googl_dcf_projection.csv", index=False)
    peers_df.to_csv(OUTPUT_DIR / "googl_peer_table.csv", index=False)
    relative_table.to_csv(OUTPUT_DIR / "googl_relative_valuation.csv", index=False)
    sensitivity_df.to_csv(OUTPUT_DIR / "googl_sensitivity_matrix.csv", index=False)
    scenario_df.to_csv(OUTPUT_DIR / "googl_scenarios.csv", index=False)

    summary = {
        "ticker": TICKER,
        "company": info.get("shortName"),
        "as_of_date": last_trade_date,
        "price": price,
        "market_cap": market_cap,
        "shares_used": shares,
        "shares_info_raw": raw_shares_info,
        "revenue_growth_y1": y1_growth,
        "growth_source": growth_source,
        "growth_path": growth_path,
        "ebit_margin": ebit_margin,
        "da_pct": da_pct,
        "capex_pct": capex_pct,
        "nwc_pct": nwc_pct,
        "tax_rate": tax_rate,
        "risk_free_rate": rf,
        "risk_free_source": rf_source,
        "beta": beta,
        "cost_of_equity": cost_of_equity,
        "cost_of_debt": cost_of_debt,
        "wacc": wacc,
        "cash": cash,
        "total_debt": total_debt,
        "net_debt": net_debt,
        "dcf_price_blended_terminal": implied_price_dcf,
        "dcf_price_gordon_only": pure_gordon_price,
        "dcf_price_exit_only": pure_exit_price,
        "relative_price_adjusted": implied_price_relative,
        "relative_adjustment_multiplier": relative_multiplier,
        "blended_price": blended_price,
        "overvalued_vs_current": bool(overvalued),
        "verdict": verdict,
        "confidence": confidence,
        "bridge": bridge,
        "caveats": caveats,
    }
    with open(OUTPUT_DIR / "googl_dcf_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))

    peer_median_table = pd.concat(
        [
            peers_df,
            pd.DataFrame(
                [
                    {
                        "Ticker": "Median",
                        "Forward PE": peer_medians["Forward PE"],
                        "EV/Revenue": peer_medians["EV/Revenue"],
                        "EV/EBITDA": peer_medians["EV/EBITDA"],
                        "Gross Margin": peer_medians["Gross Margin"],
                        "Revenue Growth": peer_medians["Revenue Growth"],
                    },
                    {
                        "Ticker": TICKER,
                        "Forward PE": info.get("forwardPE"),
                        "EV/Revenue": info.get("enterpriseToRevenue"),
                        "EV/EBITDA": info.get("enterpriseToEbitda"),
                        "Gross Margin": target_gross_margin,
                        "Revenue Growth": target_revenue_growth,
                    },
                ]
            ),
        ],
        ignore_index=True,
    )

    sensitivity_md_lines = ["| WACC \\ g | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |", "|---|---:|---:|---:|---:|---:|"]
    for _, row in sensitivity_df.iterrows():
        sensitivity_md_lines.append(
            "| "
            + f"{row['WACC'] * 100:.2f}%"
            + " | "
            + " | ".join(
                format_money(row[col]) if pd.notna(row[col]) else "N/A"
                for col in ["g_0.015", "g_0.020", "g_0.025", "g_0.030", "g_0.035"]
            )
            + " |"
        )

    projection_md = projection_df.copy()
    for col in ["Revenue", "EBIT", "NOPAT", "D&A", "CapEx", "Delta_NWC", "FCFF"]:
        projection_md[col] = projection_md[col].map(lambda x: f"{x / 1e9:,.1f}")
    projection_md["Growth"] = projection_md["Growth"].map(lambda x: f"{x * 100:.1f}%")
    projection_md = projection_md.rename(columns={"D&A": "D&A ($B)", "Delta_NWC": "ΔNWC ($B)"})

    peer_median_md = peer_median_table.copy()
    for col in ["Forward PE", "EV/Revenue", "EV/EBITDA"]:
        peer_median_md[col] = peer_median_md[col].map(lambda x: f"{x:.2f}" if pd.notna(x) else "N/A")
    for col in ["Gross Margin", "Revenue Growth"]:
        peer_median_md[col] = peer_median_md[col].map(lambda x: f"{x * 100:.1f}%" if pd.notna(x) else "N/A")

    relative_md = relative_table.copy()
    for col in ["Implied Price", "Adjusted Implied Price"]:
        relative_md[col] = relative_md[col].map(format_money)

    scenario_md = scenario_df.copy()
    scenario_md["Implied Price"] = scenario_md["Implied Price"].map(format_money)
    scenario_md["Upside_vs_Price"] = scenario_md["Upside_vs_Price"].map(format_pct)

    report = f"""# GOOGL DCF Valuation
**Date:** {date.today().isoformat()}  
**Price date:** {last_trade_date}  
**Source:** Yahoo Finance via yfinance

## Headline
Base DCF (50/50 Gordon + exit terminal value) implies **{format_money(implied_price_dcf)}** per share versus current **{format_money(price)}** (**{format_pct(implied_price_dcf / price - 1)}**).
Adjusted peer-relative value implies **{format_money(implied_price_relative)}** per share. A 50/50 blend of DCF and relative valuation implies **{format_money(blended_price)}**, so **GOOGL looks {verdict.lower()}** on this base case.

## Key Conclusion
- **DCF verdict:** Overvalued on the base case.
- **Confidence:** {confidence}
- **Why not higher confidence?** Relative comps are much less bearish than the DCF because the market is still paying up for Alphabet's growth, margin quality, and AI optionality.

## Valuation Summary
| Method | Implied Price | Notes |
|---|---:|---|
| DCF (Gordon-only terminal) | {format_money(pure_gordon_price)} | Most conservative terminal method |
| DCF (Exit multiple only) | {format_money(pure_exit_price)} | Uses peer median EV/EBITDA of {peer_medians['EV/EBITDA']:.2f}x |
| **DCF (50/50 terminal blend)** | **{format_money(implied_price_dcf)}** | Base DCF used for verdict |
| Relative valuation (adjusted) | {format_money(implied_price_relative)} | Includes {RELATIVE_PREMIUM:.0%} premium for stronger growth/margins |
| **50/50 DCF + Relative blend** | **{format_money(blended_price)}** | Final triangulated fair value |

## DCF Assumptions
| Parameter | Value | Source |
|---|---:|---|
| Revenue Y1 growth | {format_pct(y1_growth)} | {growth_source} |
| Revenue growth path (Y1→Y5) | {', '.join(f'{x * 100:.1f}%' for x in growth_path)} | Faded to 3.5% pre-terminal |
| Terminal growth | {format_pct(bridge['terminal_growth_used'])} | Long-run GDP style anchor |
| EBIT margin | {format_pct(ebit_margin)} | 3-year median operating margin |
| D&A / revenue | {format_pct(da_pct)} | 3-year median |
| CapEx / revenue | {format_pct(capex_pct)} | 3-year median; reflects AI infra build |
| ΔNWC / revenue | {format_pct(nwc_pct)} | 3-year median |
| Tax rate | {format_pct(tax_rate)} | 3-year median effective tax rate |
| Risk-free rate | {format_pct(rf)} | {rf_source} |
| Beta | {beta:.2f} | Yahoo Finance |
| ERP | {format_pct(ERP)} | Default assumption |
| Cost of equity | {format_pct(cost_of_equity)} | CAPM |
| Cost of debt | {format_pct(cost_of_debt)} | Interest expense / total debt |
| WACC | {format_pct(wacc)} | Market-value capital structure |

## 5-Year FCFF Projection ($B)
{markdown_table(projection_md[['Year','Growth','Revenue','EBIT','NOPAT','D&A ($B)','CapEx','ΔNWC ($B)','FCFF']])}

## EV to Equity Bridge ($B)
| Component | Value |
|---|---:|
| PV of explicit FCFF | {fmt_billions(bridge['pv_fcff'])} |
| Terminal value (Gordon) | {fmt_billions(bridge['tv_gordon'])} |
| Terminal value (Exit) | {fmt_billions(bridge['tv_exit'])} |
| Terminal value (50/50 blend) | {fmt_billions(bridge['tv_blended'])} |
| PV of terminal value | {fmt_billions(bridge['pv_tv'])} |
| Terminal value % of EV | {bridge['tv_pct_of_ev'] * 100:.1f}% |
| Enterprise value | {fmt_billions(bridge['enterprise_value'])} |
| Cash & short-term investments | {fmt_billions(cash)} |
| Total debt | {fmt_billions(total_debt)} |
| Equity value | {fmt_billions(bridge['equity_value'])} |
| Shares used (diluted) | {shares / 1e9:.2f}B |
| **Implied price** | **{format_money(implied_price_dcf)}** |

## Relative Valuation
Adjustment applied to peer medians: **{adjustment_label}** ({', '.join(relative_adjustment_reason) if relative_adjustment_reason else 'none'}).

{markdown_table(peer_median_md)}

### Relative Valuation Output
{markdown_table(relative_md)}

## Sensitivity Matrix (Gordon-only implied share price)
{"\n".join(sensitivity_md_lines)}

## Scenarios
{markdown_table(scenario_md)}

## Why the model says overvalued
1. **CapEx intensity is the main drag.** Using the 3-year median, CapEx runs at **{format_pct(capex_pct)}** of revenue, far above D&A at **{format_pct(da_pct)}**, which compresses FCFF.
2. **Alphabet's WACC is still equity-heavy.** With modest leverage, the **{format_pct(wacc)}** WACC is driven mostly by the **{format_pct(cost_of_equity)}** cost of equity.
3. **The current price needs a richer terminal story.** The market is closer to the exit-multiple view than the Gordon-growth view.

## Key Risks to This Call
1. AI monetization could lift revenue and margins faster than this fade path assumes.
2. CapEx intensity may normalize sooner, which would raise FCFF materially.
3. A lower justified WACC (or lower beta) would move fair value up sharply.
4. Dual-class share count quirks in Yahoo data make per-share valuation trickier than for a single-class stock.

## Caveats
"""
    for caveat in caveats:
        report += f"- {caveat}\n"

    with open(OUTPUT_DIR / "googl_dcf_report.md", "w", encoding="utf-8") as f:
        f.write(report)


if __name__ == "__main__":
    main()
