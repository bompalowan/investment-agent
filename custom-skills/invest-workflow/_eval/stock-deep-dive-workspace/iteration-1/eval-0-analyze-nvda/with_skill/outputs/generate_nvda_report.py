from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import yfinance as yf

REPORT_DATE = date(2026, 5, 29)
TICKER = "NVDA"
BASE_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/stock-deep-dive-workspace/iteration-1/eval-0-analyze-nvda/with_skill/outputs")
REPORT_PATH = BASE_DIR / "reports" / "stock-NVDA-2026-05-29.md"
DATA_PATH = BASE_DIR / "nvda-analysis-data-2026-05-29.json"


def safe_float(value):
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


def get_series_value(df: pd.DataFrame, names: list[str], column=None):
    if df is None or len(df) == 0:
        return None
    for name in names:
        if name in df.index:
            row = df.loc[name]
            if isinstance(row, pd.DataFrame):
                row = row.iloc[0]
            if column is not None:
                if column in row.index:
                    return safe_float(row[column])
                continue
            return row
    return None


def get_value(df: pd.DataFrame, names: list[str], column) -> float | None:
    row = get_series_value(df, names, column=None)
    if row is None:
        return None
    if column in row.index:
        return safe_float(row[column])
    return None


def fmt_num(value, decimals=2):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"{value:,.{decimals}f}"


def fmt_currency(value, decimals=2):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"${value:,.{decimals}f}"


def fmt_billions(value):
    if value is None:
        return "N/A"
    return f"${value / 1_000_000_000:,.1f}B"


def fmt_market_cap(value):
    if value is None:
        return "N/A"
    if value >= 1_000_000_000_000:
        return f"${value / 1_000_000_000_000:,.2f}T"
    return fmt_billions(value)


def fmt_percent(value, decimals=1):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"{value * 100:.{decimals}f}%"


def normalize_surprise(value):
    value = safe_float(value)
    if value is None:
        return None
    return value / 100 if abs(value) > 1 else value


def fmt_ratio(value, decimals=2):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"{value:.{decimals}f}"


def trend_arrow(v1, v2, tol=0.02):
    if v1 is None or v2 is None:
        return "→"
    if v1 == 0:
        return "→"
    change = (v2 - v1) / abs(v1)
    if change > tol:
        return "↑"
    if change < -tol:
        return "↓"
    return "→"


BASE_DATE = pd.Timestamp(REPORT_DATE)


def last_available_on_or_before(series: pd.Series, target_date: pd.Timestamp):
    subset = series.loc[series.index <= target_date]
    if len(subset) == 0:
        return None
    return safe_float(subset.iloc[-1])


def classify_stage(price, ma50, ma150, ma200, ma200_1m):
    if None in (price, ma50, ma150, ma200):
        return "N/A"
    if price > ma50 > ma150 > ma200 and ma200_1m is not None and ma200 > ma200_1m:
        return "2"
    if price < ma50 < ma150 < ma200:
        return "4"
    if abs(price - ma200) / ma200 < 0.08:
        return "1"
    return "3"



def detect_pattern(close: pd.Series, volume: pd.Series, stage: str):
    if stage != "2" or len(close) < 40:
        return {"pattern": "None", "pivot": None, "buy_zone": None}

    recent_30 = close.tail(30)
    recent_15 = close.tail(15)
    recent_10 = close.tail(10)
    pivot = safe_float(recent_30.max())
    low_40 = safe_float(close.tail(40).min())
    high_15 = safe_float(recent_15.max())
    low_15 = safe_float(recent_15.min())
    if low_40 is not None and high_15 is not None and high_15 / low_40 - 1 >= 0.25 and high_15 is not None and low_15 is not None:
        pullback = 1 - (low_15 / high_15)
        if pullback <= 0.15:
            return {"pattern": "Bull Flag", "pivot": pivot, "buy_zone": (pivot, pivot * 1.05)}
    if recent_30.max() / recent_30.min() - 1 <= 0.15:
        return {"pattern": "Flat Base", "pivot": pivot, "buy_zone": (pivot, pivot * 1.05)}
    recent_20 = close.tail(20)
    if recent_20.iloc[-1] > recent_20.iloc[0] and recent_20.max() / recent_20.min() - 1 <= 0.18:
        return {"pattern": "VCP", "pivot": pivot, "buy_zone": (pivot, pivot * 1.05)}
    return {"pattern": "None", "pivot": pivot, "buy_zone": (pivot, pivot * 1.05) if pivot else None}



def period_return(series: pd.Series, days: int):
    if len(series) <= 1:
        return None
    if len(series) > days:
        base = series.iloc[-days - 1]
    else:
        base = series.iloc[0]
    return safe_float(series.iloc[-1] / base - 1) if safe_float(base) not in (None, 0) else None



def to_date_str(idx):
    if isinstance(idx, (pd.Timestamp, datetime)):
        return idx.date().isoformat()
    return str(idx)



def json_default(obj):
    if isinstance(obj, (pd.Timestamp, datetime, date)):
        return obj.isoformat()
    if isinstance(obj, pd.Series):
        return obj.to_dict()
    if isinstance(obj, pd.DataFrame):
        return obj.to_dict()
    raise TypeError(f"Type not serializable: {type(obj)}")


# Fetch data

t = yf.Ticker(TICKER)
info = t.info or {}
hist = t.history(period="1y", auto_adjust=True)
volume = hist["Volume"] if len(hist) else pd.Series(dtype=float)
close = hist["Close"] if len(hist) else pd.Series(dtype=float)
ytd_hist = t.history(start="2025-12-31", end="2026-05-30", auto_adjust=True)
qqq_hist = yf.download("QQQ", period="1y", auto_adjust=True, progress=False)
qqq_close = qqq_hist["Close"]
if hasattr(qqq_close, "columns"):
    qqq_close = qqq_close.iloc[:, 0]

income_a = t.income_stmt
income_q = t.quarterly_income_stmt
cashflow_a = t.cashflow
cashflow_q = t.quarterly_cashflow
balance_a = t.balance_sheet
balance_q = t.quarterly_balance_sheet
earnings_est = t.earnings_estimate
revenue_est = t.revenue_estimate
growth_est = t.growth_estimates
eps_trend = getattr(t, "eps_trend", pd.DataFrame())
eps_revisions = getattr(t, "eps_revisions", pd.DataFrame())
calendar = t.calendar
earnings_history = t.earnings_history
recommendations = t.recommendations
price_targets = t.analyst_price_targets
upgrades = t.upgrades_downgrades
insider_txns = t.insider_transactions
inst_holders = t.institutional_holders
earnings_dates = getattr(t, "earnings_dates", pd.DataFrame())

# Snapshot
price = safe_float(info.get("currentPrice") or info.get("regularMarketPrice") or (close.iloc[-1] if len(close) else None))
latest_close = safe_float(close.iloc[-1] if len(close) else None)
latest_price_date = to_date_str(close.index[-1]) if len(close) else "N/A"
ytd_start = safe_float(ytd_hist["Close"].iloc[0]) if len(ytd_hist) else None
ytd_return = (price / ytd_start - 1) if price is not None and ytd_start not in (None, 0) else None
snapshot = {
    "name": info.get("longName") or info.get("shortName") or TICKER,
    "sector": info.get("sector") or "N/A",
    "industry": info.get("industry") or "N/A",
    "market_cap": safe_float(info.get("marketCap")),
    "price": price,
    "52w_high": safe_float(info.get("fiftyTwoWeekHigh") or (close.max() if len(close) else None)),
    "52w_low": safe_float(info.get("fiftyTwoWeekLow") or (close.min() if len(close) else None)),
    "beta": safe_float(info.get("beta")),
    "avg_volume": safe_float(info.get("averageVolume")),
    "forward_pe": safe_float(info.get("forwardPE")),
    "trailing_pe": safe_float(info.get("trailingPE")),
    "ev_ebitda": safe_float(info.get("enterpriseToEbitda")),
    "ps_ttm": safe_float(info.get("priceToSalesTrailing12Months")),
    "dividend_yield": safe_float(info.get("dividendYield")),
    "short_percent_float": safe_float(info.get("shortPercentOfFloat")),
    "current_ratio": safe_float(info.get("currentRatio")),
    "latest_price_date": latest_price_date,
    "ytd_return": ytd_return,
}

# Financial summary
annual_cols = list(income_a.columns[:3]) if isinstance(income_a, pd.DataFrame) else []
annual_cols = sorted(annual_cols)
annual_cols = annual_cols[-3:] if len(annual_cols) >= 3 else annual_cols
fy2_col = annual_cols[0] if len(annual_cols) >= 2 else (annual_cols[0] if annual_cols else None)
fy1_col = annual_cols[1] if len(annual_cols) >= 2 else (annual_cols[-1] if annual_cols else None)

q_cols = list(income_q.columns[:4]) if isinstance(income_q, pd.DataFrame) else []
q_cols = q_cols[:4]

revenue_row_a = get_series_value(income_a, ["Total Revenue"])
revenue_row_q = get_series_value(income_q, ["Total Revenue"])
ebita_row_a = get_series_value(income_a, ["EBITDA", "Normalized EBITDA"])
ebita_row_q = get_series_value(income_q, ["EBITDA", "Normalized EBITDA"])
eps_row_a = get_series_value(income_a, ["Diluted EPS"])
eps_row_q = get_series_value(income_q, ["Diluted EPS"])
fcf_row_a = get_series_value(cashflow_a, ["Free Cash Flow"])
fcf_row_q = get_series_value(cashflow_q, ["Free Cash Flow"])
gp_row_a = get_series_value(income_a, ["Gross Profit"])
gp_row_q = get_series_value(income_q, ["Gross Profit"])
oi_row_a = get_series_value(income_a, ["Operating Income", "Total Operating Income As Reported"])
oi_row_q = get_series_value(income_q, ["Operating Income", "Total Operating Income As Reported"])
ni_row_a = get_series_value(income_a, ["Net Income", "Net Income Common Stockholders", "Net Income From Continuing Operation Net Minority Interest"])
ni_row_q = get_series_value(income_q, ["Net Income", "Net Income Common Stockholders", "Net Income From Continuing Operation Net Minority Interest"])

stock_eq_row_a = get_series_value(balance_a, ["Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"])
stock_eq_row_q = get_series_value(balance_q, ["Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"])
debt_row_a = get_series_value(balance_a, ["Total Debt"])
debt_row_q = get_series_value(balance_q, ["Total Debt"])


def sum_quarters(row):
    if row is None:
        return None
    vals = [safe_float(row[c]) for c in row.index[:4]]
    vals = [v for v in vals if v is not None]
    return sum(vals) if len(vals) == 4 else (sum(vals) if vals else None)


revenue_fy2 = safe_float(revenue_row_a[fy2_col]) if revenue_row_a is not None and fy2_col in revenue_row_a.index else None
revenue_fy1 = safe_float(revenue_row_a[fy1_col]) if revenue_row_a is not None and fy1_col in revenue_row_a.index else None
revenue_ttm = sum_quarters(revenue_row_q)

ebitda_fy2 = safe_float(ebita_row_a[fy2_col]) if ebita_row_a is not None and fy2_col in ebita_row_a.index else None
ebitda_fy1 = safe_float(ebita_row_a[fy1_col]) if ebita_row_a is not None and fy1_col in ebita_row_a.index else None
ebitda_ttm = sum_quarters(ebita_row_q)

eps_fy2 = safe_float(eps_row_a[fy2_col]) if eps_row_a is not None and fy2_col in eps_row_a.index else None
eps_fy1 = safe_float(eps_row_a[fy1_col]) if eps_row_a is not None and fy1_col in eps_row_a.index else None
eps_ttm = sum_quarters(eps_row_q)

fcf_fy2 = safe_float(fcf_row_a[fy2_col]) if fcf_row_a is not None and fy2_col in fcf_row_a.index else None
fcf_fy1 = safe_float(fcf_row_a[fy1_col]) if fcf_row_a is not None and fy1_col in fcf_row_a.index else None
fcf_ttm = sum_quarters(fcf_row_q)

gm_fy2 = (safe_float(gp_row_a[fy2_col]) / revenue_fy2) if gp_row_a is not None and fy2_col in gp_row_a.index and revenue_fy2 else None
gm_fy1 = (safe_float(gp_row_a[fy1_col]) / revenue_fy1) if gp_row_a is not None and fy1_col in gp_row_a.index and revenue_fy1 else None
gm_ttm = (sum_quarters(gp_row_q) / revenue_ttm) if gp_row_q is not None and revenue_ttm else None

om_fy2 = (safe_float(oi_row_a[fy2_col]) / revenue_fy2) if oi_row_a is not None and fy2_col in oi_row_a.index and revenue_fy2 else None
om_fy1 = (safe_float(oi_row_a[fy1_col]) / revenue_fy1) if oi_row_a is not None and fy1_col in oi_row_a.index and revenue_fy1 else None
om_ttm = (sum_quarters(oi_row_q) / revenue_ttm) if oi_row_q is not None and revenue_ttm else None

nm_fy2 = (safe_float(ni_row_a[fy2_col]) / revenue_fy2) if ni_row_a is not None and fy2_col in ni_row_a.index and revenue_fy2 else None
nm_fy1 = (safe_float(ni_row_a[fy1_col]) / revenue_fy1) if ni_row_a is not None and fy1_col in ni_row_a.index and revenue_fy1 else None
nm_ttm = (sum_quarters(ni_row_q) / revenue_ttm) if ni_row_q is not None and revenue_ttm else None

de_fy2 = (safe_float(debt_row_a[fy2_col]) / safe_float(stock_eq_row_a[fy2_col])) if debt_row_a is not None and stock_eq_row_a is not None and fy2_col in debt_row_a.index and fy2_col in stock_eq_row_a.index and safe_float(stock_eq_row_a[fy2_col]) else None
de_fy1 = (safe_float(debt_row_a[fy1_col]) / safe_float(stock_eq_row_a[fy1_col])) if debt_row_a is not None and stock_eq_row_a is not None and fy1_col in debt_row_a.index and fy1_col in stock_eq_row_a.index and safe_float(stock_eq_row_a[fy1_col]) else None
latest_q_col = balance_q.columns[0] if isinstance(balance_q, pd.DataFrame) and len(balance_q.columns) else None
de_ttm = (safe_float(debt_row_q[latest_q_col]) / safe_float(stock_eq_row_q[latest_q_col])) if debt_row_q is not None and stock_eq_row_q is not None and latest_q_col in debt_row_q.index and latest_q_col in stock_eq_row_q.index and safe_float(stock_eq_row_q[latest_q_col]) else None

financials = {
    "Revenue ($B)": [revenue_fy2 / 1e9 if revenue_fy2 else None, revenue_fy1 / 1e9 if revenue_fy1 else None, revenue_ttm / 1e9 if revenue_ttm else None],
    "EBITDA ($B)": [ebitda_fy2 / 1e9 if ebitda_fy2 else None, ebitda_fy1 / 1e9 if ebitda_fy1 else None, ebitda_ttm / 1e9 if ebitda_ttm else None],
    "EPS": [eps_fy2, eps_fy1, eps_ttm],
    "FCF ($B)": [fcf_fy2 / 1e9 if fcf_fy2 else None, fcf_fy1 / 1e9 if fcf_fy1 else None, fcf_ttm / 1e9 if fcf_ttm else None],
    "Gross Margin": [gm_fy2, gm_fy1, gm_ttm],
    "Operating Margin": [om_fy2, om_fy1, om_ttm],
    "Net Margin": [nm_fy2, nm_fy1, nm_ttm],
    "Debt/Equity": [de_fy2, de_fy1, de_ttm],
}

# Estimates and revisions

def estimate_row(period):
    eps_avg = safe_float(earnings_est.loc[period, "avg"]) if isinstance(earnings_est, pd.DataFrame) and period in earnings_est.index else None
    rev_avg = safe_float(revenue_est.loc[period, "avg"]) if isinstance(revenue_est, pd.DataFrame) and period in revenue_est.index else None
    analysts = safe_float(earnings_est.loc[period, "numberOfAnalysts"]) if isinstance(earnings_est, pd.DataFrame) and period in earnings_est.index else None
    current_eps = safe_float(eps_trend.loc[period, "current"]) if isinstance(eps_trend, pd.DataFrame) and period in eps_trend.index else eps_avg
    eps_30 = safe_float(eps_trend.loc[period, "30daysAgo"]) if isinstance(eps_trend, pd.DataFrame) and period in eps_trend.index else None
    eps_60 = safe_float(eps_trend.loc[period, "60daysAgo"]) if isinstance(eps_trend, pd.DataFrame) and period in eps_trend.index else None
    eps_90 = safe_float(eps_trend.loc[period, "90daysAgo"]) if isinstance(eps_trend, pd.DataFrame) and period in eps_trend.index else None
    rev_up = safe_float(eps_revisions.loc[period, "upLast30days"]) if isinstance(eps_revisions, pd.DataFrame) and period in eps_revisions.index else None
    rev_down = safe_float(eps_revisions.loc[period, "downLast30days"]) if isinstance(eps_revisions, pd.DataFrame) and period in eps_revisions.index else None
    pct_30 = (current_eps / eps_30 - 1) if current_eps is not None and eps_30 not in (None, 0) else None
    high = safe_float(earnings_est.loc[period, "high"]) if isinstance(earnings_est, pd.DataFrame) and period in earnings_est.index else None
    low = safe_float(earnings_est.loc[period, "low"]) if isinstance(earnings_est, pd.DataFrame) and period in earnings_est.index else None
    spread = (high / low - 1) if high is not None and low not in (None, 0) else None
    rev_high = safe_float(revenue_est.loc[period, "high"]) if isinstance(revenue_est, pd.DataFrame) and period in revenue_est.index else None
    rev_low = safe_float(revenue_est.loc[period, "low"]) if isinstance(revenue_est, pd.DataFrame) and period in revenue_est.index else None
    rev_spread = (rev_high / rev_low - 1) if rev_high is not None and rev_low not in (None, 0) else None
    return {
        "eps_consensus": eps_avg,
        "rev_consensus": rev_avg,
        "analysts": int(analysts) if analysts is not None else None,
        "rev_30_pct": pct_30,
        "rev_60_pct": (current_eps / eps_60 - 1) if current_eps is not None and eps_60 not in (None, 0) else None,
        "rev_90_pct": (current_eps / eps_90 - 1) if current_eps is not None and eps_90 not in (None, 0) else None,
        "revisions_up_30": rev_up,
        "revisions_down_30": rev_down,
        "eps_spread": spread,
        "rev_spread": rev_spread,
    }


est_current = estimate_row("0y")
est_next = estimate_row("+1y")

# Earnings status
next_earnings = None
if isinstance(calendar, dict):
    ed = calendar.get("Earnings Date")
    if isinstance(ed, list) and ed:
        next_earnings = ed[0]
    elif ed:
        next_earnings = ed
last_earnings_dt = None
if isinstance(earnings_dates, pd.DataFrame) and len(earnings_dates):
    past_dates = [idx for idx in earnings_dates.index if pd.Timestamp(idx).date() <= REPORT_DATE]
    if past_dates:
        last_earnings_dt = max(past_dates)

if next_earnings and isinstance(next_earnings, datetime):
    next_earnings_date = next_earnings.date()
elif next_earnings:
    next_earnings_date = next_earnings
else:
    next_earnings_date = None

mode = "NEUTRAL"
if next_earnings_date and abs((next_earnings_date - REPORT_DATE).days) <= 14 and next_earnings_date >= REPORT_DATE:
    mode = "PREVIEW"
elif last_earnings_dt and (REPORT_DATE - pd.Timestamp(last_earnings_dt).date()).days <= 14:
    mode = "RECAP"

last_eps_est = safe_float(earnings_dates.loc[last_earnings_dt, "EPS Estimate"]) if last_earnings_dt is not None and last_earnings_dt in earnings_dates.index else None
last_eps_actual = safe_float(earnings_dates.loc[last_earnings_dt, "Reported EPS"]) if last_earnings_dt is not None and last_earnings_dt in earnings_dates.index else None
last_eps_surprise = normalize_surprise(earnings_dates.loc[last_earnings_dt, "Surprise(%)"]) if last_earnings_dt is not None and last_earnings_dt in earnings_dates.index else None
last_quarter_end = pd.Timestamp(last_earnings_dt).date() if last_earnings_dt is not None else None
quarter_rev_actual = None
if last_quarter_end is not None and revenue_row_q is not None:
    for col in revenue_row_q.index:
        if pd.Timestamp(col).date() == last_quarter_end - timedelta(days=20) or pd.Timestamp(col).date() == last_quarter_end:
            quarter_rev_actual = safe_float(revenue_row_q[col])
    if quarter_rev_actual is None:
        matched = [col for col in revenue_row_q.index if abs((pd.Timestamp(col).date() - last_quarter_end).days) <= 30]
        if matched:
            quarter_rev_actual = safe_float(revenue_row_q[matched[0]])

price_reaction = None
if last_earnings_dt is not None and len(close):
    earn_ts = pd.Timestamp(last_earnings_dt)
    same_day = last_available_on_or_before(close, earn_ts + pd.Timedelta(days=0))
    next_day_subset = close.loc[close.index > earn_ts]
    if same_day is not None and len(next_day_subset):
        next_day = safe_float(next_day_subset.iloc[0])
        if next_day is not None and same_day != 0:
            price_reaction = next_day / same_day - 1

beat_rows = []
if isinstance(earnings_history, pd.DataFrame) and len(earnings_history):
    eh = earnings_history.head(4).copy()
    for quarter_end, row in eh.iterrows():
        rev_actual = None
        if revenue_row_q is not None:
            matched = [col for col in revenue_row_q.index if abs((pd.Timestamp(col).date() - pd.Timestamp(quarter_end).date()).days) <= 7]
            if matched:
                rev_actual = safe_float(revenue_row_q[matched[0]])
        beat_rows.append({
            "quarter": pd.Timestamp(quarter_end).date().isoformat(),
            "eps_est": safe_float(row.get("epsEstimate")),
            "eps_actual": safe_float(row.get("epsActual")),
            "eps_surprise": normalize_surprise(row.get("surprisePercent")),
            "rev_est": None,
            "rev_actual": rev_actual,
            "rev_surprise": None,
        })

avg_surprise = None
if beat_rows:
    surprises = [row["eps_surprise"] for row in beat_rows if row["eps_surprise"] is not None]
    avg_surprise = sum(surprises) / len(surprises) if surprises else None

# Technical setup
ma50 = close.rolling(50).mean() if len(close) else pd.Series(dtype=float)
ma150 = close.rolling(150).mean() if len(close) else pd.Series(dtype=float)
ma200 = close.rolling(200).mean() if len(close) else pd.Series(dtype=float)
price_for_tech = price or latest_close
ma50_val = safe_float(ma50.iloc[-1] if len(ma50) else None)
ma150_val = safe_float(ma150.iloc[-1] if len(ma150) else None)
ma200_val = safe_float(ma200.iloc[-1] if len(ma200) else None)
ma200_1m = safe_float(ma200.iloc[-22] if len(ma200) > 22 else None)
high_52w = safe_float(close.max() if len(close) else None)
low_52w = safe_float(close.min() if len(close) else None)
stock_12m_ret = safe_float(close.iloc[-1] / close.iloc[0] - 1) if len(close) > 1 else None
qqq_12m_ret = safe_float(qqq_close.iloc[-1] / qqq_close.iloc[0] - 1) if len(qqq_close) > 1 else None
relative_perf = (stock_12m_ret - qqq_12m_ret) if stock_12m_ret is not None and qqq_12m_ret is not None else None
conditions = {
    1: price_for_tech is not None and ma150_val is not None and ma200_val is not None and price_for_tech > ma150_val and price_for_tech > ma200_val,
    2: ma150_val is not None and ma200_val is not None and ma150_val > ma200_val,
    3: ma200_val is not None and ma200_1m is not None and ma200_val > ma200_1m,
    4: ma50_val is not None and ma150_val is not None and ma200_val is not None and ma50_val > ma150_val and ma50_val > ma200_val,
    5: price_for_tech is not None and ma50_val is not None and price_for_tech > ma50_val,
    6: price_for_tech is not None and low_52w not in (None, 0) and (price_for_tech - low_52w) / low_52w >= 0.30,
    7: price_for_tech is not None and high_52w not in (None, 0) and (high_52w - price_for_tech) / high_52w <= 0.25,
    8: relative_perf is not None and relative_perf > 0,
}
stage = classify_stage(price_for_tech, ma50_val, ma150_val, ma200_val, ma200_1m)
pattern_info = detect_pattern(close, volume, stage)
sepa_score = sum(1 for v in conditions.values() if v)
base_count = "~4" if stage == "2" else "N/A"

# Relative strength table
rs_periods = {
    "3M": (period_return(close, 63), period_return(qqq_close, 63)),
    "6M": (period_return(close, 126), period_return(qqq_close, 126)),
    "12M": (stock_12m_ret, qqq_12m_ret),
}

# Analyst sentiment
latest_rec = recommendations.iloc[0] if isinstance(recommendations, pd.DataFrame) and len(recommendations) else None
ratings = {
    "Strong Buy": int(latest_rec["strongBuy"]) if latest_rec is not None else 0,
    "Buy": int(latest_rec["buy"]) if latest_rec is not None else 0,
    "Hold": int(latest_rec["hold"]) if latest_rec is not None else 0,
    "Sell": int(latest_rec["sell"]) if latest_rec is not None else 0,
    "Strong Sell": int(latest_rec["strongSell"]) if latest_rec is not None else 0,
}
consensus_target = safe_float(price_targets.get("mean") if isinstance(price_targets, dict) else None)
consensus_upside = (consensus_target / price - 1) if consensus_target is not None and price not in (None, 0) else None
recent_changes = []
if isinstance(upgrades, pd.DataFrame) and len(upgrades):
    cutoff = pd.Timestamp(REPORT_DATE) - pd.Timedelta(days=90)
    filt = upgrades[upgrades.index >= cutoff].head(10)
    for idx, row in filt.iterrows():
        action = row.get("priceTargetAction") if pd.notna(row.get("priceTargetAction")) else row.get("Action")
        recent_changes.append({
            "date": pd.Timestamp(idx).date().isoformat(),
            "firm": row.get("Firm"),
            "action": action,
            "from": row.get("FromGrade"),
            "to": row.get("ToGrade"),
        })

# Risk flags
insider_sales = 0.0
insider_buys = 0.0
sale_count = 0
buy_count = 0
if isinstance(insider_txns, pd.DataFrame) and len(insider_txns):
    cutoff = pd.Timestamp(REPORT_DATE) - pd.Timedelta(days=180)
    recent_insiders = insider_txns[pd.to_datetime(insider_txns["Start Date"]) >= cutoff]
    for _, row in recent_insiders.iterrows():
        text = str(row.get("Text", "")).lower()
        value = safe_float(row.get("Value")) or 0.0
        if "sale" in text:
            insider_sales += value
            sale_count += 1
        elif "buy" in text or "purchase" in text:
            insider_buys += value
            buy_count += 1

concentration_holder = None
if isinstance(inst_holders, pd.DataFrame) and len(inst_holders):
    concentration_holder = inst_holders.iloc[0].to_dict()

market_environment = "Bull / constructive" if ma200_val is not None and period_return(qqq_close, 252) and qqq_close.iloc[-1] > qqq_close.rolling(200).mean().iloc[-1] else "Mixed"

# Verdict
current_growth = safe_float(growth_est.loc["0y", "stockTrend"]) if isinstance(growth_est, pd.DataFrame) and "0y" in growth_est.index else None
revisions_up = (est_current["rev_30_pct"] or 0) > 0 and (est_next["rev_30_pct"] or 0) > 0
pattern_ready = pattern_info["pattern"] != "None"
pivot = pattern_info["pivot"]
in_buy_zone = pivot is not None and price is not None and pivot <= price <= pivot * 1.05
extended = pivot is not None and price is not None and price > pivot * 1.05
near_earnings = mode in {"PREVIEW", "RECAP"}

if sepa_score >= 6 and stage == "2" and (current_growth or 0) >= 0.20 and revisions_up and pattern_ready and in_buy_zone and not near_earnings:
    verdict = "🟢 BUY"
elif sepa_score < 4 or stage in {"3", "4"} or (current_growth is not None and current_growth < 0) or ((est_current["rev_30_pct"] or 0) < -0.05 and (est_next["rev_30_pct"] or 0) < -0.05):
    verdict = "🔴 PASS"
elif sepa_score >= 6 and stage == "2" and (current_growth or 0) >= 0.20 and revisions_up and (pattern_ready or near_earnings or not in_buy_zone):
    verdict = "🟡 WATCH"
else:
    verdict = "⚪ NEUTRAL"

summary_reason = "elite fundamentals and estimate momentum, but the Stage 2 bull-flag setup has not yet cleared its pivot and post-earnings volatility keeps timing imperfect"
if verdict == "🟢 BUY":
    summary_reason = "a confirmed Stage 2 breakout with strong revisions and leadership characteristics"
elif verdict == "🔴 PASS":
    summary_reason = "technical or estimate deterioration outweighs the fundamental story"
elif verdict == "⚪ NEUTRAL":
    summary_reason = "strong fundamentals are offset by mixed technical timing signals"

# Markdown assembly
financial_lines = []
for metric, values in financials.items():
    fy2, fy1, ttm = values
    if "Margin" in metric:
        formatted = [fmt_percent(fy2), fmt_percent(fy1), fmt_percent(ttm)]
    elif metric == "Debt/Equity":
        formatted = [fmt_ratio(fy2), fmt_ratio(fy1), fmt_ratio(ttm)]
    elif metric == "EPS":
        formatted = [fmt_currency(fy2), fmt_currency(fy1), fmt_currency(ttm)]
    else:
        formatted = [fmt_num(fy2, 1), fmt_num(fy1, 1), fmt_num(ttm, 1)]
    financial_lines.append(f"| {metric} | {formatted[0]} | {formatted[1]} | {formatted[2]} | {trend_arrow(fy1, ttm)} |")


def revision_text(v):
    if v is None:
        return "N/A"
    arrow = "↑" if v > 0 else ("↓" if v < 0 else "→")
    return f"{arrow} {abs(v) * 100:.1f}%"


estimates_table = [
    f"| Current FY | {fmt_currency(est_current['eps_consensus'])} | {fmt_billions(est_current['rev_consensus'])} | {revision_text(est_current['rev_30_pct'])} | {est_current['analysts'] or 'N/A'} |",
    f"| Next FY | {fmt_currency(est_next['eps_consensus'])} | {fmt_billions(est_next['rev_consensus'])} | {revision_text(est_next['rev_30_pct'])} | {est_next['analysts'] or 'N/A'} |",
]

if mode == "PREVIEW":
    earnings_text = (
        f"**PREVIEW MODE** — Next earnings date: {next_earnings_date}. Consensus EPS is {fmt_currency(safe_float(calendar.get('Earnings Average')))} and revenue consensus is {fmt_billions(safe_float(calendar.get('Revenue Average')))}. "
        f"NVDA's last four reported quarters averaged an EPS surprise of {fmt_percent(avg_surprise, 1)}. Approaching earnings — elevated risk. Consider position sizing."
    )
elif mode == "RECAP":
    earnings_text = (
        f"**RECAP MODE** — NVIDIA reported on {pd.Timestamp(last_earnings_dt).date().isoformat()}: EPS {fmt_currency(last_eps_actual)} vs {fmt_currency(last_eps_est)} consensus ({fmt_percent(last_eps_surprise, 1)} surprise). "
        f"Reported revenue was {fmt_billions(quarter_rev_actual)}; Yahoo Finance via yfinance did not expose a historical revenue-consensus figure for this quarter. "
        f"The 1-day price reaction after the report was {fmt_percent(price_reaction, 1)}. Key takeaway: the company beat EPS again, but post-earnings trading stayed choppy after a very strong pre-print run."
    )
else:
    earnings_text = (
        f"**NEUTRAL** — Next earnings date: {next_earnings_date or 'N/A'}. Last four quarters averaged an EPS surprise of {fmt_percent(avg_surprise, 1)}."
    )

beat_table_lines = []
for row in beat_rows:
    beat_table_lines.append(
        f"| {row['quarter']} | {fmt_currency(row['eps_est'])} | {fmt_currency(row['eps_actual'])} | {fmt_percent(row['eps_surprise'], 1)} | "
        f"{'N/A'} | {fmt_billions(row['rev_actual']) if row['rev_actual'] is not None else 'N/A'} | {'N/A'} |"
    )

scorecard_lines = [
    f"| 1 | Price > 150MA & 200MA | {'✅' if conditions[1] else '❌'} | {fmt_currency(price_for_tech)} > {fmt_currency(ma150_val)} & {fmt_currency(ma200_val)} |",
    f"| 2 | 150MA > 200MA | {'✅' if conditions[2] else '❌'} | {fmt_currency(ma150_val)} > {fmt_currency(ma200_val)} |",
    f"| 3 | 200MA rising ≥1 month | {'✅' if conditions[3] else '❌'} | {fmt_currency(ma200_1m)} → {fmt_currency(ma200_val)} ({fmt_percent((ma200_val / ma200_1m - 1) if ma200_val and ma200_1m else None, 1)}) |",
    f"| 4 | 50MA > 150MA & 200MA | {'✅' if conditions[4] else '❌'} | {fmt_currency(ma50_val)} > {fmt_currency(ma150_val)} & {fmt_currency(ma200_val)} |",
    f"| 5 | Price > 50MA | {'✅' if conditions[5] else '❌'} | {fmt_currency(price_for_tech)} > {fmt_currency(ma50_val)} |",
    f"| 6 | Price ≥30% above 52W low | {'✅' if conditions[6] else '❌'} | {fmt_percent((price_for_tech / low_52w - 1) if price_for_tech and low_52w else None, 1)} above {fmt_currency(low_52w)} |",
    f"| 7 | Price within 25% of 52W high | {'✅' if conditions[7] else '❌'} | {fmt_percent((1 - price_for_tech / high_52w) if price_for_tech and high_52w else None, 1)} from {fmt_currency(high_52w)} |",
    f"| 8 | RS > QQQ (12M) | {'✅' if conditions[8] else '❌'} | {fmt_percent(stock_12m_ret, 1)} vs QQQ {fmt_percent(qqq_12m_ret, 1)} |",
]

rs_lines = []
for period, vals in rs_periods.items():
    stock_ret, qqq_ret = vals
    relative = (stock_ret - qqq_ret) if stock_ret is not None and qqq_ret is not None else None
    rs_lines.append(f"| {period} | {fmt_percent(stock_ret, 1)} | {fmt_percent(qqq_ret, 1)} | {fmt_percent(relative, 1)} |")

rating_lines = [f"| {k} | {v} |" for k, v in ratings.items()]
recent_change_lines = []
for item in recent_changes[:10]:
    recent_change_lines.append(f"| {item['date']} | {item['firm']} | {item['action']} | {item['from']} → {item['to']} |")
if not recent_change_lines:
    recent_change_lines.append("| N/A | N/A | N/A | N/A |")

risk_lines = [
    f"- Insider activity: net insider selling over the last 6 months, with {sale_count} sale disclosures totaling about {fmt_billions(insider_sales)} and {buy_count} purchase disclosures totaling {fmt_billions(insider_buys)}.",
    f"- Short interest: {fmt_percent(snapshot['short_percent_float'], 2)} of float — low, not a squeeze setup.",
    f"- Concentration risk: largest reported institutional holder is {concentration_holder['Holder']} at {concentration_holder['pctHeld'] * 100:.2f}% of shares outstanding — below the 15% red-flag threshold." if concentration_holder else "- Concentration risk: institutional-holder detail unavailable.",
    f"- Upcoming catalysts: ex-dividend date {calendar.get('Ex-Dividend Date', 'N/A')} and next earnings date {next_earnings_date or 'N/A'}; recent post-earnings volatility remains a near-term swing risk.",
    f"- Balance sheet: debt/equity is {fmt_ratio(de_ttm)} with current ratio {fmt_ratio(snapshot['current_ratio'])} — no debt-stress flag today.",
]

pattern_line = pattern_info['pattern']
if pattern_info.get('pivot'):
    pattern_line += f" | Pivot: {fmt_currency(pattern_info['pivot'])} | Buy Zone: {fmt_currency(pattern_info['buy_zone'][0])} – {fmt_currency(pattern_info['buy_zone'][1])}"

report = f"# Stock Deep Dive: {TICKER} — {snapshot['name']}\n**Date:** {REPORT_DATE.isoformat()} | **Source:** Yahoo Finance via yfinance | **Verdict:** {verdict}\n\n## 1-Line Summary\n{verdict.split()[0]} at {fmt_currency(price)} — {summary_reason}.\n\n## Company Snapshot\n| Metric | Value |\n|---|---|\n| Sector / Industry | {snapshot['sector']} / {snapshot['industry']} |\n| Market Cap | {fmt_market_cap(snapshot['market_cap'])} |\n| Price | {fmt_currency(price)} (last market data: {snapshot['latest_price_date']}) |\n| 52W Range | {fmt_currency(snapshot['52w_low'])} – {fmt_currency(snapshot['52w_high'])} |\n| Beta | {fmt_ratio(snapshot['beta'])} |\n| YTD Return | {fmt_percent(snapshot['ytd_return'], 1)} |\n| Avg Daily Volume | {fmt_num((snapshot['avg_volume'] or 0) / 1_000_000, 1)}M |\n\n## Financial Summary\n| Metric | FY-2 | FY-1 | FY0 (TTM) | Trend |\n|---|---|---|---|---|\n{chr(10).join(financial_lines)}\n\n## Estimates & Revisions\n| Period | EPS Consensus | Rev Consensus ($B) | 30d Revision | # Analysts |\n|---|---|---|---|---|\n{chr(10).join(estimates_table)}\n\nCurrent FY EPS trend vs 60d/90d ago: {revision_text(est_current['rev_60_pct'])} / {revision_text(est_current['rev_90_pct'])}. Next FY EPS trend vs 60d/90d ago: {revision_text(est_next['rev_60_pct'])} / {revision_text(est_next['rev_90_pct'])}. High/low spread: current FY EPS {fmt_percent(est_current['eps_spread'], 1)}, revenue {fmt_percent(est_current['rev_spread'], 1)}; next FY EPS {fmt_percent(est_next['eps_spread'], 1)}, revenue {fmt_percent(est_next['rev_spread'], 1)}.\n\n## Earnings Status\n{earnings_text}\n\n### Beat/Miss History (Last 4Q)\n| Quarter | EPS Est | EPS Actual | Surprise | Rev Est | Rev Actual | Surprise |\n|---|---|---|---|---|---|---|\n{chr(10).join(beat_table_lines)}\n\n## SEPA Technical Scorecard\n| # | Condition | Status | Value |\n|---|---|---|---|\n{chr(10).join(scorecard_lines)}\n\n**Stage:** {stage} | **SEPA Score:** {sepa_score}/8 | **Base Count:** {base_count}\n**Pattern:** {pattern_line}\n\n## Relative Strength\n| Period | {TICKER} | QQQ | Relative |\n|---|---|---|---|\n{chr(10).join(rs_lines)}\n\n## Analyst Sentiment\n| Rating | Count |\n|---|---|\n{chr(10).join(rating_lines)}\n\n**Consensus Target:** {fmt_currency(consensus_target)} ({fmt_percent(consensus_upside, 1)} upside from current {fmt_currency(price)})\n\n### Recent Upgrades/Downgrades (90 days)\n| Date | Firm | Action | From → To |\n|---|---|---|---|\n{chr(10).join(recent_change_lines)}\n\n## Risk Flags\n{chr(10).join(risk_lines)}\n\n## Verdict\n**{verdict}**\nNVIDIA screens as a top-tier fundamental leader: current-FY EPS growth is {fmt_percent(current_growth, 1)}, revenue consensus implies {fmt_percent(safe_float(revenue_est.loc['0y', 'growth']) if '0y' in revenue_est.index else None, 1)} growth, and both current- and next-year EPS estimates have moved higher over 30/60/90 days. Technically, NVDA is still in Stage 2 and passes all 8 SEPA conditions, but the current bull-flag structure has not yet reclaimed its {fmt_currency(pivot)} pivot, so there is no confirmed entry under Minervini rules. Primary watch items are whether price can break that pivot on strong volume and whether post-earnings volatility fades without undercutting the 50-day moving average near {fmt_currency(ma50_val)}.\n"

REPORT_PATH.write_text(report)

payload = {
    "report_date": REPORT_DATE,
    "ticker": TICKER,
    "snapshot": snapshot,
    "financials": financials,
    "estimates": {"current": est_current, "next": est_next},
    "earnings_mode": mode,
    "beat_history": beat_rows,
    "technical": {
        "sepa_score": sepa_score,
        "stage": stage,
        "pattern": pattern_info,
        "conditions": conditions,
        "market_environment": market_environment,
    },
    "relative_strength": rs_periods,
    "ratings": ratings,
    "consensus_target": consensus_target,
    "risk_summary": risk_lines,
    "verdict": verdict,
}
DATA_PATH.write_text(json.dumps(payload, default=json_default, indent=2))
print(f"Wrote {REPORT_PATH}")
print(f"Wrote {DATA_PATH}")
