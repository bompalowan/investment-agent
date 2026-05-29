from __future__ import annotations

from datetime import date
from pathlib import Path
import math

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

TARGET = "AMD"
PEERS = ["NVDA", "AVGO", "QCOM", "GOOGL", "TSLA"]
START_DATE = "2024-01-01"
END_DATE = date.today().isoformat()
OUTPUT_DIR = Path("/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/pe-ratio-analysis-workspace/iteration-1/eval-2-pe-vs-nasdaq/without_skill/outputs")
Y_CAP = 250
NASDAQ_TYPICAL_LOW = 25
NASDAQ_TYPICAL_HIGH = 35
NASDAQ_TYPICAL_MEDIAN = 30

plt.style.use("seaborn-v0_8-whitegrid")


def normalize_index(idx: pd.Index) -> pd.DatetimeIndex:
    dt = pd.to_datetime(idx)
    try:
        if getattr(dt, "tz", None) is not None:
            return dt.tz_localize(None)
    except TypeError:
        pass
    return pd.DatetimeIndex(dt)


def fetch_earnings_dates(stock: yf.Ticker) -> pd.DataFrame:
    data = None
    try:
        data = stock.earnings_dates
    except Exception:
        data = None
    if data is None or data.empty:
        try:
            data = stock.get_earnings_dates(limit=40)
        except Exception:
            data = None
    if data is None or data.empty:
        return pd.DataFrame()
    if "Reported EPS" not in data.columns:
        return pd.DataFrame()
    data = data.dropna(subset=["Reported EPS"]).copy()
    if data.empty:
        return pd.DataFrame()
    data.index = normalize_index(data.index)
    data = data.sort_index()
    return data


def get_pe_series(ticker: str, start: str, end: str):
    stock = yf.Ticker(ticker)
    earnings = fetch_earnings_dates(stock)
    if earnings.empty:
        return None, None, None, "no earnings data"

    reported_eps = earnings["Reported EPS"].astype(float).tolist()
    dates_eps = list(earnings.index)
    ttm_points = []
    for i in range(3, len(reported_eps)):
        ttm = float(sum(reported_eps[i - 3 : i + 1]))
        dt = pd.Timestamp(dates_eps[i])
        if ttm > 0:
            ttm_points.append((dt, ttm))

    if len(ttm_points) < 2:
        return None, None, None, "insufficient positive TTM EPS history"

    eps_df = pd.DataFrame(ttm_points, columns=["date", "ttm_eps"]).set_index("date").sort_index()
    hist = stock.history(start=start, end=end, interval="1wk", auto_adjust=False)
    if hist.empty:
        return None, None, None, "no weekly price history"

    hist.index = normalize_index(hist.index)
    pe_dates, pe_values, price_values, ttm_values = [], [], [], []
    for dt, price in hist["Close"].items():
        valid = eps_df[eps_df.index <= dt]
        if valid.empty:
            continue
        eps = float(valid.iloc[-1]["ttm_eps"])
        if eps <= 0 or pd.isna(price):
            continue
        pe_dates.append(pd.Timestamp(dt))
        pe_values.append(float(price) / eps)
        price_values.append(float(price))
        ttm_values.append(eps)

    if not pe_dates:
        return None, None, None, "no valid overlapping price/EPS dates"

    return pe_dates, pe_values, price_values, None if len(ttm_values) > 0 else "missing ttm values"


def fetch_forward_pe(ticker: str):
    try:
        value = yf.Ticker(ticker).info.get("forwardPE")
        return float(value) if value and value > 0 else None
    except Exception:
        return None


def fetch_trailing_pe(ticker: str):
    try:
        value = yf.Ticker(ticker).info.get("trailingPE")
        return float(value) if value and value > 0 else None
    except Exception:
        return None


def fmt_x(value: float | None) -> str:
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    return f"{value:.1f}x"


def fmt_pct(value: float | None) -> str:
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.1f}%"


def phase_label(pe_start: float, pe_end: float, price_start: float, price_end: float) -> str:
    pe_up = pe_end > pe_start
    price_up = price_end > price_start
    if pe_up and price_up:
        return "Multiple expansion"
    if (not pe_up) and price_up:
        return "Earnings-driven rally"
    if pe_up and (not price_up):
        return "Earnings collapse"
    return "De-rating"


def phase_rows(dates, pe_values, price_values):
    n = len(dates)
    boundaries = [0, max(1, n // 3), max(2, (2 * n) // 3), n - 1]
    rows = []
    labels = ["Phase 1", "Phase 2", "Phase 3"]
    for i in range(3):
        start_idx = boundaries[i]
        end_idx = boundaries[i + 1]
        if end_idx <= start_idx:
            continue
        rows.append({
            "phase": labels[i],
            "period": f"{pd.Timestamp(dates[start_idx]).date()} to {pd.Timestamp(dates[end_idx]).date()}",
            "pe_range": f"{pe_values[start_idx]:.1f}x → {pe_values[end_idx]:.1f}x",
            "price_range": f"${price_values[start_idx]:.2f} → ${price_values[end_idx]:.2f}",
            "interpretation": phase_label(pe_values[start_idx], pe_values[end_idx], price_values[start_idx], price_values[end_idx]),
        })
    return rows


def scenario_rows(current_price: float, trailing_pe: float, forward_pe: float | None):
    rows = []
    if forward_pe and forward_pe > 0:
        forward_eps = current_price / forward_pe
        scenarios = [
            ("Consensus met", current_price / forward_eps),
            ("20% miss", current_price / (forward_eps * 0.8)),
            ("40% miss", current_price / (forward_eps * 0.6)),
            ("EPS flat vs trailing", trailing_pe),
        ]
    else:
        scenarios = [
            ("Consensus met", trailing_pe),
            ("20% miss", trailing_pe / 0.8),
            ("40% miss", trailing_pe / 0.6),
            ("EPS flat vs trailing", trailing_pe),
        ]
    for name, implied_pe in scenarios:
        if implied_pe < 25:
            assessment = "Below typical NASDAQ growth band"
        elif implied_pe <= 35:
            assessment = "Within typical NASDAQ growth band"
        else:
            assessment = "Premium to NASDAQ benchmark"
        rows.append((name, implied_pe, assessment))
    return rows


def build_exec_summary(target_stats, qqq_pe, target_forward_pe):
    latest = target_stats["latest_pe"]
    median = target_stats["median_pe"]
    premium_base = qqq_pe if qqq_pe else NASDAQ_TYPICAL_MEDIAN
    premium_pct = ((latest / premium_base) - 1) * 100
    if latest > NASDAQ_TYPICAL_HIGH:
        valuation_context = "trading above the usual NASDAQ-100 growth band"
    elif latest < NASDAQ_TYPICAL_LOW:
        valuation_context = "trading below the usual NASDAQ-100 growth band"
    else:
        valuation_context = "trading roughly in line with the usual NASDAQ-100 growth band"

    pe_trend = target_stats["pe_change"]
    price_ret = target_stats["price_return_pct"]
    if pe_trend < 0 and price_ret > 0:
        price_driver = "AMD's price gains have been mostly earnings-led because the stock rose while the multiple compressed."
    elif pe_trend > 0 and price_ret > 0:
        price_driver = "AMD's rally has leaned on multiple expansion, so sentiment has contributed alongside earnings."
    elif pe_trend > 0 and price_ret < 0:
        price_driver = "AMD's earnings multiple has risen even as the stock fell, a warning sign that earnings expectations weakened faster than price."
    else:
        price_driver = "AMD has de-rated on both price and multiple, showing weaker market confidence over the period."

    if target_forward_pe and target_forward_pe > 0:
        compression = latest / target_forward_pe
        forward_line = f"AMD's trailing P/E of {latest:.1f}x versus forward P/E of {target_forward_pe:.1f}x implies a compression ratio of {compression:.2f}x, meaning analysts still expect earnings growth to catch up to valuation."
    else:
        forward_line = "Forward P/E was unavailable from Yahoo Finance, so the forward valuation read is lower confidence."

    return [
        f"AMD finished the period at {latest:.1f}x trailing P/E, versus a period median of {median:.1f}x, and is {premium_pct:+.1f}% relative to the current NASDAQ reference of {premium_base:.1f}x — {valuation_context}.",
        price_driver,
        forward_line,
    ]


def markdown_table(rows, headers):
    header_line = "| " + " | ".join(headers) + " |"
    divider = "|" + "|".join(["---"] * len(headers)) + "|"
    body = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([header_line, divider] + body)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    all_tickers = [TARGET] + PEERS
    all_data = {}
    skipped = {}

    for ticker in all_tickers:
        dates, pes, prices, reason = get_pe_series(ticker, START_DATE, END_DATE)
        if dates and pes and prices:
            all_data[ticker] = {"dates": dates, "pe": pes, "prices": prices}
            print(f"✓ {ticker}: {len(dates)} points, latest P/E = {pes[-1]:.1f}x")
        else:
            skipped[ticker] = reason or "unknown reason"
            print(f"✗ {ticker}: skipped ({skipped[ticker]})")

    if TARGET not in all_data:
        raise SystemExit("Target ticker AMD has no valid P/E series; cannot build report.")

    qqq_pe = fetch_trailing_pe("QQQ")
    stats = {}
    for ticker, series in all_data.items():
        pe_arr = np.array(series["pe"])
        price_arr = np.array(series["prices"])
        forward_pe = fetch_forward_pe(ticker)
        stats[ticker] = {
            "start_pe": float(pe_arr[0]),
            "latest_pe": float(pe_arr[-1]),
            "pe_change": float(pe_arr[-1] - pe_arr[0]),
            "min_pe": float(pe_arr.min()),
            "max_pe": float(pe_arr.max()),
            "avg_pe": float(pe_arr.mean()),
            "median_pe": float(np.median(pe_arr)),
            "start_price": float(price_arr[0]),
            "latest_price": float(price_arr[-1]),
            "price_return_pct": float(((price_arr[-1] / price_arr[0]) - 1) * 100),
            "forward_pe": forward_pe,
            "trailing_to_forward": float(pe_arr[-1] / forward_pe) if forward_pe else None,
        }

    comparative_rows = []
    for ticker in [TARGET] + [t for t in PEERS if t in stats]:
        s = stats[ticker]
        comparative_rows.append([
            f"**{ticker}**" if ticker == TARGET else ticker,
            f"{s['start_pe']:.1f}x",
            f"{s['latest_pe']:.1f}x",
            f"{s['pe_change']:+.1f}x",
            f"{s['min_pe']:.1f}x",
            f"{s['max_pe']:.1f}x",
            f"{s['median_pe']:.1f}x",
            fmt_pct(s['price_return_pct']),
        ])

    target = all_data[TARGET]
    target_stats = stats[TARGET]

    chart1_path = OUTPUT_DIR / "pe-chart1-amd-vs-peers.png"
    chart2_path = OUTPUT_DIR / "pe-chart2-amd-price.png"
    chart3_path = OUTPUT_DIR / "pe-chart3-amd-vs-nasdaq.png"
    stats_csv_path = OUTPUT_DIR / "amd-pe-stats.csv"
    report_path = OUTPUT_DIR / f"pe-analysis-AMD-{date.today().isoformat()}.md"

    colors = {
        "AMD": "#ED1C24",
        "NVDA": "#76B900",
        "AVGO": "#CC6600",
        "QCOM": "#3253DC",
        "GOOGL": "#4285F4",
        "TSLA": "#E31937",
    }
    default_colors = iter(["#9C27B0", "#009688", "#FF5722", "#795548"])

    fig, ax = plt.subplots(figsize=(16, 9))
    for ticker in [TARGET] + PEERS:
        if ticker not in all_data:
            continue
        series = all_data[ticker]
        is_target = ticker == TARGET
        latest = series["pe"][-1]
        color = colors.get(ticker, next(default_colors, "#607D8B"))
        ax.plot(
            series["dates"],
            [min(p, Y_CAP) for p in series["pe"]],
            label=f"{ticker} (latest: {latest:.1f}x)",
            color=color,
            linewidth=3.5 if is_target else 1.8,
            linestyle="-" if latest <= Y_CAP else "--",
            alpha=1.0 if is_target else 0.8,
            marker="o" if is_target else None,
            markersize=2.5,
            zorder=10 if is_target else 5,
        )
        ax.annotate(
            f"{latest:.0f}x",
            xy=(series["dates"][-1], min(latest, Y_CAP)),
            xytext=(10, 0),
            textcoords="offset points",
            fontsize=11,
            fontweight="bold",
            color=color,
            va="center",
        )

    ax.axhline(y=25, color="gray", linestyle=":", alpha=0.5)
    ax.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=15), 27, "S&P 500 Avg ~25x", fontsize=9, color="gray", alpha=0.7)
    ax.text(0.98, 0.97, "Values above 250x are clipped for readability", transform=ax.transAxes, fontsize=9, color="gray", ha="right", va="top", style="italic")
    ax.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
    ax.set_ylim(0, Y_CAP + 10)
    ax.set_title(f"Chart 1: Trailing P/E Ratio — AMD vs Peer Stocks\n({START_DATE} – {END_DATE})", fontsize=16, fontweight="bold", pad=15)
    ax.set_xlabel("Date", fontsize=12)
    ax.set_ylabel("Trailing P/E Ratio (TTM)", fontsize=12)
    ax.legend(fontsize=11, loc="upper left", framealpha=0.9)
    ax.grid(True, alpha=0.3, linestyle="--")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    fig.autofmt_xdate(rotation=30)
    plt.tight_layout()
    plt.savefig(chart1_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, ax1 = plt.subplots(figsize=(16, 9))
    color_pe = "#0066CC"
    color_price = "#FF6600"
    ax1.set_ylabel("Trailing P/E Ratio (TTM)", fontsize=13, color=color_pe)
    line1 = ax1.plot(target["dates"], target["pe"], color=color_pe, linewidth=2.5, label="P/E Ratio", marker="o", markersize=3, zorder=5)
    ax1.tick_params(axis="y", labelcolor=color_pe)
    ax1.fill_between(target["dates"], target["pe"], alpha=0.08, color=color_pe)
    pe_arr = np.array(target["pe"])
    dates_arr = target["dates"]
    max_idx = int(np.argmax(pe_arr))
    min_idx = int(np.argmin(pe_arr))
    ax1.annotate(f"Peak: {pe_arr[max_idx]:.1f}x", xy=(dates_arr[max_idx], pe_arr[max_idx]), xytext=(0, 15), textcoords="offset points", fontsize=10, fontweight="bold", color=color_pe, ha="center", arrowprops=dict(arrowstyle="->", color=color_pe, lw=1.5))
    ax1.annotate(f"Low: {pe_arr[min_idx]:.1f}x", xy=(dates_arr[min_idx], pe_arr[min_idx]), xytext=(0, -20), textcoords="offset points", fontsize=10, fontweight="bold", color=color_pe, ha="center", arrowprops=dict(arrowstyle="->", color=color_pe, lw=1.5))
    ax2 = ax1.twinx()
    ax2.set_ylabel("Stock Price ($)", fontsize=13, color=color_price)
    line2 = ax2.plot(target["dates"], target["prices"], color=color_price, linewidth=2.5, label="Stock Price", linestyle="--", zorder=4)
    ax2.tick_params(axis="y", labelcolor=color_price)
    ax2.annotate(f"${target['prices'][-1]:.0f}", xy=(target["dates"][-1], target["prices"][-1]), xytext=(10, 0), textcoords="offset points", fontsize=11, fontweight="bold", color=color_price, va="center")
    ax1.axhline(y=25, color="gray", linestyle=":", alpha=0.4)
    ax1.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=15), 27, "Market Avg ~25x", fontsize=9, color="gray", alpha=0.6)
    lines = line1 + line2
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, fontsize=12, loc="upper left", framealpha=0.9)
    ax1.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
    ax1.set_title(f"Chart 2: AMD — Trailing P/E Ratio vs Stock Price\n({START_DATE} – {END_DATE})", fontsize=16, fontweight="bold", pad=15)
    ax1.set_xlabel("Date", fontsize=12)
    ax1.grid(True, alpha=0.2, linestyle="--")
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax1.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    fig.autofmt_xdate(rotation=30)
    plt.tight_layout()
    plt.savefig(chart2_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(16, 9))
    ax.plot(target["dates"], target["pe"], color="#0066CC", linewidth=3, label=f"AMD P/E (latest: {target['pe'][-1]:.1f}x)", marker="o", markersize=3, zorder=10)
    ax.fill_between(target["dates"], target["pe"], alpha=0.08, color="#0066CC")
    context_peers = [p for p in ["NVDA", "AVGO"] if p in all_data]
    for i, peer in enumerate(context_peers):
        series = all_data[peer]
        ax.plot(series["dates"], series["pe"], color=["#76B900", "#CC6600"][i], linewidth=1.5, label=f"{peer} P/E (latest: {series['pe'][-1]:.1f}x)", alpha=0.6, zorder=3, linestyle="--" if i == 1 else "-")
    ax.axhspan(NASDAQ_TYPICAL_LOW, NASDAQ_TYPICAL_HIGH, alpha=0.06, color="green", label="NASDAQ-100 typical P/E range (25–35x)")
    ax.axhline(y=NASDAQ_TYPICAL_MEDIAN, color="green", linestyle=":", alpha=0.4)
    ax.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=15), NASDAQ_TYPICAL_MEDIAN + 1, "NASDAQ-100 median ~30x", fontsize=9, color="green", alpha=0.7)
    if qqq_pe:
        ax.text(0.98, 0.03, f"QQQ current trailing P/E: {qqq_pe:.1f}x", transform=ax.transAxes, fontsize=10, color="green", ha="right", va="bottom", fontweight="bold", bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="green", alpha=0.8))
    ax.annotate(f"AMD: {target['pe'][-1]:.1f}x", xy=(target["dates"][-1], target["pe"][-1]), xytext=(10, 5), textcoords="offset points", fontsize=12, fontweight="bold", color="#0066CC", va="center")
    ax.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
    ax.set_ylim(0, max(max(target["pe"]) * 1.15, NASDAQ_TYPICAL_HIGH + 5))
    ax.set_title(f"Chart 3: AMD Trailing P/E vs NASDAQ & Market Benchmarks\n({START_DATE} – {END_DATE})", fontsize=16, fontweight="bold", pad=15)
    ax.set_xlabel("Date", fontsize=12)
    ax.set_ylabel("Trailing P/E Ratio (TTM)", fontsize=12)
    ax.legend(fontsize=10, loc="upper left", framealpha=0.9)
    ax.grid(True, alpha=0.3, linestyle="--")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    fig.autofmt_xdate(rotation=30)
    plt.tight_layout()
    plt.savefig(chart3_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    stats_df = pd.DataFrame.from_dict(stats, orient="index").reset_index().rename(columns={"index": "ticker"})
    stats_df.to_csv(stats_csv_path, index=False)

    phase_analysis = phase_rows(target["dates"], target["pe"], target["prices"])
    phase_table = markdown_table(
        [[row["phase"], row["period"], row["pe_range"], row["price_range"], row["interpretation"]] for row in phase_analysis],
        ["Phase", "Period", "P/E Range", "Price Range", "Interpretation"],
    )

    target_forward_pe = target_stats["forward_pe"]
    qqq_ref = qqq_pe if qqq_pe else NASDAQ_TYPICAL_MEDIAN
    benchmark_rows = [
        ["Current P/E", f"{target_stats['latest_pe']:.1f}x", fmt_x(qqq_ref), fmt_pct(((target_stats['latest_pe'] / qqq_ref) - 1) * 100)],
        ["Median P/E", f"{target_stats['median_pe']:.1f}x", f"{NASDAQ_TYPICAL_MEDIAN:.1f}x", fmt_pct(((target_stats['median_pe'] / NASDAQ_TYPICAL_MEDIAN) - 1) * 100)],
        ["Forward P/E", fmt_x(target_forward_pe), "~25.0x", fmt_pct(((target_forward_pe / 25) - 1) * 100) if target_forward_pe else "N/A"],
    ]
    benchmark_table = markdown_table(benchmark_rows, ["Metric", "AMD", "NASDAQ-100", "Premium/Discount"])

    forward_rows = []
    for ticker in [TARGET] + [t for t in PEERS if t in stats]:
        s = stats[ticker]
        implied_growth = None
        if s["trailing_to_forward"]:
            implied_growth = (s["trailing_to_forward"] - 1) * 100
        forward_rows.append([
            f"**{ticker}**" if ticker == TARGET else ticker,
            fmt_x(s["latest_pe"]),
            fmt_x(s["forward_pe"]),
            f"{s['trailing_to_forward']:.2f}x" if s["trailing_to_forward"] else "N/A",
            fmt_pct(implied_growth) if implied_growth is not None else "N/A",
        ])
    forward_table = markdown_table(forward_rows, ["Ticker", "Trailing P/E", "Forward P/E", "Compression Ratio", "Implied EPS Growth"])

    scenario_table = markdown_table(
        [[name, f"{value:.1f}x", assessment] for name, value, assessment in scenario_rows(target_stats["latest_price"], target_stats["latest_pe"], target_forward_pe)],
        ["Scenario", "Implied P/E at Current Price", "Assessment"],
    )

    summary_lines = build_exec_summary(target_stats, qqq_pe, target_forward_pe)
    comparative_table = markdown_table(comparative_rows, ["Ticker", "Start P/E", "Latest P/E", "Change", "Min", "Max", "Median", "Price Return"])

    skipped_lines = "\n".join([f"- {ticker}: {reason}" for ticker, reason in skipped.items()]) if skipped else "- None"

    report = f"""# AMD P/E Ratio Analysis Report

**Date:** {date.today().isoformat()}  
**Source:** Yahoo Finance via yfinance  
**Period:** {START_DATE} – {END_DATE}

> Research/educational only. Not financial advice.

---

## Executive Summary

{summary_lines[0]}

{summary_lines[1]}

{summary_lines[2]}

---

## Chart 1: P/E Ratio — AMD vs Peer Stocks

![Chart 1](./{chart1_path.name})

### Comparative P/E Table

{comparative_table}

### Analysis

AMD sits between premium AI leaders and more mature semiconductor multiples: richer than classic value ranges, but still generally below the most aggressive AI names when NVIDIA expands. Relative to semiconductor peers, AMD has shown a growth-style multiple profile rather than a deep-value cyclical profile.

Peers matter because semis are cyclical. A low multiple can mark peak earnings, while a higher multiple can reflect an earnings trough or the market discounting the next upcycle. That makes AMD's comparison to both NVDA/AVGO and the NASDAQ reference band more informative than any single absolute P/E snapshot.

---

## Chart 2: AMD P/E Ratio vs Stock Price

![Chart 2](./{chart2_path.name})

### Phase Analysis

{phase_table}

### Critical Insight

The best historical entry windows in this sample were the periods when AMD's price held up or rose while the trailing P/E compressed. That pattern suggests earnings were catching up to the stock, which is typically healthier than a rally powered purely by multiple expansion.

---

## Chart 3: AMD P/E vs NASDAQ & Market Benchmarks

![Chart 3](./{chart3_path.name})

### Benchmark Comparison

{benchmark_table}

AMD should be thought of as a premium NASDAQ growth name, but not automatically an extreme outlier. When its trailing P/E moves materially above the 25–35x NASDAQ-100 band, investors are paying for execution plus future AI/server growth. When it trades back into that band, valuation risk is less demanding.

---

## Valuation Synthesis

### Forward P/E Comparison

{forward_table}

### Risk: What If Earnings Disappoint?

{scenario_table}

---

## Key Takeaways

### 🟢 Bull Case
- AMD still has room for earnings to catch up if data-center, AI accelerator, and server CPU growth sustain.
- If forward P/E remains notably below trailing P/E, consensus still expects material EPS expansion.
- Pullbacks toward the NASDAQ 25–35x band can create more balanced entry setups than buying after sharp re-rating spikes.

### 🟡 Caution Signals
- Semiconductor multiples are cyclical; trailing P/E can look deceptively low or high depending on where earnings are in the cycle.
- If AMD's price rises mainly because the multiple expands rather than earnings improve, the setup becomes more sentiment-dependent.
- A premium to NASDAQ is justified only if AMD keeps converting AI enthusiasm into sustained earnings growth.

### 🔴 What Would Change the Thesis
- Meaningful forward EPS cuts would quickly make AMD look expensive versus both semis and the NASDAQ band.
- Market share losses in GPUs or server CPUs would undermine the premium-growth case.
- If the stock remains far above the NASDAQ benchmark band while revisions flatten, downside from de-rating increases.

---

## Exclusions / Data Notes

{skipped_lines}

---

## Appendix: Data Sources

- Price & earnings data: Yahoo Finance via yfinance (weekly prices, reported quarterly EPS)
- P/E calculation: current weekly close divided by trailing 12-month EPS from the latest four reported quarters
- NASDAQ benchmark: QQQ trailing P/E from Yahoo Finance when available; otherwise 25–35x reference band
- Forward P/E: Yahoo Finance company info

### Output Files

| File | Path |
|---|---|
| Chart 1 | `{chart1_path.name}` |
| Chart 2 | `{chart2_path.name}` |
| Chart 3 | `{chart3_path.name}` |
| Stats CSV | `{stats_csv_path.name}` |
| Report | `{report_path.name}` |
"""

    report_path.write_text(report)
    print(f"Saved report to {report_path}")
    print(f"Saved stats to {stats_csv_path}")


if __name__ == "__main__":
    main()
