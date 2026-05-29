"""
NASDAQ Technology Sector — AI-Focused Pipeline
Sector Focus Mode: sector-analysis → stock-deep-dive (top AI stocks)
Audience: software engineer with AI interest
"""

import yfinance as yf
import pandas as pd
import numpy as np
import time, datetime, os, math, warnings
warnings.filterwarnings("ignore")

# ── Config ───────────────────────────────────────────────────────────────────
TODAY      = datetime.date.today().strftime("%Y-%m-%d")
REPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "reports")
os.makedirs(REPORT_DIR, exist_ok=True)

EXCHANGES   = ["NMS", "NGM", "NCM"]
SECTOR      = "Technology"
MIN_MCAP    = 1e9          # $1B+
MIN_VOL     = 500_000      # 500K avg daily vol
TOP_SECTOR  = 30           # stocks to rank in growth table
TOP_DIVE    = 7            # stocks to deep-dive
DEEP_DELAY  = 1.0          # seconds between deep-dive fetches

# AI sub-themes for a software engineer
AI_KEYWORDS = [
    "ai", "artificial intelligence", "machine learning", "deep learning",
    "neural", "llm", "language model", "gpu", "data center",
    "cloud", "inference", "semiconductor", "chip", "analytics",
    "mlops", "platform", "automation", "robotics", "autonomous",
    "cybersecurity", "security", "networking", "software", "saas",
    "database", "developer", "devops", "infrastructure", "hyperscaler",
]

# Curated AI anchor tickers (always include if on NASDAQ)
AI_ANCHOR_TICKERS = [
    "NVDA","MSFT","GOOGL","META","AMZN","AVGO","AMD","QCOM",
    "MRVL","PLTR","CRWD","PANW","DDOG","SNOW","MDB","AAPL",
    "INTC","ARM","ANET","SMCI","PATH","SOUN","AI","RBRK",
    "TSLA","ORCL","CRM","NOW","ADBE","INTU","KLAC","AMAT","LRCX",
    "TXN","NXPI","ON","MCHP","ANSS","CDNS","SNPS",
]

# ── Helpers ──────────────────────────────────────────────────────────────────
def fmt_b(v, dec=2):
    if v is None or (isinstance(v, float) and math.isnan(v)): return "N/A"
    if abs(v) >= 1e12: return f"${v/1e12:.{dec}f}T"
    if abs(v) >= 1e9:  return f"${v/1e9:.{dec}f}B"
    if abs(v) >= 1e6:  return f"${v/1e6:.0f}M"
    return f"${v:.0f}"

def pct_s(v, dec=1):
    if v is None or (isinstance(v, float) and math.isnan(v)): return "N/A"
    return f"{v*100:+.{dec}f}%"

def num(v):
    if v is None: return None
    try:    return float(v)
    except: return None

def safe_row(df, *keys):
    for k in keys:
        if k in df.index: return df.loc[k]
    return None

def arrow(v):
    if v is None: return "→"
    if v > 0.02:  return "↑"
    if v < -0.02: return "↓"
    return "→"

def mult(v, suffix="x", dec=1):
    """Format a multiple like 25.3x, or N/A."""
    if v is None or (isinstance(v, float) and math.isnan(v)): return "N/A"
    return f"{v:.{dec}f}{suffix}"

def fmt_de(v):
    if v is None or (isinstance(v, float) and math.isnan(v)): return "N/A"
    return f"{v:.2f}"

PIPE_LOG = []
def log(msg): print(msg); PIPE_LOG.append(msg)

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 1: SECTOR SCAN — fetch all NASDAQ Tech stocks
# ═══════════════════════════════════════════════════════════════════════════════
log("\n" + "="*70)
log("PHASE 1 — NASDAQ Technology Sector Scan")
log("="*70)

raw = {}
for exch in EXCHANGES:
    eq = yf.EquityQuery("and", [
        yf.EquityQuery("eq", ["exchange", exch]),
        yf.EquityQuery("eq", ["sector", SECTOR]),
    ])
    offset = 0
    while True:
        try:
            res   = yf.screen(eq, offset=offset, size=250)
            qs    = res.get("quotes", [])
            total = res.get("total", 0)
        except Exception as e:
            log(f"  ⚠ {exch}: {e}"); break
        if not qs: break
        for q in qs:
            sym = q.get("symbol","")
            if sym and sym not in raw: raw[sym] = q
        offset += len(qs)
        if len(qs) < 250: break
        time.sleep(0.2)
    log(f"  {exch}: {sum(1 for q in raw.values() if q.get('exchange')==exch)} tech stocks")

log(f"\n  Total NASDAQ Technology stocks: {len(raw)}")

# Build base list
stocks = []
for sym, q in raw.items():
    mcap = num(q.get("marketCap"))
    avg_vol = num(q.get("averageDailyVolume3Month"))
    if not mcap or mcap < MIN_MCAP: continue
    if avg_vol and avg_vol < MIN_VOL: continue
    name = q.get("shortName") or q.get("longName") or sym
    is_ai = (sym.upper() in [t.upper() for t in AI_ANCHOR_TICKERS] or
             any(kw in name.lower() for kw in AI_KEYWORDS))
    stocks.append({
        "symbol":    sym,
        "name":      name,
        "exchange":  q.get("exchange",""),
        "mcap":      mcap,
        "price":     num(q.get("regularMarketPrice")),
        "fwd_pe":    num(q.get("forwardPE")),
        "wk52_chg":  num(q.get("fiftyTwoWeekChangePercent")),
        "high_52w":  num(q.get("fiftyTwoWeekHigh")),
        "low_52w":   num(q.get("fiftyTwoWeekLow")),
        "avg_vol":   avg_vol,
        "is_ai":     is_ai,
    })

stocks.sort(key=lambda s: s["mcap"] or 0, reverse=True)
log(f"  After MCap≥$1B + Vol≥500K filter: {len(stocks)} stocks")
log(f"  AI-tagged stocks: {sum(1 for s in stocks if s['is_ai'])}")

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 2: GROWTH METRICS — top 40 by MCap (includes all AI anchor tickers)
# ═══════════════════════════════════════════════════════════════════════════════
log("\n" + "="*70)
log("PHASE 2 — Fetching Growth & Valuation Metrics (top 40 by MCap)")
log("="*70)

# Priority: AI anchors first, then top by mcap
priority = {s["symbol"]:i for i,s in enumerate(stocks)}
anchors_in = [s for s in stocks if s["symbol"] in [t.upper() for t in AI_ANCHOR_TICKERS]]
rest = [s for s in stocks if s not in anchors_in]
candidate_pool = (anchors_in + rest)[:40]

log(f"  Fetching fundamentals for {len(candidate_pool)} stocks …\n")

def fetch_fundamentals(sym):
    try:
        t  = yf.Ticker(sym)
        info = t.info
        inc_a = t.income_stmt
        cf_a  = t.cashflow
        bs_a  = t.balance_sheet

        # Revenue growth YoY
        rev_row = safe_row(inc_a, "Total Revenue")
        rev_growth = None
        if rev_row is not None and len(rev_row) >= 2:
            r0, r1 = num(rev_row.iloc[0]), num(rev_row.iloc[1])
            if r0 and r1 and r1 != 0: rev_growth = (r0 - r1) / abs(r1)

        # EPS growth YoY
        eps_row = safe_row(inc_a, "Diluted EPS", "Basic EPS")
        eps_growth = None
        if eps_row is not None and len(eps_row) >= 2:
            e0, e1 = num(eps_row.iloc[0]), num(eps_row.iloc[1])
            if e0 is not None and e1 and e1 > 0: eps_growth = (e0 - e1) / abs(e1)

        # Revenue trend (3 years)
        rev_hist = []
        if rev_row is not None:
            for v in rev_row.iloc[:3]: rev_hist.append(num(v))

        # EPS trend
        eps_hist = []
        if eps_row is not None:
            for v in eps_row.iloc[:3]: eps_hist.append(num(v))

        # Gross margin
        gross_row = safe_row(inc_a, "Gross Profit")
        gm = None
        if gross_row is not None and rev_row is not None:
            g0, r0 = num(gross_row.iloc[0]), num(rev_row.iloc[0])
            if g0 and r0: gm = g0/r0

        # Op margin
        op_row = safe_row(inc_a, "Operating Income", "Ebit")
        om = None
        if op_row is not None and rev_row is not None:
            o0, r0 = num(op_row.iloc[0]), num(rev_row.iloc[0])
            if o0 is not None and r0: om = o0/r0

        # Net margin
        ni_row = safe_row(inc_a, "Net Income")
        nm = None
        if ni_row is not None and rev_row is not None:
            n0, r0 = num(ni_row.iloc[0]), num(rev_row.iloc[0])
            if n0 is not None and r0: nm = n0/r0

        # FCF
        ocf_row = safe_row(cf_a, "Operating Cash Flow", "Cash Flow From Continuing Operating Activities")
        cap_row = safe_row(cf_a, "Capital Expenditure")
        fcf = None
        if ocf_row is not None and cap_row is not None:
            o0 = num(ocf_row.iloc[0]); c0 = num(cap_row.iloc[0])
            if o0 and c0: fcf = o0 + c0

        # Debt/equity
        eq_row = safe_row(bs_a, "Stockholders Equity", "Common Stock Equity")
        de = None
        total_debt = num(info.get("totalDebt"))
        if eq_row is not None and total_debt:
            e0 = num(eq_row.iloc[0])
            if e0 and e0 > 0: de = total_debt / e0

        # Estimate revisions
        ee = t.earnings_estimate
        est_rev = None
        if ee is not None and not ee.empty and "0y" in ee.index:
            row = ee.loc["0y"]
            curr = num(row.get("avg"))
            d30 = num(row.get("-30d")) if "-30d" in row.index else None
            if curr and d30 and d30 != 0:
                est_rev = (curr - d30) / abs(d30)

        # Analyst targets
        tgt = info.get("targetMeanPrice")
        tgt_high = info.get("targetHighPrice")
        tgt_low  = info.get("targetLowPrice")

        return {
            "rev_growth":  rev_growth,
            "eps_growth":  eps_growth,
            "rev_hist":    rev_hist,
            "eps_hist":    eps_hist,
            "gm":          gm,
            "om":          om,
            "nm":          nm,
            "fcf":         fcf,
            "de":          de,
            "ev_ebitda":   num(info.get("enterpriseToEbitda")),
            "ps_ttm":      num(info.get("priceToSalesTrailing12Months")),
            "est_rev":     est_rev,
            "target_mean": num(tgt),
            "target_high": num(tgt_high),
            "target_low":  num(tgt_low),
            "industry":    info.get("industry","N/A"),
            "beta":        num(info.get("beta")),
            "short_pct":   num(info.get("shortPercentOfFloat")),
            "current_ratio": num(info.get("currentRatio")),
            "description": (info.get("longBusinessSummary") or "")[:400],
        }
    except Exception as e:
        return {"_error": str(e)[:100]}

fund_data = {}
for i, s in enumerate(candidate_pool):
    sym = s["symbol"]
    print(f"  [{i+1}/{len(candidate_pool)}] {sym:<8}", end="", flush=True)
    d = fetch_fundamentals(sym)
    fund_data[sym] = d
    err = d.get("_error","")
    if err: print(f" ⚠ {err[:50]}")
    else:
        rg = d.get("rev_growth")
        eg = d.get("eps_growth")
        print(f" rev={pct_s(rg) if rg else 'N/A':>8}  eps={pct_s(eg) if eg else 'N/A':>8}")
    time.sleep(0.4)

# ── Composite Score ──────────────────────────────────────────────────────────
def pct_rank_list(vals):
    """Return percentile rank (0-100) for each value in list (nan-safe)."""
    arr = np.array([v if v is not None else np.nan for v in vals], dtype=float)
    finite = arr[~np.isnan(arr)]
    result = []
    for v in arr:
        if np.isnan(v):
            result.append(50.0)  # neutral rank for missing
        else:
            result.append(np.sum(finite <= v) / len(finite) * 100)
    return result

syms       = [s["symbol"] for s in candidate_pool]
rev_gs     = [fund_data[s].get("rev_growth") for s in syms]
eps_gs     = [fund_data[s].get("eps_growth") for s in syms]
est_revs   = [fund_data[s].get("est_rev")    for s in syms]

r_rank  = pct_rank_list(rev_gs)
e_rank  = pct_rank_list(eps_gs)
est_rank = pct_rank_list(est_revs)

for i, s in enumerate(candidate_pool):
    s["rev_growth"]  = rev_gs[i]
    s["eps_growth"]  = eps_gs[i]
    s["est_rev"]     = est_revs[i]
    s["composite"]   = r_rank[i]*0.40 + e_rank[i]*0.30 + est_rank[i]*0.30
    d = fund_data[s["symbol"]]
    for k in ["gm","om","nm","fcf","de","ev_ebitda","ps_ttm","beta",
              "industry","target_mean","short_pct","description"]:
        s[k] = d.get(k)

candidate_pool.sort(key=lambda s: s["composite"], reverse=True)

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 3: SEPA TECHNICAL SCREEN — top 20 by composite score
# ═══════════════════════════════════════════════════════════════════════════════
log("\n" + "="*70)
log("PHASE 3 — SEPA Technical Screen (top 20 by composite score)")
log("="*70)

def sepa_check(sym):
    try:
        hist = yf.Ticker(sym).history(period="1y", auto_adjust=True)
        if hist.empty or len(hist) < 50: return None
        close = hist["Close"].dropna()
        vol   = hist["Volume"].dropna()
        if len(close) < 50: return None

        p    = float(close.iloc[-1])
        ma50 = float(close.rolling(50).mean().iloc[-1])
        ma150= float(close.rolling(150).mean().iloc[-1]) if len(close)>=150 else None
        ma200= float(close.rolling(200).mean().iloc[-1]) if len(close)>=200 else None
        ma200_1m = float(close.rolling(200).mean().iloc[-22]) if len(close)>=222 else None

        h52 = float(close.max())
        l52 = float(close.min())

        c1 = (p > ma150 and p > ma200) if ma150 and ma200 else False
        c2 = (ma150 > ma200) if ma150 and ma200 else False
        c3 = (ma200 > ma200_1m) if ma200 and ma200_1m else False
        c4 = (ma50 > ma150 and ma50 > ma200) if ma150 and ma200 else False
        c5 = p > ma50
        c6 = (p - l52) / l52 >= 0.30 if l52 else False
        c7 = (h52 - p) / h52 <= 0.25 if h52 else False

        # RS vs QQQ (1y)
        try:
            qqq = yf.download("QQQ", period="1y", auto_adjust=True, progress=False)["Close"]
            stock_ret = (close.iloc[-1] / close.iloc[0]) - 1
            qqq_ret   = (float(qqq.iloc[-1]) / float(qqq.iloc[0])) - 1
            rs_vs_qqq = stock_ret - qqq_ret
            c8 = rs_vs_qqq > 0
        except:
            rs_vs_qqq = None
            c8 = None

        conds = [c1,c2,c3,c4,c5,c6,c7,c8]
        score = sum(1 for c in conds if c is True)

        # Stage determination
        if ma150 and ma200:
            if c4 and c1 and c5: stage = 2
            elif (not c4) and (ma200 > p if ma200 else False): stage = 4
            elif c2 and not c4: stage = 1
            else: stage = 3
        else:
            stage = "?"

        return {
            "score": score, "stage": stage,
            "c1":c1,"c2":c2,"c3":c3,"c4":c4,"c5":c5,"c6":c6,"c7":c7,"c8":c8,
            "ma50":ma50,"ma150":ma150,"ma200":ma200,
            "h52":h52,"l52":l52,"price":p,
            "pct_above_low": (p-l52)/l52 if l52 else None,
            "pct_from_high": (h52-p)/h52 if h52 else None,
            "rs_vs_qqq": rs_vs_qqq,
        }
    except Exception as e:
        return {"score":0,"stage":"?","error":str(e)[:60]}

sepa_pool = candidate_pool[:20]
log(f"  Running SEPA on {len(sepa_pool)} stocks …")
qqq_hist = None
try:
    qqq_hist = yf.download("QQQ", period="1y", auto_adjust=True, progress=False)["Close"]
    log(f"  QQQ 1y return: {pct_s((float(qqq_hist.iloc[-1])/float(qqq_hist.iloc[0]))-1)}")
except: pass

sepa_results = {}
for i, s in enumerate(sepa_pool):
    sym = s["symbol"]
    print(f"  [{i+1}/{len(sepa_pool)}] {sym:<8}", end="", flush=True)
    r = sepa_check(sym)
    sepa_results[sym] = r
    if r:
        print(f" SEPA={r.get('score','?')}/8  Stage={r.get('stage','?')}")
    else:
        print(" — no data")
    s["sepa"] = r
    time.sleep(0.3)

# Select deep-dive candidates: prioritize AI anchor + high composite + sepa ≥ 4
def dive_score(s):
    sepa = s.get("sepa") or {}
    sepa_n = sepa.get("score", 0) or 0
    is_anchor = 3 if s["symbol"] in [t.upper() for t in AI_ANCHOR_TICKERS] else 0
    return s["composite"] * 0.5 + sepa_n * 6 + is_anchor * 10

candidate_pool.sort(key=dive_score, reverse=True)
dive_candidates = candidate_pool[:TOP_DIVE]
log(f"\n  Top {TOP_DIVE} selected for deep dive: {[s['symbol'] for s in dive_candidates]}")

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 4: STOCK DEEP DIVE — top AI stocks
# ═══════════════════════════════════════════════════════════════════════════════
log("\n" + "="*70)
log("PHASE 4 — Stock Deep Dive (AI-focused)")
log("="*70)

def verdict(sepa_score, stage, eps_growth, est_rev_dir):
    if sepa_score is None: sepa_score = 0
    eps_ok = eps_growth is not None and eps_growth >= 0.20
    est_up = est_rev_dir is not None and est_rev_dir > 0
    stage2 = str(stage) == "2"
    if sepa_score >= 6 and stage2 and eps_ok and est_up:
        return "🟢 BUY"
    if sepa_score >= 4 or (stage2 and eps_ok):
        return "🟡 WATCH"
    if sepa_score < 4 or (not eps_ok and not stage2):
        return "🔴 PASS"
    return "⚪ NEUTRAL"

def rs_periods(sym, qqq_dl):
    results = {}
    try:
        for period, label in [("3mo","3M"),("6mo","6M"),("1y","12M")]:
            sh = yf.Ticker(sym).history(period=period, auto_adjust=True)["Close"]
            if sh.empty: continue
            sr = (float(sh.iloc[-1])/float(sh.iloc[0])) - 1
            qh = yf.download("QQQ", period=period, auto_adjust=True, progress=False)["Close"]
            qr = (float(qh.iloc[-1])/float(qh.iloc[0])) - 1
            results[label] = (sr, qr, sr-qr)
    except: pass
    return results

def fetch_earnings(sym):
    try:
        t = yf.Ticker(sym)
        hist = t.earnings_history
        cal  = t.calendar
        return hist, cal
    except:
        return None, None

def fetch_sentiment(sym):
    try:
        t = yf.Ticker(sym)
        recs = t.recommendations
        pt   = t.analyst_price_targets
        upgr = t.upgrades_downgrades
        insider = t.insider_transactions
        return recs, pt, upgr, insider
    except:
        return None, None, None, None

deep_reports = {}
all_verdicts = []

for i, s in enumerate(dive_candidates):
    sym = s["symbol"]
    log(f"\n  [{i+1}/{TOP_DIVE}] Deep diving {sym} …")
    fd = fund_data.get(sym, {})
    sepa_r = s.get("sepa") or {}

    # Fetch additional data
    time.sleep(DEEP_DELAY)
    eh, cal = fetch_earnings(sym)
    time.sleep(0.5)
    recs, pt, upgr, insider = fetch_sentiment(sym)
    time.sleep(0.5)
    rs = rs_periods(sym, qqq_hist)

    sepa_score = sepa_r.get("score", 0)
    stage      = sepa_r.get("stage", "?")
    verd       = verdict(sepa_score, stage, s.get("eps_growth"), s.get("est_rev"))
    all_verdicts.append((sym, s["name"], verd, sepa_score, stage, s))
    log(f"    Verdict: {verd}  SEPA: {sepa_score}/8  Stage: {stage}")

    # ── Build report lines ────────────────────────────────────────────────────
    R = []
    R += [
        f"# Stock Deep Dive: {sym} — {s['name']}",
        f"**Date:** {TODAY} | **Source:** Yahoo Finance via yfinance | **Verdict:** {verd}",
        "",
        f"> *Research/educational only. Not financial advice.*",
        "",
        "---",
        "",
        f"## One-Line Summary",
        f"{verd} at ${s['price']:.2f} — " + (fd.get("description","")[:120] + "…" if fd.get("description") else "See analysis below."),
        "",
        "---",
        "",
        "## 1. Company Snapshot",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Sector / Industry | Technology / {fd.get('industry','N/A')} |",
        f"| Market Cap | {fmt_b(s['mcap'])} |",
        f"| Price | ${s['price']:.2f} |",
        f"| 52W Range | ${s['low_52w']:.2f} – ${s['high_52w']:.2f} |" if s.get('low_52w') and s.get('high_52w') else "| 52W Range | N/A |",
        f"| Beta | {s['beta']:.2f} |" if s.get('beta') else "| Beta | N/A |",
        f"| 52Wk Change | {pct_s(s['wk52_chg'])} |",
        f"| Avg Daily Vol | {int(s['avg_vol']/1e6*100)/100:.2f}M |" if s.get('avg_vol') else "| Avg Daily Vol | N/A |",
        f"| Exchange | {s['exchange']} |",
        "",
    ]

    # Financial summary
    R += [
        "## 2. Financial Summary",
        "",
        "| Metric | FY-2 | FY-1 | FY0 (Latest) | Trend |",
        "|---|---|---|---|---|",
    ]
    rh = fd.get("rev_hist",[None,None,None])
    eh_list = fd.get("eps_hist",[None,None,None])
    while len(rh)<3: rh.append(None)
    while len(eh_list)<3: eh_list.append(None)
    rev_trend = arrow((rh[0]-rh[1])/abs(rh[1]) if rh[0] and rh[1] else None)
    eps_trend = arrow((eh_list[0]-eh_list[1])/abs(eh_list[1]) if eh_list[0] and eh_list[1] and eh_list[1]!=0 else None)
    R += [
        f"| Revenue | {fmt_b(rh[2])} | {fmt_b(rh[1])} | {fmt_b(rh[0])} | {rev_trend} |",
        f"| EPS | ${eh_list[2]:.2f} | ${eh_list[1]:.2f} | ${eh_list[0]:.2f} |" + f" {eps_trend} |" if all(v is not None for v in eh_list[:3]) else "| EPS | N/A | N/A | N/A | — |",
        f"| FCF | N/A | N/A | {fmt_b(fd.get('fcf'))} | — |",
        f"| Gross Margin | — | — | {pct_s(fd.get('gm'))} | — |",
        f"| Op Margin | — | — | {pct_s(fd.get('om'))} | — |",
        f"| Net Margin | — | — | {pct_s(fd.get('nm'))} | — |",
        f"| Debt/Equity | — | — | {fmt_de(fd.get('de'))} | — |",
        "",
    ]

    R += [
        "### Growth vs Prior Year",
        f"- **Revenue YoY:** {pct_s(s.get('rev_growth'))}",
        f"- **EPS YoY:** {pct_s(s.get('eps_growth'))}",
        f"- **Fwd P/E:** {mult(s.get('fwd_pe'))}",
        f"- **EV/EBITDA:** {mult(s.get('ev_ebitda'))}",
        f"- **P/S TTM:** {mult(s.get('ps_ttm'))}",
        "",
    ]

    # Estimates
    R += [
        "## 3. Estimates & Revisions",
        "",
        f"| Item | Value |",
        "|---|---|",
        f"| 30d Estimate Revision | {pct_s(s.get('est_rev'))} |",
        f"| Revision Direction | {arrow(s.get('est_rev'))} |",
        f"| Analyst Mean Target | ${fd.get('target_mean', 'N/A')} |",
        "",
    ]

    # Earnings history
    R += ["## 4. Earnings History (Last 4Q)", ""]
    if eh is not None and not eh.empty:
        R += ["| Quarter | EPS Est | EPS Actual | Surprise |","|---|---|---|---|"]
        for _, row in eh.tail(4).iterrows():
            est_val = num(row.get("epsEstimate"))
            act_val = num(row.get("epsActual"))
            surp    = num(row.get("surprisePercent"))
            est_s   = f"${est_val:.2f}" if est_val is not None else "N/A"
            act_s   = f"${act_val:.2f}" if act_val is not None else "N/A"
            surp_s  = f"{surp:+.1f}%" if surp is not None else "N/A"
            R.append(f"| {row.name if hasattr(row,'name') else ''} | {est_s} | {act_s} | {surp_s} |")
        R.append("")
    else:
        R += ["*No earnings history available.*", ""]

    # Earnings calendar
    if cal is not None:
        next_earn = cal.get("Earnings Date") if isinstance(cal, dict) else None
        if next_earn is not None:
            dates = next_earn if isinstance(next_earn, list) else [next_earn]
            R += [f"**Next Earnings:** {dates[0]}", ""]

    # SEPA
    R += [
        "## 5. SEPA Technical Scorecard",
        "",
        "| # | Condition | Status | Detail |",
        "|---|---|---|---|",
    ]
    cond_labels = [
        (1,"c1","Price > 150MA & 200MA"),
        (2,"c2","150MA > 200MA"),
        (3,"c3","200MA rising ≥ 1 month"),
        (4,"c4","50MA > 150MA & 200MA"),
        (5,"c5","Price > 50MA"),
        (6,"c6","Price ≥ 30% above 52W low"),
        (7,"c7","Price within 25% of 52W high"),
        (8,"c8","RS > QQQ (12M)"),
    ]
    for num_, key, label in cond_labels:
        val = sepa_r.get(key)
        icon = "✅" if val is True else ("❌" if val is False else "❓")
        detail = ""
        if key=="c6" and sepa_r.get("pct_above_low") is not None:
            detail = f"+{sepa_r['pct_above_low']*100:.0f}% above ${sepa_r.get('l52',0):.2f}"
        elif key=="c7" and sepa_r.get("pct_from_high") is not None:
            detail = f"-{sepa_r['pct_from_high']*100:.0f}% from ${sepa_r.get('h52',0):.2f}"
        elif key=="c8" and sepa_r.get("rs_vs_qqq") is not None:
            detail = f"RS vs QQQ: {sepa_r['rs_vs_qqq']*100:+.1f}%"
        R.append(f"| {num_} | {label} | {icon} | {detail} |")
    R += [
        "",
        f"**Stage:** {stage} | **SEPA Score:** {sepa_score}/8",
        "",
    ]

    # Relative strength
    R += ["## 6. Relative Strength vs QQQ", "", "| Period | Stock | QQQ | Relative |", "|---|---|---|---|"]
    if rs:
        for label, (sr, qr, rel) in rs.items():
            R.append(f"| {label} | {sr*100:+.1f}% | {qr*100:+.1f}% | {rel*100:+.1f}% |")
    else:
        R.append("| N/A | — | — | — |")
    R.append("")

    # Analyst sentiment
    R += ["## 7. Analyst Sentiment", ""]
    if recs is not None and not recs.empty:
        latest = recs.tail(1)
        cols_map = {"strongBuy":"Strong Buy","buy":"Buy","hold":"Hold","sell":"Sell","strongSell":"Strong Sell"}
        R += ["| Rating | Count |", "|---|---|"]
        for col, label in cols_map.items():
            if col in latest.columns:
                v = int(latest[col].iloc[0])
                if v > 0: R.append(f"| {label} | {v} |")

    tgt_price = fd.get("target_mean")
    if tgt_price and s.get("price"):
        upside = (tgt_price - s["price"]) / s["price"]
        R += ["", f"**Consensus Target:** ${tgt_price:.2f} ({pct_s(upside)} from current ${s['price']:.2f})", ""]

    if upgr is not None and not upgr.empty:
        R += ["### Recent Upgrades/Downgrades (90 days)", "", "| Date | Firm | Action | Rating |", "|---|---|---|---|"]
        try:
            cutoff = pd.Timestamp.now() - pd.Timedelta(days=90)
            idx = upgr.index
            if hasattr(idx, "tz") and idx.tz is not None:
                idx_naive = idx.tz_localize(None)
            else:
                idx_naive = idx
            recent = upgr[idx_naive >= cutoff]
        except Exception:
            recent = upgr.tail(10)
        for dt, row in recent.iterrows():
            R.append(f"| {str(dt)[:10]} | {row.get('Firm','')} | {row.get('Action','')} | {row.get('To Grade','')} |")
        R.append("")

    # Risk flags
    R += ["## 8. Risk Flags", ""]
    short_pct = fd.get("short_pct")
    if short_pct:
        icon = "⚠️" if short_pct > 0.10 else "✅"
        R.append(f"- {icon} **Short Interest:** {short_pct*100:.1f}% of float ({'elevated — >10%' if short_pct>0.10 else 'normal — <10%'})")
    de_val = fd.get("de")
    if de_val is not None:
        icon = "⚠️" if de_val > 2 else "✅"
        R.append(f"- {icon} **Debt/Equity:** {de_val:.2f}x ({'high' if de_val>2 else 'manageable'})")

    # insider
    if insider is not None and not insider.empty:
        buys = sells = 0
        for _, row in insider.iterrows():
            txt = str(row.get("Transaction","")).lower()
            if "buy" in txt or "purchase" in txt: buys += 1
            elif "sale" in txt or "sell" in txt: sells += 1
        if buys > 0 or sells > 0:
            icon = "✅" if buys >= sells else "⚠️"
            R.append(f"- {icon} **Insider Activity (recent):** {buys} purchases / {sells} sales")

    # Upcoming earnings
    if cal is not None:
        earn_date = cal.get("Earnings Date") if isinstance(cal, dict) else None
        if earn_date:
            dates = earn_date if isinstance(earn_date, list) else [earn_date]
            try:
                dt = pd.to_datetime(str(dates[0])).date()
                days_away = (dt - datetime.date.today()).days
                if 0 <= days_away <= 30:
                    R.append(f"- ⚠️ **Earnings in {days_away} days** ({dt}) — elevated volatility risk")
                else:
                    R.append(f"- ✅ **Next Earnings:** {dt} ({days_away} days away)")
            except: pass

    R += [""]

    # Verdict
    R += [
        "---",
        "",
        f"## Verdict: {verd}",
        "",
    ]
    # Build rationale
    rationale_parts = []
    if s.get("rev_growth") and s["rev_growth"] > 0.15:
        rationale_parts.append(f"revenue growing {pct_s(s['rev_growth'])} YoY")
    if s.get("eps_growth") and s["eps_growth"] > 0.15:
        rationale_parts.append(f"EPS expanding {pct_s(s['eps_growth'])} YoY")
    if sepa_score >= 6:
        rationale_parts.append(f"strong SEPA setup ({sepa_score}/8)")
    elif sepa_score >= 4:
        rationale_parts.append(f"moderate technical setup (SEPA {sepa_score}/8)")
    else:
        rationale_parts.append(f"weak technicals (SEPA {sepa_score}/8)")
    if s.get("est_rev") and s["est_rev"] > 0:
        rationale_parts.append("analyst estimates revising up")
    if fd.get("description"):
        ai_mention = any(kw in fd["description"].lower() for kw in ["ai","artificial intelligence","machine learning","gpu","language model","inference"])
        if ai_mention:
            rationale_parts.append("core AI business exposure")

    R += [
        f"**Rationale:** {'; '.join(rationale_parts).capitalize() if rationale_parts else 'Mixed signals — see full analysis.'}.",
        "",
        "*Not financial advice. Do your own due diligence.*",
    ]

    deep_reports[sym] = "\n".join(R)

    # Save individual stock report
    stock_path = os.path.join(REPORT_DIR, f"stock-{sym}-{TODAY}.md")
    with open(stock_path, "w") as f:
        f.write(deep_reports[sym])
    log(f"    Saved → {stock_path}")

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 5: SECTOR ANALYSIS REPORT
# ═══════════════════════════════════════════════════════════════════════════════
log("\n" + "="*70)
log("PHASE 5 — Writing Sector Analysis Report")
log("="*70)

# XLK vs QQQ
try:
    bench = yf.download(["XLK","QQQ"], period="1y", auto_adjust=True, progress=False)["Close"]
    def period_ret(df, col, period):
        d = yf.download(col, period=period, auto_adjust=True, progress=False)["Close"]
        if d.empty: return None
        return (float(d.iloc[-1])/float(d.iloc[0]))-1
    xlk_ytd = period_ret(bench,"XLK","ytd")
    qqq_ytd = period_ret(bench,"QQQ","ytd")
    xlk_3m  = period_ret(bench,"XLK","3mo")
    qqq_3m  = period_ret(bench,"QQQ","3mo")
    xlk_6m  = period_ret(bench,"XLK","6mo")
    qqq_6m  = period_ret(bench,"QQQ","6mo")
    xlk_1y  = period_ret(bench,"XLK","1y")
    qqq_1y  = period_ret(bench,"QQQ","1y")
except: xlk_ytd=xlk_3m=xlk_6m=xlk_1y=qqq_ytd=qqq_3m=qqq_6m=qqq_1y=None

S = []
S += [
    f"# Sector Analysis: NASDAQ Technology (AI Focus) — {TODAY}",
    "",
    "> **Disclaimer:** Research/educational only. Not financial advice. Data: Yahoo Finance via yfinance.",
    "",
    "---",
    "",
    "## Sector Overview",
    "",
    f"| Item | Value |",
    "|---|---|",
    f"| Stocks in NASDAQ Tech (after MCap≥$1B + Vol≥500K) | {len(stocks)} |",
    f"| AI-tagged stocks | {sum(1 for s in stocks if s['is_ai'])} |",
    f"| Stocks with full fundamentals | {len(candidate_pool)} |",
    f"| Data Date | {TODAY} |",
    f"| Source | Yahoo Finance via yfinance |",
    "",
    "---",
    "",
    "## XLK (Tech ETF) vs QQQ Benchmark",
    "",
    "| Period | XLK | QQQ | Relative |",
    "|---|---|---|---|",
]
for label, xv, qv in [("YTD",xlk_ytd,qqq_ytd),("3M",xlk_3m,qqq_3m),("6M",xlk_6m,qqq_6m),("12M",xlk_1y,qqq_1y)]:
    rel = (xv - qv) if (xv is not None and qv is not None) else None
    S.append(f"| {label} | {pct_s(xv,1)} | {pct_s(qv,1)} | {pct_s(rel,1)} |")

S += ["", "---", ""]

# AI sub-sector categories (for a software engineer)
AI_CATEGORIES = {
    "🧠 AI Chips & Hardware":   ["NVDA","AMD","INTC","AVGO","MRVL","QCOM","ARM","SMCI","TXN","NXPI","ON","MCHP","KLAC","AMAT","LRCX"],
    "☁️ AI Cloud & Hyperscalers": ["MSFT","GOOGL","AMZN","META","AAPL","ORCL"],
    "🔒 AI Cybersecurity":       ["CRWD","PANW","CYBR","RBRK","OKTA","FTNT","ZTNA"],
    "📊 AI Data & Analytics":    ["PLTR","SNOW","MDB","DDOG","ESTC","ANSS","CDNS","SNPS"],
    "🤖 Pure-Play AI Software":  ["AI","SOUN","BBAI","PATH","UIPATH","NOW","CRM","ADBE","INTU"],
    "🌐 AI Networking":          ["ANET","CSCO","FFIV","JNPR"],
}

S += [
    "## AI Technology Sub-Sector Map",
    "",
    "*Groupings relevant for a software engineer exploring AI investment themes.*",
    "",
]
for cat, tickers_cat in AI_CATEGORIES.items():
    cat_stocks = [s for s in stocks if s["symbol"] in tickers_cat]
    if not cat_stocks: continue
    S.append(f"### {cat}")
    S.append("")
    S.append("| Ticker | Company | MCap | Price | Fwd P/E | 52Wk % |")
    S.append("|---|---|---:|---:|---:|---:|")
    for cs in sorted(cat_stocks, key=lambda x: x["mcap"] or 0, reverse=True):
        S.append(f"| {cs['symbol']} | {cs['name']} | {fmt_b(cs['mcap'])} | ${cs['price']:.2f} | "
                 f"{mult(cs.get('fwd_pe'))} | {pct_s(cs.get('wk52_chg'))} |")
    S.append("")

S += ["---", ""]

# Top 20 by growth score
S += [
    "## Top 20 NASDAQ Tech Stocks by Growth Rank",
    "",
    "| Rank | Ticker | Company | Rev Growth | EPS Growth | Est Rev | Fwd P/E | EV/EBITDA | P/S | Score |",
    "|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
]
for rank, s in enumerate(candidate_pool[:20], 1):
    S.append(
        f"| {rank} | **{s['symbol']}** | {s['name'][:28]} | {pct_s(s.get('rev_growth'))} "
        f"| {pct_s(s.get('eps_growth'))} | {arrow(s.get('est_rev'))} "
        f"| {mult(s.get('fwd_pe'))} "
        f"| {mult(s.get('ev_ebitda'))} "
        f"| {mult(s.get('ps_ttm'))} "
        f"| {s['composite']:.0f} |"
    )

S += ["", "---", ""]

# SEPA table
S += [
    "## SEPA Technical Screen (Top 20 by Composite Score)",
    "",
    "| Ticker | Price | SEPA Score | Stage | MA Aligned | 200MA ↑ | RS>QQQ | % from 52W High |",
    "|---|---:|---:|---:|---:|---:|---:|---:|",
]
for s in sepa_pool:
    r = s.get("sepa") or {}
    ma_ok = "✅" if (r.get("c4") and r.get("c1")) else "❌"
    ma200_ok = "✅" if r.get("c3") else "❌"
    rs_ok = "✅" if r.get("c8") else ("❓" if r.get("c8") is None else "❌")
    frm_high = f"-{r['pct_from_high']*100:.0f}%" if r.get("pct_from_high") is not None else "N/A"
    S.append(
        f"| {s['symbol']} | ${s['price']:.2f} | {r.get('score','?')}/8 | {r.get('stage','?')} "
        f"| {ma_ok} | {ma200_ok} | {rs_ok} | {frm_high} |"
    )

S += ["", "---", ""]

# Sector leaders shortlist
S += [
    "## Sector Leaders Shortlist — Top AI Picks",
    "",
    "*Deep-dived stocks with summary verdicts.*",
    "",
]
for sym, name, verd, sepa_score, stage, s in all_verdicts:
    fd = fund_data.get(sym, {})
    tgt = fd.get("target_mean")
    upside = ((tgt - s["price"]) / s["price"]) if (tgt and s.get("price")) else None
    S += [
        f"### {verd} {sym} — {name}",
        "",
        f"| Metric | Value |",
        "|---|---|",
        f"| Industry | {fd.get('industry','N/A')} |",
        f"| Market Cap | {fmt_b(s['mcap'])} |",
        f"| Revenue Growth (YoY) | {pct_s(s.get('rev_growth'))} |",
        f"| EPS Growth (YoY) | {pct_s(s.get('eps_growth'))} |",
        f"| Fwd P/E | {mult(s.get('fwd_pe'))} |",
        f"| EV/EBITDA | {mult(s.get('ev_ebitda'))} |",
        f"| SEPA Score | {sepa_score}/8 |",
        f"| Stage | {stage} |",
        f"| Analyst Target | ${tgt:.2f} ({pct_s(upside)} upside) |" if tgt and upside is not None else "| Analyst Target | N/A |",
        f"| 52Wk Return | {pct_s(s.get('wk52_chg'))} |",
        "",
        f"**Verdict Rationale:** " + (fd.get("description","")[:200] + "…" if fd.get("description") else "See individual report."),
        "",
        f"📄 [Full Report](stock-{sym}-{TODAY}.md)",
        "",
    ]

# Macro context
S += [
    "---",
    "",
    "## AI Macro Context (Knowledge-Based)",
    "",
    "### 🚀 Tailwinds",
    "- **AI infrastructure buildout:** Hyperscalers (MSFT, GOOGL, AMZN, META) still spending aggressively on GPU clusters and data centers",
    "- **Inference scaling:** Model deployment at edge and enterprise is driving new silicon demand (NVDA, AMD, MRVL, ARM)",
    "- **Enterprise software transformation:** LLM integration into dev tools, security, analytics is reshaping SaaS competitive moats",
    "- **Sovereign AI:** Governments globally building domestic AI capacity → new hardware + software demand",
    "- **Agent workflows:** AI agent adoption creating new markets for orchestration, observability (DDOG, SNOW), and security (CRWD)",
    "",
    "### ⚠️ Headwinds",
    "- **Valuation compression risk:** High P/E multiples on AI names sensitive to rate outlook and growth deceleration",
    "- **China export controls:** NVDA/AMD restricted from selling advanced chips to China — TAM impact ongoing",
    "- **Open-source commoditization:** LLaMA, Mistral, DeepSeek reducing moats for some AI software vendors",
    "- **Competition intensification:** Every hyperscaler building custom silicon (TPU, Trainium, Inferentia) → commoditizes GPU spend over time",
    "- **Geopolitical supply chain:** TSMC concentration risk for advanced node semiconductors",
    "",
    "### 💡 For Software Engineers — What to Watch",
    "- **NVDA:** Leading AI chip position — key to watch is inference demand vs training; new Blackwell architecture cycle",
    "- **MSFT:** Azure AI growth rate (30%+?) and OpenAI monetization — developer platform with GitHub Copilot moat",
    "- **PLTR:** AI software with government + enterprise contracts — unique data flywheel but expensive valuation",
    "- **CRWD:** AI-native security platform — Falcon AI is differentiated; check customer growth and ARR expansion",
    "- **DDOG:** AI observability — benefits from LLMOps explosion; watch AI SKU revenue mix",
    "- **AMD:** NVDA alternative for AI training/inference — MI300 ramp critical to market share gains",
]

S += ["", "---", "", f"*Report generated: {TODAY} · yfinance · Research only · Not financial advice.*"]

sector_path = os.path.join(REPORT_DIR, f"sector-Technology-AI-{TODAY}.md")
with open(sector_path, "w") as f:
    f.write("\n".join(S))
log(f"  Saved → {sector_path}")

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 6: PIPELINE SUMMARY REPORT
# ═══════════════════════════════════════════════════════════════════════════════
log("\n" + "="*70)
log("PHASE 6 — Pipeline Summary Report")
log("="*70)

buy_list   = [(sym,name,v,sepa,st,s) for sym,name,v,sepa,st,s in all_verdicts if "BUY"   in v]
watch_list = [(sym,name,v,sepa,st,s) for sym,name,v,sepa,st,s in all_verdicts if "WATCH" in v]
pass_list  = [(sym,name,v,sepa,st,s) for sym,name,v,sepa,st,s in all_verdicts if "PASS"  in v]

P = []
P += [
    f"# Research Pipeline: NASDAQ Technology — AI Focus",
    f"**Mode:** Sector Focus | **Date:** {TODAY} | **Source:** Yahoo Finance via yfinance",
    "",
    "> *Research/educational output only. Not financial advice.*",
    "",
    "---",
    "",
    "## Parameters",
    "",
    "| Setting | Value |",
    "|---|---|",
    f"| Mode | Sector Focus (Technology → AI) |",
    f"| Audience | Software Engineer — AI Interest |",
    f"| Sector | NASDAQ Technology |",
    f"| Exchanges | NMS · NGM · NCM |",
    f"| Min Market Cap | $1B |",
    f"| Min Avg Volume | 500K |",
    f"| Stocks Deep-Dived | {len(dive_candidates)} |",
    f"| Data Date | {TODAY} |",
    "",
    "---",
    "",
    "## Research Funnel",
    "",
    "| Phase | Input | Output | Filtered |",
    "|---|---|---|---|",
    f"| 1. Sector Scan | All NASDAQ | {len(stocks)} tech stocks (MCap≥$1B) | {len(raw)-len(stocks)} micro/no-data |",
    f"| 2. Growth Ranking | {len(candidate_pool)} stocks | Top 20 by composite score | — |",
    f"| 3. SEPA Screen | Top 20 | {sum(1 for s in sepa_pool if (s.get('sepa') or {}).get('score',0)>=4)} pass SEPA≥4 | {sum(1 for s in sepa_pool if (s.get('sepa') or {}).get('score',0)<4)} below threshold |",
    f"| 4. Deep Dive | {len(dive_candidates)} stocks | {len(buy_list)} BUY · {len(watch_list)} WATCH · {len(pass_list)} PASS | — |",
    "",
    "---",
    "",
    "## Verdicts Summary",
    "",
    "| Ticker | Company | Verdict | SEPA | Stage | Rev Growth | EPS Growth | Fwd P/E | Analyst Target |",
    "|---|---|---|---|---|---|---|---|---|",
]
for sym, name, v, sepa_n, stage, s in all_verdicts:
    fd = fund_data.get(sym, {})
    tgt = fd.get("target_mean")
    upside = ((tgt - s["price"]) / s["price"]) if (tgt and s.get("price")) else None
    tgt_str = f"${tgt:.0f} ({pct_s(upside)})" if tgt and upside is not None else "N/A"
    P.append(
        f"| **{sym}** | {name[:22]} | {v} | {sepa_n}/8 | {stage} "
        f"| {pct_s(s.get('rev_growth'))} | {pct_s(s.get('eps_growth'))} "
        f"| {mult(s.get('fwd_pe'))} | {tgt_str} |"
    )

P += ["", "---", "", "## Top 3 Actionable Ideas", ""]

# Sort by: BUY first, then WATCH, then by composite
ranked = sorted(all_verdicts, key=lambda x: (0 if "BUY" in x[2] else (1 if "WATCH" in x[2] else 2), -x[5]["composite"]))
for rank, (sym, name, v, sepa_n, stage, s) in enumerate(ranked[:3], 1):
    fd = fund_data.get(sym, {})
    tgt = fd.get("target_mean")
    upside = ((tgt - s["price"]) / s["price"]) if (tgt and s.get("price")) else None
    P += [
        f"### {rank}. {sym} — {name}",
        "",
        f"**Verdict:** {v} | **SEPA:** {sepa_n}/8 | **Stage:** {stage} | "
        f"**Fwd P/E:** {mult(s.get('fwd_pe'))} | "
        f"**Fair Value Target:** {'${:.0f} ({})'.format(tgt, pct_s(upside)) if tgt and upside else 'N/A'}",
        "",
    ]
    # Thesis
    desc = fd.get("description","")
    if desc:
        P.append(f"*{desc[:250]}…*")
    P += [
        "",
        f"- 📊 Revenue Growth: {pct_s(s.get('rev_growth'))} YoY | EPS Growth: {pct_s(s.get('eps_growth'))} YoY",
        f"- 🔧 **AI Angle:** {fund_data[sym].get('industry','Technology')} — core infrastructure/software in the AI stack",
        f"- 📄 [Full Stock Report](stock-{sym}-{TODAY}.md)",
        "",
    ]

# Watch list
if watch_list:
    P += ["## Watch List", "", "| Ticker | Company | Why Watch | What Would Change It |", "|---|---|---|---|"]
    for sym, name, v, sepa_n, stage, s in watch_list:
        why = f"SEPA {sepa_n}/8, Stage {stage}" + (f", Rev +{s['rev_growth']*100:.0f}%" if s.get("rev_growth") else "")
        change = "SEPA breakout to Stage 2 + pattern formation" if str(stage)!="2" else "Valid base breakout on volume"
        P.append(f"| {sym} | {name[:20]} | {why} | {change} |")
    P.append("")

# All reports
P += [
    "---",
    "",
    "## All Reports Generated",
    "",
    "| Report Type | File |",
    "|---|---|",
    f"| Sector Analysis | `reports/sector-Technology-AI-{TODAY}.md` |",
]
for sym in [x[0] for x in all_verdicts]:
    P.append(f"| Stock Deep Dive: {sym} | `reports/stock-{sym}-{TODAY}.md` |")
P += ["", "---", "", "## AI Investment Themes — For a Software Engineer", ""]
P += [
    "As someone working in software/AI, here are the clearest mental models for each stock category:",
    "",
    "| Theme | Key Tickers | What to Watch | Your Edge as an Engineer |",
    "|---|---|---|---|",
    "| AI Chips (training) | NVDA, AMD | H100/H200/GB200 demand, MI300 ramp | You understand why CUDA moat matters |",
    "| AI Chips (inference/edge) | QCOM, MRVL, ARM | ASP trends, power efficiency | Know where inference actually runs |",
    "| AI Cloud Platforms | MSFT, GOOGL, AMZN | Azure/GCP/AWS AI revenue growth % | You use these APIs — track adoption rate |",
    "| AI Dev Tools & MLOps | SNOW, DDOG, MDB | AI workload % of revenue | Know the data pipeline stack intimately |",
    "| AI Security | CRWD, PANW | AI-augmented detection adoption | Understand threat surface expansion |",
    "| AI Software (pure-play) | PLTR, AI, NOW | ARR growth, customer expansion | Can evaluate product depth vs hype |",
    "",
    "---",
    "",
    f"*Pipeline generated: {TODAY} · Research/educational only · Not financial advice.*",
]

pipeline_path = os.path.join(REPORT_DIR, f"pipeline-technology-ai-{TODAY}.md")
with open(pipeline_path, "w") as f:
    f.write("\n".join(P))
log(f"  Saved → {pipeline_path}")

# ── Final Console Summary ─────────────────────────────────────────────────────
print("\n" + "="*70)
print("✅  PIPELINE COMPLETE")
print("="*70)
print(f"\n{'Symbol':<8} {'Verdict':<16} {'SEPA':>6} {'Stage':>6} {'RevGrw':>8} {'EpsGrw':>8} {'FwdPE':>7}")
print("-"*65)
for sym, name, v, sepa_n, stage, s in all_verdicts:
    print(f"{sym:<8} {v:<16} {sepa_n:>5}/8 {str(stage):>6} {pct_s(s.get('rev_growth')):>8} {pct_s(s.get('eps_growth')):>8} {mult(s.get('fwd_pe')):>7}")

print(f"\n{'='*70}")
print(f"Reports saved to: {REPORT_DIR}/")
print(f"  - pipeline-technology-ai-{TODAY}.md")
print(f"  - sector-Technology-AI-{TODAY}.md")
for sym in [x[0] for x in all_verdicts]:
    print(f"  - stock-{sym}-{TODAY}.md")
