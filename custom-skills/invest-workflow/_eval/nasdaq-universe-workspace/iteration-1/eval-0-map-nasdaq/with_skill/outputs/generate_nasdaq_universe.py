from __future__ import annotations

import csv
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import yfinance as yf
from yfinance import EquityQuery

OUTPUT_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/nasdaq-universe-workspace/iteration-1/eval-0-map-nasdaq/with_skill/outputs")
REPORT_DIR = OUTPUT_DIR / "reports"
REPORT_DATE = "2026-05-29"
EXCHANGES = ["NMS", "NGM", "NCM"]
TARGET_ENRICHED = 180
MAX_CANDIDATES_TO_TRY = 900
MARKET_CAP_TIERS = ["Mega", "Large", "Mid", "Small", "Micro"]
TIER_QUOTAS = {
    "Mega": 25,
    "Large": 55,
    "Mid": 45,
    "Small": 35,
    "Micro": 20,
}


def classify_market_cap(market_cap: float | int | None) -> str | None:
    if market_cap is None or market_cap <= 0:
        return None
    if market_cap > 200_000_000_000:
        return "Mega"
    if market_cap >= 10_000_000_000:
        return "Large"
    if market_cap >= 2_000_000_000:
        return "Mid"
    if market_cap >= 300_000_000:
        return "Small"
    return "Micro"


def fetch_exchange_quotes(exchange: str) -> list[dict[str, Any]]:
    all_quotes: list[dict[str, Any]] = []
    offset = 0
    retry_count = 0
    while True:
        query = EquityQuery("eq", ["exchange", exchange])
        try:
            response = yf.screen(query, offset=offset, size=250, sortField="ticker", sortAsc=True)
        except Exception as exc:
            message = str(exc).lower()
            if ("too many requests" in message or "rate limit" in message or "429" in message) and retry_count < 5:
                retry_count += 1
                time.sleep(60 * retry_count)
                continue
            raise
        retry_count = 0
        quotes = response.get("quotes", [])
        if not quotes:
            break
        all_quotes.extend(quotes)
        offset += len(quotes)
        if len(quotes) < 250:
            break
        time.sleep(0.5)
    return all_quotes


def compute_ytd_return(ticker: yf.Ticker) -> float | None:
    try:
        hist = ticker.history(period="ytd", auto_adjust=False)
    except Exception:
        return None
    if hist is None or hist.empty or "Close" not in hist.columns:
        return None
    closes = hist["Close"].dropna()
    if len(closes) < 2:
        return None
    start = float(closes.iloc[0])
    end = float(closes.iloc[-1])
    if start == 0:
        return None
    return ((end / start) - 1.0) * 100.0


def safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except Exception:
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def enrich_ticker(quote: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    symbol = quote.get("symbol")
    if not symbol:
        return None, {"ticker": "", "reason": "Missing symbol in screener quote"}

    last_error = "Unknown enrichment failure"
    for attempt in range(1, 4):
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info or {}
            market_cap = info.get("marketCap") or quote.get("marketCap")
            market_cap = safe_float(market_cap)
            if not market_cap or market_cap <= 0:
                return None, {"ticker": symbol, "reason": "Missing market cap"}

            try:
                fast_info = ticker.fast_info
            except Exception:
                fast_info = {}

            price = safe_float(getattr(fast_info, "get", lambda *_: None)("lastPrice"))
            if price is None:
                price = safe_float(info.get("currentPrice"))
            if price is None:
                price = safe_float(quote.get("regularMarketPrice"))

            forward_pe = safe_float(info.get("forwardPE"))
            if forward_pe is None:
                forward_pe = safe_float(quote.get("forwardPE"))

            ytd_return = compute_ytd_return(ticker)
            sector = (info.get("sector") or "Unknown").strip() or "Unknown"
            industry = (info.get("industry") or "Unknown").strip() or "Unknown"
            country = (info.get("country") or "Unknown").strip() or "Unknown"
            company = (
                info.get("shortName")
                or info.get("longName")
                or quote.get("shortName")
                or quote.get("longName")
                or symbol
            )

            enriched = {
                "ticker": symbol,
                "company": company,
                "sector": sector,
                "industry": industry,
                "country": country,
                "exchange": quote.get("exchange") or "Unknown",
                "market_cap": market_cap,
                "market_cap_tier": classify_market_cap(market_cap) or "Unclassified",
                "price": price,
                "forward_pe": forward_pe,
                "ytd_return": ytd_return,
            }
            return enriched, None
        except Exception as exc:
            last_error = str(exc).strip() or exc.__class__.__name__
            lower = last_error.lower()
            if "too many requests" in lower or "rate limit" in lower or "429" in lower:
                time.sleep(60)
            else:
                time.sleep(min(3 * attempt, 10))
    return None, {"ticker": symbol, "reason": last_error}


def fmt_billions(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value / 1_000_000_000:,.1f}"


def fmt_total_cap(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    if value >= 1_000_000_000_000:
        return f"${value / 1_000_000_000_000:,.2f}T"
    return f"${value / 1_000_000_000:,.1f}B"


def fmt_number(value: float | None, decimals: int = 1) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value:,.{decimals}f}"


def fmt_pct(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value:+.1f}%"


def markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    header_line = "| " + " | ".join(headers) + " |"
    sep_line = "|" + "|".join(["---"] * len(headers)) + "|"
    body = ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join([header_line, sep_line, *body])


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    exchange_quotes: dict[str, list[dict[str, Any]]] = {}
    combined: dict[str, dict[str, Any]] = {}
    exchange_counts: dict[str, int] = {}

    for exchange in EXCHANGES:
        quotes = fetch_exchange_quotes(exchange)
        exchange_quotes[exchange] = quotes
        exchange_counts[exchange] = len(quotes)
        for quote in quotes:
            symbol = quote.get("symbol")
            if not symbol:
                continue
            if symbol not in combined:
                combined[symbol] = quote

    all_quotes = list(combined.values())
    all_quotes.sort(
        key=lambda q: (
            safe_float(q.get("marketCap")) or 0,
            safe_float(q.get("regularMarketVolume")) or 0,
            q.get("symbol") or "",
        ),
        reverse=True,
    )

    raw_quotes_path = OUTPUT_DIR / "nasdaq_screen_quotes.json"
    raw_quotes_path.write_text(json.dumps(all_quotes, indent=2), encoding="utf-8")

    metadata = {
        "report_date": REPORT_DATE,
        "scan_timestamp_utc": datetime.now(timezone.utc).strftime("%H:%M UTC"),
        "exchange_counts": exchange_counts,
        "total_unique_tickers_scanned": len(all_quotes),
        "target_enriched": TARGET_ENRICHED,
        "max_candidates_to_try": MAX_CANDIDATES_TO_TRY,
        "tier_quotas": TIER_QUOTAS,
        "yfinance_version": getattr(yf, "__version__", "unknown"),
    }
    (OUTPUT_DIR / "scan_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    enriched_rows: list[dict[str, Any]] = []
    skipped_rows: list[dict[str, str]] = []
    used_symbols: set[str] = set()
    processed_count = 0

    tier_candidates: dict[str, list[dict[str, Any]]] = {tier: [] for tier in MARKET_CAP_TIERS}
    unclassified_candidates: list[dict[str, Any]] = []
    for quote in all_quotes:
        candidate_tier = classify_market_cap(safe_float(quote.get("marketCap")))
        if candidate_tier in tier_candidates:
            tier_candidates[candidate_tier].append(quote)
        else:
            unclassified_candidates.append(quote)

    for tier in MARKET_CAP_TIERS:
        successes = 0
        for quote in tier_candidates[tier]:
            symbol = quote.get("symbol")
            if not symbol or symbol in used_symbols:
                continue
            used_symbols.add(symbol)
            processed_count += 1
            enriched, skipped = enrich_ticker(quote)
            if enriched is not None:
                enriched_rows.append(enriched)
                successes += 1
            if skipped is not None:
                skipped_rows.append(skipped)
            if processed_count % 25 == 0:
                time.sleep(0.75)
            if successes >= TIER_QUOTAS[tier] or len(enriched_rows) >= TARGET_ENRICHED or processed_count >= MAX_CANDIDATES_TO_TRY:
                break
        if len(enriched_rows) >= TARGET_ENRICHED or processed_count >= MAX_CANDIDATES_TO_TRY:
            break

    if len(enriched_rows) < TARGET_ENRICHED and processed_count < MAX_CANDIDATES_TO_TRY:
        leftover_candidates = [
            quote for quote in [*all_quotes, *unclassified_candidates]
            if quote.get("symbol") and quote.get("symbol") not in used_symbols
        ]
        for quote in leftover_candidates:
            symbol = quote.get("symbol")
            if not symbol:
                continue
            used_symbols.add(symbol)
            processed_count += 1
            enriched, skipped = enrich_ticker(quote)
            if enriched is not None:
                enriched_rows.append(enriched)
            if skipped is not None:
                skipped_rows.append(skipped)
            if processed_count % 25 == 0:
                time.sleep(0.75)
            if len(enriched_rows) >= TARGET_ENRICHED or processed_count >= MAX_CANDIDATES_TO_TRY:
                break

    enriched_df = pd.DataFrame(enriched_rows)
    skipped_df = pd.DataFrame(skipped_rows)
    if skipped_df.empty:
        skipped_df = pd.DataFrame(columns=["ticker", "reason"])

    if enriched_df.empty:
        raise RuntimeError("No tickers were successfully enriched.")

    enriched_df = enriched_df.sort_values(["sector", "market_cap", "ticker"], ascending=[True, False, True]).reset_index(drop=True)
    enriched_df.to_csv(OUTPUT_DIR / "enriched_tickers.csv", index=False)
    skipped_df.to_csv(OUTPUT_DIR / "skipped_tickers.csv", index=False)

    matrix = pd.crosstab(enriched_df["sector"], enriched_df["market_cap_tier"])
    for col in MARKET_CAP_TIERS:
        if col not in matrix.columns:
            matrix[col] = 0
    matrix = matrix[MARKET_CAP_TIERS]
    matrix["Total"] = matrix.sum(axis=1)
    matrix = matrix.sort_values("Total", ascending=False)
    total_row = {col: int(matrix[col].sum()) for col in [*MARKET_CAP_TIERS, "Total"]}

    sector_metrics = (
        enriched_df.groupby("sector", dropna=False)
        .agg(
            Count=("ticker", "count"),
            TotalMCap=("market_cap", "sum"),
            AvgFwdPE=("forward_pe", "mean"),
            MedianMCap=("market_cap", "median"),
            AvgYTD=("ytd_return", "mean"),
        )
        .sort_values(["Count", "TotalMCap"], ascending=[False, False])
    )

    summary_lines = [
        f"- Total tickers scanned: {len(all_quotes):,}",
        f"- Successfully enriched: {len(enriched_df):,}",
        f"- Data date: {REPORT_DATE} (source: Yahoo Finance via yfinance)",
        f"- Scan timestamp: {metadata['scan_timestamp_utc']}",
    ]

    matrix_rows: list[list[Any]] = []
    for sector, row in matrix.iterrows():
        matrix_rows.append([
            sector,
            int(row["Mega"]),
            int(row["Large"]),
            int(row["Mid"]),
            int(row["Small"]),
            int(row["Micro"]),
            int(row["Total"]),
        ])
    matrix_rows.append([
        "**Total**",
        total_row["Mega"],
        total_row["Large"],
        total_row["Mid"],
        total_row["Small"],
        total_row["Micro"],
        total_row["Total"],
    ])

    metrics_rows: list[list[Any]] = []
    for sector, row in sector_metrics.iterrows():
        metrics_rows.append([
            sector,
            int(row["Count"]),
            fmt_total_cap(row["TotalMCap"]),
            fmt_number(row["AvgFwdPE"], 1),
            fmt_total_cap(row["MedianMCap"]),
            fmt_pct(row["AvgYTD"]),
        ])

    top_10_lines = []
    total_enriched = len(enriched_df)
    for rank, (sector, row) in enumerate(sector_metrics.head(10).iterrows(), start=1):
        pct = (float(row["Count"]) / total_enriched) * 100.0
        top_10_lines.append(f"{rank}. {sector} — {int(row['Count'])} ({pct:.1f}% of enriched universe)")

    sector_sections: list[str] = []
    for sector in sorted(enriched_df["sector"].unique()):
        sector_df = enriched_df[enriched_df["sector"] == sector].sort_values(["market_cap", "ticker"], ascending=[False, True])
        rows = []
        for _, rec in sector_df.iterrows():
            rows.append([
                rec["ticker"],
                rec["company"],
                rec["industry"],
                rec["market_cap_tier"],
                fmt_billions(rec["market_cap"]),
                fmt_number(rec["price"], 2),
                fmt_number(rec["forward_pe"], 1),
                fmt_pct(rec["ytd_return"]),
            ])
        sector_sections.append(
            "\n".join([
                f"### {sector}",
                markdown_table(
                    ["Ticker", "Company", "Industry", "MCap Tier", "MCap ($B)", "Price", "Fwd P/E", "YTD %"],
                    rows,
                ),
            ])
        )

    skipped_section = "None"
    if not skipped_df.empty:
        preview_rows = skipped_df.head(50).fillna("").values.tolist()
        skipped_section = markdown_table(["Ticker", "Reason"], preview_rows)

    report = "\n\n".join([
        f"# NASDAQ Universe Map — {REPORT_DATE}",
        "## Summary\n" + "\n".join(summary_lines),
        "## Sector × Market Cap Matrix\n" + markdown_table(["Sector", "Mega", "Large", "Mid", "Small", "Micro", "Total"], matrix_rows),
        "## Sector Metrics\n" + markdown_table(["Sector", "Count", "Total MCap", "Avg Fwd P/E", "Median MCap", "Avg YTD %"], metrics_rows),
        "## Top 10 Sectors by Stock Count\n" + "\n".join(top_10_lines),
        "## Full Ticker List by Sector\n" + "\n\n".join(sector_sections),
        "## Skipped Tickers\n" + skipped_section,
    ]) + "\n"

    report_path = REPORT_DIR / f"nasdaq-universe-{REPORT_DATE}.md"
    report_path.write_text(report, encoding="utf-8")

    csv_preview = OUTPUT_DIR / "exchange_counts.csv"
    with csv_preview.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["exchange", "ticker_count"])
        for exchange, count in exchange_counts.items():
            writer.writerow([exchange, count])

    print(json.dumps({
        "total_scanned": len(all_quotes),
        "enriched": len(enriched_df),
        "skipped": len(skipped_df),
        "report": str(report_path),
    }, indent=2))


if __name__ == "__main__":
    main()
