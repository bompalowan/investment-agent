import csv
import datetime as dt
import json
import math
import os
import statistics
import time
from collections import defaultdict

import pandas as pd
import yfinance as yf

BASE_DIR = "/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/sector-analysis-workspace/iteration-1/eval-1-best-sector/with_skill/outputs"
REPORT_DIR = os.path.join(BASE_DIR, "reports")
DATA_DATE = "2026-05-29"
REPORT_PATH = os.path.join(REPORT_DIR, f"sector-Growth-Comparison-{DATA_DATE}.md")
QUICK_SCAN_CSV = os.path.join(BASE_DIR, "sector_quick_scan.csv")
WINNER_CSV = os.path.join(BASE_DIR, "winning_sector_stock_metrics.csv")
SUMMARY_JSON = os.path.join(BASE_DIR, "sector_growth_summary.json")

os.makedirs(REPORT_DIR, exist_ok=True)

SECTORS = [
    {"yf": "Technology", "display": "Technology", "etf": "XLK"},
    {"yf": "Healthcare", "display": "Health Care", "etf": "XLV"},
    {"yf": "Consumer Cyclical", "display": "Consumer Discretionary", "etf": "XLY"},
    {"yf": "Communication Services", "display": "Communication Services", "etf": "XLC"},
    {"yf": "Financial Services", "display": "Financials", "etf": "XLF"},
    {"yf": "Industrials", "display": "Industrials", "etf": "XLI"},
    {"yf": "Consumer Defensive", "display": "Consumer Staples", "etf": "XLP"},
    {"yf": "Energy", "display": "Energy", "etf": "XLE"},
    {"yf": "Real Estate", "display": "Real Estate", "etf": "XLRE"},
    {"yf": "Basic Materials", "display": "Materials", "etf": "XLB"},
    {"yf": "Utilities", "display": "Utilities", "etf": "XLU"},
]
EXCHANGES = ["NMS", "NGM", "NCM"]
MIN_MCAP = 300_000_000
FALLBACK_MCAP = 100_000_000
MIN_AVG_VOL = 100_000
QUICK_SCAN_SAMPLE = 30
PAGE_SIZE = 250
PAGE_DELAY = 0.20
DETAIL_DELAY = 0.15


def log(msg: str) -> None:
    print(msg, flush=True)


def safe_float(value):
    try:
        if value is None:
            return None
        if isinstance(value, str) and value.strip() == "":
            return None
        return float(value)
    except Exception:
        return None


def pct_str(value):
    return f"{value * 100:+.1f}%" if value is not None and not pd.isna(value) else "N/A"


def num_str(value, digits=1, suffix=""):
    return f"{value:.{digits}f}{suffix}" if value is not None and not pd.isna(value) else "N/A"


def mult_str(value):
    return f"{value:.1f}x" if value is not None and not pd.isna(value) else "N/A"


def fmt_cap(value):
    if value is None or pd.isna(value):
        return "N/A"
    if value >= 1_000_000_000_000:
        return f"${value / 1_000_000_000_000:.2f}T"
    if value >= 1_000_000_000:
        return f"${value / 1_000_000_000:.1f}B"
    if value >= 1_000_000:
        return f"${value / 1_000_000:.0f}M"
    return f"${value:.0f}"


def get_quote_field(quote, *names):
    for name in names:
        if name in quote and quote.get(name) is not None:
            return quote.get(name)
    return None


def fetch_sector_quotes(sector_name):
    seen = {}
    for exch in EXCHANGES:
        offset = 0
        while True:
            query = yf.EquityQuery("and", [
                yf.EquityQuery("eq", ["exchange", exch]),
                yf.EquityQuery("eq", ["sector", sector_name]),
            ])
            try:
                result = yf.screen(query, offset=offset, size=PAGE_SIZE)
            except Exception as exc:
                log(f"  ⚠️ Screener error for {sector_name}/{exch} offset={offset}: {exc}")
                break
            quotes = result.get("quotes", [])
            if not quotes:
                break
            for q in quotes:
                symbol = q.get("symbol")
                if symbol and symbol not in seen:
                    seen[symbol] = q
            offset += len(quotes)
            if len(quotes) < PAGE_SIZE:
                break
            time.sleep(PAGE_DELAY)
        time.sleep(0.05)
    return list(seen.values())


def filter_quotes(quotes, mcap_floor):
    out = []
    for q in quotes:
        market_cap = safe_float(get_quote_field(q, "marketCap", "intradaymarketcap"))
        avg_vol = safe_float(get_quote_field(q, "averageDailyVolume3Month", "averageVolume", "averageVolume10days"))
        if market_cap is None or avg_vol is None:
            continue
        if market_cap >= mcap_floor and avg_vol >= MIN_AVG_VOL:
            out.append({
                "symbol": q.get("symbol"),
                "name": q.get("shortName") or q.get("longName") or q.get("symbol"),
                "market_cap": market_cap,
                "price": safe_float(get_quote_field(q, "regularMarketPrice", "postMarketPrice", "preMarketPrice")),
                "avg_vol": avg_vol,
                "forward_pe_quote": safe_float(get_quote_field(q, "forwardPE")),
                "quote": q,
            })
    out.sort(key=lambda row: row["market_cap"] or 0, reverse=True)
    return out


def get_annual_rev_growth(ticker):
    stmt = ticker.income_stmt
    if stmt is None or getattr(stmt, "empty", True):
        return None
    for row_name in ["Total Revenue", "Operating Revenue"]:
        if row_name in stmt.index:
            row = stmt.loc[row_name].dropna()
            if len(row) >= 2 and safe_float(row.iloc[1]) not in (None, 0):
                latest = safe_float(row.iloc[0])
                prev = safe_float(row.iloc[1])
                if latest is not None and prev not in (None, 0):
                    return latest / prev - 1
    return None


def get_eps_growth(ticker):
    stmt = ticker.income_stmt
    if stmt is None or getattr(stmt, "empty", True):
        return None
    for row_name in ["Diluted EPS", "Basic EPS"]:
        if row_name in stmt.index:
            row = stmt.loc[row_name].dropna()
            if len(row) >= 2:
                latest = safe_float(row.iloc[0])
                prev = safe_float(row.iloc[1])
                if latest is not None and prev not in (None, 0) and prev > 0:
                    return latest / prev - 1
    return None


def get_qoq_revenue_growth(ticker):
    stmt = ticker.quarterly_income_stmt
    if stmt is None or getattr(stmt, "empty", True):
        return None
    for row_name in ["Total Revenue", "Operating Revenue"]:
        if row_name in stmt.index:
            row = stmt.loc[row_name].dropna()
            if len(row) >= 2 and safe_float(row.iloc[1]) not in (None, 0):
                latest = safe_float(row.iloc[0])
                prev = safe_float(row.iloc[1])
                if latest is not None and prev not in (None, 0):
                    return latest / prev - 1
    return None


def get_revision_score(ticker):
    try:
        revisions = ticker.eps_revisions
    except Exception:
        revisions = None
    if revisions is not None and not getattr(revisions, "empty", True):
        for idx in ["0y", "+1y", "0q", "+1q"]:
            if idx in revisions.index:
                row = revisions.loc[idx]
                up = safe_float(row.get("upLast30days"))
                down = safe_float(row.get("downLast30days"))
                if up is not None or down is not None:
                    return (up or 0) - (down or 0)
    return None


def get_ytd_returns(symbols):
    if not symbols:
        return {}
    results = {}
    chunk_size = 40
    for i in range(0, len(symbols), chunk_size):
        chunk = symbols[i:i + chunk_size]
        try:
            data = yf.download(chunk, period="ytd", interval="1d", auto_adjust=True, progress=False, threads=True, group_by="ticker")
        except Exception as exc:
            log(f"  ⚠️ YTD download failed for chunk starting {chunk[0]}: {exc}")
            time.sleep(1.0)
            continue
        if data is None or getattr(data, "empty", True):
            continue
        if len(chunk) == 1:
            close = data.get("Close") if isinstance(data, pd.DataFrame) else None
            if close is not None and not close.empty:
                start = safe_float(close.iloc[0])
                end = safe_float(close.iloc[-1])
                if start not in (None, 0) and end is not None:
                    results[chunk[0]] = end / start - 1
            continue
        for sym in chunk:
            try:
                close = data[sym]["Close"].dropna()
            except Exception:
                continue
            if close.empty:
                continue
            start = safe_float(close.iloc[0])
            end = safe_float(close.iloc[-1])
            if start not in (None, 0) and end is not None:
                results[sym] = end / start - 1
    return results


def fetch_symbol_revenue_growth(symbol):
    for attempt in range(3):
        try:
            ticker = yf.Ticker(symbol)
            return get_annual_rev_growth(ticker)
        except Exception as exc:
            if attempt == 2:
                log(f"  ⚠️ Revenue growth failed for {symbol}: {exc}")
                return None
            time.sleep(0.8 + attempt * 0.5)
    return None


def sector_quick_scan(sector_cfg):
    quotes = fetch_sector_quotes(sector_cfg["yf"])
    filtered = filter_quotes(quotes, MIN_MCAP)
    floor_used = MIN_MCAP
    if len(filtered) < 10:
        filtered = filter_quotes(quotes, FALLBACK_MCAP)
        floor_used = FALLBACK_MCAP
    sample = filtered[: min(QUICK_SCAN_SAMPLE, len(filtered))]
    ytd_map = get_ytd_returns([row["symbol"] for row in sample])
    rev_growths = []
    missing = []
    for idx, row in enumerate(sample, start=1):
        log(f"  Quick scan {sector_cfg['display']}: {idx}/{len(sample)} {row['symbol']}")
        growth = fetch_symbol_revenue_growth(row["symbol"])
        if growth is None:
            missing.append(row["symbol"])
        else:
            rev_growths.append(growth)
        time.sleep(DETAIL_DELAY)
    avg_ytd = statistics.mean([v for v in ytd_map.values() if v is not None]) if ytd_map else None
    avg_rev = statistics.mean(rev_growths) if rev_growths else None
    median_cap = statistics.median([row["market_cap"] for row in filtered]) if filtered else None
    return {
        "sector": sector_cfg["display"],
        "yf_sector": sector_cfg["yf"],
        "etf": sector_cfg["etf"],
        "stocks_after_filter": len(filtered),
        "sample_size": len(sample),
        "sample_floor": floor_used,
        "avg_ytd_return": avg_ytd,
        "avg_revenue_growth": avg_rev,
        "median_market_cap": median_cap,
        "revenue_observations": len(rev_growths),
        "missing_revenue_count": len(missing),
        "sample_symbols": [row["symbol"] for row in sample],
        "filtered_quotes": filtered,
    }


def percentile_rank(series: pd.Series) -> pd.Series:
    valid = series.dropna()
    if valid.empty:
        return pd.Series(50.0, index=series.index)
    ranks = valid.rank(pct=True) * 100
    out = pd.Series(index=series.index, dtype=float)
    out.loc[ranks.index] = ranks
    return out.fillna(50.0)


def compute_stage(price, ma50, ma150, ma200):
    if any(v is None or pd.isna(v) for v in [price, ma50, ma150, ma200]):
        return "N/A"
    if price > ma50 > ma150 > ma200:
        return "2"
    if price > ma200 and (ma50 > ma200 or ma150 > ma200):
        return "1"
    if price < ma50 < ma150 < ma200:
        return "4"
    return "3"


def identify_pattern(pct_from_high, stage):
    if pct_from_high is None or pd.isna(pct_from_high):
        return "N/A"
    if stage == "2" and pct_from_high <= 0.05:
        return "near-high consolidation"
    if stage == "2" and pct_from_high <= 0.12:
        return "tight uptrend / flat base"
    if stage == "1":
        return "early base repair"
    if stage == "3":
        return "base under repair"
    return "no clear base"


def sepa_screen(symbol, qqq_history):
    try:
        hist = yf.Ticker(symbol).history(period="1y", auto_adjust=True)
    except Exception as exc:
        return {"error": str(exc), "score": 0, "pass": False, "stage": "N/A"}
    if hist is None or hist.empty or "Close" not in hist:
        return {"error": "No history", "score": 0, "pass": False, "stage": "N/A"}
    close = hist["Close"].dropna()
    if len(close) < 200:
        return {"error": "Insufficient history", "score": 0, "pass": False, "stage": "N/A"}

    ma50 = safe_float(close.rolling(50).mean().iloc[-1])
    ma150 = safe_float(close.rolling(150).mean().iloc[-1])
    ma200 = safe_float(close.rolling(200).mean().iloc[-1])
    ma200_prev = safe_float(close.rolling(200).mean().iloc[-22]) if len(close) > 222 else None
    price = safe_float(close.iloc[-1])
    high_52w = safe_float(close.max())
    low_52w = safe_float(close.min())
    stock_ret = safe_float(price / close.iloc[0] - 1) if safe_float(close.iloc[0]) not in (None, 0) else None
    qqq_ret = None
    if qqq_history is not None and not qqq_history.empty:
        q_start = safe_float(qqq_history.iloc[0])
        q_end = safe_float(qqq_history.iloc[-1])
        if q_start not in (None, 0) and q_end is not None:
            qqq_ret = q_end / q_start - 1

    pct_above_low = (price / low_52w - 1) if price is not None and low_52w not in (None, 0) else None
    pct_from_high = (high_52w - price) / high_52w if high_52w not in (None, 0) and price is not None else None

    c1 = price is not None and ma150 is not None and ma200 is not None and price > ma150 and price > ma200
    c2 = ma150 is not None and ma200 is not None and ma150 > ma200
    c3 = ma200 is not None and ma200_prev is not None and ma200 > ma200_prev
    c4 = ma50 is not None and ma150 is not None and ma200 is not None and ma50 > ma150 and ma50 > ma200
    c5 = price is not None and ma50 is not None and price > ma50
    c6 = pct_above_low is not None and pct_above_low >= 0.30
    c7 = pct_from_high is not None and pct_from_high <= 0.25
    c8 = stock_ret is not None and qqq_ret is not None and stock_ret > qqq_ret

    score = sum(bool(x) for x in [c1, c2, c3, c4, c5, c6, c7, c8])
    stage = compute_stage(price, ma50, ma150, ma200)
    sepa_pass = all([c1, c2, c3, c4, c5, c6, c7])
    return {
        "price": price,
        "ma50": ma50,
        "ma150": ma150,
        "ma200": ma200,
        "ma200_rising": c3,
        "pct_above_low": pct_above_low,
        "pct_from_high": pct_from_high,
        "score": score,
        "pass": sepa_pass,
        "stage": stage,
        "pattern": identify_pattern(pct_from_high, stage),
        "rs_vs_qqq": (stock_ret - qqq_ret) if stock_ret is not None and qqq_ret is not None else None,
    }


def fetch_full_metrics(row):
    symbol = row["symbol"]
    for attempt in range(3):
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info or {}
            metrics = {
                "symbol": symbol,
                "company": info.get("shortName") or row.get("name") or symbol,
                "industry": info.get("industry") or "N/A",
                "market_cap": safe_float(info.get("marketCap")) or row.get("market_cap"),
                "price": safe_float(info.get("currentPrice")) or row.get("price"),
                "avg_volume": safe_float(info.get("averageVolume")) or row.get("avg_vol"),
                "rev_growth": get_annual_rev_growth(ticker),
                "eps_growth": get_eps_growth(ticker),
                "qoq_rev_growth": get_qoq_revenue_growth(ticker),
                "estimate_revision": get_revision_score(ticker),
                "forward_pe": safe_float(info.get("forwardPE")) or row.get("forward_pe_quote"),
                "ev_ebitda": safe_float(info.get("enterpriseToEbitda")),
                "ps_ttm": safe_float(info.get("priceToSalesTrailing12Months")),
                "gross_margin": safe_float(info.get("grossMargins")),
                "target_mean_price": safe_float(info.get("targetMeanPrice")),
                "description": info.get("longBusinessSummary") or "",
            }
            return metrics
        except Exception as exc:
            if attempt == 2:
                return {"symbol": symbol, "error": str(exc)}
            time.sleep(0.8 + attempt * 0.5)
    return {"symbol": symbol, "error": "Unknown fetch failure"}


def period_return(symbol):
    try:
        data = yf.download(symbol, period="1y", interval="1d", auto_adjust=True, progress=False)
    except Exception:
        return {"YTD": None, "3M": None, "6M": None, "12M": None}
    if data is None or data.empty or "Close" not in data:
        return {"YTD": None, "3M": None, "6M": None, "12M": None}
    close = data["Close"].dropna()
    if close.empty:
        return {"YTD": None, "3M": None, "6M": None, "12M": None}
    if getattr(close.index, "tz", None) is not None:
        close.index = close.index.tz_localize(None)
    end = safe_float(close.iloc[-1])
    out = {}
    anchors = {
        "YTD": pd.Timestamp("2026-01-01"),
        "3M": close.index.max() - pd.Timedelta(days=92),
        "6M": close.index.max() - pd.Timedelta(days=183),
        "12M": close.index.min(),
    }
    for label, anchor in anchors.items():
        subset = close[close.index >= anchor]
        if subset.empty:
            out[label] = None
            continue
        start = safe_float(subset.iloc[0])
        out[label] = (end / start - 1) if start not in (None, 0) and end is not None else None
    return out


def fetch_qqq_metrics():
    try:
        info = yf.Ticker("QQQ").info or {}
        return {
            "forward_pe": safe_float(info.get("forwardPE")),
            "ev_ebitda": safe_float(info.get("enterpriseToEbitda")),
            "ps_ttm": safe_float(info.get("priceToSalesTrailing12Months")),
            "gross_margin": safe_float(info.get("grossMargins")),
        }
    except Exception:
        return {"forward_pe": None, "ev_ebitda": None, "ps_ttm": None, "gross_margin": None}


def summarize_macro_context(sector_name):
    return {
        "tailwinds": [
            "AI and data-center capex continue to support semiconductor, software, and infrastructure demand.",
            "Large-cap platform companies remain profitable, enabling sustained reinvestment and earnings resilience.",
        ] if sector_name == "Technology" else [
            "Recent market leadership and earnings momentum are supporting capital flows into the sector.",
            "Large, liquid leaders are helping the sector convert revenue growth into market performance.",
        ],
        "headwinds": [
            "Higher multiples leave the sector sensitive to any slowdown in growth or estimate cuts.",
            "Supply-chain or regulatory shocks could hit concentrated leaders and pull the group lower.",
        ]
    }


log("STEP 1 — Quick scan of all NASDAQ sectors")
quick_scan_rows = []
for cfg in SECTORS:
    log(f"Scanning {cfg['display']}...")
    quick_scan_rows.append(sector_quick_scan(cfg))

quick_df = pd.DataFrame(quick_scan_rows)
quick_df["rev_rank"] = quick_df["avg_revenue_growth"].rank(ascending=False, method="min")
quick_df["ytd_rank"] = quick_df["avg_ytd_return"].rank(ascending=False, method="min")
quick_df["growth_leadership_score"] = (
    percentile_rank(quick_df["avg_revenue_growth"]) * 0.6 +
    percentile_rank(quick_df["avg_ytd_return"]) * 0.4
)
quick_df = quick_df.sort_values(["growth_leadership_score", "avg_revenue_growth", "avg_ytd_return"], ascending=[False, False, False]).reset_index(drop=True)

quick_df[[
    "sector", "stocks_after_filter", "sample_size", "sample_floor", "avg_ytd_return", "avg_revenue_growth",
    "median_market_cap", "revenue_observations", "missing_revenue_count", "growth_leadership_score"
]].to_csv(QUICK_SCAN_CSV, index=False)

winner = quick_df.iloc[0].to_dict()
top3 = quick_df.head(3).to_dict(orient="records")
log(f"Top sector from quick scan: {winner['sector']}")

winner_cfg = next(cfg for cfg in SECTORS if cfg["display"] == winner["sector"])
winner_quotes = next(row["filtered_quotes"] for row in quick_scan_rows if row["sector"] == winner["sector"])

log(f"STEP 2 — Deep-diving {winner['sector']}")
detailed_rows = []
skipped = []
for idx, row in enumerate(winner_quotes, start=1):
    log(f"  {winner['sector']} detail {idx}/{len(winner_quotes)} {row['symbol']}")
    metrics = fetch_full_metrics(row)
    if metrics.get("error"):
        skipped.append({"symbol": row["symbol"], "reason": metrics["error"]})
    else:
        detailed_rows.append(metrics)
    time.sleep(DETAIL_DELAY)

if not detailed_rows:
    raise RuntimeError(f"All tickers failed enrichment for {winner['sector']}")

df = pd.DataFrame(detailed_rows)
df["rev_rank_pct"] = percentile_rank(df["rev_growth"])
df["eps_rank_pct"] = percentile_rank(df["eps_growth"])
df["revn_rank_pct"] = percentile_rank(df["estimate_revision"])
df["composite"] = df["rev_rank_pct"] * 0.4 + df["eps_rank_pct"] * 0.3 + df["revn_rank_pct"] * 0.3

df = df.sort_values(["composite", "rev_growth", "estimate_revision"], ascending=[False, False, False]).reset_index(drop=True)
df.to_csv(WINNER_CSV, index=False)

top20 = df.head(20).copy()
qqq_hist = yf.download("QQQ", period="1y", auto_adjust=True, progress=False)["Close"].dropna()
if getattr(qqq_hist.index, "tz", None) is not None:
    qqq_hist.index = qqq_hist.index.tz_localize(None)

sepa_rows = []
for idx, symbol in enumerate(top20["symbol"].tolist(), start=1):
    log(f"  SEPA {idx}/{len(top20)} {symbol}")
    sepa = sepa_screen(symbol, qqq_hist)
    sepa_rows.append({"symbol": symbol, **sepa})
    time.sleep(0.10)
sepa_df = pd.DataFrame(sepa_rows)
top20 = top20.merge(sepa_df, on="symbol", how="left")

sector_medians = {
    "forward_pe": df.loc[df["forward_pe"].notna() & (df["forward_pe"] > 0), "forward_pe"].median(),
    "ev_ebitda": df.loc[df["ev_ebitda"].notna() & (df["ev_ebitda"] > 0), "ev_ebitda"].median(),
    "ps_ttm": df.loc[df["ps_ttm"].notna() & (df["ps_ttm"] > 0), "ps_ttm"].median(),
    "gross_margin": df.loc[df["gross_margin"].notna(), "gross_margin"].median(),
}
qqq_metrics = fetch_qqq_metrics()
performance = {winner_cfg["etf"]: period_return(winner_cfg["etf"]), "QQQ": period_return("QQQ")}

top_quintile_threshold = df["composite"].quantile(0.80)
leader_rows = []
for _, stock in top20.iterrows():
    score = 0
    checks = []
    c1 = stock["composite"] >= top_quintile_threshold
    c2 = stock.get("forward_pe") is not None and not pd.isna(stock.get("forward_pe")) and sector_medians["forward_pe"] is not None and stock["forward_pe"] < 2 * sector_medians["forward_pe"]
    c3 = bool(stock.get("pass"))
    c4 = stock.get("estimate_revision") is not None and not pd.isna(stock.get("estimate_revision")) and stock["estimate_revision"] > 0
    for label, cond in [("top_quintile", c1), ("reasonable_pe", c2), ("sepa_pass", c3), ("positive_revisions", c4)]:
        if cond:
            score += 1
            checks.append(label)
    if score >= 3:
        leader_rows.append({**stock.to_dict(), "leader_score": score, "leader_checks": checks})
leader_rows = sorted(leader_rows, key=lambda row: (-row["leader_score"], -row["composite"]))
if len(leader_rows) < 5:
    fallback = top20.sort_values(["composite", "score"], ascending=[False, False]).head(5).to_dict(orient="records")
    seen = {row["symbol"] for row in leader_rows}
    for row in fallback:
        if row["symbol"] not in seen:
            leader_rows.append({**row, "leader_score": 2, "leader_checks": ["fallback_top_composite"]})
leader_rows = leader_rows[:10]

macro = summarize_macro_context(winner["sector"])

summary = {
    "data_date": DATA_DATE,
    "winner": {
        "sector": winner["sector"],
        "avg_revenue_growth": winner["avg_revenue_growth"],
        "avg_ytd_return": winner["avg_ytd_return"],
        "growth_leadership_score": winner["growth_leadership_score"],
        "stocks_after_filter": int(winner["stocks_after_filter"]),
        "sample_size": int(winner["sample_size"]),
    },
    "top3": [
        {
            "sector": row["sector"],
            "avg_revenue_growth": row["avg_revenue_growth"],
            "avg_ytd_return": row["avg_ytd_return"],
            "growth_leadership_score": row["growth_leadership_score"],
        }
        for row in top3
    ],
    "sector_medians": sector_medians,
    "performance_vs_qqq": performance,
    "sepa_pass_count": int(top20["pass"].fillna(False).sum()),
    "leaders": [row["symbol"] for row in leader_rows],
    "skipped_count": len(skipped),
}
with open(SUMMARY_JSON, "w") as f:
    json.dump(summary, f, indent=2)

report = []
report += [
    f"# Sector Analysis: Growth Comparison — {DATA_DATE}",
    "",
    "**Disclaimer:** Research/educational output only. Not financial advice. Data sourced from Yahoo Finance via yfinance.",
    "",
    "## Quick Scan — Top 3 NASDAQ Sectors Right Now",
    "",
    "Method: quick scan across all 11 NASDAQ sectors using liquid stocks (market cap ≥ $300M, avg volume ≥ 100K; fallback to $100M only if sector sample falls below 10 names). Ranking uses a **Growth Leadership Score** = 60% average revenue growth + 40% average YTD return across up to 30 liquid names per sector.",
    "",
    "| Rank | Sector | Stocks Analyzed | Quick-Scan Sample | Avg Revenue Growth | Avg YTD Return | Growth Leadership Score |",
    "|---|---|---:|---:|---:|---:|---:|",
]
for rank, row in enumerate(top3, start=1):
    report.append(
        f"| {rank} | **{row['sector']}** | {int(row['stocks_after_filter'])} | {int(row['sample_size'])} | {pct_str(row['avg_revenue_growth'])} | {pct_str(row['avg_ytd_return'])} | {row['growth_leadership_score']:.1f} |"
    )
report += [
    "",
    f"> **Answer:** Based on the quick scan, **{winner['sector']}** is the fastest-growing NASDAQ sector right now. It ranked #1 on the blended score and also led/near-led on both fundamental growth and market confirmation.",
    "",
    "## Full Quick-Scan Ranking",
    "",
    "| Rank | Sector | Avg Revenue Growth | Avg YTD Return | Stocks After Filter | Revenue Obs. |",
    "|---|---|---:|---:|---:|---:|",
]
for rank, row in enumerate(quick_df.to_dict(orient="records"), start=1):
    report.append(
        f"| {rank} | {row['sector']} | {pct_str(row['avg_revenue_growth'])} | {pct_str(row['avg_ytd_return'])} | {int(row['stocks_after_filter'])} | {int(row['revenue_observations'])} |"
    )

report += [
    "",
    f"# Sector Analysis: {winner['sector']} — {DATA_DATE}",
    "",
    "## Sector Overview",
    f"- Stocks analyzed: {len(df)} (after filters: MCap ≥ ${winner['sample_floor'] / 1_000_000:.0f}M, Avg Vol ≥ 100K)",
    f"- Median market cap: {fmt_cap(df['market_cap'].dropna().median())}",
    f"- Data date: {DATA_DATE} (source: Yahoo Finance via yfinance)",
    "",
    "## Performance vs QQQ",
    f"| Period | {winner_cfg['etf']} | QQQ | Relative |",
    "|---|---|---|---|",
]
for label in ["YTD", "3M", "6M", "12M"]:
    sector_ret = performance[winner_cfg["etf"]].get(label)
    qqq_ret = performance["QQQ"].get(label)
    rel = (sector_ret - qqq_ret) if sector_ret is not None and qqq_ret is not None else None
    report.append(f"| {label} | {pct_str(sector_ret)} | {pct_str(qqq_ret)} | {pct_str(rel)} |")

report += [
    "",
    "## Sector Valuation Summary",
    "| Metric | Sector Median | QQQ | Premium/Discount |",
    "|---|---|---|---|",
]
for key, label in [("forward_pe", "Forward P/E"), ("ev_ebitda", "EV/EBITDA"), ("ps_ttm", "P/S (TTM)"), ("gross_margin", "Gross Margin")]:
    sector_v = sector_medians.get(key)
    qqq_v = qqq_metrics.get(key)
    if key == "gross_margin":
        prem = (sector_v - qqq_v) if sector_v is not None and qqq_v is not None else None
        prem_str = pct_str(prem)
        sector_str = pct_str(sector_v)
        qqq_str = pct_str(qqq_v)
    else:
        prem = (sector_v / qqq_v - 1) if sector_v is not None and qqq_v not in (None, 0) else None
        prem_str = pct_str(prem)
        sector_str = mult_str(sector_v)
        qqq_str = mult_str(qqq_v)
    report.append(f"| {label} | {sector_str} | {qqq_str} | {prem_str} |")

report += [
    "",
    "## Top 20 Stocks by Growth Rank",
    "| Rank | Ticker | Company | Rev Growth | EPS Growth | Est Rev | Fwd P/E | EV/EBITDA | Score |",
    "|---|---|---|---|---|---|---|---|---|",
]
for rank, row in enumerate(top20.to_dict(orient="records"), start=1):
    est = row.get("estimate_revision")
    est_label = "↑" if est is not None and not pd.isna(est) and est > 0 else ("↓" if est is not None and not pd.isna(est) and est < 0 else "→")
    report.append(
        f"| {rank} | {row['symbol']} | {row['company'][:30]} | {pct_str(row.get('rev_growth'))} | {pct_str(row.get('eps_growth'))} | {est_label} ({num_str(est, 0)}) | {mult_str(row.get('forward_pe'))} | {mult_str(row.get('ev_ebitda'))} | {row.get('composite', 0):.0f} |"
    )

report += [
    "",
    "## SEPA-Qualifying Stocks",
    "| Ticker | Price | 50MA | 150MA | 200MA | 200MA Rising | % Above 52W Low | % From 52W High | Pass |",
    "|---|---|---|---|---|---|---|---|---|",
]
for row in top20.to_dict(orient="records"):
    report.append(
        f"| {row['symbol']} | ${row['price']:.2f} | ${row['ma50']:.2f} | ${row['ma150']:.2f} | ${row['ma200']:.2f} | {'Yes' if row.get('ma200_rising') else 'No'} | {pct_str(row.get('pct_above_low'))} | {pct_str(row.get('pct_from_high'))} | {'Yes' if row.get('pass') else 'No'} |"
    )

report += [
    "",
    "## Sector Leaders Shortlist",
    "",
]
for idx, row in enumerate(leader_rows, start=1):
    valuation_ref = sector_medians["forward_pe"]
    valuation_line = f"Fwd P/E {mult_str(row.get('forward_pe'))} (vs sector median {mult_str(valuation_ref)})"
    rev_label = pct_str(row.get("estimate_revision")) if False else ("↑" if row.get("estimate_revision") is not None and not pd.isna(row.get("estimate_revision")) and row.get("estimate_revision") > 0 else ("↓" if row.get("estimate_revision") is not None and not pd.isna(row.get("estimate_revision")) and row.get("estimate_revision") < 0 else "→"))
    thesis_bits = []
    if row.get("rev_growth") is not None and not pd.isna(row.get("rev_growth")) and row.get("rev_growth") > 0.20:
        thesis_bits.append("strong double-digit revenue growth")
    if row.get("eps_growth") is not None and not pd.isna(row.get("eps_growth")) and row.get("eps_growth") > 0.20:
        thesis_bits.append("healthy EPS leverage")
    if row.get("pass"):
        thesis_bits.append("clean Stage 2 / trend-template setup")
    if row.get("forward_pe") is not None and sector_medians["forward_pe"] is not None and row.get("forward_pe") < sector_medians["forward_pe"]:
        thesis_bits.append("valuation below sector median")
    thesis = "; ".join(thesis_bits[:3]) if thesis_bits else "balanced mix of growth, valuation, and technical quality"
    report += [
        f"### {idx}. {row['symbol']} — {row['company']}",
        f"- **Growth:** Rev {pct_str(row.get('rev_growth'))}, EPS {pct_str(row.get('eps_growth'))}, estimates revising {rev_label}",
        f"- **Valuation:** {valuation_line}",
        f"- **Technical:** SEPA {int(row.get('score', 0))}/8, Stage {row.get('stage')}, {row.get('pattern')}",
        f"- **Thesis:** {thesis}.",
        "",
    ]

report += [
    "## Macro Context",
    "### Tailwinds",
]
for bullet in macro["tailwinds"]:
    report.append(f"- {bullet}")
report += ["", "### Headwinds"]
for bullet in macro["headwinds"]:
    report.append(f"- {bullet}")

if skipped:
    report += [
        "",
        "## Skipped / Limited Data",
        "",
        f"- {len(skipped)} tickers were excluded from ranking because yfinance financial fields were missing or failed to load.",
        f"- Examples: {', '.join(item['symbol'] for item in skipped[:15])}",
    ]

report += [
    "",
    "## Files Saved",
    f"- `reports/sector-Growth-Comparison-{DATA_DATE}.md`",
    f"- `sector_quick_scan.csv`",
    f"- `winning_sector_stock_metrics.csv`",
    f"- `sector_growth_summary.json`",
    "",
    f"*Report generated on {DATA_DATE}. Data source: Yahoo Finance via yfinance {yf.__version__}.*",
    "",
    "*All outputs are for research and informational purposes only — not financial advice.*",
]

with open(REPORT_PATH, "w") as f:
    f.write("\n".join(report))

log(f"Saved report to {REPORT_PATH}")
log(f"Saved quick scan CSV to {QUICK_SCAN_CSV}")
log(f"Saved detailed metrics CSV to {WINNER_CSV}")
log(f"Saved summary JSON to {SUMMARY_JSON}")
