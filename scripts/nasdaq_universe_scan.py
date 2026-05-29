"""
NASDAQ Universe Scanner  v2
Fast scan using sector-based EquityQuery — no ticker.info loop.
Covers NMS + NGM + NCM for 11 GICS sectors.
"""

import yfinance as yf
import time, datetime, os, json
from collections import defaultdict

# ── Config ───────────────────────────────────────────────────────────────────
REPORT_DIR  = os.path.join(os.path.dirname(__file__), "..", "reports")
TODAY       = datetime.date.today().strftime("%Y-%m-%d")
REPORT_PATH = os.path.join(REPORT_DIR, f"nasdaq-universe-{TODAY}.md")
EXCHANGES   = ["NMS", "NGM", "NCM"]
SECTORS     = [
    "Technology", "Healthcare", "Financial Services", "Consumer Cyclical",
    "Communication Services", "Industrials", "Consumer Defensive",
    "Energy", "Basic Materials", "Real Estate", "Utilities",
]
PAGE_DELAY  = 0.2   # seconds between screener pages
os.makedirs(REPORT_DIR, exist_ok=True)

# ── Helpers ───────────────────────────────────────────────────────────────────
def cap_tier(mcap):
    if not mcap: return "Unknown"
    if mcap > 200e9: return "Mega"
    if mcap >  10e9: return "Large"
    if mcap >   2e9: return "Mid"
    if mcap > 300e6: return "Small"
    return "Micro"

def fmt_mcap(v):
    if not v: return "N/A"
    if v >= 1e12: return f"${v/1e12:.2f}T"
    if v >= 1e9:  return f"${v/1e9:.2f}B"
    return f"${v/1e6:.0f}M"

def pct(v):
    return f"{v:+.1f}%" if v is not None else "N/A"

def pe_str(v):
    try:    return f"{float(v):.1f}" if v else "N/A"
    except: return "N/A"

def safe_float(v):
    try:    return float(v)
    except: return None

# ── Step 2+3: Fetch tickers per exchange × sector ────────────────────────────
print("📡  Fetching NASDAQ tickers by sector …\n")
print(f"{'Exchange':<8}  {'Sector':<30}  {'Count':>6}  {'Total':>6}")
print("-" * 60)

all_stocks  = {}   # symbol → dict
sector_exch_counts = defaultdict(lambda: defaultdict(int))

for exch in EXCHANGES:
    for sector in SECTORS:
        eq = yf.EquityQuery("and", [
            yf.EquityQuery("eq", ["exchange", exch]),
            yf.EquityQuery("eq", ["sector",   sector]),
        ])
        offset, page_count = 0, 0
        while True:
            try:
                result = yf.screen(eq, offset=offset, size=250)
                quotes = result.get("quotes", [])
                total  = result.get("total", 0)
            except Exception as e:
                print(f"   ⚠️  {exch}/{sector} offset {offset}: {e}")
                break
            if not quotes:
                break

            for q in quotes:
                sym = q.get("symbol", "")
                if not sym or sym in all_stocks:
                    continue
                mcap    = safe_float(q.get("marketCap"))
                price   = safe_float(q.get("regularMarketPrice"))
                fwd_pe  = safe_float(q.get("forwardPE"))
                ytd_pct = safe_float(q.get("ytdReturn"))  # for ETFs; may be None
                # Use 52wk % as proxy for YTD if ytdReturn missing
                wk52_pct = safe_float(q.get("fiftyTwoWeekChangePercent"))
                avg_vol  = safe_float(q.get("averageDailyVolume3Month"))

                all_stocks[sym] = {
                    "symbol":    sym,
                    "name":      q.get("shortName") or q.get("longName") or sym,
                    "sector":    sector,
                    "exchange":  exch,
                    "mcap":      mcap,
                    "tier":      cap_tier(mcap),
                    "price":     price,
                    "fwd_pe":    fwd_pe,
                    "ytd_pct":   ytd_pct,
                    "wk52_pct":  wk52_pct,
                    "avg_vol":   avg_vol,
                    "52wk_high": safe_float(q.get("fiftyTwoWeekHigh")),
                    "52wk_low":  safe_float(q.get("fiftyTwoWeekLow")),
                }

            page_count += len(quotes)
            offset     += len(quotes)
            if len(quotes) < 250:
                print(f"{exch:<8}  {sector:<30}  {page_count:>6}  {total:>6}")
                break
            time.sleep(PAGE_DELAY)

        time.sleep(0.1)

# Also fetch "Unknown sector" tickers (not matching any sector) per exchange
print("\n📡  Fetching remaining tickers with no sector filter …")
for exch in EXCHANGES:
    eq = yf.EquityQuery("eq", ["exchange", exch])
    offset, added = 0, 0
    while True:
        try:
            result = yf.screen(eq, offset=offset, size=250)
            quotes = result.get("quotes", [])
        except Exception as e:
            break
        if not quotes:
            break
        for q in quotes:
            sym = q.get("symbol", "")
            if sym and sym not in all_stocks:
                mcap   = safe_float(q.get("marketCap"))
                all_stocks[sym] = {
                    "symbol":    sym,
                    "name":      q.get("shortName") or q.get("longName") or sym,
                    "sector":    "Unknown",
                    "exchange":  exch,
                    "mcap":      mcap,
                    "tier":      cap_tier(mcap),
                    "price":     safe_float(q.get("regularMarketPrice")),
                    "fwd_pe":    safe_float(q.get("forwardPE")),
                    "ytd_pct":   safe_float(q.get("ytdReturn")),
                    "wk52_pct":  safe_float(q.get("fiftyTwoWeekChangePercent")),
                    "avg_vol":   safe_float(q.get("averageDailyVolume3Month")),
                    "52wk_high": safe_float(q.get("fiftyTwoWeekHigh")),
                    "52wk_low":  safe_float(q.get("fiftyTwoWeekLow")),
                }
                added += 1
        offset += len(quotes)
        if len(quotes) < 250:
            break
        time.sleep(PAGE_DELAY)
    print(f"  {exch}: +{added} uncategorised")

enriched = sorted(all_stocks.values(), key=lambda s: s["mcap"] or 0, reverse=True)
print(f"\n✅  Total unique NASDAQ stocks enriched: {len(enriched)}")

# ── Step 4: Group & Aggregate ─────────────────────────────────────────────────
TIERS        = ["Mega", "Large", "Mid", "Small", "Micro", "Unknown"]
sector_stocks = defaultdict(list)
for s in enriched:
    sector_stocks[s["sector"]].append(s)

sector_metrics = {}
for sec, stocks in sector_stocks.items():
    mcaps  = [s["mcap"]    for s in stocks if s["mcap"]]
    ytds   = [s["wk52_pct"] for s in stocks if s["wk52_pct"] is not None]
    pes    = [s["fwd_pe"]  for s in stocks if s["fwd_pe"] and 0 < s["fwd_pe"] < 500]
    sector_metrics[sec] = {
        "count":       len(stocks),
        "total_mcap":  sum(mcaps),
        "median_mcap": sorted(mcaps)[len(mcaps)//2] if mcaps else 0,
        "avg_fwd_pe":  sum(pes)/len(pes) if pes else None,
        "avg_52wk":    sum(ytds)/len(ytds) if ytds else None,
        "tier_counts": {t: sum(1 for s in stocks if s["tier"] == t) for t in TIERS},
    }

# Sort sectors: known sectors by stock count first, Unknown last
known   = [s for s in SECTORS if s in sector_metrics]
unknown = [s for s in sector_metrics if s not in SECTORS]
sectors_sorted = (
    sorted(known, key=lambda s: sector_metrics[s]["count"], reverse=True)
    + sorted(unknown, key=lambda s: sector_metrics[s]["count"], reverse=True)
)

# ── Step 5: Build Markdown ─────────────────────────────────────────────────────
print(f"\n📝  Writing report → {REPORT_PATH}")
now_utc = datetime.datetime.now(datetime.UTC).strftime("%H:%M UTC")
total   = len(enriched)

L = []  # lines

L += [
    f"# NASDAQ Universe Map — {TODAY}",
    "",
    "> **Disclaimer:** For research and educational purposes only. Not financial advice.  ",
    f"> Data: Yahoo Finance via yfinance · Scan: {now_utc}",
    "",
    "---",
    "",
    "## Summary",
    "",
    "| Item | Value |",
    "|---|---|",
    f"| Total unique NASDAQ tickers | **{total:,}** |",
    f"| Exchanges covered | NMS · NGM · NCM |",
    f"| Sectors identified | {len(sectors_sorted)} |",
    f"| Data date | {TODAY} |",
    f"| Scan timestamp | {now_utc} |",
    "",
    "---",
    "",
]

# Sector list summary
L += [
    "## Sectors on NASDAQ",
    "",
    "| # | Sector | Stocks | Total MCap | Mega | Large | Mid | Small | Micro | Avg Fwd P/E | Avg 52Wk % |",
    "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for rank, sec in enumerate(sectors_sorted, 1):
    m  = sector_metrics[sec]
    tc = m["tier_counts"]
    L.append(
        f"| {rank} | **{sec}** | {m['count']:,} | {fmt_mcap(m['total_mcap'])} "
        f"| {tc['Mega']} | {tc['Large']} | {tc['Mid']} | {tc['Small']} | {tc['Micro']} "
        f"| {pe_str(m['avg_fwd_pe'])} | {pct(m['avg_52wk'])} |"
    )

# Totals row
col_totals = {t: sum(sector_metrics[s]["tier_counts"][t] for s in sectors_sorted) for t in TIERS}
L.append(
    f"| | **Total** | **{total:,}** | **{fmt_mcap(sum(sector_metrics[s]['total_mcap'] for s in sectors_sorted))}** "
    f"| **{col_totals['Mega']}** | **{col_totals['Large']}** | **{col_totals['Mid']}** "
    f"| **{col_totals['Small']}** | **{col_totals['Micro']}** | — | — |"
)

L += ["", "---", ""]

# Sector × tier matrix
L += [
    "## Sector × Market Cap Matrix",
    "",
    "| Sector | Mega | Large | Mid | Small | Micro | Unknown | **Total** |",
    "|---|---:|---:|---:|---:|---:|---:|---:|",
]
for sec in sectors_sorted:
    m  = sector_metrics[sec]
    tc = m["tier_counts"]
    L.append(
        f"| {sec} | {tc['Mega']} | {tc['Large']} | {tc['Mid']} | {tc['Small']} "
        f"| {tc['Micro']} | {tc['Unknown']} | **{m['count']}** |"
    )
L.append(
    f"| **Total** | **{col_totals['Mega']}** | **{col_totals['Large']}** "
    f"| **{col_totals['Mid']}** | **{col_totals['Small']}** | **{col_totals['Micro']}** "
    f"| **{col_totals['Unknown']}** | **{total}** |"
)

L += ["", "---", "", "## Top 10 Sectors by Stock Count", ""]
for rank, sec in enumerate(sectors_sorted[:10], 1):
    count = sector_metrics[sec]["count"]
    share = count / total * 100 if total else 0
    L.append(f"{rank}. **{sec}** — {count:,} stocks ({share:.1f}% of NASDAQ universe)")

L += ["", "---", ""]

# ── Per-sector full ticker tables ─────────────────────────────────────────────
L += ["## Full Ticker List by Sector", "", "*Sorted by market cap (descending) within each sector.*", ""]

for sec in sectors_sorted:
    stocks = sorted(sector_stocks[sec], key=lambda s: s["mcap"] or 0, reverse=True)
    m      = sector_metrics[sec]
    L += [
        f"### {sec}",
        "",
        f"*{m['count']:,} stocks · Total MCap: {fmt_mcap(m['total_mcap'])} · "
        f"Avg 52Wk: {pct(m['avg_52wk'])} · Avg Fwd P/E: {pe_str(m['avg_fwd_pe'])}*",
        "",
        "| Ticker | Company | Exch | Tier | MCap | Price | Fwd P/E | 52Wk % |",
        "|---|---|---|---|---:|---:|---:|---:|",
    ]
    for s in stocks:
        price_str = f"${s['price']:.2f}" if s["price"] else "N/A"
        L.append(
            f"| {s['symbol']} | {s['name']} | {s['exchange']} | {s['tier']} "
            f"| {fmt_mcap(s['mcap'])} | {price_str} | {pe_str(s['fwd_pe'])} | {pct(s['wk52_pct'])} |"
        )
    L += ["", ""]

L += [
    "---",
    "",
    "*Report generated by NASDAQ Universe Scanner · Research/educational only · Not financial advice.*",
]

with open(REPORT_PATH, "w") as f:
    f.write("\n".join(L))

print(f"\n🎉  Report saved → {REPORT_PATH}")
print(f"\n{'Sector':<35}  {'Stocks':>6}  {'Total MCap':>12}")
print("-" * 60)
for sec in sectors_sorted:
    m = sector_metrics[sec]
    print(f"{sec:<35}  {m['count']:>6}  {fmt_mcap(m['total_mcap']):>12}")
print("-" * 60)
print(f"{'TOTAL':<35}  {total:>6}")
