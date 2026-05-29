from __future__ import annotations

import concurrent.futures as cf
import csv
import datetime as dt
import math
import time
from collections import defaultdict
from pathlib import Path

import pandas as pd
import yfinance as yf

BASE_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/nasdaq-universe-workspace/iteration-1/eval-2-mega-cap-sectors/with_skill/outputs")
REPORT_DIR = BASE_DIR / "reports"
REPORT_DATE = "2026-05-29"
REPORT_PATH = REPORT_DIR / f"nasdaq-universe-{REPORT_DATE}.md"
TICKERS_CSV = BASE_DIR / f"nasdaq-universe-tickers-{REPORT_DATE}.csv"
SECTORS_CSV = BASE_DIR / f"nasdaq-universe-sectors-{REPORT_DATE}.csv"
SKIPPED_TXT = BASE_DIR / f"nasdaq-universe-skipped-{REPORT_DATE}.txt"

EXCHANGES = ["NMS", "NGM", "NCM"]
SECTORS = [
    "Technology",
    "Healthcare",
    "Financial Services",
    "Consumer Cyclical",
    "Communication Services",
    "Industrials",
    "Consumer Defensive",
    "Energy",
    "Basic Materials",
    "Real Estate",
    "Utilities",
]
TIERS = ["Mega", "Large", "Mid", "Small", "Micro"]

REPORT_DIR.mkdir(parents=True, exist_ok=True)


def cap_tier(mcap: float | None) -> str:
    if not mcap or mcap <= 0:
        return "Unclassified"
    if mcap > 200e9:
        return "Mega"
    if mcap >= 10e9:
        return "Large"
    if mcap >= 2e9:
        return "Mid"
    if mcap >= 300e6:
        return "Small"
    return "Micro"


def safe_float(value):
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def fmt_money(value: float | None) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    if abs(value) >= 1e12:
        return f"${value/1e12:,.2f}T"
    if abs(value) >= 1e9:
        return f"${value/1e9:,.2f}B"
    if abs(value) >= 1e6:
        return f"${value/1e6:,.2f}M"
    return f"${value:,.0f}"


def fmt_billion(value: float | None) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"{value/1e9:,.2f}"


def fmt_price(value: float | None) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"{value:,.2f}"


def fmt_pe(value: float | None) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"{value:.1f}"


def fmt_pct(value: float | None) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    return f"{value:+.1f}%"


def fetch_screen(query, label: str):
    offset = 0
    results = []
    while True:
        attempt = 0
        response = None
        while attempt < 3:
            try:
                response = yf.screen(query, offset=offset, size=250)
                break
            except Exception as exc:
                attempt += 1
                wait = 60 if attempt == 2 else 5
                print(f"screen retry {label} offset={offset} attempt={attempt}: {exc}")
                time.sleep(wait)
        if response is None:
            break
        quotes = response.get("quotes", [])
        if not quotes:
            break
        results.extend(quotes)
        offset += len(quotes)
        if len(quotes) < 250:
            break
        time.sleep(0.2)
    return results


def extract_close_series(data: pd.DataFrame, symbol: str, single_symbol: bool):
    if data is None or data.empty:
        return pd.Series(dtype=float)
    if single_symbol:
        return data.get("Close", pd.Series(dtype=float)).dropna()
    try:
        return data[symbol]["Close"].dropna()
    except Exception:
        return pd.Series(dtype=float)


def bulk_ytd_returns(symbols: list[str]):
    ytd_returns: dict[str, float] = {}
    last_dates: list[pd.Timestamp] = []
    skipped: list[str] = []
    batch_size = 100
    for start in range(0, len(symbols), batch_size):
        batch = symbols[start : start + batch_size]
        data = None
        for attempt in range(3):
            try:
                data = yf.download(
                    tickers=batch if len(batch) > 1 else batch[0],
                    period="ytd",
                    interval="1d",
                    auto_adjust=False,
                    repair=True,
                    progress=False,
                    threads=True,
                    group_by="ticker",
                    timeout=20,
                )
                break
            except Exception as exc:
                wait = 60 if attempt == 1 else 5
                print(f"download retry batch={start//batch_size + 1} attempt={attempt + 1}: {exc}")
                time.sleep(wait)
        single_symbol = len(batch) == 1
        if data is None or data.empty:
            skipped.extend(batch)
            continue
        for symbol in batch:
            close = extract_close_series(data, symbol, single_symbol)
            if close.empty:
                skipped.append(symbol)
                continue
            first = safe_float(close.iloc[0])
            last = safe_float(close.iloc[-1])
            if first and last:
                ytd_returns[symbol] = ((last / first) - 1) * 100
                last_dates.append(close.index[-1])
            else:
                skipped.append(symbol)
        time.sleep(0.25)
    latest_date = max(last_dates).date().isoformat() if last_dates else REPORT_DATE
    return ytd_returns, latest_date, skipped


def fetch_detail(symbol: str):
    ticker = yf.Ticker(symbol)
    info = {}
    try:
        info = ticker.info or {}
    except Exception as exc:
        return symbol, {"error": f"info: {exc}"}

    price = None
    try:
        fast_info = ticker.fast_info
        price = safe_float(fast_info.get("lastPrice"))
    except Exception:
        price = None

    return symbol, {
        "company": info.get("shortName") or info.get("longName"),
        "sector": info.get("sector"),
        "industry": info.get("industry") or "Unknown",
        "market_cap": safe_float(info.get("marketCap")),
        "forward_pe": safe_float(info.get("forwardPE")),
        "country": info.get("country") or "Unknown",
        "price": price or safe_float(info.get("currentPrice")),
    }


print("Step 2: fetching NASDAQ tickers via yfinance screener...")
all_records: dict[str, dict] = {}
scan_counts = defaultdict(int)

for exchange in EXCHANGES:
    for sector in SECTORS:
        query = yf.EquityQuery(
            "and",
            [
                yf.EquityQuery("eq", ["exchange", exchange]),
                yf.EquityQuery("eq", ["sector", sector]),
            ],
        )
        quotes = fetch_screen(query, f"{exchange}-{sector}")
        scan_counts[(exchange, sector)] = len(quotes)
        for quote in quotes:
            symbol = quote.get("symbol")
            if not symbol:
                continue
            existing = all_records.get(symbol, {})
            market_cap = safe_float(quote.get("marketCap"))
            all_records[symbol] = {
                "symbol": symbol,
                "company": quote.get("shortName") or quote.get("longName") or existing.get("company") or symbol,
                "sector": sector,
                "industry": existing.get("industry") or "Unknown",
                "country": existing.get("country") or "Unknown",
                "exchange": quote.get("exchange") or exchange,
                "market_cap": market_cap if market_cap is not None else existing.get("market_cap"),
                "price": safe_float(quote.get("regularMarketPrice")) or existing.get("price"),
                "forward_pe": safe_float(quote.get("forwardPE")) or existing.get("forward_pe"),
            }
        time.sleep(0.1)

print("Step 2b: fetching uncategorized NASDAQ tickers...")
for exchange in EXCHANGES:
    query = yf.EquityQuery("eq", ["exchange", exchange])
    quotes = fetch_screen(query, exchange)
    for quote in quotes:
        symbol = quote.get("symbol")
        if not symbol or symbol in all_records:
            continue
        market_cap = safe_float(quote.get("marketCap"))
        all_records[symbol] = {
            "symbol": symbol,
            "company": quote.get("shortName") or quote.get("longName") or symbol,
            "sector": "Unknown",
            "industry": "Unknown",
            "country": "Unknown",
            "exchange": quote.get("exchange") or exchange,
            "market_cap": market_cap,
            "price": safe_float(quote.get("regularMarketPrice")),
            "forward_pe": safe_float(quote.get("forwardPE")),
        }
    time.sleep(0.1)

all_scanned = sorted(all_records)
print(f"Total unique tickers scanned: {len(all_scanned)}")

print("Step 3: computing YTD returns in bulk...")
ytd_returns, data_date, ytd_skipped = bulk_ytd_returns(all_scanned)

valid_records = {
    symbol: record
    for symbol, record in all_records.items()
    if record.get("market_cap") not in (None, 0)
}

records_by_sector = defaultdict(list)
for record in valid_records.values():
    records_by_sector[record["sector"]].append(record)

detail_symbols: set[str] = {
    symbol for symbol, record in valid_records.items() if (record.get("market_cap") or 0) >= 10e9
}
for sector, items in records_by_sector.items():
    ranked = sorted(items, key=lambda item: item.get("market_cap") or 0, reverse=True)
    detail_symbols.update(item["symbol"] for item in ranked[:20])

detail_symbols = set(detail_symbols)
print(f"Step 3b: detailed metadata lookups for {len(detail_symbols)} high-importance tickers...")

detail_results = {}
detail_skipped = []
detail_list = sorted(detail_symbols)
for start in range(0, len(detail_list), 50):
    batch = detail_list[start : start + 50]
    with cf.ThreadPoolExecutor(max_workers=5) as executor:
        for symbol, payload in executor.map(fetch_detail, batch):
            if payload.get("error"):
                detail_skipped.append(f"{symbol}: {payload['error']}")
                continue
            detail_results[symbol] = payload
    time.sleep(0.5)

for symbol, record in valid_records.items():
    detail = detail_results.get(symbol, {})
    record["company"] = detail.get("company") or record.get("company") or symbol
    record["sector"] = detail.get("sector") or record.get("sector") or "Unknown"
    record["industry"] = detail.get("industry") or record.get("industry") or "Unknown"
    record["country"] = detail.get("country") or record.get("country") or "Unknown"
    record["market_cap"] = detail.get("market_cap") or record.get("market_cap")
    record["forward_pe"] = detail.get("forward_pe") or record.get("forward_pe")
    record["price"] = detail.get("price") or record.get("price")
    record["ytd_return"] = ytd_returns.get(symbol)
    record["tier"] = cap_tier(record.get("market_cap"))

final_records = [
    record for record in valid_records.values() if record.get("market_cap") not in (None, 0)
]
for record in final_records:
    if not record.get("sector"):
        record["sector"] = "Unknown"
    if not record.get("industry"):
        record["industry"] = "Unknown"

sector_buckets = defaultdict(list)
for record in final_records:
    sector_buckets[record["sector"]].append(record)

sector_metrics = []
for sector, items in sector_buckets.items():
    market_caps = sorted((item["market_cap"] for item in items if item.get("market_cap")), reverse=True)
    ytds = [item["ytd_return"] for item in items if item.get("ytd_return") is not None]
    pes = [item["forward_pe"] for item in items if item.get("forward_pe") and 0 < item["forward_pe"] < 500]
    tier_counts = {tier: sum(1 for item in items if item.get("tier") == tier) for tier in TIERS}
    sector_metrics.append({
        "sector": sector,
        "count": len(items),
        "total_market_cap": sum(market_caps),
        "avg_forward_pe": sum(pes) / len(pes) if pes else None,
        "median_market_cap": market_caps[len(market_caps) // 2] if market_caps else None,
        "avg_ytd_return": sum(ytds) / len(ytds) if ytds else None,
        **tier_counts,
    })

sector_metrics.sort(
    key=lambda row: (
        row["Mega"],
        row["avg_ytd_return"] if row["avg_ytd_return"] is not None else -999,
        row["total_market_cap"],
    ),
    reverse=True,
)

mega_leaders = sorted(sector_metrics, key=lambda row: (row["Mega"], row["total_market_cap"]), reverse=True)[:5]
ytd_leaders = [row for row in sorted(sector_metrics, key=lambda row: row["avg_ytd_return"] if row["avg_ytd_return"] is not None else -999, reverse=True) if row["avg_ytd_return"] is not None][:5]
count_leaders = sorted(sector_metrics, key=lambda row: row["count"], reverse=True)[:10]

total_counts = {tier: sum(row[tier] for row in sector_metrics) for tier in TIERS}
total_enriched = len(final_records)

with TICKERS_CSV.open("w", newline="") as handle:
    writer = csv.DictWriter(
        handle,
        fieldnames=["symbol", "company", "sector", "industry", "country", "exchange", "tier", "market_cap", "price", "forward_pe", "ytd_return"],
    )
    writer.writeheader()
    for record in sorted(final_records, key=lambda item: (item["sector"], -(item.get("market_cap") or 0), item["symbol"])):
        writer.writerow({
            "symbol": record["symbol"],
            "company": record.get("company") or record["symbol"],
            "sector": record.get("sector") or "Unknown",
            "industry": record.get("industry") or "Unknown",
            "country": record.get("country") or "Unknown",
            "exchange": record.get("exchange") or "Unknown",
            "tier": record.get("tier") or "Unclassified",
            "market_cap": record.get("market_cap"),
            "price": record.get("price"),
            "forward_pe": record.get("forward_pe"),
            "ytd_return": record.get("ytd_return"),
        })

with SECTORS_CSV.open("w", newline="") as handle:
    writer = csv.DictWriter(
        handle,
        fieldnames=["sector", "count", "total_market_cap", "avg_forward_pe", "median_market_cap", "avg_ytd_return", "Mega", "Large", "Mid", "Small", "Micro"],
    )
    writer.writeheader()
    for row in sector_metrics:
        writer.writerow(row)

skipped_lines = []
for symbol in sorted(set(ytd_skipped)):
    if symbol not in valid_records:
        skipped_lines.append(f"{symbol}: missing market cap and no YTD history")
    elif symbol not in ytd_returns:
        skipped_lines.append(f"{symbol}: no YTD history returned")
for item in detail_skipped:
    skipped_lines.append(item)
with SKIPPED_TXT.open("w") as handle:
    handle.write("\n".join(sorted(set(skipped_lines))) + ("\n" if skipped_lines else ""))

scan_timestamp = dt.datetime.now(dt.UTC).strftime("%H:%M UTC")

lines = [
    f"# NASDAQ Universe Map — {REPORT_DATE}",
    "",
    "## Summary",
    f"- Total tickers scanned: {len(all_scanned)}",
    f"- Successfully enriched: {total_enriched}",
    f"- Data date: {data_date} (source: Yahoo Finance via yfinance)",
    f"- Scan timestamp: {scan_timestamp}",
    f"- Mega-cap leaders by sector: {', '.join(f\"{row['sector']} ({row['Mega']})\" for row in mega_leaders[:3])}",
    f"- Best average YTD sectors: {', '.join(f\"{row['sector']} ({fmt_pct(row['avg_ytd_return'])})\" for row in ytd_leaders[:3])}",
    "",
    "## Sector × Market Cap Matrix",
    "| Sector | Mega | Large | Mid | Small | Micro | Total |",
    "|---|---|---|---|---|---|---|",
]

for row in sector_metrics:
    lines.append(
        f"| {row['sector']} | {row['Mega']} | {row['Large']} | {row['Mid']} | {row['Small']} | {row['Micro']} | {row['count']} |"
    )
lines.append(
    f"| **Total** | **{total_counts['Mega']}** | **{total_counts['Large']}** | **{total_counts['Mid']}** | **{total_counts['Small']}** | **{total_counts['Micro']}** | **{total_enriched}** |"
)

lines += [
    "",
    "## Sector Metrics",
    "| Sector | Count | Total MCap | Avg Fwd P/E | Median MCap | Avg YTD % |",
    "|---|---|---|---|---|---|",
]
for row in sector_metrics:
    lines.append(
        f"| {row['sector']} | {row['count']} | {fmt_money(row['total_market_cap'])} | {fmt_pe(row['avg_forward_pe'])} | {fmt_money(row['median_market_cap'])} | {fmt_pct(row['avg_ytd_return'])} |"
    )

lines += ["", "## Top 10 Sectors by Stock Count"]
for index, row in enumerate(count_leaders, start=1):
    pct_of_total = (row["count"] / total_enriched * 100) if total_enriched else 0
    lines.append(f"{index}. **{row['sector']}** — {row['count']} stocks ({pct_of_total:.1f}% of total)")

lines += ["", "## Full Ticker List by Sector", ""]
for row in sector_metrics:
    sector = row["sector"]
    lines += [
        f"### {sector}",
        "| Ticker | Company | Industry | MCap Tier | MCap ($B) | Price | Fwd P/E | YTD % |",
        "|---|---|---|---|---|---|---|---|",
    ]
    sector_records = sorted(sector_buckets[sector], key=lambda item: item.get("market_cap") or 0, reverse=True)
    for record in sector_records:
        lines.append(
            f"| {record['symbol']} | {str(record.get('company') or record['symbol']).replace('|', '/')} | {str(record.get('industry') or 'Unknown').replace('|', '/')} | {record.get('tier') or 'Unclassified'} | {fmt_billion(record.get('market_cap'))} | {fmt_price(record.get('price'))} | {fmt_pe(record.get('forward_pe'))} | {fmt_pct(record.get('ytd_return'))} |"
        )
    lines.append("")

lines += ["## Skipped Tickers", ""]
if skipped_lines:
    for item in sorted(set(skipped_lines)):
        lines.append(f"- {item}")
else:
    lines.append("- None")

lines += [
    "",
    "Research/educational output only. Not financial advice. Data sourced from Yahoo Finance via yfinance.",
]

REPORT_PATH.write_text("\n".join(lines) + "\n")
print(f"Report written to {REPORT_PATH}")
print(f"Ticker CSV written to {TICKERS_CSV}")
print(f"Sector CSV written to {SECTORS_CSV}")
print(f"Skipped log written to {SKIPPED_TXT}")

print("Top mega-cap sectors:")
for row in mega_leaders:
    print(row["sector"], row["Mega"], fmt_pct(row["avg_ytd_return"]))

print("Top YTD sectors:")
for row in ytd_leaders:
    print(row["sector"], fmt_pct(row["avg_ytd_return"]), row["Mega"])
