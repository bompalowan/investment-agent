from __future__ import annotations

import math
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterable, List

import pandas as pd
import yfinance as yf

OUTPUT_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/nasdaq-universe-workspace/iteration-1/eval-0-map-nasdaq/without_skill/outputs")
EXCHANGES = ["NMS", "NGM", "NCM"]
PAGE_SIZE = 250
INFO_WORKERS = 12
PRICE_CHUNK_SIZE = 200
TIER_ORDER = ["Mega", "Large", "Mid", "Small", "Micro"]
SECTOR_FALLBACK = "Unknown"
INDUSTRY_FALLBACK = "Unknown"
COUNTRY_FALLBACK = "Unknown"


def chunked(items: List[str], size: int) -> Iterable[List[str]]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


def fetch_exchange_quotes(exchange: str) -> List[dict]:
    quotes: List[dict] = []
    offset = 0
    total = None
    while True:
        query = yf.EquityQuery("eq", ["exchange", exchange])
        response = yf.screen(query, offset=offset, size=PAGE_SIZE)
        batch = response.get("quotes", [])
        total = response.get("total", total)
        if not batch:
            break
        quotes.extend(batch)
        offset += len(batch)
        print(f"Fetched {offset}/{total or '?'} for {exchange}")
        if len(batch) < PAGE_SIZE:
            break
    return quotes


def enrich_symbol(symbol: str) -> dict:
    last_error = None
    for attempt in range(3):
        try:
            info = yf.Ticker(symbol).info or {}
            return {
                "symbol": symbol,
                "sector": info.get("sector") or SECTOR_FALLBACK,
                "industry": info.get("industry") or INDUSTRY_FALLBACK,
                "country": info.get("country") or COUNTRY_FALLBACK,
                "marketCap_info": info.get("marketCap"),
                "forwardPE_info": info.get("forwardPE"),
                "currentPrice_info": info.get("currentPrice") or info.get("regularMarketPrice"),
                "company_info": info.get("shortName") or info.get("longName"),
                "error": "",
            }
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            time.sleep(0.6 * (attempt + 1))
    return {
        "symbol": symbol,
        "sector": SECTOR_FALLBACK,
        "industry": INDUSTRY_FALLBACK,
        "country": COUNTRY_FALLBACK,
        "marketCap_info": None,
        "forwardPE_info": None,
        "currentPrice_info": None,
        "company_info": None,
        "error": str(last_error) if last_error else "Unknown error",
    }


def fetch_ytd_returns(symbols: List[str]) -> Dict[str, float]:
    ytd_returns: Dict[str, float] = {}
    start = date(date.today().year, 1, 1)
    end = date.today() + timedelta(days=1)
    for idx, chunk in enumerate(chunked(symbols, PRICE_CHUNK_SIZE), start=1):
        print(f"Downloading YTD prices chunk {idx} ({len(chunk)} tickers)")
        try:
            data = yf.download(
                tickers=chunk,
                start=start.isoformat(),
                end=end.isoformat(),
                interval="1d",
                auto_adjust=False,
                progress=False,
                threads=True,
                group_by="column",
            )
        except Exception as exc:  # noqa: BLE001
            print(f"YTD download failed for chunk {idx}: {exc}")
            continue

        if data is None or data.empty:
            continue

        if isinstance(data.columns, pd.MultiIndex):
            close_data = data["Close"] if "Close" in data.columns.get_level_values(0) else pd.DataFrame()
        else:
            close_data = pd.DataFrame({chunk[0]: data.get("Close")})

        if isinstance(close_data, pd.Series):
            close_data = close_data.to_frame(name=chunk[0])

        for symbol in chunk:
            if symbol not in close_data.columns:
                continue
            series = close_data[symbol].dropna()
            if len(series) >= 2 and series.iloc[0] not in (0, None):
                ytd_returns[symbol] = float((series.iloc[-1] / series.iloc[0] - 1) * 100)
    return ytd_returns


def classify_market_cap(market_cap: float | int | None) -> str:
    if market_cap is None or pd.isna(market_cap) or market_cap <= 0:
        return "Unclassified"
    if market_cap > 200_000_000_000:
        return "Mega"
    if market_cap >= 10_000_000_000:
        return "Large"
    if market_cap >= 2_000_000_000:
        return "Mid"
    if market_cap >= 300_000_000:
        return "Small"
    return "Micro"


def clean_text(value: object, fallback: str = "N/A") -> str:
    if value is None:
        return fallback
    if isinstance(value, float) and math.isnan(value):
        return fallback
    text = str(value).replace("|", "/").replace("\n", " ").strip()
    return text or fallback


def fmt_billions(value: object) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"{float(value) / 1_000_000_000:,.1f}"


def fmt_price(value: object) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"{float(value):,.2f}"


def fmt_ratio(value: object) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"{float(value):,.1f}"


def fmt_pct(value: object) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"{float(value):+.1f}%"


def markdown_table(rows: List[List[object]], headers: List[str]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join(["---"] * len(headers)) + "|",
    ]
    for row in rows:
        lines.append("| " + " | ".join(clean_text(cell) for cell in row) + " |")
    return "\n".join(lines)


OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
scan_started = datetime.now(timezone.utc)

raw_quotes: List[dict] = []
exchange_totals: Dict[str, int] = {}
for exchange in EXCHANGES:
    exchange_quotes = fetch_exchange_quotes(exchange)
    raw_quotes.extend(exchange_quotes)
    exchange_totals[exchange] = len(exchange_quotes)

records: Dict[str, dict] = {}
for quote in raw_quotes:
    symbol = quote.get("symbol")
    if not symbol:
        continue
    existing = records.get(symbol)
    record = {
        "symbol": symbol,
        "company": quote.get("longName") or quote.get("shortName") or quote.get("displayName") or symbol,
        "exchange": quote.get("exchange"),
        "fullExchangeName": quote.get("fullExchangeName"),
        "quoteType": quote.get("quoteType"),
        "marketCap_screen": quote.get("marketCap"),
        "forwardPE_screen": quote.get("forwardPE"),
        "price_screen": quote.get("regularMarketPrice"),
        "screened": True,
    }
    if existing is None or (record["marketCap_screen"] or 0) > (existing.get("marketCap_screen") or 0):
        records[symbol] = record

symbols = sorted(records)
print(f"Unique symbols collected: {len(symbols)}")

enriched_rows: List[dict] = []
with ThreadPoolExecutor(max_workers=INFO_WORKERS) as executor:
    future_map = {executor.submit(enrich_symbol, symbol): symbol for symbol in symbols}
    for idx, future in enumerate(as_completed(future_map), start=1):
        row = future.result()
        enriched_rows.append(row)
        if idx % 250 == 0 or idx == len(symbols):
            print(f"Enriched {idx}/{len(symbols)} symbols")

enriched_df = pd.DataFrame(enriched_rows)
base_df = pd.DataFrame(records.values())
df = base_df.merge(enriched_df, on="symbol", how="left")
df["company"] = df["company"].fillna(df["company_info"]).fillna(df["symbol"])
df["marketCap"] = pd.to_numeric(df["marketCap_screen"].fillna(df["marketCap_info"]), errors="coerce")
df["forwardPE"] = pd.to_numeric(df["forwardPE_screen"].fillna(df["forwardPE_info"]), errors="coerce")
df["price"] = pd.to_numeric(df["price_screen"].fillna(df["currentPrice_info"]), errors="coerce")
df["sector"] = df["sector"].fillna(SECTOR_FALLBACK).replace("", SECTOR_FALLBACK)
df["industry"] = df["industry"].fillna(INDUSTRY_FALLBACK).replace("", INDUSTRY_FALLBACK)
df["country"] = df["country"].fillna(COUNTRY_FALLBACK).replace("", COUNTRY_FALLBACK)
df["marketCapTier"] = df["marketCap"].apply(classify_market_cap)

ytd_returns = fetch_ytd_returns(symbols)
df["ytdReturnPct"] = pd.to_numeric(df["symbol"].map(ytd_returns), errors="coerce")

skipped_df = df[df["error"].fillna("") != ""][ ["symbol", "error"] ].sort_values("symbol")
classified_df = df[df["marketCapTier"] != "Unclassified"].copy()

matrix = (
    classified_df.pivot_table(
        index="sector",
        columns="marketCapTier",
        values="symbol",
        aggfunc="count",
        fill_value=0,
    )
    .reindex(columns=TIER_ORDER, fill_value=0)
    .astype(int)
)
matrix["Total"] = matrix.sum(axis=1)
matrix = matrix.sort_values(["Total", "Mega", "Large"], ascending=False)

def median_or_nan(series: pd.Series) -> float:
    series = series.dropna()
    return float(series.median()) if not series.empty else float("nan")

sector_metrics = (
    classified_df.groupby("sector", dropna=False)
    .agg(
        Count=("symbol", "count"),
        TotalMarketCap=("marketCap", "sum"),
        AvgForwardPE=("forwardPE", "mean"),
        MedianMarketCap=("marketCap", median_or_nan),
        AvgYTDPct=("ytdReturnPct", "mean"),
    )
    .sort_values(["Count", "TotalMarketCap"], ascending=False)
    .reset_index()
)

industry_summary = (
    classified_df.groupby(["sector", "industry"], dropna=False)
    .agg(
        Count=("symbol", "count"),
        TotalMarketCap=("marketCap", "sum"),
        AvgYTDPct=("ytdReturnPct", "mean"),
    )
    .sort_values(["sector", "Count", "TotalMarketCap"], ascending=[True, False, False])
    .reset_index()
)

full_df = classified_df[[
    "symbol",
    "company",
    "exchange",
    "fullExchangeName",
    "sector",
    "industry",
    "country",
    "marketCapTier",
    "marketCap",
    "price",
    "forwardPE",
    "ytdReturnPct",
]].sort_values(["sector", "marketCap", "symbol"], ascending=[True, False, True])

summary = {
    "total_quotes_scanned": len(raw_quotes),
    "unique_symbols": len(symbols),
    "classified_symbols": int(len(classified_df)),
    "unclassified_symbols": int((df["marketCapTier"] == "Unclassified").sum()),
    "with_ytd_returns": int(df["ytdReturnPct"].notna().sum()),
    "info_errors": int(len(skipped_df)),
    "exchange_counts": exchange_totals,
    "data_date": date.today().isoformat(),
    "scan_started_utc": scan_started.isoformat(),
    "scan_finished_utc": datetime.now(timezone.utc).isoformat(),
    "source": "Yahoo Finance via yfinance",
}

report_date = date.today().isoformat()
report_path = OUTPUT_DIR / f"nasdaq-universe-{report_date}.md"
full_csv_path = OUTPUT_DIR / f"nasdaq-universe-{report_date}.csv"
sector_csv_path = OUTPUT_DIR / f"sector-metrics-{report_date}.csv"
matrix_csv_path = OUTPUT_DIR / f"sector-marketcap-matrix-{report_date}.csv"
industry_csv_path = OUTPUT_DIR / f"industry-summary-{report_date}.csv"
skipped_csv_path = OUTPUT_DIR / f"skipped-tickers-{report_date}.csv"
summary_json_path = OUTPUT_DIR / f"summary-{report_date}.json"

full_df.to_csv(full_csv_path, index=False)
sector_metrics.to_csv(sector_csv_path, index=False)
matrix.reset_index().to_csv(matrix_csv_path, index=False)
industry_summary.to_csv(industry_csv_path, index=False)
skipped_df.to_csv(skipped_csv_path, index=False)
pd.Series(summary).to_json(summary_json_path, indent=2)

matrix_rows = []
for sector, row in matrix.reset_index().iterrows():
    matrix_rows.append([
        row["sector"],
        int(row["Mega"]),
        int(row["Large"]),
        int(row["Mid"]),
        int(row["Small"]),
        int(row["Micro"]),
        int(row["Total"]),
    ])

total_row = [
    "**Total**",
    int(matrix["Mega"].sum()) if not matrix.empty else 0,
    int(matrix["Large"].sum()) if not matrix.empty else 0,
    int(matrix["Mid"].sum()) if not matrix.empty else 0,
    int(matrix["Small"].sum()) if not matrix.empty else 0,
    int(matrix["Micro"].sum()) if not matrix.empty else 0,
    int(matrix["Total"].sum()) if not matrix.empty else 0,
]
matrix_rows.append(total_row)

sector_metric_rows = []
for _, row in sector_metrics.iterrows():
    sector_metric_rows.append([
        row["sector"],
        int(row["Count"]),
        fmt_billions(row["TotalMarketCap"]),
        fmt_ratio(row["AvgForwardPE"]),
        fmt_billions(row["MedianMarketCap"]),
        fmt_pct(row["AvgYTDPct"]),
    ])

top_10_lines = []
for idx, row in sector_metrics.head(10).iterrows():
    pct_of_total = (float(row["Count"]) / len(classified_df) * 100) if len(classified_df) else 0.0
    top_10_lines.append(
        f"{idx + 1}. {clean_text(row['sector'])} — {int(row['Count'])} tickers ({pct_of_total:.1f}% of classified universe), total mcap ${fmt_billions(row['TotalMarketCap'])}B"
    )

report_lines = [
    f"# NASDAQ Universe Map — {report_date}",
    "",
    "Research/educational output only. Not financial advice.",
    "",
    "## Summary",
    f"- Total screener quotes scanned: {len(raw_quotes):,}",
    f"- Unique NASDAQ symbols mapped: {len(symbols):,}",
    f"- Classified by market cap tier: {len(classified_df):,}",
    f"- Unclassified (missing market cap): {int((df['marketCapTier'] == 'Unclassified').sum()):,}",
    f"- YTD returns computed for: {int(df['ytdReturnPct'].notna().sum()):,}",
    f"- Data date: {report_date} (source: Yahoo Finance via yfinance)",
    f"- Scan timestamp: {datetime.now(timezone.utc).strftime('%H:%M UTC')}",
    f"- Exchange coverage: NMS={exchange_totals.get('NMS', 0):,}, NGM={exchange_totals.get('NGM', 0):,}, NCM={exchange_totals.get('NCM', 0):,}",
    "",
    "## Sector × Market Cap Matrix",
    markdown_table(matrix_rows, ["Sector", "Mega", "Large", "Mid", "Small", "Micro", "Total"]),
    "",
    "## Sector Metrics",
    markdown_table(sector_metric_rows, ["Sector", "Count", "Total MCap ($B)", "Avg Fwd P/E", "Median MCap ($B)", "Avg YTD %"]),
    "",
    "## Top 10 Sectors by Stock Count",
    *top_10_lines,
    "",
    "## Full Ticker List by Sector",
    "",
]

for sector in sorted(full_df["sector"].dropna().unique()):
    sector_slice = full_df[full_df["sector"] == sector].copy()
    report_lines.append(f"### {clean_text(sector)}")
    report_lines.append("")
    rows = []
    for _, row in sector_slice.iterrows():
        rows.append([
            row["symbol"],
            clean_text(row["company"]),
            clean_text(row["industry"]),
            clean_text(row["marketCapTier"]),
            fmt_billions(row["marketCap"]),
            fmt_price(row["price"]),
            fmt_ratio(row["forwardPE"]),
            fmt_pct(row["ytdReturnPct"]),
        ])
    report_lines.append(
        markdown_table(
            rows,
            ["Ticker", "Company", "Industry", "MCap Tier", "MCap ($B)", "Price", "Fwd P/E", "YTD %"],
        )
    )
    report_lines.append("")

report_lines.extend([
    "## Skipped Tickers",
    f"- Tickers with yfinance info errors: {len(skipped_df):,}",
    f"- See `{skipped_csv_path.name}` for raw error messages.",
    "",
    "## Files",
    f"- `{report_path.name}` — markdown universe report",
    f"- `{full_csv_path.name}` — full ticker-level dataset",
    f"- `{sector_csv_path.name}` — sector metrics",
    f"- `{matrix_csv_path.name}` — sector × market cap matrix",
    f"- `{industry_csv_path.name}` — industry rollup by sector",
    f"- `{summary_json_path.name}` — scan metadata summary",
])

report_path.write_text("\n".join(report_lines), encoding="utf-8")
print(f"Wrote {report_path}")
print(f"Wrote {full_csv_path}")
print(f"Wrote {sector_csv_path}")
print(f"Wrote {matrix_csv_path}")
print(f"Wrote {industry_csv_path}")
print(f"Wrote {summary_json_path}")
print(f"Wrote {skipped_csv_path}")
print("Done")
