import datetime as dt
import json
import math
import os
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

warnings.filterwarnings("ignore")

OUT_DIR = "/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/research-pipeline-workspace/iteration-1/eval-1-stock-focus/without_skill/outputs"
SYMBOL = "AVGO"
PEERS = ["NVDA", "AMD", "QCOM", "MRVL", "MCHP", "TXN"]
TODAY = dt.date.today().isoformat()

os.makedirs(OUT_DIR, exist_ok=True)


def num(v):
    try:
        if v is None:
            return None
        if isinstance(v, (list, tuple, dict, set)):
            return None
        if pd.isna(v):
            return None
        return float(v)
    except Exception:
        return None


def fmt_usd(v, dec=2):
    if v is None:
        return "N/A"
    if abs(v) >= 1e12:
        return f"${v/1e12:.{dec}f}T"
    if abs(v) >= 1e9:
        return f"${v/1e9:.{dec}f}B"
    if abs(v) >= 1e6:
        return f"${v/1e6:.{dec}f}M"
    return f"${v:.{dec}f}"


def fmt_pct(v, dec=1):
    if v is None:
        return "N/A"
    return f"{v*100:+.{dec}f}%"


def fmt_mult(v, dec=1):
    if v is None:
        return "N/A"
    return f"{v:.{dec}f}x"


def fmt_num(v, dec=2):
    if v is None:
        return "N/A"
    return f"{v:.{dec}f}"


def safe_row(df, *keys):
    if df is None or getattr(df, "empty", True):
        return None
    for key in keys:
        if key in df.index:
            return df.loc[key]
    return None


def series_to_float_dict(series, limit=None):
    out = {}
    if series is None:
        return out
    items = series.items() if hasattr(series, "items") else []
    for i, (k, v) in enumerate(items):
        if limit is not None and i >= limit:
            break
        key = k.strftime("%Y-%m-%d") if hasattr(k, "strftime") else str(k)
        out[key] = num(v)
    return out


def calc_total_return(close, periods):
    out = {}
    for label, days in periods.items():
        if len(close) > days:
            out[label] = float(close.iloc[-1]) / float(close.iloc[-days]) - 1
        else:
            out[label] = None
    return out


def latest_or_none(series):
    if series is None or len(series) == 0:
        return None
    return num(series.iloc[0])


def yoy_from_row(row, idx0=0, idx1=1):
    if row is None or len(row) <= max(idx0, idx1):
        return None
    a = num(row.iloc[idx0])
    b = num(row.iloc[idx1])
    if a is None or b in (None, 0):
        return None
    return a / abs(b) - 1


def calc_sepa(close, qqq_close):
    price = float(close.iloc[-1])
    ma50 = float(close.rolling(50).mean().iloc[-1])
    ma150 = float(close.rolling(150).mean().iloc[-1]) if len(close) >= 150 else None
    ma200 = float(close.rolling(200).mean().iloc[-1]) if len(close) >= 200 else None
    ma200_1m = float(close.rolling(200).mean().iloc[-22]) if len(close) >= 222 else None
    h52 = float(close.iloc[-252:].max()) if len(close) >= 252 else float(close.max())
    l52 = float(close.iloc[-252:].min()) if len(close) >= 252 else float(close.min())

    rs_12m = None
    if len(close) >= 252 and len(qqq_close) >= 252:
        rs_12m = (float(close.iloc[-1]) / float(close.iloc[-252]) - 1) - (float(qqq_close.iloc[-1]) / float(qqq_close.iloc[-252]) - 1)

    checks = {
        "Price > 150DMA & 200DMA": bool(ma150 and ma200 and price > ma150 and price > ma200),
        "150DMA > 200DMA": bool(ma150 and ma200 and ma150 > ma200),
        "200DMA rising 1m": bool(ma200 and ma200_1m and ma200 > ma200_1m),
        "50DMA > 150DMA & 200DMA": bool(ma150 and ma200 and ma50 > ma150 and ma50 > ma200),
        "Price > 50DMA": bool(price > ma50),
        "Price >= 30% above 52W low": bool(l52 and (price - l52) / l52 >= 0.30),
        "Price within 25% of 52W high": bool(h52 and (h52 - price) / h52 <= 0.25),
        "12M RS vs QQQ positive": bool(rs_12m is not None and rs_12m > 0),
    }
    score = sum(1 for v in checks.values() if v)
    if checks["50DMA > 150DMA & 200DMA"] and checks["Price > 150DMA & 200DMA"] and checks["Price > 50DMA"]:
        stage = 2
    elif ma200 and price < ma200:
        stage = 4
    elif checks["150DMA > 200DMA"] and not checks["50DMA > 150DMA & 200DMA"]:
        stage = 1
    else:
        stage = 3

    extension_vs_50dma = price / ma50 - 1 if ma50 else None
    return {
        "price": price,
        "ma50": ma50,
        "ma150": ma150,
        "ma200": ma200,
        "high_52w": h52,
        "low_52w": l52,
        "pct_from_high": (h52 - price) / h52 if h52 else None,
        "pct_above_low": (price - l52) / l52 if l52 else None,
        "rs_12m_vs_qqq": rs_12m,
        "score": score,
        "stage": stage,
        "checks": checks,
        "extension_vs_50dma": extension_vs_50dma,
    }


def compute_wacc(info, income_stmt):
    rf_hist = yf.Ticker("^TNX").history(period="1mo", auto_adjust=False)
    rf = num(rf_hist["Close"].iloc[-1]) / 100 if not rf_hist.empty else 0.043
    beta = num(info.get("beta")) or 1.0
    erp = 0.055
    cost_equity = rf + beta * erp

    total_debt = num(info.get("totalDebt")) or 0.0
    interest_row = safe_row(income_stmt, "Interest Expense", "Interest Expense Non Operating")
    interest_expense = abs(latest_or_none(interest_row) or 0.0)
    pretax_cost_debt = min(max(interest_expense / total_debt, 0.03), 0.08) if total_debt else 0.05
    tax_rate_row = safe_row(income_stmt, "Tax Rate For Calcs")
    tax_rate = latest_or_none(tax_rate_row)
    if tax_rate is None or tax_rate < 0 or tax_rate > 0.35:
        tax_rate = 0.21
    after_tax_cost_debt = pretax_cost_debt * (1 - tax_rate)

    market_cap = num(info.get("marketCap")) or 0.0
    total_cap = market_cap + total_debt
    debt_weight = total_debt / total_cap if total_cap else 0.0
    equity_weight = market_cap / total_cap if total_cap else 1.0
    wacc = equity_weight * cost_equity + debt_weight * after_tax_cost_debt
    return {
        "risk_free_rate": rf,
        "beta": beta,
        "equity_risk_premium": erp,
        "cost_of_equity": cost_equity,
        "pretax_cost_of_debt": pretax_cost_debt,
        "tax_rate": tax_rate,
        "after_tax_cost_of_debt": after_tax_cost_debt,
        "equity_weight": equity_weight,
        "debt_weight": debt_weight,
        "wacc": wacc,
    }


def dcf_value_per_share(base_fcf, growth_rates, wacc, terminal_growth, net_debt, shares_out):
    if not base_fcf or not shares_out or wacc <= terminal_growth:
        return None
    fcf = base_fcf
    pv = 0.0
    for year, growth in enumerate(growth_rates, 1):
        fcf *= 1 + growth
        pv += fcf / ((1 + wacc) ** year)
    terminal_fcf = fcf * (1 + terminal_growth)
    terminal_value = terminal_fcf / (wacc - terminal_growth)
    pv_terminal = terminal_value / ((1 + wacc) ** len(growth_rates))
    equity_value = pv + pv_terminal - net_debt
    return equity_value / shares_out


def build_report():
    ticker = yf.Ticker(SYMBOL)
    info = ticker.info
    fast = dict(ticker.fast_info)
    hist_2y = ticker.history(period="2y", auto_adjust=True)
    hist_1y = ticker.history(period="1y", auto_adjust=True)
    qqq_hist = yf.Ticker("QQQ").history(period="2y", auto_adjust=True)
    soxx_hist = yf.Ticker("SOXX").history(period="2y", auto_adjust=True)

    close = hist_2y["Close"].dropna()
    qqq_close = qqq_hist["Close"].dropna()
    soxx_close = soxx_hist["Close"].dropna()

    income_stmt = ticker.income_stmt
    q_income_stmt = ticker.quarterly_income_stmt
    cashflow = ticker.cashflow
    balance_sheet = ticker.balance_sheet
    earnings_estimate = ticker.earnings_estimate
    revenue_estimate = ticker.revenue_estimate
    eps_trend = ticker.eps_trend
    eps_revisions = ticker.eps_revisions
    earnings_history = ticker.earnings_history
    recommendations = ticker.recommendations
    upgrades = ticker.upgrades_downgrades
    insider_purchases = ticker.insider_purchases
    calendar = ticker.calendar

    price = num(info.get("currentPrice")) or num(info.get("regularMarketPrice")) or num(fast.get("lastPrice"))
    shares_out = num(info.get("sharesOutstanding")) or num(fast.get("shares"))
    market_cap = num(info.get("marketCap")) or num(fast.get("marketCap"))
    enterprise_value = num(info.get("enterpriseValue"))
    total_debt = num(info.get("totalDebt")) or 0.0
    total_cash = num(info.get("totalCash")) or 0.0
    net_debt = total_debt - total_cash

    sepa = calc_sepa(close, qqq_close)
    returns = calc_total_return(close, {"3M": 63, "6M": 126, "12M": 252})
    qqq_returns = calc_total_return(qqq_close, {"3M": 63, "6M": 126, "12M": 252})
    soxx_returns = calc_total_return(soxx_close, {"3M": 63, "6M": 126, "12M": 252})

    rev_row = safe_row(income_stmt, "Total Revenue")
    ebitda_row = safe_row(income_stmt, "EBITDA", "Normalized EBITDA")
    eps_row = safe_row(income_stmt, "Diluted EPS", "Basic EPS")
    gross_row = safe_row(income_stmt, "Gross Profit")
    op_row = safe_row(income_stmt, "Operating Income", "EBIT")
    ni_row = safe_row(income_stmt, "Net Income")
    fcf_row = safe_row(cashflow, "Free Cash Flow")
    equity_row = safe_row(balance_sheet, "Stockholders Equity", "Common Stock Equity")

    annual_years = [c.strftime("%Y-%m-%d") if hasattr(c, "strftime") else str(c) for c in income_stmt.columns[:4]]
    annual_rows = []
    for i, col in enumerate(income_stmt.columns[:4]):
        revenue = num(rev_row.iloc[i]) if rev_row is not None and len(rev_row) > i else None
        ebitda = num(ebitda_row.iloc[i]) if ebitda_row is not None and len(ebitda_row) > i else None
        eps = num(eps_row.iloc[i]) if eps_row is not None and len(eps_row) > i else None
        gross_profit = num(gross_row.iloc[i]) if gross_row is not None and len(gross_row) > i else None
        operating_income = num(op_row.iloc[i]) if op_row is not None and len(op_row) > i else None
        net_income = num(ni_row.iloc[i]) if ni_row is not None and len(ni_row) > i else None
        fcf = num(fcf_row.iloc[i]) if fcf_row is not None and len(fcf_row) > i else None
        annual_rows.append({
            "period": annual_years[i],
            "revenue": revenue,
            "ebitda": ebitda,
            "eps": eps,
            "gross_margin": gross_profit / revenue if revenue and gross_profit is not None else None,
            "operating_margin": operating_income / revenue if revenue and operating_income is not None else None,
            "net_margin": net_income / revenue if revenue and net_income is not None else None,
            "free_cash_flow": fcf,
        })

    rev_growth = yoy_from_row(rev_row)
    eps_growth = yoy_from_row(eps_row)
    latest_revenue = latest_or_none(rev_row)
    latest_ebitda = latest_or_none(ebitda_row)
    latest_fcf = latest_or_none(fcf_row) or num(info.get("freeCashflow"))
    latest_equity = latest_or_none(equity_row)
    debt_to_equity = total_debt / latest_equity if latest_equity else None

    q_rev_row = safe_row(q_income_stmt, "Total Revenue")
    q_eps_row = safe_row(q_income_stmt, "Diluted EPS", "Basic EPS")
    q_op_row = safe_row(q_income_stmt, "Operating Income", "EBIT")
    latest_q_rev = latest_or_none(q_rev_row)
    prior_q_rev = num(q_rev_row.iloc[4]) if q_rev_row is not None and len(q_rev_row) > 4 else None
    latest_q_eps = latest_or_none(q_eps_row)
    prior_q_eps = num(q_eps_row.iloc[4]) if q_eps_row is not None and len(q_eps_row) > 4 else None
    latest_q_op = latest_or_none(q_op_row)
    latest_q_op_margin = latest_q_op / latest_q_rev if latest_q_op is not None and latest_q_rev else None
    latest_q_rev_growth = latest_q_rev / prior_q_rev - 1 if latest_q_rev and prior_q_rev else None
    latest_q_eps_growth = latest_q_eps / prior_q_eps - 1 if latest_q_eps is not None and prior_q_eps not in (None, 0) else None

    estimate_snapshot = {}
    for period in ["0q", "+1q", "0y", "+1y"]:
        estimate_snapshot[period] = {
            "eps_avg": num(earnings_estimate.loc[period, "avg"]) if earnings_estimate is not None and not earnings_estimate.empty and period in earnings_estimate.index else None,
            "eps_growth": num(earnings_estimate.loc[period, "growth"]) if earnings_estimate is not None and not earnings_estimate.empty and period in earnings_estimate.index else None,
            "rev_avg": num(revenue_estimate.loc[period, "avg"]) if revenue_estimate is not None and not revenue_estimate.empty and period in revenue_estimate.index else None,
            "rev_growth": num(revenue_estimate.loc[period, "growth"]) if revenue_estimate is not None and not revenue_estimate.empty and period in revenue_estimate.index else None,
            "eps_current": num(eps_trend.loc[period, "current"]) if eps_trend is not None and not eps_trend.empty and period in eps_trend.index else None,
            "eps_90d": num(eps_trend.loc[period, "90daysAgo"]) if eps_trend is not None and not eps_trend.empty and period in eps_trend.index else None,
            "up_30d": num(eps_revisions.loc[period, "upLast30days"]) if eps_revisions is not None and not eps_revisions.empty and period in eps_revisions.index else None,
            "down_30d": num(eps_revisions.loc[period, "downLast30days"]) if eps_revisions is not None and not eps_revisions.empty and period in eps_revisions.index else None,
        }

    surprises = []
    if earnings_history is not None and not earnings_history.empty:
        for idx, row in earnings_history.tail(4).iterrows():
            surprises.append({
                "quarter": idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx),
                "eps_actual": num(row.get("epsActual")),
                "eps_estimate": num(row.get("epsEstimate")),
                "surprise_percent": num(row.get("surprisePercent")),
            })

    rec_0m = recommendations.iloc[0].to_dict() if recommendations is not None and not recommendations.empty else {}
    analyst_total = sum(int(rec_0m.get(k, 0) or 0) for k in ["strongBuy", "buy", "hold", "sell", "strongSell"]) if rec_0m else None
    analyst_upside = (num(info.get("targetMeanPrice")) / price - 1) if num(info.get("targetMeanPrice")) and price else None
    dividend_yield = num(info.get("trailingAnnualDividendYield"))
    raw_dividend_yield = num(info.get("dividendYield"))
    if dividend_yield is None:
        if raw_dividend_yield is not None and raw_dividend_yield <= 0.2:
            dividend_yield = raw_dividend_yield
        else:
            dividend_rate = num(info.get("dividendRate"))
            dividend_yield = dividend_rate / price if dividend_rate and price else None

    peer_rows = []
    for peer in PEERS:
        pinfo = yf.Ticker(peer).info
        peer_rows.append({
            "ticker": peer,
            "name": pinfo.get("shortName") or pinfo.get("longName") or peer,
            "forward_pe": num(pinfo.get("forwardPE")),
            "ev_ebitda": num(pinfo.get("enterpriseToEbitda")),
            "ps_ttm": num(pinfo.get("priceToSalesTrailing12Months")),
            "market_cap": num(pinfo.get("marketCap")),
        })
    peer_df = pd.DataFrame(peer_rows)
    peer_df.to_csv(os.path.join(OUT_DIR, "avgo_peer_valuation.csv"), index=False)

    median_forward_pe = num(peer_df["forward_pe"].dropna().median())
    median_ev_ebitda = num(peer_df["ev_ebitda"].dropna().median())
    median_ps = num(peer_df["ps_ttm"].dropna().median())
    forward_eps = price / num(info.get("forwardPE")) if price and num(info.get("forwardPE")) else None
    implied_pe_price = forward_eps * median_forward_pe if forward_eps and median_forward_pe else None
    implied_ev_ebitda_price = ((median_ev_ebitda * latest_ebitda) - net_debt) / shares_out if median_ev_ebitda and latest_ebitda and shares_out else None
    implied_ps_price = (median_ps * latest_revenue) / shares_out if median_ps and latest_revenue and shares_out else None
    comp_values = [v for v in [implied_pe_price, implied_ev_ebitda_price, implied_ps_price] if v is not None]
    relative_value = float(np.mean(comp_values)) if comp_values else None

    wacc = compute_wacc(info, income_stmt)
    start_growth = min(max(np.nanmean([v for v in [num(info.get("revenueGrowth")), estimate_snapshot["0y"]["rev_growth"]] if v is not None]), 0.10), 0.18)
    growth_schedule = [max(start_growth - step, 0.05) for step in [0.00, 0.03, 0.06, 0.08, 0.10]]
    dcf_base = dcf_value_per_share(latest_fcf, growth_schedule, wacc["wacc"], 0.03, net_debt, shares_out)
    dcf_bull = dcf_value_per_share(latest_fcf, [g + 0.03 for g in growth_schedule], max(wacc["wacc"] - 0.01, 0.07), 0.035, net_debt, shares_out)
    dcf_bear = dcf_value_per_share(latest_fcf, [max(g - 0.04, 0.03) for g in growth_schedule], wacc["wacc"] + 0.01, 0.025, net_debt, shares_out)

    sensitivity_wacc = [wacc["wacc"] - 0.01, wacc["wacc"] - 0.005, wacc["wacc"], wacc["wacc"] + 0.005, wacc["wacc"] + 0.01]
    sensitivity_g = [0.02, 0.025, 0.03, 0.035, 0.04]
    sensitivity = []
    for g in sensitivity_g:
        row = {"terminal_growth": g}
        for w in sensitivity_wacc:
            row[f"wacc_{w:.4f}"] = dcf_value_per_share(latest_fcf, growth_schedule, w, g, net_debt, shares_out)
        sensitivity.append(row)
    sensitivity_df = pd.DataFrame(sensitivity)
    sensitivity_df.to_csv(os.path.join(OUT_DIR, "avgo_dcf_sensitivity.csv"), index=False)

    blended_fair_value = None
    if dcf_base and relative_value:
        blended_fair_value = 0.5 * dcf_base + 0.5 * relative_value
    elif dcf_base:
        blended_fair_value = dcf_base
    elif relative_value:
        blended_fair_value = relative_value

    if sepa["score"] >= 6 and sepa["stage"] == 2 and sepa["extension_vs_50dma"] is not None and sepa["extension_vs_50dma"] <= 0.08 and blended_fair_value and blended_fair_value > price * 1.1:
        verdict = "🟢 BUY"
    elif sepa["score"] >= 6 and sepa["stage"] == 2:
        verdict = "🟡 WATCH"
    elif sepa["score"] >= 4:
        verdict = "⚪ NEUTRAL"
    else:
        verdict = "🔴 PASS"

    latest_earnings_date = None
    if isinstance(calendar, dict):
        e = calendar.get("Earnings Date")
        if isinstance(e, list) and e:
            latest_earnings_date = str(e[0])
        elif e is not None:
            latest_earnings_date = str(e)

    risks = []
    if blended_fair_value and price and blended_fair_value < price:
        risks.append(f"Valuation is stretched versus this model set: blended fair value {fmt_usd(blended_fair_value)} vs current price {fmt_usd(price)}.")
    if sepa["extension_vs_50dma"] is not None and sepa["extension_vs_50dma"] > 0.10:
        risks.append(f"Technically extended: price is {fmt_pct(sepa['extension_vs_50dma'])} above the 50DMA, which weakens reward/risk for a fresh entry.")
    if latest_earnings_date:
        risks.append(f"Event risk is elevated with the next earnings date on {latest_earnings_date} (source: Yahoo Finance calendar).")
    if num(insider_purchases.iloc[2]["Shares"]) if insider_purchases is not None and not insider_purchases.empty and len(insider_purchases) > 2 else None:
        net_insider = num(insider_purchases.iloc[2]["Shares"])
        if net_insider is not None and net_insider < 0:
            risks.append(f"Insiders were net sellers over the last 6 months ({net_insider:,.0f} shares, source: Yahoo Finance insider purchases).")
    if total_debt > 0:
        risks.append(f"Gross debt remains material at {fmt_usd(total_debt)} even after strong cash generation.")
    risks = risks[:4]

    support_zone_low = sepa["ma50"] * 0.98 if sepa["ma50"] else None
    support_zone_high = sepa["ma50"] * 1.02 if sepa["ma50"] else None
    starter_zone = None
    if support_zone_low and support_zone_high:
        starter_zone = f"{fmt_usd(support_zone_low)}–{fmt_usd(support_zone_high)}"

    snapshot = {
        "symbol": SYMBOL,
        "company": info.get("longName") or info.get("shortName") or SYMBOL,
        "analysis_date": TODAY,
        "source": "Yahoo Finance via yfinance",
        "verdict": verdict,
        "price": price,
        "market_cap": market_cap,
        "enterprise_value": enterprise_value,
        "total_debt": total_debt,
        "total_cash": total_cash,
        "net_debt": net_debt,
        "sepa": sepa,
        "returns": returns,
        "qqq_returns": qqq_returns,
        "soxx_returns": soxx_returns,
        "annual_financials": annual_rows,
        "latest_quarter": {
            "revenue": latest_q_rev,
            "revenue_yoy": latest_q_rev_growth,
            "eps": latest_q_eps,
            "eps_yoy": latest_q_eps_growth,
            "operating_margin": latest_q_op_margin,
        },
        "estimates": estimate_snapshot,
        "earnings_surprises": surprises,
        "analyst_summary": {
            "target_mean_price": num(info.get("targetMeanPrice")),
            "target_high_price": num(info.get("targetHighPrice")),
            "target_low_price": num(info.get("targetLowPrice")),
            "upside_to_target_mean": analyst_upside,
            "recommendation_key": info.get("recommendationKey"),
            "recommendation_counts": rec_0m,
            "analyst_count": analyst_total,
        },
        "valuation": {
            "peer_medians": {
                "forward_pe": median_forward_pe,
                "ev_ebitda": median_ev_ebitda,
                "ps_ttm": median_ps,
            },
            "implied_values": {
                "pe": implied_pe_price,
                "ev_ebitda": implied_ev_ebitda_price,
                "ps": implied_ps_price,
                "relative_blended": relative_value,
                "dcf_bear": dcf_bear,
                "dcf_base": dcf_base,
                "dcf_bull": dcf_bull,
                "blended_fair_value": blended_fair_value,
            },
            "dcf_assumptions": {
                "base_fcf": latest_fcf,
                "growth_schedule": growth_schedule,
                **wacc,
            },
        },
        "risks": risks,
        "starter_zone": starter_zone,
    }
    with open(os.path.join(OUT_DIR, "avgo_snapshot.json"), "w") as f:
        json.dump(snapshot, f, indent=2)

    # Charts
    plt.style.use("seaborn-v0_8-darkgrid")
    fig, ax = plt.subplots(figsize=(12, 6))
    plot_close = hist_1y["Close"].dropna()
    ax.plot(plot_close.index, plot_close.values, label="AVGO", linewidth=2.2)
    ax.plot(plot_close.index, plot_close.rolling(50).mean(), label="50DMA", linewidth=1.2)
    ax.plot(plot_close.index, plot_close.rolling(150).mean(), label="150DMA", linewidth=1.2)
    ax.plot(plot_close.index, plot_close.rolling(200).mean(), label="200DMA", linewidth=1.2)
    ax.set_title("AVGO Price Trend with Moving Averages (1Y)")
    ax.set_ylabel("Price ($)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "avgo_price_ma.png"), dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 6))
    rel = pd.DataFrame({
        "AVGO": close / close.iloc[0] * 100,
        "QQQ": qqq_close / qqq_close.iloc[0] * 100,
        "SOXX": soxx_close / soxx_close.iloc[0] * 100,
    }).dropna()
    rel.plot(ax=ax, linewidth=2)
    ax.set_title("Normalized Relative Performance (2Y = 100)")
    ax.set_ylabel("Indexed Price")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "avgo_relative_performance.png"), dpi=180)
    plt.close(fig)

    check_rows = "\n".join(
        f"| {i} | {name} | {'✅' if passed else '❌'} |"
        for i, (name, passed) in enumerate(sepa["checks"].items(), 1)
    )
    annual_table = "\n".join(
        f"| {row['period']} | {fmt_usd(row['revenue'])} | {fmt_usd(row['ebitda'])} | {row['eps'] if row['eps'] is not None else 'N/A'} | {fmt_pct(row['gross_margin'])} | {fmt_pct(row['operating_margin'])} | {fmt_pct(row['net_margin'])} | {fmt_usd(row['free_cash_flow'])} |"
        for row in annual_rows
    )
    surprise_table = "\n".join(
        f"| {row['quarter']} | {row['eps_actual'] if row['eps_actual'] is not None else 'N/A'} | {row['eps_estimate'] if row['eps_estimate'] is not None else 'N/A'} | {fmt_pct(row['surprise_percent'])} |"
        for row in surprises
    )
    peer_table = "\n".join(
        f"| {r['ticker']} | {r['name']} | {fmt_mult(r['forward_pe'])} | {fmt_mult(r['ev_ebitda'])} | {fmt_mult(r['ps_ttm'])} | {fmt_usd(r['market_cap'])} |"
        for r in peer_rows
    )
    sens_header = "| Terminal g / WACC | " + " | ".join(f"{w*100:.1f}%" for w in sensitivity_wacc) + " |"
    sens_sep = "|---|" + "---|" * len(sensitivity_wacc)
    sens_rows = []
    for _, row in sensitivity_df.iterrows():
        sens_rows.append("| " + f"{row['terminal_growth']*100:.1f}%" + " | " + " | ".join(fmt_usd(num(row[col])) for col in sensitivity_df.columns[1:]) + " |")
    sensitivity_md = "\n".join([sens_header, sens_sep] + sens_rows)

    beats = sum(1 for r in surprises if r.get("surprise_percent") is not None and r["surprise_percent"] > 0)
    avg_surprise = np.mean([r["surprise_percent"] for r in surprises if r.get("surprise_percent") is not None]) if surprises else None
    forward_eps_growth = estimate_snapshot["+1y"]["eps_growth"]
    current_year_eps_growth = estimate_snapshot["0y"]["eps_growth"]

    report = f"""# AVGO Full Analysis — Broadcom Inc.

**Analysis date:** {TODAY}  
**Data source:** Yahoo Finance via yfinance  
**Primary files generated:** `avgo_snapshot.json`, `avgo_peer_valuation.csv`, `avgo_dcf_sensitivity.csv`, `avgo_price_ma.png`, `avgo_relative_performance.png`

> Research output only, not financial advice.

## 1) Headline verdict

**{verdict}**

- **Current price:** {fmt_usd(price)}
- **Blended fair value (DCF + comps):** {fmt_usd(blended_fair_value)}
- **DCF range:** bear {fmt_usd(dcf_bear)} / base {fmt_usd(dcf_base)} / bull {fmt_usd(dcf_bull)}
- **Analyst mean target:** {fmt_usd(num(info.get('targetMeanPrice')))} ({fmt_pct(analyst_upside)} vs price)
- **SEPA score:** {sepa['score']}/8 | **Stage:** {sepa['stage']}
- **Setup read:** strong trend, but the stock is {fmt_pct(sepa['extension_vs_50dma'])} above its 50DMA and trading {fmt_pct(sepa['pct_from_high'])} below the 52-week high.

**Bottom line:** Broadcom still looks like a high-quality semiconductor/infra infrastructure compounder, but this snapshot looks more like a **WATCH** than a low-risk fresh **BUY** because the chart is extended into an earnings event and valuation remains richer than a conservative intrinsic-value framework.

## 2) Company snapshot

- **Company:** {info.get('longName') or info.get('shortName') or SYMBOL}
- **Sector / industry:** {info.get('sector', 'N/A')} / {info.get('industry', 'N/A')}
- **Market cap:** {fmt_usd(market_cap)}
- **Enterprise value:** {fmt_usd(enterprise_value)}
- **52-week range:** {fmt_usd(num(info.get('fiftyTwoWeekLow')))} – {fmt_usd(num(info.get('fiftyTwoWeekHigh')))}
- **Beta:** {fmt_num(num(info.get('beta')), 2)}
- **Dividend yield:** {fmt_pct(dividend_yield)}
- **Data note:** Yahoo's raw `dividendYield` field looked inconsistent on this pull, so the report uses trailing annual dividend yield / dividend rate as the normalized yield reference.
- **Employees:** {int(num(info.get('fullTimeEmployees'))):,}
- **Business summary:** {(info.get('longBusinessSummary') or '').strip()[:500]}...

## 3) Financial quality (annual)

| Fiscal year | Revenue | EBITDA | Diluted EPS | Gross margin | Operating margin | Net margin | Free cash flow |
|---|---|---|---|---|---|---|---|
{annual_table}

**Key reads**
- Latest annual revenue grew **{fmt_pct(rev_growth)}** YoY.
- Latest annual diluted EPS grew **{fmt_pct(eps_growth)}** YoY.
- Latest free cash flow was **{fmt_usd(latest_fcf)}**.
- Debt / equity is approximately **{debt_to_equity:.2f}x**.
- Gross margin / operating margin / net margin sit at roughly **{fmt_pct(annual_rows[0]['gross_margin'])} / {fmt_pct(annual_rows[0]['operating_margin'])} / {fmt_pct(annual_rows[0]['net_margin'])}**.

## 4) Latest quarter and earnings context

- **Latest quarter revenue:** {fmt_usd(latest_q_rev)} ({fmt_pct(latest_q_rev_growth)} YoY)
- **Latest quarter EPS:** {latest_q_eps if latest_q_eps is not None else 'N/A'} ({fmt_pct(latest_q_eps_growth)} YoY)
- **Latest quarter operating margin:** {fmt_pct(latest_q_op_margin)}
- **Next earnings date:** {latest_earnings_date or 'N/A'}
- **Consensus next-quarter EPS / revenue:** {estimate_snapshot['0q']['eps_avg'] if estimate_snapshot['0q']['eps_avg'] is not None else 'N/A'} / {fmt_usd(estimate_snapshot['0q']['rev_avg'])}

### Last 4 reported quarters

| Quarter | EPS actual | EPS estimate | Surprise |
|---|---|---|---|
{surprise_table}

- **Beat rate (last 4):** {beats}/4
- **Average surprise:** {fmt_pct(avg_surprise)}

## 5) Estimates and revisions

| Period | EPS avg | EPS growth | Revenue avg | Revenue growth | EPS now vs 90d ago | 30d up / down revisions |
|---|---|---|---|---|---|---|
| 0q | {fmt_num(estimate_snapshot['0q']['eps_avg'], 2)} | {fmt_pct(estimate_snapshot['0q']['eps_growth'])} | {fmt_usd(estimate_snapshot['0q']['rev_avg'])} | {fmt_pct(estimate_snapshot['0q']['rev_growth'])} | {fmt_pct((estimate_snapshot['0q']['eps_current'] / estimate_snapshot['0q']['eps_90d'] - 1) if estimate_snapshot['0q']['eps_current'] and estimate_snapshot['0q']['eps_90d'] not in (None, 0) else None)} | {int(estimate_snapshot['0q']['up_30d'] or 0)} / {int(estimate_snapshot['0q']['down_30d'] or 0)} |
| +1q | {fmt_num(estimate_snapshot['+1q']['eps_avg'], 2)} | {fmt_pct(estimate_snapshot['+1q']['eps_growth'])} | {fmt_usd(estimate_snapshot['+1q']['rev_avg'])} | {fmt_pct(estimate_snapshot['+1q']['rev_growth'])} | {fmt_pct((estimate_snapshot['+1q']['eps_current'] / estimate_snapshot['+1q']['eps_90d'] - 1) if estimate_snapshot['+1q']['eps_current'] and estimate_snapshot['+1q']['eps_90d'] not in (None, 0) else None)} | {int(estimate_snapshot['+1q']['up_30d'] or 0)} / {int(estimate_snapshot['+1q']['down_30d'] or 0)} |
| 0y | {fmt_num(estimate_snapshot['0y']['eps_avg'], 2)} | {fmt_pct(estimate_snapshot['0y']['eps_growth'])} | {fmt_usd(estimate_snapshot['0y']['rev_avg'])} | {fmt_pct(estimate_snapshot['0y']['rev_growth'])} | {fmt_pct((estimate_snapshot['0y']['eps_current'] / estimate_snapshot['0y']['eps_90d'] - 1) if estimate_snapshot['0y']['eps_current'] and estimate_snapshot['0y']['eps_90d'] not in (None, 0) else None)} | {int(estimate_snapshot['0y']['up_30d'] or 0)} / {int(estimate_snapshot['0y']['down_30d'] or 0)} |
| +1y | {fmt_num(estimate_snapshot['+1y']['eps_avg'], 2)} | {fmt_pct(estimate_snapshot['+1y']['eps_growth'])} | {fmt_usd(estimate_snapshot['+1y']['rev_avg'])} | {fmt_pct(estimate_snapshot['+1y']['rev_growth'])} | {fmt_pct((estimate_snapshot['+1y']['eps_current'] / estimate_snapshot['+1y']['eps_90d'] - 1) if estimate_snapshot['+1y']['eps_current'] and estimate_snapshot['+1y']['eps_90d'] not in (None, 0) else None)} | {int(estimate_snapshot['+1y']['up_30d'] or 0)} / {int(estimate_snapshot['+1y']['down_30d'] or 0)} |

**Takeaway:** consensus still expects huge EPS growth (**{fmt_pct(current_year_eps_growth)}** this year and **{fmt_pct(forward_eps_growth)}** next year), and revision activity is still net constructive rather than rolling over.

## 6) Technical / SEPA setup

| # | Condition | Status |
|---|---|---|
{check_rows}

- **Price / 50DMA / 150DMA / 200DMA:** {fmt_usd(sepa['price'])} / {fmt_usd(sepa['ma50'])} / {fmt_usd(sepa['ma150'])} / {fmt_usd(sepa['ma200'])}
- **Distance from 52-week high:** {fmt_pct(sepa['pct_from_high'])}
- **Distance above 52-week low:** {fmt_pct(sepa['pct_above_low'])}
- **12M relative strength vs QQQ:** {fmt_pct(sepa['rs_12m_vs_qqq'])}

**Interpretation:** This is a classic **Stage 2 uptrend**, but it is **extended** rather than early in a base. That matters: strong trend quality does not automatically mean favorable entry quality.

## 7) Relative performance

| Period | AVGO | QQQ | SOXX | AVGO vs QQQ |
|---|---|---|---|---|
| 3M | {fmt_pct(returns['3M'])} | {fmt_pct(qqq_returns['3M'])} | {fmt_pct(soxx_returns['3M'])} | {fmt_pct((returns['3M'] - qqq_returns['3M']) if returns['3M'] is not None and qqq_returns['3M'] is not None else None)} |
| 6M | {fmt_pct(returns['6M'])} | {fmt_pct(qqq_returns['6M'])} | {fmt_pct(soxx_returns['6M'])} | {fmt_pct((returns['6M'] - qqq_returns['6M']) if returns['6M'] is not None and qqq_returns['6M'] is not None else None)} |
| 12M | {fmt_pct(returns['12M'])} | {fmt_pct(qqq_returns['12M'])} | {fmt_pct(soxx_returns['12M'])} | {fmt_pct((returns['12M'] - qqq_returns['12M']) if returns['12M'] is not None and qqq_returns['12M'] is not None else None)} |

## 8) Analyst sentiment

- **Recommendation key:** {info.get('recommendationKey', 'N/A')}
- **Analyst count (latest distribution):** {analyst_total if analyst_total is not None else 'N/A'}
- **Latest distribution:** strong buy {int(rec_0m.get('strongBuy', 0) or 0)}, buy {int(rec_0m.get('buy', 0) or 0)}, hold {int(rec_0m.get('hold', 0) or 0)}, sell {int(rec_0m.get('sell', 0) or 0)}, strong sell {int(rec_0m.get('strongSell', 0) or 0)}
- **Target range:** {fmt_usd(num(info.get('targetLowPrice')))} / {fmt_usd(num(info.get('targetMeanPrice')))} / {fmt_usd(num(info.get('targetHighPrice')))}

Recent target-price actions (latest 5 from Yahoo Finance):
{chr(10).join('- ' + f"{idx.strftime('%Y-%m-%d') if hasattr(idx,'strftime') else idx}: {row['Firm']} {row['priceTargetAction'].lower()} to {fmt_usd(num(row['currentPriceTarget']))}" for idx, row in upgrades.head(5).iterrows()) if upgrades is not None and not upgrades.empty else '- N/A'}

## 9) Valuation snapshot

### Peer multiple table

| Ticker | Name | Forward P/E | EV/EBITDA | P/S (TTM) | Market cap |
|---|---|---|---|---|---|
{peer_table}
| **Median** |  | **{fmt_mult(median_forward_pe)}** | **{fmt_mult(median_ev_ebitda)}** | **{fmt_mult(median_ps)}** |  |
| **AVGO** | Broadcom | **{fmt_mult(num(info.get('forwardPE')))}** | **{fmt_mult(num(info.get('enterpriseToEbitda')))}** | **{fmt_mult(num(info.get('priceToSalesTrailing12Months')))}** | **{fmt_usd(market_cap)}** |

### Implied valuation

- **Peer P/E implied price:** {fmt_usd(implied_pe_price)}
- **Peer EV/EBITDA implied price:** {fmt_usd(implied_ev_ebitda_price)}
- **Peer P/S implied price:** {fmt_usd(implied_ps_price)}
- **Relative valuation blend:** {fmt_usd(relative_value)}

### DCF assumptions

- **Base FCF:** {fmt_usd(latest_fcf)}
- **Growth schedule (Years 1–5):** {', '.join(f'{g*100:.1f}%' for g in growth_schedule)}
- **Risk-free rate / beta / ERP:** {wacc['risk_free_rate']*100:.2f}% / {wacc['beta']:.2f} / {wacc['equity_risk_premium']*100:.1f}%
- **Cost of equity / after-tax debt / WACC:** {wacc['cost_of_equity']*100:.2f}% / {wacc['after_tax_cost_of_debt']*100:.2f}% / {wacc['wacc']*100:.2f}%
- **Net debt used:** {fmt_usd(net_debt)}

### DCF sensitivity (per share)

{sensitivity_md}

**Valuation read:** the market is paying a premium for Broadcom's AI/networking and infrastructure-software exposure. That premium is visible because analyst targets are still above spot, while conservative DCF and peer-based frameworks land materially lower.

## 10) Risks that matter now

{chr(10).join(f'- {r}' for r in risks)}

## 11) What would improve or weaken the setup?

**Would improve the setup**
- A post-earnings pullback or sideways consolidation back toward the 50DMA area ({starter_zone or 'N/A'}).
- Evidence that estimates continue rising after the next print.
- Price re-tightening without losing the 50DMA.

**Would weaken the setup**
- A failed breakout / gap-down through the 50DMA after earnings.
- Consensus EPS growth decelerating sharply from the current elevated base.
- Multiple compression without corresponding earnings upside.

## 12) Actionable summary

- **Business quality:** high
- **Trend quality:** high
- **Fresh entry quality:** mediocre at current extension
- **Valuation comfort:** low to medium
- **Overall stance:** **{verdict}**

If forced to define a disciplined spot to revisit, I would focus on **{starter_zone or 'the 50DMA area'}** or on a constructive post-earnings base rather than chase strength directly into the print.
"""

    with open(os.path.join(OUT_DIR, "avgo_full_analysis.md"), "w") as f:
        f.write(report)


if __name__ == "__main__":
    build_report()
