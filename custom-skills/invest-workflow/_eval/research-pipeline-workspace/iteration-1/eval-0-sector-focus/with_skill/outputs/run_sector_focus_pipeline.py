import math
import time
import warnings
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

warnings.filterwarnings("ignore")

OUTPUT_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/research-pipeline-workspace/iteration-1/eval-0-sector-focus/with_skill/outputs")
REPORTS_DIR = OUTPUT_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
DATA_DATE = date.today()
DATE_STR = DATA_DATE.isoformat()
PIPELINE_REPORT = OUTPUT_DIR / f"pipeline-nasdaq-semiconductors-{DATE_STR}.md"
SECTOR_REPORT = REPORTS_DIR / f"sector-Semiconductors-{DATE_STR}.md"
RANKING_CSV = OUTPUT_DIR / f"semiconductor-sector-ranking-{DATE_STR}.csv"

SECTOR_NAME = "Technology"
SUBINDUSTRIES = ["Semiconductors", "Semiconductor Equipment & Materials"]
EXCHANGES = ["NMS", "NGM", "NCM"]
MIN_MCAP = 1_000_000_000
MIN_VOL = 500_000
TOP_N = 3
SCREEN_PAGE = 250
PAGE_DELAY = 0.25
TICKER_DELAY = 0.25
MODEL_ACCOUNT = 100_000
RISK_PCT = 0.01

QQQ_1Y = yf.download("QQQ", period="1y", auto_adjust=True, progress=False)
QQQ_CLOSE = QQQ_1Y["Close"] if not QQQ_1Y.empty else pd.Series(dtype=float)
if hasattr(QQQ_CLOSE, "columns"):
    QQQ_CLOSE = QQQ_CLOSE.iloc[:, 0]


# ---------- Helpers ----------
def safe_float(value):
    try:
        if value is None:
            return None
        if pd.isna(value):
            return None
        return float(value)
    except Exception:
        return None


def safe_int(value):
    val = safe_float(value)
    return int(val) if val is not None else None


def row(df, *names):
    if df is None or getattr(df, "empty", True):
        return None
    for name in names:
        if name in df.index:
            result = df.loc[name]
            if isinstance(result, pd.DataFrame):
                result = result.iloc[0]
            return result
    return None


def sort_cols(df):
    if df is None or getattr(df, "empty", True):
        return []
    return sorted(df.columns)


def sum_last(series_like, n=4):
    if series_like is None:
        return None
    s = pd.Series(series_like).dropna()
    if s.empty:
        return None
    vals = [safe_float(x) for x in s.iloc[:n]]
    vals = [x for x in vals if x is not None]
    return sum(vals) if vals else None


def annual_value(df, names, col):
    r = row(df, *names)
    if r is None or col not in r.index:
        return None
    return safe_float(r[col])


def ttm_value(df, names):
    r = row(df, *names)
    return sum_last(r, 4)


def pct_rank(series):
    return series.rank(pct=True).fillna(0.0) * 100.0


def fmt_pct(v, d=1, sign=False):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    return f"{v * 100:{'+' if sign else ''}.{d}f}%"


def fmt_curr(v, d=2):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    return f"${v:,.{d}f}"


def fmt_bil(v, d=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    if abs(v) >= 1_000_000_000_000:
        return f"${v/1_000_000_000_000:,.2f}T"
    return f"${v/1_000_000_000:,.{d}f}B"


def fmt_num(v, d=2):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    return f"{v:,.{d}f}"


def fmt_mult(v, d=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    return f"{v:.{d}f}x"


def trend_arrow(a, b, tol=0.02):
    if a is None or b is None or a == 0:
        return "→"
    chg = (b - a) / abs(a)
    if chg > tol:
        return "↑"
    if chg < -tol:
        return "↓"
    return "→"


def period_return(series, days=None, start_date=None):
    if series is None or len(series) < 2:
        return None
    if start_date is not None:
        subset = series[series.index.date >= start_date]
        if len(subset) < 2:
            return None
        base = safe_float(subset.iloc[0])
        end = safe_float(subset.iloc[-1])
        return (end / base - 1) if base not in (None, 0) and end is not None else None
    if days is None:
        return None
    base = safe_float(series.iloc[0] if len(series) <= days else series.iloc[-days - 1])
    end = safe_float(series.iloc[-1])
    return (end / base - 1) if base not in (None, 0) and end is not None else None


def parse_earnings_date(calendar):
    try:
        if isinstance(calendar, dict):
            val = calendar.get("Earnings Date")
            if isinstance(val, list) and val:
                val = val[0]
            if isinstance(val, pd.Timestamp):
                return val.date()
            if isinstance(val, datetime):
                return val.date()
            if isinstance(val, date):
                return val
        elif isinstance(calendar, pd.DataFrame) and not calendar.empty:
            if "Earnings Date" in calendar.index:
                val = calendar.loc["Earnings Date"].iloc[0]
                ts = pd.to_datetime(val)
                return ts.date()
            for candidate in calendar.values.flatten().tolist():
                if pd.notna(candidate):
                    ts = pd.to_datetime(candidate)
                    return ts.date()
    except Exception:
        return None
    return None


def classify_stage(price, ma50, ma150, ma200, ma200_prev):
    if None in (price, ma50, ma150, ma200):
        return "N/A"
    if price > ma50 > ma150 > ma200 and ma200_prev is not None and ma200 > ma200_prev:
        return "2"
    if price < ma50 < ma150 < ma200:
        return "4"
    if price < ma50 and ma50 <= ma150:
        return "3"
    return "1"


def detect_pattern(close, stage):
    if stage != "2" or close is None or len(close) < 30:
        return "None", None, None
    recent_30 = close.tail(30)
    recent_20 = close.tail(20)
    recent_15 = close.tail(15)
    pivot = safe_float(recent_30.max())
    if pivot is None:
        return "None", None, None
    range30 = pivot / safe_float(recent_30.min()) - 1 if safe_float(recent_30.min()) not in (None, 0) else None
    range15 = safe_float(recent_15.max()) / safe_float(recent_15.min()) - 1 if safe_float(recent_15.min()) not in (None, 0) else None
    if range30 is not None and range30 <= 0.15:
        return "Flat Base", pivot, (pivot, pivot * 1.05)
    if range15 is not None and range15 <= 0.12 and safe_float(recent_20.iloc[-1]) >= safe_float(recent_20.iloc[0]):
        return "VCP", pivot, (pivot, pivot * 1.05)
    if len(close) >= 40:
        high_15 = safe_float(recent_15.max())
        low_15 = safe_float(recent_15.min())
        low_40 = safe_float(close.tail(40).min())
        if None not in (high_15, low_15, low_40) and low_40 != 0:
            if high_15 / low_40 - 1 >= 0.25 and 1 - low_15 / high_15 <= 0.15:
                return "Bull Flag", pivot, (pivot, pivot * 1.05)
    return "None", pivot, (pivot, pivot * 1.05)


def calc_revision_signal(eps_revisions, earnings_estimate):
    if eps_revisions is not None and not eps_revisions.empty:
        for idx in ["0y", "+0y", "currentYear"]:
            if idx in eps_revisions.index:
                r = eps_revisions.loc[idx]
                up = safe_float(r.get("upLast30days"))
                down = safe_float(r.get("downLast30days"))
                if up is not None and down is not None:
                    return up - down
    if earnings_estimate is not None and not earnings_estimate.empty:
        for idx in ["0y", "+0y", "currentYear"]:
            if idx in earnings_estimate.index:
                g = safe_float(earnings_estimate.loc[idx].get("growth"))
                if g is not None:
                    return g
    return None


def get_estimate_row(df, keys):
    if df is None or getattr(df, "empty", True):
        return None
    for key in keys:
        if key in df.index:
            return df.loc[key]
    return None


def rating_counts(ticker, info):
    trend = getattr(ticker, "recommendation_trend", pd.DataFrame())
    if trend is not None and not trend.empty:
        last = trend.iloc[0] if 0 in trend.index else trend.iloc[-1]
        return {
            "Strong Buy": safe_int(last.get("strongBuy")),
            "Buy": safe_int(last.get("buy")),
            "Hold": safe_int(last.get("hold")),
            "Sell": safe_int(last.get("sell")),
            "Strong Sell": safe_int(last.get("strongSell")),
        }
    opinions = safe_int(info.get("numberOfAnalystOpinions"))
    key = (info.get("recommendationKey") or "").lower()
    counts = {"Strong Buy": None, "Buy": None, "Hold": None, "Sell": None, "Strong Sell": None}
    if opinions:
        if key in {"strong_buy", "buy"}:
            counts["Buy"] = opinions
        elif key == "hold":
            counts["Hold"] = opinions
        elif key in {"underperform", "sell"}:
            counts["Sell"] = opinions
    return counts


def get_recent_upgrades(df):
    if df is None or getattr(df, "empty", True):
        return []
    work = df.copy()
    if not isinstance(work.index, pd.DatetimeIndex):
        try:
            work.index = pd.to_datetime(work.index)
        except Exception:
            return []
    cutoff = pd.Timestamp(DATA_DATE) - pd.Timedelta(days=90)
    work = work[work.index >= cutoff]
    if work.empty:
        return []
    rows = []
    for idx, rec in work.tail(5).iterrows():
        firm = rec.get("Firm") or rec.get("firm") or "N/A"
        action = rec.get("Action") or rec.get("action") or "N/A"
        from_grade = rec.get("From Grade") or rec.get("fromGrade") or "N/A"
        to_grade = rec.get("To Grade") or rec.get("toGrade") or "N/A"
        rows.append((idx.date().isoformat(), firm, action, f"{from_grade} → {to_grade}"))
    return rows[-5:]


def calc_quick_sepa(hist):
    close = hist["Close"] if hist is not None and not hist.empty else pd.Series(dtype=float)
    if len(close) < 200:
        return {"score": None, "pass": False}
    price = safe_float(close.iloc[-1])
    ma50 = safe_float(close.rolling(50).mean().iloc[-1])
    ma150 = safe_float(close.rolling(150).mean().iloc[-1])
    ma200 = safe_float(close.rolling(200).mean().iloc[-1])
    ma200_prev = safe_float(close.rolling(200).mean().iloc[-22]) if len(close) > 221 else None
    hi = safe_float(close.max())
    lo = safe_float(close.min())
    conds = [
        price is not None and ma50 is not None and ma150 is not None and ma200 is not None and price > ma150 and price > ma200,
        ma150 is not None and ma200 is not None and ma150 > ma200,
        ma200 is not None and ma200_prev is not None and ma200 > ma200_prev,
        ma50 is not None and ma150 is not None and ma200 is not None and ma50 > ma150 and ma50 > ma200,
        price is not None and ma50 is not None and price > ma50,
        price is not None and lo not in (None, 0) and (price - lo) / lo >= 0.30,
        price is not None and hi not in (None, 0) and (hi - price) / hi <= 0.25,
    ]
    score = sum(bool(x) for x in conds)
    sepa_pass = all(conds)
    return {
        "price": price,
        "ma50": ma50,
        "ma150": ma150,
        "ma200": ma200,
        "ma200_rising": ma200 is not None and ma200_prev is not None and ma200 > ma200_prev,
        "pct_above_low": (price - lo) / lo if price is not None and lo not in (None, 0) else None,
        "pct_from_high": (hi - price) / hi if price is not None and hi not in (None, 0) else None,
        "score": score,
        "pass": sepa_pass,
    }


def choose_peers(ticker, industry):
    industry_lower = (industry or "").lower()
    if "equipment" in industry_lower or ticker in {"LRCX", "AMAT", "KLAC", "ASML", "TER", "ACLS"}:
        pool = ["LRCX", "AMAT", "KLAC", "ASML", "TER", "ACLS"]
    elif ticker in {"MU", "WDC", "STX", "SIMO"} or "memory" in industry_lower or "storage" in industry_lower:
        pool = ["MU", "WDC", "STX", "SIMO", "NVDA", "AMD"]
    elif ticker in {"ADI", "TXN", "MCHP", "MPWR"} or "analog" in industry_lower:
        pool = ["ADI", "TXN", "MCHP", "MPWR", "NXPI", "ON"]
    else:
        pool = ["NVDA", "AVGO", "AMD", "MU", "MRVL", "ARM", "ADI", "TXN", "QCOM"]
    return [p for p in pool if p != ticker][:5]


def dcf_price(revenue_start, growth_path, ebit_margin, tax_rate, da_pct, capex_pct, nwc_pct, wacc, terminal_g, exit_multiple, cash, debt, shares):
    revenue = revenue_start
    fcff = []
    ebitda_last = None
    for growth in growth_path:
        revenue *= (1 + growth)
        ebit = revenue * ebit_margin
        nopat = ebit * (1 - tax_rate)
        da = revenue * da_pct
        capex = revenue * capex_pct
        nwc = revenue * nwc_pct
        fcff_val = nopat + da - capex - nwc
        fcff.append(fcff_val)
        ebitda_last = ebit + da
    tv_g = fcff[-1] * (1 + terminal_g) / (wacc - terminal_g)
    tv_x = ebitda_last * exit_multiple
    tv = 0.5 * (tv_g + tv_x)
    pv_fcff = sum(v / ((1 + wacc) ** (i + 1)) for i, v in enumerate(fcff))
    pv_tv = tv / ((1 + wacc) ** 5)
    return (pv_fcff + pv_tv + cash - debt) / shares


def screen_universe():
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
                res = yf.screen(query, offset=offset, size=SCREEN_PAGE)
                quotes = res.get("quotes", [])
                if not quotes:
                    break
                for q in quotes:
                    sym = q.get("symbol")
                    if sym:
                        q["screenIndustry"] = industry
                        raw[sym] = q
                offset += len(quotes)
                if len(quotes) < SCREEN_PAGE:
                    break
                time.sleep(PAGE_DELAY)
            time.sleep(PAGE_DELAY)
    filtered = []
    for sym, q in raw.items():
        mcap = safe_float(q.get("marketCap"))
        vol = safe_float(q.get("averageDailyVolume3Month"))
        if mcap is None or mcap < MIN_MCAP or vol is None or vol < MIN_VOL:
            continue
        filtered.append({
            "ticker": sym,
            "company": q.get("shortName") or q.get("longName") or sym,
            "market_cap": mcap,
            "avg_volume": vol,
            "price": safe_float(q.get("regularMarketPrice")),
            "forward_pe": safe_float(q.get("forwardPE")),
            "screen_industry": q.get("screenIndustry"),
        })
    filtered.sort(key=lambda x: x["market_cap"], reverse=True)
    return filtered


def build_sector_rows(candidates):
    rows = []
    skipped = []
    for item in candidates:
        tkr = item["ticker"]
        try:
            t = yf.Ticker(tkr)
            info = t.info or {}
            income = t.income_stmt
            q_income = t.quarterly_income_stmt
            eps_revisions = getattr(t, "eps_revisions", pd.DataFrame())
            earnings_est = t.earnings_estimate
            hist = t.history(period="1y", auto_adjust=True)
        except Exception as exc:
            skipped.append((tkr, f"fetch_error: {exc}"))
            time.sleep(TICKER_DELAY)
            continue
        industry = info.get("industry") or item["screen_industry"] or ""
        if "semiconductor" not in industry.lower():
            skipped.append((tkr, f"industry_mismatch: {industry}"))
            time.sleep(TICKER_DELAY)
            continue
        rev = row(income, "Total Revenue")
        eps = row(income, "Diluted EPS", "Basic EPS")
        rev_growth = None
        if rev is not None and len(rev) >= 2:
            r0, r1 = safe_float(rev.iloc[0]), safe_float(rev.iloc[1])
            if r0 is not None and r1 not in (None, 0):
                rev_growth = r0 / r1 - 1
        eps_growth = None
        if eps is not None and len(eps) >= 2:
            e0, e1 = safe_float(eps.iloc[0]), safe_float(eps.iloc[1])
            if e0 is not None and e1 not in (None, 0) and e1 > 0:
                eps_growth = e0 / e1 - 1
        est_revision = calc_revision_signal(eps_revisions, earnings_est)
        q_rev = row(q_income, "Total Revenue")
        qoq_growth = None
        if q_rev is not None and len(q_rev) >= 2:
            q0, q1 = safe_float(q_rev.iloc[0]), safe_float(q_rev.iloc[1])
            if q0 is not None and q1 not in (None, 0):
                qoq_growth = q0 / q1 - 1
        price = safe_float(info.get("currentPrice") or info.get("regularMarketPrice") or item["price"])
        sepa = calc_quick_sepa(hist)
        rows.append({
            "ticker": tkr,
            "company": info.get("longName") or info.get("shortName") or item["company"],
            "industry": industry,
            "market_cap": safe_float(info.get("marketCap") or item["market_cap"]),
            "avg_volume": safe_float(info.get("averageVolume") or item["avg_volume"]),
            "price": price,
            "forward_pe": safe_float(info.get("forwardPE") or item["forward_pe"]),
            "ev_ebitda": safe_float(info.get("enterpriseToEbitda")),
            "ps_ttm": safe_float(info.get("priceToSalesTrailing12Months")),
            "gross_margin": safe_float(info.get("grossMargins")),
            "target_mean_price": safe_float(info.get("targetMeanPrice")),
            "revenue_growth": rev_growth,
            "eps_growth": eps_growth,
            "estimate_revision": est_revision,
            "qoq_revenue_growth": qoq_growth,
            "sepa_price": sepa.get("price"),
            "sepa_ma50": sepa.get("ma50"),
            "sepa_ma150": sepa.get("ma150"),
            "sepa_ma200": sepa.get("ma200"),
            "sepa_200_rising": sepa.get("ma200_rising"),
            "pct_above_low": sepa.get("pct_above_low"),
            "pct_from_high": sepa.get("pct_from_high"),
            "sepa_pass": sepa.get("pass"),
        })
        time.sleep(TICKER_DELAY)
    df = pd.DataFrame(rows)
    if df.empty:
        raise RuntimeError("No semiconductor tickers passed enrichment")
    df["rev_score"] = pct_rank(df["revenue_growth"])
    df["eps_score"] = pct_rank(df["eps_growth"])
    df["revn_score"] = pct_rank(df["estimate_revision"])
    df["composite_score"] = df["rev_score"] * 0.4 + df["eps_score"] * 0.3 + df["revn_score"] * 0.3
    df = df.sort_values(["composite_score", "market_cap"], ascending=[False, False]).reset_index(drop=True)
    return df, skipped


def build_sector_report(df, skipped):
    tech_proxy = yf.download(["XLK", "QQQ"], period="1y", auto_adjust=True, progress=False)["Close"]
    if isinstance(tech_proxy, pd.Series):
        tech_proxy = tech_proxy.to_frame()
    if isinstance(tech_proxy.columns, pd.MultiIndex):
        tech_proxy.columns = tech_proxy.columns.get_level_values(0)
    if "XLK" not in tech_proxy.columns or "QQQ" not in tech_proxy.columns:
        raise RuntimeError("Could not fetch XLK/QQQ benchmark data")
    xlk = tech_proxy["XLK"].dropna()
    qqq = tech_proxy["QQQ"].dropna()
    perf_rows = []
    for label, days, start_date in [
        ("YTD", None, date(DATA_DATE.year, 1, 1)),
        ("3M", 63, None),
        ("6M", 126, None),
        ("12M", 252, None),
    ]:
        x_ret = period_return(xlk, days=days, start_date=start_date)
        q_ret = period_return(qqq, days=days, start_date=start_date)
        rel = None if x_ret is None or q_ret is None else x_ret - q_ret
        perf_rows.append((label, x_ret, q_ret, rel))

    qqq_info = yf.Ticker("QQQ").info or {}
    sector_med_fpe = safe_float(df["forward_pe"].median())
    sector_med_ev_ebitda = safe_float(df["ev_ebitda"].median())
    sector_med_ps = safe_float(df["ps_ttm"].median())
    sector_med_gm = safe_float(df["gross_margin"].median())
    qqq_fpe = safe_float(qqq_info.get("forwardPE"))
    qqq_ev_ebitda = safe_float(qqq_info.get("enterpriseToEbitda"))
    qqq_ps = safe_float(qqq_info.get("priceToSalesTrailing12Months"))
    qqq_gm = safe_float(qqq_info.get("grossMargins"))

    top20 = df.head(20).copy()
    top20["rank"] = range(1, len(top20) + 1)
    quintile_cut = safe_float(df["composite_score"].quantile(0.80)) or 0.0
    pe_limit = (sector_med_fpe or 0) * 2 if sector_med_fpe else None
    df["leader_flags"] = 0
    df.loc[df["composite_score"] >= quintile_cut, "leader_flags"] += 1
    if pe_limit:
        df.loc[df["forward_pe"].notna() & (df["forward_pe"] < pe_limit), "leader_flags"] += 1
    df.loc[df["sepa_pass"] == True, "leader_flags"] += 1
    df.loc[df["estimate_revision"].fillna(-999) > 0, "leader_flags"] += 1
    leaders = df[df["leader_flags"] >= 3].copy()
    if leaders.empty:
        leaders = df[df["sepa_pass"] == True].copy()
    leaders = leaders.sort_values(["leader_flags", "composite_score", "market_cap"], ascending=[False, False, False]).head(10)

    lines = []
    lines.append(f"# Sector Analysis: Semiconductors — {DATE_STR}")
    lines.append("")
    lines.append("## Sector Overview")
    lines.append(f"- Stocks analyzed: {len(df)} (after filters: MCap ≥ ${MIN_MCAP/1e9:.0f}B, Avg Vol ≥ {MIN_VOL/1000:.0f}K)")
    lines.append(f"- Median market cap: {fmt_bil(df['market_cap'].median())}")
    lines.append(f"- Data date: {DATE_STR} (source: Yahoo Finance via yfinance)")
    if skipped:
        lines.append(f"- Skipped during enrichment: {len(skipped)} tickers")
    lines.append("")
    lines.append("## Performance vs QQQ")
    lines.append("| Period | XLK (Technology proxy) | QQQ | Relative |")
    lines.append("|---|---|---|---|")
    for label, x_ret, q_ret, rel in perf_rows:
        lines.append(f"| {label} | {fmt_pct(x_ret, sign=True)} | {fmt_pct(q_ret, sign=True)} | {fmt_pct(rel, sign=True)} |")
    lines.append("")
    lines.append("## Sector Valuation Summary")
    lines.append("| Metric | Sector Median | QQQ | Premium/Discount |")
    lines.append("|---|---|---|---|")
    for label, sec, bench, pct_metric in [
        ("Forward P/E", sector_med_fpe, qqq_fpe, False),
        ("EV/EBITDA", sector_med_ev_ebitda, qqq_ev_ebitda, False),
        ("P/S (TTM)", sector_med_ps, qqq_ps, False),
        ("Gross Margin", sector_med_gm, qqq_gm, True),
    ]:
        pdiff = "N/A"
        if sec is not None and bench is not None:
            pdiff = fmt_pct(sec - bench if pct_metric else (sec / bench - 1), sign=True)
        lines.append(f"| {label} | {fmt_pct(sec) if pct_metric else fmt_mult(sec)} | {fmt_pct(bench) if pct_metric else fmt_mult(bench)} | {pdiff} |")
    lines.append("")
    lines.append("## Top 20 Stocks by Growth Rank")
    lines.append("| Rank | Ticker | Company | Rev Growth | EPS Growth | Est Rev | Fwd P/E | EV/EBITDA | Score |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for _, r in top20.iterrows():
        est_txt = f"↑ {fmt_num(r['estimate_revision'], 0)}" if safe_float(r['estimate_revision']) and r['estimate_revision'] > 0 else (f"↓ {fmt_num(abs(r['estimate_revision']), 0)}" if safe_float(r['estimate_revision']) and r['estimate_revision'] < 0 else "→ 0")
        lines.append(
            f"| {int(r['rank'])} | {r['ticker']} | {r['company']} | {fmt_pct(r['revenue_growth'], sign=True)} | {fmt_pct(r['eps_growth'], sign=True)} | {est_txt} | {fmt_mult(r['forward_pe'])} | {fmt_mult(r['ev_ebitda'])} | {fmt_num(r['composite_score'], 0)} |"
        )
    lines.append("")
    lines.append("## SEPA-Qualifying Stocks")
    lines.append("| Ticker | Price | 50MA | 150MA | 200MA | 200MA Rising | % Above 52W Low | % From 52W High | Pass |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for _, r in top20.iterrows():
        lines.append(
            f"| {r['ticker']} | {fmt_curr(r['sepa_price'])} | {fmt_curr(r['sepa_ma50'])} | {fmt_curr(r['sepa_ma150'])} | {fmt_curr(r['sepa_ma200'])} | {'Yes' if r['sepa_200_rising'] else 'No'} | {fmt_pct(r['pct_above_low'])} | {fmt_pct(r['pct_from_high'])} | {'Yes' if r['sepa_pass'] else 'No'} |"
        )
    lines.append("")
    lines.append("## Sector Leaders Shortlist")
    lines.append("")
    for idx, (_, r) in enumerate(leaders.iterrows(), start=1):
        tech_text = "SEPA pass, Stage 2" if r['sepa_pass'] else "Mixed technical setup"
        thesis = "Combines above-peer growth, positive estimate momentum, and a constructive trend template." if r['sepa_pass'] and (safe_float(r['forward_pe']) is None or (sector_med_fpe and r['forward_pe'] <= sector_med_fpe * 1.1)) else "Ranks well fundamentally, but valuation and/or technical timing are less forgiving than the top names."
        lines.append(f"### {idx}. {r['ticker']} — {r['company']}")
        lines.append(f"- **Growth:** Rev {fmt_pct(r['revenue_growth'], sign=True)}, EPS {fmt_pct(r['eps_growth'], sign=True)}, estimates revising {'↑' if safe_float(r['estimate_revision']) and r['estimate_revision'] > 0 else '→/↓'}")
        lines.append(f"- **Valuation:** Fwd P/E {fmt_mult(r['forward_pe'])} (vs sector median {fmt_mult(sector_med_fpe)})")
        lines.append(f"- **Technical:** {tech_text}")
        lines.append(f"- **Thesis:** {thesis}")
        lines.append("")
    lines.append("## Macro Context")
    lines.append("### Tailwinds")
    lines.append("- Omitted for this yfinance-only run; sector demand trends are reflected indirectly through price, revenue growth, and estimate revisions.")
    lines.append("")
    lines.append("### Headwinds")
    lines.append("- Omitted for this yfinance-only run; use primary sources for export-control, capex-cycle, and geopolitical updates.")

    SECTOR_REPORT.write_text("\n".join(lines))
    return leaders, {
        "sector_median_pe": sector_med_fpe,
        "perf_rows": perf_rows,
    }


def stock_deep_dive(ticker_symbol):
    t = yf.Ticker(ticker_symbol)
    info = t.info or {}
    hist = t.history(period="1y", auto_adjust=True)
    close = hist["Close"] if not hist.empty else pd.Series(dtype=float)
    volume = hist["Volume"] if not hist.empty else pd.Series(dtype=float)
    income_a = t.income_stmt
    income_q = t.quarterly_income_stmt
    cashflow_a = t.cashflow
    cashflow_q = t.quarterly_cashflow
    balance_a = t.balance_sheet
    balance_q = t.quarterly_balance_sheet
    earnings_est = t.earnings_estimate
    revenue_est = t.revenue_estimate
    eps_revisions = getattr(t, "eps_revisions", pd.DataFrame())
    calendar = t.calendar
    earnings_history = getattr(t, "earnings_history", pd.DataFrame())
    recommendations = getattr(t, "recommendations", pd.DataFrame())
    upgrades = getattr(t, "upgrades_downgrades", pd.DataFrame())
    insider = getattr(t, "insider_transactions", pd.DataFrame())
    inst = getattr(t, "institutional_holders", pd.DataFrame())
    price_targets = getattr(t, "analyst_price_targets", {})

    company = info.get("longName") or info.get("shortName") or ticker_symbol
    price = safe_float(info.get("currentPrice") or info.get("regularMarketPrice") or (close.iloc[-1] if len(close) else None))
    ytd = period_return(close, start_date=date(DATA_DATE.year, 1, 1))

    annual_cols = sort_cols(income_a)
    fy2_col = annual_cols[-2] if len(annual_cols) >= 2 else (annual_cols[0] if annual_cols else None)
    fy1_col = annual_cols[-1] if len(annual_cols) >= 1 else None
    q_cols = list(income_q.columns[:4]) if income_q is not None and not income_q.empty else []

    fin = {}
    fin["Revenue"] = {
        "fy2": annual_value(income_a, ["Total Revenue"], fy2_col) if fy2_col else None,
        "fy1": annual_value(income_a, ["Total Revenue"], fy1_col) if fy1_col else None,
        "ttm": ttm_value(income_q, ["Total Revenue"]),
    }
    ebitda_a = row(income_a, "EBITDA", "Normalized EBITDA")
    if ebitda_a is None:
        op_a = row(income_a, "Operating Income", "Total Operating Income As Reported")
        da_a = row(cashflow_a, "Depreciation And Amortization", "Depreciation Amortization Depletion")
        if op_a is not None and da_a is not None:
            ebitda_a = op_a + da_a
    ebitda_q = row(income_q, "EBITDA", "Normalized EBITDA")
    if ebitda_q is None:
        op_q = row(income_q, "Operating Income", "Total Operating Income As Reported", "EBIT")
        da_q = row(cashflow_q, "Depreciation And Amortization", "Depreciation Amortization Depletion")
        if op_q is not None and da_q is not None:
            ebitda_q = op_q + da_q
    fin["EBITDA"] = {
        "fy2": safe_float(ebitda_a[fy2_col]) if ebitda_a is not None and fy2_col in ebitda_a.index else None,
        "fy1": safe_float(ebitda_a[fy1_col]) if ebitda_a is not None and fy1_col in ebitda_a.index else None,
        "ttm": sum_last(ebitda_q, 4),
    }
    fin["EPS"] = {
        "fy2": annual_value(income_a, ["Diluted EPS", "Basic EPS"], fy2_col) if fy2_col else None,
        "fy1": annual_value(income_a, ["Diluted EPS", "Basic EPS"], fy1_col) if fy1_col else None,
        "ttm": ttm_value(income_q, ["Diluted EPS", "Basic EPS"]),
    }
    fcf_a = row(cashflow_a, "Free Cash Flow")
    if fcf_a is None:
        ocf_a = row(cashflow_a, "Operating Cash Flow")
        cap_a = row(cashflow_a, "Capital Expenditure")
        if ocf_a is not None and cap_a is not None:
            fcf_a = ocf_a + cap_a
    fcf_q = row(cashflow_q, "Free Cash Flow")
    if fcf_q is None:
        ocf_q = row(cashflow_q, "Operating Cash Flow")
        cap_q = row(cashflow_q, "Capital Expenditure")
        if ocf_q is not None and cap_q is not None:
            fcf_q = ocf_q + cap_q
    fin["FCF"] = {
        "fy2": safe_float(fcf_a[fy2_col]) if fcf_a is not None and fy2_col in fcf_a.index else None,
        "fy1": safe_float(fcf_a[fy1_col]) if fcf_a is not None and fy1_col in fcf_a.index else None,
        "ttm": sum_last(fcf_q, 4),
    }
    gp_a = row(income_a, "Gross Profit")
    op_a = row(income_a, "Operating Income", "Total Operating Income As Reported")
    ni_a = row(income_a, "Net Income", "Net Income Common Stockholders", "Net Income From Continuing Operation Net Minority Interest")
    gp_q = row(income_q, "Gross Profit")
    op_q = row(income_q, "Operating Income", "Total Operating Income As Reported", "EBIT")
    ni_q = row(income_q, "Net Income", "Net Income Common Stockholders", "Net Income From Continuing Operation Net Minority Interest")
    rev_a = row(income_a, "Total Revenue")
    rev_q = row(income_q, "Total Revenue")

    def ratio(metric_row_a, metric_row_q):
        return {
            "fy2": safe_float(metric_row_a[fy2_col] / rev_a[fy2_col]) if metric_row_a is not None and rev_a is not None and fy2_col and fy2_col in metric_row_a.index and fy2_col in rev_a.index and safe_float(rev_a[fy2_col]) not in (None, 0) else None,
            "fy1": safe_float(metric_row_a[fy1_col] / rev_a[fy1_col]) if metric_row_a is not None and rev_a is not None and fy1_col and fy1_col in metric_row_a.index and fy1_col in rev_a.index and safe_float(rev_a[fy1_col]) not in (None, 0) else None,
            "ttm": safe_float(sum_last(metric_row_q, 4) / sum_last(rev_q, 4)) if metric_row_q is not None and rev_q is not None and sum_last(rev_q, 4) not in (None, 0) else None,
        }

    fin["Gross Margin"] = ratio(gp_a, gp_q)
    fin["Operating Margin"] = ratio(op_a, op_q)
    fin["Net Margin"] = ratio(ni_a, ni_q)
    debt_a = row(balance_a, "Total Debt")
    debt_q = row(balance_q, "Total Debt")
    eq_a = row(balance_a, "Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest")
    eq_q = row(balance_q, "Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest")
    def de_ratio(d_row, e_row, col):
        if d_row is None or e_row is None or col not in d_row.index or col not in e_row.index:
            return None
        d, e = safe_float(d_row[col]), safe_float(e_row[col])
        return d / e if d is not None and e not in (None, 0) else None
    ttm_de = None
    if debt_q is not None and eq_q is not None and not debt_q.empty and not eq_q.empty:
        col = debt_q.index[0] if hasattr(debt_q, 'index') else None
    fin["Debt/Equity"] = {
        "fy2": de_ratio(debt_a, eq_a, fy2_col) if fy2_col else None,
        "fy1": de_ratio(debt_a, eq_a, fy1_col) if fy1_col else None,
        "ttm": safe_float(safe_float(info.get("totalDebt")) / safe_float(eq_q.iloc[0])) if eq_q is not None and safe_float(eq_q.iloc[0]) not in (None, 0) and safe_float(info.get("totalDebt")) is not None else None,
    }

    current_fy = get_estimate_row(earnings_est, ["0y", "+0y", "currentYear"])
    next_fy = get_estimate_row(earnings_est, ["+1y", "nextYear"])
    current_rev = get_estimate_row(revenue_est, ["0y", "+0y", "currentYear"])
    next_rev = get_estimate_row(revenue_est, ["+1y", "nextYear"])
    current_revision = calc_revision_signal(eps_revisions, earnings_est)
    next_revision = safe_float(next_fy.get("growth")) if next_fy is not None else None

    next_earnings = parse_earnings_date(calendar)
    days_to_earnings = (next_earnings - DATA_DATE).days if next_earnings else None

    beat_rows = []
    if earnings_history is not None and not earnings_history.empty:
        eh = earnings_history.copy().tail(4)
        for idx, rec in eh.iterrows():
            beat_rows.append({
                "quarter": str(idx)[:10],
                "eps_est": safe_float(rec.get("epsEstimate") or rec.get("EPS Estimate") or rec.get("epsestimate")),
                "eps_actual": safe_float(rec.get("epsActual") or rec.get("EPS Actual") or rec.get("epsactual")),
                "eps_surprise": safe_float(rec.get("surprisePercent") or rec.get("Surprise(%)") or rec.get("surprisepercent")),
                "rev_est": safe_float(rec.get("revenueEstimate") or rec.get("Revenue Estimate")),
                "rev_actual": safe_float(rec.get("revenueActual") or rec.get("Revenue Actual")),
                "rev_surprise": safe_float(rec.get("revenueSurprisePercent") or rec.get("Revenue Surprise(%)")),
            })

    ma50 = safe_float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else None
    ma150 = safe_float(close.rolling(150).mean().iloc[-1]) if len(close) >= 150 else None
    ma200 = safe_float(close.rolling(200).mean().iloc[-1]) if len(close) >= 200 else None
    ma200_prev = safe_float(close.rolling(200).mean().iloc[-22]) if len(close) >= 222 else None
    hi = safe_float(close.max()) if len(close) else None
    lo = safe_float(close.min()) if len(close) else None
    stock_12m = period_return(close, 252)
    qqq_12m = period_return(QQQ_CLOSE, 252)
    rel_12m = None if stock_12m is None or qqq_12m is None else stock_12m - qqq_12m
    conditions = {
        1: price is not None and ma150 is not None and ma200 is not None and price > ma150 and price > ma200,
        2: ma150 is not None and ma200 is not None and ma150 > ma200,
        3: ma200 is not None and ma200_prev is not None and ma200 > ma200_prev,
        4: ma50 is not None and ma150 is not None and ma200 is not None and ma50 > ma150 and ma50 > ma200,
        5: price is not None and ma50 is not None and price > ma50,
        6: price is not None and lo not in (None, 0) and (price - lo) / lo >= 0.30,
        7: price is not None and hi not in (None, 0) and (hi - price) / hi <= 0.25,
        8: rel_12m is not None and rel_12m > 0,
    }
    sepa_score = sum(bool(v) for v in conditions.values())
    stage = classify_stage(price, ma50, ma150, ma200, ma200_prev)
    pattern, pivot, buy_zone = detect_pattern(close, stage)
    base_count = 1 if stage == "2" and pattern != "None" else 0

    rs_rows = []
    for label, days in [("3M", 63), ("6M", 126), ("12M", 252)]:
        sret = period_return(close, days)
        qret = period_return(QQQ_CLOSE, days)
        rs_rows.append((label, sret, qret, None if sret is None or qret is None else sret - qret))

    ratings = rating_counts(t, info)
    if isinstance(price_targets, dict):
        consensus_target = safe_float(price_targets.get("mean") or price_targets.get("current") or price_targets.get("meanPrice"))
    else:
        consensus_target = safe_float(info.get("targetMeanPrice"))
    target_delta = None if consensus_target is None or price in (None, 0) else consensus_target / price - 1
    recent_upgrades = get_recent_upgrades(upgrades)

    risk_flags = []
    if insider is not None and not insider.empty and "Shares" in insider.columns:
        shares_sum = pd.to_numeric(insider["Shares"], errors="coerce").fillna(0).sum()
        risk_flags.append("Net insider buying" if shares_sum > 0 else "Net insider selling / neutral insider activity")
    else:
        risk_flags.append("Insider transaction data limited on yfinance")
    short_float = safe_float(info.get("shortPercentOfFloat"))
    risk_flags.append(f"Short interest: {fmt_pct(short_float)} of float" if short_float is not None else "Short interest data unavailable")
    if inst is not None and not inst.empty:
        pct_col = None
        for c in inst.columns:
            if str(c).lower() in {"pctheld", "% out", "%out"}:
                pct_col = c
                break
        top_holder = None
        if pct_col:
            top_holder = safe_float(pd.to_numeric(inst[pct_col], errors='coerce').fillna(0).max())
        risk_flags.append(f"Top institutional holder concentration: {fmt_pct(top_holder)}" if top_holder is not None else "No concentration flag from institutional holders")
    else:
        risk_flags.append("Institutional holder detail limited")
    if days_to_earnings is not None:
        risk_flags.append(f"Next earnings in {days_to_earnings} days ({next_earnings.isoformat()})")
    else:
        risk_flags.append("Next earnings date unavailable")
    debt_eq_latest = fin["Debt/Equity"]["ttm"]
    risk_flags.append(f"Debt/Equity: {fmt_num(debt_eq_latest, 2)}" if debt_eq_latest is not None else "Debt/Equity unavailable")

    eps_growth_latest = None
    if fin["EPS"]["fy2"] not in (None, 0) and fin["EPS"]["fy1"] is not None:
        eps_growth_latest = fin["EPS"]["fy1"] / fin["EPS"]["fy2"] - 1 if fin["EPS"]["fy2"] not in (None, 0) else None
    rev_positive = current_revision is not None and current_revision > 0
    in_buy_zone = buy_zone is not None and buy_zone[0] <= price <= buy_zone[1] if price is not None else False
    extended = buy_zone is not None and price > buy_zone[1] if price is not None else False
    if sepa_score >= 6 and stage == "2" and (eps_growth_latest is None or eps_growth_latest >= 0.20) and rev_positive and (pattern != "None" or in_buy_zone):
        verdict = "🟢 BUY"
        summary_line = f"🟢 BUY at {fmt_curr(price)} — strong growth, positive revisions, and a valid Stage 2 trend template support the setup."
    elif sepa_score >= 4 and (stage == "2" or pattern != "None"):
        verdict = "🟡 WATCH"
        reason = "extended beyond the initial buy zone" if extended else "needs additional confirmation"
        summary_line = f"🟡 WATCH at {fmt_curr(price)} — fundamentals remain solid, but timing {reason}."
    elif sepa_score < 4 or stage in {"3", "4"} or (eps_growth_latest is not None and eps_growth_latest < 0):
        verdict = "🔴 PASS"
        summary_line = f"🔴 PASS at {fmt_curr(price)} — either the trend template or earnings trajectory is not strong enough for a high-conviction entry."
    else:
        verdict = "⚪ NEUTRAL"
        summary_line = f"⚪ NEUTRAL at {fmt_curr(price)} — mixed fundamental and technical signals do not yet create a clear edge."

    report_path = REPORTS_DIR / f"stock-{ticker_symbol}-{DATE_STR}.md"
    lines = []
    lines.append(f"# Stock Deep Dive: {ticker_symbol} — {company}")
    lines.append(f"**Date:** {DATE_STR} | **Source:** Yahoo Finance via yfinance | **Verdict:** {verdict}")
    lines.append("")
    lines.append("## 1-Line Summary")
    lines.append(summary_line)
    lines.append("")
    lines.append("## Company Snapshot")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    lines.append(f"| Sector / Industry | {info.get('sector') or 'N/A'} / {info.get('industry') or 'N/A'} |")
    lines.append(f"| Market Cap | {fmt_bil(safe_float(info.get('marketCap')))} |")
    lines.append(f"| Price | {fmt_curr(price)} |")
    lines.append(f"| 52W Range | {fmt_curr(safe_float(info.get('fiftyTwoWeekLow') or lo))} – {fmt_curr(safe_float(info.get('fiftyTwoWeekHigh') or hi))} |")
    lines.append(f"| Beta | {fmt_num(safe_float(info.get('beta')), 2)} |")
    lines.append(f"| YTD Return | {fmt_pct(ytd, sign=True)} |")
    lines.append(f"| Avg Daily Volume | {fmt_num(safe_float(info.get('averageVolume')) / 1_000_000 if safe_float(info.get('averageVolume')) is not None else None, 2)}M |")
    lines.append("")
    lines.append("## Financial Summary")
    lines.append("| Metric | FY-2 | FY-1 | FY0 (TTM) | Trend |")
    lines.append("|---|---|---|---|---|")
    fin_specs = [
        ("Revenue ($B)", "Revenue", True, False),
        ("EBITDA ($B)", "EBITDA", True, False),
        ("EPS", "EPS", False, False),
        ("FCF ($B)", "FCF", True, False),
        ("Gross Margin", "Gross Margin", False, True),
        ("Operating Margin", "Operating Margin", False, True),
        ("Net Margin", "Net Margin", False, True),
        ("Debt/Equity", "Debt/Equity", False, False),
    ]
    for label, key, billions, percent in fin_specs:
        vals = fin[key]
        f2, f1, ttm = vals['fy2'], vals['fy1'], vals['ttm']
        if percent:
            f2s, f1s, ttms = fmt_pct(f2), fmt_pct(f1), fmt_pct(ttm)
        elif billions:
            f2s = fmt_num(f2 / 1e9 if f2 is not None else None, 1)
            f1s = fmt_num(f1 / 1e9 if f1 is not None else None, 1)
            ttms = fmt_num(ttm / 1e9 if ttm is not None else None, 1)
        elif key == "EPS":
            f2s, f1s, ttms = fmt_curr(f2), fmt_curr(f1), fmt_curr(ttm)
        else:
            f2s, f1s, ttms = fmt_num(f2, 2), fmt_num(f1, 2), fmt_num(ttm, 2)
        lines.append(f"| {label} | {f2s} | {f1s} | {ttms} | {trend_arrow(f1, ttm)} |")
    lines.append("")
    lines.append("## Estimates & Revisions")
    lines.append("| Period | EPS Consensus | Rev Consensus ($B) | 30d Revision | # Analysts |")
    lines.append("|---|---|---|---|---|")
    for label, erow, rrow, revsig in [("Current FY", current_fy, current_rev, current_revision), ("Next FY", next_fy, next_rev, next_revision)]:
        eps_cons = safe_float(erow.get('avg')) if erow is not None else None
        rev_cons = safe_float(rrow.get('avg')) if rrow is not None else None
        analysts = safe_int(erow.get('numberOfAnalysts') if erow is not None else None)
        rev_txt = f"↑ {fmt_pct(revsig)}" if revsig is not None and revsig > 0 else (f"↓ {fmt_pct(abs(revsig))}" if revsig is not None and revsig < 0 else "→ 0%")
        lines.append(f"| {label} | {fmt_curr(eps_cons)} | {fmt_num(rev_cons / 1e9 if rev_cons is not None else None, 1)} | {rev_txt} | {analysts if analysts is not None else 'N/A'} |")
    lines.append("")
    lines.append("## Earnings Status")
    if days_to_earnings is not None and days_to_earnings <= 14 and days_to_earnings >= 0:
        lines.append(f"**PREVIEW MODE** — next earnings on {next_earnings.isoformat()} ({days_to_earnings} days away). Elevated event risk; size positions accordingly.")
    else:
        lines.append("**NEUTRAL** — no earnings event inside the next 14 days based on yfinance calendar data.")
    lines.append("")
    lines.append("### Beat/Miss History (Last 4Q)")
    lines.append("| Quarter | EPS Est | EPS Actual | Surprise | Rev Est | Rev Actual | Surprise |")
    lines.append("|---|---|---|---|---|---|---|")
    if beat_rows:
        for r in beat_rows:
            eps_sur = None if r['eps_surprise'] is None else (r['eps_surprise'] / 100 if abs(r['eps_surprise']) > 1 else r['eps_surprise'])
            rev_sur = None if r['rev_surprise'] is None else (r['rev_surprise'] / 100 if abs(r['rev_surprise']) > 1 else r['rev_surprise'])
            lines.append(f"| {r['quarter']} | {fmt_curr(r['eps_est'])} | {fmt_curr(r['eps_actual'])} | {fmt_pct(eps_sur, sign=True)} | {fmt_num(r['rev_est'] / 1e9 if r['rev_est'] is not None else None, 1)} | {fmt_num(r['rev_actual'] / 1e9 if r['rev_actual'] is not None else None, 1)} | {fmt_pct(rev_sur, sign=True)} |")
    else:
        lines.append("| N/A | N/A | N/A | N/A | N/A | N/A | N/A |")
    lines.append("")
    lines.append("## SEPA Technical Scorecard")
    lines.append("| # | Condition | Status | Value |")
    lines.append("|---|---|---|---|")
    cond_values = {
        1: f"{fmt_curr(price)} > {fmt_curr(ma150)} & {fmt_curr(ma200)}",
        2: f"{fmt_curr(ma150)} > {fmt_curr(ma200)}",
        3: f"{fmt_curr(ma200_prev)} → {fmt_curr(ma200)}",
        4: f"{fmt_curr(ma50)} > {fmt_curr(ma150)} & {fmt_curr(ma200)}",
        5: f"{fmt_curr(price)} > {fmt_curr(ma50)}",
        6: f"{fmt_pct((price-lo)/lo if price is not None and lo not in (None,0) else None)} above {fmt_curr(lo)}",
        7: f"{fmt_pct((hi-price)/hi if price is not None and hi not in (None,0) else None)} from {fmt_curr(hi)}",
        8: f"{fmt_pct(stock_12m, sign=True)} vs QQQ {fmt_pct(qqq_12m, sign=True)}",
    }
    cond_labels = {
        1: "Price > 150MA & 200MA",
        2: "150MA > 200MA",
        3: "200MA rising ≥1 month",
        4: "50MA > 150MA & 200MA",
        5: "Price > 50MA",
        6: "Price ≥30% above 52W low",
        7: "Price within 25% of 52W high",
        8: "RS > QQQ (12M)",
    }
    for i in range(1, 9):
        lines.append(f"| {i} | {cond_labels[i]} | {'✅' if conditions[i] else '❌'} | {cond_values[i]} |")
    lines.append("")
    lines.append(f"**Stage:** {stage} | **SEPA Score:** {sepa_score}/8 | **Base Count:** {base_count}")
    lines.append(f"**Pattern:** {pattern}")
    lines.append("")
    lines.append("## Relative Strength")
    lines.append(f"| Period | {ticker_symbol} | QQQ | Relative |")
    lines.append("|---|---|---|---|")
    for lbl, sret, qret, rel in rs_rows:
        lines.append(f"| {lbl} | {fmt_pct(sret, sign=True)} | {fmt_pct(qret, sign=True)} | {fmt_pct(rel, sign=True)} |")
    lines.append("")
    lines.append("## Analyst Sentiment")
    lines.append("| Rating | Count |")
    lines.append("|---|---|")
    for k, v in ratings.items():
        lines.append(f"| {k} | {v if v is not None else 'N/A'} |")
    lines.append("")
    lines.append(f"**Consensus Target:** {fmt_curr(consensus_target)} ({fmt_pct(target_delta, sign=True)} upside/downside from current {fmt_curr(price)})")
    lines.append("")
    lines.append("### Recent Upgrades/Downgrades (90 days)")
    lines.append("| Date | Firm | Action | From → To |")
    lines.append("|---|---|---|---|")
    if recent_upgrades:
        for d, firm, action, change in recent_upgrades:
            lines.append(f"| {d} | {firm} | {action} | {change} |")
    else:
        lines.append("| N/A | N/A | N/A | N/A |")
    lines.append("")
    lines.append("## Risk Flags")
    for bullet in risk_flags:
        lines.append(f"- {bullet}")
    lines.append("")
    lines.append("## Verdict")
    lines.append(f"**{verdict}**")
    verdict_text = {
        "🟢 BUY": "Fundamentals, revisions, and technicals are aligned well enough to support a research watchlist buy candidate, but position sizing should still respect event and valuation risk.",
        "🟡 WATCH": "The company remains fundamentally attractive, but the setup needs either a better entry, more constructive consolidation, or firmer estimate follow-through.",
        "🔴 PASS": "At least one of technical readiness, earnings quality, or estimate momentum is too weak to justify a high-conviction long entry today.",
        "⚪ NEUTRAL": "Signals are mixed enough that patience is warranted until either fundamentals or price action provide a clearer edge.",
    }[verdict]
    lines.append(verdict_text)
    report_path.write_text("\n".join(lines))

    return {
        "ticker": ticker_symbol,
        "company": company,
        "sector": info.get("sector") or "Technology",
        "industry": info.get("industry") or "N/A",
        "price": price,
        "sepa_score": sepa_score,
        "stage": stage,
        "pattern": pattern,
        "pivot": pivot,
        "buy_zone": buy_zone,
        "eps_growth": eps_growth_latest,
        "revision_signal": current_revision,
        "verdict": verdict,
        "consensus_target": consensus_target,
        "report_file": report_path.name,
    }


def entry_decision(ticker_symbol, deep):
    t = yf.Ticker(ticker_symbol)
    info = t.info or {}
    company = info.get("longName") or info.get("shortName") or ticker_symbol
    income_a = t.income_stmt
    cashflow_a = t.cashflow
    balance_a = t.balance_sheet
    income_q = t.quarterly_income_stmt
    cashflow_q = t.quarterly_cashflow
    revenue_est = t.revenue_estimate
    earnings_est = t.earnings_estimate
    hist = t.history(period="1y", auto_adjust=False)
    close = hist["Close"] if not hist.empty else pd.Series(dtype=float)
    volume = hist["Volume"] if not hist.empty else pd.Series(dtype=float)

    price = safe_float(info.get("currentPrice") or info.get("regularMarketPrice") or (close.iloc[-1] if len(close) else None))
    market_cap = safe_float(info.get("marketCap"))
    shares = safe_float(info.get("sharesOutstanding"))
    total_debt = safe_float(info.get("totalDebt")) or 0.0
    cash = safe_float(info.get("totalCash")) or 0.0
    beta = safe_float(info.get("beta")) or 1.2
    rf = safe_float(yf.Ticker("^TNX").fast_info.get("lastPrice"))
    rf = rf / 100 if rf is not None else 0.045
    rf_source = "live 10Y UST (^TNX)" if rf is not None else "default 4.5%"
    erp = 0.055
    ke = rf + beta * erp

    rev_series = row(income_a, "Total Revenue")
    if rev_series is None or shares in (None, 0) or market_cap is None:
        raise RuntimeError(f"Insufficient valuation data for {ticker_symbol}")
    rev_series = pd.Series(rev_series).dropna()
    revenue_start = safe_float(rev_series.iloc[0])
    hist_cagr = None
    if len(rev_series) > 1:
        hist_cagr = revenue_start / safe_float(rev_series.iloc[-1])
        hist_cagr = hist_cagr ** (1 / (len(rev_series) - 1)) - 1 if hist_cagr and hist_cagr > 0 else None
    y1_row = get_estimate_row(revenue_est, ["+1y", "nextYear"])
    y1_growth = safe_float(y1_row.get("growth")) if y1_row is not None else None
    y1_growth = y1_growth if y1_growth is not None else (hist_cagr if hist_cagr is not None else 0.10)
    g_terminal = 0.025
    growth_path = np.linspace(y1_growth, g_terminal + 0.01, 5)

    op_inc = row(income_a, "Operating Income", "EBIT", "Total Operating Income As Reported")
    da = row(cashflow_a, "Depreciation And Amortization", "Depreciation Amortization Depletion")
    capex = row(cashflow_a, "Capital Expenditure")
    nwc = row(cashflow_a, "Change In Working Capital", "Change In Net Working Capital")
    tax_exp = row(income_a, "Tax Provision")
    pretax = row(income_a, "Pretax Income")
    int_exp = row(income_a, "Interest Expense")
    rev = row(income_a, "Total Revenue")
    def median_ratio(num_row, den_row, periods=3, abs_val=False):
        if num_row is None or den_row is None:
            return None
        vals = pd.Series(num_row).iloc[:periods].astype(float)
        den = pd.Series(den_row).iloc[:periods].astype(float)
        series = (vals.abs() if abs_val else vals) / den
        series = series.replace([np.inf, -np.inf], np.nan).dropna()
        return safe_float(series.median())
    ebit_margin = median_ratio(op_inc, rev) or 0.22
    da_pct = median_ratio(da, rev) or 0.03
    capex_pct = median_ratio(capex, rev, abs_val=True) or 0.04
    nwc_pct = median_ratio(nwc, rev, abs_val=True) or 0.01
    if tax_exp is not None and pretax is not None:
        tax_series = (pd.Series(tax_exp).iloc[:3].astype(float) / pd.Series(pretax).iloc[:3].astype(float)).replace([np.inf, -np.inf], np.nan).dropna()
        tax_rate = safe_float(tax_series.median()) if not tax_series.empty else None
        tax_rate = max(0.15, min(0.30, tax_rate)) if tax_rate is not None else 0.21
    else:
        tax_rate = 0.21
    kd = 0.055
    if int_exp is not None and total_debt > 0:
        kd_raw = abs(safe_float(pd.Series(int_exp).iloc[0])) / total_debt if safe_float(pd.Series(int_exp).iloc[0]) is not None else None
        kd = kd_raw if kd_raw not in (None, 0) else 0.055
    e_v = market_cap / (market_cap + total_debt)
    d_v = 1 - e_v
    wacc = e_v * ke + d_v * kd * (1 - tax_rate)
    if wacc <= g_terminal:
        g_terminal = wacc - 0.005

    peers = choose_peers(ticker_symbol, info.get("industry"))
    peer_rows = []
    for peer in peers:
        try:
            pinfo = yf.Ticker(peer).info or {}
            peer_rows.append({
                "ticker": peer,
                "pe_fwd": safe_float(pinfo.get("forwardPE")),
                "ev_rev": safe_float(pinfo.get("enterpriseToRevenue")),
                "ev_ebitda": safe_float(pinfo.get("enterpriseToEbitda")),
                "gross_margin": safe_float(pinfo.get("grossMargins")),
                "rev_growth": safe_float(pinfo.get("revenueGrowth")),
            })
            time.sleep(0.15)
        except Exception:
            continue
    peer_df = pd.DataFrame(peer_rows)
    med_pe = safe_float(peer_df["pe_fwd"].median()) if not peer_df.empty else None
    med_ev_rev = safe_float(peer_df["ev_rev"].median()) if not peer_df.empty else None
    med_ev_ebitda = safe_float(peer_df["ev_ebitda"].median()) if not peer_df.empty else None
    peer_growth = safe_float(peer_df["rev_growth"].median()) if not peer_df.empty else None
    peer_margin = safe_float(peer_df["gross_margin"].median()) if not peer_df.empty else None
    target_growth = safe_float(info.get("revenueGrowth"))
    target_margin = safe_float(info.get("grossMargins"))
    adjust = 1.0
    adjust_reason = "No peer adjustment"
    if target_growth is not None and peer_growth is not None and target_growth - peer_growth > 0.05:
        adjust = 1.10
        adjust_reason = "Applied +10% peer multiple adjustment for above-peer growth"
    elif target_growth is not None and peer_growth is not None and peer_growth - target_growth > 0.05:
        adjust = 0.90
        adjust_reason = "Applied -10% peer multiple adjustment for below-peer growth"
    elif target_margin is not None and peer_margin is not None and target_margin - peer_margin > 0.05:
        adjust = 1.05
        adjust_reason = "Applied +5% peer multiple adjustment for above-peer gross margin"
    med_pe_adj = med_pe * adjust if med_pe is not None else None
    med_ev_rev_adj = med_ev_rev * adjust if med_ev_rev is not None else None
    med_ev_ebitda_adj = med_ev_ebitda * adjust if med_ev_ebitda is not None else None
    exit_multiple = med_ev_ebitda_adj if med_ev_ebitda_adj is not None else 15.0

    proj_rows = []
    fcff = []
    revenue = revenue_start
    for i, g in enumerate(growth_path, start=1):
        revenue *= (1 + g)
        ebit = revenue * ebit_margin
        nopat = ebit * (1 - tax_rate)
        da_val = revenue * da_pct
        capex_val = revenue * capex_pct
        nwc_val = revenue * nwc_pct
        fcff_val = nopat + da_val - capex_val - nwc_val
        fcff.append(fcff_val)
        proj_rows.append({"year": f"Y{i}", "revenue": revenue, "ebit": ebit, "nopat": nopat, "da": da_val, "capex": capex_val, "nwc": nwc_val, "fcff": fcff_val})
    ebitda_y5 = proj_rows[-1]["ebit"] + proj_rows[-1]["da"]
    tv_gordon = fcff[-1] * (1 + g_terminal) / (wacc - g_terminal)
    tv_exit = ebitda_y5 * exit_multiple
    tv_base = 0.5 * (tv_gordon + tv_exit)
    pv_fcff = sum(v / ((1 + wacc) ** (i + 1)) for i, v in enumerate(fcff))
    pv_tv = tv_base / ((1 + wacc) ** 5)
    ev = pv_fcff + pv_tv
    equity = ev + cash - total_debt
    implied_dcf = equity / shares
    tv_pct = pv_tv / ev if ev else None

    forward_eps = safe_float(info.get("forwardEps"))
    if forward_eps is None:
        forward_eps = ttm_value(income_q, ["Diluted EPS", "Basic EPS"])
    rev_ttm = ttm_value(income_q, ["Total Revenue"])
    ebit_q = row(income_q, "EBIT", "Operating Income", "Total Operating Income As Reported")
    da_q = row(cashflow_q, "Depreciation And Amortization", "Depreciation Amortization Depletion")
    ebitda_ttm = None
    if ebit_q is not None and da_q is not None:
        ebitda_ttm = sum_last(ebit_q + da_q, 4)
    net_debt = total_debt - cash
    implied_pe = med_pe_adj * forward_eps if med_pe_adj is not None and forward_eps not in (None, 0) and forward_eps > 0 else None
    implied_ev_rev = (med_ev_rev_adj * rev_ttm - net_debt) / shares if med_ev_rev_adj is not None and rev_ttm is not None else None
    implied_ev_ebitda = (med_ev_ebitda_adj * ebitda_ttm - net_debt) / shares if med_ev_ebitda_adj is not None and ebitda_ttm not in (None, 0) and ebitda_ttm > 0 else None
    valid_rel = [x for x in [implied_pe, implied_ev_rev, implied_ev_ebitda] if x is not None]
    implied_rel = float(np.median(valid_rel)) if valid_rel else None
    blended = 0.5 * implied_dcf + 0.5 * implied_rel if implied_rel is not None else implied_dcf
    upside = blended / price - 1 if blended is not None and price not in (None, 0) else None

    sens_w = [wacc + x for x in (-0.01, -0.005, 0, 0.005, 0.01)]
    sens_g = [0.015, 0.020, 0.025, 0.030, 0.035]
    sensitivity = []
    for w in sens_w:
        row_vals = []
        for g in sens_g:
            if w <= g:
                row_vals.append(None)
            else:
                tv = 0.5 * (fcff[-1] * (1 + g) / (w - g) + tv_exit)
                pv = sum(v / ((1 + w) ** (i + 1)) for i, v in enumerate(fcff)) + tv / ((1 + w) ** 5)
                row_vals.append((pv + cash - total_debt) / shares)
        sensitivity.append(row_vals)

    bull = dcf_price(revenue_start, growth_path + 0.03, ebit_margin + 0.02, tax_rate, da_pct, capex_pct, nwc_pct, wacc - 0.01, min(0.03, wacc - 0.015), exit_multiple, cash, total_debt, shares)
    base = dcf_price(revenue_start, growth_path, ebit_margin, tax_rate, da_pct, capex_pct, nwc_pct, wacc, min(0.025, wacc - 0.005), exit_multiple, cash, total_debt, shares)
    bear = dcf_price(revenue_start, growth_path - 0.03, max(0.01, ebit_margin - 0.02), tax_rate, da_pct, capex_pct, nwc_pct, wacc + 0.01, 0.015, exit_multiple, cash, total_debt, shares)

    ma50 = safe_float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else None
    ma150 = safe_float(close.rolling(150).mean().iloc[-1]) if len(close) >= 150 else None
    ma200 = safe_float(close.rolling(200).mean().iloc[-1]) if len(close) >= 200 else None
    pivot = safe_float(close.iloc[-25:-5].max()) if len(close) >= 25 else (safe_float(close.tail(20).max()) if len(close) else None)
    buy_zone_low = pivot
    buy_zone_high = pivot * 1.05 if pivot is not None else None
    in_buy_zone = buy_zone_low is not None and buy_zone_low <= price <= buy_zone_high
    extended = buy_zone_high is not None and price > buy_zone_high
    avg_vol_20 = safe_float(volume.tail(20).mean()) if len(volume) else None
    today_vol = safe_float(volume.iloc[-1]) if len(volume) else None
    vol_ratio = today_vol / avg_vol_20 if avg_vol_20 not in (None, 0) and today_vol is not None else None
    calendar = t.calendar
    next_earnings = parse_earnings_date(calendar)
    days_to_earnings = (next_earnings - DATA_DATE).days if next_earnings else None

    stop_price = price * 0.92 if price is not None else None
    stop_distance = price - stop_price if price is not None and stop_price is not None else None
    shares_to_buy = int((MODEL_ACCOUNT * RISK_PCT) / stop_distance) if stop_distance not in (None, 0) else None
    position_value = shares_to_buy * price if shares_to_buy is not None and price is not None else None
    position_pct = position_value / MODEL_ACCOUNT if position_value is not None else None
    target1 = price * 1.15 if price is not None else None
    target2 = price * 1.30 if price is not None else None
    rr = (target1 - price) / stop_distance if None not in (target1, price, stop_distance) and stop_distance not in (None, 0) else None

    options_text = "Options data not available"
    try:
        expiries = t.options
        if expiries:
            exp = expiries[0]
            chain = t.option_chain(exp)
            calls = chain.calls.copy()
            calls["dist"] = (calls["strike"] - price).abs()
            atm = calls.sort_values("dist").iloc[0]
            iv = safe_float(atm.get("impliedVolatility"))
            if iv is not None:
                if upside is not None and upside > 0.10 and not extended:
                    strategy = "bull call spread or cash-secured put"
                elif upside is not None and upside > 0:
                    strategy = "covered call or wait for a better entry"
                else:
                    strategy = "defined-risk protective put / bear put spread"
                options_text = f"Nearest expiry {exp}; approximate ATM IV {fmt_pct(iv)}. If using options, prefer a {strategy}."
    except Exception:
        pass

    revision_signal = calc_revision_signal(getattr(t, "eps_revisions", pd.DataFrame()), earnings_est)
    bullish = [
        upside is not None and upside > 0.10,
        deep["sepa_score"] >= 6 and deep["stage"] == "2",
        revision_signal is not None and revision_signal > 0,
        in_buy_zone,
        rr is not None and rr >= 2,
        days_to_earnings is None or days_to_earnings > 14,
    ]
    if upside is not None and upside > 0.10 and deep["sepa_score"] >= 6 and deep["stage"] == "2" and not extended and (days_to_earnings is None or days_to_earnings > 14):
        verdict = "🟢 BUY"
        confidence = "High" if sum(bullish) >= 5 else "Medium"
    elif upside is not None and upside > 0 and deep["sepa_score"] >= 4:
        verdict = "🟡 WATCH"
        confidence = "Medium" if sum(bullish) >= 3 else "Low"
    else:
        verdict = "🔴 PASS"
        confidence = "Medium" if upside is not None else "Low"

    key_risks = [
        "DCF output is highly sensitive to WACC and terminal value assumptions.",
        "Semiconductor demand can swing sharply with AI capex, memory pricing, and broader cyclicality.",
        "Technical timing risk increases if the stock is extended above its pivot or if earnings are near.",
        "Rates, export controls, and geopolitical shocks can compress multiples quickly across the group.",
    ]

    report_path = REPORTS_DIR / f"entry-{ticker_symbol}-{DATE_STR}.md"
    lines = []
    lines.append(f"# Entry Decision: {ticker_symbol} — {company}")
    lines.append(f"**Date:** {DATE_STR} | **Source:** Yahoo Finance via yfinance")
    lines.append("")
    lines.append("## Headline")
    rel_text = fmt_curr(implied_rel) if implied_rel is not None else "N/A"
    bullish_method = "DCF" if implied_rel is None or implied_dcf >= (implied_rel or -1e9) else "Relative"
    bearish_method = "Relative" if implied_rel is not None and implied_rel <= implied_dcf else "DCF"
    most_bull = max([x for x in [implied_dcf, implied_rel] if x is not None])
    most_bear = min([x for x in [implied_dcf, implied_rel] if x is not None])
    lines.append(f"Blended fair value ≈ {fmt_curr(blended)} vs current {fmt_curr(price)} → {fmt_pct(upside, sign=True)} upside/downside.")
    lines.append(f"Most bullish method: {bullish_method} at {fmt_curr(most_bull)}. Most bearish: {bearish_method} at {fmt_curr(most_bear)}.")
    lines.append("")
    lines.append("## Valuation Summary")
    lines.append("| Method | Implied Price | Weight | Key Assumption |")
    lines.append("|---|---|---|---|")
    lines.append(f"| DCF | {fmt_curr(implied_dcf)} | 50% | WACC {fmt_pct(wacc)}, terminal g {fmt_pct(g_terminal)} |")
    lines.append(f"| Relative | {rel_text} | 50% | Median of {len(peer_rows)} peers; {adjust_reason} |")
    lines.append("| SOTP | N/A | — | No segment data available in yfinance |")
    lines.append(f"| **Blended** | **{fmt_curr(blended)}** | **100%** | |")
    lines.append("")
    lines.append(f"**vs Current Price ({fmt_curr(price)}):** {fmt_pct(upside, sign=True)} upside/downside")
    lines.append("")
    lines.append("## DCF Build")
    lines.append("")
    lines.append("### Assumptions")
    lines.append("| Parameter | Value | Source |")
    lines.append("|---|---|---|")
    lines.append(f"| Revenue growth Y1 | {fmt_pct(y1_growth)} | Consensus / hist CAGR |")
    lines.append(f"| Revenue growth Y5 | {fmt_pct(growth_path[-1])} | Faded toward terminal |")
    lines.append(f"| Terminal growth | {fmt_pct(g_terminal)} | Long-run GDP proxy |")
    lines.append(f"| EBIT margin | {fmt_pct(ebit_margin)} | 3yr median |")
    lines.append(f"| D&A % of revenue | {fmt_pct(da_pct)} | 3yr median |")
    lines.append(f"| CapEx % of revenue | {fmt_pct(capex_pct)} | 3yr median |")
    lines.append(f"| WACC | {fmt_pct(wacc)} | CAPM / debt mix |")
    lines.append(f"| Risk-free rate | {fmt_pct(rf)} | {rf_source} |")
    lines.append(f"| Cost of equity | {fmt_pct(ke)} | CAPM |")
    lines.append(f"| Cost of debt | {fmt_pct(kd)} | Effective rate |")
    lines.append(f"| Tax rate | {fmt_pct(tax_rate)} | 3yr median effective |")
    lines.append("")
    lines.append("### 5-Year FCFF Projection ($M)")
    lines.append("| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for r in proj_rows:
        lines.append(f"| {r['year']} | {fmt_num(r['revenue']/1e6,0)} | {fmt_num(r['ebit']/1e6,0)} | {fmt_num(r['nopat']/1e6,0)} | {fmt_num(r['da']/1e6,0)} | {fmt_num(r['capex']/1e6,0)} | {fmt_num(r['nwc']/1e6,0)} | {fmt_num(r['fcff']/1e6,0)} |")
    lines.append("")
    lines.append("### EV-to-Equity Bridge ($M)")
    lines.append("| Component | Value |")
    lines.append("|---|---|")
    lines.append(f"| PV of FCFF | {fmt_num(pv_fcff/1e6,0)} |")
    lines.append(f"| PV of Terminal Value | {fmt_num(pv_tv/1e6,0)} |")
    lines.append(f"| Terminal Value % of EV | {fmt_pct(tv_pct)} |")
    lines.append(f"| Enterprise Value | {fmt_num(ev/1e6,0)} |")
    lines.append(f"| + Cash | {fmt_num(cash/1e6,0)} |")
    lines.append(f"| − Total Debt | {fmt_num(total_debt/1e6,0)} |")
    lines.append(f"| Equity Value | {fmt_num(equity/1e6,0)} |")
    lines.append(f"| ÷ Shares Outstanding | {fmt_num(shares/1e6,0)} |")
    lines.append(f"| **Implied Price** | **{fmt_curr(implied_dcf)}** |")
    lines.append("")
    lines.append("## Peer Comparison")
    lines.append("| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |")
    lines.append("|---|---|---|---|---|---|")
    for _, pr in peer_df.iterrows():
        lines.append(f"| {pr['ticker']} | {fmt_mult(pr['pe_fwd'])} | {fmt_mult(pr['ev_rev'])} | {fmt_mult(pr['ev_ebitda'])} | {fmt_pct(pr['gross_margin'])} | {fmt_pct(pr['rev_growth'], sign=True)} |")
    if not peer_df.empty:
        lines.append(f"| **Peer Median** | {fmt_mult(med_pe)} | {fmt_mult(med_ev_rev)} | {fmt_mult(med_ev_ebitda)} | {fmt_pct(peer_margin)} | {fmt_pct(peer_growth, sign=True)} |")
    lines.append(f"| **{ticker_symbol}** | {fmt_mult(safe_float(info.get('forwardPE')))} | {fmt_mult(safe_float(info.get('enterpriseToRevenue')))} | {fmt_mult(safe_float(info.get('enterpriseToEbitda')))} | {fmt_pct(safe_float(info.get('grossMargins')))} | {fmt_pct(safe_float(info.get('revenueGrowth')), sign=True)} |")
    lines.append("")
    lines.append("## Sensitivity Matrix (Implied Share Price)")
    lines.append("| WACC ↓ \\ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |")
    lines.append("|---|---|---|---|---|---|")
    for idx, w in enumerate(sens_w):
        label = f"**{w*100:.1f}% (Base)**" if abs(w - wacc) < 1e-9 else f"{w*100:.1f}%"
        vals = " | ".join(fmt_curr(v) for v in sensitivity[idx])
        lines.append(f"| {label} | {vals} |")
    lines.append("")
    lines.append("## Scenarios")
    lines.append("| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |")
    lines.append("|---|---|---|---|---|---|---|")
    lines.append(f"| 🐂 Bull | +3% | +2% | -1% | 3.0% | {fmt_curr(bull)} | {fmt_pct((bull/price-1) if bull is not None and price not in (None,0) else None, sign=True)} |")
    lines.append(f"| 📊 Base | — | — | — | {fmt_pct(g_terminal)} | {fmt_curr(base)} | {fmt_pct((base/price-1) if base is not None and price not in (None,0) else None, sign=True)} |")
    lines.append(f"| 🐻 Bear | -3% | -2% | +1% | 1.5% | {fmt_curr(bear)} | {fmt_pct((bear/price-1) if bear is not None and price not in (None,0) else None, sign=True)} |")
    lines.append("")
    lines.append("## Entry Plan")
    lines.append("| Parameter | Value |")
    lines.append("|---|---|")
    lines.append(f"| Current Price | {fmt_curr(price)} |")
    lines.append(f"| Buy Zone | {fmt_curr(buy_zone_low)} – {fmt_curr(buy_zone_high)} |")
    if in_buy_zone:
        zone_status = "✅ Yes"
    elif extended:
        zone_status = "❌ No (extended)"
    else:
        zone_status = "⏳ Not yet"
    lines.append(f"| In Buy Zone? | {zone_status} |")
    lines.append(f"| Stop Loss | {fmt_curr(stop_price)} ({fmt_pct((stop_price/price-1) if stop_price is not None and price not in (None,0) else None, sign=True)} from entry) |")
    lines.append(f"| Position Size | Illustrative {shares_to_buy if shares_to_buy is not None else 'N/A'} shares ({fmt_curr(position_value,0)} = {fmt_pct(position_pct)} of ${MODEL_ACCOUNT:,.0f} account) |")
    lines.append(f"| Risk Per Trade | {fmt_curr(MODEL_ACCOUNT * RISK_PCT,0)} ({fmt_pct(RISK_PCT)}) |")
    lines.append(f"| Target 1 (+15%) | {fmt_curr(target1)} |")
    lines.append(f"| Target 2 (+30%) | {fmt_curr(target2)} |")
    lines.append(f"| Reward/Risk | {fmt_num(rr,2)}:1 |")
    earn_status = "✅ Clear" if days_to_earnings is None or days_to_earnings > 14 else f"⚠️ {days_to_earnings} days away"
    lines.append(f"| Earnings Proximity | {earn_status} |")
    vol_status = f"✅ {fmt_num(vol_ratio,2)}x avg" if vol_ratio is not None and vol_ratio >= 1.0 else f"❌ {fmt_num(vol_ratio,2)}x avg"
    lines.append(f"| Volume Confirmation | {vol_status} |")
    lines.append("")
    lines.append("## Options Strategy")
    lines.append(options_text)
    lines.append("")
    lines.append("## Verdict")
    lines.append(f"**{verdict}**")
    lines.append(f"**Confidence:** {confidence}")
    if verdict == "🟢 BUY":
        verdict_text = "Valuation still offers a meaningful cushion versus spot, the trend remains constructive, and the setup is close enough to a proper entry to justify actionable follow-up."
    elif verdict == "🟡 WATCH":
        verdict_text = "Valuation is acceptable to attractive, but either the stock is extended or the timing profile is not clean enough to chase. Wait for a tighter base or better risk/reward."
    else:
        verdict_text = "Either fair value sits below spot or the technical/timing picture is poor enough that the stock does not clear an actionable entry threshold today."
    lines.append(verdict_text)
    lines.append("")
    lines.append("## Key Risks")
    for i, risk in enumerate(key_risks, start=1):
        lines.append(f"{i}. {risk}")
    lines.append("")
    lines.append("## Caveats")
    lines.append("- TTM data may lag real-time; peer multiples reflect current market sentiment")
    lines.append("- DCF sensitivity table matters more than the point estimate")
    lines.append("- yfinance data is unofficial; cross-check any decision with primary SEC filings")
    lines.append("- Not financial advice — research and educational purposes only")
    report_path.write_text("\n".join(lines))

    return {
        "ticker": ticker_symbol,
        "company": company,
        "price": price,
        "fair_value": blended,
        "upside": upside,
        "verdict": verdict,
        "confidence": confidence,
        "in_buy_zone": in_buy_zone,
        "extended": extended,
        "buy_zone": (buy_zone_low, buy_zone_high),
        "report_file": report_path.name,
    }


def pipeline_summary(sector_df, leaders_df, deep_results, entry_results, sector_meta):
    funnel = {
        "universe": {"input": 0, "passed": 0, "filtered": 0},
        "sector": {"input": len(sector_df), "passed": len(leaders_df), "filtered": len(sector_df) - len(leaders_df)},
        "deep_dive": {
            "input": len(deep_results),
            "buy": sum(1 for x in deep_results if x['verdict'] == '🟢 BUY'),
            "watch": sum(1 for x in deep_results if x['verdict'] == '🟡 WATCH'),
            "pass": sum(1 for x in deep_results if x['verdict'] == '🔴 PASS'),
            "neutral": sum(1 for x in deep_results if x['verdict'] == '⚪ NEUTRAL'),
        },
        "entry": {"input": len(entry_results), "actionable": sum(1 for x in entry_results if x['verdict'] in {'🟢 BUY', '🟡 WATCH'})},
    }
    deep_by_ticker = {d['ticker']: d for d in deep_results}
    entry_by_ticker = {e['ticker']: e for e in entry_results}
    actionable = [e for e in entry_results if e['verdict'] in {'🟢 BUY', '🟡 WATCH'}]
    actionable.sort(key=lambda x: (0 if x['verdict'] == '🟢 BUY' else 1, -(x['upside'] or -999)), reverse=False)
    watchlist = [e for e in entry_results if e['verdict'] == '🟡 WATCH']
    non_actionable = [e for e in entry_results if e['verdict'] == '🔴 PASS']

    lines = []
    lines.append(f"# Research Pipeline: NASDAQ Semiconductors — {DATE_STR}")
    lines.append("")
    lines.append("## Parameters")
    lines.append("| Setting | Value |")
    lines.append("|---|---|")
    lines.append("| Mode | Sector Focus |")
    lines.append("| Sector(s) | Semiconductors (Technology sub-industry) |")
    lines.append(f"| Top N per Sector | {TOP_N} |")
    lines.append(f"| Min Market Cap | ${MIN_MCAP/1e9:.0f}B |")
    lines.append(f"| Min Avg Volume | {MIN_VOL/1000:.0f}K |")
    lines.append(f"| Data Date | {DATE_STR} |")
    lines.append("| Source | Yahoo Finance via yfinance |")
    lines.append("")
    lines.append("## Research Funnel")
    lines.append("| Phase | Input | Passed Filters | Filtered Out |")
    lines.append("|---|---|---|---|")
    lines.append("| 1. Universe Scan | Skipped (Sector Focus) | User-specified sector | — |")
    lines.append(f"| 2. Sector Analysis | 1 sector, {funnel['sector']['input']} stocks | {funnel['sector']['passed']} leaders shortlisted | {funnel['sector']['filtered']} filtered |")
    lines.append(f"| 3. Stock Deep Dive | {funnel['deep_dive']['input']} stocks | {funnel['deep_dive']['buy'] + funnel['deep_dive']['watch']} actionable (BUY/WATCH) | {funnel['deep_dive']['pass'] + funnel['deep_dive']['neutral']} (PASS/NEUTRAL) |")
    lines.append(f"| 4. Entry Decision | {funnel['entry']['input']} stocks | {funnel['entry']['actionable']} with clear entry/watch status | {funnel['entry']['input'] - funnel['entry']['actionable']} pass |")
    lines.append("")
    lines.append("## Verdicts Summary")
    lines.append("| Ticker | Company | Sector | Deep Dive Verdict | Fair Value | Current | Upside | SEPA | Entry Status |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for e in entry_results:
        d = deep_by_ticker[e['ticker']]
        entry_status = "In buy zone" if e['in_buy_zone'] else ("Extended" if e['extended'] else "Setup forming")
        lines.append(f"| {e['ticker']} | {e['company']} | Technology | {d['verdict']} | {fmt_curr(e['fair_value'])} | {fmt_curr(e['price'])} | {fmt_pct(e['upside'], sign=True)} | {d['sepa_score']}/8 | {entry_status} |")
    lines.append("")
    lines.append("## Top 3 Actionable Ideas")
    lines.append("")
    shown = actionable[:3] if actionable else entry_results[:3]
    for idx, e in enumerate(shown, start=1):
        d = deep_by_ticker[e['ticker']]
        zone = f"{fmt_curr(e['buy_zone'][0])}–{fmt_curr(e['buy_zone'][1])}"
        thesis = "Combines the best balance of growth, estimate momentum, and technical quality in the semiconductor group." if d['verdict'] == '🟢 BUY' else "Fundamentals remain strong, but the stock needs either a cleaner entry or a tighter consolidation before becoming a chaseable setup."
        lines.append(f"### {idx}. {e['ticker']} — {e['company']}")
        lines.append(f"**Verdict:** {e['verdict']} | **Fair Value:** {fmt_curr(e['fair_value'])} ({fmt_pct(e['upside'], sign=True)} upside) | **SEPA:** {d['sepa_score']}/8 | **Entry:** {zone}")
        lines.append(thesis)
        lines.append(f"- 📊 [Full Analysis](reports/{d['report_file']})")
        lines.append(f"- 💰 [Entry Decision](reports/{e['report_file']})")
        lines.append("")
    lines.append("## Watch List (Not Yet Actionable)")
    lines.append("| Ticker | Company | Why Watch | What Would Change It |")
    lines.append("|---|---|---|---|")
    watch_candidates = [x for x in entry_results if x['verdict'] != '🟢 BUY']
    if watch_candidates:
        for e in watch_candidates:
            why = "Extended above the optimal buy zone" if e['extended'] else "Needs cleaner breakout confirmation"
            change = "A new base / tighter consolidation near the 50DMA or a pullback into buy zone" if e['extended'] else "Higher-volume breakout through pivot"
            lines.append(f"| {e['ticker']} | {e['company']} | {why} | {change} |")
    else:
        lines.append("| — | — | — | — |")
    lines.append("")
    lines.append("## All Reports Generated")
    lines.append("| Report | File |")
    lines.append("|---|---|")
    lines.append(f"| Sector: Semiconductors | `reports/{SECTOR_REPORT.name}` |")
    for d in deep_results:
        lines.append(f"| Stock: {d['ticker']} | `reports/{d['report_file']}` |")
    for e in entry_results:
        lines.append(f"| Entry: {e['ticker']} | `reports/{e['report_file']}` |")
    lines.append(f"| Pipeline Summary | `{PIPELINE_REPORT.name}` |")
    lines.append("")
    lines.append("## Pipeline Execution Log")
    lines.append("| Phase | Duration | Tickers Processed | Errors |")
    lines.append("|---|---|---|---|")
    lines.append(f"| Sector (Semiconductors) | N/A | {len(sector_df)} | 0 fatal |")
    lines.append(f"| Deep Dive | N/A | {len(deep_results)} | 0 fatal |")
    lines.append(f"| Entry | N/A | {len(entry_results)} | 0 fatal |")
    PIPELINE_REPORT.write_text("\n".join(lines))


def main():
    screened = screen_universe()
    sector_df, skipped = build_sector_rows(screened)
    sector_df.to_csv(RANKING_CSV, index=False)
    leaders_df, sector_meta = build_sector_report(sector_df, skipped)
    picks = leaders_df.head(TOP_N)["ticker"].tolist()
    deep_results = [stock_deep_dive(t) for t in picks]
    actionable_for_entry = [d['ticker'] for d in deep_results if d['verdict'] in {'🟢 BUY', '🟡 WATCH'} and d['sepa_score'] >= 4]
    if len(actionable_for_entry) < 2:
        actionable_for_entry = picks[:TOP_N]
    entry_results = [entry_decision(t, next(d for d in deep_results if d['ticker'] == t)) for t in actionable_for_entry]
    pipeline_summary(sector_df, leaders_df, deep_results, entry_results, sector_meta)
    print("Generated reports:")
    print(SECTOR_REPORT)
    for d in deep_results:
        print(REPORTS_DIR / d['report_file'])
    for e in entry_results:
        print(REPORTS_DIR / e['report_file'])
    print(PIPELINE_REPORT)


if __name__ == "__main__":
    main()
