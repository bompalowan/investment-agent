import json
import os
import time

import pandas as pd
import yfinance as yf

BASE_DIR = "/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/sector-analysis-workspace/iteration-1/eval-1-best-sector/with_skill/outputs"
REPORT_DIR = os.path.join(BASE_DIR, "reports")
REPORT_PATH = os.path.join(REPORT_DIR, "sector-Growth-Comparison-2026-05-29.md")
DATA_DATE = "2026-05-29"

SECTOR_TO_ETF = {
    "Technology": "XLK",
    "Health Care": "XLV",
    "Consumer Discretionary": "XLY",
    "Communication Services": "XLC",
    "Financials": "XLF",
    "Industrials": "XLI",
    "Consumer Staples": "XLP",
    "Energy": "XLE",
    "Real Estate": "XLRE",
    "Materials": "XLB",
    "Utilities": "XLU",
}

os.makedirs(REPORT_DIR, exist_ok=True)

quick = pd.read_csv(os.path.join(BASE_DIR, "sector_quick_scan.csv"))
df = pd.read_csv(os.path.join(BASE_DIR, "winning_sector_stock_metrics.csv"))
with open(os.path.join(BASE_DIR, "sector_growth_summary.json")) as f:
    summary = json.load(f)

winner_sector = summary["winner"]["sector"]
etf = SECTOR_TO_ETF[winner_sector]


def safe_float(value):
    try:
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return None
        return float(value)
    except Exception:
        return None


def pct_str(value):
    value = safe_float(value)
    return f"{value * 100:+.1f}%" if value is not None else "N/A"


def x_str(value):
    value = safe_float(value)
    return f"{value:.1f}x" if value is not None else "N/A"


def money_str(value):
    value = safe_float(value)
    return f"${value:.2f}" if value is not None else "N/A"


def fmt_cap(value):
    value = safe_float(value)
    if value is None:
        return "N/A"
    if value >= 1_000_000_000_000:
        return f"${value / 1_000_000_000_000:.2f}T"
    if value >= 1_000_000_000:
        return f"${value / 1_000_000_000:.1f}B"
    return f"${value / 1_000_000:.0f}M"


def normalize_close(data):
    if data is None or data.empty:
        return pd.Series(dtype=float)
    if isinstance(data.columns, pd.MultiIndex):
        close = data["Close"].iloc[:, 0]
    else:
        close = data["Close"]
    close = close.dropna()
    if getattr(close.index, "tz", None) is not None:
        close.index = close.index.tz_localize(None)
    return close


def period_returns(symbol):
    data = yf.download(symbol, period="1y", interval="1d", auto_adjust=True, progress=False)
    close = normalize_close(data)
    if close.empty:
        return {"YTD": None, "3M": None, "6M": None, "12M": None}
    end = safe_float(close.iloc[-1])
    anchors = {
        "YTD": pd.Timestamp("2026-01-01"),
        "3M": close.index.max() - pd.Timedelta(days=92),
        "6M": close.index.max() - pd.Timedelta(days=183),
        "12M": close.index.min(),
    }
    out = {}
    for label, anchor in anchors.items():
        subset = close[close.index >= anchor]
        if subset.empty:
            out[label] = None
            continue
        start = safe_float(subset.iloc[0])
        out[label] = (end / start - 1) if start not in (None, 0) and end is not None else None
    return out


def compute_stage(price, ma50, ma150, ma200):
    vals = [price, ma50, ma150, ma200]
    if any(v is None for v in vals):
        return "N/A"
    if price > ma50 > ma150 > ma200:
        return "2"
    if price > ma200 and (ma50 > ma200 or ma150 > ma200):
        return "1"
    if price < ma50 < ma150 < ma200:
        return "4"
    return "3"


def identify_pattern(stage, pct_from_high):
    if pct_from_high is None:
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


qqq_close = normalize_close(yf.download("QQQ", period="1y", interval="1d", auto_adjust=True, progress=False))
qqq_ret_12m = None
if not qqq_close.empty:
    qqq_ret_12m = safe_float(qqq_close.iloc[-1] / qqq_close.iloc[0] - 1)


def sepa_row(symbol):
    data = yf.download(symbol, period="1y", interval="1d", auto_adjust=True, progress=False)
    close = normalize_close(data)
    if len(close) < 200:
        return {"symbol": symbol, "price": None, "ma50": None, "ma150": None, "ma200": None, "ma200_rising": False, "pct_above_low": None, "pct_from_high": None, "score": 0, "pass": False, "stage": "N/A", "pattern": "N/A"}
    price = safe_float(close.iloc[-1])
    ma50 = safe_float(close.rolling(50).mean().iloc[-1])
    ma150 = safe_float(close.rolling(150).mean().iloc[-1])
    ma200 = safe_float(close.rolling(200).mean().iloc[-1])
    ma200_prev = safe_float(close.rolling(200).mean().iloc[-22]) if len(close) > 222 else None
    low_52w = safe_float(close.min())
    high_52w = safe_float(close.max())
    pct_above_low = (price / low_52w - 1) if price is not None and low_52w not in (None, 0) else None
    pct_from_high = (high_52w - price) / high_52w if price is not None and high_52w not in (None, 0) else None
    ret_12m = safe_float(close.iloc[-1] / close.iloc[0] - 1) if safe_float(close.iloc[0]) not in (None, 0) else None
    checks = [
        price is not None and ma150 is not None and ma200 is not None and price > ma150 and price > ma200,
        ma150 is not None and ma200 is not None and ma150 > ma200,
        ma200 is not None and ma200_prev is not None and ma200 > ma200_prev,
        ma50 is not None and ma150 is not None and ma200 is not None and ma50 > ma150 and ma50 > ma200,
        price is not None and ma50 is not None and price > ma50,
        pct_above_low is not None and pct_above_low >= 0.30,
        pct_from_high is not None and pct_from_high <= 0.25,
        ret_12m is not None and qqq_ret_12m is not None and ret_12m > qqq_ret_12m,
    ]
    stage = compute_stage(price, ma50, ma150, ma200)
    return {
        "symbol": symbol,
        "price": price,
        "ma50": ma50,
        "ma150": ma150,
        "ma200": ma200,
        "ma200_rising": bool(checks[2]),
        "pct_above_low": pct_above_low,
        "pct_from_high": pct_from_high,
        "score": sum(bool(c) for c in checks),
        "pass": all(checks[:7]),
        "stage": stage,
        "pattern": identify_pattern(stage, pct_from_high),
    }


top20 = df.head(20).copy()
sepa = pd.DataFrame([sepa_row(sym) for sym in top20["symbol"].tolist()])
top20 = top20.merge(sepa, on="symbol", how="left")

sector_medians = {
    "forward_pe": safe_float(df.loc[df["forward_pe"].notna() & (df["forward_pe"] > 0), "forward_pe"].median()),
    "ev_ebitda": safe_float(df.loc[df["ev_ebitda"].notna() & (df["ev_ebitda"] > 0), "ev_ebitda"].median()),
    "ps_ttm": safe_float(df.loc[df["ps_ttm"].notna() & (df["ps_ttm"] > 0), "ps_ttm"].median()),
    "gross_margin": safe_float(df.loc[df["gross_margin"].notna(), "gross_margin"].median()),
}

qqq_info = yf.Ticker("QQQ").info or {}
qqq_metrics = {
    "forward_pe": safe_float(qqq_info.get("forwardPE")),
    "ev_ebitda": safe_float(qqq_info.get("enterpriseToEbitda")),
    "ps_ttm": safe_float(qqq_info.get("priceToSalesTrailing12Months")),
    "gross_margin": safe_float(qqq_info.get("grossMargins")),
}

perf_sector = period_returns(etf)
perf_qqq = period_returns("QQQ")

threshold = safe_float(df["composite"].quantile(0.80))
leaders = []
for _, row in top20.iterrows():
    checks = 0
    if safe_float(row["composite"]) is not None and row["composite"] >= threshold:
        checks += 1
    if safe_float(row.get("forward_pe")) is not None and sector_medians["forward_pe"] is not None and row["forward_pe"] < 2 * sector_medians["forward_pe"]:
        checks += 1
    if bool(row.get("pass")):
        checks += 1
    if safe_float(row.get("estimate_revision")) is not None and row.get("estimate_revision") > 0:
        checks += 1
    if checks >= 3:
        leaders.append((checks, row))
leaders.sort(key=lambda x: (-x[0], -x[1]["composite"]))
if len(leaders) < 5:
    filler = list(top20.sort_values(["composite", "score"], ascending=[False, False]).iterrows())[:5]
    existing = {row[1]["symbol"] for row in leaders}
    for _, row in filler:
        if row["symbol"] not in existing:
            leaders.append((2, row))
leaders = leaders[:10]

macro_tailwinds = [
    "Materials screens #1 because revenue growth is broad across metals, chemicals, and specialty materials while YTD returns are also strong.",
    "Gold, silver, aluminum, and isotope/nuclear-linked names are driving the strongest estimate and price momentum within the group.",
]
macro_headwinds = [
    "The sector is cyclical and sensitive to commodity-price reversals, China demand shifts, and a stronger U.S. dollar.",
    "Several leaders are mining/specialty-material names with project, geopolitics, and single-asset execution risk.",
]

report = []
report += [
    f"# Sector Analysis: Growth Comparison — {DATA_DATE}",
    "",
    "**Disclaimer:** Research/educational output only. Not financial advice.",
    "",
    "## Sector Overview",
    f"- Stocks analyzed: {int(quick.loc[quick['sector'] == winner_sector, 'stocks_after_filter'].iloc[0])} in the winning sector after filters (MCap ≥ $300M, Avg Vol ≥ 100K)",
    f"- Median market cap: {fmt_cap(df['market_cap'].median())}",
    f"- Data date: {DATA_DATE} (source: Yahoo Finance via yfinance)",
    "",
    "## Quick Scan — Top 3 NASDAQ Sectors",
    "",
    "Method: all 11 NASDAQ sectors were screened first. Ranking uses average revenue growth plus average YTD return across up to 30 liquid stocks per sector, per the skill instructions.",
    "",
    "| Rank | Sector | Stocks Analyzed | Quick-Scan Sample | Avg Revenue Growth | Avg YTD Return | Growth Leadership Score |",
    "|---|---|---:|---:|---:|---:|---:|",
]
for rank, (_, row) in enumerate(quick.head(3).iterrows(), start=1):
    report.append(f"| {rank} | **{row['sector']}** | {int(row['stocks_after_filter'])} | {int(row['sample_size'])} | {pct_str(row['avg_revenue_growth'])} | {pct_str(row['avg_ytd_return'])} | {row['growth_leadership_score']:.1f} |")
report += [
    "",
    f"> **Answer:** **{winner_sector}** is the fastest-growing NASDAQ sector right now on this scan. It ranked #1 on the combined growth/market-leadership score, with average revenue growth of {pct_str(summary['winner']['avg_revenue_growth'])} and average YTD return of {pct_str(summary['winner']['avg_ytd_return'])}.",
    "",
    "## Full Sector Ranking",
    "",
    "| Rank | Sector | Avg Revenue Growth | Avg YTD Return | Stocks After Filter | Revenue Obs. |",
    "|---|---|---:|---:|---:|---:|",
]
for rank, (_, row) in enumerate(quick.iterrows(), start=1):
    report.append(f"| {rank} | {row['sector']} | {pct_str(row['avg_revenue_growth'])} | {pct_str(row['avg_ytd_return'])} | {int(row['stocks_after_filter'])} | {int(row['revenue_observations'])} |")

report += [
    "",
    f"## Performance vs QQQ",
    f"| Period | {etf} | QQQ | Relative |",
    "|---|---|---|---|",
]
for label in ["YTD", "3M", "6M", "12M"]:
    s = perf_sector[label]
    q = perf_qqq[label]
    rel = None if s is None or q is None else s - q
    report.append(f"| {label} | {pct_str(s)} | {pct_str(q)} | {pct_str(rel)} |")

report += [
    "",
    "## Sector Valuation Summary",
    "| Metric | Sector Median | QQQ | Premium/Discount |",
    "|---|---|---|---|",
]
for key, label in [("forward_pe", "Forward P/E"), ("ev_ebitda", "EV/EBITDA"), ("ps_ttm", "P/S (TTM)"), ("gross_margin", "Gross Margin")]:
    sector_v = sector_medians[key]
    qqq_v = qqq_metrics[key]
    if key == "gross_margin":
        premium = None if sector_v is None or qqq_v is None else sector_v - qqq_v
        report.append(f"| {label} | {pct_str(sector_v)} | {pct_str(qqq_v)} | {pct_str(premium)} |")
    else:
        premium = None if sector_v is None or qqq_v in (None, 0) else sector_v / qqq_v - 1
        report.append(f"| {label} | {x_str(sector_v)} | {x_str(qqq_v)} | {pct_str(premium)} |")

report += [
    "",
    "## Top 20 Stocks by Growth Rank",
    "| Rank | Ticker | Company | Rev Growth | EPS Growth | Est Rev | Fwd P/E | EV/EBITDA | Score |",
    "|---|---|---|---|---|---|---|---|---|",
]
for rank, (_, row) in enumerate(top20.iterrows(), start=1):
    est = safe_float(row.get("estimate_revision"))
    est_label = "↑" if est is not None and est > 0 else ("↓" if est is not None and est < 0 else "→")
    report.append(f"| {rank} | {row['symbol']} | {str(row['company'])[:30]} | {pct_str(row['rev_growth'])} | {pct_str(row['eps_growth'])} | {est_label} ({'N/A' if est is None else int(est)}) | {x_str(row['forward_pe'])} | {x_str(row['ev_ebitda'])} | {row['composite']:.0f} |")

report += [
    "",
    "## SEPA-Qualifying Stocks",
    "| Ticker | Price | 50MA | 150MA | 200MA | 200MA Rising | % Above 52W Low | % From 52W High | Pass |",
    "|---|---|---|---|---|---|---|---|---|",
]
for _, row in top20.iterrows():
    report.append(f"| {row['symbol']} | {money_str(row['price_y'])} | {money_str(row['ma50'])} | {money_str(row['ma150'])} | {money_str(row['ma200'])} | {'Yes' if row['ma200_rising'] else 'No'} | {pct_str(row['pct_above_low'])} | {pct_str(row['pct_from_high'])} | {'Yes' if row['pass'] else 'No'} |")

report += ["", "## Sector Leaders Shortlist", ""]
for idx, (_, row) in enumerate(leaders, start=1):
    est = safe_float(row.get("estimate_revision"))
    est_label = "↑" if est is not None and est > 0 else ("↓" if est is not None and est < 0 else "→")
    thesis = []
    if safe_float(row.get("rev_growth")) is not None and row["rev_growth"] > 0.20:
        thesis.append("strong top-line growth")
    if safe_float(row.get("eps_growth")) is not None and row["eps_growth"] > 0.20:
        thesis.append("EPS leverage")
    if bool(row.get("pass")):
        thesis.append("clean SEPA trend template")
    if safe_float(row.get("forward_pe")) is not None and sector_medians['forward_pe'] is not None and row['forward_pe'] < sector_medians['forward_pe']:
        thesis.append("valuation below sector median")
    if not thesis:
        thesis.append("balanced growth/valuation setup")
    report += [
        f"### {idx}. {row['symbol']} — {row['company']}",
        f"- **Growth:** Rev {pct_str(row['rev_growth'])}, EPS {pct_str(row['eps_growth'])}, estimates revising {est_label}",
        f"- **Valuation:** Fwd P/E {x_str(row['forward_pe'])} (vs sector median {x_str(sector_medians['forward_pe'])})",
        f"- **Technical:** SEPA {int(row['score'])}/8, Stage {row['stage']}, {row['pattern']}",
        f"- **Thesis:** {'; '.join(thesis[:3])}.",
        "",
    ]

report += ["## Macro Context", "### Tailwinds"]
for item in macro_tailwinds:
    report.append(f"- {item}")
report += ["", "### Headwinds"]
for item in macro_headwinds:
    report.append(f"- {item}")

report += [
    "",
    "## Notes",
    f"- {summary['skipped_count']} tickers were skipped during the deep-dive enrichment step due to missing yfinance data fields.",
    f"- Output files saved in `{BASE_DIR}`.",
    "",
    "*All outputs are for research and informational purposes only — not financial advice.*",
]

with open(REPORT_PATH, 'w') as f:
    f.write('\n'.join(report))

print(REPORT_PATH)
