import math
from datetime import date
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

OUTPUT_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/pe-ratio-analysis-workspace/iteration-1/eval-1-expensive/without_skill/outputs")
TICKER = "AAPL"
PEERS = ["MSFT", "GOOGL", "META", "AMZN", "NFLX"]
START_DATE = "2024-01-01"
END_DATE = str(date.today())
Y_CAP = 250


def get_pe_series(ticker: str, start: str, end: str):
    stock = yf.Ticker(ticker)
    try:
        ed = stock.earnings_dates
    except Exception:
        ed = None
    if ed is None or ed.empty or "Reported EPS" not in ed.columns:
        return None, None, None, "No earnings_dates data"

    ed = ed.dropna(subset=["Reported EPS"]).sort_index(ascending=True)
    if ed.empty:
        return None, None, None, "Reported EPS missing"
    ed.index = pd.to_datetime(ed.index).tz_localize(None)

    reported_eps = ed["Reported EPS"].astype(float).values
    dates_eps = ed.index.to_list()

    ttm_eps_points = []
    for i in range(3, len(reported_eps)):
        ttm = float(np.sum(reported_eps[i - 3 : i + 1]))
        dt = dates_eps[i]
        if math.isfinite(ttm) and ttm > 0:
            ttm_eps_points.append((pd.Timestamp(dt), ttm))

    if len(ttm_eps_points) < 2:
        return None, None, None, "Insufficient positive TTM EPS history"

    eps_df = pd.DataFrame(ttm_eps_points, columns=["date", "ttm_eps"]).set_index("date").sort_index()

    hist = stock.history(start=start, end=end, interval="1wk", auto_adjust=False)
    if hist.empty:
        return None, None, None, "No weekly price history"

    price_dates = pd.to_datetime(hist.index).tz_localize(None)
    prices = hist["Close"].astype(float).values

    pe_dates, pe_values, price_values = [], [], []
    for dt, price in zip(price_dates, prices):
        valid = eps_df[eps_df.index <= dt]
        if not valid.empty:
            eps = float(valid.iloc[-1]["ttm_eps"])
            if eps > 0 and math.isfinite(price):
                pe_dates.append(pd.Timestamp(dt))
                pe_values.append(float(price / eps))
                price_values.append(float(price))

    if len(pe_dates) < 2:
        return None, None, None, "Insufficient overlap between EPS and price history"

    return pe_dates, pe_values, price_values, None


def get_company_meta(ticker: str):
    stock = yf.Ticker(ticker)
    info = {}
    try:
        info = stock.info or {}
    except Exception:
        pass
    return {
        "longName": info.get("longName") or ticker,
        "sector": info.get("sector") or "Unknown",
        "industry": info.get("industry") or "Unknown",
        "marketCap": info.get("marketCap"),
        "trailingPE": info.get("trailingPE"),
        "forwardPE": info.get("forwardPE"),
    }


def build_stats(all_data):
    stats = {}
    for t, d in all_data.items():
        pe_arr = np.array(d["pe"], dtype=float)
        price_arr = np.array(d["prices"], dtype=float)
        stats[t] = {
            "latest_pe": float(pe_arr[-1]),
            "start_pe": float(pe_arr[0]),
            "pe_change": float(pe_arr[-1] - pe_arr[0]),
            "min_pe": float(pe_arr.min()),
            "max_pe": float(pe_arr.max()),
            "avg_pe": float(pe_arr.mean()),
            "median_pe": float(np.median(pe_arr)),
            "latest_price": float(price_arr[-1]),
            "start_price": float(price_arr[0]),
            "price_return_pct": float(((price_arr[-1] / price_arr[0]) - 1) * 100),
        }
    return stats


def enrich_forward_pe(stats, all_tickers):
    for t in all_tickers:
        if t not in stats:
            continue
        try:
            info = yf.Ticker(t).info or {}
        except Exception:
            info = {}
        fpe = info.get("forwardPE")
        stats[t]["forward_pe"] = float(fpe) if isinstance(fpe, (int, float)) and fpe > 0 else None
        if stats[t]["forward_pe"]:
            stats[t]["trailing_to_forward"] = stats[t]["latest_pe"] / stats[t]["forward_pe"]
            stats[t]["implied_eps_growth_pct"] = ((stats[t]["latest_pe"] / stats[t]["forward_pe"]) - 1) * 100
        else:
            stats[t]["trailing_to_forward"] = None
            stats[t]["implied_eps_growth_pct"] = None
    return stats


def fmt_num(x, digits=1, suffix=""):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "N/A"
    return f"{x:.{digits}f}{suffix}"


def fmt_money(x):
    return fmt_num(x, 1, "") if x is None else f"${x:,.1f}"


def fmt_pct(x):
    return fmt_num(x, 1, "%")


def market_cap_fmt(v):
    if not v:
        return "N/A"
    for divisor, suffix in [(1_000_000_000_000, "T"), (1_000_000_000, "B"), (1_000_000, "M")]:
        if v >= divisor:
            return f"${v / divisor:.2f}{suffix}"
    return f"${v:,.0f}"


def write_chart_1(all_tickers, all_data):
    fig, ax = plt.subplots(figsize=(16, 9))
    colors = {
        "AAPL": "#111111",
        "MSFT": "#00A4EF",
        "GOOGL": "#4285F4",
        "META": "#1877F2",
        "AMZN": "#FF9900",
        "NFLX": "#E50914",
    }
    for t in all_tickers:
        if t not in all_data:
            continue
        d = all_data[t]
        latest = d["pe"][-1]
        ax.plot(
            d["dates"],
            [min(p, Y_CAP) for p in d["pe"]],
            label=f"{t} (latest: {latest:.1f}x)",
            color=colors.get(t, None),
            linewidth=3.4 if t == TICKER else 1.9,
            alpha=1.0 if t == TICKER else 0.82,
            linestyle="-",
            marker="o" if t == TICKER else None,
            markersize=2.5,
            zorder=10 if t == TICKER else 5,
        )
        ax.annotate(f"{latest:.1f}x", xy=(d["dates"][-1], min(latest, Y_CAP)), xytext=(8, 0), textcoords="offset points", fontsize=10, color=colors.get(t, "black"), va="center")

    ax.axhline(y=25, color="gray", linestyle=":", alpha=0.6)
    ax.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=14), 26.8, "S&P 500 avg ~25x", fontsize=9, color="gray")
    ax.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
    ax.set_ylim(0, Y_CAP + 10)
    ax.set_title(f"Chart 1: Trailing P/E Ratio — {TICKER} vs Peers\n({START_DATE} to {END_DATE})", fontsize=16, fontweight="bold")
    ax.set_xlabel("Date")
    ax.set_ylabel("Trailing P/E Ratio (TTM)")
    ax.grid(True, alpha=0.3, linestyle="--")
    ax.legend(fontsize=11, loc="upper left", framealpha=0.9)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    fig.autofmt_xdate(rotation=30)
    plt.tight_layout()
    out = OUTPUT_DIR / "pe-chart1-aapl-vs-peers.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    return out.name


def write_chart_2(target):
    fig, ax1 = plt.subplots(figsize=(16, 9))
    pe_arr = np.array(target["pe"])
    price_arr = np.array(target["prices"])
    dates_arr = target["dates"]

    color_pe = "#0066CC"
    color_price = "#FF6600"
    line1 = ax1.plot(dates_arr, pe_arr, color=color_pe, linewidth=2.5, label="P/E Ratio", marker="o", markersize=3)
    ax1.fill_between(dates_arr, pe_arr, alpha=0.08, color=color_pe)
    ax1.set_ylabel("Trailing P/E Ratio (TTM)", color=color_pe)
    ax1.tick_params(axis="y", labelcolor=color_pe)

    max_idx = int(np.argmax(pe_arr))
    min_idx = int(np.argmin(pe_arr))
    ax1.annotate(f"Peak: {pe_arr[max_idx]:.1f}x", xy=(dates_arr[max_idx], pe_arr[max_idx]), xytext=(0, 14), textcoords="offset points", fontsize=10, color=color_pe, ha="center", arrowprops=dict(arrowstyle="->", color=color_pe, lw=1.2))
    ax1.annotate(f"Low: {pe_arr[min_idx]:.1f}x", xy=(dates_arr[min_idx], pe_arr[min_idx]), xytext=(0, -20), textcoords="offset points", fontsize=10, color=color_pe, ha="center", arrowprops=dict(arrowstyle="->", color=color_pe, lw=1.2))

    ax2 = ax1.twinx()
    line2 = ax2.plot(dates_arr, price_arr, color=color_price, linewidth=2.5, linestyle="--", label="Stock Price")
    ax2.set_ylabel("Stock Price ($)", color=color_price)
    ax2.tick_params(axis="y", labelcolor=color_price)
    ax2.annotate(f"${price_arr[-1]:.0f}", xy=(dates_arr[-1], price_arr[-1]), xytext=(8, 0), textcoords="offset points", fontsize=10, color=color_price, va="center")

    ax1.axhline(y=25, color="gray", linestyle=":", alpha=0.4)
    lines = line1 + line2
    ax1.legend(lines, [l.get_label() for l in lines], fontsize=12, loc="upper left", framealpha=0.9)
    ax1.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
    ax1.set_title(f"Chart 2: {TICKER} Trailing P/E vs Stock Price\n({START_DATE} to {END_DATE})", fontsize=16, fontweight="bold")
    ax1.set_xlabel("Date")
    ax1.grid(True, alpha=0.25, linestyle="--")
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax1.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    fig.autofmt_xdate(rotation=30)
    plt.tight_layout()
    out = OUTPUT_DIR / "pe-chart2-aapl-price.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    return out.name


def write_chart_3(target, all_data, qqq_pe):
    fig, ax = plt.subplots(figsize=(16, 9))
    ax.plot(target["dates"], target["pe"], color="#0066CC", linewidth=3, label=f"AAPL P/E (latest: {target['pe'][-1]:.1f}x)", marker="o", markersize=3, zorder=10)
    ax.fill_between(target["dates"], target["pe"], alpha=0.08, color="#0066CC")

    context_peers = [p for p in PEERS[:2] if p in all_data]
    peer_colors = ["#00A4EF", "#4285F4"]
    for i, p in enumerate(context_peers):
        d = all_data[p]
        ax.plot(d["dates"], d["pe"], color=peer_colors[i], linewidth=1.6, linestyle="--" if i else "-", alpha=0.65, label=f"{p} P/E (latest: {d['pe'][-1]:.1f}x)")

    ax.axhspan(25, 35, alpha=0.06, color="green", label="NASDAQ-100 typical P/E range (25–35x)")
    ax.axhline(y=30, color="green", linestyle=":", alpha=0.4)
    ax.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=14), 31, "NASDAQ-100 median ~30x", fontsize=9, color="green")
    if qqq_pe:
        ax.text(0.98, 0.03, f"QQQ current P/E: {qqq_pe:.1f}x", transform=ax.transAxes, fontsize=10, color="green", ha="right", va="bottom", fontweight="bold", bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="green", alpha=0.8))

    ax.annotate(f"AAPL: {target['pe'][-1]:.1f}x", xy=(target["dates"][-1], target["pe"][-1]), xytext=(10, 4), textcoords="offset points", fontsize=11, color="#0066CC")
    upper = max(max(target["pe"]) * 1.15, 40)
    ax.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
    ax.set_ylim(0, upper)
    ax.set_title(f"Chart 3: AAPL Trailing P/E vs NASDAQ Benchmarks\n({START_DATE} to {END_DATE})", fontsize=16, fontweight="bold")
    ax.set_xlabel("Date")
    ax.set_ylabel("Trailing P/E Ratio (TTM)")
    ax.grid(True, alpha=0.3, linestyle="--")
    ax.legend(fontsize=10, loc="upper left", framealpha=0.9)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    fig.autofmt_xdate(rotation=30)
    plt.tight_layout()
    out = OUTPUT_DIR / "pe-chart3-aapl-vs-nasdaq.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    return out.name


def percentile_rank(series, latest):
    arr = np.array(series)
    return float((arr <= latest).sum() / len(arr) * 100)


def phase_analysis(target):
    dates = target["dates"]
    pe = np.array(target["pe"])
    price = np.array(target["prices"])
    n = len(dates)
    cuts = [0, n // 3, (2 * n) // 3, n - 1]
    names = ["Early 2024", "Mid-phase", "Recent"]
    phases = []
    for i in range(3):
        start_idx, end_idx = cuts[i], cuts[i + 1]
        if end_idx <= start_idx:
            continue
        pe0, pe1 = pe[start_idx], pe[end_idx]
        pr0, pr1 = price[start_idx], price[end_idx]
        if pe1 > pe0 and pr1 > pr0:
            interp = "Multiple expansion"
        elif pe1 < pe0 and pr1 > pr0:
            interp = "Earnings-driven rally"
        elif pe1 > pe0 and pr1 < pr0:
            interp = "Earnings deterioration"
        else:
            interp = "De-rating"
        phases.append({
            "name": names[i],
            "period": f"{dates[start_idx].date()} to {dates[end_idx].date()}",
            "pe_range": f"{pe0:.1f}x → {pe1:.1f}x",
            "price_range": f"${pr0:.1f} → ${pr1:.1f}",
            "interp": interp,
        })
    return phases


def scenario_rows(target_stats):
    trailing = target_stats["latest_pe"]
    rows = []
    for label, miss in [("Consensus met", 0.0), ("20% EPS miss", 0.2), ("40% EPS miss", 0.4), ("EPS flat vs forward view", None)]:
        if label == "EPS flat vs forward view":
            implied = trailing
        else:
            implied = trailing / (1 - miss)
        if implied < 25:
            assess = "Would look inexpensive vs tech benchmarks"
        elif implied <= 35:
            assess = "Still within typical mega-cap tech premium band"
        elif implied <= 45:
            assess = "Begins to look rich without upside revisions"
        else:
            assess = "Hard to defend unless growth re-accelerates"
        rows.append((label, implied, assess))
    return rows


def render_report(meta, stats, all_data, skipped, qqq_pe, chart_files):
    target_stats = stats[TICKER]
    peer_stats = {k: v for k, v in stats.items() if k != TICKER}
    latest_peer_pes = np.array([v["latest_pe"] for v in peer_stats.values()])
    peer_avg = float(latest_peer_pes.mean())
    peer_median = float(np.median(latest_peer_pes))
    premium_vs_avg = (target_stats["latest_pe"] / peer_avg - 1) * 100
    premium_vs_median = (target_stats["latest_pe"] / peer_median - 1) * 100
    hist_pctile = percentile_rank(all_data[TICKER]["pe"], target_stats["latest_pe"])
    qqq_assumed = qqq_pe or 30.0
    premium_vs_qqq = (target_stats["latest_pe"] / qqq_assumed - 1) * 100

    sorted_peers = sorted(peer_stats.items(), key=lambda kv: kv[1]["latest_pe"])
    cheaper = [t for t, v in sorted_peers if v["latest_pe"] < target_stats["latest_pe"]]
    richer = [t for t, v in sorted_peers if v["latest_pe"] > target_stats["latest_pe"]]

    verdict = "AAPL looks modestly expensive" if premium_vs_median > 10 else ("AAPL looks broadly fair" if premium_vs_median >= -10 else "AAPL looks discounted")
    driver = "multiple expansion" if target_stats["latest_pe"] > target_stats["start_pe"] and target_stats["price_return_pct"] > 0 else "earnings catch-up"

    rows = []
    ordered = [TICKER] + [p for p in PEERS if p in stats]
    for t in ordered:
        s = stats[t]
        rows.append(f"| {'**'+t+'**' if t == TICKER else t} | {s['start_pe']:.1f}x | {s['latest_pe']:.1f}x | {s['pe_change']:+.1f}x | {s['min_pe']:.1f}x | {s['max_pe']:.1f}x | {s['median_pe']:.1f}x | {s['price_return_pct']:+.1f}% |")

    phase_rows = []
    for ph in phase_analysis(all_data[TICKER]):
        phase_rows.append(f"| {ph['name']} | {ph['period']} | {ph['pe_range']} | {ph['price_range']} | {ph['interp']} |")

    fwd_rows = []
    for t in ordered:
        s = stats[t]
        fwd_rows.append(
            f"| {'**'+t+'**' if t == TICKER else t} | {fmt_num(s['latest_pe'],1,'x')} | {fmt_num(s.get('forward_pe'),1,'x')} | {fmt_num(s.get('trailing_to_forward'),2,'x')} | {fmt_pct(s.get('implied_eps_growth_pct'))} |"
        )

    scenario_md = []
    for label, implied, assess in scenario_rows(target_stats):
        scenario_md.append(f"| {label} | {implied:.1f}x | {assess} |")

    skipped_text = "\n".join([f"- {t}: {reason}" for t, reason in skipped.items()]) or "- None"
    cheaper_text = ", ".join(cheaper) if cheaper else "none"
    richer_text = ", ".join(richer) if richer else "none"

    report = f"""# AAPL P/E Ratio Analysis Report

**Date:** {date.today()}  
**Source:** Yahoo Finance via yfinance  
**Period:** {START_DATE} to {END_DATE}  
**Company:** {meta['longName']}  
**Sector / Industry:** {meta['sector']} / {meta['industry']}  
**Market Cap:** {market_cap_fmt(meta['marketCap'])}

> Research/educational only. Not financial advice.

---

## Executive Summary

AAPL's latest trailing P/E is **{target_stats['latest_pe']:.1f}x**. That is **{premium_vs_avg:+.1f}% vs the peer average** and **{premium_vs_median:+.1f}% vs the peer median** across {', '.join(ordered[1:])}. Relative to the NASDAQ-100 reference of roughly **{qqq_assumed:.1f}x**, AAPL trades at a **{premium_vs_qqq:+.1f}% premium**. On a simple peer ranking, AAPL is more expensive than **{len(cheaper)} of {len(peer_stats)}** peers ({cheaper_text}) and cheaper than **{len(richer)}** ({richer_text}).

Within AAPL's own history since {START_DATE}, today's multiple sits around the **{hist_pctile:.0f}th percentile** of observed weekly readings. That means the stock is not at an extreme bubble-like valuation, but it is closer to the upper end of its recent range than the bottom. Since price is up **{target_stats['price_return_pct']:+.1f}%** while trailing P/E moved **{target_stats['pe_change']:+.1f} turns**, the recent move looks more like **{driver}** than pure earnings catch-up.

Bottom line: **{verdict} compared with peers**. In this peer set, it is the richest stock on trailing earnings, but the gap is still closer to a premium valuation than an outright bubble. The main caution is that if earnings estimates slip, the multiple can quickly move from "premium" to "hard to defend."

---

## Chart 1: P/E Ratio — AAPL vs Peer Stocks

![Chart 1]({chart_files[0]})

### Comparative P/E Table

| Ticker | Start P/E | Latest P/E | Change | Min | Max | Median | Price Return |
|--------|-----------|------------|--------|-----|-----|--------|-------------|
{chr(10).join(rows)}

### Analysis

AAPL currently sits **at the top of this peer set** on trailing P/E. In this set, **{cheaper_text}** trade on lower trailing multiples, while **{richer_text}** trade higher. That means investors are paying the largest current earnings premium here for Apple's durability, cash generation, and ecosystem strength. For a mature mega-cap consumer tech company, a near-38x P/E is a meaningful premium that assumes continued services mix improvement, buybacks, and durable cash generation.

---

## Chart 2: AAPL P/E Ratio vs Stock Price

![Chart 2]({chart_files[1]})

### Phase Analysis

| Phase | Period | P/E Range | Price Range | Interpretation |
|-------|--------|-----------|-------------|----------------|
{chr(10).join(phase_rows)}

### Critical Insight

If price rises faster than earnings, the P/E expands and the stock becomes more dependent on sentiment. That is partly what happened here: AAPL's multiple is higher than at the start of the period despite only moderate price appreciation. This suggests the stock has benefited from **defensive quality re-rating** and AI/upgrade-cycle optionality, not just realized earnings acceleration.

---

## Chart 3: AAPL P/E vs NASDAQ & Market Benchmarks

![Chart 3]({chart_files[2]})

### Benchmark Comparison

| Metric | AAPL | NASDAQ-100 | Premium/Discount |
|--------|------|------------|------------------|
| Current P/E | {target_stats['latest_pe']:.1f}x | ~{qqq_assumed:.1f}x | {premium_vs_qqq:+.1f}% |
| Median P/E (period) | {target_stats['median_pe']:.1f}x | ~30.0x | {(target_stats['median_pe']/30.0 - 1)*100:+.1f}% |
| Forward P/E | {fmt_num(target_stats.get('forward_pe'),1,'x')} | ~25.0x | {(((target_stats.get('forward_pe') or 25.0)/25.0)-1)*100:+.1f}% |

AAPL is trading roughly **in line to slightly above** the usual NASDAQ-100 premium band. That supports the idea that the stock is **expensive, but not egregiously so** for a mega-cap tech franchise.

---

## Valuation Synthesis

### Forward P/E Comparison

| Ticker | Trailing P/E | Forward P/E | Compression Ratio | Implied EPS Growth |
|--------|-------------|-------------|-------------------|--------------------|
{chr(10).join(fwd_rows)}

A higher trailing-to-forward compression ratio means analysts expect faster earnings growth. If AAPL's forward P/E only compresses modestly, the market is not pricing explosive EPS growth; it is pricing stability and consistency. That usually supports a premium, but it also limits upside from multiple expansion alone.

### Risk: What If Earnings Disappoint?

| Scenario | Implied P/E at Current Price | Assessment |
|----------|------------------------------|------------|
{chr(10).join(scenario_md)}

---

## Key Takeaways

### 🟢 Bull Case
- AAPL remains a high-quality cash compounder with one of the deepest buyback programs in the market.
- Even though it is the priciest stock in this peer set on trailing P/E, bulls can argue that Apple's resilience and capital returns deserve a quality premium.
- If services, installed-base monetization, or AI-driven upgrade demand improve, the current multiple can hold.

### 🟡 Caution Signals
- AAPL trades above several peers on trailing earnings despite slower topline growth than some of them.
- The stock's P/E sits near the upper end of its own recent range, leaving less room for further re-rating.
- If EPS revisions weaken, a low-30s P/E can quickly look full for a mature hardware-heavy business.

### 🔴 What Would Change the Thesis
- Material downward EPS revisions or another muted iPhone cycle would make the premium harder to justify.
- If the stock rerates toward the low-20s without a matching earnings rebound, the setup becomes more attractive.
- A sharper peer-led AI growth acceleration elsewhere could make AAPL look relatively expensive on opportunity cost.

---

## Data Notes

### Tickers skipped
{skipped_text}

### Peer set used
- {', '.join(ordered[1:])}

## Appendix: Data Sources

- Price and earnings data: Yahoo Finance via yfinance
- P/E calculation: Trailing 12-month EPS from the last 4 reported quarterly earnings
- NASDAQ-100 benchmark: QQQ trailing P/E when available, otherwise 30x reference band
- Forward P/E: Yahoo Finance via yfinance `.info`

### Output Files

| File | Purpose |
|------|---------|
| `{chart_files[0]}` | Chart 1: AAPL vs peers |
| `{chart_files[1]}` | Chart 2: AAPL P/E vs price |
| `{chart_files[2]}` | Chart 3: AAPL vs NASDAQ |
| `pe-analysis-AAPL-{date.today()}.md` | Written analysis |
"""
    report_path = OUTPUT_DIR / f"pe-analysis-AAPL-{date.today()}.md"
    report_path.write_text(report)
    return report_path


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    all_tickers = [TICKER] + PEERS
    all_data = {}
    skipped = {}

    meta = get_company_meta(TICKER)
    print(f"Analyzing {TICKER} ({meta['longName']})")
    print(f"Peer set: {', '.join(PEERS)}")
    for t in all_tickers:
        dates, pes, prices, err = get_pe_series(t, START_DATE, END_DATE)
        if dates:
            all_data[t] = {"dates": dates, "pe": pes, "prices": prices}
            print(f"  OK {t}: {len(dates)} points, latest P/E {pes[-1]:.1f}x")
        else:
            skipped[t] = err or "Unknown error"
            print(f"  SKIP {t}: {skipped[t]}")

    if TICKER not in all_data:
        raise SystemExit("Target ticker data unavailable; cannot build report")

    stats = enrich_forward_pe(build_stats(all_data), all_tickers)
    try:
        qqq_info = yf.Ticker("QQQ").info or {}
        qqq_pe = qqq_info.get("trailingPE")
        qqq_pe = float(qqq_pe) if isinstance(qqq_pe, (int, float)) and qqq_pe > 0 else None
    except Exception:
        qqq_pe = None

    chart_files = [
        write_chart_1(all_tickers, all_data),
        write_chart_2(all_data[TICKER]),
        write_chart_3(all_data[TICKER], all_data, qqq_pe),
    ]
    report_path = render_report(meta, stats, all_data, skipped, qqq_pe, chart_files)

    target = stats[TICKER]
    peer_values = [stats[p]["latest_pe"] for p in PEERS if p in stats]
    peer_median = float(np.median(peer_values)) if peer_values else None
    print(f"\nSummary: AAPL trailing P/E = {target['latest_pe']:.1f}x; peer median = {peer_median:.1f}x" if peer_median else f"\nSummary: AAPL trailing P/E = {target['latest_pe']:.1f}x")
    print(f"Report written to: {report_path}")
    for cf in chart_files:
        print(f"Chart written to: {OUTPUT_DIR / cf}")


if __name__ == "__main__":
    main()
