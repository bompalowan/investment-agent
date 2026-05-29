from __future__ import annotations

import csv
import datetime as dt
import json
import math
import os
import statistics
import time
import warnings
from dataclasses import dataclass

import pandas as pd

warnings.filterwarnings("ignore")

try:
    import yfinance as yf
except Exception:
    import subprocess
    import sys

    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "yfinance"])
    import yfinance as yf

OUT_DIR = "/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/sector-analysis-workspace/iteration-1/eval-2-sector-vs-qqq/without_skill/outputs"
EXCHANGES = ["NMS", "NGM", "NCM"]
SECTOR = "Technology"
MIN_MCAP = 300e6
MIN_VOL = 100_000
PAGE_SIZE = 250
DOWNLOAD_CHUNK = 40
FUNDAMENTAL_LIMIT = 15

REPORT_PATH = os.path.join(OUT_DIR, "tech_vs_qqq_report.md")
RANKINGS_CSV = os.path.join(OUT_DIR, "tech_vs_qqq_rankings.csv")
LEADERS_CSV = os.path.join(OUT_DIR, "tech_vs_qqq_leaders.csv")
SUMMARY_JSON = os.path.join(OUT_DIR, "tech_vs_qqq_summary.json")
CHART_PATH = os.path.join(OUT_DIR, "tech_vs_qqq_chart.png")


@dataclass
class StockRow:
    symbol: str
    name: str
    exchange: str
    market_cap: float | None
    avg_volume: float | None
    forward_pe: float | None
    price: float | None


def safe_float(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def pct(value):
    value = safe_float(value)
    return "N/A" if value is None else f"{value:+.1f}%"


def mult(value):
    value = safe_float(value)
    return "N/A" if value is None else f"{value:.1f}x"


def money(value):
    value = safe_float(value)
    if value is None:
        return "N/A"
    if abs(value) >= 1e12:
        return f"${value / 1e12:.2f}T"
    if abs(value) >= 1e9:
        return f"${value / 1e9:.2f}B"
    if abs(value) >= 1e6:
        return f"${value / 1e6:.0f}M"
    return f"${value:,.0f}"


def pct_rank(series: pd.Series, ascending: bool = True) -> pd.Series:
    valid = series.dropna()
    if valid.empty:
        return pd.Series(index=series.index, dtype=float)
    ranked = valid.rank(pct=True, ascending=ascending) * 100.0
    return ranked.reindex(series.index)


def fetch_sector_universe() -> list[StockRow]:
    rows: dict[str, StockRow] = {}
    for exchange in EXCHANGES:
        query = yf.EquityQuery(
            "and",
            [
                yf.EquityQuery("eq", ["exchange", exchange]),
                yf.EquityQuery("eq", ["sector", SECTOR]),
            ],
        )
        offset = 0
        while True:
            result = yf.screen(query, offset=offset, size=PAGE_SIZE)
            quotes = result.get("quotes", [])
            if not quotes:
                break
            for quote in quotes:
                symbol = quote.get("symbol")
                if not symbol or symbol in rows:
                    continue
                rows[symbol] = StockRow(
                    symbol=symbol,
                    name=quote.get("shortName") or quote.get("longName") or symbol,
                    exchange=exchange,
                    market_cap=safe_float(quote.get("marketCap")),
                    avg_volume=safe_float(quote.get("averageDailyVolume3Month")),
                    forward_pe=safe_float(quote.get("forwardPE")),
                    price=safe_float(quote.get("regularMarketPrice")),
                )
            offset += len(quotes)
            if len(quotes) < PAGE_SIZE:
                break
            time.sleep(0.15)
    return sorted(rows.values(), key=lambda row: (-(row.market_cap or 0), row.symbol))


def batch(items, size):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def extract_close_frame(raw, chunk):
    if raw is None or raw.empty:
        return pd.DataFrame()
    if isinstance(raw.columns, pd.MultiIndex):
        if "Close" in raw.columns.get_level_values(0):
            close = raw["Close"].copy()
        elif "Adj Close" in raw.columns.get_level_values(0):
            close = raw["Adj Close"].copy()
        else:
            return pd.DataFrame()
        if isinstance(close, pd.Series):
            close = close.to_frame(chunk[0])
        return close
    if len(chunk) == 1:
        if "Close" in raw.columns:
            return raw[["Close"]].rename(columns={"Close": chunk[0]})
        if "Adj Close" in raw.columns:
            return raw[["Adj Close"]].rename(columns={"Adj Close": chunk[0]})
    return pd.DataFrame()


def compute_return(series: pd.Series, lookback_days: int) -> float | None:
    clean = series.dropna()
    if len(clean) < max(3, lookback_days // 5):
        return None
    end = float(clean.iloc[-1])
    if lookback_days >= len(clean):
        start = float(clean.iloc[0])
    else:
        start = float(clean.iloc[-lookback_days])
    if not start:
        return None
    return (end / start - 1.0) * 100.0


def compute_max_drawdown(series: pd.Series) -> float | None:
    clean = series.dropna()
    if clean.empty:
        return None
    running_max = clean.cummax()
    dd = clean / running_max - 1.0
    return float(dd.min() * 100.0)


def compute_volatility(series: pd.Series) -> float | None:
    clean = series.dropna()
    if len(clean) < 30:
        return None
    rets = clean.pct_change().dropna()
    if rets.empty:
        return None
    return float(rets.std() * (252 ** 0.5) * 100.0)


def compute_max_abs_daily_move(series: pd.Series) -> float | None:
    clean = series.dropna()
    if len(clean) < 5:
        return None
    rets = clean.pct_change().dropna().abs()
    if rets.empty:
        return None
    return float(rets.max() * 100.0)


def sepa_metrics(series: pd.Series) -> dict[str, object]:
    clean = series.dropna()
    if len(clean) < 200:
        return {
            "sepa_pass": False,
            "price": None,
            "ma50": None,
            "ma150": None,
            "ma200": None,
            "pct_above_low": None,
            "pct_from_high": None,
            "ma200_rising": False,
        }
    ma50_series = clean.rolling(50).mean()
    ma150_series = clean.rolling(150).mean()
    ma200_series = clean.rolling(200).mean()
    price = float(clean.iloc[-1])
    ma50 = safe_float(ma50_series.iloc[-1])
    ma150 = safe_float(ma150_series.iloc[-1])
    ma200 = safe_float(ma200_series.iloc[-1])
    ma200_prev = safe_float(ma200_series.iloc[-22]) if len(ma200_series.dropna()) > 22 else None
    high_52w = safe_float(clean.max())
    low_52w = safe_float(clean.min())
    pct_above_low = ((price / low_52w) - 1.0) * 100.0 if price and low_52w else None
    pct_from_high = ((high_52w / price) - 1.0) * 100.0 if price and high_52w else None
    ma_aligned = bool(price and ma50 and ma150 and ma200 and price > ma50 > ma150 > ma200)
    ma200_rising = bool(ma200 is not None and ma200_prev is not None and ma200 > ma200_prev)
    pass_flag = bool(
        ma_aligned
        and ma200_rising
        and pct_above_low is not None and pct_above_low >= 30
        and pct_from_high is not None and pct_from_high <= 25
    )
    return {
        "sepa_pass": pass_flag,
        "price": price,
        "ma50": ma50,
        "ma150": ma150,
        "ma200": ma200,
        "pct_above_low": pct_above_low,
        "pct_from_high": pct_from_high,
        "ma200_rising": ma200_rising,
    }


def download_history(symbols: list[str]) -> pd.DataFrame:
    pieces = []
    for chunk in batch(symbols, DOWNLOAD_CHUNK):
        raw = yf.download(
            tickers=chunk,
            period="1y",
            interval="1d",
            auto_adjust=True,
            progress=False,
            group_by="column",
            threads=True,
        )
        close = extract_close_frame(raw, chunk)
        if not close.empty:
            pieces.append(close)
        time.sleep(0.1)
    if not pieces:
        return pd.DataFrame()
    merged = pd.concat(pieces, axis=1)
    merged = merged.loc[:, ~merged.columns.duplicated()].sort_index()
    return merged


def fetch_fundamentals(symbols: list[str]) -> dict[str, dict[str, object]]:
    fundamentals: dict[str, dict[str, object]] = {}
    for symbol in symbols:
        try:
            t = yf.Ticker(symbol)
            inc = t.income_stmt
            ee = t.earnings_estimate
            rev_growth = None
            eps_growth = None
            est_rev = None

            if inc is not None and not inc.empty and "Total Revenue" in inc.index:
                rev = inc.loc["Total Revenue"].dropna()
                if len(rev) >= 2 and safe_float(rev.iloc[0]) and safe_float(rev.iloc[1]):
                    rev_growth = (float(rev.iloc[0]) / float(rev.iloc[1]) - 1.0) * 100.0

            eps_row_name = next((name for name in ["Diluted EPS", "Basic EPS"] if inc is not None and not inc.empty and name in inc.index), None)
            if eps_row_name:
                eps = inc.loc[eps_row_name].dropna()
                if len(eps) >= 2 and safe_float(eps.iloc[1]) not in (None, 0):
                    prior = float(eps.iloc[1])
                    current = float(eps.iloc[0])
                    eps_growth = (current / abs(prior) - 1.0) * 100.0 if prior > 0 else None

            if ee is not None and not ee.empty and "0y" in ee.index:
                row = ee.loc["0y"]
                avg = safe_float(row.get("avg"))
                prev_30d = safe_float(row.get("-30d")) if "-30d" in row.index else None
                if avg is not None and prev_30d not in (None, 0):
                    est_rev = (avg / abs(prev_30d) - 1.0) * 100.0

            fundamentals[symbol] = {
                "rev_growth": rev_growth,
                "eps_growth": eps_growth,
                "estimate_revision": est_rev,
            }
        except Exception:
            fundamentals[symbol] = {
                "rev_growth": None,
                "eps_growth": None,
                "estimate_revision": None,
            }
        time.sleep(0.25)
    return fundamentals


def write_csv(path: str, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def maybe_make_chart(price_frame: pd.DataFrame, leaders: list[str]) -> str | None:
    try:
        import matplotlib.pyplot as plt
    except Exception:
        return None

    series_map = {}
    for symbol in ["QQQ"] + leaders:
        if symbol not in price_frame.columns:
            continue
        clean = price_frame[symbol].dropna()
        if len(clean) < 30:
            continue
        base = float(clean.iloc[0])
        if not base:
            continue
        series_map[symbol] = clean / base * 100.0
    if len(series_map) < 2:
        return None

    plt.figure(figsize=(11, 6))
    for symbol, series in series_map.items():
        lw = 2.8 if symbol == "QQQ" else 1.9
        alpha = 1.0 if symbol == "QQQ" else 0.85
        plt.plot(series.index, series.values, label=symbol, linewidth=lw, alpha=alpha)
    plt.title("NASDAQ Tech Leaders vs QQQ — Normalized 1Y Performance")
    plt.ylabel("Start = 100")
    plt.xlabel("")
    plt.grid(alpha=0.25)
    plt.legend(ncol=3)
    plt.tight_layout()
    plt.savefig(CHART_PATH, dpi=180)
    plt.close()
    return CHART_PATH


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    data_date = dt.date.today().isoformat()
    timestamp_utc = dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M UTC")

    universe = fetch_sector_universe()
    eligible = [
        row for row in universe
        if (row.market_cap or 0) >= MIN_MCAP and (row.avg_volume or 0) >= MIN_VOL
    ]
    symbols = [row.symbol for row in eligible]

    price_frame = download_history(symbols + ["QQQ"])
    if "QQQ" not in price_frame.columns:
        raise RuntimeError("QQQ price history download failed")

    qqq_series = price_frame["QQQ"].dropna()
    qqq_1y = compute_return(qqq_series, len(qqq_series))
    qqq_6m = compute_return(qqq_series, 126)
    qqq_3m = compute_return(qqq_series, 63)

    rows = []
    for row in eligible:
        if row.symbol not in price_frame.columns:
            continue
        series = price_frame[row.symbol].dropna()
        if len(series) < 126:
            continue
        one_year = compute_return(series, len(series))
        six_month = compute_return(series, 126)
        three_month = compute_return(series, 63)
        max_dd = compute_max_drawdown(series)
        vol = compute_volatility(series)
        sepa = sepa_metrics(series)
        rows.append({
            "symbol": row.symbol,
            "name": row.name,
            "exchange": row.exchange,
            "market_cap": row.market_cap,
            "avg_volume": row.avg_volume,
            "forward_pe": row.forward_pe,
            "price": row.price,
            "return_1y": one_year,
            "return_6m": six_month,
            "return_3m": three_month,
            "alpha_1y": None if one_year is None or qqq_1y is None else one_year - qqq_1y,
            "alpha_6m": None if six_month is None or qqq_6m is None else six_month - qqq_6m,
            "alpha_3m": None if three_month is None or qqq_3m is None else three_month - qqq_3m,
            "max_drawdown": max_dd,
            "volatility": vol,
            "max_abs_daily_move": compute_max_abs_daily_move(series),
            **sepa,
        })

    df = pd.DataFrame(rows)
    if df.empty:
        raise RuntimeError("No eligible technology stocks with usable price history")

    df["score"] = (
        pct_rank(df["alpha_1y"], ascending=True).fillna(0) * 0.50
        + pct_rank(df["alpha_6m"], ascending=True).fillna(0) * 0.20
        + pct_rank(df["alpha_3m"], ascending=True).fillna(0) * 0.15
        + pct_rank(-df["max_drawdown"], ascending=True).fillna(0) * 0.10
        + df["sepa_pass"].astype(int) * 5.0
    )
    df = df.sort_values(["score", "alpha_1y", "return_1y"], ascending=[False, False, False]).reset_index(drop=True)

    quality_mask = (
        (df["market_cap"] >= 1e9)
        & (df["avg_volume"] >= 300_000)
        & (df["price"] >= 5)
        & (df["alpha_1y"] > 0)
        & (df["return_1y"].between(-80, 500))
        & (df["max_abs_daily_move"].fillna(999) <= 60)
    )
    leader_candidates = df.loc[quality_mask].copy()
    if leader_candidates.empty:
        leader_candidates = df.loc[(df["alpha_1y"] > 0) & (df["max_abs_daily_move"].fillna(999) <= 60)].copy()

    leader_symbols = leader_candidates.head(FUNDAMENTAL_LIMIT)["symbol"].tolist()
    fundamentals = fetch_fundamentals(leader_symbols)
    for col in ["rev_growth", "eps_growth", "estimate_revision"]:
        df[col] = df["symbol"].map(lambda s: fundamentals.get(s, {}).get(col))
        leader_candidates[col] = leader_candidates["symbol"].map(lambda s: fundamentals.get(s, {}).get(col))

    leaders = leader_candidates.head(15).copy()
    if leaders.empty:
        leaders = df.head(10).copy()

    returns = df["return_1y"].dropna()
    alpha_series = df["alpha_1y"].dropna()
    lower, upper = returns.quantile(0.05), returns.quantile(0.95)
    winsorized_basket = returns.clip(lower=lower, upper=upper) if not returns.empty else returns
    sepa_count = int(df["sepa_pass"].fillna(False).sum())

    chart = maybe_make_chart(price_frame, leaders.head(5)["symbol"].tolist())

    ranking_rows = df.to_dict(orient="records")
    leader_rows = leaders.to_dict(orient="records")
    write_csv(RANKINGS_CSV, ranking_rows, list(df.columns))
    write_csv(LEADERS_CSV, leader_rows, list(leaders.columns))

    summary = {
        "data_date": data_date,
        "generated_at_utc": timestamp_utc,
        "source": "Yahoo Finance via yfinance",
        "universe_size": len(universe),
        "eligible_size": len(eligible),
        "ranked_size": int(len(df)),
        "qqq_return_1y_pct": qqq_1y,
        "qqq_return_6m_pct": qqq_6m,
        "qqq_return_3m_pct": qqq_3m,
        "winsorized_equal_weight_tech_return_1y_pct": float(winsorized_basket.mean()) if not winsorized_basket.empty else None,
        "median_tech_alpha_1y_pct": float(alpha_series.median()) if not alpha_series.empty else None,
        "sepa_pass_count": sepa_count,
        "leaders": leaders.head(10)[["symbol", "name", "return_1y", "alpha_1y", "score"]].to_dict(orient="records"),
        "files": {
            "report": REPORT_PATH,
            "rankings_csv": RANKINGS_CSV,
            "leaders_csv": LEADERS_CSV,
            "chart_png": chart,
        },
    }
    with open(SUMMARY_JSON, "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    sector_median_fwd_pe = statistics.median([x for x in df["forward_pe"].dropna().tolist() if x > 0]) if df["forward_pe"].dropna().tolist() else None

    lines = []
    lines += [
        f"# Technology Stocks vs QQQ — {data_date}",
        "",
        "> Research/education only. Not financial advice.",
        f"> Data date: {data_date} · Generated: {timestamp_utc} · Source: Yahoo Finance via yfinance",
        "",
        "## Snapshot",
        "",
        f"- NASDAQ technology stocks found via screener: **{len(universe)}**",
        f"- After liquidity filters (market cap ≥ $300M, avg volume ≥ 100K): **{len(eligible)}**",
        f"- Stocks with usable 1Y price history ranked: **{len(df)}**",
        f"- QQQ total return, last year: **{pct(qqq_1y)}**",
        f"- Winsorized equal-weight tech basket return, last year: **{pct(float(winsorized_basket.mean()) if not winsorized_basket.empty else None)}**",
        f"- Median stock alpha vs QQQ, last year: **{pct(float(alpha_series.median()) if not alpha_series.empty else None)}**",
        f"- SEPA quick-screen passes: **{sepa_count} / {len(df)}**",
        f"- Sector median forward P/E: **{mult(sector_median_fwd_pe)}**",
        "",
        "## Takeaways",
        "",
        f"- QQQ returned **{pct(qqq_1y)}** over the last year; the winsorized equal-weight tech basket returned **{pct(float(winsorized_basket.mean()) if not winsorized_basket.empty else None)}**. With median alpha at **{pct(float(alpha_series.median()) if not alpha_series.empty else None)}**, the sector was skewed by a subset of strong winners rather than uniform outperformance.",
        f"- The leader list was quality-screened to remove likely corporate-action distortions (market cap ≥ $1B, price ≥ $5, avg volume ≥ 300K, sane daily moves). **{sepa_count}** names still passed the quick SEPA template across the full ranked universe.",
        f"- Median 1Y alpha vs QQQ was **{pct(float(alpha_series.median()) if not alpha_series.empty else None)}**, so leadership was selective rather than universal.",
        "",
        "## Leaders vs QQQ",
        "",
        "| Rank | Ticker | Company | 1Y Return | Alpha vs QQQ | 6M Alpha | 3M Alpha | Max DD | Fwd P/E | SEPA | Rev YoY | EPS YoY | Est Rev | Score |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|",
    ]

    for idx, row in enumerate(leaders.itertuples(index=False), start=1):
        lines.append(
            f"| {idx} | {row.symbol} | {row.name} | {pct(row.return_1y)} | {pct(row.alpha_1y)} | {pct(row.alpha_6m)} | {pct(row.alpha_3m)} | {pct(row.max_drawdown)} | {mult(row.forward_pe)} | {'✅' if row.sepa_pass else '—'} | {pct(row.rev_growth)} | {pct(row.eps_growth)} | {pct(row.estimate_revision)} | {row.score:.1f} |"
        )

    lines += [
        "",
        "## Top 10 by Absolute 1Y Return (Quality-Screened)",
        "",
        "| Ticker | Company | 1Y Return | Alpha vs QQQ | Max DD | SEPA |",
        "|---|---|---:|---:|---:|---|",
    ]
    for row in leader_candidates.sort_values(["return_1y", "alpha_1y"], ascending=[False, False]).head(10).itertuples(index=False):
        lines.append(
            f"| {row.symbol} | {row.name} | {pct(row.return_1y)} | {pct(row.alpha_1y)} | {pct(row.max_drawdown)} | {'✅' if row.sepa_pass else '—'} |"
        )

    lines += [
        "",
        "## Top 10 SEPA-Qualifying Trend Leaders",
        "",
        "| Ticker | Company | 1Y Return | Alpha vs QQQ | Price | 50MA | 150MA | 200MA | % Above 52W Low | % From 52W High |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    sepa_df = leader_candidates[leader_candidates["sepa_pass"]].sort_values(["alpha_1y", "return_1y"], ascending=[False, False]).head(10)
    for row in sepa_df.itertuples(index=False):
        lines.append(
            f"| {row.symbol} | {row.name} | {pct(row.return_1y)} | {pct(row.alpha_1y)} | {money(row.price)} | {money(row.ma50)} | {money(row.ma150)} | {money(row.ma200)} | {pct(row.pct_above_low)} | {pct(row.pct_from_high)} |"
        )

    lines += [
        "",
        "## Method",
        "",
        "1. Pulled NASDAQ Technology stocks from the Yahoo Finance screener across NMS, NGM, and NCM.",
        "2. Applied filters: market cap ≥ $300M and 3-month average daily volume ≥ 100K shares.",
        "3. Downloaded 1 year of daily prices for each eligible ticker plus QQQ using yfinance.",
        "4. Ranked names using a blended leadership score: 1Y alpha vs QQQ (50%), 6M alpha (20%), 3M alpha (15%), shallower max drawdown (10%), plus a small boost for passing a SEPA-style trend template.",
        "5. Quality-screened the leader shortlist to reduce likely corporate-action distortions: market cap ≥ $1B, avg volume ≥ 300K, price ≥ $5, 1Y return between -80% and +500%, and max daily move ≤ 60%.",
        "6. Added revenue growth, EPS growth, and estimate revision context for the final leader candidates where available.",
        "",
        "## Output Files",
        "",
        f"- Report: `{REPORT_PATH}`",
        f"- Full rankings CSV: `{RANKINGS_CSV}`",
        f"- Leaders CSV: `{LEADERS_CSV}`",
        f"- Summary JSON: `{SUMMARY_JSON}`",
        f"- Chart: `{chart}`" if chart else "- Chart: not generated (matplotlib unavailable)",
        "",
    ]

    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))

    print(json.dumps(summary, indent=2))
    print(f"\nSaved report to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
