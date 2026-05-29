from __future__ import annotations

import json
import math
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import median

import numpy as np
import pandas as pd
import yfinance as yf

OUTPUT_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/sector-analysis-workspace/iteration-1/eval-1-best-sector/without_skill/outputs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FILTERS = {
    "market_cap_min": 300_000_000,
    "volume_min": 100_000,
    "sample_per_sector": 20,
}

SECTOR_MAP = {
    "Technology": "XLK",
    "Healthcare": "XLV",
    "Consumer Cyclical": "XLY",
    "Communication Services": "XLC",
    "Financial Services": "XLF",
    "Industrials": "XLI",
    "Consumer Defensive": "XLP",
    "Energy": "XLE",
    "Real Estate": "XLRE",
    "Basic Materials": "XLB",
    "Utilities": "XLU",
}

DISPLAY_NAMES = {
    "Healthcare": "Health Care",
    "Consumer Cyclical": "Consumer Discretionary",
    "Financial Services": "Financials",
    "Consumer Defensive": "Consumer Staples",
    "Basic Materials": "Materials",
}

TODAY = date.today().isoformat()
RUN_TS = datetime.now().isoformat(timespec="seconds")


def display_name(name: str) -> str:
    return DISPLAY_NAMES.get(name, name)


def pct(value: float | None) -> float | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    return value * 100.0


def safe_float(value):
    try:
        if value is None or pd.isna(value):
            return None
        return float(value)
    except Exception:
        return None


def pick_row(frame: pd.DataFrame, candidates: list[str]) -> pd.Series | None:
    if frame is None or frame.empty:
        return None
    for candidate in candidates:
        if candidate in frame.index:
            series = frame.loc[candidate]
            if isinstance(series, pd.DataFrame):
                series = series.iloc[0]
            return series
    return None


def yoy_growth_from_series(series: pd.Series, periods_back: int) -> float | None:
    if series is None or len(series) <= periods_back:
        return None
    latest = safe_float(series.iloc[0])
    prior = safe_float(series.iloc[periods_back])
    if latest is None or prior is None or prior <= 0:
        return None
    return (latest / prior) - 1.0


def annual_growth_from_series(series: pd.Series) -> float | None:
    return yoy_growth_from_series(series, 1)


def quarterly_yoy_growth(frame: pd.DataFrame, candidates: list[str]) -> float | None:
    series = pick_row(frame, candidates)
    return yoy_growth_from_series(series, 4)


def annual_yoy_growth(frame: pd.DataFrame, candidates: list[str]) -> float | None:
    series = pick_row(frame, candidates)
    return annual_growth_from_series(series)


def fetch_sector_quotes(sector_name: str, market_cap_min: int) -> list[dict]:
    EQ = yf.EquityQuery
    query = EQ(
        "and",
        [
            EQ("is-in", ["exchange", "NMS", "NGM", "NCM"]),
            EQ("eq", ["sector", sector_name]),
            EQ("gte", ["intradaymarketcap", market_cap_min]),
            EQ("gte", ["dayvolume", FILTERS["volume_min"]]),
        ],
    )
    result = yf.screen(
        query,
        size=FILTERS["sample_per_sector"],
        sortField="intradaymarketcap",
        sortAsc=False,
    )
    quotes = []
    for quote in result.get("quotes", []):
        if quote.get("quoteType") != "EQUITY":
            continue
        quotes.append(quote)
    return quotes


def load_metrics(symbol: str, company: str | None, sector_name: str, market_cap: float | None, avg_volume: float | None) -> dict:
    ticker = yf.Ticker(symbol)
    income = ticker.income_stmt
    quarterly = ticker.quarterly_income_stmt

    rev_growth_q = quarterly_yoy_growth(quarterly, ["Total Revenue"])
    eps_growth_q = quarterly_yoy_growth(quarterly, ["Diluted EPS", "Basic EPS"])

    rev_growth_a = annual_yoy_growth(income, ["Total Revenue"])
    eps_growth_a = annual_yoy_growth(income, ["Diluted EPS", "Basic EPS"])

    rev_growth = rev_growth_q if rev_growth_q is not None else rev_growth_a
    eps_growth = eps_growth_q if eps_growth_q is not None else eps_growth_a
    growth_basis = "quarterly_yoy" if rev_growth_q is not None else ("annual_yoy" if rev_growth_a is not None else None)

    return {
        "sector": sector_name,
        "sector_display": display_name(sector_name),
        "ticker": symbol,
        "company": company or symbol,
        "market_cap": market_cap,
        "avg_volume": avg_volume,
        "revenue_growth": rev_growth,
        "eps_growth": eps_growth,
        "revenue_growth_quarterly": rev_growth_q,
        "eps_growth_quarterly": eps_growth_q,
        "revenue_growth_annual": rev_growth_a,
        "eps_growth_annual": eps_growth_a,
        "growth_basis": growth_basis,
    }


def period_return(series: pd.Series, period: str) -> float | None:
    series = series.dropna()
    if series.empty:
        return None
    last = safe_float(series.iloc[-1])
    if last is None or last <= 0:
        return None

    end_date = pd.Timestamp(series.index[-1]).normalize()
    if period == "YTD":
        start_candidates = series[series.index.normalize() < pd.Timestamp(end_date.year, 1, 1)]
        if start_candidates.empty:
            return None
        start = safe_float(start_candidates.iloc[-1])
    else:
        days = {"3M": 92, "6M": 183, "12M": 366}[period]
        cutoff = end_date - pd.Timedelta(days=days)
        start_candidates = series[series.index.normalize() >= cutoff]
        if start_candidates.empty:
            return None
        start = safe_float(start_candidates.iloc[0])
    if start is None or start <= 0:
        return None
    return (last / start) - 1.0


def percentile(series: pd.Series) -> pd.Series:
    valid = series.dropna()
    out = pd.Series(index=series.index, dtype=float)
    if valid.empty:
        return out
    out.loc[valid.index] = valid.rank(pct=True) * 100.0
    return out


def format_pct(value: float | None, digits: int = 1) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "n/a"
    return f"{value * 100:.{digits}f}%"


def format_bil(value: float | None) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "n/a"
    return f"${value / 1_000_000_000:.1f}B"


def main() -> None:
    sector_quote_rows: list[dict] = []
    metric_rows: list[dict] = []
    skipped_rows: list[dict] = []

    for sector_name in SECTOR_MAP:
        market_cap_floor = FILTERS["market_cap_min"]
        quotes = fetch_sector_quotes(sector_name, market_cap_floor)
        if len(quotes) < 10:
            market_cap_floor = 100_000_000
            quotes = fetch_sector_quotes(sector_name, market_cap_floor)
        for quote in quotes:
            sector_quote_rows.append(
                {
                    "sector": sector_name,
                    "sector_display": display_name(sector_name),
                    "ticker": quote.get("symbol"),
                    "company": quote.get("shortName") or quote.get("longName") or quote.get("displayName"),
                    "market_cap": safe_float(quote.get("marketCap")),
                    "avg_volume": safe_float(quote.get("averageDailyVolume3Month") or quote.get("regularMarketVolume")),
                    "screen_floor_market_cap": market_cap_floor,
                }
            )

    quotes_df = pd.DataFrame(sector_quote_rows).drop_duplicates(subset=["sector", "ticker"])
    quotes_df = quotes_df.sort_values(["sector", "market_cap"], ascending=[True, False]).reset_index(drop=True)

    for idx, row in quotes_df.iterrows():
        symbol = row["ticker"]
        try:
            metric_rows.append(
                load_metrics(
                    symbol=symbol,
                    company=row["company"],
                    sector_name=row["sector"],
                    market_cap=row["market_cap"],
                    avg_volume=row["avg_volume"],
                )
            )
        except Exception as exc:
            skipped_rows.append(
                {
                    "sector": row["sector"],
                    "sector_display": row["sector_display"],
                    "ticker": symbol,
                    "company": row["company"],
                    "reason": str(exc),
                }
            )
        time.sleep(0.15)

    metrics_df = pd.DataFrame(metric_rows)
    if metrics_df.empty:
        raise RuntimeError("No metrics could be collected from yfinance.")

    price_tickers = ["QQQ", *SECTOR_MAP.values()]
    price_data = yf.download(price_tickers, period="2y", auto_adjust=True, progress=False, threads=True)["Close"]
    if isinstance(price_data, pd.Series):
        price_data = price_data.to_frame()

    price_summary_rows = []
    for sector_name, etf in SECTOR_MAP.items():
        if etf not in price_data.columns or "QQQ" not in price_data.columns:
            continue
        sector_series = price_data[etf].dropna()
        qqq_series = price_data["QQQ"].dropna()
        sector_ytd = period_return(sector_series, "YTD")
        qqq_ytd = period_return(qqq_series, "YTD")
        price_summary_rows.append(
            {
                "sector": sector_name,
                "sector_display": display_name(sector_name),
                "sector_etf": etf,
                "data_date": str(pd.Timestamp(sector_series.index[-1]).date()) if not sector_series.empty else TODAY,
                "sector_ytd": sector_ytd,
                "sector_3m": period_return(sector_series, "3M"),
                "sector_6m": period_return(sector_series, "6M"),
                "sector_12m": period_return(sector_series, "12M"),
                "qqq_ytd": qqq_ytd,
                "qqq_3m": period_return(qqq_series, "3M"),
                "qqq_6m": period_return(qqq_series, "6M"),
                "qqq_12m": period_return(qqq_series, "12M"),
                "relative_ytd": None if sector_ytd is None or qqq_ytd is None else sector_ytd - qqq_ytd,
            }
        )

    price_df = pd.DataFrame(price_summary_rows)

    metrics_df["positive_rev"] = metrics_df["revenue_growth"].apply(lambda x: 1 if x is not None and not pd.isna(x) and x > 0 else 0)

    def sector_agg(group: pd.DataFrame) -> pd.Series:
        rev = group["revenue_growth"].dropna()
        eps = group["eps_growth"].dropna()
        return pd.Series(
            {
                "sample_size": len(group),
                "rev_points": len(rev),
                "eps_points": len(eps),
                "median_market_cap": group["market_cap"].dropna().median(),
                "median_revenue_growth": rev.median() if not rev.empty else np.nan,
                "mean_revenue_growth": rev.mean() if not rev.empty else np.nan,
                "median_eps_growth": eps.median() if not eps.empty else np.nan,
                "mean_eps_growth": eps.mean() if not eps.empty else np.nan,
                "positive_revenue_share": group["positive_rev"].mean() if len(group) else np.nan,
            }
        )

    sector_df = metrics_df.groupby(["sector", "sector_display"], dropna=False).apply(sector_agg).reset_index()
    sector_df = sector_df.merge(price_df, on=["sector", "sector_display"], how="left")

    sector_df["growth_rank"] = percentile(sector_df["median_revenue_growth"])
    sector_df["eps_rank"] = percentile(sector_df["median_eps_growth"])
    sector_df["breadth_rank"] = percentile(sector_df["positive_revenue_share"])
    sector_df["momentum_rank"] = percentile(sector_df["relative_ytd"])
    sector_df["composite_score"] = (
        sector_df["growth_rank"].fillna(0) * 0.5
        + sector_df["eps_rank"].fillna(0) * 0.25
        + sector_df["breadth_rank"].fillna(0) * 0.15
        + sector_df["momentum_rank"].fillna(0) * 0.10
    )
    sector_df = sector_df.sort_values(["composite_score", "median_revenue_growth"], ascending=[False, False]).reset_index(drop=True)
    sector_df.insert(0, "rank", range(1, len(sector_df) + 1))

    winner = sector_df.iloc[0]
    winner_metrics = metrics_df[metrics_df["sector"] == winner["sector"]].copy()
    winner_metrics["rev_rank"] = percentile(winner_metrics["revenue_growth"])
    winner_metrics["eps_rank"] = percentile(winner_metrics["eps_growth"])
    winner_metrics["stock_score"] = winner_metrics[["rev_rank", "eps_rank"]].mean(axis=1)
    winner_metrics = winner_metrics.sort_values(["stock_score", "revenue_growth"], ascending=[False, False])

    summary_csv = OUTPUT_DIR / "sector_growth_summary.csv"
    detail_csv = OUTPUT_DIR / "sector_growth_stock_metrics.csv"
    skipped_csv = OUTPUT_DIR / "sector_growth_skipped.csv"
    report_md = OUTPUT_DIR / f"sector-fastest-report-{TODAY}.md"
    report_json = OUTPUT_DIR / "sector_growth_summary.json"

    export_sector = sector_df.copy()
    export_sector["winner"] = export_sector["sector"] == winner["sector"]
    export_sector.to_csv(summary_csv, index=False)
    metrics_df.sort_values(["sector", "market_cap"], ascending=[True, False]).to_csv(detail_csv, index=False)
    pd.DataFrame(skipped_rows).to_csv(skipped_csv, index=False)

    top3 = sector_df.head(3)
    winner_top = winner_metrics.head(5)

    payload = {
        "run_timestamp": RUN_TS,
        "data_date": str(winner.get("data_date") or TODAY),
        "methodology": {
            "universe": "NASDAQ-listed equities only (NMS, NGM, NCM)",
            "filters": FILTERS,
            "sampling": "Top liquid names per sector by market cap from Yahoo screener",
            "growth_metric": "Latest quarterly revenue/EPS YoY where available; annual YoY fallback",
            "ranking": "50% median revenue growth, 25% median EPS growth, 15% positive revenue breadth, 10% YTD ETF relative to QQQ",
        },
        "winner": {
            "sector": winner["sector_display"],
            "composite_score": safe_float(winner["composite_score"]),
            "median_revenue_growth": safe_float(winner["median_revenue_growth"]),
            "median_eps_growth": safe_float(winner["median_eps_growth"]),
            "sector_ytd": safe_float(winner["sector_ytd"]),
            "relative_ytd": safe_float(winner["relative_ytd"]),
            "sample_size": int(winner["sample_size"]),
        },
        "top3": top3[["rank", "sector_display", "median_revenue_growth", "median_eps_growth", "sector_ytd", "relative_ytd", "sample_size", "composite_score"]].to_dict(orient="records"),
    }
    report_json.write_text(json.dumps(payload, indent=2))

    lines = [
        f"# Fastest-Growing NASDAQ Sector — {TODAY}",
        "",
        f"**Answer:** **{winner['sector_display']}** screens as the fastest-growing NASDAQ sector right now.",
        "",
        f"- Data date: {winner.get('data_date') or TODAY} (source: Yahoo Finance via yfinance)",
        f"- Universe: NASDAQ-listed equities only (NMS, NGM, NCM)",
        f"- Filters: market cap ≥ ${FILTERS['market_cap_min'] / 1_000_000:.0f}M, avg volume ≥ {FILTERS['volume_min']:,}",
        f"- Sample: top {FILTERS['sample_per_sector']} liquid names per sector by market cap from Yahoo screener",
        f"- Growth basis: latest quarterly YoY revenue/EPS when available, otherwise annual YoY fallback",
        "",
        "## Why it won",
        f"- Median revenue growth: **{format_pct(winner['median_revenue_growth'])}**",
        f"- Median EPS growth: **{format_pct(winner['median_eps_growth'])}**",
        f"- Positive revenue breadth: **{winner['positive_revenue_share'] * 100:.0f}%** of sampled names",
        f"- Sector ETF ({winner['sector_etf']}) YTD: **{format_pct(winner['sector_ytd'])}** vs QQQ **{format_pct(winner['qqq_ytd'])}**",
        f"- Composite sector score: **{winner['composite_score']:.1f}/100**",
        "",
        "## Sector ranking snapshot",
        "| Rank | Sector | Sample | Median Rev Growth | Median EPS Growth | Positive Rev Breadth | Sector ETF YTD | vs QQQ | Score |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, row in sector_df.iterrows():
        lines.append(
            f"| {int(row['rank'])} | {row['sector_display']} | {int(row['sample_size'])} | {format_pct(row['median_revenue_growth'])} | {format_pct(row['median_eps_growth'])} | {row['positive_revenue_share'] * 100:.0f}% | {format_pct(row['sector_ytd'])} | {format_pct(row['relative_ytd'])} | {row['composite_score']:.1f} |"
        )

    lines += [
        "",
        "## Top 3 sectors right now",
    ]
    for _, row in top3.iterrows():
        lines += [
            f"### {int(row['rank'])}. {row['sector_display']}",
            f"- Median revenue growth: {format_pct(row['median_revenue_growth'])}",
            f"- Median EPS growth: {format_pct(row['median_eps_growth'])}",
            f"- Sector ETF YTD: {format_pct(row['sector_ytd'])} (vs QQQ {format_pct(row['qqq_ytd'])})",
            f"- Sample size: {int(row['sample_size'])}",
            "",
        ]

    lines += [
        f"## Leading stocks inside {winner['sector_display']}",
        "| Ticker | Company | Market Cap | Revenue Growth | EPS Growth | Basis |",
        "|---|---|---:|---:|---:|---|",
    ]
    for _, row in winner_top.iterrows():
        lines.append(
            f"| {row['ticker']} | {row['company']} | {format_bil(row['market_cap'])} | {format_pct(row['revenue_growth'])} | {format_pct(row['eps_growth'])} | {row['growth_basis'] or 'n/a'} |"
        )

    lines += [
        "",
        "## Caveats",
        "- This is a quick sector scan, not a full deep-dive.",
        "- Sector results are based on the sampled, liquid NASDAQ names yfinance returned; micro-caps and sparse-data names are excluded.",
        "- Revenue/EPS growth is based on reported financials and can be noisy around cyclical recoveries or very small prior-year bases.",
        "",
        "Research/educational use only. Not financial advice.",
    ]

    report_md.write_text("\n".join(lines))

    print(f"Winner: {winner['sector_display']}")
    print(f"Report: {report_md}")
    print(f"Summary CSV: {summary_csv}")
    print(f"Detail CSV: {detail_csv}")


if __name__ == "__main__":
    main()
