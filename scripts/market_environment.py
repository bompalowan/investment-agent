"""
NASDAQ Market Environment Check
Analyzes QQQ (NASDAQ-100) for: trend, breadth, volatility, distribution days
Must know if it's bull/choppy/bear before deploying capital
"""

import yfinance as yf
import pandas as pd
import numpy as np
import time, datetime, os, math, warnings
warnings.filterwarnings("ignore")

TODAY      = datetime.date.today().strftime("%Y-%m-%d")
REPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "reports")
os.makedirs(REPORT_DIR, exist_ok=True)

ACCOUNT = 45_000

print("="*70)
print("  NASDAQ MARKET ENVIRONMENT ANALYSIS")
print("="*70)

# ═══════════════════════════════════════════════════════════════════════════════
# 1. QQQ TREND ANALYSIS
# ═══════════════════════════════════════════════════════════════════════════════
print("\n📊 Fetching QQQ data …")
qqq = yf.Ticker("QQQ")
qqq_hist = qqq.history(period="2y", auto_adjust=True)
close = qqq_hist["Close"]
vol   = qqq_hist["Volume"]

price_now = float(close.iloc[-1])
ma21  = float(close.rolling(21).mean().iloc[-1])
ma50  = float(close.rolling(50).mean().iloc[-1])
ma150 = float(close.rolling(150).mean().iloc[-1])
ma200 = float(close.rolling(200).mean().iloc[-1])
ma200_1m = float(close.rolling(200).mean().iloc[-22])

h52 = float(close.iloc[-252:].max()) if len(close)>=252 else float(close.max())
l52 = float(close.iloc[-252:].min()) if len(close)>=252 else float(close.min())
pct_from_high = (h52 - price_now) / h52
pct_above_low = (price_now - l52) / l52

# MA alignment
ma_aligned = price_now > ma50 > ma150 > ma200
ma200_rising = ma200 > ma200_1m

# Returns
def calc_return(series, days):
    if len(series) < days: return None
    return (float(series.iloc[-1]) / float(series.iloc[-days])) - 1

ret_1w  = calc_return(close, 5)
ret_1m  = calc_return(close, 21)
ret_3m  = calc_return(close, 63)
ret_6m  = calc_return(close, 126)
ret_ytd = None
try:
    jan1 = pd.Timestamp(f"{datetime.date.today().year}-01-01", tz="America/New_York")
    ytd_data = close[close.index >= jan1]
    if not ytd_data.empty:
        ret_ytd = (float(close.iloc[-1]) / float(ytd_data.iloc[0])) - 1
except:
    pass
ret_1y  = calc_return(close, 252)

print(f"  QQQ: ${price_now:.2f}  MA50: ${ma50:.2f}  MA200: ${ma200:.2f}")
print(f"  MA aligned (P>50>150>200): {ma_aligned}")
print(f"  200MA rising: {ma200_rising}")

# ═══════════════════════════════════════════════════════════════════════════════
# 2. DISTRIBUTION DAY COUNT (O'Neil / IBD methodology)
# ═══════════════════════════════════════════════════════════════════════════════
print("\n📉 Counting distribution days (last 25 sessions) …")

# Distribution = price down >0.2% on higher volume than prior day
recent = qqq_hist.tail(26)  # 25 trading days + 1 for volume comparison
dist_days = 0
dist_dates = []
stall_days = 0

for i in range(1, len(recent)):
    day_return = (float(recent["Close"].iloc[i]) / float(recent["Close"].iloc[i-1])) - 1
    vol_today = float(recent["Volume"].iloc[i])
    vol_prior = float(recent["Volume"].iloc[i-1])

    if day_return < -0.002 and vol_today > vol_prior:
        dist_days += 1
        dist_dates.append(recent.index[i].strftime("%Y-%m-%d"))
    elif -0.002 <= day_return <= 0.002 and vol_today > vol_prior * 1.2:
        stall_days += 1  # stalling action

print(f"  Distribution days (25 sessions): {dist_days}")
print(f"  Stall days: {stall_days}")
if dist_dates:
    print(f"  Dates: {', '.join(dist_dates[-5:])}")

# ═══════════════════════════════════════════════════════════════════════════════
# 3. VIX — FEAR GAUGE
# ═══════════════════════════════════════════════════════════════════════════════
print("\n😰 Fetching VIX …")
vix_data = yf.Ticker("^VIX")
vix_hist = vix_data.history(period="1y", auto_adjust=True)
vix_now = float(vix_hist["Close"].iloc[-1])
vix_avg = float(vix_hist["Close"].mean())
vix_high = float(vix_hist["Close"].max())
vix_low  = float(vix_hist["Close"].min())
vix_pctile = (vix_hist["Close"] <= vix_now).mean() * 100

print(f"  VIX: {vix_now:.1f}  (avg 1y: {vix_avg:.1f}, range: {vix_low:.1f}-{vix_high:.1f})")
print(f"  VIX percentile (1y): {vix_pctile:.0f}th")

# ═══════════════════════════════════════════════════════════════════════════════
# 4. BREADTH — ADVANCE/DECLINE PROXY
# ═══════════════════════════════════════════════════════════════════════════════
print("\n📈 Checking breadth indicators …")

# Compare major NASDAQ sectors vs QQQ
sector_tickers = {
    "Tech (XLK)":    "XLK",
    "Comm Svcs (XLC)": "XLC",
    "Consumer (XLY)": "XLY",
    "Health (XLV)":  "XLV",
    "Industrial (XLI)": "XLI",
    "Financial (XLF)": "XLF",
    "Utilities (XLU)": "XLU",
    "Energy (XLE)":  "XLE",
    "Materials (XLB)": "XLB",
    "Real Est (XLRE)": "XLRE",
}

sector_returns = {}
for name, tick in sector_tickers.items():
    try:
        h = yf.Ticker(tick).history(period="3mo", auto_adjust=True)["Close"]
        if not h.empty:
            r = (float(h.iloc[-1]) / float(h.iloc[0])) - 1
            sector_returns[name] = r
    except: pass
    time.sleep(0.2)

sectors_up = sum(1 for v in sector_returns.values() if v > 0)
sectors_down = sum(1 for v in sector_returns.values() if v <= 0)

# Also check: % of NASDAQ-100 above 200MA (use top holdings as proxy)
print(f"  Sectors up (3M): {sectors_up}/{len(sector_returns)}")

# Check top 20 NASDAQ stocks MA position
top20 = ["AAPL","MSFT","NVDA","AMZN","META","GOOGL","AVGO","TSLA","AMD","NFLX",
         "COST","ADBE","PEP","CSCO","INTC","QCOM","TXN","INTU","AMAT","MU"]
above_200 = 0
above_50 = 0
for sym in top20:
    try:
        h = yf.Ticker(sym).history(period="1y", auto_adjust=True)["Close"]
        if len(h) >= 200:
            p = float(h.iloc[-1])
            m200 = float(h.rolling(200).mean().iloc[-1])
            m50  = float(h.rolling(50).mean().iloc[-1])
            if p > m200: above_200 += 1
            if p > m50:  above_50  += 1
    except: pass
    time.sleep(0.15)

print(f"  Top 20 NASDAQ above 200MA: {above_200}/20 ({above_200/20*100:.0f}%)")
print(f"  Top 20 NASDAQ above 50MA: {above_50}/20 ({above_50/20*100:.0f}%)")

# ═══════════════════════════════════════════════════════════════════════════════
# 5. INTEREST RATES & MACRO
# ═══════════════════════════════════════════════════════════════════════════════
print("\n💰 Checking rates & macro …")

# 10Y yield
try:
    tnx = yf.Ticker("^TNX")
    tnx_hist = tnx.history(period="1y")
    rate_10y = float(tnx_hist["Close"].iloc[-1])
    rate_10y_3m = float(tnx_hist["Close"].iloc[-63]) if len(tnx_hist)>=63 else rate_10y
    rate_direction = "↑ Rising" if rate_10y > rate_10y_3m + 0.1 else ("↓ Falling" if rate_10y < rate_10y_3m - 0.1 else "→ Stable")
    print(f"  10Y UST: {rate_10y:.2f}%  (3M ago: {rate_10y_3m:.2f}%, {rate_direction})")
except:
    rate_10y = 4.5
    rate_direction = "→ Unknown"

# USD strength (DXY proxy)
try:
    uup = yf.Ticker("UUP")
    uup_h = uup.history(period="3mo", auto_adjust=True)["Close"]
    usd_ret = (float(uup_h.iloc[-1]) / float(uup_h.iloc[0])) - 1
    usd_dir = "↑ Strengthening" if usd_ret > 0.02 else ("↓ Weakening" if usd_ret < -0.02 else "→ Stable")
    print(f"  USD (UUP 3M): {usd_ret*100:+.1f}% ({usd_dir})")
except:
    usd_dir = "→ Unknown"
    usd_ret = 0

# Gold (flight to safety indicator)
try:
    gld = yf.Ticker("GLD")
    gld_h = gld.history(period="3mo", auto_adjust=True)["Close"]
    gold_ret = (float(gld_h.iloc[-1]) / float(gld_h.iloc[0])) - 1
    print(f"  Gold (GLD 3M): {gold_ret*100:+.1f}%")
except:
    gold_ret = 0

# ═══════════════════════════════════════════════════════════════════════════════
# 6. MARKET ENVIRONMENT VERDICT
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("  MARKET ENVIRONMENT VERDICT")
print("="*70)

# Score the environment
env_score = 0
env_signals = []

# Trend (3 pts max)
if ma_aligned:
    env_score += 3; env_signals.append("✅ QQQ MA aligned (P>50>150>200)")
elif price_now > ma200:
    env_score += 2; env_signals.append("🟡 QQQ above 200MA but MAs not fully aligned")
else:
    env_score += 0; env_signals.append("❌ QQQ below 200MA — bear territory")

# 200MA direction (1 pt)
if ma200_rising:
    env_score += 1; env_signals.append("✅ 200MA rising")
else:
    env_signals.append("❌ 200MA declining")

# Distribution (2 pts max)
if dist_days <= 3:
    env_score += 2; env_signals.append(f"✅ Low distribution ({dist_days} days)")
elif dist_days <= 5:
    env_score += 1; env_signals.append(f"🟡 Moderate distribution ({dist_days} days)")
else:
    env_signals.append(f"❌ Heavy distribution ({dist_days} days) — institutional selling")

# VIX (1 pt)
if vix_now < 20:
    env_score += 1; env_signals.append(f"✅ VIX low ({vix_now:.1f}) — complacency/calm")
elif vix_now < 25:
    env_signals.append(f"🟡 VIX moderate ({vix_now:.1f})")
else:
    env_signals.append(f"❌ VIX elevated ({vix_now:.1f}) — fear/uncertainty")

# Breadth (2 pts max)
if above_200 >= 15:
    env_score += 2; env_signals.append(f"✅ Strong breadth ({above_200}/20 above 200MA)")
elif above_200 >= 10:
    env_score += 1; env_signals.append(f"🟡 Mixed breadth ({above_200}/20 above 200MA)")
else:
    env_signals.append(f"❌ Weak breadth ({above_200}/20 above 200MA)")

# From high (1 pt)
if pct_from_high < 0.05:
    env_score += 1; env_signals.append(f"✅ Near 52W high (-{pct_from_high*100:.1f}%)")
elif pct_from_high < 0.10:
    env_signals.append(f"🟡 Moderate pullback (-{pct_from_high*100:.1f}% from high)")
else:
    env_signals.append(f"❌ Significant correction (-{pct_from_high*100:.1f}% from high)")

# Environment classification
if env_score >= 8:
    mkt_env = "🟢 CONFIRMED UPTREND (Bull Market)"
    exposure = "80-100%"
    max_positions = "5-7 positions"
    risk_pct = "1.0% per trade"
    advice = "Full offense — deploy capital in strong Stage 2 leaders with volume confirmation."
elif env_score >= 6:
    mkt_env = "🟡 UPTREND UNDER PRESSURE"
    exposure = "50-70%"
    max_positions = "3-5 positions"
    risk_pct = "0.75% per trade"
    advice = "Selective buying — only the strongest SEPA setups. Tighter stops, smaller positions."
elif env_score >= 4:
    mkt_env = "🟠 CHOPPY / SIDEWAYS"
    exposure = "25-40%"
    max_positions = "2-3 positions"
    risk_pct = "0.5% per trade"
    advice = "Mostly cash. Only swing trades on the best setups. Quick to take profits."
else:
    mkt_env = "🔴 DOWNTREND (Bear Market)"
    exposure = "0-10%"
    max_positions = "0-1 positions"
    risk_pct = "0.25% per trade"
    advice = "Cash is king. Wait for follow-through day to confirm new uptrend. No new buys."

print(f"\n  Environment: {mkt_env}")
print(f"  Score: {env_score}/10")
print(f"  Recommended exposure: {exposure}")
print(f"  Max positions: {max_positions}")
for s in env_signals:
    print(f"    {s}")

# ═══════════════════════════════════════════════════════════════════════════════
# BUILD REPORT
# ═══════════════════════════════════════════════════════════════════════════════
def pct_s(v):
    if v is None: return "N/A"
    return f"{v*100:+.1f}%"

R = []
R += [
    f"# NASDAQ Market Environment — {TODAY}",
    "",
    "> **Disclaimer:** Research/educational only. Not financial advice. Data: Yahoo Finance via yfinance.",
    "",
    "---",
    "",
    f"## 🚦 Market Status: {mkt_env}",
    "",
    f"**Environment Score: {env_score}/10** | Recommended Exposure: **{exposure}** of portfolio",
    "",
    "| What This Means | Action |",
    "|---|---|",
    f"| {advice} | Max positions: {max_positions}, Risk: {risk_pct} |",
    "",
    "---",
    "",
    "## QQQ (NASDAQ-100 ETF) Dashboard",
    "",
    "| Metric | Value | Signal |",
    "|---|---|---|",
    f"| Price | **${price_now:.2f}** | — |",
    f"| 21 EMA | ${ma21:.2f} | {'✅ Above' if price_now > ma21 else '❌ Below'} |",
    f"| 50 MA | ${ma50:.2f} | {'✅ Above' if price_now > ma50 else '❌ Below'} |",
    f"| 150 MA | ${ma150:.2f} | {'✅ Above' if price_now > ma150 else '❌ Below'} |",
    f"| 200 MA | ${ma200:.2f} | {'✅ Above' if price_now > ma200 else '❌ Below'} |",
    f"| MA Alignment (P>50>150>200) | {'**YES**' if ma_aligned else 'No'} | {'✅' if ma_aligned else '❌'} |",
    f"| 200 MA Direction | {'Rising ↑' if ma200_rising else 'Falling ↓'} | {'✅' if ma200_rising else '❌'} |",
    f"| 52W High | ${h52:.2f} | -{pct_from_high*100:.1f}% from high |",
    f"| 52W Low | ${l52:.2f} | +{pct_above_low*100:.0f}% above low |",
    "",
    "---",
    "",
    "## QQQ Performance",
    "",
    "| Period | Return |",
    "|---|---|",
    f"| 1 Week | {pct_s(ret_1w)} |",
    f"| 1 Month | {pct_s(ret_1m)} |",
    f"| 3 Month | {pct_s(ret_3m)} |",
    f"| 6 Month | {pct_s(ret_6m)} |",
    f"| YTD | {pct_s(ret_ytd)} |",
    f"| 1 Year | {pct_s(ret_1y)} |",
    "",
    "---",
    "",
    "## Distribution Day Count",
    "",
    f"**{dist_days} distribution days** in last 25 sessions" + (f" + {stall_days} stall days" if stall_days else ""),
    "",
    "| Threshold | Meaning |",
    "|---|---|",
    "| 0-3 days | ✅ Healthy — institutions accumulating |",
    "| 4-5 days | 🟡 Caution — watch for follow-through selling |",
    "| 6+ days | ❌ Danger — institutional distribution, consider raising cash |",
    "",
    f"**Current: {'✅ Healthy' if dist_days <= 3 else ('🟡 Caution' if dist_days <= 5 else '❌ Heavy distribution')}**",
    "",
]

if dist_dates:
    R += [
        "Distribution dates:",
        "",
        "| Date | Note |",
        "|---|---|",
    ]
    for d in dist_dates[-5:]:
        R.append(f"| {d} | Down >0.2% on higher volume |")
    R.append("")

R += [
    "---",
    "",
    "## VIX (Fear Gauge)",
    "",
    "| Metric | Value |",
    "|---|---|",
    f"| Current VIX | **{vix_now:.1f}** |",
    f"| 1Y Average | {vix_avg:.1f} |",
    f"| 1Y Range | {vix_low:.1f} – {vix_high:.1f} |",
    f"| Percentile (1Y) | {vix_pctile:.0f}th |",
    "",
    "| VIX Level | Meaning |",
    "|---|---|",
    "| < 15 | 😎 Extreme complacency — good for longs, but contrarian sell signal if extended |",
    "| 15-20 | ✅ Normal/calm — favorable for stock picking |",
    "| 20-25 | 🟡 Elevated uncertainty — reduce position sizes |",
    "| 25-30 | ⚠️ Fear — potential buying opportunity for the bold |",
    "| > 30 | 😱 Panic — usually near a bottom, but wait for confirmation |",
    "",
    f"**Current: {'😎 Very calm' if vix_now < 15 else ('✅ Normal' if vix_now < 20 else ('🟡 Elevated' if vix_now < 25 else '⚠️ Fear'))}**",
    "",
    "---",
    "",
    "## Market Breadth",
    "",
    "### Sector Performance (3 Month)",
    "",
    "| Sector | 3M Return | Status |",
    "|---|---|---|",
]

for name, ret in sorted(sector_returns.items(), key=lambda x: x[1], reverse=True):
    icon = "✅" if ret > 0.02 else ("🟡" if ret > -0.02 else "❌")
    R.append(f"| {name} | {pct_s(ret)} | {icon} |")

R += [
    "",
    f"**Sectors positive (3M):** {sectors_up}/{len(sector_returns)} — "
    + ("✅ Broad rally" if sectors_up >= 7 else ("🟡 Selective" if sectors_up >= 4 else "❌ Narrow/declining")),
    "",
    "### Top 20 NASDAQ Stocks — MA Position",
    "",
    f"| Metric | Count | Percentage |",
    "|---|---|---|",
    f"| Above 200 MA | {above_200}/20 | {above_200/20*100:.0f}% |",
    f"| Above 50 MA | {above_50}/20 | {above_50/20*100:.0f}% |",
    "",
    "| Threshold | Meaning |",
    "|---|---|",
    "| >80% above 200MA | ✅ Strong market — most stocks in uptrend |",
    "| 50-80% above 200MA | 🟡 Mixed — leaders strong, laggards struggling |",
    "| <50% above 200MA | ❌ Weak market — majority in downtrend |",
    "",
    "---",
    "",
    "## Macro Dashboard",
    "",
    "| Indicator | Value | Direction | Impact on NASDAQ |",
    "|---|---|---|---|",
    f"| 10Y UST Yield | {rate_10y:.2f}% | {rate_direction} | {'⚠️ Rising rates pressure growth multiples' if 'Rising' in rate_direction else ('✅ Falling rates support growth' if 'Falling' in rate_direction else '→ Neutral')} |",
    f"| US Dollar (UUP 3M) | {usd_ret*100:+.1f}% | {usd_dir} | {'⚠️ Strong dollar hurts multinationals' if 'Strength' in usd_dir else ('✅ Weak dollar helps earnings' if 'Weaken' in usd_dir else '→ Neutral')} |",
    f"| Gold (GLD 3M) | {gold_ret*100:+.1f}% | {'↑ Risk-off' if gold_ret > 0.03 else ('↓ Risk-on' if gold_ret < -0.03 else '→ Stable')} | {'🟡 Flight to safety' if gold_ret > 0.05 else '→ Normal'} |",
    "",
    "---",
    "",
    "## Environment Scorecard",
    "",
    "| # | Factor | Score | Signal |",
    "|---|---|---|---|",
]

score_details = [
    ("QQQ MA Alignment", 3 if ma_aligned else (2 if price_now > ma200 else 0), 3),
    ("200MA Direction", 1 if ma200_rising else 0, 1),
    ("Distribution Days", 2 if dist_days <= 3 else (1 if dist_days <= 5 else 0), 2),
    ("VIX Level", 1 if vix_now < 20 else 0, 1),
    ("Market Breadth", 2 if above_200 >= 15 else (1 if above_200 >= 10 else 0), 2),
    ("Distance from High", 1 if pct_from_high < 0.05 else 0, 1),
]
for i, (name, score, max_s) in enumerate(score_details, 1):
    icon = "✅" if score == max_s else ("🟡" if score > 0 else "❌")
    R.append(f"| {i} | {name} | {score}/{max_s} | {icon} |")
R.append(f"| | **TOTAL** | **{env_score}/10** | |")

R += [
    "",
    "### What the Score Means",
    "",
    "| Score | Environment | Exposure | Position Size | Strategy |",
    "|---|---|---|---|---|",
    "| 8-10 | 🟢 Confirmed Uptrend | 80-100% | Full (1% risk) | Aggressive — ride Stage 2 leaders |",
    "| 6-7 | 🟡 Uptrend Under Pressure | 50-70% | Reduced (0.75% risk) | Selective — only best SEPA setups |",
    "| 4-5 | 🟠 Choppy/Sideways | 25-40% | Small (0.5% risk) | Mostly cash, swing trades only |",
    "| 0-3 | 🔴 Downtrend | 0-10% | Minimal (0.25% risk) | Cash is king, wait for new uptrend |",
    "",
    f"### 👉 Current: **{mkt_env}**",
    "",
    f"**{advice}**",
    "",
    "---",
    "",
    "## 💰 What This Means for Your $45,000",
    "",
    f"Based on the current **{mkt_env}** environment:",
    "",
]

if env_score >= 8:
    deploy_pct = 0.70
    R += [
        "| Allocation | Amount | Purpose |",
        "|---|---|---|",
        f"| Invest (Phase 1) | **${ACCOUNT*0.40:,.0f}** | Deploy into top 3-4 Stage 2 AI leaders NOW |",
        f"| Reserve (Phase 2) | **${ACCOUNT*0.30:,.0f}** | Add on breakouts / pullbacks to support |",
        f"| Cash buffer | **${ACCOUNT*0.30:,.0f}** | Dry powder + opportunity reserve |",
        "",
        "✅ **Green light for buying.** Market trend supports aggressive positioning in AI leaders.",
    ]
elif env_score >= 6:
    deploy_pct = 0.50
    R += [
        "| Allocation | Amount | Purpose |",
        "|---|---|---|",
        f"| Invest (Phase 1) | **${ACCOUNT*0.30:,.0f}** | Deploy into top 2-3 strongest setups only |",
        f"| Reserve (Phase 2) | **${ACCOUNT*0.20:,.0f}** | Add only if Phase 1 positions work |",
        f"| Cash buffer | **${ACCOUNT*0.50:,.0f}** | Larger cash position — market uncertain |",
        "",
        "🟡 **Proceed with caution.** Buy only the strongest setups. Tighter stops.",
    ]
elif env_score >= 4:
    deploy_pct = 0.30
    R += [
        "| Allocation | Amount | Purpose |",
        "|---|---|---|",
        f"| Invest (very selective) | **${ACCOUNT*0.15:,.0f}** | Max 1-2 positions in strongest leaders |",
        f"| Cash / Money Market | **${ACCOUNT*0.85:,.0f}** | Earn 5%+ APY while waiting for clarity |",
        "",
        "🟠 **Mostly stay in cash.** Market is choppy — most breakouts will fail.",
        "Put the majority in a high-yield savings or money market fund (earning ~5% APY).",
    ]
else:
    deploy_pct = 0.0
    R += [
        "| Allocation | Amount | Purpose |",
        "|---|---|---|",
        f"| Cash / Money Market | **${ACCOUNT:,.0f}** | ALL cash — earn 5%+ APY |",
        "",
        "🔴 **DO NOT BUY.** Market is in a downtrend. Cash earns 5% risk-free.",
        "Wait for a **follow-through day** (big up day on volume after a pullback) to confirm new uptrend.",
    ]

R += [
    "",
    "---",
    "",
    f"*Report generated: {TODAY} · Research/educational only · NOT financial advice.*",
]

report_path = os.path.join(REPORT_DIR, f"market-environment-{TODAY}.md")
with open(report_path, "w") as f:
    f.write("\n".join(R))
print(f"\n📝 Saved → {report_path}")

# Also save environment data for portfolio script to reference
env_data = {
    "env_score": env_score,
    "mkt_env": mkt_env,
    "exposure": exposure,
    "max_positions": max_positions,
    "risk_pct": risk_pct,
    "advice": advice,
    "deploy_pct": deploy_pct,
    "price_now": price_now,
    "ma_aligned": ma_aligned,
    "ma200_rising": ma200_rising,
    "dist_days": dist_days,
    "vix_now": vix_now,
    "above_200": above_200,
    "pct_from_high": pct_from_high,
    "rate_10y": rate_10y,
    "ret_ytd": ret_ytd,
}

import json
env_path = os.path.join(REPORT_DIR, f"_market_env_{TODAY}.json")
with open(env_path, "w") as f:
    json.dump(env_data, f)
print(f"   Environment data → {env_path}")
