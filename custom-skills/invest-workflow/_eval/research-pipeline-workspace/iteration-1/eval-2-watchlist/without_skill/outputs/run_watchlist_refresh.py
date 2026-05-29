from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

OUTPUT_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/research-pipeline-workspace/iteration-1/eval-2-watchlist/without_skill/outputs")
REPORTS_DIR = OUTPUT_DIR / "reports"
DATA_DIR = OUTPUT_DIR / "data"
TICKERS = ["GOOGL", "META", "NFLX"]
BENCHMARK = "QQQ"
ERP = 0.055
TERMINAL_GROWTH = 0.025
PEER_MAP = {
    "GOOGL": ["META", "AMZN", "MSFT", "AAPL", "NFLX"],
    "META": ["GOOGL", "AMZN", "NFLX", "SPOT", "SNAP"],
    "NFLX": ["GOOGL", "META", "SPOT", "ROKU", "DIS"],
}


def mkdirs() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)



def safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except Exception:
        pass
    try:
        return float(value)
    except Exception:
        return None



def get_row(df: pd.DataFrame | None, names: list[str]) -> pd.Series | None:
    if df is None or df.empty:
        return None
    for name in names:
        if name in df.index:
            return pd.to_numeric(df.loc[name], errors="coerce")
    return None



def latest_value(df: pd.DataFrame | None, names: list[str]) -> float | None:
    row = get_row(df, names)
    if row is None:
        return None
    row = row.dropna()
    return safe_float(row.iloc[0]) if not row.empty else None



def value_at(series: pd.Series | None, dt: Any) -> float | None:
    if series is None or series.empty or dt not in series.index:
        return None
    return safe_float(series.loc[dt])



def fmt_money(x: float | None, decimals: int = 2) -> str:
    if x is None or pd.isna(x):
        return "N/A"
    ax = abs(float(x))
    if ax >= 1_000_000_000_000:
        return f"${x / 1_000_000_000_000:.{decimals}f}T"
    if ax >= 1_000_000_000:
        return f"${x / 1_000_000_000:.{decimals}f}B"
    if ax >= 1_000_000:
        return f"${x / 1_000_000:.{decimals}f}M"
    return f"${x:,.{decimals}f}"



def fmt_money_plain(x: float | None, decimals: int = 2) -> str:
    if x is None or pd.isna(x):
        return "N/A"
    return f"${x:,.{decimals}f}"



def fmt_pct(x: float | None, decimals: int = 1) -> str:
    if x is None or pd.isna(x):
        return "N/A"
    return f"{x * 100:.{decimals}f}%"



def fmt_ratio(x: float | None, decimals: int = 2) -> str:
    if x is None or pd.isna(x):
        return "N/A"
    return f"{x:.{decimals}f}x"



def fmt_shares(x: float | None, decimals: int = 2) -> str:
    if x is None or pd.isna(x):
        return "N/A"
    ax = abs(float(x))
    if ax >= 1_000_000_000:
        return f"{x / 1_000_000_000:.{decimals}f}B"
    if ax >= 1_000_000:
        return f"{x / 1_000_000:.{decimals}f}M"
    return f"{x:,.0f}"



def trend_arrow(values: list[float | None]) -> str:
    vals = [v for v in values if v is not None and not pd.isna(v)]
    if len(vals) < 2:
        return "→"
    start, end = vals[0], vals[-1]
    if start == 0:
        return "→"
    change = end / start - 1
    if change > 0.05:
        return "↑"
    if change < -0.05:
        return "↓"
    return "→"



def markdown_table(df: pd.DataFrame) -> str:
    columns = [str(c) for c in df.columns]
    header = "| " + " | ".join(columns) + " |"
    sep = "|" + "|".join(["---"] * len(columns)) + "|"
    rows = []
    for _, row in df.iterrows():
        vals = ["N/A" if (isinstance(v, float) and pd.isna(v)) else str(v) for v in row.tolist()]
        rows.append("| " + " | ".join(vals) + " |")
    return "\n".join([header, sep, *rows])



def percent_return(series: pd.Series, periods: int) -> float | None:
    s = series.dropna()
    if len(s) <= periods:
        return None
    return float(s.iloc[-1] / s.iloc[-periods - 1] - 1)



def normalize_hist(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if not out.empty and getattr(out.index, "tz", None) is not None:
        out.index = out.index.tz_localize(None)
    return out



def get_consensus_summary(ticker: yf.Ticker, period: str) -> dict[str, Any]:
    earnings_est = ticker.earnings_estimate
    revenue_est = ticker.revenue_estimate
    eps_trend = ticker.eps_trend
    eps_revisions = ticker.eps_revisions

    eps_avg = earnings_est.loc[period, "avg"] if isinstance(earnings_est, pd.DataFrame) and not earnings_est.empty and period in earnings_est.index else None
    eps_low = earnings_est.loc[period, "low"] if isinstance(earnings_est, pd.DataFrame) and not earnings_est.empty and period in earnings_est.index else None
    eps_high = earnings_est.loc[period, "high"] if isinstance(earnings_est, pd.DataFrame) and not earnings_est.empty and period in earnings_est.index else None
    eps_analysts = earnings_est.loc[period, "numberOfAnalysts"] if isinstance(earnings_est, pd.DataFrame) and not earnings_est.empty and period in earnings_est.index else None
    rev_avg = revenue_est.loc[period, "avg"] if isinstance(revenue_est, pd.DataFrame) and not revenue_est.empty and period in revenue_est.index else None
    rev_analysts = revenue_est.loc[period, "numberOfAnalysts"] if isinstance(revenue_est, pd.DataFrame) and not revenue_est.empty and period in revenue_est.index else None
    current = eps_trend.loc[period, "current"] if isinstance(eps_trend, pd.DataFrame) and not eps_trend.empty and period in eps_trend.index else None
    d30 = eps_trend.loc[period, "30daysAgo"] if isinstance(eps_trend, pd.DataFrame) and not eps_trend.empty and period in eps_trend.index else None
    d90 = eps_trend.loc[period, "90daysAgo"] if isinstance(eps_trend, pd.DataFrame) and not eps_trend.empty and period in eps_trend.index else None
    up30 = eps_revisions.loc[period, "upLast30days"] if isinstance(eps_revisions, pd.DataFrame) and not eps_revisions.empty and period in eps_revisions.index else None
    down30 = eps_revisions.loc[period, "downLast30days"] if isinstance(eps_revisions, pd.DataFrame) and not eps_revisions.empty and period in eps_revisions.index else None

    eps_avg_f = safe_float(eps_avg)
    eps_low_f = safe_float(eps_low)
    eps_high_f = safe_float(eps_high)
    current_f = safe_float(current)
    d30_f = safe_float(d30)
    d90_f = safe_float(d90)

    return {
        "eps_consensus": eps_avg_f,
        "revenue_consensus": safe_float(rev_avg),
        "analysts": int(max([x for x in [safe_float(eps_analysts), safe_float(rev_analysts)] if x is not None], default=0)) or None,
        "rev30": (current_f / d30_f - 1) if current_f and d30_f else None,
        "rev90": (current_f / d90_f - 1) if current_f and d90_f else None,
        "eps_spread": (eps_high_f - eps_low_f) / eps_avg_f if eps_avg_f and eps_low_f is not None and eps_high_f is not None else None,
        "up30": int(up30) if safe_float(up30) is not None else None,
        "down30": int(down30) if safe_float(down30) is not None else None,
    }



def extract_last_earnings_info(ticker: yf.Ticker) -> tuple[dict[str, Any], pd.DataFrame]:
    earnings_dates = ticker.earnings_dates
    earnings_history = ticker.earnings_history
    if not isinstance(earnings_dates, pd.DataFrame):
        earnings_dates = pd.DataFrame()
    if not isinstance(earnings_history, pd.DataFrame):
        earnings_history = pd.DataFrame()

    if not earnings_dates.empty:
        earnings_dates = earnings_dates.copy()
        if getattr(earnings_dates.index, "tz", None) is not None:
            earnings_dates.index = earnings_dates.index.tz_localize(None)

    last_row = None
    if not earnings_dates.empty:
        dates = sorted(pd.Timestamp(idx).date() for idx in earnings_dates.index)
        if dates:
            last_earnings = dates[-1]
            last_row = {"last_earnings_date": str(last_earnings)}

    out = last_row or {"last_earnings_date": None}
    if not earnings_history.empty:
        eh = earnings_history.copy().reset_index(drop=False)
        date_col = eh.columns[0]
        eh[date_col] = pd.to_datetime(eh[date_col], errors="coerce")
        eh = eh.sort_values(date_col, ascending=False)
        row = eh.iloc[0]
        out.update(
            {
                "eps_estimate": safe_float(row.get("epsEstimate")),
                "eps_actual": safe_float(row.get("epsActual")),
                "revenue_estimate": safe_float(row.get("revenueEstimate")),
                "revenue_actual": safe_float(row.get("revenueActual")),
            }
        )
        out["beat_miss_table"] = eh.head(4)
    else:
        out["eps_estimate"] = None
        out["eps_actual"] = None
        out["revenue_estimate"] = None
        out["revenue_actual"] = None
        out["beat_miss_table"] = pd.DataFrame()
    return out, earnings_dates



def flatten_info(info: dict[str, Any], keys: list[str]) -> dict[str, Any]:
    return {k: info.get(k) for k in keys}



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
        fcff.append(fcff_value)
        rows.append(
            {
                "Year": f"Y{year}",
                "Revenue": revenue,
                "EBIT": ebit,
                "NOPAT": nopat,
                "D&A": da,
                "CapEx": capex,
                "ΔNWC": delta_nwc,
                "FCFF": fcff_value,
            }
        )
    projection = pd.DataFrame(rows)
    pv_fcff = sum(v / ((1 + wacc) ** idx) for idx, v in enumerate(fcff, start=1))
    ebitda_y5 = projection.iloc[-1]["EBIT"] + projection.iloc[-1]["D&A"]
    g_used = min(terminal_growth, wacc - 0.005)
    tv_gordon = fcff[-1] * (1 + g_used) / (wacc - g_used)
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
        "tv_pct_of_ev": pv_tv / enterprise_value if enterprise_value else np.nan,
        "terminal_growth_used": g_used,
    }
    return implied_price, projection, bridge



def gordon_price(
    projection: pd.DataFrame,
    cash: float,
    debt: float,
    shares: float,
    wacc: float,
    terminal_growth: float,
) -> float | None:
    if projection.empty or wacc <= terminal_growth:
        return None
    fcff = projection["FCFF"].tolist()
    pv_fcff = sum(v / ((1 + wacc) ** idx) for idx, v in enumerate(fcff, start=1))
    tv = fcff[-1] * (1 + terminal_growth) / (wacc - terminal_growth)
    enterprise_value = pv_fcff + tv / ((1 + wacc) ** len(fcff))
    equity_value = enterprise_value + cash - debt
    return equity_value / shares


@dataclass
class Analysis:
    ticker: str
    company: str
    analysis_date: str
    snapshot: dict[str, Any]
    financial_rows: list[dict[str, Any]]
    estimates: dict[str, Any]
    earnings: dict[str, Any]
    sepa_rows: list[dict[str, Any]]
    sepa_score: int
    stage: str
    pattern: str
    relative_returns: list[dict[str, Any]]
    sentiment: dict[str, Any]
    risks: list[str]
    deep_dive_verdict: str
    deep_dive_summary: str
    fair_value: dict[str, Any]
    entry: dict[str, Any]
    final_verdict: str
    final_summary: str
    price_history_file: str
    financial_csv_file: str
    json_file: str



def analyze_ticker(ticker_symbol: str, benchmark_close: pd.Series, rf: float) -> Analysis:
    ticker = yf.Ticker(ticker_symbol)
    info = ticker.info or {}
    hist_full = normalize_hist(ticker.history(period="2y", interval="1d", auto_adjust=False))
    hist_1y = normalize_hist(ticker.history(period="1y", interval="1d", auto_adjust=False))
    if hist_full.empty or hist_1y.empty:
        raise RuntimeError(f"No price history for {ticker_symbol}")

    close = hist_full["Close"].dropna()
    volume = hist_full["Volume"].dropna()
    analysis_date = str(pd.Timestamp(close.index[-1]).date())
    current_price = float(close.iloc[-1])
    start_of_year = pd.Timestamp(f"{pd.Timestamp(close.index[-1]).year}-01-01")
    ytd_slice = close[close.index >= start_of_year]
    ytd_return = float(current_price / ytd_slice.iloc[0] - 1) if not ytd_slice.empty else None

    market_cap = safe_float(info.get("marketCap"))
    snapshot = {
        "sector": info.get("sectorDisp") or info.get("sector") or "N/A",
        "industry": info.get("industryDisp") or info.get("industry") or "N/A",
        "market_cap": market_cap,
        "price": current_price,
        "low52": safe_float(info.get("fiftyTwoWeekLow")) or float(close.tail(252).min()),
        "high52": safe_float(info.get("fiftyTwoWeekHigh")) or float(close.tail(252).max()),
        "beta": safe_float(info.get("beta")),
        "ytd_return": ytd_return,
        "avg_volume": safe_float(info.get("averageVolume")) or safe_float(info.get("averageDailyVolume10Day")) or float(volume.tail(20).mean()),
        "forward_pe": safe_float(info.get("forwardPE")),
        "trailing_pe": safe_float(info.get("trailingPE")),
        "ev_ebitda": safe_float(info.get("enterpriseToEbitda")),
        "ps": safe_float(info.get("priceToSalesTrailing12Months")),
    }

    income_a = ticker.income_stmt
    income_q = ticker.quarterly_income_stmt
    cashflow_a = ticker.cashflow
    cashflow_q = ticker.quarterly_cashflow
    balance_a = ticker.balance_sheet
    revenue_estimate = ticker.revenue_estimate

    annual_dates = sorted([d for d in income_a.columns if pd.notna(d)])[-3:] if isinstance(income_a, pd.DataFrame) and not income_a.empty else []
    annual_rev = get_row(income_a, ["Total Revenue"])
    annual_ebitda = get_row(income_a, ["Normalized EBITDA", "EBITDA"])
    annual_eps = get_row(income_a, ["Diluted EPS", "Basic EPS"])
    annual_fcf = get_row(cashflow_a, ["Free Cash Flow"])
    annual_gp = get_row(income_a, ["Gross Profit"])
    annual_oi = get_row(income_a, ["Operating Income"])
    annual_ni = get_row(income_a, ["Net Income"])
    annual_debt = get_row(balance_a, ["Total Debt"])
    annual_equity = get_row(balance_a, ["Stockholders Equity", "StockholdersEquity"])

    quarter_rev = get_row(income_q, ["Total Revenue"])
    quarter_ebitda = get_row(income_q, ["Normalized EBITDA", "EBITDA"])
    quarter_eps = get_row(income_q, ["Diluted EPS", "Basic EPS"])
    quarter_fcf = get_row(cashflow_q, ["Free Cash Flow"])
    quarter_gp = get_row(income_q, ["Gross Profit"])
    quarter_oi = get_row(income_q, ["Operating Income"])
    quarter_ni = get_row(income_q, ["Net Income"])

    ttm_rev = safe_float(pd.to_numeric(quarter_rev.iloc[:4], errors="coerce").sum()) if quarter_rev is not None else None
    ttm_ebitda = safe_float(pd.to_numeric(quarter_ebitda.iloc[:4], errors="coerce").sum()) if quarter_ebitda is not None else None
    ttm_eps = safe_float(pd.to_numeric(quarter_eps.iloc[:4], errors="coerce").sum()) if quarter_eps is not None else None
    ttm_fcf = safe_float(pd.to_numeric(quarter_fcf.iloc[:4], errors="coerce").sum()) if quarter_fcf is not None else None
    ttm_gp = safe_float(pd.to_numeric(quarter_gp.iloc[:4], errors="coerce").sum()) if quarter_gp is not None else None
    ttm_oi = safe_float(pd.to_numeric(quarter_oi.iloc[:4], errors="coerce").sum()) if quarter_oi is not None else None
    ttm_ni = safe_float(pd.to_numeric(quarter_ni.iloc[:4], errors="coerce").sum()) if quarter_ni is not None else None

    annual_de_ratio = annual_debt / annual_equity.replace(0, np.nan) if annual_debt is not None and annual_equity is not None else None
    current_de_ratio = safe_float(info.get("totalDebt")) / float(annual_equity.iloc[0]) if safe_float(info.get("totalDebt")) and annual_equity is not None and not annual_equity.empty and safe_float(annual_equity.iloc[0]) else None

    financial_rows: list[dict[str, Any]] = []
    for dt in annual_dates:
        rev = value_at(annual_rev, dt)
        ebitda = value_at(annual_ebitda, dt)
        eps = value_at(annual_eps, dt)
        fcf = value_at(annual_fcf, dt)
        gp = value_at(annual_gp, dt)
        oi = value_at(annual_oi, dt)
        ni = value_at(annual_ni, dt)
        de = value_at(annual_de_ratio, dt) if annual_de_ratio is not None else None
        financial_rows.append(
            {
                "label": f"FY{pd.Timestamp(dt).year}",
                "revenue": rev,
                "ebitda": ebitda,
                "eps": eps,
                "fcf": fcf,
                "gross_margin": (gp / rev) if gp is not None and rev else None,
                "operating_margin": (oi / rev) if oi is not None and rev else None,
                "net_margin": (ni / rev) if ni is not None and rev else None,
                "de_ratio": de,
            }
        )

    financial_rows.append(
        {
            "label": "TTM",
            "revenue": ttm_rev,
            "ebitda": ttm_ebitda,
            "eps": ttm_eps,
            "fcf": ttm_fcf,
            "gross_margin": (ttm_gp / ttm_rev) if ttm_gp is not None and ttm_rev else None,
            "operating_margin": (ttm_oi / ttm_rev) if ttm_oi is not None and ttm_rev else None,
            "net_margin": (ttm_ni / ttm_rev) if ttm_ni is not None and ttm_rev else None,
            "de_ratio": current_de_ratio,
        }
    )

    estimates = {
        "current": get_consensus_summary(ticker, "0y"),
        "next": get_consensus_summary(ticker, "+1y"),
    }

    earnings_info, earnings_dates = extract_last_earnings_info(ticker)
    analysis_day = pd.Timestamp(analysis_date).date()
    earnings_points = []
    if isinstance(earnings_dates, pd.DataFrame) and not earnings_dates.empty:
        earnings_points = sorted({pd.Timestamp(d).date() for d in earnings_dates.index if pd.notna(d)})

    next_earnings = None
    future_points = [d for d in earnings_points if d >= analysis_day]
    if future_points:
        next_earnings = str(future_points[0])

    cal = ticker.calendar
    if isinstance(cal, pd.DataFrame) and not cal.empty:
        for col in cal.columns:
            val = cal[col].iloc[0]
            if "Earnings Date" in col and isinstance(val, (pd.Timestamp, str)):
                cal_date = pd.Timestamp(val).date()
                if cal_date >= analysis_day:
                    next_earnings = str(cal_date)
                    break
    elif isinstance(cal, dict):
        val = cal.get("Earnings Date")
        if isinstance(val, list) and val:
            cal_date = pd.Timestamp(val[0]).date()
            if cal_date >= analysis_day:
                next_earnings = str(cal_date)
        elif val is not None:
            cal_date = pd.Timestamp(val).date()
            if cal_date >= analysis_day:
                next_earnings = str(cal_date)

    past_points = [d for d in earnings_points if d <= analysis_day]
    last_earnings = str(past_points[-1]) if past_points else None
    days_to_next = (pd.Timestamp(next_earnings).date() - analysis_day).days if next_earnings else None
    days_since_last = (analysis_day - pd.Timestamp(last_earnings).date()).days if last_earnings else None
    if days_to_next is not None and 0 <= days_to_next <= 14:
        earnings_mode = "PREVIEW"
    elif days_since_last is not None and 0 <= days_since_last <= 14:
        earnings_mode = "RECAP"
    else:
        earnings_mode = "NEUTRAL"

    ma50 = float(close.tail(50).mean())
    ma150 = float(close.tail(150).mean())
    ma200 = float(close.tail(200).mean())
    ma200_prev20 = float(close.iloc[-220:-20].tail(200).mean()) if len(close) >= 220 else ma200
    low52 = float(close.tail(252).min())
    high52 = float(close.tail(252).max())
    stock_12m = percent_return(close, 252)
    qqq_12m = percent_return(benchmark_close, 252)

    sepa_conditions = [
        ("Price > 150DMA & 200DMA", current_price > ma150 and current_price > ma200, f"{fmt_money_plain(current_price)} > {fmt_money_plain(ma150)} & {fmt_money_plain(ma200)}"),
        ("150DMA > 200DMA", ma150 > ma200, f"{fmt_money_plain(ma150)} > {fmt_money_plain(ma200)}"),
        ("200DMA rising ≥1 month", ma200 > ma200_prev20, f"{fmt_money_plain(ma200_prev20)} → {fmt_money_plain(ma200)}"),
        ("50DMA > 150DMA & 200DMA", ma50 > ma150 and ma50 > ma200, f"{fmt_money_plain(ma50)} > {fmt_money_plain(ma150)} & {fmt_money_plain(ma200)}"),
        ("Price > 50DMA", current_price > ma50, f"{fmt_money_plain(current_price)} > {fmt_money_plain(ma50)}"),
        ("Price ≥30% above 52W low", current_price >= low52 * 1.3, f"{fmt_pct(current_price / low52 - 1)} above {fmt_money_plain(low52)}"),
        ("Price within 25% of 52W high", current_price >= high52 * 0.75, f"{fmt_pct(current_price / high52 - 1)} vs {fmt_money_plain(high52)}"),
        ("RS > QQQ (12M)", (stock_12m is not None and qqq_12m is not None and stock_12m > qqq_12m), f"{fmt_pct(stock_12m)} vs QQQ {fmt_pct(qqq_12m)}"),
    ]
    sepa_rows = [{"#": i + 1, "Condition": c[0], "Status": "✅" if c[1] else "❌", "Value": c[2]} for i, c in enumerate(sepa_conditions)]
    sepa_score = sum(1 for _, ok, _ in sepa_conditions if ok)
    if sepa_score >= 6 and all(ok for _, ok, _ in sepa_conditions[:5]):
        stage = "2"
    elif current_price < ma200:
        stage = "4"
    elif current_price < ma50:
        stage = "3"
    else:
        stage = "1/2"

    recent_high_60 = float(close.tail(60).max())
    recent_low_60 = float(close.tail(60).min())
    range_60 = recent_high_60 / recent_low_60 - 1 if recent_low_60 else None
    if range_60 is not None and range_60 <= 0.15 and current_price >= recent_high_60 * 0.95:
        pattern = "Flat Base"
    elif current_price >= recent_high_60 * 0.95:
        pattern = "Base-like consolidation"
    else:
        pattern = "No clean base"

    relative_returns = []
    for label, periods in [("3M", 63), ("6M", 126), ("12M", 252)]:
        stock_ret = percent_return(close, periods)
        bench_ret = percent_return(benchmark_close, periods)
        relative_returns.append({"Period": label, ticker_symbol: fmt_pct(stock_ret), BENCHMARK: fmt_pct(bench_ret), "Relative": fmt_pct((stock_ret - bench_ret) if stock_ret is not None and bench_ret is not None else None)})

    upgrades = ticker.upgrades_downgrades
    upgrades_rows = []
    if isinstance(upgrades, pd.DataFrame) and not upgrades.empty:
        up = upgrades.copy().reset_index(drop=False)
        date_col = up.columns[0]
        up[date_col] = pd.to_datetime(up[date_col], errors="coerce")
        cutoff = pd.Timestamp(analysis_date) - pd.Timedelta(days=90)
        up = up[up[date_col] >= cutoff].sort_values(date_col, ascending=False).head(8)
        for _, row in up.iterrows():
            upgrades_rows.append(
                {
                    "Date": str(pd.Timestamp(row[date_col]).date()) if pd.notna(row[date_col]) else "N/A",
                    "Firm": row.get("Firm", "N/A"),
                    "Action": row.get("Action", "N/A"),
                    "From → To": f"{row.get('FromGrade', 'N/A')} → {row.get('ToGrade', 'N/A')}",
                }
            )

    sentiment = {
        "recommendation_key": info.get("recommendationKey"),
        "recommendation_mean": safe_float(info.get("recommendationMean")),
        "analyst_count": safe_float(info.get("numberOfAnalystOpinions")),
        "target_mean": safe_float(info.get("targetMeanPrice")),
        "target_median": safe_float(info.get("targetMedianPrice")),
        "target_low": safe_float(info.get("targetLowPrice")),
        "target_high": safe_float(info.get("targetHighPrice")),
        "upgrades": upgrades_rows,
    }

    insider_transactions = ticker.insider_transactions
    insider_note = None
    if isinstance(insider_transactions, pd.DataFrame) and not insider_transactions.empty:
        sold = insider_transactions[insider_transactions.get("Shares", 0).fillna(0) < 0]
        bought = insider_transactions[insider_transactions.get("Shares", 0).fillna(0) > 0]
        insider_note = f"{len(sold)} sales / {len(bought)} buys in available insider-transactions feed"

    inst_holders = ticker.institutional_holders
    holder_note = None
    if isinstance(inst_holders, pd.DataFrame) and not inst_holders.empty:
        holder_note = f"largest reported institutional holder: {inst_holders.iloc[0]['Holder']} at {fmt_pct(safe_float(inst_holders.iloc[0].get('% Out')))}"

    risks = []
    if snapshot["trailing_pe"] and snapshot["trailing_pe"] > 25:
        risks.append(f"Valuation is still full at trailing P/E {fmt_ratio(snapshot['trailing_pe'])} and EV/EBITDA {fmt_ratio(snapshot['ev_ebitda'])}.")
    if ttm_fcf is not None and ttm_fcf < 0:
        risks.append(f"TTM free cash flow is negative at {fmt_money(ttm_fcf)}, so the thesis needs better cash conversion.")
    if days_to_next is not None:
        risks.append(f"Next earnings are in {days_to_next} days ({next_earnings}), which can overwhelm any technical setup.")
    if insider_note:
        risks.append(f"Insider tape: {insider_note}.")
    short_pct = safe_float(info.get("shortPercentOfFloat"))
    if short_pct is not None:
        risks.append(f"Short interest is {fmt_pct(short_pct)} of float.")
    if holder_note:
        risks.append(f"Ownership note: {holder_note}.")
    if not risks:
        risks.append("yfinance exposed limited risk metadata for this ticker; cross-check with filings and earnings materials.")

    current_rev = estimates["current"]["rev30"]
    next_rev = estimates["next"]["rev30"]
    eps_growth = (estimates["current"]["eps_consensus"] / ttm_eps - 1) if estimates["current"]["eps_consensus"] and ttm_eps else None
    revision_positive = (current_rev is not None and current_rev > 0) or (next_rev is not None and next_rev > 0)

    if sepa_score >= 6 and stage == "2" and eps_growth is not None and eps_growth >= 0.20 and revision_positive:
        deep_dive_verdict = "🟢 BUY"
    elif sepa_score >= 4 and (revision_positive or (eps_growth is not None and eps_growth > 0)):
        deep_dive_verdict = "🟡 WATCH"
    elif sepa_score < 4 or (eps_growth is not None and eps_growth < 0):
        deep_dive_verdict = "🔴 PASS"
    else:
        deep_dive_verdict = "⚪ NEUTRAL"

    if deep_dive_verdict == "🟢 BUY":
        deep_dive_summary = f"Strong trend-template pass ({sepa_score}/8), positive estimate momentum, and modeled current-FY EPS growth of {fmt_pct(eps_growth)} support a constructive setup."
    elif deep_dive_verdict == "🟡 WATCH":
        deep_dive_summary = f"Fundamentals are still solid, but the setup is incomplete: SEPA is {sepa_score}/8 and the chart still needs cleaner timing confirmation."
    elif deep_dive_verdict == "🔴 PASS":
        deep_dive_summary = f"Technical quality is weak (SEPA {sepa_score}/8) and/or forward EPS growth is not strong enough to justify a fresh watchlist add here."
    else:
        deep_dive_summary = f"Signals are mixed: SEPA {sepa_score}/8, Stage {stage}, with no clear high-conviction edge from yfinance data alone."

    revenue = annual_rev.dropna().astype(float).iloc[:4] if annual_rev is not None else pd.Series(dtype=float)
    operating_income = get_row(income_a, ["Operating Income"]).dropna().astype(float).iloc[:4] if get_row(income_a, ["Operating Income"]) is not None else pd.Series(dtype=float)
    da = get_row(cashflow_a, ["Depreciation And Amortization", "Depreciation Amortization Depletion", "Depreciation"]).dropna().astype(float).abs().iloc[:4] if get_row(cashflow_a, ["Depreciation And Amortization", "Depreciation Amortization Depletion", "Depreciation"]) is not None else pd.Series(dtype=float)
    capex = get_row(cashflow_a, ["Capital Expenditure"]).dropna().astype(float).abs().iloc[:4] if get_row(cashflow_a, ["Capital Expenditure"]) is not None else pd.Series(dtype=float)
    delta_nwc = get_row(cashflow_a, ["Change In Working Capital"]).dropna().astype(float).abs().iloc[:4] if get_row(cashflow_a, ["Change In Working Capital"]) is not None else pd.Series(dtype=float)
    pretax_income = get_row(income_a, ["Pretax Income", "PretaxIncome"]).dropna().astype(float).iloc[:4] if get_row(income_a, ["Pretax Income", "PretaxIncome"]) is not None else pd.Series(dtype=float)
    tax_provision = get_row(income_a, ["Tax Provision", "TaxProvision"]).dropna().astype(float).abs().iloc[:4] if get_row(income_a, ["Tax Provision", "TaxProvision"]) is not None else pd.Series(dtype=float)
    interest_expense = abs(latest_value(income_a, ["Interest Expense", "InterestExpense"]) or 0.0)

    hist_cagr = 0.08
    if len(revenue) >= 2 and revenue.iloc[-1] != 0:
        hist_cagr = float((revenue.iloc[0] / revenue.iloc[-1]) ** (1 / (len(revenue) - 1)) - 1)
    try:
        y1_growth = float(revenue_estimate.loc["+1y", "growth"])
    except Exception:
        y1_growth = hist_cagr
    growth_path = np.linspace(y1_growth, 0.035, 5).tolist()

    ebit_margin = float((operating_income / revenue.reindex(operating_income.index)).iloc[:3].median()) if not revenue.empty and not operating_income.empty else 0.20
    da_pct = float((da / revenue.reindex(da.index)).iloc[:3].median()) if not revenue.empty and not da.empty else 0.04
    capex_pct = float((capex / revenue.reindex(capex.index)).iloc[:3].median()) if not revenue.empty and not capex.empty else 0.08
    nwc_pct = float((delta_nwc / revenue.reindex(delta_nwc.index)).iloc[:3].median()) if not revenue.empty and not delta_nwc.empty else 0.01
    raw_tax_rate = float((tax_provision / pretax_income.reindex(tax_provision.index)).iloc[:3].median()) if not pretax_income.empty and not tax_provision.empty else 0.20
    tax_rate = max(0.15, min(0.30, raw_tax_rate if not pd.isna(raw_tax_rate) else 0.20))

    total_debt = latest_value(balance_a, ["Total Debt"]) or safe_float(info.get("totalDebt")) or 0.0
    cash = latest_value(balance_a, ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents", "CashAndCashEquivalents"]) or safe_float(info.get("totalCash")) or 0.0
    raw_shares = safe_float(info.get("sharesOutstanding"))
    diluted_shares = latest_value(income_a, ["Diluted Average Shares", "DilutedAverageShares"])
    shares = max(v for v in [raw_shares, diluted_shares, (market_cap / current_price if market_cap and current_price else None)] if v is not None and v > 0)

    beta = safe_float(info.get("beta")) or 1.10
    cost_of_equity = rf + beta * ERP
    cost_of_debt = interest_expense / total_debt if total_debt > 0 else 0.05
    equity_weight = market_cap / (market_cap + total_debt) if market_cap and (market_cap + total_debt) > 0 else 1.0
    debt_weight = 1 - equity_weight
    wacc = equity_weight * cost_of_equity + debt_weight * cost_of_debt * (1 - tax_rate)

    peers = []
    for peer in PEER_MAP[ticker_symbol]:
        pinfo = yf.Ticker(peer).info or {}
        peers.append(
            {
                "Peer": peer,
                "Fwd P/E": safe_float(pinfo.get("forwardPE")),
                "EV/Rev": safe_float(pinfo.get("enterpriseToRevenue")),
                "EV/EBITDA": safe_float(pinfo.get("enterpriseToEbitda")),
                "Gross Margin": safe_float(pinfo.get("grossMargins")),
                "Rev Growth": safe_float(pinfo.get("revenueGrowth")),
            }
        )
    peers_df = pd.DataFrame(peers)
    peer_medians = peers_df[["Fwd P/E", "EV/Rev", "EV/EBITDA", "Gross Margin", "Rev Growth"]].median(numeric_only=True)

    target_gm = safe_float(info.get("grossMargins"))
    target_rg = safe_float(info.get("revenueGrowth"))
    premium = 1.0
    if target_rg is not None and safe_float(peer_medians.get("Rev Growth")) is not None and target_rg - peer_medians["Rev Growth"] >= 0.05:
        premium += 0.05
    if target_gm is not None and safe_float(peer_medians.get("Gross Margin")) is not None and target_gm - peer_medians["Gross Margin"] >= 0.05:
        premium += 0.05

    revenue_0 = float(revenue.iloc[0]) if not revenue.empty else (ttm_rev or 0.0)
    exit_multiple = float(peer_medians.get("EV/EBITDA")) if not pd.isna(peer_medians.get("EV/EBITDA")) else 16.0
    dcf_price, projection, bridge = price_from_assumptions(
        revenue_0=revenue_0,
        growth_path=growth_path,
        ebit_margin=ebit_margin,
        da_pct=da_pct,
        capex_pct=capex_pct,
        nwc_pct=nwc_pct,
        tax_rate=tax_rate,
        wacc=wacc,
        terminal_growth=TERMINAL_GROWTH,
        cash=cash,
        debt=total_debt,
        shares=shares,
        exit_multiple=exit_multiple,
    )

    eps_forward = safe_float(info.get("forwardEps")) or 0.0
    revenue_ttm = ttm_rev or revenue_0
    ebitda_ttm = ttm_ebitda or 0.0
    net_debt = total_debt - cash

    relative_values = []
    pe_median = safe_float(peer_medians.get("Fwd P/E"))
    ev_rev_median = safe_float(peer_medians.get("EV/Rev"))
    ev_ebitda_median = safe_float(peer_medians.get("EV/EBITDA"))
    if pe_median and eps_forward > 0:
        relative_values.append(pe_median * premium * eps_forward)
    if ev_rev_median and revenue_ttm > 0:
        relative_values.append((ev_rev_median * premium * revenue_ttm - net_debt) / shares)
    if ev_ebitda_median and ebitda_ttm > 0:
        relative_values.append((ev_ebitda_median * premium * ebitda_ttm - net_debt) / shares)
    relative_price = float(np.median(relative_values)) if relative_values else None
    blended_price = float(np.mean([x for x in [dcf_price, relative_price] if x is not None]))

    sensitivity = []
    for wacc_delta in [-0.01, -0.005, 0.0, 0.005, 0.01]:
        row = {"WACC ↓ \\ g →": f"{(wacc + wacc_delta)*100:.1f}%"}
        for g in [0.015, 0.02, 0.025, 0.03, 0.035]:
            gp = gordon_price(projection, cash, total_debt, shares, wacc + wacc_delta, g)
            row[f"{g*100:.1f}%"] = fmt_money_plain(gp, 0)
        sensitivity.append(row)

    scenarios = []
    for name, g_delta, m_delta, w_delta, tg in [("Bull", 0.03, 0.02, -0.01, 0.03), ("Base", 0.0, 0.0, 0.0, 0.025), ("Bear", -0.03, -0.02, 0.01, 0.015)]:
        price_s, _, _ = price_from_assumptions(
            revenue_0=revenue_0,
            growth_path=[max(0.0, g + g_delta) for g in growth_path],
            ebit_margin=max(0.05, ebit_margin + m_delta),
            da_pct=da_pct,
            capex_pct=capex_pct,
            nwc_pct=nwc_pct,
            tax_rate=tax_rate,
            wacc=max(0.06, wacc + w_delta),
            terminal_growth=tg,
            cash=cash,
            debt=total_debt,
            shares=shares,
            exit_multiple=exit_multiple,
        )
        scenarios.append({"Scenario": name, "Implied Price": fmt_money_plain(price_s), "vs Current": fmt_pct(price_s / current_price - 1)})

    pivot = recent_high_60
    buy_low = pivot
    buy_high = pivot * 1.05
    in_buy_zone = buy_low <= current_price <= buy_high
    extended = current_price > buy_high
    avg_vol_20 = float(volume.tail(20).mean()) if not volume.empty else None
    vol_ratio = (float(volume.iloc[-1]) / avg_vol_20) if avg_vol_20 else None
    target1 = current_price * 1.15
    target2 = current_price * 1.30
    stop = pivot * 0.93
    reward_risk = ((target1 - buy_low) / (buy_low - stop)) if buy_low > stop else None

    upside = blended_price / current_price - 1 if blended_price else None
    if upside is not None and upside >= 0.15 and sepa_score >= 6 and in_buy_zone and (vol_ratio is None or vol_ratio >= 1.0) and (days_to_next is None or days_to_next > 14):
        final_verdict = "🟢 BUY"
    elif upside is not None and upside >= 0.0 and sepa_score >= 4 and not extended:
        final_verdict = "🟡 WATCH"
    elif upside is not None and upside < -0.10:
        final_verdict = "🔴 PASS"
    else:
        final_verdict = "⚪ NEUTRAL"

    final_summary = (
        f"Blended fair value is {fmt_money_plain(blended_price)} vs current {fmt_money_plain(current_price)} ({fmt_pct(upside)}). "
        f"SEPA is {sepa_score}/8, Stage {stage}, and the stock is {'in' if in_buy_zone else 'outside'} the modeled buy zone {fmt_money_plain(buy_low)}–{fmt_money_plain(buy_high)}."
    )

    entry = {
        "current_price": current_price,
        "buy_low": buy_low,
        "buy_high": buy_high,
        "in_buy_zone": in_buy_zone,
        "extended": extended,
        "stop": stop,
        "target1": target1,
        "target2": target2,
        "reward_risk": reward_risk,
        "vol_ratio": vol_ratio,
        "days_to_next": days_to_next,
        "pivot": pivot,
    }

    fair_value = {
        "dcf": dcf_price,
        "relative": relative_price,
        "blended": blended_price,
        "upside": upside,
        "projection": projection,
        "bridge": bridge,
        "peers_df": peers_df,
        "sensitivity": pd.DataFrame(sensitivity),
        "scenarios": pd.DataFrame(scenarios),
        "assumptions": {
            "y1_growth": y1_growth,
            "y5_growth": growth_path[-1],
            "terminal_growth": TERMINAL_GROWTH,
            "ebit_margin": ebit_margin,
            "da_pct": da_pct,
            "capex_pct": capex_pct,
            "nwc_pct": nwc_pct,
            "wacc": wacc,
            "rf": rf,
            "beta": beta,
            "cost_of_equity": cost_of_equity,
            "cost_of_debt": cost_of_debt,
            "tax_rate": tax_rate,
            "shares": shares,
            "premium": premium,
        },
    }

    company = info.get("longName") or ticker_symbol

    price_file = f"{ticker_symbol.lower()}_price_history_1y.csv"
    hist_1y.to_csv(DATA_DIR / price_file)
    fin_csv_file = f"{ticker_symbol.lower()}_financial_summary.csv"
    pd.DataFrame(financial_rows).to_csv(DATA_DIR / fin_csv_file, index=False)
    json_file = f"{ticker_symbol.lower()}_watchlist_snapshot.json"
    snapshot_payload = {
        "ticker": ticker_symbol,
        "company": company,
        "analysis_date": analysis_date,
        "snapshot": flatten_info(info, [
            "sector", "industry", "marketCap", "beta", "recommendationKey", "recommendationMean", "targetMeanPrice", "targetLowPrice", "targetHighPrice",
            "shortPercentOfFloat", "grossMargins", "operatingMargins", "profitMargins", "revenueGrowth", "earningsGrowth", "totalDebt", "totalCash",
        ]),
        "deep_dive_verdict": deep_dive_verdict,
        "entry_verdict": final_verdict,
        "fair_value": {k: v for k, v in fair_value.items() if k not in {"projection", "peers_df", "sensitivity", "scenarios"}},
        "entry": entry,
    }
    (DATA_DIR / json_file).write_text(json.dumps(snapshot_payload, indent=2, default=str))

    return Analysis(
        ticker=ticker_symbol,
        company=company,
        analysis_date=analysis_date,
        snapshot=snapshot,
        financial_rows=financial_rows,
        estimates=estimates,
        earnings={
            "mode": earnings_mode,
            "next_earnings": next_earnings,
            "last_earnings": last_earnings,
            "days_to_next": days_to_next,
            "days_since_last": days_since_last,
            "eps_estimate": earnings_info.get("eps_estimate"),
            "eps_actual": earnings_info.get("eps_actual"),
            "revenue_estimate": earnings_info.get("revenue_estimate"),
            "revenue_actual": earnings_info.get("revenue_actual"),
            "beat_miss_table": earnings_info.get("beat_miss_table", pd.DataFrame()),
        },
        sepa_rows=sepa_rows,
        sepa_score=sepa_score,
        stage=stage,
        pattern=pattern,
        relative_returns=relative_returns,
        sentiment=sentiment,
        risks=risks,
        deep_dive_verdict=deep_dive_verdict,
        deep_dive_summary=deep_dive_summary,
        fair_value=fair_value,
        entry=entry,
        final_verdict=final_verdict,
        final_summary=final_summary,
        price_history_file=price_file,
        financial_csv_file=fin_csv_file,
        json_file=json_file,
    )



def write_stock_report(a: Analysis) -> None:
    financial_df = pd.DataFrame(
        [
            {
                "Metric": "Revenue ($B)",
                **{row["label"]: f"{row['revenue']/1e9:,.2f}" if row["revenue"] is not None else "N/A" for row in a.financial_rows},
                "Trend": trend_arrow([row["revenue"] for row in a.financial_rows]),
            },
            {
                "Metric": "EBITDA ($B)",
                **{row["label"]: f"{row['ebitda']/1e9:,.2f}" if row["ebitda"] is not None else "N/A" for row in a.financial_rows},
                "Trend": trend_arrow([row["ebitda"] for row in a.financial_rows]),
            },
            {
                "Metric": "EPS",
                **{row["label"]: f"{row['eps']:.2f}" if row["eps"] is not None else "N/A" for row in a.financial_rows},
                "Trend": trend_arrow([row["eps"] for row in a.financial_rows]),
            },
            {
                "Metric": "FCF ($B)",
                **{row["label"]: f"{row['fcf']/1e9:,.2f}" if row["fcf"] is not None else "N/A" for row in a.financial_rows},
                "Trend": trend_arrow([row["fcf"] for row in a.financial_rows]),
            },
            {
                "Metric": "Gross Margin",
                **{row["label"]: fmt_pct(row["gross_margin"]) for row in a.financial_rows},
                "Trend": trend_arrow([row["gross_margin"] for row in a.financial_rows]),
            },
            {
                "Metric": "Operating Margin",
                **{row["label"]: fmt_pct(row["operating_margin"]) for row in a.financial_rows},
                "Trend": trend_arrow([row["operating_margin"] for row in a.financial_rows]),
            },
            {
                "Metric": "Net Margin",
                **{row["label"]: fmt_pct(row["net_margin"]) for row in a.financial_rows},
                "Trend": trend_arrow([row["net_margin"] for row in a.financial_rows]),
            },
            {
                "Metric": "Debt/Equity",
                **{row["label"]: fmt_ratio(row["de_ratio"]) for row in a.financial_rows},
                "Trend": trend_arrow([row["de_ratio"] for row in a.financial_rows]),
            },
        ]
    )

    estimates_df = pd.DataFrame(
        [
            {
                "Period": "Current FY",
                "EPS Consensus": fmt_money_plain(a.estimates["current"]["eps_consensus"]),
                "Rev Consensus": fmt_money(a.estimates["current"]["revenue_consensus"]),
                "30d EPS Revision": fmt_pct(a.estimates["current"]["rev30"]),
                "90d EPS Revision": fmt_pct(a.estimates["current"]["rev90"]),
                "EPS High/Low Spread": fmt_pct(a.estimates["current"]["eps_spread"]),
                "# Analysts": a.estimates["current"]["analysts"] or "N/A",
                "Net EPS Revisions (30d)": (
                    f"+{a.estimates['current']['up30']} / -{a.estimates['current']['down30']}"
                    if a.estimates["current"]["up30"] is not None and a.estimates["current"]["down30"] is not None else "N/A"
                ),
            },
            {
                "Period": "Next FY",
                "EPS Consensus": fmt_money_plain(a.estimates["next"]["eps_consensus"]),
                "Rev Consensus": fmt_money(a.estimates["next"]["revenue_consensus"]),
                "30d EPS Revision": fmt_pct(a.estimates["next"]["rev30"]),
                "90d EPS Revision": fmt_pct(a.estimates["next"]["rev90"]),
                "EPS High/Low Spread": fmt_pct(a.estimates["next"]["eps_spread"]),
                "# Analysts": a.estimates["next"]["analysts"] or "N/A",
                "Net EPS Revisions (30d)": (
                    f"+{a.estimates['next']['up30']} / -{a.estimates['next']['down30']}"
                    if a.estimates["next"]["up30"] is not None and a.estimates["next"]["down30"] is not None else "N/A"
                ),
            },
        ]
    )

    beat_table = a.earnings["beat_miss_table"]
    beat_markdown = "No earnings history exposed by yfinance for this run."
    if isinstance(beat_table, pd.DataFrame) and not beat_table.empty:
        cols = [beat_table.columns[0], *[c for c in ["epsEstimate", "epsActual", "revenueEstimate", "revenueActual"] if c in beat_table.columns]]
        bt = beat_table[cols].copy().head(4)
        first_col = bt.columns[0]
        bt[first_col] = bt[first_col].map(lambda x: str(pd.Timestamp(x).date()) if pd.notna(x) else "N/A")
        bt.columns = ["Quarter", "EPS Est", "EPS Actual", "Rev Est", "Rev Actual"][: len(bt.columns)]
        beat_markdown = markdown_table(bt)

    upgrades_markdown = "No recent upgrade/downgrade rows exposed by yfinance."
    if a.sentiment["upgrades"]:
        upgrades_markdown = markdown_table(pd.DataFrame(a.sentiment["upgrades"]))

    report = f"""# Stock Deep Dive: {a.ticker} — {a.company}
**Date:** {a.analysis_date} | **Source:** Yahoo Finance via yfinance | **Verdict:** {a.deep_dive_verdict}

## 1-Line Summary
{a.deep_dive_verdict} at {fmt_money_plain(a.snapshot['price'])} — {a.deep_dive_summary}

## Company Snapshot
| Metric | Value |
|---|---|
| Sector / Industry | {a.snapshot['sector']} / {a.snapshot['industry']} |
| Market Cap | {fmt_money(a.snapshot['market_cap'])} |
| Price | {fmt_money_plain(a.snapshot['price'])} |
| 52W Range | {fmt_money_plain(a.snapshot['low52'])} – {fmt_money_plain(a.snapshot['high52'])} |
| Beta | {a.snapshot['beta'] if a.snapshot['beta'] is not None else 'N/A'} |
| YTD Return | {fmt_pct(a.snapshot['ytd_return'])} |
| Avg Daily Volume | {fmt_shares(a.snapshot['avg_volume'])} shares |
| Forward / Trailing P/E | {fmt_ratio(a.snapshot['forward_pe'])} / {fmt_ratio(a.snapshot['trailing_pe'])} |
| EV / EBITDA | {fmt_ratio(a.snapshot['ev_ebitda'])} |
| P/S (TTM) | {fmt_ratio(a.snapshot['ps'])} |

## Financial Summary
{markdown_table(financial_df)}

## Estimates & Revisions
{markdown_table(estimates_df)}

**Takeaway:** yfinance estimate history is strongest on EPS trend/revisions. Missing values are left as N/A rather than guessed.

## Earnings Status
**Mode:** {a.earnings['mode']}  
- Last earnings date: {a.earnings['last_earnings'] or 'N/A'}  
- EPS: {fmt_money_plain(a.earnings['eps_actual'])} vs {fmt_money_plain(a.earnings['eps_estimate'])} estimate  
- Revenue: {fmt_money(a.earnings['revenue_actual'])} vs {fmt_money(a.earnings['revenue_estimate'])} estimate  
- Next earnings date: {a.earnings['next_earnings'] or 'N/A'}

### Beat/Miss History (Last 4Q)
{beat_markdown}

## SEPA Technical Scorecard
{markdown_table(pd.DataFrame(a.sepa_rows))}

**Stage:** {a.stage} | **SEPA Score:** {a.sepa_score}/8  
**Pattern:** {a.pattern}

## Relative Strength vs QQQ
{markdown_table(pd.DataFrame(a.relative_returns))}

## Analyst Sentiment
| Metric | Value |
|---|---|
| Recommendation Key | {a.sentiment['recommendation_key'] or 'N/A'} |
| Recommendation Mean | {a.sentiment['recommendation_mean'] or 'N/A'} |
| Analyst Count | {int(a.sentiment['analyst_count']) if a.sentiment['analyst_count'] else 'N/A'} |
| Consensus Target | {fmt_money_plain(a.sentiment['target_mean'])} mean / {fmt_money_plain(a.sentiment['target_median'])} median |
| Target Range | {fmt_money_plain(a.sentiment['target_low'])} – {fmt_money_plain(a.sentiment['target_high'])} |

### Recent Upgrades/Downgrades (90 days)
{upgrades_markdown}

## Risk Flags
"""
    report += "\n".join(f"- {risk}" for risk in a.risks)
    report += f"""

## Verdict
**{a.deep_dive_verdict}**  
{a.deep_dive_summary}

## Saved Files
- `{a.ticker.lower()}_watchlist_snapshot.json`
- `{a.price_history_file}`
- `{a.financial_csv_file}`
"""
    (REPORTS_DIR / f"stock-{a.ticker}-{a.analysis_date}.md").write_text(report)



def write_entry_report(a: Analysis) -> None:
    assumptions = a.fair_value["assumptions"]
    projection = a.fair_value["projection"].copy()
    for col in ["Revenue", "EBIT", "NOPAT", "D&A", "CapEx", "ΔNWC", "FCFF"]:
        projection[col] = projection[col].map(lambda x: f"{x/1e9:,.1f}")
    peers_df = a.fair_value["peers_df"].copy()
    for col in ["Fwd P/E", "EV/Rev", "EV/EBITDA"]:
        peers_df[col] = peers_df[col].map(lambda x: fmt_ratio(x))
    for col in ["Gross Margin", "Rev Growth"]:
        peers_df[col] = peers_df[col].map(lambda x: fmt_pct(x))

    bridge = pd.DataFrame(
        [
            ["PV of FCFF", fmt_money(a.fair_value['bridge']['pv_fcff'])],
            ["PV of Terminal Value", fmt_money(a.fair_value['bridge']['pv_tv'])],
            ["Terminal Value % of EV", fmt_pct(a.fair_value['bridge']['tv_pct_of_ev'])],
            ["Enterprise Value", fmt_money(a.fair_value['bridge']['enterprise_value'])],
            ["Equity Value", fmt_money(a.fair_value['bridge']['equity_value'])],
            ["Shares Outstanding", fmt_shares(assumptions['shares'])],
            ["Implied Price", fmt_money_plain(a.fair_value['dcf'])],
        ],
        columns=["Component", "Value"],
    )
    entry = a.entry
    report = f"""# Entry Decision: {a.ticker} — {a.company}
**Date:** {a.analysis_date} | **Source:** Yahoo Finance via yfinance

## Headline
Blended fair value ≈ {fmt_money_plain(a.fair_value['blended'])} vs current {fmt_money_plain(a.snapshot['price'])} → {fmt_pct(a.fair_value['upside'])} upside/downside.
DCF implies {fmt_money_plain(a.fair_value['dcf'])}; relative comps imply {fmt_money_plain(a.fair_value['relative'])}.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | {fmt_money_plain(a.fair_value['dcf'])} | 50% | WACC {fmt_pct(assumptions['wacc'])}, terminal g {fmt_pct(assumptions['terminal_growth'])} |
| Relative | {fmt_money_plain(a.fair_value['relative'])} | 50% | Peer basket with {fmt_pct(assumptions['premium']-1)} premium |
| **Blended** | **{fmt_money_plain(a.fair_value['blended'])}** | **100%** | |

## DCF Assumptions
| Parameter | Value |
|---|---|
| Revenue growth Y1 | {fmt_pct(assumptions['y1_growth'])} |
| Revenue growth Y5 | {fmt_pct(assumptions['y5_growth'])} |
| Terminal growth | {fmt_pct(assumptions['terminal_growth'])} |
| EBIT margin | {fmt_pct(assumptions['ebit_margin'])} |
| D&A % revenue | {fmt_pct(assumptions['da_pct'])} |
| CapEx % revenue | {fmt_pct(assumptions['capex_pct'])} |
| ΔNWC % revenue | {fmt_pct(assumptions['nwc_pct'])} |
| WACC | {fmt_pct(assumptions['wacc'])} |
| Risk-free rate | {fmt_pct(assumptions['rf'])} |
| Beta | {assumptions['beta']:.2f} |
| Cost of equity | {fmt_pct(assumptions['cost_of_equity'])} |
| Cost of debt | {fmt_pct(assumptions['cost_of_debt'])} |
| Tax rate | {fmt_pct(assumptions['tax_rate'])} |

## 5-Year FCFF Projection ($B)
{markdown_table(projection)}

## EV-to-Equity Bridge
{markdown_table(bridge)}

## Peer Comparison
{markdown_table(peers_df)}

## Sensitivity Matrix (Gordon-only implied share price)
{markdown_table(a.fair_value['sensitivity'])}

## Scenarios
{markdown_table(a.fair_value['scenarios'])}

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | {fmt_money_plain(a.snapshot['price'])} |
| 50 / 150 / 200 DMA | {fmt_money_plain(a.snapshot['price'] if False else None)} |
| Buy Zone | {fmt_money_plain(entry['buy_low'])} – {fmt_money_plain(entry['buy_high'])} |
| In Buy Zone? | {'✅ Yes' if entry['in_buy_zone'] else '⏳ Not yet'} |
| Extended? | {'⚠️ Yes' if entry['extended'] else 'No'} |
| Stop Loss | {fmt_money_plain(entry['stop'])} |
| Target 1 (+15%) | {fmt_money_plain(entry['target1'])} |
| Target 2 (+30%) | {fmt_money_plain(entry['target2'])} |
| Reward/Risk | {f'{entry['reward_risk']:.2f}:1' if entry['reward_risk'] is not None else 'N/A'} |
| Volume Confirmation | {fmt_ratio(entry['vol_ratio'])} of 20-day avg |
| Earnings Proximity | {f"{entry['days_to_next']} days" if entry['days_to_next'] is not None else 'N/A'} |
| Position Size | Shares = (account × risk%) ÷ (entry − stop) |

## Verdict
**{a.final_verdict}**  
{a.final_summary}

## Key Risks
"""
    report += "\n".join(f"1. {risk}" if i == 0 else f"{i+1}. {risk}" for i, risk in enumerate(a.risks[:4]))
    report += """

## Caveats
- yfinance is unofficial and some fields can be stale or missing.
- DCF sensitivity matters more than the point estimate.
- Terminal value remains a large share of EV for all three names.
- This is research/educational output, not financial advice.
"""
    report = report.replace("| 50 / 150 / 200 DMA | N/A |", f"| 50 / 150 / 200 DMA | {fmt_money_plain(entry['pivot']*0 + (a.snapshot['price']*0 + 0) if False else None)} |")
    report = report.replace("| 50 / 150 / 200 DMA | N/A |", "")
    dma_line = f"| 50 / 150 / 200 DMA | {fmt_money_plain(float(pd.read_csv(DATA_DIR / a.price_history_file, index_col=0)['Close'].tail(50).mean()))} / {fmt_money_plain(float(pd.read_csv(DATA_DIR / a.price_history_file, index_col=0)['Close'].tail(150).mean()))} / {fmt_money_plain(float(pd.read_csv(DATA_DIR / a.price_history_file, index_col=0)['Close'].tail(200).mean()))} |"
    report = report.replace("\n| Buy Zone |", f"\n{dma_line}\n| Buy Zone |")
    (REPORTS_DIR / f"entry-{a.ticker}-{a.analysis_date}.md").write_text(report)



def write_pipeline_summary(results: list[Analysis], benchmark_date: str) -> None:
    summary_rows = []
    watch_rows = []
    buy_candidates = []
    for a in results:
        summary_rows.append(
            {
                "Ticker": a.ticker,
                "Company": a.company,
                "Sector": a.snapshot["sector"],
                "Deep Dive Verdict": a.deep_dive_verdict,
                "Fair Value": fmt_money_plain(a.fair_value["blended"]),
                "Current": fmt_money_plain(a.snapshot["price"]),
                "Upside": fmt_pct(a.fair_value["upside"]),
                "SEPA": f"{a.sepa_score}/8",
                "Entry Status": "In buy zone" if a.entry["in_buy_zone"] else ("Extended" if a.entry["extended"] else "Not yet"),
                "Final Verdict": a.final_verdict,
            }
        )
        if a.final_verdict == "🟢 BUY":
            buy_candidates.append(a)
        else:
            watch_rows.append(
                {
                    "Ticker": a.ticker,
                    "Company": a.company,
                    "Why Watch": a.final_summary,
                    "What Would Change It": "Improving upside, a cleaner base/pivot, and/or stronger volume confirmation.",
                }
            )

    ranked = sorted(results, key=lambda x: (x.fair_value["upside"] if x.fair_value["upside"] is not None else -9, x.sepa_score), reverse=True)
    top_section = []
    for idx, a in enumerate(ranked[:3], start=1):
        top_section.append(
            f"### {idx}. {a.ticker} — {a.company}\n"
            f"**Verdict:** {a.final_verdict} | **Fair Value:** {fmt_money_plain(a.fair_value['blended'])} ({fmt_pct(a.fair_value['upside'])}) | **SEPA:** {a.sepa_score}/8 | **Entry:** {fmt_money_plain(a.entry['buy_low'])}–{fmt_money_plain(a.entry['buy_high'])}\n"
            f"{a.final_summary}\n"
            f"- 📊 `reports/stock-{a.ticker}-{a.analysis_date}.md`\n"
            f"- 💰 `reports/entry-{a.ticker}-{a.analysis_date}.md`\n"
        )

    report = f"""# Research Pipeline: Watchlist Refresh — {benchmark_date}

## Parameters
| Setting | Value |
|---|---|
| Mode | Watchlist Refresh |
| Tickers | {', '.join(TICKERS)} |
| Data Date | {benchmark_date} |
| Source | Yahoo Finance via yfinance |
| Benchmark | {BENCHMARK} |

## Research Funnel
| Phase | Input | Passed Filters | Filtered Out |
|---|---|---|---|
| 1. Universe Scan | Skipped | — | — |
| 2. Sector Analysis | Skipped | — | — |
| 3. Stock Deep Dive | {len(results)} stocks | {sum(1 for a in results if a.deep_dive_verdict in ['🟢 BUY', '🟡 WATCH'])} actionable (BUY/WATCH) | {sum(1 for a in results if a.deep_dive_verdict not in ['🟢 BUY', '🟡 WATCH'])} |
| 4. Entry Decision | {len(results)} stocks | {sum(1 for a in results if a.final_verdict == '🟢 BUY')} clear BUYs | {sum(1 for a in results if a.final_verdict != '🟢 BUY')} not yet |

## Verdicts Summary
{markdown_table(pd.DataFrame(summary_rows))}

## Ranked Watchlist Names
{('No clear BUY setups on this run; ranking the names by modeled upside and SEPA context instead.\n\n' if not buy_candidates else '')}{chr(10).join(top_section)}

## Watch List (Not Yet Actionable)
{markdown_table(pd.DataFrame(watch_rows)) if watch_rows else 'None — all names screen as BUYs in this run.'}

## All Reports Generated
| Report | File |
|---|---|
"""
    for a in results:
        report += f"| Stock: {a.ticker} | `reports/stock-{a.ticker}-{a.analysis_date}.md` |\n"
        report += f"| Entry: {a.ticker} | `reports/entry-{a.ticker}-{a.analysis_date}.md` |\n"
    report += """

## Pipeline Execution Log
| Phase | Duration | Tickers Processed | Errors |
|---|---|---|---|
| Deep Dive | N/A (single-run script) | 3 | 0 |
| Entry Decision | N/A (single-run script) | 3 | 0 |

_Not financial advice. Research/educational purposes only._
"""
    (REPORTS_DIR / f"pipeline-watchlist-{benchmark_date}.md").write_text(report)



def main() -> None:
    mkdirs()
    benchmark = yf.download(BENCHMARK, period="2y", interval="1d", auto_adjust=False, progress=False)
    if isinstance(benchmark.columns, pd.MultiIndex):
        benchmark_close = benchmark["Close"][BENCHMARK]
        benchmark_to_save = benchmark.xs(BENCHMARK, axis=1, level=1)
    else:
        benchmark_close = benchmark["Close"]
        benchmark_to_save = benchmark
    benchmark_to_save = normalize_hist(benchmark_to_save)
    benchmark_to_save.to_csv(DATA_DIR / "qqq_price_history_2y.csv")
    benchmark_close = benchmark_to_save["Close"]

    try:
        rf = float(yf.Ticker("^TNX").fast_info["lastPrice"]) / 100
    except Exception:
        rf = 0.045

    results = [analyze_ticker(t, benchmark_close, rf) for t in TICKERS]
    for result in results:
        write_stock_report(result)
        write_entry_report(result)
    benchmark_date = max(r.analysis_date for r in results)
    write_pipeline_summary(results, benchmark_date)
    manifest = {
        "analysis_date": benchmark_date,
        "tickers": TICKERS,
        "reports": sorted(str(p.relative_to(OUTPUT_DIR)) for p in REPORTS_DIR.glob("*.md")),
        "data_files": sorted(str(p.relative_to(OUTPUT_DIR)) for p in DATA_DIR.glob("*")),
    }
    (OUTPUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
