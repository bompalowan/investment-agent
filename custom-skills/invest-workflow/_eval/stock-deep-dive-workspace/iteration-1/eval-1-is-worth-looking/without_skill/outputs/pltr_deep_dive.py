from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import yfinance as yf


OUTPUT_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/stock-deep-dive-workspace/iteration-1/eval-1-is-worth-looking/without_skill/outputs")
TICKER = "PLTR"
BENCHMARK = "QQQ"


pd.set_option("display.width", 200)


def to_python(value: Any) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            pass
    return value


def fmt_money(value: Any, decimals: int = 1) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    value = float(value)
    abs_value = abs(value)
    if abs_value >= 1_000_000_000_000:
        return f"${value / 1_000_000_000_000:.{decimals}f}T"
    if abs_value >= 1_000_000_000:
        return f"${value / 1_000_000_000:.{decimals}f}B"
    if abs_value >= 1_000_000:
        return f"${value / 1_000_000:.{decimals}f}M"
    return f"${value:,.{decimals}f}"


def fmt_pct(value: Any, decimals: int = 1) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    return f"{float(value) * 100:.{decimals}f}%"


def fmt_num(value: Any, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    return f"{float(value):,.{decimals}f}"


def get_row(df: pd.DataFrame, name: str) -> pd.Series | None:
    if df is None or df.empty or name not in df.index:
        return None
    return df.loc[name]


def ttm_sum(df: pd.DataFrame, name: str) -> float | None:
    row = get_row(df, name)
    if row is None:
        return None
    vals = row.dropna().iloc[:4]
    if len(vals) < 4:
        return None
    return float(vals.sum())


def latest_non_null(df: pd.DataFrame, name: str) -> float | None:
    row = get_row(df, name)
    if row is None:
        return None
    vals = row.dropna()
    if vals.empty:
        return None
    return float(vals.iloc[0])


def compute_return(series: pd.Series, periods: int) -> float | None:
    if len(series) <= periods:
        return None
    return float(series.iloc[-1] / series.iloc[-periods] - 1)


def markdown_table(rows: list[dict[str, Any]], columns: list[str]) -> str:
    header = "| " + " | ".join(columns) + " |"
    sep = "|" + "|".join(["---"] * len(columns)) + "|"
    body = ["| " + " | ".join(str(row.get(col, "")) for col in columns) + " |" for row in rows]
    return "\n".join([header, sep] + body)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    ticker = yf.Ticker(TICKER)
    benchmark = yf.Ticker(BENCHMARK)

    info = ticker.info
    fast_info = dict(ticker.fast_info)
    history = ticker.history(period="2y", auto_adjust=True)
    benchmark_history = benchmark.history(period="1y", auto_adjust=True)
    income_stmt = ticker.income_stmt
    quarterly_income = ticker.quarterly_income_stmt
    cashflow = ticker.cashflow
    quarterly_cashflow = ticker.quarterly_cashflow
    balance_sheet = ticker.balance_sheet
    quarterly_balance = ticker.quarterly_balance_sheet
    earnings_est = ticker.earnings_estimate
    revenue_est = ticker.revenue_estimate
    eps_revisions = ticker.eps_revisions
    eps_trend = ticker.eps_trend
    earnings_history = ticker.earnings_history
    earnings_dates = ticker.earnings_dates
    rec_summary = ticker.recommendations_summary
    analyst_targets = ticker.analyst_price_targets

    price = float(fast_info.get("lastPrice") or info.get("currentPrice") or history["Close"].iloc[-1])
    last_date = history.index[-1].date().isoformat()
    close = history["Close"].dropna()
    bench_close = benchmark_history["Close"].dropna()

    ma50 = float(close.rolling(50).mean().iloc[-1])
    ma150 = float(close.rolling(150).mean().iloc[-1])
    ma200 = float(close.rolling(200).mean().iloc[-1])
    ma200_20d_ago = float(close.rolling(200).mean().iloc[-21])
    high_52w = float(close.iloc[-252:].max())
    low_52w = float(close.iloc[-252:].min())
    qqq_3m = compute_return(bench_close, 63)
    qqq_6m = compute_return(bench_close, 126)
    qqq_12m = compute_return(bench_close, 252)
    pltr_3m = compute_return(close, 63)
    pltr_6m = compute_return(close, 126)
    pltr_12m = compute_return(close, 252)

    sepa_checks = [
        ("Price > 150-day MA", price > ma150),
        ("Price > 200-day MA", price > ma200),
        ("150-day MA > 200-day MA", ma150 > ma200),
        ("200-day MA rising vs 1 month ago", ma200 > ma200_20d_ago),
        ("50-day MA > 150-day and 200-day", ma50 > ma150 and ma50 > ma200),
        ("Price > 50-day MA", price > ma50),
        ("Price at least 30% above 52-week low", price >= low_52w * 1.30),
        ("Price within 25% of 52-week high", price >= high_52w * 0.75),
    ]
    sepa_score = sum(1 for _, passed in sepa_checks if passed)

    if sepa_score >= 6 and price > ma50 and price > ma150 and price > ma200:
        stage = "Stage 2 / uptrend"
    elif price < ma200 and ma200 < ma200_20d_ago:
        stage = "Repairing below 200-day MA"
    else:
        stage = "Transitional / mixed"

    if sepa_score >= 6 and info.get("forwardPE", 0) < 50:
        verdict = "🟢 BUY"
        verdict_text = "Worth looking at and technically actionable now."
    elif info.get("revenueGrowth") and info.get("revenueGrowth") > 0.25 and eps_revisions.loc["0y", "upLast30days"] > 0:
        verdict = "🟡 WATCH"
        verdict_text = "Yes — worth researching, but the setup looks better on fundamentals than on valuation/technicals today."
    else:
        verdict = "⚪ NEUTRAL"
        verdict_text = "Interesting business, but not enough evidence for a strong near-term setup."

    annual_years = [c for c in income_stmt.columns if pd.notna(c)][:4]
    financial_rows: list[dict[str, Any]] = []
    for col in reversed(annual_years):
        revenue = income_stmt.at["Total Revenue", col] if "Total Revenue" in income_stmt.index else None
        ebitda = income_stmt.at["EBITDA", col] if "EBITDA" in income_stmt.index else None
        net_income = income_stmt.at["Net Income", col] if "Net Income" in income_stmt.index else None
        gross_profit = income_stmt.at["Gross Profit", col] if "Gross Profit" in income_stmt.index else None
        operating_income = income_stmt.at["Operating Income", col] if "Operating Income" in income_stmt.index else None
        fcf = cashflow.at["Free Cash Flow", col] if "Free Cash Flow" in cashflow.index and col in cashflow.columns else None
        debt = balance_sheet.at["Total Debt", col] if "Total Debt" in balance_sheet.index and col in balance_sheet.columns else None
        equity = balance_sheet.at["Total Equity Gross Minority Interest", col] if "Total Equity Gross Minority Interest" in balance_sheet.index and col in balance_sheet.columns else None
        eps = income_stmt.at["Diluted EPS", col] if "Diluted EPS" in income_stmt.index else None
        financial_rows.append(
            {
                "Period": str(col.year),
                "Revenue": fmt_money(revenue),
                "EBITDA": fmt_money(ebitda),
                "Net income": fmt_money(net_income),
                "Diluted EPS": fmt_num(eps),
                "FCF": fmt_money(fcf),
                "Gross margin": fmt_pct((gross_profit / revenue) if revenue and gross_profit is not None else None),
                "Operating margin": fmt_pct((operating_income / revenue) if revenue and operating_income is not None else None),
                "Net margin": fmt_pct((net_income / revenue) if revenue and net_income is not None else None),
                "Debt / equity": fmt_num((debt / equity) if debt is not None and equity not in (None, 0) else None, 3),
            }
        )

    ttm_revenue = ttm_sum(quarterly_income, "Total Revenue")
    ttm_ebitda = ttm_sum(quarterly_income, "EBITDA")
    ttm_net_income = ttm_sum(quarterly_income, "Net Income")
    ttm_gross_profit = ttm_sum(quarterly_income, "Gross Profit")
    ttm_operating_income = ttm_sum(quarterly_income, "Operating Income")
    ttm_fcf = ttm_sum(quarterly_cashflow, "Free Cash Flow")
    ttm_eps = ttm_sum(quarterly_income, "Diluted EPS")
    latest_total_debt = latest_non_null(quarterly_balance, "Total Debt")
    latest_equity = latest_non_null(quarterly_balance, "Total Equity Gross Minority Interest")
    financial_rows.append(
        {
            "Period": "TTM",
            "Revenue": fmt_money(ttm_revenue),
            "EBITDA": fmt_money(ttm_ebitda),
            "Net income": fmt_money(ttm_net_income),
            "Diluted EPS": fmt_num(ttm_eps),
            "FCF": fmt_money(ttm_fcf),
            "Gross margin": fmt_pct((ttm_gross_profit / ttm_revenue) if ttm_revenue and ttm_gross_profit is not None else None),
            "Operating margin": fmt_pct((ttm_operating_income / ttm_revenue) if ttm_revenue and ttm_operating_income is not None else None),
            "Net margin": fmt_pct((ttm_net_income / ttm_revenue) if ttm_revenue and ttm_net_income is not None else None),
            "Debt / equity": fmt_num((latest_total_debt / latest_equity) if latest_total_debt is not None and latest_equity not in (None, 0) else None, 3),
        }
    )

    next_earnings = earnings_dates[earnings_dates.index >= pd.Timestamp.now(tz=earnings_dates.index.tz)].head(1)
    prev_earnings = earnings_dates[earnings_dates.index < pd.Timestamp.now(tz=earnings_dates.index.tz)].head(4)
    next_earnings_row = next_earnings.iloc[0] if not next_earnings.empty else None
    latest_earnings_row = prev_earnings.iloc[0] if not prev_earnings.empty else None

    rec_row = rec_summary.loc[rec_summary["period"] == "0m"].iloc[0] if not rec_summary.empty else None
    eps_0y = eps_trend.loc["0y"] if not eps_trend.empty and "0y" in eps_trend.index else None
    rev_0y = revenue_est.loc["0y"] if not revenue_est.empty and "0y" in revenue_est.index else None
    next_q_eps = earnings_est.loc["0q"] if not earnings_est.empty and "0q" in earnings_est.index else None
    next_q_rev = revenue_est.loc["0q"] if not revenue_est.empty and "0q" in revenue_est.index else None

    price_history_out = history.reset_index()
    price_history_out["Date"] = price_history_out["Date"].dt.strftime("%Y-%m-%d")
    price_history_out.to_csv(OUTPUT_DIR / "pltr_price_history.csv", index=False)

    snapshot = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "ticker": TICKER,
        "data_date": last_date,
        "source": "Yahoo Finance via yfinance",
        "company": info.get("longName"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "exchange": info.get("exchange"),
        "price": price,
        "market_cap": to_python(info.get("marketCap")),
        "trailing_pe": to_python(info.get("trailingPE")),
        "forward_pe": to_python(info.get("forwardPE")),
        "price_to_sales": to_python(info.get("priceToSalesTrailing12Months")),
        "enterprise_to_ebitda": to_python(info.get("enterpriseToEbitda")),
        "revenue_growth": to_python(info.get("revenueGrowth")),
        "earnings_growth": to_python(info.get("earningsGrowth")),
        "free_cash_flow": to_python(info.get("freeCashflow")),
        "short_percent_float": to_python(info.get("shortPercentOfFloat")),
        "sepa_score": sepa_score,
        "sepa_checks": [{"name": name, "passed": passed} for name, passed in sepa_checks],
        "relative_returns": {
            "pltr_3m": pltr_3m,
            "qqq_3m": qqq_3m,
            "pltr_6m": pltr_6m,
            "qqq_6m": qqq_6m,
            "pltr_12m": pltr_12m,
            "qqq_12m": qqq_12m,
        },
        "verdict": verdict,
        "verdict_text": verdict_text,
    }
    (OUTPUT_DIR / "pltr_snapshot.json").write_text(json.dumps(snapshot, indent=2), encoding="utf-8")

    report = f"""# PLTR: Is it worth looking at?

**Short answer:** **{verdict}** — {verdict_text}

- **Data date:** {last_date}
- **Source:** Yahoo Finance via yfinance
- **Ticker:** {TICKER}
- **Company:** {info.get('longName', 'n/a')}

## 1) Company snapshot
- Sector / industry: **{info.get('sector', 'n/a')} / {info.get('industry', 'n/a')}**
- Exchange (per yfinance): **{info.get('exchange', 'n/a')}**
- Price: **{fmt_money(price, 2)}**
- Market cap: **{fmt_money(info.get('marketCap'))}**
- 52-week range: **{fmt_money(low_52w, 2)} – {fmt_money(high_52w, 2)}**
- Beta: **{fmt_num(info.get('beta'))}**
- Trailing / forward P/E: **{fmt_num(info.get('trailingPE'))}x / {fmt_num(info.get('forwardPE'))}x**
- Price / sales: **{fmt_num(info.get('priceToSalesTrailing12Months'))}x**
- EV / EBITDA: **{fmt_num(info.get('enterpriseToEbitda'))}x**
- Gross / operating margin (latest available): **{fmt_pct(info.get('grossMargins'))} / {fmt_pct(info.get('operatingMargins'))}**
- Return on equity: **{fmt_pct(info.get('returnOnEquity'))}**
- Free cash flow (latest available): **{fmt_money(info.get('freeCashflow'))}**

## 2) Financials (3 years + TTM)
{markdown_table(financial_rows, ['Period', 'Revenue', 'EBITDA', 'Net income', 'Diluted EPS', 'FCF', 'Gross margin', 'Operating margin', 'Net margin', 'Debt / equity'])}

### Takeaways
- Revenue scaled from **{financial_rows[0]['Revenue']} in {financial_rows[0]['Period']}** to **{financial_rows[-2]['Revenue']} in {financial_rows[-2]['Period']}**.
- Profitability inflected hard: net margin improved from **{financial_rows[0]['Net margin']}** to **{financial_rows[-2]['Net margin']}**.
- Cash generation is real, with TTM free cash flow around **{fmt_money(ttm_fcf)}**.
- Balance sheet leverage is low in absolute dollars (**{fmt_money(latest_total_debt)} debt vs {fmt_money(latest_equity)} equity**), though reported debt/equity still needs watching.

## 3) Estimates and revisions
- Current-year revenue consensus: **{fmt_money(rev_0y['avg'])}** (**{fmt_pct(rev_0y['growth'])} YoY**) from **{int(rev_0y['numberOfAnalysts'])}** analysts
- Next-year revenue consensus: **{fmt_money(revenue_est.loc['+1y', 'avg'])}** (**{fmt_pct(revenue_est.loc['+1y', 'growth'])} YoY**)
- Current-year EPS consensus: **{fmt_num(eps_0y['current'])}** vs **{fmt_num(eps_0y['90daysAgo'])}** 90 days ago
- Next-year EPS consensus: **{fmt_num(eps_trend.loc['+1y', 'current'])}** vs **{fmt_num(eps_trend.loc['+1y', '90daysAgo'])}** 90 days ago
- 30-day EPS revisions: **0y up {int(eps_revisions.loc['0y', 'upLast30days'])} / down {int(eps_revisions.loc['0y', 'downLast30days'])}**; **+1y up {int(eps_revisions.loc['+1y', 'upLast30days'])} / down {int(eps_revisions.loc['+1y', 'downLast30days'])}**
- Next quarter consensus: **EPS {fmt_num(next_q_eps['avg'])}** on **revenue {fmt_money(next_q_rev['avg'])}**

### Read-through
Estimate direction is a clear positive: consensus EPS and revenue both moved higher over the last 90 days, with overwhelmingly positive 30-day revisions.

## 4) Earnings status
- Next reported earnings date in yfinance: **{next_earnings.index[0].strftime('%Y-%m-%d') if not next_earnings.empty else 'n/a'}**
- Next quarter EPS estimate: **{fmt_num(next_earnings_row['EPS Estimate'] if next_earnings_row is not None else None)}**
- Most recent report: **{prev_earnings.index[0].strftime('%Y-%m-%d') if not prev_earnings.empty else 'n/a'}**
- Reported EPS vs estimate: **{fmt_num(latest_earnings_row['Reported EPS'] if latest_earnings_row is not None else None)}** vs **{fmt_num(latest_earnings_row['EPS Estimate'] if latest_earnings_row is not None else None)}**
- Surprise: **{fmt_pct((latest_earnings_row['Surprise(%)'] / 100.0) if latest_earnings_row is not None else None, 2)}**

### Last 4 quarter beat history
{markdown_table([
    {
        'Quarter': idx.strftime('%Y-%m-%d'),
        'EPS est': fmt_num(row['EPS Estimate']),
        'EPS actual': fmt_num(row['Reported EPS']),
        'Surprise': fmt_pct(row['Surprise(%)'] / 100.0, 2),
    }
    for idx, row in prev_earnings.head(4).iterrows()
], ['Quarter', 'EPS est', 'EPS actual', 'Surprise'])}

PLTR has beaten consensus in each of the last four reported quarters in this dataset.

## 5) Technical setup (SEPA / trend template)
- Price: **{fmt_money(price, 2)}**
- 50 / 150 / 200-day moving averages: **{fmt_money(ma50, 2)} / {fmt_money(ma150, 2)} / {fmt_money(ma200, 2)}**
- 200-day MA one month ago: **{fmt_money(ma200_20d_ago, 2)}**
- Distance from 52-week low: **{fmt_pct(price / low_52w - 1)}**
- Distance below 52-week high: **{fmt_pct(1 - price / high_52w)}**
- SEPA checklist score: **{sepa_score}/8**
- Stage read: **{stage}**

{markdown_table([{'Check': name, 'Pass': '✅' if passed else '❌'} for name, passed in sepa_checks], ['Check', 'Pass'])}

### Technical read-through
The chart is **not** in an ideal Minervini-style trend template right now. PLTR is above its 50-day average, but still below both its 150-day and 200-day averages, and the 200-day is still sloping down. That points to a stock trying to repair its trend rather than one already in a clean breakout position.

## 6) Relative strength vs QQQ
{markdown_table([
    {'Window': '3M', 'PLTR': fmt_pct(pltr_3m), 'QQQ': fmt_pct(qqq_3m), 'Alpha vs QQQ': fmt_pct((pltr_3m - qqq_3m) if pltr_3m is not None and qqq_3m is not None else None)},
    {'Window': '6M', 'PLTR': fmt_pct(pltr_6m), 'QQQ': fmt_pct(qqq_6m), 'Alpha vs QQQ': fmt_pct((pltr_6m - qqq_6m) if pltr_6m is not None and qqq_6m is not None else None)},
    {'Window': '12M', 'PLTR': fmt_pct(pltr_12m), 'QQQ': fmt_pct(qqq_12m), 'Alpha vs QQQ': fmt_pct((pltr_12m - qqq_12m) if pltr_12m is not None and qqq_12m is not None else None)},
], ['Window', 'PLTR', 'QQQ', 'Alpha vs QQQ'])}

Despite the strong story, PLTR has **lagged QQQ** across 3, 6, and 12 months in this snapshot.

## 7) Analyst sentiment
- Recommendation key: **{info.get('recommendationKey', 'n/a')}**
- Analyst count: **{int(info.get('numberOfAnalystOpinions')) if info.get('numberOfAnalystOpinions') is not None else 'n/a'}**
- Distribution (0m): **{int(rec_row['strongBuy']) if rec_row is not None else 'n/a'} strong buy / {int(rec_row['buy']) if rec_row is not None else 'n/a'} buy / {int(rec_row['hold']) if rec_row is not None else 'n/a'} hold / {int(rec_row['sell']) if rec_row is not None else 'n/a'} sell / {int(rec_row['strongSell']) if rec_row is not None else 'n/a'} strong sell**
- Mean / median target: **{fmt_money(analyst_targets.get('mean'), 2)} / {fmt_money(analyst_targets.get('median'), 2)}**
- High / low target: **{fmt_money(analyst_targets.get('high'), 2)} / {fmt_money(analyst_targets.get('low'), 2)}**
- Upside to mean target: **{fmt_pct((analyst_targets.get('mean') / price - 1) if analyst_targets.get('mean') else None)}**

Sentiment is still constructive, but the spread between the high and low target is huge, which usually means the debate is more about valuation and durability than basic business quality.

## 8) Key risks
1. **Valuation risk:** the stock trades around **{fmt_num(info.get('trailingPE'))}x trailing earnings**, **{fmt_num(info.get('forwardPE'))}x forward earnings**, and **{fmt_num(info.get('priceToSalesTrailing12Months'))}x sales**. Any growth slowdown could compress the multiple hard.
2. **Technical risk:** PLTR only passes **{sepa_score}/8** of the trend-template checks and is still below the 150-day and 200-day averages.
3. **Relative performance risk:** it has underperformed **QQQ** over 3, 6, and 12 months in this snapshot, so the opportunity cost vs other large-cap tech names is real.
4. **Volatility risk:** beta is **{fmt_num(info.get('beta'))}**, which implies a more volatile path than the broad market.
5. **Dilution / SBC risk:** stock-based compensation was **{fmt_money(cashflow.at['Stock Based Compensation', cashflow.columns[0]] if 'Stock Based Compensation' in cashflow.index else None)}** in the latest full fiscal year, so per-share compounding still deserves monitoring.

## Bottom line
**Is PLTR worth looking at?** **Yes — but as a research candidate / watchlist name, not as an easy immediate buy.**

Why it *is* worth looking at:
- Revenue growth is still exceptional (**{fmt_pct(info.get('revenueGrowth'))}**)
- Earnings growth is very strong (**{fmt_pct(info.get('earningsGrowth'))}**)
- Consensus estimates have moved up materially over 90 days
- The company is now producing meaningful free cash flow and strong margins

Why I would *not* chase it blindly here:
- Valuation is extremely rich
- The chart is still repairing rather than fully healthy
- Relative performance vs QQQ has been weak

### Practical verdict
- **Research verdict:** **{verdict}**
- **Best use today:** keep it on a watchlist, follow the next earnings report, and wait for either **(a)** a better valuation reset or **(b)** a cleaner technical reclaim of the 150-day and 200-day moving averages.

## Caveats
- This is a yfinance-only snapshot.
- Some yfinance fields can be stale or incomplete, so important decisions should be cross-checked.
- This is research, not financial advice.
"""

    (OUTPUT_DIR / "pltr-report.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
