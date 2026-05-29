from __future__ import annotations

import csv
import datetime as dt
import math
import os
import time
from collections import defaultdict
from statistics import median

import pandas as pd
import yfinance as yf

OUT_DIR = "/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/nasdaq-universe-workspace/iteration-1/eval-2-mega-cap-sectors/without_skill/outputs"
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
PAGE_SIZE = 250
PAGE_DELAY = 0.15
MEGA_CAP_THRESHOLD = 200e9


def cap_tier(market_cap: float | None) -> str:
    if not market_cap:
        return "Unknown"
    if market_cap > 200e9:
        return "Mega"
    if market_cap > 10e9:
        return "Large"
    if market_cap > 2e9:
        return "Mid"
    if market_cap > 300e6:
        return "Small"
    return "Micro"


def safe_float(value):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def fmt_money(value: float | None) -> str:
    if value is None:
        return "N/A"
    if abs(value) >= 1e12:
        return f"${value / 1e12:,.2f}T"
    if abs(value) >= 1e9:
        return f"${value / 1e9:,.1f}B"
    if abs(value) >= 1e6:
        return f"${value / 1e6:,.1f}M"
    return f"${value:,.0f}"


def fmt_pct(value: float | None) -> str:
    return "N/A" if value is None else f"{value:+.1f}%"


def fetch_universe():
    stocks = {}
    scan_log = []
    for exchange in EXCHANGES:
        for sector in SECTORS:
            query = yf.EquityQuery(
                "and",
                [
                    yf.EquityQuery("eq", ["exchange", exchange]),
                    yf.EquityQuery("eq", ["sector", sector]),
                ],
            )
            offset = 0
            page_count = 0
            total = None
            while True:
                try:
                    result = yf.screen(query, offset=offset, size=PAGE_SIZE)
                except Exception as exc:
                    scan_log.append({
                        "exchange": exchange,
                        "sector": sector,
                        "offset": offset,
                        "error": str(exc),
                    })
                    break
                total = result.get("total", total)
                quotes = result.get("quotes", [])
                if not quotes:
                    break
                for quote in quotes:
                    symbol = quote.get("symbol")
                    if not symbol or symbol in stocks:
                        continue
                    market_cap = safe_float(quote.get("marketCap"))
                    stocks[symbol] = {
                        "symbol": symbol,
                        "name": quote.get("shortName") or quote.get("longName") or symbol,
                        "sector": sector,
                        "exchange": exchange,
                        "market_cap": market_cap,
                        "market_cap_tier": cap_tier(market_cap),
                        "price": safe_float(quote.get("regularMarketPrice")),
                        "forward_pe": safe_float(quote.get("forwardPE")),
                    }
                page_count += len(quotes)
                offset += len(quotes)
                if len(quotes) < PAGE_SIZE:
                    break
                time.sleep(PAGE_DELAY)
            scan_log.append({
                "exchange": exchange,
                "sector": sector,
                "rows": page_count,
                "total": total,
                "error": "",
            })
    return stocks, scan_log


def batch(items, size):
    for idx in range(0, len(items), size):
        yield items[idx : idx + size]


def compute_ytd_returns(symbols: list[str]) -> dict[str, float | None]:
    returns = {symbol: None for symbol in symbols}
    for chunk in batch(symbols, 50):
        data = yf.download(
            tickers=chunk,
            period="ytd",
            interval="1d",
            auto_adjust=True,
            progress=False,
            group_by="ticker",
            threads=True,
        )
        if not isinstance(data, pd.DataFrame) or data.empty:
            continue
        if len(chunk) == 1:
            symbol = chunk[0]
            closes = data.get("Close")
            if closes is not None:
                closes = closes.dropna()
                if len(closes) >= 2:
                    returns[symbol] = (float(closes.iloc[-1]) / float(closes.iloc[0]) - 1.0) * 100.0
            continue
        for symbol in chunk:
            if symbol not in data.columns.get_level_values(0):
                continue
            closes = data[symbol]["Close"].dropna()
            if len(closes) >= 2:
                returns[symbol] = (float(closes.iloc[-1]) / float(closes.iloc[0]) - 1.0) * 100.0
        time.sleep(0.1)
    return returns


def weighted_average(rows):
    weighted = [(row["market_cap"], row["ytd_return_pct"]) for row in rows if row["market_cap"] and row["ytd_return_pct"] is not None]
    if not weighted:
        return None
    total_weight = sum(weight for weight, _ in weighted)
    return sum(weight * value for weight, value in weighted) / total_weight if total_weight else None


def summarize_sector(rows):
    ytd_values = [row["ytd_return_pct"] for row in rows if row["ytd_return_pct"] is not None]
    best = max((row for row in rows if row["ytd_return_pct"] is not None), key=lambda row: row["ytd_return_pct"], default=None)
    return {
        "mega_cap_count": len(rows),
        "mega_cap_total_mcap": sum(row["market_cap"] or 0 for row in rows),
        "mega_cap_avg_ytd_pct": sum(ytd_values) / len(ytd_values) if ytd_values else None,
        "mega_cap_median_ytd_pct": median(ytd_values) if ytd_values else None,
        "mega_cap_weighted_ytd_pct": weighted_average(rows),
        "best_mega_cap": best["symbol"] if best else "N/A",
        "best_mega_cap_ytd_pct": best["ytd_return_pct"] if best else None,
    }


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    today = dt.date.today().isoformat()
    timestamp_utc = dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M UTC")

    universe, scan_log = fetch_universe()
    universe_rows = sorted(universe.values(), key=lambda row: (row["sector"], -(row["market_cap"] or 0), row["symbol"]))
    mega_caps = [row for row in universe_rows if (row["market_cap"] or 0) > MEGA_CAP_THRESHOLD]

    ytd_returns = compute_ytd_returns([row["symbol"] for row in mega_caps])
    for row in mega_caps:
        row["ytd_return_pct"] = ytd_returns.get(row["symbol"])
        row["market_cap_billions"] = round((row["market_cap"] or 0) / 1e9, 2) if row["market_cap"] else None

    sector_totals = defaultdict(int)
    for row in universe_rows:
        sector_totals[row["sector"]] += 1

    mega_by_sector = defaultdict(list)
    for row in mega_caps:
        mega_by_sector[row["sector"]].append(row)

    sector_summary = []
    for sector, rows in mega_by_sector.items():
        summary = summarize_sector(rows)
        summary.update(
            {
                "sector": sector,
                "sector_total_tickers": sector_totals[sector],
                "mega_cap_share_of_sector_pct": (len(rows) / sector_totals[sector]) * 100 if sector_totals[sector] else None,
            }
        )
        sector_summary.append(summary)

    sector_summary.sort(key=lambda row: (-row["mega_cap_count"], -(row["mega_cap_weighted_ytd_pct"] or -10_000), row["sector"]))
    mega_caps.sort(key=lambda row: (row["sector"], -(row["market_cap"] or 0), row["symbol"]))

    sector_csv_rows = []
    for row in sector_summary:
        sector_csv_rows.append(
            {
                "sector": row["sector"],
                "mega_cap_count": row["mega_cap_count"],
                "sector_total_tickers": row["sector_total_tickers"],
                "mega_cap_share_of_sector_pct": round(row["mega_cap_share_of_sector_pct"], 2) if row["mega_cap_share_of_sector_pct"] is not None else None,
                "mega_cap_total_mcap": round(row["mega_cap_total_mcap"], 2),
                "mega_cap_total_mcap_billions": round(row["mega_cap_total_mcap"] / 1e9, 2),
                "mega_cap_weighted_ytd_pct": round(row["mega_cap_weighted_ytd_pct"], 2) if row["mega_cap_weighted_ytd_pct"] is not None else None,
                "mega_cap_avg_ytd_pct": round(row["mega_cap_avg_ytd_pct"], 2) if row["mega_cap_avg_ytd_pct"] is not None else None,
                "mega_cap_median_ytd_pct": round(row["mega_cap_median_ytd_pct"], 2) if row["mega_cap_median_ytd_pct"] is not None else None,
                "best_mega_cap": row["best_mega_cap"],
                "best_mega_cap_ytd_pct": round(row["best_mega_cap_ytd_pct"], 2) if row["best_mega_cap_ytd_pct"] is not None else None,
            }
        )

    mega_csv_rows = []
    for row in mega_caps:
        mega_csv_rows.append(
            {
                "symbol": row["symbol"],
                "name": row["name"],
                "sector": row["sector"],
                "exchange": row["exchange"],
                "market_cap": round(row["market_cap"], 2) if row["market_cap"] is not None else None,
                "market_cap_billions": row["market_cap_billions"],
                "price": row["price"],
                "forward_pe": row["forward_pe"],
                "ytd_return_pct": round(row["ytd_return_pct"], 2) if row["ytd_return_pct"] is not None else None,
            }
        )

    write_csv(
        os.path.join(OUT_DIR, "sector_mega_cap_summary.csv"),
        sector_csv_rows,
        [
            "sector",
            "mega_cap_count",
            "sector_total_tickers",
            "mega_cap_share_of_sector_pct",
            "mega_cap_total_mcap",
            "mega_cap_total_mcap_billions",
            "mega_cap_weighted_ytd_pct",
            "mega_cap_avg_ytd_pct",
            "mega_cap_median_ytd_pct",
            "best_mega_cap",
            "best_mega_cap_ytd_pct",
        ],
    )
    write_csv(
        os.path.join(OUT_DIR, "mega_cap_constituents.csv"),
        mega_csv_rows,
        [
            "symbol",
            "name",
            "sector",
            "exchange",
            "market_cap",
            "market_cap_billions",
            "price",
            "forward_pe",
            "ytd_return_pct",
        ],
    )
    write_csv(
        os.path.join(OUT_DIR, "scan_log.csv"),
        scan_log,
        ["exchange", "sector", "offset", "rows", "total", "error"],
    )

    top_by_count = sorted(sector_summary, key=lambda row: (-row["mega_cap_count"], row["sector"]))
    top_by_ytd = sorted(
        sector_summary,
        key=lambda row: (-(row["mega_cap_weighted_ytd_pct"] if row["mega_cap_weighted_ytd_pct"] is not None else -10_000), -row["mega_cap_count"], row["sector"]),
    )

    lines = [
        f"# NASDAQ sectors with the most mega-cap stocks — {today}",
        "",
        "> Research/educational output only. Not financial advice.",
        f"> Source: Yahoo Finance via yfinance | Data date: {today} | Generated: {timestamp_utc}",
        "",
        "## What stands out",
        "",
    ]

    if top_by_count:
        leader = top_by_count[0]
        lines.append(
            f"- **Most mega-cap-heavy sector:** {leader['sector']} with **{leader['mega_cap_count']}** NASDAQ-listed mega-cap tickers."
        )
    if top_by_ytd:
        ytd_leader = top_by_ytd[0]
        lines.append(
            f"- **Best cap-weighted mega-cap YTD performance:** {ytd_leader['sector']} at **{fmt_pct(ytd_leader['mega_cap_weighted_ytd_pct'])}**."
        )
    if len(top_by_ytd) > 1:
        runner_up = top_by_ytd[1]
        lines.append(
            f"- **Runner-up YTD sector:** {runner_up['sector']} at **{fmt_pct(runner_up['mega_cap_weighted_ytd_pct'])}**."
        )
    lines += [
        f"- **Mega-cap threshold used:** market cap > **$200B**.",
        f"- **Universe scanned:** {len(universe_rows):,} NASDAQ tickers across NMS, NGM, and NCM. YTD returns were computed from adjusted close history for the **{len(mega_caps)}** mega-cap tickers found.",
        "",
        "## Sector ranking — mega-cap count and YTD",
        "",
        "| Rank | Sector | Mega-cap tickers | Sector tickers | Mega-cap share | Mega-cap total mcap | Cap-weighted mega-cap YTD | Equal-weight mega-cap YTD | Median mega-cap YTD | Best mega-cap |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]

    for idx, row in enumerate(sector_summary, 1):
        lines.append(
            f"| {idx} | {row['sector']} | {row['mega_cap_count']} | {row['sector_total_tickers']} | {row['mega_cap_share_of_sector_pct']:.1f}% | {fmt_money(row['mega_cap_total_mcap'])} | {fmt_pct(row['mega_cap_weighted_ytd_pct'])} | {fmt_pct(row['mega_cap_avg_ytd_pct'])} | {fmt_pct(row['mega_cap_median_ytd_pct'])} | {row['best_mega_cap']} ({fmt_pct(row['best_mega_cap_ytd_pct'])}) |"
        )

    lines += [
        "",
        "## Mega-cap constituents",
        "",
        "| Sector | Ticker | Company | Market cap | YTD | Price | Fwd P/E |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for row in mega_caps:
        price = f"${row['price']:,.2f}" if row['price'] is not None else "N/A"
        fwd_pe = f"{row['forward_pe']:.1f}" if row['forward_pe'] is not None else "N/A"
        lines.append(
            f"| {row['sector']} | {row['symbol']} | {row['name']} | {fmt_money(row['market_cap'])} | {fmt_pct(row['ytd_return_pct'])} | {price} | {fwd_pe} |"
        )

    lines += [
        "",
        "## Method",
        "",
        "1. Pulled NASDAQ-listed equities from Yahoo Finance's screener for NMS, NGM, and NCM, grouped by sector.",
        "2. Classified mega caps as market cap greater than $200B.",
        "3. Computed YTD return for each mega-cap ticker from yfinance adjusted close history (`history/download(period=\"ytd\")`).",
        "4. Ranked sectors by mega-cap ticker count; YTD performance is shown as both market-cap-weighted and equal-weight averages of those mega-cap constituents.",
        "",
        "## Output files",
        "",
        "- `sector_mega_cap_summary.csv`",
        "- `mega_cap_constituents.csv`",
        "- `scan_log.csv`",
    ]

    with open(os.path.join(OUT_DIR, "mega_cap_sector_report.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")

    print(f"Universe rows: {len(universe_rows)}")
    print(f"Mega-cap rows: {len(mega_caps)}")
    print(f"Wrote: {OUT_DIR}")


if __name__ == "__main__":
    main()
