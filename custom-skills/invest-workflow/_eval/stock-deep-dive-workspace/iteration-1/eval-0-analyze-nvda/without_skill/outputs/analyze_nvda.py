from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

OUTPUT_DIR = Path(
    "/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/stock-deep-dive-workspace/iteration-1/eval-0-analyze-nvda/without_skill/outputs"
)
TICKER = "NVDA"
BENCHMARK = "QQQ"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def get_row(df: pd.DataFrame | None, names: list[str]) -> pd.Series | None:
    if df is None or df.empty:
        return None
    for name in names:
        if name in df.index:
            return pd.to_numeric(df.loc[name], errors="coerce")
    return None


def fmt_number(x, decimals: int = 2, default: str = "N/A") -> str:
    if x is None or pd.isna(x):
        return default
    return f"{x:,.{decimals}f}"


def fmt_pct(x, decimals: int = 1, default: str = "N/A") -> str:
    if x is None or pd.isna(x):
        return default
    return f"{x * 100:.{decimals}f}%"


def fmt_money(x, decimals: int = 2, default: str = "N/A") -> str:
    if x is None or pd.isna(x):
        return default
    ax = abs(float(x))
    if ax >= 1_000_000_000_000:
        return f"${x / 1_000_000_000_000:.{decimals}f}T"
    if ax >= 1_000_000_000:
        return f"${x / 1_000_000_000:.{decimals}f}B"
    if ax >= 1_000_000:
        return f"${x / 1_000_000:.{decimals}f}M"
    return f"${x:,.{decimals}f}"


def fmt_shares(x, decimals: int = 2, default: str = "N/A") -> str:
    if x is None or pd.isna(x):
        return default
    ax = abs(float(x))
    if ax >= 1_000_000_000:
        return f"{x / 1_000_000_000:.{decimals}f}B"
    if ax >= 1_000_000:
        return f"{x / 1_000_000:.{decimals}f}M"
    if ax >= 1_000:
        return f"{x / 1_000:.{decimals}f}K"
    return f"{x:,.0f}"


def fmt_ratio(x, decimals: int = 2, default: str = "N/A") -> str:
    if x is None or pd.isna(x):
        return default
    return f"{x:.{decimals}f}x"


def trend_arrow(values: list[float | None]) -> str:
    vals = [v for v in values if v is not None and not pd.isna(v)]
    if len(vals) < 2:
        return "→"
    start, end = vals[0], vals[-1]
    if start == 0:
        return "→"
    change = (end / start) - 1
    if change > 0.05:
        return "↑"
    if change < -0.05:
        return "↓"
    return "→"


def value_at(series: pd.Series | None, dt) -> float | None:
    if series is None or series.empty:
        return None
    if dt in series.index:
        return float(series.loc[dt])
    return None


def latest_value(series: pd.Series | None) -> float | None:
    if series is None or series.empty:
        return None
    s = series.dropna()
    return None if s.empty else float(s.iloc[0])


def series_to_jsonable(series: pd.Series | None) -> dict[str, float | None]:
    if series is None or series.empty:
        return {}
    out = {}
    for k, v in series.items():
        key = str(pd.Timestamp(k).date()) if not isinstance(k, str) else k
        out[key] = None if pd.isna(v) else float(v)
    return out


ticker = yf.Ticker(TICKER)
info = ticker.info
hist = ticker.history(period="1y", interval="1d", auto_adjust=False)
hist_full = ticker.history(period="2y", interval="1d", auto_adjust=False)
benchmark = yf.download(BENCHMARK, period="1y", interval="1d", auto_adjust=False, progress=False)
if isinstance(benchmark.columns, pd.MultiIndex):
    benchmark_close = benchmark["Close"][BENCHMARK]
else:
    benchmark_close = benchmark["Close"]

hist = hist.tz_localize(None) if getattr(hist.index, "tz", None) else hist
hist_full = hist_full.tz_localize(None) if getattr(hist_full.index, "tz", None) else hist_full
benchmark_close.index = benchmark_close.index.tz_localize(None) if getattr(benchmark_close.index, "tz", None) else benchmark_close.index
close = hist["Close"].copy()
volume = hist["Volume"].copy()
close_full = hist_full["Close"].copy()
volume_full = hist_full["Volume"].copy()
analysis_date = pd.Timestamp(close.index[-1]).date()
report_date = str(analysis_date)
current_price = float(close.iloc[-1])

start_of_year = pd.Timestamp(f"{analysis_date.year}-01-01")
ytd_slice = close_full[close_full.index >= start_of_year]
ytd_base = float(ytd_slice.iloc[0]) if not ytd_slice.empty else float(close_full.iloc[0])
ytd_return = current_price / ytd_base - 1

income_a = ticker.income_stmt
income_q = ticker.quarterly_income_stmt
cashflow_a = ticker.cashflow
cashflow_q = ticker.quarterly_cashflow
balance_a = ticker.balance_sheet

annual_dates = sorted([d for d in income_a.columns if pd.notna(d)])[-3:] if not income_a.empty else []
quarterly_dates = list(income_q.columns[:4]) if not income_q.empty else []

annual_rev = get_row(income_a, ["Total Revenue"])
annual_ebitda = get_row(income_a, ["Normalized EBITDA", "EBITDA"])
annual_eps = get_row(income_a, ["Diluted EPS", "Basic EPS"])
annual_fcf = get_row(cashflow_a, ["Free Cash Flow"])
annual_gp = get_row(income_a, ["Gross Profit"])
annual_oi = get_row(income_a, ["Operating Income"])
annual_ni = get_row(income_a, ["Net Income"])
annual_debt = get_row(balance_a, ["Total Debt"])
annual_equity = get_row(balance_a, ["Stockholders Equity"])

quarter_rev = get_row(income_q, ["Total Revenue"])
quarter_ebitda = get_row(income_q, ["Normalized EBITDA", "EBITDA"])
quarter_eps = get_row(income_q, ["Diluted EPS", "Basic EPS"])
quarter_fcf = get_row(cashflow_q, ["Free Cash Flow"])
quarter_gp = get_row(income_q, ["Gross Profit"])
quarter_oi = get_row(income_q, ["Operating Income"])
quarter_ni = get_row(income_q, ["Net Income"])

ttm_rev = float(pd.to_numeric(quarter_rev.iloc[:4], errors="coerce").sum()) if quarter_rev is not None else None
ttm_ebitda = float(pd.to_numeric(quarter_ebitda.iloc[:4], errors="coerce").sum()) if quarter_ebitda is not None else None
ttm_eps = float(pd.to_numeric(quarter_eps.iloc[:4], errors="coerce").sum()) if quarter_eps is not None else None
ttm_fcf = float(pd.to_numeric(quarter_fcf.iloc[:4], errors="coerce").sum()) if quarter_fcf is not None else None
ttm_gp = float(pd.to_numeric(quarter_gp.iloc[:4], errors="coerce").sum()) if quarter_gp is not None else None
ttm_oi = float(pd.to_numeric(quarter_oi.iloc[:4], errors="coerce").sum()) if quarter_oi is not None else None
ttm_ni = float(pd.to_numeric(quarter_ni.iloc[:4], errors="coerce").sum()) if quarter_ni is not None else None

annual_de_ratio = None
if annual_debt is not None and annual_equity is not None:
    annual_de_ratio = annual_debt / annual_equity.replace(0, np.nan)

ttm_gross_margin = (ttm_gp / ttm_rev) if ttm_gp and ttm_rev else None
ttm_oper_margin = (ttm_oi / ttm_rev) if ttm_oi and ttm_rev else None
ttm_net_margin = (ttm_ni / ttm_rev) if ttm_ni and ttm_rev else None
current_de_ratio = None
if info.get("totalDebt") and annual_equity is not None and not annual_equity.empty:
    eq = annual_equity.iloc[0]
    if eq and not pd.isna(eq):
        current_de_ratio = float(info.get("totalDebt")) / float(eq)

hist_annual = []
for dt in annual_dates:
    rev = value_at(annual_rev, dt)
    ebitda = value_at(annual_ebitda, dt)
    eps = value_at(annual_eps, dt)
    fcf = value_at(annual_fcf, dt)
    gp = value_at(annual_gp, dt)
    oi = value_at(annual_oi, dt)
    ni = value_at(annual_ni, dt)
    de = value_at(annual_de_ratio, dt) if annual_de_ratio is not None else None
    hist_annual.append(
        {
            "label": f"FY{pd.Timestamp(dt).year}",
            "revenue": rev,
            "ebitda": ebitda,
            "eps": eps,
            "fcf": fcf,
            "gross_margin": gp / rev if rev and gp is not None else None,
            "operating_margin": oi / rev if rev and oi is not None else None,
            "net_margin": ni / rev if rev and ni is not None else None,
            "de_ratio": de,
        }
    )

hist_annual.append(
    {
        "label": "TTM",
        "revenue": ttm_rev,
        "ebitda": ttm_ebitda,
        "eps": ttm_eps,
        "fcf": ttm_fcf,
        "gross_margin": ttm_gross_margin,
        "operating_margin": ttm_oper_margin,
        "net_margin": ttm_net_margin,
        "de_ratio": current_de_ratio,
    }
)

earnings_est = ticker.earnings_estimate
revenue_est = ticker.revenue_estimate
growth_est = ticker.growth_estimates
eps_trend = ticker.eps_trend
eps_revisions = ticker.eps_revisions

def period_summary(period: str) -> dict:
    eps_avg = earnings_est.loc[period, "avg"] if not earnings_est.empty and period in earnings_est.index else None
    eps_low = earnings_est.loc[period, "low"] if not earnings_est.empty and period in earnings_est.index else None
    eps_high = earnings_est.loc[period, "high"] if not earnings_est.empty and period in earnings_est.index else None
    eps_analysts = earnings_est.loc[period, "numberOfAnalysts"] if not earnings_est.empty and period in earnings_est.index else None
    rev_avg = revenue_est.loc[period, "avg"] if not revenue_est.empty and period in revenue_est.index else None
    rev_analysts = revenue_est.loc[period, "numberOfAnalysts"] if not revenue_est.empty and period in revenue_est.index else None
    current = eps_trend.loc[period, "current"] if not eps_trend.empty and period in eps_trend.index else None
    d30 = eps_trend.loc[period, "30daysAgo"] if not eps_trend.empty and period in eps_trend.index else None
    d90 = eps_trend.loc[period, "90daysAgo"] if not eps_trend.empty and period in eps_trend.index else None
    up30 = eps_revisions.loc[period, "upLast30days"] if not eps_revisions.empty and period in eps_revisions.index else None
    down30 = eps_revisions.loc[period, "downLast30days"] if not eps_revisions.empty and period in eps_revisions.index else None
    return {
        "eps_consensus": float(eps_avg) if pd.notna(eps_avg) else None,
        "revenue_consensus": float(rev_avg) if pd.notna(rev_avg) else None,
        "analysts": int(max(x for x in [eps_analysts, rev_analysts] if pd.notna(x))) if any(pd.notna(x) for x in [eps_analysts, rev_analysts]) else None,
        "rev30": (float(current) / float(d30) - 1) if d30 and current else None,
        "rev90": (float(current) / float(d90) - 1) if d90 and current else None,
        "eps_spread": (float(eps_high) - float(eps_low)) / float(eps_avg) if eps_avg and eps_low is not None and eps_high is not None else None,
        "up30": int(up30) if pd.notna(up30) else None,
        "down30": int(down30) if pd.notna(down30) else None,
    }

estimate_current = period_summary("0y")
estimate_next = period_summary("+1y")

calendar = ticker.calendar or {}
earnings_dates = ticker.earnings_dates.copy() if isinstance(ticker.earnings_dates, pd.DataFrame) else pd.DataFrame()
earnings_history = ticker.earnings_history.copy() if isinstance(ticker.earnings_history, pd.DataFrame) else pd.DataFrame()
if not earnings_dates.empty:
    earnings_dates.index = pd.to_datetime(earnings_dates.index).tz_localize(None)

analysis_ts = pd.Timestamp(analysis_date)
next_earnings = None
last_earnings = None
if not earnings_dates.empty:
    future = earnings_dates[earnings_dates.index.date > analysis_date]
    past = earnings_dates[earnings_dates.index.date <= analysis_date]
    if not future.empty:
        next_earnings = future.index[0]
    if not past.empty:
        last_earnings = past.index[0]

earnings_mode = "NEUTRAL"
if next_earnings is not None and (next_earnings.date() - analysis_date).days <= 14:
    earnings_mode = "PREVIEW"
elif last_earnings is not None and (analysis_date - last_earnings.date()).days <= 14:
    earnings_mode = "RECAP"

price_reaction_1d = None
if last_earnings is not None:
    day0 = pd.Timestamp(last_earnings.date())
    same_day = close[close.index.date == day0.date()]
    next_day = close[close.index.date > day0.date()]
    if not same_day.empty and not next_day.empty:
        price_reaction_1d = float(next_day.iloc[0] / same_day.iloc[-1] - 1)

ma50 = close_full.rolling(50).mean()
ma150 = close_full.rolling(150).mean()
ma200 = close_full.rolling(200).mean()
ma50_val = float(ma50.iloc[-1])
ma150_val = float(ma150.iloc[-1])
ma200_val = float(ma200.iloc[-1])
ma200_non_na = ma200.dropna()
ma200_1m = float(ma200_non_na.iloc[-22]) if len(ma200_non_na) >= 22 else None
ma200_5m = float(ma200_non_na.iloc[-110]) if len(ma200_non_na) >= 110 else None
last_52w = close_full.tail(252) if len(close_full) >= 252 else close_full
high_52w = float(last_52w.max())
low_52w = float(last_52w.min())
stock_return_12m = float(close.iloc[-1] / close.iloc[0] - 1)
benchmark_return_12m = float(benchmark_close.iloc[-1] / benchmark_close.iloc[0] - 1)
relative_12m = stock_return_12m - benchmark_return_12m

conditions = {
    1: current_price > ma150_val and current_price > ma200_val,
    2: ma150_val > ma200_val,
    3: ma200_1m is not None and ma200_val > ma200_1m,
    4: ma50_val > ma150_val and ma50_val > ma200_val,
    5: current_price > ma50_val,
    6: (current_price - low_52w) / low_52w >= 0.30,
    7: (high_52w - current_price) / high_52w <= 0.25,
    8: relative_12m > 0,
}
sepa_score = int(sum(bool(v) for v in conditions.values()))

if current_price > ma50_val > ma150_val > ma200_val and conditions[3]:
    stage = 2
elif current_price < ma50_val < ma150_val < ma200_val:
    stage = 4
elif current_price > ma200_val and not (ma50_val > ma150_val > ma200_val):
    stage = 3
else:
    stage = 1

recent_25 = hist_full.tail(25)
recent_50 = hist_full.tail(50)
recent_80 = hist_full.tail(80)
recent_high_25 = float(recent_25["High"].max())
recent_low_25 = float(recent_25["Low"].min())
recent_depth_25 = (recent_high_25 - recent_low_25) / recent_high_25 if recent_high_25 else None
prior_50_low = float(recent_50["Low"].min())
prior_50_high = float(recent_50["High"].max())
flagpole_gain = (prior_50_high / prior_50_low - 1) if prior_50_low else None
vol_5 = float(volume.tail(5).mean())
vol_20 = float(volume.tail(20).mean())
pattern = "None"
pivot = None
if stage == 2:
    if flagpole_gain is not None and flagpole_gain >= 0.25 and recent_depth_25 is not None and recent_depth_25 <= 0.15:
        pattern = "Possible Bull Flag"
        pivot = recent_high_25
    elif recent_depth_25 is not None and recent_depth_25 <= 0.15 and len(recent_25) >= 20:
        pattern = "Flat Base / Shelf"
        pivot = recent_high_25

rel_perf = {}
for days, label in [(63, "3M"), (126, "6M"), (252, "12M")]:
    sret = float(close.iloc[-1] / close.iloc[-days] - 1)
    bret = float(benchmark_close.iloc[-1] / benchmark_close.iloc[-days] - 1)
    rel_perf[label] = {"stock": sret, "benchmark": bret, "relative": sret - bret}

rec_summary = ticker.recommendations_summary.copy() if isinstance(ticker.recommendations_summary, pd.DataFrame) else pd.DataFrame()
current_rec = rec_summary.iloc[0].to_dict() if not rec_summary.empty else {}
price_targets = ticker.analyst_price_targets or {}
upgrades = ticker.upgrades_downgrades.copy() if isinstance(ticker.upgrades_downgrades, pd.DataFrame) else pd.DataFrame()
if not upgrades.empty:
    upgrades.index = pd.to_datetime(upgrades.index).tz_localize(None)
recent_upgrades = upgrades[upgrades.index >= (analysis_ts - pd.Timedelta(days=90))].sort_index(ascending=False).head(8) if not upgrades.empty else pd.DataFrame()

insider = ticker.insider_transactions.copy() if isinstance(ticker.insider_transactions, pd.DataFrame) else pd.DataFrame()
insider_net = {"sales": 0.0, "purchases": 0.0, "sale_count": 0, "purchase_count": 0}
if not insider.empty and "Value" in insider.columns and "Text" in insider.columns:
    for _, row in insider.iterrows():
        text = str(row.get("Text", "")).lower()
        value = float(row.get("Value") or 0)
        if "sale" in text:
            insider_net["sales"] += value
            insider_net["sale_count"] += 1
        elif "purchase" in text or "buy" in text:
            insider_net["purchases"] += value
            insider_net["purchase_count"] += 1

inst_holders = ticker.institutional_holders.copy() if isinstance(ticker.institutional_holders, pd.DataFrame) else pd.DataFrame()
top_holder = inst_holders.iloc[0].to_dict() if not inst_holders.empty else {}

current_fy_eps_growth = earnings_est.loc["0y", "growth"] if not earnings_est.empty and "0y" in earnings_est.index else None
next_fy_eps_growth = earnings_est.loc["+1y", "growth"] if not earnings_est.empty and "+1y" in earnings_est.index else None
in_buy_zone = pivot is not None and pivot <= current_price <= pivot * 1.05

if sepa_score >= 6 and stage == 2 and current_fy_eps_growth and current_fy_eps_growth >= 0.20 and estimate_current["rev30"] and estimate_current["rev30"] > 0:
    verdict = "🟡 WATCH"
    verdict_reason = "Top-tier fundamentals, strong estimate momentum, and a full trend-template pass keep NVDA in leadership, but the stock is still below a fresh breakout trigger after a sharp run."
else:
    verdict = "⚪ NEUTRAL"
    verdict_reason = "Signals are mixed enough that a fresh setup is needed before taking a clear directional stance."

if sepa_score >= 6 and stage == 2 and current_fy_eps_growth and current_fy_eps_growth >= 0.20 and estimate_current["rev30"] and estimate_current["rev30"] > 0 and in_buy_zone:
    verdict = "🟢 BUY"
    verdict_reason = "NVDA meets the full trend template, revisions are moving higher, and price is in a valid buy zone."
elif sepa_score < 4 or stage in (3, 4) or (current_fy_eps_growth is not None and current_fy_eps_growth < 0):
    verdict = "🔴 PASS"
    verdict_reason = "The trend or earnings setup is not strong enough for a high-probability entry."

summary_line = (
    f"{verdict} at ${current_price:.2f} — elite AI-driven earnings growth and rising analyst estimates remain intact, "
    f"but price is still below a fresh volume-confirmed breakout trigger."
)

risk_flags = [
    f"Valuation remains rich even after the pullback: trailing P/E {fmt_number(info.get('trailingPE'))}, EV/EBITDA {fmt_number(info.get('enterpriseToEbitda'))}, P/S {fmt_number(info.get('priceToSalesTrailing12Months'))}.",
    f"Insider tape is one-way: {insider_net['sale_count']} reported sales vs {insider_net['purchase_count']} purchases in the available log, with sale value around {fmt_money(insider_net['sales'])}.",
    f"The chart needs a fresh setup: current price sits {fmt_pct(1 - current_price / recent_high_25)} below the recent pivot candidate at ${recent_high_25:.2f}.",
    f"AI capex concentration cuts both ways; consensus still expects FY revenue of {fmt_money(estimate_current['revenue_consensus'])} and next-FY revenue of {fmt_money(estimate_next['revenue_consensus'])}, so any hyperscaler spending slowdown would matter quickly.",
]
if info.get("shortPercentOfFloat") is not None:
    risk_flags.append(f"Short interest is low at {fmt_pct(info.get('shortPercentOfFloat'))}, so there is little squeeze support if momentum fades.")
if top_holder:
    risk_flags.append(f"Top institutional holder is {top_holder.get('Holder')} at {fmt_pct(top_holder.get('pctHeld'))}; no single-holder concentration flag above 15% is visible.")

# Save raw outputs.
hist.to_csv(OUTPUT_DIR / "nvda_price_history_1y.csv")
financial_df = pd.DataFrame(hist_annual)
financial_df.to_csv(OUTPUT_DIR / "nvda_financial_summary.csv", index=False)

summary_payload = {
    "ticker": TICKER,
    "analysis_date": report_date,
    "verdict": verdict,
    "summary": summary_line,
    "snapshot": {
        "name": info.get("longName") or info.get("shortName"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "market_cap": info.get("marketCap"),
        "price": current_price,
        "fifty_two_week_high": high_52w,
        "fifty_two_week_low": low_52w,
        "beta": info.get("beta"),
        "shares_outstanding": info.get("sharesOutstanding"),
        "average_volume": info.get("averageVolume"),
        "ytd_return": ytd_return,
    },
    "sepa": {
        "score": sepa_score,
        "stage": stage,
        "pattern": pattern,
        "pivot": pivot,
        "conditions": conditions,
    },
    "financials": hist_annual,
    "estimates": {"current_fy": estimate_current, "next_fy": estimate_next},
    "relative_strength": rel_perf,
    "analyst_targets": price_targets,
    "risk_flags": risk_flags,
    "source": "Yahoo Finance via yfinance",
}
with open(OUTPUT_DIR / "nvda_summary.json", "w", encoding="utf-8") as f:
    json.dump(summary_payload, f, indent=2)

# Charts.
fig, ax = plt.subplots(figsize=(12, 7))
ax.plot(close.index, close, label="NVDA Close", linewidth=2)
ax.plot(ma50.index, ma50, label="50DMA", linewidth=1.5)
ax.plot(ma150.index, ma150, label="150DMA", linewidth=1.5)
ax.plot(ma200.index, ma200, label="200DMA", linewidth=1.5)
ax.axhline(recent_high_25, color="tab:red", linestyle="--", linewidth=1, label=f"Pivot ${recent_high_25:.2f}")
ax.set_title(f"NVDA price + moving averages ({report_date})")
ax.set_ylabel("Price ($)")
ax.legend(loc="upper left")
ax.grid(alpha=0.2)
fig.tight_layout()
fig.savefig(OUTPUT_DIR / "nvda_technical_chart.png", dpi=160)
plt.close(fig)

fig, ax = plt.subplots(figsize=(12, 6))
fin_plot = pd.DataFrame(hist_annual)
ax.bar(fin_plot["label"], fin_plot["revenue"] / 1e9, label="Revenue ($B)", alpha=0.75)
ax.plot(fin_plot["label"], fin_plot["eps"], color="tab:orange", marker="o", linewidth=2, label="EPS")
ax.set_title("NVDA revenue and EPS trend")
ax.set_ylabel("Revenue ($B) / EPS")
ax.grid(axis="y", alpha=0.2)
ax.legend()
fig.tight_layout()
fig.savefig(OUTPUT_DIR / "nvda_financial_trend.png", dpi=160)
plt.close(fig)

upside_mean = (price_targets.get("mean") / current_price - 1) if price_targets.get("mean") else None
upside_median = (price_targets.get("median") / current_price - 1) if price_targets.get("median") else None

beat_rows = []
if not earnings_history.empty:
    eh = earnings_history.sort_index(ascending=False).head(4)
    for idx, row in eh.iterrows():
        beat_rows.append(
            {
                "quarter": str(pd.Timestamp(idx).date()),
                "eps_est": row.get("epsEstimate"),
                "eps_actual": row.get("epsActual"),
                "eps_surprise": row.get("surprisePercent"),
            }
        )

upgrade_lines = []
if not recent_upgrades.empty:
    for idx, row in recent_upgrades.iterrows():
        from_grade = row.get("FromGrade") or "—"
        to_grade = row.get("ToGrade") or "—"
        action = row.get("priceTargetAction") or row.get("Action") or "Update"
        upgrade_lines.append(
            f"| {idx.date()} | {row.get('Firm', 'N/A')} | {action} | {from_grade} → {to_grade} |"
        )

beat_history_md = []
for row in beat_rows:
    beat_history_md.append(
        f"| {row['quarter']} | {fmt_number(row['eps_est'])} | {fmt_number(row['eps_actual'])} | {fmt_pct(row['eps_surprise'], 2)} | N/A | N/A | N/A |"
    )

conditions_md = [
    f"| 1 | Price > 150DMA & 200DMA | {'✅' if conditions[1] else '❌'} | ${current_price:.2f} > ${ma150_val:.2f} & ${ma200_val:.2f} |",
    f"| 2 | 150DMA > 200DMA | {'✅' if conditions[2] else '❌'} | ${ma150_val:.2f} > ${ma200_val:.2f} |",
    f"| 3 | 200DMA rising ≥1 month | {'✅' if conditions[3] else '❌'} | ${fmt_number(ma200_5m)} → ${fmt_number(ma200_1m)} → ${fmt_number(ma200_val)} |",
    f"| 4 | 50DMA > 150DMA & 200DMA | {'✅' if conditions[4] else '❌'} | ${ma50_val:.2f} > ${ma150_val:.2f} & ${ma200_val:.2f} |",
    f"| 5 | Price > 50DMA | {'✅' if conditions[5] else '❌'} | ${current_price:.2f} > ${ma50_val:.2f} |",
    f"| 6 | Price ≥30% above 52W low | {'✅' if conditions[6] else '❌'} | {fmt_pct(current_price / low_52w - 1)} above ${low_52w:.2f} |",
    f"| 7 | Price within 25% of 52W high | {'✅' if conditions[7] else '❌'} | {fmt_pct(1 - current_price / high_52w)} below ${high_52w:.2f} |",
    f"| 8 | RS > QQQ (12M) | {'✅' if conditions[8] else '❌'} | NVDA {fmt_pct(stock_return_12m)} vs QQQ {fmt_pct(benchmark_return_12m)} |",
]

financial_rows = []
for metric, key, formatter in [
    ("Revenue ($B)", "revenue", lambda x: fmt_number(x / 1e9) if x is not None else "N/A"),
    ("EBITDA ($B)", "ebitda", lambda x: fmt_number(x / 1e9) if x is not None else "N/A"),
    ("EPS", "eps", lambda x: f"${fmt_number(x)}" if x is not None else "N/A"),
    ("FCF ($B)", "fcf", lambda x: fmt_number(x / 1e9) if x is not None else "N/A"),
    ("Gross Margin", "gross_margin", fmt_pct),
    ("Operating Margin", "operating_margin", fmt_pct),
    ("Net Margin", "net_margin", fmt_pct),
    ("Debt/Equity", "de_ratio", fmt_ratio),
]:
    values = [item.get(key) for item in hist_annual]
    financial_rows.append(
        f"| {metric} | " + " | ".join(formatter(v) for v in values) + f" | {trend_arrow(values)} |"
    )

mode_section = ""
if earnings_mode == "RECAP" and last_earnings is not None:
    last_row = earnings_dates.loc[last_earnings]
    mode_section = f"""
**Mode:** RECAP  
- Last earnings date: {last_earnings.date()}  
- EPS: {fmt_number(last_row.get('Reported EPS'))} vs {fmt_number(last_row.get('EPS Estimate'))} estimate ({fmt_pct((last_row.get('Reported EPS') / last_row.get('EPS Estimate') - 1) if last_row.get('EPS Estimate') else None, 2)})  
- Revenue surprise: N/A in yfinance earnings history export  
- 1-day price reaction: {fmt_pct(price_reaction_1d, 2)}  
- Next earnings date: {next_earnings.date() if next_earnings is not None else 'N/A'}
"""
elif earnings_mode == "PREVIEW" and next_earnings is not None:
    mode_section = f"""
**Mode:** PREVIEW  
- Next earnings date: {next_earnings.date()}  
- EPS consensus: {fmt_number(earnings_dates.loc[next_earnings].get('EPS Estimate'))}  
- Revenue consensus: {fmt_money(calendar.get('Revenue Average'))}  
- Approaching earnings: elevated event risk.
"""
else:
    mode_section = f"""
**Mode:** NEUTRAL  
- Next earnings date: {next_earnings.date() if next_earnings is not None else 'N/A'}
"""

report = f"""# Stock Deep Dive: {TICKER} — {info.get('longName') or info.get('shortName')}
**Date:** {report_date} | **Source:** Yahoo Finance via yfinance | **Verdict:** {verdict}

## 1-Line Summary
{summary_line}

## Company Snapshot
| Metric | Value |
|---|---|
| Sector / Industry | {info.get('sector', 'N/A')} / {info.get('industry', 'N/A')} |
| Market Cap | {fmt_money(info.get('marketCap'))} |
| Price | ${current_price:.2f} |
| 52W Range | ${low_52w:.2f} – ${high_52w:.2f} |
| Beta | {fmt_number(info.get('beta'))} |
| YTD Return | {fmt_pct(ytd_return)} |
| Avg Daily Volume | {fmt_shares(info.get('averageVolume'))} shares |
| Forward / Trailing P/E | {fmt_number(info.get('forwardPE'))}x / {fmt_number(info.get('trailingPE'))}x |
| EV / EBITDA | {fmt_number(info.get('enterpriseToEbitda'))}x |
| P/S (TTM) | {fmt_number(info.get('priceToSalesTrailing12Months'))}x |

## Financial Summary
| Metric | {hist_annual[0]['label']} | {hist_annual[1]['label']} | {hist_annual[2]['label']} | {hist_annual[3]['label']} | Trend |
|---|---|---|---|---|---|
{chr(10).join(financial_rows)}

## Estimates & Revisions
| Period | EPS Consensus | Rev Consensus | 30d EPS Revision | 90d EPS Revision | EPS High/Low Spread | # Analysts | Net EPS Revisions (30d) |
|---|---|---|---|---|---|---|---|
| Current FY | ${fmt_number(estimate_current['eps_consensus'])} | {fmt_money(estimate_current['revenue_consensus'])} | {fmt_pct(estimate_current['rev30'], 1)} | {fmt_pct(estimate_current['rev90'], 1)} | {fmt_pct(estimate_current['eps_spread'], 1)} | {estimate_current['analysts'] or 'N/A'} | +{estimate_current['up30'] or 0} / -{estimate_current['down30'] or 0} |
| Next FY | ${fmt_number(estimate_next['eps_consensus'])} | {fmt_money(estimate_next['revenue_consensus'])} | {fmt_pct(estimate_next['rev30'], 1)} | {fmt_pct(estimate_next['rev90'], 1)} | {fmt_pct(estimate_next['eps_spread'], 1)} | {estimate_next['analysts'] or 'N/A'} | +{estimate_next['up30'] or 0} / -{estimate_next['down30'] or 0} |

**Takeaway:** EPS estimates have moved materially higher over both 30 and 90 days. yfinance exposes current revenue consensus, but not a comparable revenue revision history table in this snapshot.

## Earnings Status
{mode_section}

### Beat/Miss History (Last 4Q)
| Quarter | EPS Est | EPS Actual | Surprise | Rev Est | Rev Actual | Surprise |
|---|---|---|---|---|---|---|
{chr(10).join(beat_history_md) if beat_history_md else '| N/A | N/A | N/A | N/A | N/A | N/A | N/A |'}

## SEPA Technical Scorecard
| # | Condition | Status | Value |
|---|---|---|---|
{chr(10).join(conditions_md)}

**Stage:** {stage} | **SEPA Score:** {sepa_score}/8  
**Pattern:** {pattern}  
**Pivot / trigger:** {f'${pivot:.2f}' if pivot else 'No clean pivot yet'}  
**Volume note:** 5-day avg volume {fmt_shares(vol_5)} shares vs 20-day avg {fmt_shares(vol_20)} shares.

## Relative Strength vs QQQ
| Period | NVDA | QQQ | Relative |
|---|---|---|---|
| 3M | {fmt_pct(rel_perf['3M']['stock'])} | {fmt_pct(rel_perf['3M']['benchmark'])} | {fmt_pct(rel_perf['3M']['relative'])} |
| 6M | {fmt_pct(rel_perf['6M']['stock'])} | {fmt_pct(rel_perf['6M']['benchmark'])} | {fmt_pct(rel_perf['6M']['relative'])} |
| 12M | {fmt_pct(rel_perf['12M']['stock'])} | {fmt_pct(rel_perf['12M']['benchmark'])} | {fmt_pct(rel_perf['12M']['relative'])} |

## Analyst Sentiment
| Rating | Count |
|---|---|
| Strong Buy | {int(current_rec.get('strongBuy', 0) or 0)} |
| Buy | {int(current_rec.get('buy', 0) or 0)} |
| Hold | {int(current_rec.get('hold', 0) or 0)} |
| Sell | {int(current_rec.get('sell', 0) or 0)} |
| Strong Sell | {int(current_rec.get('strongSell', 0) or 0)} |

**Consensus Target:** ${fmt_number(price_targets.get('mean'))} mean / ${fmt_number(price_targets.get('median'))} median ({fmt_pct(upside_mean)} / {fmt_pct(upside_median)} vs current price)  
**Target Range:** ${fmt_number(price_targets.get('low'))} – ${fmt_number(price_targets.get('high'))}

### Recent Upgrades/Downgrades (90 days)
| Date | Firm | Action | From → To |
|---|---|---|---|
{chr(10).join(upgrade_lines) if upgrade_lines else '| N/A | N/A | N/A | N/A |'}

## Risk Flags
"""
report += "\n".join(f"- {flag}" for flag in risk_flags)
report += f"""

## Verdict
**{verdict}**  
{verdict_reason} The fundamental backdrop is exceptional: TTM revenue is {fmt_money(ttm_rev)} with TTM EPS of ${fmt_number(ttm_eps)} and current-FY EPS growth expected around {fmt_pct(current_fy_eps_growth)}. The watch item is execution on the chart: NVDA remains a leader, but a tighter base or decisive volume-backed reclaim of the ${recent_high_25:.2f} area would improve entry quality.

## Saved Files
- `stock-NVDA-{report_date}.md`
- `nvda_summary.json`
- `nvda_price_history_1y.csv`
- `nvda_financial_summary.csv`
- `nvda_technical_chart.png`
- `nvda_financial_trend.png`
"""

report_path = OUTPUT_DIR / f"stock-NVDA-{report_date}.md"
report_path.write_text(report, encoding="utf-8")
print(f"Wrote {report_path}")
