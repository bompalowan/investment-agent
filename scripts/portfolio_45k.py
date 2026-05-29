"""
Entry Decision — $45K Portfolio Allocation
Top AI picks from sector analysis: NVDA, MU, GOOGL, AVGO, AMD, MRVL, AMZN
DCF + Relative valuation + Position sizing for $45,000 account
"""

import yfinance as yf
import numpy as np
import pandas as pd
import time, datetime, os, math, warnings
warnings.filterwarnings("ignore")

TODAY      = datetime.date.today().strftime("%Y-%m-%d")
REPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "reports")
os.makedirs(REPORT_DIR, exist_ok=True)

ACCOUNT    = 45_000
RISK_PCT   = 0.01      # 1% risk per trade → $450 max loss per position
MAX_POS_PCT = 0.15     # max 15% per position initially
STOP_PCT   = 0.08      # 8% stop loss (Minervini standard)

# Top picks from prior analysis — Stage 2, SEPA 7/8, AI-relevant
TICKERS = ["NVDA", "MU", "GOOGL", "AVGO", "AMD", "MRVL", "AMZN"]

# Peers for relative valuation
PEER_MAP = {
    "NVDA": ["AMD","AVGO","MRVL","INTC","QCOM"],
    "MU":   ["WDC","STX","NXPI","TXN","ON"],
    "GOOGL":["META","MSFT","AMZN","SNAP","PINS"],
    "AVGO": ["QCOM","MRVL","TXN","NXPI","ADI"],
    "AMD":  ["NVDA","INTC","MRVL","QCOM","ARM"],
    "MRVL": ["AVGO","QCOM","AMD","NXPI","ADI"],
    "AMZN": ["GOOGL","MSFT","META","SHOP","BABA"],
}

def num(v):
    try:    return float(v)
    except: return None

def fmt_b(v,dec=2):
    if v is None or (isinstance(v,float) and math.isnan(v)): return "N/A"
    if abs(v)>=1e12: return f"${v/1e12:.{dec}f}T"
    if abs(v)>=1e9:  return f"${v/1e9:.{dec}f}B"
    if abs(v)>=1e6:  return f"${v/1e6:.0f}M"
    return f"${v:,.0f}"

def pct_s(v,dec=1):
    if v is None or (isinstance(v,float) and math.isnan(v)): return "N/A"
    return f"{v*100:+.{dec}f}%"

def safe_row(df,*keys):
    for k in keys:
        if k in df.index: return df.loc[k]
    return None

def safe_median(vals):
    clean = [v for v in vals if v is not None and not (isinstance(v,float) and math.isnan(v)) and v > 0]
    return float(np.median(clean)) if clean else None

# ── Risk-free rate ────────────────────────────────────────────────────────────
try:
    tnx = yf.Ticker("^TNX")
    rf = tnx.fast_info["lastPrice"] / 100
    rf_src = f"live 10Y UST ({rf*100:.2f}%)"
except:
    rf = 0.045
    rf_src = "default 4.5%"

print(f"Risk-free rate: {rf*100:.2f}% ({rf_src})")
ERP = 0.055  # equity risk premium

# ═══════════════════════════════════════════════════════════════════════════════
all_entries = []

for sym in TICKERS:
    print(f"\n{'='*60}")
    print(f"  ENTRY DECISION: {sym}")
    print(f"{'='*60}")

    t    = yf.Ticker(sym)
    info = t.info
    time.sleep(0.5)

    name       = info.get("longName") or info.get("shortName") or sym
    price      = num(info.get("currentPrice")) or num(info.get("regularMarketPrice"))
    mcap       = num(info.get("marketCap"))
    shares     = num(info.get("sharesOutstanding"))
    total_debt = num(info.get("totalDebt")) or 0
    cash       = num(info.get("totalCash")) or 0
    beta       = num(info.get("beta")) or 1.2
    fwd_pe     = num(info.get("forwardPE"))
    fwd_eps    = num(info.get("forwardEps"))
    ev_eb      = num(info.get("enterpriseToEbitda"))
    ev_rev     = num(info.get("enterpriseToRevenue"))
    sector     = info.get("sector","Technology")
    industry   = info.get("industry","N/A")

    inc_a  = t.income_stmt
    cf_a   = t.cashflow
    bs_a   = t.balance_sheet
    inc_q  = t.quarterly_income_stmt

    net_debt = total_debt - cash

    # ── Revenue & margin history ──────────────────────────────────────────────
    rev_row  = safe_row(inc_a, "Total Revenue")
    ebit_row = safe_row(inc_a, "Operating Income", "Ebit")
    da_row   = safe_row(cf_a, "Depreciation And Amortization")
    cap_row  = safe_row(cf_a, "Capital Expenditure")
    nwc_row  = safe_row(cf_a, "Change In Working Capital")
    tax_row  = safe_row(inc_a, "Tax Provision")
    ptx_row  = safe_row(inc_a, "Pretax Income")

    rev_latest = num(rev_row.iloc[0]) if rev_row is not None and len(rev_row)>0 else None

    # 3yr median margins
    def median_ratio(num_row, den_row, n=3):
        if num_row is None or den_row is None: return None
        ratios = []
        for i in range(min(n, len(num_row), len(den_row))):
            n_,d_ = num(num_row.iloc[i]), num(den_row.iloc[i])
            if n_ is not None and d_ and d_!=0: ratios.append(n_/d_)
        return float(np.median(ratios)) if ratios else None

    ebit_margin = median_ratio(ebit_row, rev_row)
    da_pct      = median_ratio(da_row, rev_row)
    capex_pct   = abs(median_ratio(cap_row, rev_row) or 0)
    nwc_pct     = abs(median_ratio(nwc_row, rev_row) or 0.02)

    # Tax rate
    tax_rate = 0.21
    if tax_row is not None and ptx_row is not None:
        try:
            rates = []
            for i in range(min(3, len(tax_row), len(ptx_row))):
                t_,p_ = num(tax_row.iloc[i]), num(ptx_row.iloc[i])
                if t_ is not None and p_ and p_>0: rates.append(t_/p_)
            if rates: tax_rate = max(0.15, min(0.30, float(np.median(rates))))
        except: pass

    # Revenue growth path
    rev_cagr = None
    if rev_row is not None and len(rev_row)>=2:
        r0, r1 = num(rev_row.iloc[0]), num(rev_row.iloc[-1])
        if r0 and r1 and r1>0:
            rev_cagr = (r0/r1)**(1/(len(rev_row)-1))-1

    # Try consensus
    y1_growth = rev_cagr or 0.10
    try:
        re = t.revenue_estimate
        if re is not None and not re.empty and "+1y" in re.index:
            g = num(re.loc["+1y","growth"])
            if g: y1_growth = g
    except: pass

    g_terminal = 0.025
    growth_path = list(np.linspace(y1_growth, g_terminal + 0.01, 5))

    # ── DCF ────────────────────────────────────────────────────────────────────
    ke = rf + beta * ERP
    kd = 0.055
    try:
        ie_row = safe_row(inc_a, "Interest Expense")
        if ie_row is not None and total_debt > 0:
            kd_calc = abs(num(ie_row.iloc[0]))/total_debt
            if 0.01 < kd_calc < 0.15: kd = kd_calc
    except: pass

    e_v = mcap/(mcap + total_debt) if mcap and (mcap+total_debt)>0 else 0.85
    d_v = 1 - e_v
    wacc = e_v * ke + d_v * kd * (1-tax_rate)

    if wacc <= g_terminal:
        g_terminal = wacc - 0.005

    # FCFF projection
    rev_t = [rev_latest] if rev_latest else [0]
    fcff = []
    for g in growth_path:
        rev_t.append(rev_t[-1] * (1+g))
        ebit = rev_t[-1] * (ebit_margin or 0.15)
        nopat = ebit * (1-tax_rate)
        da_add = rev_t[-1] * (da_pct or 0.03)
        cx_sub = rev_t[-1] * (capex_pct or 0.05)
        nwc_sub = rev_t[-1] * nwc_pct
        fcff.append(nopat + da_add - cx_sub - nwc_sub)

    # Terminal value
    if fcff and fcff[-1] > 0:
        tv_gordon = fcff[-1]*(1+g_terminal)/(wacc - g_terminal)
        ebitda_y5 = rev_t[-1] * ((ebit_margin or 0.15) + (da_pct or 0.03))
        tv_exit   = ebitda_y5 * (ev_eb if ev_eb and ev_eb > 0 else 15)
        tv_base   = 0.5*(tv_gordon + tv_exit)
    else:
        tv_base = tv_gordon = tv_exit = 0

    pv_fcff = sum(f/(1+wacc)**(i+1) for i,f in enumerate(fcff)) if fcff else 0
    pv_tv   = tv_base/(1+wacc)**5 if tv_base else 0
    ev_calc = pv_fcff + pv_tv
    equity  = ev_calc + cash - total_debt
    dcf_price = equity/shares if shares and shares>0 else 0

    tv_pct = pv_tv/ev_calc*100 if ev_calc>0 else 0

    print(f"  DCF: ${dcf_price:.2f}  (WACC={wacc*100:.1f}%, TV%={tv_pct:.0f}%)")

    # ── Sensitivity 5×5 ──────────────────────────────────────────────────────
    wacc_grid = [wacc+dx for dx in (-0.01,-0.005,0,0.005,0.01)]
    g_grid    = [0.015, 0.020, 0.025, 0.030, 0.035]
    sens = {}
    for w in wacc_grid:
        for g in g_grid:
            if w <= g: sens[(w,g)] = None; continue
            tv = fcff[-1]*(1+g)/(w-g) if fcff and fcff[-1]>0 else 0
            pv = sum(f/(1+w)**(i+1) for i,f in enumerate(fcff)) + tv/(1+w)**5
            sens[(w,g)] = (pv + cash - total_debt)/shares if shares else 0

    # ── Relative valuation ────────────────────────────────────────────────────
    peers = PEER_MAP.get(sym, [])
    peer_data = {}
    for p in peers:
        try:
            pi = yf.Ticker(p).info
            peer_data[p] = {
                "pe_fwd": num(pi.get("forwardPE")),
                "ev_rev": num(pi.get("enterpriseToRevenue")),
                "ev_eb":  num(pi.get("enterpriseToEbitda")),
                "gm":     num(pi.get("grossMargins")),
                "rev_g":  num(pi.get("revenueGrowth")),
            }
        except: pass
        time.sleep(0.3)

    med_pe     = safe_median([v["pe_fwd"] for v in peer_data.values()])
    med_ev_rev = safe_median([v["ev_rev"] for v in peer_data.values()])
    med_ev_eb  = safe_median([v["ev_eb"]  for v in peer_data.values()])

    # Quarterly TTM
    rev_ttm = ebitda_ttm = None
    try:
        qrev = safe_row(inc_q, "Total Revenue")
        if qrev is not None and len(qrev) >= 4:
            rev_ttm = sum(num(qrev.iloc[i]) or 0 for i in range(4))
    except: pass

    try:
        qebit = safe_row(inc_q, "Operating Income", "Ebit")
        qda   = safe_row(t.quarterly_cashflow, "Depreciation And Amortization")
        if qebit is not None and qda is not None and len(qebit)>=4 and len(qda)>=4:
            ebitda_ttm = sum((num(qebit.iloc[i]) or 0) + (num(qda.iloc[i]) or 0) for i in range(4))
    except: pass

    implied_pe = med_pe * fwd_eps if med_pe and fwd_eps and fwd_eps > 0 else None
    implied_ev_rev = ((med_ev_rev * rev_ttm) - net_debt)/shares if med_ev_rev and rev_ttm and shares else None
    implied_ev_eb  = ((med_ev_eb * ebitda_ttm) - net_debt)/shares if med_ev_eb and ebitda_ttm and ebitda_ttm>0 and shares else None

    valid_rel = [x for x in [implied_pe, implied_ev_rev, implied_ev_eb] if x is not None and x > 0]
    rel_price = float(np.median(valid_rel)) if valid_rel else None

    print(f"  Relative: ${rel_price:.2f}" if rel_price else "  Relative: N/A")

    # ── Blended ───────────────────────────────────────────────────────────────
    if rel_price and dcf_price > 0:
        blended = 0.50 * dcf_price + 0.50 * rel_price
    elif dcf_price > 0:
        blended = dcf_price
    else:
        blended = rel_price or price

    upside = (blended - price)/price if price else 0
    print(f"  Blended: ${blended:.2f}  ({pct_s(upside)} vs ${price:.2f})")

    # ── Scenarios ─────────────────────────────────────────────────────────────
    def scenario_dcf(rev_g_delta, margin_delta, wacc_delta, g_term):
        r = [rev_latest or 0]
        for g in growth_path:
            r.append(r[-1]*(1+g+rev_g_delta))
        ff = []
        for i in range(1, len(r)):
            ebit = r[i]*((ebit_margin or 0.15)+margin_delta)
            nopat = ebit*(1-tax_rate)
            ff.append(nopat + r[i]*(da_pct or 0.03) - r[i]*(capex_pct or 0.05) - r[i]*nwc_pct)
        w = wacc + wacc_delta
        if w <= g_term: g_term = w - 0.005
        tv = ff[-1]*(1+g_term)/(w-g_term) if ff and ff[-1]>0 else 0
        pv = sum(f/(1+w)**(i+1) for i,f in enumerate(ff)) + tv/(1+w)**5
        return (pv+cash-total_debt)/shares if shares else 0

    bull_price = scenario_dcf(0.03, 0.02, -0.01, 0.030)
    base_price = dcf_price
    bear_price = scenario_dcf(-0.03, -0.02, 0.01, 0.015)

    # ── Entry timing ──────────────────────────────────────────────────────────
    hist = t.history(period="6mo", auto_adjust=True)
    close = hist["Close"]
    vol   = hist["Volume"]

    recent_high = float(close.iloc[-20:].max())
    buy_zone_lo = recent_high * 0.95
    buy_zone_hi = recent_high * 1.05
    in_buy = buy_zone_lo <= price <= buy_zone_hi
    extended = price > buy_zone_hi

    avg_vol_20 = float(vol.iloc[-20:].mean())
    last_vol    = float(vol.iloc[-1])
    vol_ratio   = last_vol / avg_vol_20 if avg_vol_20 else 0

    # Earnings proximity
    earn_days = None
    try:
        cal = t.calendar
        if cal and isinstance(cal, dict):
            ed = cal.get("Earnings Date")
            if ed:
                dates = ed if isinstance(ed, list) else [ed]
                dt = pd.to_datetime(str(dates[0])).date()
                earn_days = (dt - datetime.date.today()).days
    except: pass

    # ── Position sizing ───────────────────────────────────────────────────────
    stop_price = price * (1 - STOP_PCT)
    stop_dist  = price - stop_price
    max_shares = int((ACCOUNT * RISK_PCT) / stop_dist) if stop_dist > 0 else 0
    pos_value  = max_shares * price
    pos_pct    = pos_value / ACCOUNT * 100

    # Cap at MAX_POS_PCT
    if pos_value > ACCOUNT * MAX_POS_PCT:
        max_shares = int(ACCOUNT * MAX_POS_PCT / price)
        pos_value  = max_shares * price
        pos_pct    = pos_value / ACCOUNT * 100

    target_1 = price * 1.15
    target_2 = price * 1.30
    rr_ratio = (target_1 - price) / stop_dist if stop_dist else 0

    # ── Verdict ───────────────────────────────────────────────────────────────
    undervalued = upside > 0.10
    fair_valued = -0.10 <= upside <= 0.10
    overvalued  = upside < -0.10
    good_rr     = rr_ratio >= 2.0
    earn_clear  = earn_days is None or earn_days > 14

    if undervalued and in_buy and good_rr and earn_clear:
        entry_verdict = "🟢 BUY"
        confidence = "High" if upside > 0.20 else "Medium"
    elif (undervalued or fair_valued) and not extended:
        entry_verdict = "🟡 WATCH — Wait for entry"
        confidence = "Medium"
    else:
        entry_verdict = "🔴 PASS — Overvalued or extended"
        confidence = "Low"

    print(f"  Entry: {entry_verdict}  Conf: {confidence}")
    print(f"  Position: {max_shares} shares (${pos_value:,.0f}, {pos_pct:.1f}%) Stop: ${stop_price:.2f}")

    all_entries.append({
        "sym": sym, "name": name, "price": price, "mcap": mcap,
        "dcf": dcf_price, "rel": rel_price, "blended": blended,
        "upside": upside, "bull": bull_price, "bear": bear_price,
        "verdict": entry_verdict, "confidence": confidence,
        "shares": max_shares, "pos_value": pos_value, "pos_pct": pos_pct,
        "stop": stop_price, "target_1": target_1, "rr": rr_ratio,
        "wacc": wacc, "tv_pct": tv_pct, "sector": sector, "industry": industry,
        "beta": beta, "fwd_pe": fwd_pe, "ev_eb": ev_eb,
        "in_buy": in_buy, "extended": extended, "earn_days": earn_days,
        "ebit_margin": ebit_margin, "y1_growth": y1_growth,
        "sens": sens, "wacc_grid": wacc_grid, "g_grid": g_grid,
        "peer_data": peer_data, "med_pe": med_pe, "med_ev_rev": med_ev_rev,
        "med_ev_eb": med_ev_eb, "peer_map": peers,
        "rev_latest": rev_latest, "fcff": fcff, "growth_path": growth_path,
        "tax_rate": tax_rate, "da_pct": da_pct, "capex_pct": capex_pct,
        "nwc_pct": nwc_pct, "rev_t": rev_t,
        "cash": cash, "total_debt": total_debt,
    })
    time.sleep(1.0)

# ═══════════════════════════════════════════════════════════════════════════════
# GENERATE PORTFOLIO REPORT
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  Building Portfolio Allocation Report")
print("="*60)

# Sort by upside
all_entries.sort(key=lambda e: e["upside"] or 0, reverse=True)

L = []
L += [
    f"# 💰 $45,000 AI Portfolio — Entry Decisions",
    f"**Date:** {TODAY} | **Account:** $45,000 | **Source:** Yahoo Finance via yfinance",
    "",
    "> **⚠️ DISCLAIMER: Research and educational purposes only. This is NOT financial advice.**  ",
    "> **Do your own due diligence. Past performance does not guarantee future results.**  ",
    "> **Consult a licensed financial advisor before making investment decisions.**",
    "",
    "---",
    "",
    "## 🏗️ Portfolio Construction Philosophy",
    "",
    "| Principle | Rule |",
    "|---|---|",
    "| **Risk per trade** | 1% of account = **$450** max loss per position |",
    "| **Stop loss** | 8% below entry (Minervini SEPA methodology) |",
    "| **Max position size** | 15% of account = $6,750 per stock |",
    "| **R:R minimum** | ≥ 2:1 reward-to-risk before entry |",
    "| **Cash reserve** | Keep 20-30% in cash for pullback opportunities |",
    "| **Entry timing** | Only in buy zone (pivot ±5%); avoid before earnings |",
    "| **Diversification** | Max 5-7 positions; spread across AI value chain |",
    "",
    "---",
    "",
    "## 📊 Valuation Summary — All 7 Candidates",
    "",
    "| Ticker | Current | DCF Value | Relative Value | **Blended** | **Upside** | Bull | Bear |",
    "|---|---:|---:|---:|---:|---:|---:|---:|",
]

for e in all_entries:
    L.append(
        f"| **{e['sym']}** | ${e['price']:.2f} | ${e['dcf']:.2f} "
        f"| {'${:.2f}'.format(e['rel']) if e['rel'] else 'N/A'} "
        f"| **${e['blended']:.2f}** | **{pct_s(e['upside'])}** "
        f"| ${e['bull']:.2f} | ${e['bear']:.2f} |"
    )

L += [
    "",
    "---",
    "",
    "## 🎯 Entry Verdicts",
    "",
    "| Ticker | Verdict | Confidence | In Buy Zone? | R:R | Earnings | Stop |",
    "|---|---|---|---|---:|---|---:|",
]
for e in all_entries:
    bz = "✅ Yes" if e["in_buy"] else ("⚠️ Extended" if e["extended"] else "⏳ Below")
    earn = f"⚠️ {e['earn_days']}d" if e.get("earn_days") and 0<=e["earn_days"]<=14 else ("✅ Clear" if e.get("earn_days") and e["earn_days"]>14 else "ℹ️ N/A")
    L.append(
        f"| **{e['sym']}** | {e['verdict']} | {e['confidence']} "
        f"| {bz} | {e['rr']:.1f}:1 | {earn} | ${e['stop']:.2f} |"
    )

# ── Recommended Portfolio ─────────────────────────────────────────────────────
# Select top picks
buy_picks  = [e for e in all_entries if "BUY" in e["verdict"]]
watch_picks = [e for e in all_entries if "WATCH" in e["verdict"]]

# Build allocation
# If BUY picks exist, allocate to those
# Otherwise suggest staged entry for WATCH picks
portfolio_stocks = (buy_picks + watch_picks)[:5]  # max 5 positions

total_invested = sum(e["pos_value"] for e in portfolio_stocks)
cash_reserve = ACCOUNT - total_invested
cash_pct = cash_reserve / ACCOUNT * 100

L += [
    "",
    "---",
    "",
    "## 💼 Recommended Portfolio Allocation ($45,000)",
    "",
    "### ⚡ Phased Entry Strategy",
    "",
    "**Don't deploy all $45K at once.** Use a 3-phase approach:",
    "",
    "| Phase | Timing | Deploy | Amount |",
    "|---|---|---|---|",
    "| **Phase 1** | Now — buy stocks in buy zone | 35-40% | ~$16,000 |",
    "| **Phase 2** | On pullback to support / new base breakouts | 25-30% | ~$12,000 |",
    "| **Phase 3** | After confirming winners (add to best) | 15-20% | ~$7,000 |",
    "| **Cash Reserve** | Always maintain | 15-20% | ~$7,000-$9,000 |",
    "",
    "### 📋 Position Sizing (Phase 1 — Initial Positions)",
    "",
    "| # | Ticker | Shares | Entry | Stop (−8%) | Position $ | % of Acct | Risk $ | Target +15% | R:R |",
    "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
]

for i, e in enumerate(portfolio_stocks, 1):
    L.append(
        f"| {i} | **{e['sym']}** | {e['shares']} | ${e['price']:.2f} "
        f"| ${e['stop']:.2f} | ${e['pos_value']:,.0f} | {e['pos_pct']:.1f}% "
        f"| ${e['shares'] * e['price'] * STOP_PCT:,.0f} | ${e['target_1']:.2f} | {e['rr']:.1f}:1 |"
    )

L += [
    f"| | **Cash Reserve** | — | — | — | **${cash_reserve:,.0f}** | **{cash_pct:.1f}%** | — | — | — |",
    f"| | **TOTAL** | — | — | — | **${ACCOUNT:,}** | **100%** | — | — | — |",
    "",
]

# AI Value Chain diversification check
L += [
    "### 🔗 AI Value Chain Diversification",
    "",
    "| Layer | Ticker(s) | Role | Risk Spread |",
    "|---|---|---|---|",
]
chain_map = {
    "NVDA": ("🧠 AI Training Chips", "GPU monopoly — training + inference"),
    "AMD":  ("🧠 AI Training Chips", "GPU challenger — MI300 inference ramp"),
    "MU":   ("💾 AI Memory", "HBM3E — every GPU needs memory"),
    "AVGO": ("🔌 AI Networking/Custom", "Custom ASICs, network switches"),
    "MRVL": ("🔌 AI Networking/Custom", "DPUs, custom silicon, 5G"),
    "GOOGL":("☁️ AI Cloud + Models", "Gemini, TPU, GCP, Search AI"),
    "AMZN": ("☁️ AI Cloud + Infra", "AWS Bedrock, Trainium, Anthropic"),
}
for e in portfolio_stocks:
    layer, role = chain_map.get(e["sym"], ("Other", "General"))
    L.append(f"| {layer} | {e['sym']} | {role} | ✅ |")
L.append("")

# ── Individual DCF details ────────────────────────────────────────────────────
L += ["---", "", "## 📐 Detailed Valuations", ""]

for e in all_entries:
    L += [
        f"### {e['sym']} — {e['name']}",
        "",
        f"**{e['verdict']}** | Confidence: **{e['confidence']}**",
        "",
        "#### DCF Assumptions",
        "",
        "| Parameter | Value |",
        "|---|---|",
        f"| Risk-free rate | {rf*100:.2f}% ({rf_src}) |",
        f"| Beta | {e['beta']:.2f} |",
        f"| Cost of equity | {(rf + e['beta']*ERP)*100:.1f}% |",
        f"| WACC | {e['wacc']*100:.1f}% |",
        f"| Revenue Y1 growth | {e['y1_growth']*100:.1f}% |",
        f"| EBIT margin (3yr med) | {e['ebit_margin']*100:.1f}% |" if e.get("ebit_margin") else "| EBIT margin | N/A |",
        f"| Tax rate | {e['tax_rate']*100:.1f}% |",
        f"| Terminal growth | 2.5% |",
        f"| TV % of EV | {e['tv_pct']:.0f}% |",
        "",
        "#### 5-Year FCFF Projection",
        "",
        "| Year | Revenue | FCFF |",
        "|---|---|---|",
    ]
    for yr in range(5):
        L.append(f"| Y{yr+1} | {fmt_b(e['rev_t'][yr+1])} | {fmt_b(e['fcff'][yr])} |")

    L += [
        "",
        "#### EV-to-Equity Bridge",
        "",
        "| Component | Value |",
        "|---|---|",
        f"| PV of FCFF | {fmt_b(sum(f/(1+e['wacc'])**(i+1) for i,f in enumerate(e['fcff'])))} |",
        f"| + Cash | {fmt_b(e['cash'])} |",
        f"| − Debt | {fmt_b(e['total_debt'])} |",
        f"| **DCF Implied Price** | **${e['dcf']:.2f}** |",
        "",
    ]

    # Peer comp
    L += [
        "#### Peer Comparison",
        "",
        "| Peer | Fwd P/E | EV/Rev | EV/EBITDA |",
        "|---|---|---|---|",
    ]
    for p, pd_ in e.get("peer_data", {}).items():
        L.append(f"| {p} | {pd_.get('pe_fwd','N/A')} | {pd_.get('ev_rev','N/A')} | {pd_.get('ev_eb','N/A')} |")
    L += [
        f"| **Peer Median** | {e['med_pe']:.1f}x | {e['med_ev_rev']:.1f}x | {e['med_ev_eb']:.1f}x |" if all(v is not None for v in [e['med_pe'],e['med_ev_rev'],e['med_ev_eb']]) else "| Peer Median | N/A | N/A | N/A |",
        f"| **{e['sym']}** | {e['fwd_pe']:.1f}x | {e.get('ev_rev','N/A')} | {e['ev_eb']:.1f}x |" if e.get("fwd_pe") and e.get("ev_eb") else f"| **{e['sym']}** | N/A | N/A | N/A |",
        "",
    ]

    # Sensitivity
    L += [
        "#### Sensitivity Matrix (Implied Price)",
        "",
        "| WACC \\ g→ | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for w in e["wacc_grid"]:
        row_label = f"**{w*100:.1f}%**" if abs(w - e["wacc"]) < 0.001 else f"{w*100:.1f}%"
        cells = []
        for g in e["g_grid"]:
            v = e["sens"].get((w,g))
            if v is None: cells.append("N/A")
            elif abs(w - e["wacc"]) < 0.001 and abs(g - 0.025) < 0.001:
                cells.append(f"**${v:.0f}**")
            else:
                cells.append(f"${v:.0f}")
        L.append(f"| {row_label} | {' | '.join(cells)} |")

    L += [
        "",
        "#### Scenarios",
        "",
        "| Scenario | Implied Price | vs Current |",
        "|---|---|---|",
        f"| 🐂 Bull (+3% rev, +2% margin, −1% WACC) | ${e['bull']:.2f} | {pct_s((e['bull']-e['price'])/e['price'])} |",
        f"| 📊 Base | ${e['dcf']:.2f} | {pct_s((e['dcf']-e['price'])/e['price'])} |",
        f"| 🐻 Bear (−3% rev, −2% margin, +1% WACC) | ${e['bear']:.2f} | {pct_s((e['bear']-e['price'])/e['price'])} |",
        "",
        "---",
        "",
    ]

# ── Risk Management Rules ────────────────────────────────────────────────────
L += [
    "## 🛡️ Risk Management Rules",
    "",
    "### Stop Loss Plan (3-Phase)",
    "",
    "| Phase | Trigger | Action |",
    "|---|---|---|",
    "| **Initial** | Stock drops 8% from entry | Sell full position — no exceptions |",
    "| **Tighten** | Stock gains 10%+ | Move stop to breakeven (entry price) |",
    "| **Trail** | Stock gains 20%+ | Trail stop at 12% below highest close |",
    "",
    "### Portfolio-Level Rules",
    "",
    "| Rule | Threshold | Action |",
    "|---|---|---|",
    "| **Max drawdown** | -10% on total portfolio | Reduce all positions by 50%, reassess |",
    "| **Correlation risk** | 3+ positions in same sub-sector | Reduce to max 2 per sub-sector |",
    "| **Earnings rule** | < 7 days to earnings | Reduce position by 50% or exit |",
    "| **Winner management** | Position doubles | Sell 25-33% to lock in profits, trail rest |",
    "| **Loser management** | 2+ stops hit in a row | Reduce position sizes by 50%, pause new entries |",
    "",
    "### Weekly Checklist",
    "",
    "- [ ] Review all stops — are they current?",
    "- [ ] Check earnings calendar for next 2 weeks",
    "- [ ] Verify SEPA conditions still hold (Stage 2, MAs aligned)",
    "- [ ] Review news/catalysts for held positions",
    "- [ ] Update watchlist for new base breakouts",
    "",
    "---",
    "",
    "## 📚 Beginner's Roadmap — Getting Started",
    "",
    "### Before You Invest a Dollar",
    "",
    "1. **Open a brokerage account** — Interactive Brokers, Schwab, or Fidelity (low commissions, good tools)",
    "2. **Paper trade first** — Practice with a simulator for 2-4 weeks using these exact rules",
    "3. **Start small** — Deploy Phase 1 only ($16K), keep $29K in cash/money market (earning ~5% APY)",
    "4. **Learn to read charts** — Understand support/resistance, volume, and moving averages",
    "5. **Set alerts** — Price alerts at buy zones and stop levels for each position",
    "",
    "### Book Recommendations (for a software engineer)",
    "",
    "| Book | Author | Why |",
    "|---|---|---|",
    "| *Trade Like a Stock Market Wizard* | Mark Minervini | SEPA methodology — the system we're using |",
    "| *How to Make Money in Stocks* | William O'Neil | CAN SLIM — complementary to SEPA |",
    "| *One Up on Wall Street* | Peter Lynch | Fundamental analysis for tech — you have industry edge |",
    "",
    "---",
    "",
    "## ⚠️ Key Risks to Monitor",
    "",
    "1. **AI spending deceleration** — If hyperscalers slow CapEx, NVDA/AMD/MU all get hit simultaneously",
    "2. **Concentration risk** — This portfolio is 100% AI-exposed; a sector rotation would hurt all positions",
    "3. **Valuation compression** — If interest rates rise, high-multiple tech stocks compress first",
    "4. **Geopolitical** — China/Taiwan tensions could disrupt semiconductor supply chains overnight",
    "5. **Your edge can be a trap** — As a software engineer, you'll be tempted to over-weight familiar names; stay disciplined on position sizing",
    "",
    "---",
    "",
    "*Report generated: {today} · Research/educational only · NOT financial advice · Do your own due diligence.*".format(today=TODAY),
]

report_path = os.path.join(REPORT_DIR, f"portfolio-45k-ai-{TODAY}.md")
with open(report_path, "w") as f:
    f.write("\n".join(L))
print(f"\n  Saved → {report_path}")

# ── Console summary ──────────────────────────────────────────────────────────
print("\n" + "="*70)
print(f"  💰 $45K PORTFOLIO — FINAL SUMMARY")
print("="*70)
print(f"\n{'Sym':<7} {'Verdict':<28} {'Price':>8} {'Blended':>8} {'Upside':>8} {'Shares':>6} {'PosVal':>8} {'Stop':>8}")
print("-"*90)
for e in all_entries:
    print(f"{e['sym']:<7} {e['verdict']:<28} ${e['price']:>7.2f} ${e['blended']:>7.2f} {pct_s(e['upside']):>8} {e['shares']:>5} ${e['pos_value']:>7,.0f} ${e['stop']:>7.2f}")
print("-"*90)
total_pos = sum(e["pos_value"] for e in portfolio_stocks)
print(f"{'INVESTED':<7} {'':28} {'':>8} {'':>8} {'':>8} {'':>6} ${total_pos:>7,.0f}")
print(f"{'CASH':<7} {'':28} {'':>8} {'':>8} {'':>8} {'':>6} ${ACCOUNT-total_pos:>7,.0f}")
print(f"{'TOTAL':<7} {'':28} {'':>8} {'':>8} {'':>8} {'':>6} ${ACCOUNT:>7,.0f}")
