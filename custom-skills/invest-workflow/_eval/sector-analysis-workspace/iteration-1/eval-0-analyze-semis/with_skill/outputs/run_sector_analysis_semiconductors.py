import datetime as dt
import math
import os
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

warnings.filterwarnings("ignore")

OUTPUT_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/sector-analysis-workspace/iteration-1/eval-0-analyze-semis/with_skill/outputs")
REPORT_DIR = OUTPUT_DIR / "reports"
REPORT_PATH = REPORT_DIR / "sector-Semiconductors-2026-05-29.md"
DATA_DATE = "2026-05-29"
SECTOR_NAME = "Technology"
SUBINDUSTRIES = ["Semiconductors", "Semiconductor Equipment & Materials"]
EXCHANGES = ["NMS", "NGM", "NCM"]
MIN_MCAP = 300_000_000
MIN_VOL = 100_000
PAGE_SIZE = 250
PAGE_DELAY = 0.3
TICKER_DELAY = 0.6
TOP_N = 20

REPORT_DIR.mkdir(parents=True, exist_ok=True)


def num(v):
    try:
        if v is None:
            return None
        v = float(v)
        if math.isnan(v):
            return None
        return v
    except Exception:
        return None


def safe_row(df, *keys):
    if df is None or getattr(df, "empty", True):
        return None
    for key in keys:
        if key in df.index:
            return df.loc[key]
    return None


def pct_rank(series):
    ranked = series.rank(pct=True) * 100
    return ranked.fillna(0)


def pct_str(v, dec=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    return f"{v * 100:+.{dec}f}%"


def pct_plain(v, dec=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    return f"{v * 100:.{dec}f}%"


def money_str(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    return f"${v:,.2f}"


def billions_str(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    if v >= 1e12:
        return f"${v / 1e12:.1f}T"
    return f"${v / 1e9:.1f}B"


def mult_str(v, dec=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    return f"{v:.{dec}f}"


def arrow(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "→"
    if v > 0:
        return "↑"
    if v < 0:
        return "↓"
    return "→"


def premium_discount(sector_value, benchmark_value, pct_metric=False):
    if sector_value is None or benchmark_value is None:
        return "N/A"
    if pct_metric:
        diff = sector_value - benchmark_value
        return f"{diff * 100:+.1f}%"
    if benchmark_value == 0:
        return "N/A"
    return f"{((sector_value / benchmark_value) - 1) * 100:+.1f}%"


def stage_label(price, ma50, ma150, ma200, ma200_rising):
    vals = [price, ma50, ma150, ma200]
    if any(v is None for v in vals):
        return "N/A"
    if price > ma50 > ma150 > ma200 and ma200_rising:
        return "Stage 2"
    if price < ma50 < ma150 < ma200:
        return "Stage 4"
    if price < ma50 and ma50 >= ma150:
        return "Stage 3"
    return "Stage 1"


def pattern_label(pct_from_high, sepa_pass):
    if pct_from_high is None:
        return "no clear base identified"
    if sepa_pass and pct_from_high <= 0.10:
        return "trend continuation near highs"
    if sepa_pass and pct_from_high <= 0.20:
        return "tight base near highs"
    return "no clear base identified"


def fetch_screened_quotes():
    raw = {}
    for exch in EXCHANGES:
        for industry in SUBINDUSTRIES:
            offset = 0
            while True:
                query = yf.EquityQuery(
                    "and",
                    [
                        yf.EquityQuery("eq", ["exchange", exch]),
                        yf.EquityQuery("eq", ["sector", SECTOR_NAME]),
                        yf.EquityQuery("eq", ["industry", industry]),
                    ],
                )
                result = yf.screen(query, offset=offset, size=PAGE_SIZE)
                quotes = result.get("quotes", [])
                if not quotes:
                    break
                for q in quotes:
                    sym = q.get("symbol")
                    if not sym:
                        continue
                    q["screenIndustry"] = industry
                    raw[sym] = q
                offset += len(quotes)
                if len(quotes) < PAGE_SIZE:
                    break
                time.sleep(PAGE_DELAY)
            time.sleep(PAGE_DELAY)
    filtered = []
    for sym, q in raw.items():
        mcap = num(q.get("marketCap"))
        avg_vol = num(q.get("averageDailyVolume3Month"))
        if mcap is None or mcap < MIN_MCAP:
            continue
        if avg_vol is None or avg_vol < MIN_VOL:
            continue
        filtered.append(
            {
                "symbol": sym,
                "company": q.get("shortName") or q.get("longName") or sym,
                "exchange": q.get("exchange"),
                "screen_industry": q.get("screenIndustry"),
                "market_cap": mcap,
                "avg_volume": avg_vol,
                "screen_forward_pe": num(q.get("forwardPE")),
                "screen_price": num(q.get("regularMarketPrice")),
            }
        )
    filtered.sort(key=lambda x: x["market_cap"] or 0, reverse=True)
    return raw, filtered


def fetch_ticker_payload(symbol, max_retries=3):
    delay = TICKER_DELAY
    for attempt in range(max_retries):
        try:
            t = yf.Ticker(symbol)
            info = t.info
            income = t.income_stmt
            quarterly_income = t.quarterly_income_stmt
            earnings_estimate = t.earnings_estimate
            eps_revisions = t.eps_revisions
            hist = t.history(period="1y", auto_adjust=True)
            return info, income, quarterly_income, earnings_estimate, eps_revisions, hist
        except Exception as exc:
            if attempt == max_retries - 1:
                raise exc
            time.sleep(delay * (attempt + 2))
    raise RuntimeError(f"Failed to fetch {symbol}")


def build_rows(filtered_quotes):
    rows = []
    skipped = []
    for item in filtered_quotes:
        sym = item["symbol"]
        try:
            info, income, quarterly_income, earnings_estimate, eps_revisions, hist = fetch_ticker_payload(sym)
        except Exception as exc:
            skipped.append((sym, f"fetch_error: {exc}"))
            time.sleep(TICKER_DELAY)
            continue

        industry = info.get("industry") or item["screen_industry"]
        if not industry or "semiconductor" not in industry.lower():
            skipped.append((sym, f"industry_mismatch: {industry}"))
            time.sleep(TICKER_DELAY)
            continue

        rev_row = safe_row(income, "Total Revenue")
        eps_row = safe_row(income, "Diluted EPS", "Basic EPS")
        q_rev_row = safe_row(quarterly_income, "Total Revenue")

        rev_growth = None
        if rev_row is not None and len(rev_row) >= 2:
            r0, r1 = num(rev_row.iloc[0]), num(rev_row.iloc[1])
            if r0 is not None and r1 not in (None, 0):
                rev_growth = (r0 / r1) - 1

        eps_growth = None
        if eps_row is not None and len(eps_row) >= 2:
            e0, e1 = num(eps_row.iloc[0]), num(eps_row.iloc[1])
            if e0 is not None and e1 not in (None, 0) and e1 > 0:
                eps_growth = (e0 / e1) - 1

        qoq_revenue_growth = None
        if q_rev_row is not None and len(q_rev_row) >= 2:
            q0, q1 = num(q_rev_row.iloc[0]), num(q_rev_row.iloc[1])
            if q0 is not None and q1 not in (None, 0):
                qoq_revenue_growth = (q0 / q1) - 1

        est_revision = None
        if eps_revisions is not None and not eps_revisions.empty and "0y" in eps_revisions.index:
            row = eps_revisions.loc["0y"]
            up_30 = num(row.get("upLast30days"))
            down_30 = num(row.get("downLast30days"))
            if up_30 is not None and down_30 is not None:
                est_revision = up_30 - down_30
        elif earnings_estimate is not None and not earnings_estimate.empty and "0y" in earnings_estimate.index:
            est_revision = num(earnings_estimate.loc["0y"].get("growth"))

        price = num(info.get("currentPrice")) or num(info.get("regularMarketPrice")) or item["screen_price"]
        market_cap = num(info.get("marketCap")) or item["market_cap"]
        avg_volume = num(info.get("averageVolume")) or item["avg_volume"]
        fwd_pe = num(info.get("forwardPE")) or item["screen_forward_pe"]
        ev_ebitda = num(info.get("enterpriseToEbitda"))
        ps_ttm = num(info.get("priceToSalesTrailing12Months"))
        gross_margin = num(info.get("grossMargins"))
        target_price = num(info.get("targetMeanPrice"))

        rows.append(
            {
                "symbol": sym,
                "company": info.get("shortName") or item["company"],
                "exchange": item["exchange"],
                "industry": industry,
                "market_cap": market_cap,
                "avg_volume": avg_volume,
                "price": price,
                "forward_pe": fwd_pe,
                "ev_ebitda": ev_ebitda,
                "ps_ttm": ps_ttm,
                "gross_margin": gross_margin,
                "target_price": target_price,
                "rev_growth": rev_growth,
                "eps_growth": eps_growth,
                "qoq_revenue_growth": qoq_revenue_growth,
                "estimate_revision": est_revision,
                "estimate_arrow": arrow(est_revision),
                "history": hist.copy() if hist is not None else pd.DataFrame(),
            }
        )
        time.sleep(TICKER_DELAY)
    return rows, skipped


def compute_returns(symbols):
    data = yf.download(symbols, period="1y", auto_adjust=True, progress=False, threads=True)["Close"]
    if isinstance(data, pd.Series):
        data = data.to_frame()
    data.index = pd.to_datetime(data.index).tz_localize(None)
    end_date = data.index.max()

    def ret(series, start_date):
        series = series.dropna()
        if series.empty:
            return None
        eligible = series[series.index <= start_date]
        if eligible.empty:
            start_price = series.iloc[0]
        else:
            start_price = eligible.iloc[-1]
        end_price = series.iloc[-1]
        if start_price in (None, 0) or pd.isna(start_price):
            return None
        return (end_price / start_price) - 1

    periods = {
        "YTD": dt.datetime(end_date.year, 1, 1),
        "3M": end_date - pd.DateOffset(months=3),
        "6M": end_date - pd.DateOffset(months=6),
        "12M": end_date - pd.DateOffset(years=1),
    }
    results = {}
    for period_name, start_date in periods.items():
        results[period_name] = {}
        for sym in symbols:
            series = data[sym] if sym in data.columns else pd.Series(dtype=float)
            results[period_name][sym] = ret(series, pd.Timestamp(start_date))
    return results


def sepa_snapshot(hist):
    if hist is None or hist.empty or len(hist) < 200:
        return {
            "price": None,
            "ma50": None,
            "ma150": None,
            "ma200": None,
            "ma200_rising": False,
            "pct_above_low": None,
            "pct_from_high": None,
            "pass": False,
            "score": 0,
            "stage": "N/A",
            "pattern": "no clear base identified",
        }
    close = hist["Close"].dropna()
    if len(close) < 200:
        return {
            "price": None,
            "ma50": None,
            "ma150": None,
            "ma200": None,
            "ma200_rising": False,
            "pct_above_low": None,
            "pct_from_high": None,
            "pass": False,
            "score": 0,
            "stage": "N/A",
            "pattern": "no clear base identified",
        }
    price = num(close.iloc[-1])
    ma50 = num(close.rolling(50).mean().iloc[-1])
    ma150 = num(close.rolling(150).mean().iloc[-1])
    ma200 = num(close.rolling(200).mean().iloc[-1])
    ma200_1m = num(close.rolling(200).mean().iloc[-22]) if len(close) > 222 else None
    ma200_rising = bool(ma200 is not None and ma200_1m is not None and ma200 > ma200_1m)
    high_52w = num(close.max())
    low_52w = num(close.min())
    pct_above_low = None if low_52w in (None, 0) or price is None else (price - low_52w) / low_52w
    pct_from_high = None if high_52w in (None, 0) or price is None else (high_52w - price) / high_52w
    ma_aligned = all(v is not None for v in [price, ma50, ma150, ma200]) and price > ma50 > ma150 > ma200
    sepa_pass = bool(
        ma_aligned
        and ma200_rising
        and pct_above_low is not None and pct_above_low >= 0.30
        and pct_from_high is not None and pct_from_high <= 0.25
    )
    checks = [
        price is not None and ma150 is not None and price > ma150,
        price is not None and ma200 is not None and price > ma200,
        ma150 is not None and ma200 is not None and ma150 > ma200,
        ma200_rising,
        ma50 is not None and ma150 is not None and ma50 > ma150,
        ma50 is not None and ma200 is not None and ma50 > ma200,
        pct_above_low is not None and pct_above_low >= 0.30,
        pct_from_high is not None and pct_from_high <= 0.25,
    ]
    score = sum(bool(x) for x in checks)
    return {
        "price": price,
        "ma50": ma50,
        "ma150": ma150,
        "ma200": ma200,
        "ma200_rising": ma200_rising,
        "pct_above_low": pct_above_low,
        "pct_from_high": pct_from_high,
        "pass": sepa_pass,
        "score": score,
        "stage": stage_label(price, ma50, ma150, ma200, ma200_rising),
        "pattern": pattern_label(pct_from_high, sepa_pass),
    }


def median_or_none(series):
    series = pd.Series(series).dropna()
    if series.empty:
        return None
    return float(series.median())


def build_report(df, top20, sepa_table, leaders, performance, skipped):
    median_market_cap = median_or_none(df["market_cap"])
    sector_forward_pe = median_or_none(df.loc[df["forward_pe"] > 0, "forward_pe"])
    sector_ev_ebitda = median_or_none(df.loc[df["ev_ebitda"] > 0, "ev_ebitda"])
    sector_ps = median_or_none(df.loc[df["ps_ttm"] > 0, "ps_ttm"])
    sector_gm = median_or_none(df.loc[df["gross_margin"] >= 0, "gross_margin"])

    qqq_info = yf.Ticker("QQQ").info
    qqq_forward_pe = num(qqq_info.get("forwardPE"))
    qqq_ev_ebitda = num(qqq_info.get("enterpriseToEbitda"))
    qqq_ps = num(qqq_info.get("priceToSalesTrailing12Months"))
    qqq_gm = num(qqq_info.get("grossMargins"))

    lines = []
    lines.append(f"# Sector Analysis: Semiconductors — {DATA_DATE}")
    lines.append("")
    lines.append("## Sector Overview")
    lines.append(f"- Stocks analyzed: {len(df)} (after filters: MCap ≥ $300M, Avg Vol ≥ 100K)")
    lines.append(f"- Median market cap: {billions_str(median_market_cap)}")
    lines.append(f"- Data date: {DATA_DATE} (source: Yahoo Finance via yfinance)")
    lines.append("")
    lines.append("## Performance vs QQQ")
    lines.append("| Period | XLK (Technology proxy) | QQQ | Relative |")
    lines.append("|---|---|---|---|")
    for period in ["YTD", "3M", "6M", "12M"]:
        xlk_ret = performance.get(period, {}).get("XLK")
        qqq_ret = performance.get(period, {}).get("QQQ")
        rel = None if xlk_ret is None or qqq_ret is None else xlk_ret - qqq_ret
        lines.append(f"| {period} | {pct_str(xlk_ret)} | {pct_str(qqq_ret)} | {pct_str(rel)} |")
    lines.append("")
    lines.append("## Sector Valuation Summary")
    lines.append("| Metric | Sector Median | QQQ | Premium/Discount |")
    lines.append("|---|---|---|---|")
    lines.append(f"| Forward P/E | {mult_str(sector_forward_pe)}x | {mult_str(qqq_forward_pe)}x | {premium_discount(sector_forward_pe, qqq_forward_pe)} |")
    lines.append(f"| EV/EBITDA | {mult_str(sector_ev_ebitda)}x | {mult_str(qqq_ev_ebitda)}x | {premium_discount(sector_ev_ebitda, qqq_ev_ebitda)} |")
    lines.append(f"| P/S (TTM) | {mult_str(sector_ps)}x | {mult_str(qqq_ps)}x | {premium_discount(sector_ps, qqq_ps)} |")
    lines.append(f"| Gross Margin | {pct_plain(sector_gm)} | {pct_plain(qqq_gm)} | {premium_discount(sector_gm, qqq_gm, pct_metric=True)} |")
    lines.append("")
    lines.append("## Top 20 Stocks by Growth Rank")
    lines.append("| Rank | Ticker | Company | Rev Growth | EPS Growth | Est Rev | Fwd P/E | EV/EBITDA | Score |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for idx, row in enumerate(top20.itertuples(index=False), 1):
        est_text = f"{row.estimate_arrow} {row.estimate_revision:.0f}" if row.estimate_revision is not None else "→"
        lines.append(
            f"| {idx} | {row.symbol} | {row.company} | {pct_str(row.rev_growth)} | {pct_str(row.eps_growth)} | {est_text} | {mult_str(row.forward_pe)} | {mult_str(row.ev_ebitda)} | {row.composite_score:.0f} |"
        )
    lines.append("")
    lines.append("## SEPA-Qualifying Stocks")
    lines.append("| Ticker | Price | 50MA | 150MA | 200MA | 200MA Rising | % Above 52W Low | % From 52W High | Pass |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for row in sepa_table:
        lines.append(
            f"| {row['symbol']} | {money_str(row['price'])} | {money_str(row['ma50'])} | {money_str(row['ma150'])} | {money_str(row['ma200'])} | {'Yes' if row['ma200_rising'] else 'No'} | {pct_plain(row['pct_above_low'])} | {pct_plain(row['pct_from_high'])} | {'Yes' if row['pass'] else 'No'} |"
        )
    lines.append("")
    lines.append("## Sector Leaders Shortlist")
    lines.append("")
    for idx, row in enumerate(leaders, 1):
        lines.append(f"### {idx}. {row['symbol']} — {row['company']}")
        lines.append(f"- **Growth:** Rev {pct_str(row['rev_growth'])}, EPS {pct_str(row['eps_growth'])}, estimates revising {row['estimate_arrow']}")
        lines.append(f"- **Valuation:** Fwd P/E {mult_str(row['forward_pe'])}x (vs sector median {mult_str(sector_forward_pe)}x)")
        lines.append(f"- **Technical:** SEPA {row['sepa_score']}/8, {row['stage']}, {row['pattern']}")
        lines.append(f"- **Thesis:** {row['thesis']}")
        lines.append("")
    lines.append("## Macro Context")
    lines.append("### Tailwinds")
    lines.append("- AI server, accelerator, and memory demand continues to support leading-edge semiconductor revenue and pricing.")
    lines.append("- U.S. semiconductor manufacturing capacity expansion remains a medium-term support, with industry data pointing to stronger domestic capex and supply-chain resilience (source: Semiconductor Industry Association website).")
    lines.append("- Advanced packaging, networking, and equipment demand should keep capital spending elevated across high-performance compute supply chains.")
    lines.append("")
    lines.append("### Headwinds")
    lines.append("- Export controls and geopolitical restrictions remain a risk for China-exposed semiconductor companies and equipment vendors.")
    lines.append("- End-demand outside AI remains cyclical, so auto, industrial, and consumer electronics softness can still pressure utilization and margins.")
    lines.append("- Many AI-linked names are already trading at elevated multiples, increasing downside if revenue growth or estimate revisions cool.")
    lines.append("")
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    return {
        "sector_forward_pe": sector_forward_pe,
        "skipped": skipped,
    }


def make_thesis(row, sector_forward_pe):
    growth_good = (row.get("rev_growth") or -999) > 0.15
    revisions_up = (row.get("estimate_revision") or 0) > 0
    cheap_vs_sector = row.get("forward_pe") is not None and sector_forward_pe is not None and row.get("forward_pe") < sector_forward_pe
    if growth_good and revisions_up and cheap_vs_sector and row.get("sepa_pass"):
        return "Combines above-peer growth, positive estimate momentum, and a constructive trend template while still trading below the group median multiple."
    if growth_good and revisions_up and row.get("sepa_pass"):
        return "Shows strong fundamental momentum and a bullish technical structure, though valuation already discounts a meaningful portion of the near-term upside."
    if row.get("sepa_pass") and cheap_vs_sector:
        return "Offers a cleaner risk-reward profile than many peers thanks to supportive trend alignment and a multiple that remains reasonable for the group."
    return "Ranks well on the sector composite and remains a credible semiconductor leader, but investors should watch execution closely because at least one of valuation, revisions, or technicals is less compelling."


def main():
    raw_quotes, filtered_quotes = fetch_screened_quotes()
    rows, skipped = build_rows(filtered_quotes)
    if not rows:
        raise SystemExit("No semiconductor stocks were enriched successfully.")

    df = pd.DataFrame(rows)
    for col in ["rev_growth", "eps_growth", "estimate_revision"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["rev_score"] = pct_rank(df["rev_growth"])
    df["eps_score"] = pct_rank(df["eps_growth"])
    df["est_score"] = pct_rank(df["estimate_revision"])
    df["composite_score"] = (df["rev_score"] * 0.4) + (df["eps_score"] * 0.3) + (df["est_score"] * 0.3)
    df = df.sort_values(["composite_score", "market_cap"], ascending=[False, False]).reset_index(drop=True)

    top20 = df.head(TOP_N).copy()
    sepa_rows = []
    sepa_map = {}
    for _, row in top20.iterrows():
        snap = sepa_snapshot(row["history"])
        snap["symbol"] = row["symbol"]
        sepa_rows.append(snap)
        sepa_map[row["symbol"]] = snap

    df["sepa_pass"] = df["symbol"].map(lambda s: sepa_map.get(s, {}).get("pass", False))
    df["sepa_score"] = df["symbol"].map(lambda s: sepa_map.get(s, {}).get("score", 0))
    df["stage"] = df["symbol"].map(lambda s: sepa_map.get(s, {}).get("stage", "N/A"))
    df["pattern"] = df["symbol"].map(lambda s: sepa_map.get(s, {}).get("pattern", "no clear base identified"))

    sector_forward_pe = median_or_none(df.loc[df["forward_pe"] > 0, "forward_pe"])
    top_quintile_threshold = df["composite_score"].quantile(0.8)
    df["leader_score"] = 0
    df.loc[df["composite_score"] >= top_quintile_threshold, "leader_score"] += 1
    if sector_forward_pe is not None:
        df.loc[(df["forward_pe"] > 0) & (df["forward_pe"] < 2 * sector_forward_pe), "leader_score"] += 1
    df.loc[df["sepa_pass"] == True, "leader_score"] += 1
    df.loc[df["estimate_revision"] > 0, "leader_score"] += 1

    leaders_df = df[df["leader_score"] >= 3].copy().sort_values(["leader_score", "composite_score", "market_cap"], ascending=[False, False, False]).head(10)
    leaders = []
    for _, row in leaders_df.iterrows():
        snap = sepa_map.get(row["symbol"], sepa_snapshot(row["history"]))
        leaders.append(
            {
                "symbol": row["symbol"],
                "company": row["company"],
                "rev_growth": row["rev_growth"],
                "eps_growth": row["eps_growth"],
                "estimate_arrow": row["estimate_arrow"],
                "forward_pe": row["forward_pe"],
                "sepa_score": snap["score"],
                "stage": snap["stage"],
                "pattern": snap["pattern"],
                "sepa_pass": snap["pass"],
                "thesis": make_thesis({**row.to_dict(), **snap}, sector_forward_pe),
            }
        )

    performance = compute_returns(["XLK", "QQQ"])
    build_report(df, top20, sepa_rows, leaders, performance, skipped)
    print(f"Report written: {REPORT_PATH}")
    print(f"Raw screened symbols: {len(raw_quotes)}")
    print(f"Filtered symbols: {len(filtered_quotes)}")
    print(f"Enriched symbols: {len(df)}")
    print(f"Skipped symbols: {len(skipped)}")


if __name__ == "__main__":
    main()
