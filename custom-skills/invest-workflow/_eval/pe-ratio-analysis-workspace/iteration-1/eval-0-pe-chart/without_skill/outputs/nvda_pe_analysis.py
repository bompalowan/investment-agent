from __future__ import annotations

from datetime import datetime
from pathlib import Path
import itertools
import math

import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf


OUTPUT_DIR = Path('/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/pe-ratio-analysis-workspace/iteration-1/eval-0-pe-chart/without_skill/outputs')
TICKER = 'NVDA'
PEERS = ['AMD', 'AVGO', 'GOOGL', 'TSLA', 'QCOM']
START_DATE = '2024-01-01'
END_DATE = datetime.now().strftime('%Y-%m-%d')
Y_CAP = 250


def get_pe_series(ticker: str, start: str, end: str):
    stock = yf.Ticker(ticker)
    ed = stock.earnings_dates
    if ed is None or ed.empty or 'Reported EPS' not in ed.columns:
        return None, None, None, None

    ed = ed.dropna(subset=['Reported EPS']).sort_index(ascending=True).copy()
    ed.index = pd.to_datetime(ed.index).tz_localize(None)
    reported_eps = ed['Reported EPS'].astype(float).values
    dates_eps = ed.index.to_list()

    ttm_eps_points = []
    for i in range(3, len(reported_eps)):
        ttm = float(np.sum(reported_eps[i - 3:i + 1]))
        if ttm > 0:
            ttm_eps_points.append((pd.Timestamp(dates_eps[i]), ttm))

    if len(ttm_eps_points) < 2:
        return None, None, None, None

    eps_df = pd.DataFrame(ttm_eps_points, columns=['date', 'ttm_eps']).set_index('date').sort_index()
    hist = stock.history(start=start, end=end, interval='1wk', auto_adjust=False)
    if hist.empty:
        return None, None, None, None

    price_dates = pd.to_datetime(hist.index).tz_localize(None)
    prices = hist['Close'].astype(float).values

    pe_dates, pe_values, price_values, eps_values = [], [], [], []
    for dt, price in zip(price_dates, prices):
        valid = eps_df[eps_df.index <= dt]
        if valid.empty:
            continue
        eps = float(valid.iloc[-1]['ttm_eps'])
        if eps <= 0 or not np.isfinite(price):
            continue
        pe_dates.append(pd.Timestamp(dt))
        pe_values.append(float(price / eps))
        price_values.append(float(price))
        eps_values.append(eps)

    if not pe_dates:
        return None, None, None, None

    return pe_dates, pe_values, price_values, eps_values


def classify_phase(pe_start: float, pe_end: float, price_start: float, price_end: float) -> str:
    pe_delta = pe_end - pe_start
    price_delta = price_end - price_start
    if pe_delta < 0 and price_delta > 0:
        return 'Earnings-driven rally'
    if pe_delta > 0 and price_delta > 0:
        return 'Multiple expansion'
    if pe_delta > 0 and price_delta < 0:
        return 'Earnings collapse risk'
    if pe_delta < 0 and price_delta < 0:
        return 'De-rating'
    return 'Mixed / proportional move'


def pe_band_assessment(pe_value: float) -> str:
    if pe_value < 10:
        return 'Deep value / distressed'
    if pe_value < 15:
        return 'Value'
    if pe_value < 25:
        return 'Fair value'
    if pe_value < 40:
        return 'Growth premium'
    if pe_value < 75:
        return 'High growth'
    if pe_value < 150:
        return 'Hyper growth / speculative'
    return 'Narrative-driven / very extended'


def pct(a: float, b: float) -> float:
    if a == 0:
        return math.nan
    return ((b / a) - 1.0) * 100.0


def fmt(x, suffix='x', digits=1):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return 'n/a'
    return f'{x:.{digits}f}{suffix}'


def fmt_pct(x):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return 'n/a'
    return f'{x:+.1f}%'


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    all_tickers = [TICKER] + PEERS
    all_data = {}
    stats = {}
    info_cache = {}
    skipped = []

    for t in all_tickers:
        dates, pes, prices, eps_values = get_pe_series(t, START_DATE, END_DATE)
        if dates:
            all_data[t] = {
                'dates': dates,
                'pe': pes,
                'prices': prices,
                'eps': eps_values,
            }
        else:
            skipped.append((t, 'No usable positive trailing EPS history or price history'))

    if TICKER not in all_data:
        raise RuntimeError(f'Could not build a P/E series for {TICKER}')

    for t, d in all_data.items():
        pe_arr = np.array(d['pe'], dtype=float)
        price_arr = np.array(d['prices'], dtype=float)
        stats[t] = {
            'latest_pe': float(pe_arr[-1]),
            'start_pe': float(pe_arr[0]),
            'pe_change': float(pe_arr[-1] - pe_arr[0]),
            'min_pe': float(pe_arr.min()),
            'max_pe': float(pe_arr.max()),
            'avg_pe': float(pe_arr.mean()),
            'median_pe': float(np.median(pe_arr)),
            'latest_price': float(price_arr[-1]),
            'start_price': float(price_arr[0]),
            'price_return_pct': float(pct(price_arr[0], price_arr[-1])),
            'latest_ttm_eps': float(d['eps'][-1]),
        }
        try:
            info = yf.Ticker(t).info
        except Exception:
            info = {}
        info_cache[t] = info
        stats[t]['forward_pe'] = info.get('forwardPE')
        fp = stats[t]['forward_pe']
        stats[t]['trailing_to_forward'] = (
            float(stats[t]['latest_pe'] / fp) if fp and fp > 0 else None
        )

    target = all_data[TICKER]
    target_stats = stats[TICKER]
    qqq_pe = None
    try:
        qqq_pe = yf.Ticker('QQQ').info.get('trailingPE')
    except Exception:
        pass

    colors = {
        'NVDA': '#76B900',
        'AMD': '#ED1C24',
        'AVGO': '#CC6600',
        'GOOGL': '#4285F4',
        'TSLA': '#E31937',
        'QCOM': '#3253DC',
    }
    default_colors = itertools.cycle(['#E91E63', '#9C27B0', '#009688', '#FF5722', '#795548'])

    # Chart 1
    fig, ax = plt.subplots(figsize=(16, 9))
    any_capped = False
    for t in all_tickers:
        if t not in all_data:
            continue
        d = all_data[t]
        is_target = t == TICKER
        lw = 3.5 if is_target else 1.8
        color = colors.get(t, next(default_colors))
        latest = d['pe'][-1]
        pes_clipped = [min(p, Y_CAP) for p in d['pe']]
        if latest > Y_CAP:
            any_capped = True
        label = f"{t} (latest: {latest:.1f}x)"
        if latest > Y_CAP:
            label += ' ↑'
        ax.plot(
            d['dates'],
            pes_clipped,
            label=label,
            color=color,
            linewidth=lw,
            linestyle='-' if is_target else ('--' if latest > Y_CAP else '-'),
            alpha=1.0 if is_target else 0.82,
            marker='o' if is_target else None,
            markersize=2.5,
            zorder=10 if is_target else 5,
        )
        ax.annotate(
            f'{latest:.0f}x',
            xy=(d['dates'][-1], min(latest, Y_CAP)),
            xytext=(10, 0),
            textcoords='offset points',
            fontsize=11,
            fontweight='bold',
            color=color,
            va='center',
        )

    ax.axhline(y=25, color='gray', linestyle=':', alpha=0.5)
    ax.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=15), 27, 'S&P 500 Avg ~25x', fontsize=9, color='gray', alpha=0.7)
    if any_capped:
        ax.text(0.98, 0.97, '↑ = values exceed chart scale (capped at 250x)', transform=ax.transAxes, fontsize=9, color='gray', ha='right', va='top', style='italic')
    ax.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
    ax.set_ylim(0, Y_CAP + 10)
    ax.set_title(f'Chart 1: Trailing P/E Ratio — {TICKER} vs Peer Stocks\n({START_DATE} – {END_DATE})', fontsize=16, fontweight='bold', pad=15)
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Trailing P/E Ratio (TTM)', fontsize=12)
    ax.legend(fontsize=11, loc='upper left', framealpha=0.9)
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    fig.autofmt_xdate(rotation=30)
    plt.tight_layout()
    chart1 = OUTPUT_DIR / 'pe-chart1-nvda-vs-peers.png'
    plt.savefig(chart1, dpi=150, bbox_inches='tight')
    plt.close()

    # Chart 2
    fig, ax1 = plt.subplots(figsize=(16, 9))
    color_pe = '#0066CC'
    ax1.set_ylabel('Trailing P/E Ratio (TTM)', fontsize=13, color=color_pe)
    line1 = ax1.plot(target['dates'], target['pe'], color=color_pe, linewidth=2.5, label='P/E Ratio', marker='o', markersize=3, zorder=5)
    ax1.tick_params(axis='y', labelcolor=color_pe)
    ax1.fill_between(target['dates'], target['pe'], alpha=0.08, color=color_pe)
    pe_arr = np.array(target['pe'])
    dates_arr = np.array(target['dates'], dtype='datetime64[ns]')
    max_idx = int(np.argmax(pe_arr))
    min_idx = int(np.argmin(pe_arr))
    ax1.annotate(f"Peak: {pe_arr[max_idx]:.1f}x", xy=(pd.Timestamp(dates_arr[max_idx]), pe_arr[max_idx]), xytext=(0, 15), textcoords='offset points', fontsize=10, fontweight='bold', color=color_pe, ha='center', arrowprops=dict(arrowstyle='->', color=color_pe, lw=1.5))
    ax1.annotate(f"Low: {pe_arr[min_idx]:.1f}x", xy=(pd.Timestamp(dates_arr[min_idx]), pe_arr[min_idx]), xytext=(0, -20), textcoords='offset points', fontsize=10, fontweight='bold', color=color_pe, ha='center', arrowprops=dict(arrowstyle='->', color=color_pe, lw=1.5))
    ax2 = ax1.twinx()
    color_price = '#FF6600'
    ax2.set_ylabel('Stock Price ($)', fontsize=13, color=color_price)
    line2 = ax2.plot(target['dates'], target['prices'], color=color_price, linewidth=2.5, label='Stock Price', linestyle='--', zorder=4)
    ax2.tick_params(axis='y', labelcolor=color_price)
    ax2.annotate(f"${target['prices'][-1]:.0f}", xy=(target['dates'][-1], target['prices'][-1]), xytext=(10, 0), textcoords='offset points', fontsize=11, fontweight='bold', color=color_price, va='center')
    ax1.axhline(y=25, color='gray', linestyle=':', alpha=0.4)
    ax1.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=15), 27, 'Market Avg ~25x', fontsize=9, color='gray', alpha=0.6)
    lines = line1 + line2
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, fontsize=12, loc='upper left', framealpha=0.9)
    ax1.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
    ax1.set_title(f'Chart 2: {TICKER} — Trailing P/E Ratio vs Stock Price\n({START_DATE} – {END_DATE})', fontsize=16, fontweight='bold', pad=15)
    ax1.set_xlabel('Date', fontsize=12)
    ax1.grid(True, alpha=0.2, linestyle='--')
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
    ax1.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    fig.autofmt_xdate(rotation=30)
    plt.tight_layout()
    chart2 = OUTPUT_DIR / 'pe-chart2-nvda-price.png'
    plt.savefig(chart2, dpi=150, bbox_inches='tight')
    plt.close()

    # Chart 3
    fig, ax = plt.subplots(figsize=(16, 9))
    ax.plot(target['dates'], target['pe'], color='#0066CC', linewidth=3, label=f"{TICKER} P/E (latest: {target['pe'][-1]:.1f}x)", marker='o', markersize=3, zorder=10)
    ax.fill_between(target['dates'], target['pe'], alpha=0.08, color='#0066CC')
    context_peers = [p for p in PEERS[:2] if p in all_data]
    peer_colors = ['#ED1C24', '#CC6600']
    for i, p in enumerate(context_peers):
        d = all_data[p]
        ax.plot(d['dates'], d['pe'], color=peer_colors[i], linewidth=1.5, label=f"{p} P/E (latest: {d['pe'][-1]:.1f}x)", alpha=0.65, zorder=3, linestyle='--' if i == 1 else '-')
    ax.axhspan(25, 35, alpha=0.06, color='green', label='NASDAQ-100 typical P/E range (25–35x)')
    ax.axhline(y=30, color='green', linestyle=':', alpha=0.4)
    ax.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=15), 31, 'NASDAQ-100 median ~30x', fontsize=9, color='green', alpha=0.7)
    if qqq_pe:
        ax.text(0.98, 0.03, f'QQQ current P/E: {qqq_pe:.1f}x', transform=ax.transAxes, fontsize=10, color='green', ha='right', va='bottom', fontweight='bold', bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='green', alpha=0.8))
    ax.annotate(f"{TICKER}: {target['pe'][-1]:.1f}x", xy=(target['dates'][-1], target['pe'][-1]), xytext=(10, 5), textcoords='offset points', fontsize=12, fontweight='bold', color='#0066CC', va='center')
    ax.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
    ax.set_ylim(0, max(target['pe']) * 1.18)
    ax.set_title(f'Chart 3: {TICKER} Trailing P/E vs NASDAQ & Market Benchmarks\n({START_DATE} – {END_DATE})', fontsize=16, fontweight='bold', pad=15)
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Trailing P/E Ratio (TTM)', fontsize=12)
    ax.legend(fontsize=10, loc='upper left', framealpha=0.9)
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    fig.autofmt_xdate(rotation=30)
    plt.tight_layout()
    chart3 = OUTPUT_DIR / 'pe-chart3-nvda-vs-nasdaq.png'
    plt.savefig(chart3, dpi=150, bbox_inches='tight')
    plt.close()

    # Stats CSV
    stats_df = pd.DataFrame.from_dict(stats, orient='index').reset_index().rename(columns={'index': 'ticker'})
    stats_df.to_csv(OUTPUT_DIR / 'nvda-pe-stats.csv', index=False)

    target_dates = pd.to_datetime(target['dates'])
    n = len(target_dates)
    cuts = [0, n // 3, (2 * n) // 3, n - 1]
    phases = []
    for i in range(3):
        start_idx = cuts[i]
        end_idx = cuts[i + 1] if i < 2 else cuts[i + 1]
        if end_idx <= start_idx:
            continue
        pe_start = target['pe'][start_idx]
        pe_end = target['pe'][end_idx]
        price_start = target['prices'][start_idx]
        price_end = target['prices'][end_idx]
        phases.append({
            'name': f'Phase {i + 1}',
            'period': f"{target_dates[start_idx].date()} to {target_dates[end_idx].date()}",
            'pe_range': f"{pe_start:.1f}x → {pe_end:.1f}x",
            'price_range': f"${price_start:.2f} → ${price_end:.2f}",
            'interpretation': classify_phase(pe_start, pe_end, price_start, price_end),
        })

    latest_pe = target_stats['latest_pe']
    median_pe = target_stats['median_pe']
    forward_pe = target_stats['forward_pe']
    compression_ratio = target_stats['trailing_to_forward']
    premium_to_qqq = ((latest_pe / qqq_pe) - 1) * 100 if qqq_pe else None
    median_premium_to_band = ((median_pe / 30.0) - 1) * 100
    forward_premium_to_band = ((forward_pe / 25.0) - 1) * 100 if forward_pe else None

    implied_forward_eps = target_stats['latest_price'] / forward_pe if forward_pe and forward_pe > 0 else None
    scenarios = []
    if implied_forward_eps:
        scenario_eps = {
            'Consensus met': implied_forward_eps,
            '20% miss': implied_forward_eps * 0.8,
            '40% miss': implied_forward_eps * 0.6,
            'EPS flat': target_stats['latest_ttm_eps'],
        }
        for name, eps in scenario_eps.items():
            pe_val = target_stats['latest_price'] / eps if eps > 0 else None
            scenarios.append({
                'name': name,
                'pe': pe_val,
                'assessment': pe_band_assessment(pe_val) if pe_val else 'n/a',
            })

    latest_data_date = str(pd.Timestamp(target['dates'][-1]).date())
    current_price = target_stats['latest_price']
    price_return = target_stats['price_return_pct']

    high_peers = sorted(
        [(t, stats[t]['latest_pe']) for t in PEERS if t in stats],
        key=lambda x: x[1],
        reverse=True,
    )
    low_peers = sorted(
        [(t, stats[t]['latest_pe']) for t in PEERS if t in stats],
        key=lambda x: x[1],
    )
    highest_peer = high_peers[0] if high_peers else None
    lowest_peer = low_peers[0] if low_peers else None

    executive_summary = [
        f"NVDA's weekly trailing P/E finished at {latest_pe:.1f}x versus a peer median of {np.median([stats[p]['latest_pe'] for p in PEERS if p in stats]):.1f}x across AMD, AVGO, GOOGL, TSLA, and QCOM. That places Nvidia above semiconductor-style peers such as QCOM ({stats.get('QCOM', {}).get('latest_pe', float('nan')):.1f}x) and GOOGL ({stats.get('GOOGL', {}).get('latest_pe', float('nan')):.1f}x), but far below the most narrative-driven name in the group, TSLA ({stats.get('TSLA', {}).get('latest_pe', float('nan')):.1f}x).",
        f"Since {START_DATE}, NVDA's stock price rose {price_return:.1f}% while its trailing P/E moved {target_stats['pe_change']:+.1f} turns. That combination points to a rally that has been supported by both price appreciation and still-strong earnings growth, but with a valuation premium that remains materially above the 25–35x NASDAQ-100 reference band.",
        f"Forward valuation tempers the headline multiple: Yahoo Finance shows NVDA at {forward_pe:.1f}x forward earnings, implying a trailing-to-forward compression ratio of {compression_ratio:.2f}x. In plain English, the market still expects earnings to grow fast enough to cut the current multiple roughly in half, which is bullish if execution holds and painful if growth slows.",
    ]

    md = []
    md.append(f'# {TICKER} P/E Ratio Analysis Report\n')
    md.append(f"**Date:** {datetime.now().strftime('%Y-%m-%d')} | **Source:** Yahoo Finance via yfinance | **Period:** {START_DATE} – {END_DATE} | **Data date:** {latest_data_date}\n")
    md.append('> *Research/educational only. Not financial advice.*\n')
    md.append('---\n')
    md.append('## Executive Summary\n')
    for para in executive_summary:
        md.append(para + '\n')
    md.append('---\n')
    md.append(f'## Chart 1: P/E Ratio — {TICKER} vs Peer Stocks\n')
    md.append('![Chart 1](pe-chart1-nvda-vs-peers.png)\n')
    md.append('### Comparative P/E Table\n')
    md.append('| Ticker | Start P/E | Latest P/E | Change | Min | Max | Median | Price Return |\n')
    md.append('|--------|-----------|------------|--------|-----|-----|--------|-------------|\n')
    for t in [TICKER] + PEERS:
        if t not in stats:
            continue
        s = stats[t]
        name = f'**{t}**' if t == TICKER else t
        md.append(f"| {name} | {s['start_pe']:.1f}x | {s['latest_pe']:.1f}x | {s['pe_change']:+.1f}x | {s['min_pe']:.1f}x | {s['max_pe']:.1f}x | {s['median_pe']:.1f}x | {s['price_return_pct']:+.1f}% |\n")
    md.append('\n### Analysis\n')
    md.append(f"NVDA currently screens as a **{pe_band_assessment(latest_pe)}** multiple. Among the selected peers, the richest current multiple is {highest_peer[0]} at {highest_peer[1]:.1f}x and the cheapest is {lowest_peer[0]} at {lowest_peer[1]:.1f}x. Nvidia sits in the upper half of the group, reflecting stronger AI-linked growth expectations than mature peers like QCOM and GOOGL, but it is not the most extreme name in the basket.\n")
    md.append(f"The big visual tell on Chart 1 is that NVDA has mostly traded above the 25x broad-market reference line for the whole sample, which is normal for a dominant growth franchise but still signals that a lot of execution is priced in. TSLA and AMD show how quickly peer comparisons can become distorted when current earnings are thin; that is why relative ranking matters more than any single headline multiple.\n")
    md.append('---\n')
    md.append(f'## Chart 2: {TICKER} P/E Ratio vs Stock Price\n')
    md.append('![Chart 2](pe-chart2-nvda-price.png)\n')
    md.append('### Phase Analysis\n')
    md.append('| Phase | Period | P/E Range | Price Range | Interpretation |\n')
    md.append('|-------|--------|-----------|-------------|----------------|\n')
    for phase in phases:
        md.append(f"| {phase['name']} | {phase['period']} | {phase['pe_range']} | {phase['price_range']} | {phase['interpretation']} |\n")
    md.append('\n### Critical Insight\n')
    latest_vs_median = 'below' if latest_pe < median_pe else 'above'
    md.append(f"NVDA peaked at {target_stats['max_pe']:.1f}x and troughed at {target_stats['min_pe']:.1f}x during the analysis window. The latest reading of {latest_pe:.1f}x is {latest_vs_median} the median of {median_pe:.1f}x, which means the stock is trading at a less demanding multiple than it did through much of the sample. Still, the current multiple remains well above the broad-market baseline, so upside still depends heavily on sustained earnings execution. If the next few quarters keep compounding EPS, further upside can occur even without major multiple expansion.\n")
    md.append('---\n')
    md.append(f'## Chart 3: {TICKER} P/E vs NASDAQ & Market Benchmarks\n')
    md.append('![Chart 3](pe-chart3-nvda-vs-nasdaq.png)\n')
    md.append('### Benchmark Comparison\n')
    md.append('| Metric | NVDA | NASDAQ-100 | Premium/Discount |\n')
    md.append('|--------|------|------------|------------------|\n')
    md.append(f"| Current P/E | {latest_pe:.1f}x | ~{qqq_pe:.1f}x | {premium_to_qqq:+.1f}% |\n" if qqq_pe else f"| Current P/E | {latest_pe:.1f}x | ~n/a | n/a |\n")
    md.append(f"| Median P/E | {median_pe:.1f}x | ~30.0x | {median_premium_to_band:+.1f}% |\n")
    md.append(f"| Forward P/E | {forward_pe:.1f}x | ~25.0x | {forward_premium_to_band:+.1f}% |\n" if forward_pe else '| Forward P/E | n/a | ~25.0x | n/a |\n')
    md.append('\n')
    if qqq_pe:
        md.append(f"Relative to the QQQ trailing P/E of roughly {qqq_pe:.1f}x, NVDA still commands a premium of about {premium_to_qqq:.1f}%. That premium is understandable given Nvidia's revenue growth profile and AI positioning, but it also means the stock has less room for disappointment than the average NASDAQ-100 constituent.\n")
    else:
        md.append('Relative benchmark context uses the 25–35x NASDAQ-100 band because ETF-level historical P/E series are not available from earnings_dates.\n')
    md.append('---\n')
    md.append('## Valuation Synthesis\n')
    md.append('### Forward P/E Comparison\n')
    md.append('| Ticker | Trailing P/E | Forward P/E | Compression Ratio | Implied EPS Growth |\n')
    md.append('|--------|-------------:|------------:|------------------:|-------------------:|\n')
    for t in [TICKER] + PEERS:
        if t not in stats:
            continue
        s = stats[t]
        growth_text = 'n/a'
        if s['trailing_to_forward'] and s['trailing_to_forward'] > 0:
            implied_growth = max((s['latest_pe'] / s['forward_pe']) - 1, -0.99) * 100 if s['forward_pe'] else None
            growth_text = f"~{implied_growth:.0f}%"
        md.append(f"| {'**' + t + '**' if t == TICKER else t} | {fmt(s['latest_pe'])} | {fmt(s['forward_pe'])} | {fmt(s['trailing_to_forward'], suffix='x', digits=2)} | {growth_text} |\n")
    md.append('\n### Risk: What If Earnings Disappoint?\n')
    md.append('| Scenario | Implied P/E at Current Price | Assessment |\n')
    md.append('|----------|-----------------------------|------------|\n')
    for sc in scenarios:
        md.append(f"| {sc['name']} | {fmt(sc['pe'])} | {sc['assessment']} |\n")
    md.append('\n')
    md.append(f"At today's price of about ${current_price:.2f}, NVDA already discounts a strong earnings path. Consensus is asking the multiple to compress from {latest_pe:.1f}x to roughly {forward_pe:.1f}x, which only works if EPS ramps as expected. A 20% miss would push the effective forward multiple back toward {scenarios[1]['pe']:.1f}x, while a 40% miss would drive it to roughly {scenarios[2]['pe']:.1f}x — both levels that could feel expensive quickly in a risk-off tape.\n")
    md.append('---\n')
    md.append('## Key Takeaways\n')
    md.append('### 🟢 Bull Case\n')
    md.append(f"- NVDA's trailing P/E is elevated, but the forward P/E of {forward_pe:.1f}x suggests analysts still expect very strong earnings growth.\n")
    md.append(f"- Price appreciation of {price_return:.1f}% since the start date has not required a return to the historical peak multiple of {target_stats['max_pe']:.1f}x.\n")
    md.append('- Relative to the peer set, Nvidia carries a premium that is meaningful but not the most speculative in the group.\n')
    md.append('\n### 🟡 Caution Signals\n')
    md.append(f"- Current trailing P/E of {latest_pe:.1f}x still sits above the top end of the 25–35x NASDAQ-100 reference band, even though it is below Nvidia's own sample median of {median_pe:.1f}x.\n")
    md.append('- Semiconductors are cyclical; a low or moderate trailing multiple does not automatically mean cheap if earnings are near a cycle peak.\n')
    md.append('- Peer extremes like TSLA and AMD remind us that headline P/E can become unstable when earnings bases are thin.\n')
    md.append('\n### 🔴 What Would Change the Thesis\n')
    md.append('- Slowing AI infrastructure demand or cloud capex digestion that causes estimate cuts.\n')
    md.append('- Gross-margin compression that prevents the expected trailing-to-forward P/E compression from materializing.\n')
    md.append('- A broader de-rating of mega-cap AI beneficiaries that compresses sector multiples even if company execution remains solid.\n')
    if skipped:
        md.append('\n---\n')
        md.append('## Skipped / Limited Data\n')
        for t, reason in skipped:
            md.append(f'- {t}: {reason}\n')
    md.append('\n---\n')
    md.append('## Appendix: Data Sources\n')
    md.append('- **Price & earnings data:** Yahoo Finance via yfinance (`earnings_dates` + weekly price history).\n')
    md.append('- **P/E calculation:** Weekly price divided by trailing 12-month EPS built from the last 4 reported quarterly EPS figures.\n')
    md.append('- **NASDAQ-100 reference:** QQQ ETF trailing P/E from yfinance info plus a 25–35x historical reference band.\n')
    md.append('- **Forward P/E:** yfinance company info fields.\n')
    md.append('\n### Output Files\n')
    md.append('| File | Description |\n')
    md.append('|------|-------------|\n')
    md.append('| `pe-chart1-nvda-vs-peers.png` | NVDA trailing P/E vs peers |\n')
    md.append('| `pe-chart2-nvda-price.png` | NVDA trailing P/E vs stock price |\n')
    md.append('| `pe-chart3-nvda-vs-nasdaq.png` | NVDA valuation vs NASDAQ benchmark band |\n')
    md.append('| `nvda-pe-stats.csv` | Peer statistics table export |\n')
    md.append('| `pe-analysis-NVDA-' + datetime.now().strftime('%Y-%m-%d') + '.md` | Narrative report |\n')

    report_path = OUTPUT_DIR / f"pe-analysis-{TICKER}-{datetime.now().strftime('%Y-%m-%d')}.md"
    report_path.write_text(''.join(md), encoding='utf-8')

    print(f'Generated: {chart1.name}')
    print(f'Generated: {chart2.name}')
    print(f'Generated: {chart3.name}')
    print(f'Generated: {report_path.name}')
    print(f'Generated: nvda-pe-stats.csv')
    print(f'Latest NVDA trailing P/E: {latest_pe:.2f}x')
    print(f'Latest NVDA forward P/E: {forward_pe:.2f}x' if forward_pe else 'Latest NVDA forward P/E: n/a')
    print(f'QQQ trailing P/E: {qqq_pe:.2f}x' if qqq_pe else 'QQQ trailing P/E: n/a')


if __name__ == '__main__':
    main()
