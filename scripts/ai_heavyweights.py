"""
AI Heavyweights Deep Dive — Cross-Sector
Covers: GOOGL, META, AMZN, TSLA, MU, MSFT + notes on private cos
"""

import yfinance as yf
import pandas as pd
import numpy as np
import time, datetime, os, math, warnings
warnings.filterwarnings("ignore")

TODAY      = datetime.date.today().strftime("%Y-%m-%d")
REPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "reports")
os.makedirs(REPORT_DIR, exist_ok=True)

TICKERS = ["GOOGL", "META", "AMZN", "TSLA", "MU", "MSFT"]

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
    try:    return float(v)
    except: return None

def mult(v, suffix="x", dec=1):
    if v is None or (isinstance(v, float) and math.isnan(v)): return "N/A"
    return f"{v:.{dec}f}{suffix}"

def safe_row(df, *keys):
    for k in keys:
        if k in df.index: return df.loc[k]
    return None

def arrow(v):
    if v is None: return "→"
    if v > 0.02:  return "↑"
    if v < -0.02: return "↓"
    return "→"

# ── SEPA check ───────────────────────────────────────────────────────────────
def sepa_check(sym):
    try:
        hist = yf.Ticker(sym).history(period="1y", auto_adjust=True)
        if hist.empty or len(hist) < 50: return {}
        close = hist["Close"].dropna()
        p    = float(close.iloc[-1])
        ma50 = float(close.rolling(50).mean().iloc[-1])
        ma150= float(close.rolling(150).mean().iloc[-1]) if len(close)>=150 else None
        ma200= float(close.rolling(200).mean().iloc[-1]) if len(close)>=200 else None
        ma200_1m = float(close.rolling(200).mean().iloc[-22]) if len(close)>=222 else None
        h52 = float(close.max()); l52 = float(close.min())

        c1 = (p > ma150 and p > ma200) if ma150 and ma200 else False
        c2 = (ma150 > ma200) if ma150 and ma200 else False
        c3 = (ma200 > ma200_1m) if ma200 and ma200_1m else False
        c4 = (ma50 > ma150 and ma50 > ma200) if ma150 and ma200 else False
        c5 = p > ma50
        c6 = (p - l52) / l52 >= 0.30 if l52 else False
        c7 = (h52 - p) / h52 <= 0.25 if h52 else False

        try:
            qqq = yf.download("QQQ", period="1y", auto_adjust=True, progress=False)["Close"]
            rs = (close.iloc[-1]/close.iloc[0]-1) - (float(qqq.iloc[-1])/float(qqq.iloc[0])-1)
            c8 = rs > 0
        except:
            rs = None; c8 = None

        conds = [c1,c2,c3,c4,c5,c6,c7,c8]
        score = sum(1 for c in conds if c is True)
        if c4 and c1 and c5: stage = 2
        elif ma200 and ma200 > p: stage = 4
        elif c2 and not c4: stage = 1
        else: stage = 3

        return {"score":score,"stage":stage,"c1":c1,"c2":c2,"c3":c3,"c4":c4,
                "c5":c5,"c6":c6,"c7":c7,"c8":c8,"ma50":ma50,"ma150":ma150,
                "ma200":ma200,"h52":h52,"l52":l52,"price":p,
                "pct_above_low":(p-l52)/l52 if l52 else None,
                "pct_from_high":(h52-p)/h52 if h52 else None,
                "rs_vs_qqq":rs}
    except: return {}

# ── RS periods ───────────────────────────────────────────────────────────────
def rs_periods(sym):
    results = {}
    for period, label in [("3mo","3M"),("6mo","6M"),("1y","12M")]:
        try:
            sh = yf.Ticker(sym).history(period=period, auto_adjust=True)["Close"]
            qh = yf.download("QQQ", period=period, auto_adjust=True, progress=False)["Close"]
            if sh.empty or qh.empty: continue
            sr = float(sh.iloc[-1])/float(sh.iloc[0])-1
            qr = float(qh.iloc[-1])/float(qh.iloc[0])-1
            results[label] = (sr, qr, sr-qr)
        except: pass
    return results

# ── Verdict ──────────────────────────────────────────────────────────────────
def verdict(sepa_score, stage, eps_growth, est_rev):
    if sepa_score is None: sepa_score = 0
    eps_ok = eps_growth is not None and eps_growth >= 0.20
    est_up = est_rev is not None and est_rev > 0
    stage2 = str(stage) == "2"
    if sepa_score >= 6 and stage2 and eps_ok and est_up: return "🟢 BUY"
    if sepa_score >= 4 or (stage2 and eps_ok): return "🟡 WATCH"
    if sepa_score < 4 or (not eps_ok and not stage2): return "🔴 PASS"
    return "⚪ NEUTRAL"

# ═══════════════════════════════════════════════════════════════════════════════
all_verdicts = []

for sym in TICKERS:
    print(f"\n{'='*60}")
    print(f"  Deep Diving: {sym}")
    print(f"{'='*60}")

    t = yf.Ticker(sym)
    info = t.info
    time.sleep(0.5)

    # ── Snapshot ──────────────────────────────────────────────────────────────
    name     = info.get("longName") or info.get("shortName") or sym
    sector   = info.get("sector","N/A")
    industry = info.get("industry","N/A")
    mcap     = num(info.get("marketCap"))
    price    = num(info.get("currentPrice")) or num(info.get("regularMarketPrice"))
    h52      = num(info.get("fiftyTwoWeekHigh"))
    l52      = num(info.get("fiftyTwoWeekLow"))
    beta     = num(info.get("beta"))
    fwd_pe   = num(info.get("forwardPE"))
    ev_eb    = num(info.get("enterpriseToEbitda"))
    ps_ttm   = num(info.get("priceToSalesTrailing12Months"))
    avg_vol  = num(info.get("averageVolume"))
    short_pct = num(info.get("shortPercentOfFloat"))
    tgt_mean = num(info.get("targetMeanPrice"))
    desc     = (info.get("longBusinessSummary") or "")[:400]

    # ── Financials ────────────────────────────────────────────────────────────
    inc = t.income_stmt
    cf  = t.cashflow
    bs  = t.balance_sheet

    rev_row = safe_row(inc, "Total Revenue")
    eps_row = safe_row(inc, "Diluted EPS", "Basic EPS")
    gp_row  = safe_row(inc, "Gross Profit")
    op_row  = safe_row(inc, "Operating Income", "Ebit")
    ni_row  = safe_row(inc, "Net Income")
    ocf_row = safe_row(cf, "Operating Cash Flow", "Cash Flow From Continuing Operating Activities")
    cap_row = safe_row(cf, "Capital Expenditure")

    def yoy(row):
        if row is None or len(row) < 2: return None
        a, b = num(row.iloc[0]), num(row.iloc[1])
        if a is not None and b and b != 0: return (a-b)/abs(b)
        return None

    rev_growth = yoy(rev_row)
    eps_growth = yoy(eps_row)

    rev_hist = [num(rev_row.iloc[i]) if rev_row is not None and i < len(rev_row) else None for i in range(3)]
    eps_hist = [num(eps_row.iloc[i]) if eps_row is not None and i < len(eps_row) else None for i in range(3)]

    gm = om = nm = fcf = de = None
    if gp_row is not None and rev_row is not None:
        g,r = num(gp_row.iloc[0]), num(rev_row.iloc[0])
        if g and r: gm = g/r
    if op_row is not None and rev_row is not None:
        o,r = num(op_row.iloc[0]), num(rev_row.iloc[0])
        if o is not None and r: om = o/r
    if ni_row is not None and rev_row is not None:
        n,r = num(ni_row.iloc[0]), num(rev_row.iloc[0])
        if n is not None and r: nm = n/r
    if ocf_row is not None and cap_row is not None:
        o,c = num(ocf_row.iloc[0]), num(cap_row.iloc[0])
        if o and c: fcf = o+c
    eq_row = safe_row(bs, "Stockholders Equity", "Common Stock Equity")
    td = num(info.get("totalDebt"))
    if eq_row is not None and td:
        e = num(eq_row.iloc[0])
        if e and e > 0: de = td/e

    # Estimate revisions
    est_rev = None
    try:
        ee = t.earnings_estimate
        if ee is not None and not ee.empty and "0y" in ee.index:
            row = ee.loc["0y"]
            curr = num(row.get("avg")); d30 = num(row.get("-30d")) if "-30d" in row.index else None
            if curr and d30 and d30 != 0: est_rev = (curr-d30)/abs(d30)
    except: pass

    # ── SEPA ──────────────────────────────────────────────────────────────────
    time.sleep(0.5)
    sepa = sepa_check(sym)
    sepa_score = sepa.get("score", 0)
    stage = sepa.get("stage", "?")
    verd = verdict(sepa_score, stage, eps_growth, est_rev)
    print(f"  Verdict: {verd}  SEPA: {sepa_score}/8  Stage: {stage}")
    print(f"  Rev: {pct_s(rev_growth)}  EPS: {pct_s(eps_growth)}  FwdPE: {mult(fwd_pe)}")

    # ── RS ────────────────────────────────────────────────────────────────────
    rs = rs_periods(sym)

    # ── Earnings ──────────────────────────────────────────────────────────────
    eh = None; cal = None
    try: eh = t.earnings_history; cal = t.calendar
    except: pass

    # ── Sentiment ─────────────────────────────────────────────────────────────
    recs = upgr = insider = None
    try:
        recs = t.recommendations
        upgr = t.upgrades_downgrades
        insider = t.insider_transactions
    except: pass

    all_verdicts.append((sym, name, verd, sepa_score, stage, {
        "rev_growth":rev_growth, "eps_growth":eps_growth, "fwd_pe":fwd_pe,
        "mcap":mcap, "price":price, "sector":sector, "industry":industry,
        "tgt_mean":tgt_mean,
    }))

    # AI relevance for each company
    AI_ANGLE = {
        "GOOGL": "Gemini (LLM), TPU custom silicon, DeepMind research, Google Cloud AI, Waymo autonomous driving",
        "META":  "LLaMA open-source LLMs, PyTorch framework, Reality Labs, massive GPU fleet for training",
        "AMZN":  "AWS Bedrock (AI platform), Trainium/Inferentia custom chips, Alexa AI, $4B Anthropic investment",
        "TSLA":  "FSD (Full Self-Driving), Dojo supercomputer, Optimus humanoid robot, AI-first hardware company",
        "MU":    "HBM3E memory for AI GPUs — every NVIDIA/AMD AI chip needs Micron HBM. Critical supply chain position",
        "MSFT":  "Azure OpenAI, GitHub Copilot, $13B OpenAI investment, Copilot across Office/Windows/Dynamics",
    }

    # ── Build Report ──────────────────────────────────────────────────────────
    R = []
    R += [
        f"# Stock Deep Dive: {sym} — {name}",
        f"**Date:** {TODAY} | **Source:** Yahoo Finance via yfinance | **Verdict:** {verd}",
        "",
        "> *Research/educational only. Not financial advice.*",
        "",
        "---",
        "",
        f"## One-Line Summary",
        f"{verd} at ${price:.2f} — {desc[:150]}…" if desc and price else f"{verd} — See analysis below.",
        "",
        f"### 🤖 AI Relevance",
        f"**{AI_ANGLE.get(sym, 'General AI exposure')}**",
        "",
        "---",
        "",
        "## 1. Company Snapshot",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Sector / Industry | {sector} / {industry} |",
        f"| **Yahoo Sector** | **{sector}** *(not classified as Technology!)* |" if sector != "Technology" else "",
        f"| Market Cap | {fmt_b(mcap)} |",
        f"| Price | ${price:.2f} |" if price else "| Price | N/A |",
        f"| 52W Range | ${l52:.2f} – ${h52:.2f} |" if l52 and h52 else "| 52W Range | N/A |",
        f"| Beta | {beta:.2f} |" if beta else "| Beta | N/A |",
        f"| Fwd P/E | {mult(fwd_pe)} |",
        f"| EV/EBITDA | {mult(ev_eb)} |",
        f"| P/S TTM | {mult(ps_ttm)} |",
        f"| Avg Daily Vol | {avg_vol/1e6:.2f}M |" if avg_vol else "| Avg Daily Vol | N/A |",
        "",
    ]

    # Financials
    R += [
        "## 2. Financial Summary",
        "",
        "| Metric | FY-2 | FY-1 | FY0 (Latest) | Trend |",
        "|---|---|---|---|---|",
        f"| Revenue | {fmt_b(rev_hist[2])} | {fmt_b(rev_hist[1])} | {fmt_b(rev_hist[0])} | {arrow(rev_growth)} |",
    ]
    if all(v is not None for v in eps_hist[:3]):
        R.append(f"| EPS | ${eps_hist[2]:.2f} | ${eps_hist[1]:.2f} | ${eps_hist[0]:.2f} | {arrow(eps_growth)} |")
    else:
        R.append("| EPS | N/A | N/A | N/A | — |")
    R += [
        f"| FCF | — | — | {fmt_b(fcf)} | — |",
        f"| Gross Margin | — | — | {pct_s(gm)} | — |",
        f"| Op Margin | — | — | {pct_s(om)} | — |",
        f"| Net Margin | — | — | {pct_s(nm)} | — |",
        f"| Debt/Equity | — | — | {f'{de:.2f}' if de else 'N/A'} | — |",
        "",
        "### Growth vs Prior Year",
        f"- **Revenue YoY:** {pct_s(rev_growth)}",
        f"- **EPS YoY:** {pct_s(eps_growth)}",
        "",
    ]

    # Estimates
    R += [
        "## 3. Estimates & Revisions",
        "",
        f"| 30d Estimate Revision | {pct_s(est_rev)} ({arrow(est_rev)}) |",
        "|---|---|",
        f"| Analyst Mean Target | ${tgt_mean:.2f} |" if tgt_mean else "| Analyst Mean Target | N/A |",
    ]
    if tgt_mean and price:
        upside = (tgt_mean-price)/price
        R.append(f"| Upside to Target | {pct_s(upside)} |")
    R.append("")

    # Earnings
    R += ["## 4. Earnings History (Last 4Q)", ""]
    if eh is not None and not eh.empty:
        R += ["| Quarter | EPS Est | EPS Actual | Surprise |","|---|---|---|---|"]
        for _, row in eh.tail(4).iterrows():
            est_v = num(row.get("epsEstimate")); act_v = num(row.get("epsActual"))
            surp = num(row.get("surprisePercent"))
            R.append(f"| {row.name if hasattr(row,'name') else ''} | "
                     f"{'${:.2f}'.format(est_v) if est_v is not None else 'N/A'} | "
                     f"{'${:.2f}'.format(act_v) if act_v is not None else 'N/A'} | "
                     f"{'{:+.1f}%'.format(surp) if surp is not None else 'N/A'} |")
        R.append("")
    else:
        R += ["*No earnings history available.*", ""]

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
    for n_, key, label in cond_labels:
        val = sepa.get(key)
        icon = "✅" if val is True else ("❌" if val is False else "❓")
        detail = ""
        if key=="c6" and sepa.get("pct_above_low") is not None:
            detail = f"+{sepa['pct_above_low']*100:.0f}% above ${sepa.get('l52',0):.2f}"
        elif key=="c7" and sepa.get("pct_from_high") is not None:
            detail = f"-{sepa['pct_from_high']*100:.0f}% from ${sepa.get('h52',0):.2f}"
        elif key=="c8" and sepa.get("rs_vs_qqq") is not None:
            detail = f"RS vs QQQ: {sepa['rs_vs_qqq']*100:+.1f}%"
        R.append(f"| {n_} | {label} | {icon} | {detail} |")
    R += ["", f"**Stage:** {stage} | **SEPA Score:** {sepa_score}/8", ""]

    # RS
    R += ["## 6. Relative Strength vs QQQ","","| Period | Stock | QQQ | Relative |","|---|---|---|---|"]
    if rs:
        for label, (sr, qr, rel) in rs.items():
            R.append(f"| {label} | {sr*100:+.1f}% | {qr*100:+.1f}% | {rel*100:+.1f}% |")
    R.append("")

    # Analyst sentiment
    R += ["## 7. Analyst Sentiment", ""]
    if recs is not None and not recs.empty:
        latest = recs.tail(1)
        R += ["| Rating | Count |","|---|---|"]
        for col, label in [("strongBuy","Strong Buy"),("buy","Buy"),("hold","Hold"),("sell","Sell"),("strongSell","Strong Sell")]:
            if col in latest.columns:
                v = int(latest[col].iloc[0])
                if v > 0: R.append(f"| {label} | {v} |")
    R.append("")

    # Upgrades
    if upgr is not None and not upgr.empty:
        R += ["### Recent Upgrades/Downgrades","","| Date | Firm | Action | Rating |","|---|---|---|---|"]
        try:
            cutoff = pd.Timestamp.now() - pd.Timedelta(days=90)
            idx = upgr.index
            if hasattr(idx, "tz") and idx.tz is not None:
                idx_naive = idx.tz_localize(None)
            else:
                idx_naive = idx
            recent = upgr[idx_naive >= cutoff]
        except:
            recent = upgr.tail(10)
        for dt, row in recent.head(10).iterrows():
            R.append(f"| {str(dt)[:10]} | {row.get('Firm','')} | {row.get('Action','')} | {row.get('To Grade','')} |")
        R.append("")

    # Risk flags
    R += ["## 8. Risk Flags", ""]
    if short_pct:
        icon = "⚠️" if short_pct > 0.10 else "✅"
        R.append(f"- {icon} **Short Interest:** {short_pct*100:.1f}% of float")
    if de is not None:
        icon = "⚠️" if de > 2 else "✅"
        R.append(f"- {icon} **Debt/Equity:** {de:.2f}x")
    if insider is not None and not insider.empty:
        buys = sum(1 for _,r in insider.iterrows() if "buy" in str(r.get("Transaction","")).lower() or "purchase" in str(r.get("Transaction","")).lower())
        sells = sum(1 for _,r in insider.iterrows() if "sale" in str(r.get("Transaction","")).lower())
        if buys or sells:
            R.append(f"- {'✅' if buys>=sells else '⚠️'} **Insider Activity:** {buys} buys / {sells} sales")
    R.append("")

    # Verdict
    rationale = []
    if rev_growth and rev_growth > 0.10: rationale.append(f"revenue growing {pct_s(rev_growth)} YoY")
    if eps_growth and eps_growth > 0.10: rationale.append(f"EPS expanding {pct_s(eps_growth)} YoY")
    if sepa_score >= 6: rationale.append(f"strong SEPA setup ({sepa_score}/8, Stage {stage})")
    elif sepa_score >= 4: rationale.append(f"moderate technicals (SEPA {sepa_score}/8)")
    else: rationale.append(f"weak technicals (SEPA {sepa_score}/8, Stage {stage})")
    if any(kw in desc.lower() for kw in ["ai","artificial intelligence","machine learning","gpu","language model"]):
        rationale.append("core AI business exposure")

    R += [
        "---",
        "",
        f"## Verdict: {verd}",
        "",
        f"**Rationale:** {'; '.join(rationale).capitalize() if rationale else 'Mixed signals.'}.",
        "",
        f"### 🤖 AI Investment Thesis",
        f"{AI_ANGLE.get(sym, 'General AI exposure')}",
        "",
        "*Not financial advice. Do your own due diligence.*",
    ]

    # Filter empty lines from missing fields
    R = [line for line in R if line.strip() != "| **Yahoo Sector** | **** *(not classified as Technology!)* |"]

    stock_path = os.path.join(REPORT_DIR, f"stock-{sym}-{TODAY}.md")
    with open(stock_path, "w") as f:
        f.write("\n".join(R))
    print(f"  Saved → stock-{sym}-{TODAY}.md")
    time.sleep(1.0)

# ═══════════════════════════════════════════════════════════════════════════════
# COMBINED SUMMARY — append to pipeline report
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  Building combined addendum report")
print("="*60)

A = []
A += [
    f"# AI Heavyweights — Cross-Sector Deep Dive (Addendum)",
    f"**Date:** {TODAY} | **Source:** Yahoo Finance via yfinance",
    "",
    "> *Stocks from Communication Services, Consumer Cyclical, and Technology sectors.*  ",
    "> *Research/educational only. Not financial advice.*",
    "",
    "---",
    "",
    "## Why These Were Missing From the Tech Scan",
    "",
    "| Company | Ticker | Yahoo Sector | AI Play |",
    "|---|---|---|---|",
    "| Alphabet (Gemini) | GOOGL | Communication Services | Gemini LLM, TPU, DeepMind, GCP AI |",
    "| Meta (LLaMA) | META | Communication Services | LLaMA, PyTorch, massive GPU fleet |",
    "| Amazon (AWS) | AMZN | Consumer Cyclical | Bedrock, Trainium, Anthropic investor |",
    "| Tesla (FSD) | TSLA | Consumer Cyclical | FSD, Dojo, Optimus robot |",
    "| Micron (HBM) | MU | Technology | HBM3E memory for AI GPUs |",
    "| Microsoft (OpenAI) | MSFT | Technology | Azure OpenAI, Copilot, GitHub |",
    "",
    "### Private AI Companies (Cannot Trade)",
    "",
    "| Company | Product | Why Private | Indirect Exposure |",
    "|---|---|---|---|",
    "| **Anthropic** | Claude | Venture-backed, no IPO announced | GOOGL ($2B), AMZN ($4B) investors |",
    "| **OpenAI** | ChatGPT, GPT-5 | Partnership-funded, unusual cap structure | MSFT ($13B investor, Azure exclusive) |",
    "| **xAI** | Grok | Elon Musk venture | TSLA (shared talent/compute) |",
    "| **Cohere** | Enterprise LLMs | Venture-backed | — |",
    "| **Mistral** | Mistral Large | EU venture-backed | MSFT (investor) |",
    "",
    "---",
    "",
    "## Verdicts Summary",
    "",
    "| Ticker | Company | Sector | Verdict | SEPA | Stage | Rev Growth | EPS Growth | Fwd P/E | Analyst Target |",
    "|---|---|---|---|---|---|---|---|---|---|",
]

for sym, name, v, sepa_n, stage, d in all_verdicts:
    tgt = d.get("tgt_mean")
    p   = d.get("price")
    upside = ((tgt-p)/p) if tgt and p else None
    tgt_str = f"${tgt:.0f} ({pct_s(upside)})" if tgt and upside is not None else "N/A"
    A.append(
        f"| **{sym}** | {name[:22]} | {d['sector']} | {v} | {sepa_n}/8 | {stage} "
        f"| {pct_s(d.get('rev_growth'))} | {pct_s(d.get('eps_growth'))} "
        f"| {mult(d.get('fwd_pe'))} | {tgt_str} |"
    )

A += [
    "",
    "---",
    "",
    "## AI Supply Chain Map — Full Picture",
    "",
    "```",
    "                         AI VALUE CHAIN",
    "                         ═══════════════",
    "",
    "  TRAINING COMPUTE           INFERENCE            APPLICATIONS",
    "  ──────────────────    ─────────────────    ────────────────────",
    "  NVDA (GPU/CUDA)      NVDA (TensorRT)      MSFT (Copilot/Azure)",
    "  AMD (MI300X)         GOOGL (TPU)           GOOGL (Gemini/Search)",
    "  GOOGL (TPU v5)       AMZN (Inferentia)     META (LLaMA/Social)",
    "  AMZN (Trainium)      ARM (CPU design)      PLTR (AI analytics)",
    "                       QCOM (edge AI)        CRM (Einstein AI)",
    "",
    "  MEMORY (HBM)          NETWORKING            SECURITY",
    "  ──────────────────    ─────────────────    ────────────────────",
    "  MU (HBM3E)           AVGO (custom ASIC)    CRWD (Falcon AI)",
    "                       MRVL (DPU/switch)     PANW (AI security)",
    "                       ANET (datacenter)",
    "",
    "  CHIP EQUIPMENT        SOFTWARE/INFRA        PRIVATE (NO TICKER)",
    "  ──────────────────    ─────────────────    ────────────────────",
    "  LRCX (etch/dep)      SNOW (data cloud)     Anthropic (Claude)",
    "  KLAC (inspection)    DDOG (observability)   OpenAI (GPT)",
    "  AMAT (materials)     MDB (database)         xAI (Grok)",
    "```",
    "",
    "---",
    "",
    "## Reports Generated",
    "",
    "| Report | File |",
    "|---|---|",
]
for sym in TICKERS:
    A.append(f"| {sym} Deep Dive | `reports/stock-{sym}-{TODAY}.md` |")
A += [
    "",
    "---",
    "",
    f"*Addendum generated: {TODAY} · Research/educational only · Not financial advice.*",
]

addendum_path = os.path.join(REPORT_DIR, f"pipeline-ai-heavyweights-{TODAY}.md")
with open(addendum_path, "w") as f:
    f.write("\n".join(A))
print(f"  Saved → {addendum_path}")

# Final summary
print("\n" + "="*60)
print("  ✅ AI HEAVYWEIGHTS COMPLETE")
print("="*60)
print(f"\n{'Sym':<8} {'Sector':<25} {'Verdict':<16} {'SEPA':>5} {'RevGr':>8} {'EpsGr':>8} {'FwdPE':>7}")
print("-"*80)
for sym, name, v, sepa_n, stage, d in all_verdicts:
    print(f"{sym:<8} {d['sector']:<25} {v:<16} {sepa_n:>4}/8 {pct_s(d.get('rev_growth')):>8} {pct_s(d.get('eps_growth')):>8} {mult(d.get('fwd_pe')):>7}")
