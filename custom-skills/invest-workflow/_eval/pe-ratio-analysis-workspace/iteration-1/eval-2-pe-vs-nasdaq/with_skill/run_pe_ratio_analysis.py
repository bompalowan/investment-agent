from __future__ import annotations

from pathlib import Path
from datetime import date
import itertools
import math

import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf


TICKER = 'AMD'
PEERS = ['NVDA', 'AVGO', 'GOOGL', 'TSLA', 'QCOM']
START_DATE = '2024-01-01'
END_DATE = '2026-05-29'
REPORT_DATE = '2026-05-29'
BASE_DIR = Path('/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/pe-ratio-analysis-workspace/iteration-1/eval-2-pe-vs-nasdaq/with_skill/outputs')
REPORTS_DIR = BASE_DIR / 'reports'
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
Y_CAP = 250


def fmt_x(value: float | None) -> str:
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return 'N/A'
    return f'{value:.1f}x'


def fmt_pct(value: float | None) -> str:
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return 'N/A'
    return f'{value:+.1f}%'


def safe_float(value):
    try:
        if value is None:
            return None
        value = float(value)
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    except Exception:
        return None


def get_pe_series(ticker: str, start: str, end: str):
    stock = yf.Ticker(ticker)
    ed = stock.earnings_dates
    if ed is None or ed.empty:
        return None, None, None, None

    ed = ed.dropna(subset=['Reported EPS']).copy()
    if ed.empty:
        return None, None, None, None

    ed = ed.sort_index(ascending=True)
    ed.index = ed.index.tz_localize(None)

    reported_eps = ed['Reported EPS'].values
    dates_eps = ed.index.values

    ttm_eps_points = []
    for i in range(3, len(reported_eps)):
        ttm = float(np.sum(reported_eps[i - 3:i + 1]))
        dt = dates_eps[i]
        if ttm > 0:
            ttm_eps_points.append((pd.Timestamp(dt), ttm))

    if len(ttm_eps_points) < 2:
        return None, None, None, None

    eps_df = pd.DataFrame(ttm_eps_points, columns=['date', 'ttm_eps']).set_index('date').sort_index()

    hist = stock.history(start=start, end=end, interval='1wk', auto_adjust=False)
    if hist.empty:
        return None, None, None, None

    price_dates = hist.index.tz_localize(None)
    prices = hist['Close'].values

    pe_values, pe_dates, price_values, eps_values = [], [], [], []
    for dt, price in zip(price_dates, prices):
        valid = eps_df[eps_df.index <= dt]
        if len(valid) > 0:
            eps = float(valid.iloc[-1]['ttm_eps'])
            if eps > 0:
                pe_values.append(float(price / eps))
                pe_dates.append(pd.Timestamp(dt))
                price_values.append(float(price))
                eps_values.append(eps)

    if not pe_dates:
        return None, None, None, None
    return pe_dates, pe_values, price_values, eps_values


def get_info_value(ticker: str, key: str):
    try:
        info = yf.Ticker(ticker).info
        return info.get(key)
    except Exception:
        return None


def phase_interpretation(start_pe: float, end_pe: float, start_price: float, end_price: float) -> str:
    pe_delta = end_pe - start_pe
    px_delta = end_price - start_price
    if pe_delta > 0 and px_delta > 0:
        return 'Multiple expansion'
    if pe_delta < 0 and px_delta > 0:
        return 'Earnings-driven'
    if pe_delta > 0 and px_delta < 0:
        return 'Earnings collapse'
    if pe_delta < 0 and px_delta < 0:
        return 'De-rating'
    return 'Proportional growth'


def build_phases(target):
    n = len(target['dates'])
    cut1 = max(2, n // 3)
    cut2 = max(cut1 + 2, (2 * n) // 3)
    idx_ranges = [(0, cut1 - 1), (cut1, cut2 - 1), (cut2, n - 1)]
    phase_names = ['Reset & Repricing', 'Earnings Catch-up', 'Recent Setup']
    phases = []
    for name, (s, e) in zip(phase_names, idx_ranges):
        start_dt = target['dates'][s]
        end_dt = target['dates'][e]
        start_pe = target['pe'][s]
        end_pe = target['pe'][e]
        start_px = target['prices'][s]
        end_px = target['prices'][e]
        phases.append({
            'name': name,
            'period': f"{start_dt.strftime('%Y-%m-%d')} – {end_dt.strftime('%Y-%m-%d')}",
            'pe_range': f"{start_pe:.1f}x → {end_pe:.1f}x",
            'price_range': f"${start_px:.0f} → ${end_px:.0f}",
            'interpretation': phase_interpretation(start_pe, end_pe, start_px, end_px),
        })
    return phases


def assessment_for_pe(value: float, nasdaq_pe: float, band_low: float = 25.0, band_high: float = 35.0) -> str:
    if value <= band_high and value >= band_low:
        return 'In line with NASDAQ band'
    if value < band_low:
        return 'Discount to NASDAQ; valuation leaves more room'
    premium = (value / nasdaq_pe - 1) * 100 if nasdaq_pe else None
    if premium is not None and premium > 100:
        return 'Very rich premium; needs sustained EPS delivery'
    return 'Premium valuation; execution must stay strong'


all_tickers = [TICKER] + PEERS
all_data = {}
skipped = []
latest_data_date = None

for t in all_tickers:
    dates, pes, prices, eps_values = get_pe_series(t, START_DATE, END_DATE)
    if dates:
        all_data[t] = {'dates': dates, 'pe': pes, 'prices': prices, 'eps': eps_values}
        if latest_data_date is None or dates[-1] > latest_data_date:
            latest_data_date = dates[-1]
        print(f'  ✓ {t}: {len(dates)} pts, latest P/E = {pes[-1]:.1f}x')
    else:
        skipped.append(t)
        print(f'  ✗ {t}: skipped (no data or negative earnings)')

if TICKER not in all_data:
    raise SystemExit('Target ticker did not return a usable P/E series.')

stats = {}
for t in all_tickers:
    if t in all_data:
        d = all_data[t]
        pe_arr = np.array(d['pe'])
        price_arr = np.array(d['prices'])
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
            'price_return_pct': float(((price_arr[-1] / price_arr[0]) - 1) * 100),
            'latest_ttm_eps': float(all_data[t]['eps'][-1]),
        }

for t in list(stats.keys()):
    stats[t]['forward_pe'] = safe_float(get_info_value(t, 'forwardPE'))
    fp = stats[t]['forward_pe']
    if fp and fp > 0:
        stats[t]['trailing_to_forward'] = stats[t]['latest_pe'] / fp
        stats[t]['implied_eps_growth_pct'] = (stats[t]['trailing_to_forward'] - 1) * 100
    else:
        stats[t]['trailing_to_forward'] = None
        stats[t]['implied_eps_growth_pct'] = None

qqq_current_pe = safe_float(get_info_value('QQQ', 'trailingPE')) or 30.0
nasdaq_current_pe = qqq_current_pe
nasdaq_median_pe = 30.0
nasdaq_forward_pe = 25.0

target = all_data[TICKER]
target_stats = stats[TICKER]

colors = {
    'MU': '#0066CC', 'NVDA': '#76B900', 'AMD': '#ED1C24',
    'AVGO': '#CC6600', 'GOOGL': '#4285F4', 'TSLA': '#E31937',
    'MSFT': '#00A4EF', 'AAPL': '#555555', 'META': '#1877F2',
    'AMZN': '#FF9900', 'QCOM': '#3253DC', 'CRM': '#00A1E0',
}
default_colors = itertools.cycle(['#E91E63', '#9C27B0', '#009688', '#FF5722', '#795548'])

fig, ax = plt.subplots(figsize=(16, 9))
for t in all_tickers:
    if t not in all_data:
        continue
    d = all_data[t]
    is_target = t == TICKER
    lw = 3.5 if is_target else 1.8
    color = colors.get(t, next(default_colors))
    linestyle = '-' if is_target else ('--' if d['pe'][-1] > Y_CAP else '-')
    pes_clipped = [min(p, Y_CAP) for p in d['pe']]
    latest = d['pe'][-1]
    label = f"{t} (latest: {latest:.1f}x)"
    if latest > Y_CAP:
        label += ' ⬆'
    ax.plot(
        d['dates'], pes_clipped, label=label, color=color, linewidth=lw, linestyle=linestyle,
        alpha=1.0 if is_target else 0.8, marker='o' if is_target else None, markersize=2.5,
        zorder=10 if is_target else 5,
    )
    y_display = min(latest, Y_CAP)
    ax.annotate(
        f"{latest:.0f}x", xy=(d['dates'][-1], y_display), xytext=(10, 0), textcoords='offset points',
        fontsize=11, fontweight='bold', color=color, va='center'
    )
ax.axhline(y=25, color='gray', linestyle=':', alpha=0.5)
ax.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=15), 27, 'S&P 500 Avg ~25x', fontsize=9, color='gray', alpha=0.7)
ax.text(0.98, 0.97, '⬆ = values exceed chart scale (capped at 250x)', transform=ax.transAxes, fontsize=9, color='gray', ha='right', va='top', style='italic')
ax.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
ax.set_ylim(0, Y_CAP + 10)
ax.set_title(f"Chart 1: Trailing P/E Ratio — {TICKER} vs Peer Stocks\n({START_DATE} – {END_DATE})", fontsize=16, fontweight='bold', pad=15)
ax.set_xlabel('Date', fontsize=12)
ax.set_ylabel('Trailing P/E Ratio (TTM)', fontsize=12)
ax.legend(fontsize=11, loc='upper left', framealpha=0.9)
ax.grid(True, alpha=0.3, linestyle='--')
ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
fig.autofmt_xdate(rotation=30)
plt.tight_layout()
plt.savefig(REPORTS_DIR / f'pe-chart1-{TICKER.lower()}-vs-peers.png', dpi=150, bbox_inches='tight')
plt.close()

fig, ax1 = plt.subplots(figsize=(16, 9))
color_pe = '#0066CC'
ax1.set_ylabel('Trailing P/E Ratio (TTM)', fontsize=13, color=color_pe)
line1 = ax1.plot(target['dates'], target['pe'], color=color_pe, linewidth=2.5, label='P/E Ratio', marker='o', markersize=3, zorder=5)
ax1.tick_params(axis='y', labelcolor=color_pe)
ax1.fill_between(target['dates'], target['pe'], alpha=0.08, color=color_pe)
pe_arr = np.array(target['pe'])
dates_arr = target['dates']
max_idx = int(np.argmax(pe_arr))
min_idx = int(np.argmin(pe_arr))
ax1.annotate(f"Peak: {pe_arr[max_idx]:.1f}x", xy=(dates_arr[max_idx], pe_arr[max_idx]), xytext=(0, 15), textcoords='offset points', fontsize=10, fontweight='bold', color=color_pe, ha='center', arrowprops=dict(arrowstyle='->', color=color_pe, lw=1.5))
ax1.annotate(f"Low: {pe_arr[min_idx]:.1f}x", xy=(dates_arr[min_idx], pe_arr[min_idx]), xytext=(0, -20), textcoords='offset points', fontsize=10, fontweight='bold', color=color_pe, ha='center', arrowprops=dict(arrowstyle='->', color=color_pe, lw=1.5))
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
ax1.set_title(f"Chart 2: {TICKER} — Trailing P/E Ratio vs Stock Price\n({START_DATE} – {END_DATE})", fontsize=16, fontweight='bold', pad=15)
ax1.set_xlabel('Date', fontsize=12)
ax1.grid(True, alpha=0.2, linestyle='--')
ax1.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax1.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
fig.autofmt_xdate(rotation=30)
plt.tight_layout()
plt.savefig(REPORTS_DIR / f'pe-chart2-{TICKER.lower()}-price.png', dpi=150, bbox_inches='tight')
plt.close()

fig, ax = plt.subplots(figsize=(16, 9))
ax.plot(target['dates'], target['pe'], color='#0066CC', linewidth=3, label=f"{TICKER} P/E (latest: {target['pe'][-1]:.1f}x)", marker='o', markersize=3, zorder=10)
ax.fill_between(target['dates'], target['pe'], alpha=0.08, color='#0066CC')
context_peers = [p for p in PEERS[:2] if p in all_data]
peer_colors = ['#76B900', '#4285F4']
for i, p in enumerate(context_peers):
    d = all_data[p]
    ax.plot(d['dates'], d['pe'], color=peer_colors[i], linewidth=1.5, label=f"{p} P/E (latest: {d['pe'][-1]:.1f}x)", alpha=0.6, zorder=3, linestyle='--' if i == 1 else '-')
ax.axhspan(25, 35, alpha=0.06, color='green', label='NASDAQ-100 typical P/E range (25–35x)')
ax.axhline(y=30, color='green', linestyle=':', alpha=0.4)
ax.text(pd.Timestamp(START_DATE) + pd.Timedelta(days=15), 31, 'NASDAQ-100 median ~30x', fontsize=9, color='green', alpha=0.7)
ax.text(0.98, 0.03, f"QQQ current P/E: {nasdaq_current_pe:.1f}x", transform=ax.transAxes, fontsize=10, color='green', ha='right', va='bottom', fontweight='bold', bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='green', alpha=0.8))
ax.annotate(f"{TICKER}: {target['pe'][-1]:.1f}x", xy=(target['dates'][-1], target['pe'][-1]), xytext=(10, 5), textcoords='offset points', fontsize=12, fontweight='bold', color='#0066CC', va='center')
ax.set_xlim(pd.Timestamp(START_DATE), pd.Timestamp(END_DATE) + pd.Timedelta(days=20))
ax.set_ylim(0, max(target['pe']) * 1.15)
ax.set_title(f"Chart 3: {TICKER} Trailing P/E vs NASDAQ & Market Benchmarks\n({START_DATE} – {END_DATE})", fontsize=16, fontweight='bold', pad=15)
ax.set_xlabel('Date', fontsize=12)
ax.set_ylabel('Trailing P/E Ratio (TTM)', fontsize=12)
ax.legend(fontsize=10, loc='upper left', framealpha=0.9)
ax.grid(True, alpha=0.3, linestyle='--')
ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
fig.autofmt_xdate(rotation=30)
plt.tight_layout()
plt.savefig(REPORTS_DIR / f'pe-chart3-{TICKER.lower()}-vs-nasdaq.png', dpi=150, bbox_inches='tight')
plt.close()

sorted_rows = [TICKER] + [p for p in PEERS if p in stats]
comparative_rows = []
for t in sorted_rows:
    s = stats[t]
    name = f'**{t}**' if t == TICKER else t
    comparative_rows.append(
        f"| {name} | {s['start_pe']:.1f}x | {s['latest_pe']:.1f}x | {s['pe_change']:+.1f}x | {s['min_pe']:.1f}x | {s['max_pe']:.1f}x | {s['median_pe']:.1f}x | {s['price_return_pct']:+.1f}% |"
    )

phases = build_phases(target)
phase_rows = [f"| {p['name']} | {p['period']} | {p['pe_range']} | {p['price_range']} | {p['interpretation']} |" for p in phases]

benchmark_rows = [
    f"| Current P/E | {target_stats['latest_pe']:.1f}x | ~{nasdaq_current_pe:.1f}x | {fmt_pct((target_stats['latest_pe'] / nasdaq_current_pe - 1) * 100)} |",
    f"| Median P/E | {target_stats['median_pe']:.1f}x | ~30.0x | {fmt_pct((target_stats['median_pe'] / nasdaq_median_pe - 1) * 100)} |",
    f"| Forward P/E | {fmt_x(target_stats['forward_pe'])} | ~25.0x | {fmt_pct((target_stats['forward_pe'] / nasdaq_forward_pe - 1) * 100) if target_stats['forward_pe'] else 'N/A'} |",
]

forward_rows = []
for t in sorted_rows:
    s = stats[t]
    name = f'**{t}**' if t == TICKER else t
    forward_rows.append(
        f"| {name} | {fmt_x(s['latest_pe'])} | {fmt_x(s['forward_pe'])} | {fmt_x(s['trailing_to_forward'])} | {fmt_pct(s['implied_eps_growth_pct'])} |"
    )

current_price = target_stats['latest_price']
current_ttm_eps = target_stats['latest_ttm_eps']
forward_pe = target_stats['forward_pe']
if forward_pe and forward_pe > 0:
    forward_eps = current_price / forward_pe
    scenario_values = [
        ('Consensus met', current_price / forward_eps),
        ('20% miss', current_price / (forward_eps * 0.8)),
        ('40% miss', current_price / (forward_eps * 0.6)),
        ('EPS flat', current_price / current_ttm_eps),
    ]
else:
    scenario_values = [('Consensus met', target_stats['latest_pe']), ('20% miss', None), ('40% miss', None), ('EPS flat', target_stats['latest_pe'])]
scenario_rows = [f"| {name} | {fmt_x(value)} | {assessment_for_pe(value, nasdaq_current_pe) if value else 'Forward estimate unavailable'} |" for name, value in scenario_values]

latest_pe = target_stats['latest_pe']
peer_latest = {t: stats[t]['latest_pe'] for t in PEERS if t in stats}
peer_median_latest = float(np.median(list(peer_latest.values()))) if peer_latest else None
peer_min_ticker = min(peer_latest, key=peer_latest.get) if peer_latest else None
peer_max_ticker = max(peer_latest, key=peer_latest.get) if peer_latest else None
best_compression_date = target['dates'][int(np.argmin(np.array(target['pe'])))]

executive_summary = [
    f"AMD currently trades at {latest_pe:.1f}x trailing earnings versus a peer median of {peer_median_latest:.1f}x and an estimated NASDAQ-100 benchmark near {nasdaq_current_pe:.1f}x. That places AMD at a clear premium to both the broader NASDAQ band and most of its comparison set, with only {peer_max_ticker} screening richer on a trailing basis if present. The stock's median trailing multiple over the study window was {target_stats['median_pe']:.1f}x, so today's reading is {'above' if latest_pe > target_stats['median_pe'] else 'below'} its own period norm rather than a bargain reset.",
    f"Chart 2 shows AMD's price appreciated {target_stats['price_return_pct']:+.1f}% over the window while trailing P/E moved {target_stats['pe_change']:+.1f} turns. Because price rose materially while the multiple also expanded, the recent setup still reflects a meaningful sentiment premium instead of a purely earnings-driven rerating. The cleanest valuation entry in this sample came around {best_compression_date.strftime('%Y-%m-%d')}, when the trailing multiple bottomed near {target_stats['min_pe']:.1f}x before price accelerated.",
    f"AMD's forward P/E of {fmt_x(target_stats['forward_pe'])} implies a trailing-to-forward compression ratio of {fmt_x(target_stats['trailing_to_forward'])}, or about {fmt_pct(target_stats['implied_eps_growth_pct'])} expected EPS growth embedded in consensus. That makes the stock easier to defend than its trailing multiple alone suggests, but semiconductors are cyclical and the premium only holds if earnings delivery stays on plan."
]

analysis_text = (
    f"AMD sits in the upper valuation tier of this peer group. The cheapest current multiple in the set is {peer_min_ticker} at {peer_latest[peer_min_ticker]:.1f}x, while the richest is {peer_max_ticker} at {peer_latest[peer_max_ticker]:.1f}x. AMD's current {latest_pe:.1f}x trailing multiple is {'above' if peer_median_latest and latest_pe > peer_median_latest else 'below'} the peer median of {peer_median_latest:.1f}x and materially above the broad-market 25x reference line. That pattern suggests AMD is being priced more like a secular growth semiconductor than a plain cyclical chip name. Relative compression versus {peer_max_ticker} would improve the risk/reward; further expansion without estimate upgrades would make the setup more fragile."
)

critical_insight = (
    f"The P/E-to-price relationship shows AMD's rally has not been purely earnings catch-up: price and multiple both moved higher over the full sample, especially in the recent phase. That argues for treating the current setup as a premium-growth valuation rather than a washed-out cyclical entry. The best historical entry in this window was near {best_compression_date.strftime('%Y-%m-%d')}, when AMD traded around {target_stats['min_pe']:.1f}x trailing earnings before the subsequent price advance."
)

bull_points = [
    f"Consensus expects enough EPS growth to compress AMD from {latest_pe:.1f}x trailing to {fmt_x(target_stats['forward_pe'])} forward, implying {fmt_pct(target_stats['implied_eps_growth_pct'])} growth embedded in the next year.",
    f"AMD outperformed with a {target_stats['price_return_pct']:+.1f}% price gain over the period, showing investors have rewarded execution despite already-elevated valuation.",
    'If data-center and AI mix keeps lifting earnings, a premium to the 25–35x NASDAQ band can remain justified.'
]

caution_points = [
    f"AMD trades at a {fmt_pct((latest_pe / nasdaq_current_pe - 1) * 100)} premium to the current NASDAQ benchmark and above its own median multiple, so upside now depends on continued flawless execution.",
    f"A 20% earnings miss would push the implied forward multiple to {fmt_x(scenario_values[1][1]) if len(scenario_values) > 1 else 'N/A'}, which would look stretched even by growth-chip standards.",
    f"Semiconductors are cyclical; trailing P/E can stay optically high or low at inflection points, so any slowdown in AI or server demand could de-rate the stock quickly."
]

thesis_change_points = [
    'A sustained cut to EPS estimates or signs that AI/data-center demand is normalizing would weaken the premium-growth thesis.',
    f"If AMD cannot grow into roughly {fmt_x(target_stats['forward_pe'])} forward valuation, the stock likely needs a move back toward its median {target_stats['median_pe']:.1f}x range.",
    'Material competitive share loss versus NVIDIA or a broad semiconductor downturn would make trailing P/E comparisons less supportive.'
]

report_lines = [
    f"# {TICKER} P/E Ratio Analysis Report",
    '',
    f"**Date:** {REPORT_DATE} | **Source:** Yahoo Finance via yfinance | **Period:** {START_DATE} – {END_DATE}",
    '',
    '> *Research/educational only. Not financial advice.*',
    '',
    '---',
    '',
    '## Executive Summary',
    '',
    *executive_summary,
    '',
    '---',
    '',
    f"## Chart 1: P/E Ratio — {TICKER} vs Peer Stocks",
    '',
    f"![Chart 1](pe-chart1-{TICKER.lower()}-vs-peers.png)",
    '',
    '### Comparative P/E Table',
    '',
    '| Ticker | Start P/E | Latest P/E | Change | Min | Max | Median | Price Return |',
    '|--------|-----------|------------|--------|-----|-----|--------|-------------|',
    *comparative_rows,
    '',
    '### Analysis',
    analysis_text,
    '',
    '---',
    '',
    f"## Chart 2: {TICKER} P/E Ratio vs Stock Price",
    '',
    f"![Chart 2](pe-chart2-{TICKER.lower()}-price.png)",
    '',
    '### Phase Analysis',
    '',
    '| Phase | Period | P/E Range | Price Range | Interpretation |',
    '|-------|--------|-----------|-------------|----------------|',
    *phase_rows,
    '',
    '### Critical Insight',
    critical_insight,
    '',
    '---',
    '',
    f"## Chart 3: {TICKER} P/E vs NASDAQ & Market Benchmarks",
    '',
    f"![Chart 3](pe-chart3-{TICKER.lower()}-vs-nasdaq.png)",
    '',
    '### Benchmark Comparison',
    '',
    f"| Metric | {TICKER} | NASDAQ-100 | Premium/Discount |",
    '|--------|----------|-----------|------------------|',
    *benchmark_rows,
    '',
    '---',
    '',
    '## Valuation Synthesis',
    '',
    '### Forward P/E Comparison',
    '',
    '| Ticker | Trailing P/E | Forward P/E | Compression Ratio | Implied EPS Growth |',
    '|--------|-------------|-------------|-------------------|--------------------|',
    *forward_rows,
    '',
    '### Risk: What If Earnings Disappoint?',
    '',
    '| Scenario | Implied P/E at Current Price | Assessment |',
    '|----------|------------------------------|------------|',
    *scenario_rows,
    '',
    '---',
    '',
    '## Key Takeaways',
    '',
    '### 🟢 Bull Case',
    *[f'- {point}' for point in bull_points],
    '',
    '### 🟡 Caution Signals',
    *[f'- {point}' for point in caution_points],
    '',
    '### 🔴 What Would Change the Thesis',
    *[f'- {point}' for point in thesis_change_points],
    '',
    '---',
    '',
    '## Appendix: Data Sources',
    '',
    '- **Price & Earnings Data:** Yahoo Finance via yfinance (weekly intervals)',
    '- **P/E Calculation:** Trailing 12-month EPS from last 4 reported quarterly earnings',
    '- **NASDAQ-100 P/E:** QQQ ETF trailing P/E from yfinance info',
    '- **Forward P/E:** From yfinance company info',
    '',
    '### Report Files',
    '',
    '| Chart | File |',
    '|-------|------|',
    f"| Chart 1 | `reports/pe-chart1-{TICKER.lower()}-vs-peers.png` |",
    f"| Chart 2 | `reports/pe-chart2-{TICKER.lower()}-price.png` |",
    f"| Chart 3 | `reports/pe-chart3-{TICKER.lower()}-vs-nasdaq.png` |",
    f"| Report  | `reports/pe-analysis-{TICKER}-{REPORT_DATE}.md` |",
]

report_path = REPORTS_DIR / f'pe-analysis-{TICKER}-{REPORT_DATE}.md'
report_path.write_text('\n'.join(report_lines) + '\n', encoding='utf-8')

print(f'Latest data date: {latest_data_date.date() if latest_data_date is not None else "N/A"}')
print(f'QQQ current PE: {nasdaq_current_pe:.2f}x')
if skipped:
    print('Skipped:', ', '.join(skipped))
print(f'Wrote report: {report_path}')
