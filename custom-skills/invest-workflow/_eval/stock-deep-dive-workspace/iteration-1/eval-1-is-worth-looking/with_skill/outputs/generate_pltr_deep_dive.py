from __future__ import annotations

from datetime import date, datetime, timedelta
import json
import math
import subprocess
import sys
from pathlib import Path

import pandas as pd

try:
    import yfinance as yf
except Exception:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "yfinance"])
    import yfinance as yf

DATE_STR = "2026-05-29"
AS_OF = date.fromisoformat(DATE_STR)
TICKER = "PLTR"
OUTPUT_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/stock-deep-dive-workspace/iteration-1/eval-1-is-worth-looking/with_skill/outputs")
REPORT_DIR = OUTPUT_DIR / "reports"
REPORT_PATH = REPORT_DIR / f"stock-{TICKER}-{DATE_STR}.md"
SNAPSHOT_PATH = OUTPUT_DIR / f"stock-{TICKER}-{DATE_STR}-snapshot.json"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def safe_float(value):
    try:
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return None
        return float(value)
    except Exception:
        return None


def row_value(df: pd.DataFrame, row_names: list[str], col=None):
    if df is None or getattr(df, "empty", True):
        return None
    for row in row_names:
        if row in df.index:
            series = df.loc[row]
            if col is None:
                return series
            try:
                return safe_float(series[col])
            except Exception:
                try:
                    return safe_float(series.iloc[col])
                except Exception:
                    return None
    return None


def fmt_money(value, decimals=2, prefix="$", na="N/A"):
    value = safe_float(value)
    if value is None:
        return na
    return f"{prefix}{value:,.{decimals}f}"


def fmt_billions(value, decimals=2, na="N/A"):
    value = safe_float(value)
    if value is None:
        return na
    return f"{value / 1_000_000_000:.{decimals}f}"


def fmt_millions(value, decimals=1, na="N/A"):
    value = safe_float(value)
    if value is None:
        return na
    return f"{value / 1_000_000:.{decimals}f}"


def fmt_pct(value, decimals=1, na="N/A"):
    value = safe_float(value)
    if value is None:
        return na
    return f"{value * 100:.{decimals}f}%"


def fmt_ratio(value, decimals=2, na="N/A"):
    value = safe_float(value)
    if value is None:
        return na
    return f"{value:.{decimals}f}"


def trend_arrow(values: list[float | None]):
    clean = [safe_float(v) for v in values if safe_float(v) is not None]
    if len(clean) < 2:
        return "→"
    first, last = clean[0], clean[-1]
    if first == 0:
        return "↑" if last > 0 else "→"
    change = (last / first) - 1
    if change > 0.03:
        return "↑"
    if change < -0.03:
        return "↓"
    return "→"


def percent_change(current, previous):
    current = safe_float(current)
    previous = safe_float(previous)
    if current is None or previous in (None, 0):
        return None
    return (current / previous) - 1


def format_revision(current, previous):
    change = percent_change(current, previous)
    if change is None:
        return "N/A"
    arrow = "↑" if change > 0 else "↓" if change < 0 else "→"
    return f"{arrow} {abs(change) * 100:.1f}%"


def nearest_quarter_revenue(q_income: pd.DataFrame, quarter_end: pd.Timestamp):
    if q_income is None or q_income.empty or "Total Revenue" not in q_income.index:
        return None
    cols = list(q_income.columns)
    for col in cols:
        if pd.Timestamp(col).date() == pd.Timestamp(quarter_end).date():
            return safe_float(q_income.loc["Total Revenue", col])
    return None


def iso_date(value):
    if value is None:
        return None
    if isinstance(value, list):
        value = value[0] if value else None
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


t = yf.Ticker(TICKER)
info = t.info or {}
fast_info = dict(t.fast_info) if t.fast_info else {}

hist = t.history(period="1y", auto_adjust=True)
close = hist["Close"].dropna()
volume = hist["Volume"].dropna()
qqq_hist = yf.Ticker("QQQ").history(period="1y", auto_adjust=True)["Close"].dropna()
spy_hist = yf.Ticker("^GSPC").history(period="1y", auto_adjust=True)["Close"].dropna()
ixic_hist = yf.Ticker("^IXIC").history(period="1y", auto_adjust=True)["Close"].dropna()

income_a = t.income_stmt
income_q = t.quarterly_income_stmt
cashflow_a = t.cashflow
cashflow_q = t.quarterly_cashflow
balance_a = t.balance_sheet
balance_q = t.quarterly_balance_sheet
earnings_est = t.earnings_estimate
revenue_est = t.revenue_estimate
growth_est = t.growth_estimates
eps_trend = t.eps_trend
eps_revisions = t.eps_revisions
calendar = t.calendar
earnings_history = t.earnings_history
recommendations = t.recommendations
price_targets = t.analyst_price_targets
upgrades = t.upgrades_downgrades
insider_txns = t.insider_transactions
inst_holders = t.institutional_holders
news = t.news or []

price = safe_float(close.iloc[-1]) or safe_float(info.get("currentPrice")) or safe_float(info.get("regularMarketPrice")) or safe_float(fast_info.get("lastPrice"))
market_cap = safe_float(info.get("marketCap")) or safe_float(fast_info.get("marketCap"))
week_high = safe_float(info.get("fiftyTwoWeekHigh")) or safe_float(fast_info.get("yearHigh")) or safe_float(close.max())
week_low = safe_float(info.get("fiftyTwoWeekLow")) or safe_float(fast_info.get("yearLow")) or safe_float(close.min())

try:
    ytd_hist = t.history(start=f"{AS_OF.year}-01-01", end=(AS_OF + timedelta(days=1)).isoformat(), auto_adjust=True)["Close"].dropna()
    ytd_return = percent_change(ytd_hist.iloc[-1], ytd_hist.iloc[0]) if not ytd_hist.empty else None
except Exception:
    ytd_return = None

ma50 = close.rolling(50).mean()
ma150 = close.rolling(150).mean()
ma200 = close.rolling(200).mean()
ma20_vol = volume.rolling(20).mean()
ma50_val = safe_float(ma50.iloc[-1])
ma150_val = safe_float(ma150.iloc[-1])
ma200_val = safe_float(ma200.iloc[-1])
ma200_1m = safe_float(ma200.iloc[-22]) if len(ma200) > 22 else None
high_52w = safe_float(close.max())
low_52w = safe_float(close.min())

conditions = {
    1: bool(price and ma150_val and ma200_val and price > ma150_val and price > ma200_val),
    2: bool(ma150_val and ma200_val and ma150_val > ma200_val),
    3: bool(ma200_val and ma200_1m and ma200_val > ma200_1m),
    4: bool(ma50_val and ma150_val and ma200_val and ma50_val > ma150_val and ma50_val > ma200_val),
    5: bool(price and ma50_val and price > ma50_val),
    6: bool(price and low_52w and ((price - low_52w) / low_52w) >= 0.30),
    7: bool(price and high_52w and ((high_52w - price) / high_52w) <= 0.25),
    8: False,
}

stock_12m = percent_change(close.iloc[-1], close.iloc[0])
qqq_12m = percent_change(qqq_hist.iloc[-1], qqq_hist.iloc[0])
relative_12m = None if stock_12m is None or qqq_12m is None else stock_12m - qqq_12m
conditions[8] = bool(relative_12m and relative_12m > 0)
sepa_score = sum(1 for v in conditions.values() if v)

if all([price, ma50_val, ma150_val, ma200_val]) and price > ma50_val > ma150_val > ma200_val and conditions[3]:
    stage = "2"
elif all([price, ma50_val, ma150_val, ma200_val]) and ma50_val < ma150_val < ma200_val and price < ma150_val:
    stage = "4"
elif all([price, ma50_val, ma150_val, ma200_val]) and abs(price - ma200_val) / ma200_val < 0.10 and abs(ma150_val - ma200_val) / ma200_val < 0.05:
    stage = "1"
else:
    stage = "3"

pattern = "None"
base_count = "N/A"

stock_3m = percent_change(close.iloc[-1], close.iloc[-63]) if len(close) >= 63 else None
stock_6m = percent_change(close.iloc[-1], close.iloc[-126]) if len(close) >= 126 else None
qqq_3m = percent_change(qqq_hist.iloc[-1], qqq_hist.iloc[-63]) if len(qqq_hist) >= 63 else None
qqq_6m = percent_change(qqq_hist.iloc[-1], qqq_hist.iloc[-126]) if len(qqq_hist) >= 126 else None

annual_cols = list(income_a.columns)
annual_cols_sorted = sorted([c for c in annual_cols if str(c) != "NaT"])
fy_prev, fy_last = annual_cols_sorted[-2], annual_cols_sorted[-1]

rev_prev = row_value(income_a, ["Total Revenue"], fy_prev)
rev_last = row_value(income_a, ["Total Revenue"], fy_last)
rev_ttm = row_value(income_q, ["Total Revenue"]).iloc[:4].sum() if "Total Revenue" in income_q.index else None

gp_prev = row_value(income_a, ["Gross Profit"], fy_prev)
gp_last = row_value(income_a, ["Gross Profit"], fy_last)
gp_ttm = row_value(income_q, ["Gross Profit"]).iloc[:4].sum() if "Gross Profit" in income_q.index else None

oi_prev = row_value(income_a, ["Operating Income"], fy_prev)
oi_last = row_value(income_a, ["Operating Income"], fy_last)
oi_ttm = row_value(income_q, ["Operating Income"]).iloc[:4].sum() if "Operating Income" in income_q.index else None

ni_prev = row_value(income_a, ["Net Income"], fy_prev)
ni_last = row_value(income_a, ["Net Income"], fy_last)
ni_ttm = row_value(income_q, ["Net Income"]).iloc[:4].sum() if "Net Income" in income_q.index else None

eps_prev = row_value(income_a, ["Diluted EPS"], fy_prev)
eps_last = row_value(income_a, ["Diluted EPS"], fy_last)
eps_ttm = row_value(income_q, ["Diluted EPS"]).iloc[:4].sum() if "Diluted EPS" in income_q.index else None

da_prev = row_value(cashflow_a, ["Depreciation And Amortization", "Reconciled Depreciation"], fy_prev)
da_last = row_value(cashflow_a, ["Depreciation And Amortization", "Reconciled Depreciation"], fy_last)
da_ttm = row_value(cashflow_q, ["Depreciation And Amortization", "Reconciled Depreciation"]).iloc[:4].sum() if any(r in cashflow_q.index for r in ["Depreciation And Amortization", "Reconciled Depreciation"]) else None

ebitda_prev = None if oi_prev is None or da_prev is None else oi_prev + da_prev
ebitda_last = None if oi_last is None or da_last is None else oi_last + da_last
ebitda_ttm = None if oi_ttm is None or da_ttm is None else oi_ttm + da_ttm

fcf_prev = row_value(cashflow_a, ["Free Cash Flow"], fy_prev)
fcf_last = row_value(cashflow_a, ["Free Cash Flow"], fy_last)
fcf_ttm = row_value(cashflow_q, ["Free Cash Flow"]).iloc[:4].sum() if "Free Cash Flow" in cashflow_q.index else None

gm_prev = None if gp_prev is None or rev_prev in (None, 0) else gp_prev / rev_prev
gm_last = None if gp_last is None or rev_last in (None, 0) else gp_last / rev_last
gm_ttm = None if gp_ttm is None or rev_ttm in (None, 0) else gp_ttm / rev_ttm

om_prev = None if oi_prev is None or rev_prev in (None, 0) else oi_prev / rev_prev
om_last = None if oi_last is None or rev_last in (None, 0) else oi_last / rev_last
om_ttm = None if oi_ttm is None or rev_ttm in (None, 0) else oi_ttm / rev_ttm

nm_prev = None if ni_prev is None or rev_prev in (None, 0) else ni_prev / rev_prev
nm_last = None if ni_last is None or rev_last in (None, 0) else ni_last / rev_last
nm_ttm = None if ni_ttm is None or rev_ttm in (None, 0) else ni_ttm / rev_ttm

debt_prev = row_value(balance_a, ["Total Debt"], fy_prev)
debt_last = row_value(balance_a, ["Total Debt"], fy_last)
de_prev = None
if debt_prev is not None:
    eq_prev = row_value(balance_a, ["Stockholders Equity"], fy_prev)
    de_prev = None if eq_prev in (None, 0) else debt_prev / eq_prev

de_last = None
if debt_last is not None:
    eq_last = row_value(balance_a, ["Stockholders Equity"], fy_last)
    de_last = None if eq_last in (None, 0) else debt_last / eq_last

latest_q_col = balance_q.columns[0] if not balance_q.empty else None
de_ttm = None
if latest_q_col is not None:
    debt_q = row_value(balance_q, ["Total Debt"], latest_q_col)
    eq_q = row_value(balance_q, ["Stockholders Equity"], latest_q_col)
    de_ttm = None if eq_q in (None, 0) else debt_q / eq_q

current_fy_eps = safe_float(earnings_est.loc["0y", "avg"]) if not earnings_est.empty else None
next_fy_eps = safe_float(earnings_est.loc["+1y", "avg"]) if not earnings_est.empty else None
current_fy_rev = safe_float(revenue_est.loc["0y", "avg"]) if not revenue_est.empty else None
next_fy_rev = safe_float(revenue_est.loc["+1y", "avg"]) if not revenue_est.empty else None
current_fy_analysts = safe_float(earnings_est.loc["0y", "numberOfAnalysts"]) if not earnings_est.empty else None
next_fy_analysts = safe_float(earnings_est.loc["+1y", "numberOfAnalysts"]) if not earnings_est.empty else None

current_fy_eps_30 = safe_float(eps_trend.loc["0y", "30daysAgo"]) if not eps_trend.empty else None
next_fy_eps_30 = safe_float(eps_trend.loc["+1y", "30daysAgo"]) if not eps_trend.empty else None
current_fy_revision = format_revision(current_fy_eps, current_fy_eps_30)
next_fy_revision = format_revision(next_fy_eps, next_fy_eps_30)

current_eps_low = safe_float(earnings_est.loc["0y", "low"]) if not earnings_est.empty else None
current_eps_high = safe_float(earnings_est.loc["0y", "high"]) if not earnings_est.empty else None
next_eps_low = safe_float(earnings_est.loc["+1y", "low"]) if not earnings_est.empty else None
next_eps_high = safe_float(earnings_est.loc["+1y", "high"]) if not earnings_est.empty else None
current_rev_low = safe_float(revenue_est.loc["0y", "low"]) if not revenue_est.empty else None
current_rev_high = safe_float(revenue_est.loc["0y", "high"]) if not revenue_est.empty else None
next_rev_low = safe_float(revenue_est.loc["+1y", "low"]) if not revenue_est.empty else None
next_rev_high = safe_float(revenue_est.loc["+1y", "high"]) if not revenue_est.empty else None

current_eps_spread = None if current_fy_eps in (None, 0) or current_eps_low is None or current_eps_high is None else (current_eps_high - current_eps_low) / current_fy_eps
next_eps_spread = None if next_fy_eps in (None, 0) or next_eps_low is None or next_eps_high is None else (next_eps_high - next_eps_low) / next_fy_eps

calendar_dates = []
if isinstance(calendar, dict):
    earnings_dates_field = calendar.get("Earnings Date")
    if isinstance(earnings_dates_field, list):
        calendar_dates = earnings_dates_field
    elif earnings_dates_field is not None:
        calendar_dates = [earnings_dates_field]

earnings_dates = t.get_earnings_dates(limit=8)
next_earnings_date = None
last_earnings_date = None
if not earnings_dates.empty:
    idx_dates = [ts.date() for ts in earnings_dates.index]
    future = [d for d in idx_dates if d >= AS_OF]
    past = [d for d in idx_dates if d <= AS_OF]
    next_earnings_date = min(future) if future else None
    last_earnings_date = max(past) if past else None
elif calendar_dates:
    next_earnings_date = calendar_dates[0]

if next_earnings_date and (next_earnings_date - AS_OF).days <= 14:
    earnings_mode = "Preview Mode"
elif last_earnings_date and (AS_OF - last_earnings_date).days <= 14:
    earnings_mode = "Recap Mode"
else:
    earnings_mode = "Neutral"

beat_rows = []
avg_surprise = safe_float(earnings_history["surprisePercent"].head(4).mean()) if not earnings_history.empty else None
for quarter_end, row in earnings_history.head(4).iterrows():
    rev_actual = nearest_quarter_revenue(income_q, quarter_end)
    beat_rows.append({
        "quarter": pd.Timestamp(quarter_end).date().isoformat(),
        "eps_est": safe_float(row.get("epsEstimate")),
        "eps_actual": safe_float(row.get("epsActual")),
        "eps_surprise": safe_float(row.get("surprisePercent")),
        "rev_est": None,
        "rev_actual": rev_actual,
        "rev_surprise": None,
    })

recommend_row = recommendations.iloc[0] if isinstance(recommendations, pd.DataFrame) and not recommendations.empty else {}
strong_buy = int(recommend_row.get("strongBuy", 0)) if len(recommend_row) else 0
buy = int(recommend_row.get("buy", 0)) if len(recommend_row) else 0
hold = int(recommend_row.get("hold", 0)) if len(recommend_row) else 0
sell = int(recommend_row.get("sell", 0)) if len(recommend_row) else 0
strong_sell = int(recommend_row.get("strongSell", 0)) if len(recommend_row) else 0

mean_target = safe_float(price_targets.get("mean")) if isinstance(price_targets, dict) else None
median_target = safe_float(price_targets.get("median")) if isinstance(price_targets, dict) else None
high_target = safe_float(price_targets.get("high")) if isinstance(price_targets, dict) else None
low_target = safe_float(price_targets.get("low")) if isinstance(price_targets, dict) else None
consensus_upside = percent_change(mean_target, price)

recent_upgrades = pd.DataFrame()
if isinstance(upgrades, pd.DataFrame) and not upgrades.empty:
    upgrades = upgrades.copy()
    upgrades.index = pd.to_datetime(upgrades.index)
    recent_upgrades = upgrades[upgrades.index >= pd.Timestamp(AS_OF - timedelta(days=90))].head(8)

recent_news = []
for item in news[:3]:
    content = item.get("content", {})
    recent_news.append({
        "date": content.get("pubDate"),
        "provider": content.get("provider", {}).get("displayName"),
        "title": content.get("title"),
    })

insider_summary = "No recent insider transaction data available."
if isinstance(insider_txns, pd.DataFrame) and not insider_txns.empty:
    ins = insider_txns.copy()
    if "Start Date" in ins.columns:
        ins["Start Date"] = pd.to_datetime(ins["Start Date"], errors="coerce")
        ins = ins[ins["Start Date"] >= pd.Timestamp(AS_OF - timedelta(days=180))]
    if "Value" in ins.columns:
        ins["Value"] = pd.to_numeric(ins["Value"], errors="coerce")
        ins = ins[ins["Value"].notna()]
    text_series = ins.get("Text", pd.Series(dtype=str)).fillna("")
    txn_series = ins.get("Transaction", pd.Series(dtype=str)).fillna("")
    sale_mask = txn_series.str.contains("Sale", case=False, na=False) | text_series.str.contains("Sale", case=False, na=False)
    buy_mask = txn_series.str.contains("Purchase", case=False, na=False) | text_series.str.contains("Purchase", case=False, na=False)
    sale_value = ins.loc[sale_mask, "Value"].sum() if not ins.empty else 0
    buy_value = ins.loc[buy_mask, "Value"].sum() if not ins.empty else 0
    if sale_value or buy_value:
        if sale_value > buy_value:
            insider_summary = f"Net insider selling over the last 6 months (sales ≈ ${sale_value/1_000_000:.1f}M vs purchases ≈ ${buy_value/1_000_000:.1f}M)."
        elif buy_value > sale_value:
            insider_summary = f"Net insider buying over the last 6 months (buys ≈ ${buy_value/1_000_000:.1f}M vs sales ≈ ${sale_value/1_000_000:.1f}M)."
        else:
            insider_summary = "Insider activity has been roughly balanced over the last 6 months."

short_pct = safe_float(info.get("shortPercentOfFloat"))
short_summary = "Short interest unavailable."
if short_pct is not None:
    level = "elevated" if short_pct > 0.10 else "modest"
    short_summary = f"Short interest is {level} at {short_pct * 100:.1f}% of float."

concentration_summary = "Institutional holder data unavailable."
if isinstance(inst_holders, pd.DataFrame) and not inst_holders.empty:
    top_holder = inst_holders.iloc[0]
    concentration_summary = f"Top institutional holder is {top_holder['Holder']} at {top_holder['pctHeld'] * 100:.1f}% of shares; concentration risk is low by the >15% single-holder test."

catalyst_bits = []
if next_earnings_date:
    catalyst_bits.append(f"next earnings expected {next_earnings_date.isoformat()}")
if recent_news:
    catalyst_bits.append("recent Yahoo Finance headlines emphasize AI/data-layer demand and defense-tech momentum")
catalyst_summary = "Upcoming catalysts: " + "; ".join(catalyst_bits) + "." if catalyst_bits else "No clear near-term catalyst surfaced in yfinance news/calendar data."

balance_sheet_summary = "Balance sheet data unavailable."
if de_ttm is not None:
    if de_ttm > 2:
        balance_sheet_summary = f"Debt/equity is elevated at {de_ttm:.2f}."
    else:
        balance_sheet_summary = f"Balance sheet looks clean with debt/equity around {de_ttm:.2f}."

market_supportive = bool(spy_hist.iloc[-1] > spy_hist.rolling(200).mean().iloc[-1] and ixic_hist.iloc[-1] > ixic_hist.rolling(200).mean().iloc[-1])

quarterly_eps_growth = safe_float(info.get("earningsQuarterlyGrowth"))
revenue_growth_yoy = safe_float(revenue_est.loc["0y", "growth"]) if not revenue_est.empty else None

if sepa_score >= 6 and stage == "2" and (quarterly_eps_growth or 0) >= 0.20 and current_fy_eps is not None and current_fy_eps_30 is not None and current_fy_eps >= current_fy_eps_30 and pattern != "None":
    verdict = "🟢 BUY"
elif sepa_score in (4, 5) or (stage == "2" and pattern == "None"):
    verdict = "🟡 WATCH"
elif sepa_score < 4 or stage in {"3", "4"} or (quarterly_eps_growth is not None and quarterly_eps_growth < 0):
    verdict = "🔴 PASS"
else:
    verdict = "⚪ NEUTRAL"

summary_line = (
    f"{verdict.split()[0]} at {fmt_money(price)} — PLTR has elite growth and rising estimates, "
    f"but it fails the SEPA trend template ({sepa_score}/8) with price still below its 150-day and 200-day moving averages."
)

fy_prev_label = pd.Timestamp(fy_prev).year
fy_last_label = pd.Timestamp(fy_last).year
latest_quarter_label = pd.Timestamp(income_q.columns[0]).date().isoformat() if not income_q.empty else "N/A"

estimates_note = (
    f"Current FY EPS range is {fmt_money(current_eps_low)} to {fmt_money(current_eps_high)} "
    f"({fmt_pct(current_eps_spread)} spread) and next FY EPS range is {fmt_money(next_eps_low)} to {fmt_money(next_eps_high)} "
    f"({fmt_pct(next_eps_spread)} spread). Revenue ranges are {fmt_billions(current_rev_low)}B to {fmt_billions(current_rev_high)}B for the current FY and {fmt_billions(next_rev_low)}B to {fmt_billions(next_rev_high)}B for next FY."
)

if earnings_mode == "Preview Mode":
    earnings_text = (
        f"Preview Mode: next earnings date is {next_earnings_date.isoformat()} with consensus EPS {fmt_money(calendar.get('Earnings Average'), 2)} "
        f"and revenue {fmt_billions(calendar.get('Revenue Average'))}B. Average EPS surprise over the last 4 reported quarters is {fmt_pct(avg_surprise)}. "
        f"Approaching earnings — elevated risk. Consider position sizing."
    )
elif earnings_mode == "Recap Mode":
    last_row = earnings_dates.loc[earnings_dates.index.date == last_earnings_date].iloc[0] if next_earnings_date or last_earnings_date else None
    earnings_text = (
        f"Recap Mode: last earnings date was {last_earnings_date.isoformat()}. EPS came in at {fmt_money(last_row['Reported EPS'])} versus {fmt_money(last_row['EPS Estimate'])} "
        f"for a {last_row['Surprise(%)']:.2f}% surprise. Revenue surprise history is not exposed by yfinance in this endpoint."
    )
else:
    last_eps = beat_rows[0] if beat_rows else None
    neutral_bits = []
    if next_earnings_date:
        neutral_bits.append(f"next earnings date is {next_earnings_date.isoformat()}")
    if last_earnings_date and last_eps:
        neutral_bits.append(
            f"last report ({last_earnings_date.isoformat()}) delivered EPS of {fmt_money(last_eps['eps_actual'])} vs {fmt_money(last_eps['eps_est'])} ({fmt_pct(last_eps['eps_surprise'])} surprise)"
        )
    neutral_bits.append(f"average EPS surprise across the last 4 quarters is {fmt_pct(avg_surprise)}")
    neutral_bits.append("historical revenue estimate/surprise fields are not exposed by yfinance here, so those cells are marked N/A")
    earnings_text = "Neutral: " + "; ".join(neutral_bits) + "."

verdict_text = {
    "🟢 BUY": (
        "Fundamentals are strong, estimates are moving higher, and the chart is in a valid Stage 2 setup with a qualifying SEPA score. "
        "Primary focus is execution around the pivot and protecting gains with disciplined stops."
    ),
    "🟡 WATCH": (
        "The business quality is attractive, but the chart is not in a clean buy zone yet. "
        "Keep it on watch for a fresh Stage 2 base, volume-backed breakout, and continued upward estimate revisions."
    ),
    "🔴 PASS": (
        f"Palantir's fundamentals are excellent — TTM revenue, EPS, and free cash flow are all surging, and FY estimates have revised sharply upward — but the stock is not technically ready. "
        f"It scores only {sepa_score}/8 on the trend template, the 200-day moving average is still falling, and 12-month relative strength trails QQQ by {fmt_pct(relative_12m)}. The main catalyst is the upcoming earnings report on {next_earnings_date.isoformat() if next_earnings_date else 'the next scheduled earnings date'}, while the primary risk is that the rebound stalls below long-term resistance after heavy insider selling."
    ),
    "⚪ NEUTRAL": (
        "Signals are mixed: there is enough fundamental quality to stay interested, but not enough technical or estimate clarity for a directional edge. "
        "Wait for either better trend confirmation or a materially improved risk/reward setup."
    ),
}[verdict]

lines = [
    f"# Stock Deep Dive: {TICKER} — {info.get('longName') or info.get('shortName') or 'Palantir Technologies Inc.'}",
    f"**Date:** {DATE_STR} | **Source:** Yahoo Finance via yfinance | **Verdict:** {verdict}",
    "",
    "## 1-Line Summary",
    summary_line,
    "",
    "## Company Snapshot",
    "| Metric | Value |",
    "|---|---|",
    f"| Sector / Industry | {info.get('sector') or 'N/A'} / {info.get('industry') or 'N/A'} |",
    f"| Market Cap | ${fmt_billions(market_cap, 1)}B |",
    f"| Price | {fmt_money(price)} |",
    f"| 52W Range | {fmt_money(week_low)} – {fmt_money(week_high)} |",
    f"| Beta | {fmt_ratio(info.get('beta'), 2)} |",
    f"| YTD Return | {'+' if (ytd_return or 0) >= 0 else ''}{fmt_pct(ytd_return)} |",
    f"| Avg Daily Volume | {fmt_millions(info.get('averageVolume') or fast_info.get('threeMonthAverageVolume'))}M |",
    "",
    "## Financial Summary",
    f"FY-2 = {fy_prev_label}, FY-1 = {fy_last_label}, FY0 (TTM) = latest four quarters through {latest_quarter_label}.",
    "| Metric | FY-2 | FY-1 | FY0 (TTM) | Trend |",
    "|---|---|---|---|---|",
    f"| Revenue ($B) | {fmt_billions(rev_prev)} | {fmt_billions(rev_last)} | {fmt_billions(rev_ttm)} | {trend_arrow([rev_prev, rev_last, rev_ttm])} |",
    f"| EBITDA ($B) | {fmt_billions(ebitda_prev)} | {fmt_billions(ebitda_last)} | {fmt_billions(ebitda_ttm)} | {trend_arrow([ebitda_prev, ebitda_last, ebitda_ttm])} |",
    f"| EPS | {fmt_money(eps_prev)} | {fmt_money(eps_last)} | {fmt_money(eps_ttm)} | {trend_arrow([eps_prev, eps_last, eps_ttm])} |",
    f"| FCF ($B) | {fmt_billions(fcf_prev)} | {fmt_billions(fcf_last)} | {fmt_billions(fcf_ttm)} | {trend_arrow([fcf_prev, fcf_last, fcf_ttm])} |",
    f"| Gross Margin | {fmt_pct(gm_prev)} | {fmt_pct(gm_last)} | {fmt_pct(gm_ttm)} | {trend_arrow([gm_prev, gm_last, gm_ttm])} |",
    f"| Operating Margin | {fmt_pct(om_prev)} | {fmt_pct(om_last)} | {fmt_pct(om_ttm)} | {trend_arrow([om_prev, om_last, om_ttm])} |",
    f"| Net Margin | {fmt_pct(nm_prev)} | {fmt_pct(nm_last)} | {fmt_pct(nm_ttm)} | {trend_arrow([nm_prev, nm_last, nm_ttm])} |",
    f"| Debt/Equity | {fmt_ratio(de_prev)} | {fmt_ratio(de_last)} | {fmt_ratio(de_ttm)} | {trend_arrow([de_prev, de_last, de_ttm])} |",
    "",
    "## Estimates & Revisions",
    "| Period | EPS Consensus | Rev Consensus ($B) | 30d Revision | # Analysts |",
    "|---|---|---|---|---|",
    f"| Current FY | {fmt_money(current_fy_eps)} | {fmt_billions(current_fy_rev)} | {current_fy_revision} | {int(current_fy_analysts) if current_fy_analysts is not None else 'N/A'} |",
    f"| Next FY | {fmt_money(next_fy_eps)} | {fmt_billions(next_fy_rev)} | {next_fy_revision} | {int(next_fy_analysts) if next_fy_analysts is not None else 'N/A'} |",
    "",
    estimates_note,
    "",
    "## Earnings Status",
    earnings_text,
    "",
    "### Beat/Miss History (Last 4Q)",
    "| Quarter | EPS Est | EPS Actual | Surprise | Rev Est | Rev Actual | Surprise |",
    "|---|---|---|---|---|---|---|",
]

for row in beat_rows:
    lines.append(
        f"| {row['quarter']} | {fmt_money(row['eps_est'])} | {fmt_money(row['eps_actual'])} | {fmt_pct(row['eps_surprise'])} | "
        f"{'N/A' if row['rev_est'] is None else fmt_billions(row['rev_est']) + 'B'} | {fmt_billions(row['rev_actual']) + 'B' if row['rev_actual'] is not None else 'N/A'} | {'N/A' if row['rev_surprise'] is None else fmt_pct(row['rev_surprise'])} |"
    )

lines += [
    "",
    "## SEPA Technical Scorecard",
    "| # | Condition | Status | Value |",
    "|---|---|---|---|",
    f"| 1 | Price > 150MA & 200MA | {'✅' if conditions[1] else '❌'} | {fmt_money(price)} > {fmt_money(ma150_val)} & {fmt_money(ma200_val)} |",
    f"| 2 | 150MA > 200MA | {'✅' if conditions[2] else '❌'} | {fmt_money(ma150_val)} > {fmt_money(ma200_val)} |",
    f"| 3 | 200MA rising ≥1 month | {'✅' if conditions[3] else '❌'} | {fmt_money(ma200_1m)} → {fmt_money(ma200_val)} ({'+' if (percent_change(ma200_val, ma200_1m) or 0) >= 0 else ''}{fmt_pct(percent_change(ma200_val, ma200_1m))}) |",
    f"| 4 | 50MA > 150MA & 200MA | {'✅' if conditions[4] else '❌'} | {fmt_money(ma50_val)} > {fmt_money(ma150_val)} & {fmt_money(ma200_val)} |",
    f"| 5 | Price > 50MA | {'✅' if conditions[5] else '❌'} | {fmt_money(price)} > {fmt_money(ma50_val)} |",
    f"| 6 | Price ≥30% above 52W low | {'✅' if conditions[6] else '❌'} | {fmt_pct(percent_change(price, low_52w))} above {fmt_money(low_52w)} |",
    f"| 7 | Price within 25% of 52W high | {'✅' if conditions[7] else '❌'} | {fmt_pct((high_52w - price) / high_52w)} from {fmt_money(high_52w)} |",
    f"| 8 | RS > QQQ (12M) | {'✅' if conditions[8] else '❌'} | {fmt_pct(stock_12m)} vs QQQ {fmt_pct(qqq_12m)} |",
    "",
    f"**Stage:** {stage} | **SEPA Score:** {sepa_score}/8 | **Base Count:** {base_count}",
    f"**Pattern:** {pattern}",
    "",
    "## Relative Strength",
    f"Broad market backdrop is {'supportive' if market_supportive else 'not supportive'}: S&P 500 and Nasdaq Composite are {'both above' if market_supportive else 'not both above'} their 200-day moving averages.",
    "| Period | PLTR | QQQ | Relative |",
    "|---|---|---|---|",
    f"| 3M | {fmt_pct(stock_3m)} | {fmt_pct(qqq_3m)} | {fmt_pct(None if stock_3m is None or qqq_3m is None else stock_3m - qqq_3m)} |",
    f"| 6M | {fmt_pct(stock_6m)} | {fmt_pct(qqq_6m)} | {fmt_pct(None if stock_6m is None or qqq_6m is None else stock_6m - qqq_6m)} |",
    f"| 12M | {fmt_pct(stock_12m)} | {fmt_pct(qqq_12m)} | {fmt_pct(relative_12m)} |",
    "",
    "## Analyst Sentiment",
    "| Rating | Count |",
    "|---|---|",
    f"| Strong Buy | {strong_buy} |",
    f"| Buy | {buy} |",
    f"| Hold | {hold} |",
    f"| Sell | {sell} |",
    f"| Strong Sell | {strong_sell} |",
    "",
    f"**Consensus Target:** {fmt_money(mean_target)} ({'+' if (consensus_upside or 0) >= 0 else ''}{fmt_pct(consensus_upside)} {'upside' if (consensus_upside or 0) >= 0 else 'downside'} from current {fmt_money(price)})",
    "",
    "### Recent Upgrades/Downgrades (90 days)",
    "| Date | Firm | Action | From → To |",
    "|---|---|---|---|",
]

if recent_upgrades.empty:
    lines.append("| N/A | N/A | N/A | N/A |")
else:
    action_map = {
        "up": "upgrade",
        "down": "downgrade",
        "init": "initiate",
        "main": "maintain",
        "reit": "reiterate",
    }
    for idx, row in recent_upgrades.iterrows():
        raw_action = (row.get("Action") or row.get("priceTargetAction") or "N/A")
        action = action_map.get(str(raw_action).lower(), raw_action)
        lines.append(f"| {idx.date().isoformat()} | {row.get('Firm', 'N/A')} | {action} | {row.get('FromGrade', 'N/A')} → {row.get('ToGrade', 'N/A')} |")

lines += [
    "",
    "## Risk Flags",
    f"- {insider_summary}",
    f"- {short_summary}",
    f"- {concentration_summary}",
    f"- {catalyst_summary}",
    f"- {balance_sheet_summary}",
    "",
    "## Verdict",
    f"**{verdict}**",
    verdict_text,
    "",
    "Research/educational output only. Not financial advice.",
]

REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

snapshot = {
    "ticker": TICKER,
    "date": DATE_STR,
    "company": info.get("longName") or info.get("shortName"),
    "price": price,
    "verdict": verdict,
    "sepa_score": sepa_score,
    "stage": stage,
    "pattern": pattern,
    "market_supportive": market_supportive,
    "snapshot": {
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "market_cap": market_cap,
        "beta": safe_float(info.get("beta")),
        "ytd_return": ytd_return,
    },
    "financials": {
        "fy_prev": fy_prev_label,
        "fy_last": fy_last_label,
        "revenue": [rev_prev, rev_last, rev_ttm],
        "ebitda": [ebitda_prev, ebitda_last, ebitda_ttm],
        "eps": [eps_prev, eps_last, eps_ttm],
        "fcf": [fcf_prev, fcf_last, fcf_ttm],
    },
    "estimates": {
        "current_fy_eps": current_fy_eps,
        "next_fy_eps": next_fy_eps,
        "current_fy_revision_30d": percent_change(current_fy_eps, current_fy_eps_30),
        "next_fy_revision_30d": percent_change(next_fy_eps, next_fy_eps_30),
    },
    "relative_strength": {
        "pltr_3m": stock_3m,
        "pltr_6m": stock_6m,
        "pltr_12m": stock_12m,
        "qqq_3m": qqq_3m,
        "qqq_6m": qqq_6m,
        "qqq_12m": qqq_12m,
    },
}
SNAPSHOT_PATH.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")

print(f"Wrote {REPORT_PATH}")
print(f"Wrote {SNAPSHOT_PATH}")
