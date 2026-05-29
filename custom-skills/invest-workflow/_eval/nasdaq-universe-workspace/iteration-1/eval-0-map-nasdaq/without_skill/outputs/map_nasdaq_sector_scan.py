from __future__ import annotations

import json
import math
import time
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

OUTPUT_DIR = Path('/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/nasdaq-universe-workspace/iteration-1/eval-0-map-nasdaq/without_skill/outputs')
TODAY = date.today().isoformat()
EXCHANGES = ['NMS', 'NGM', 'NCM']
SECTORS = [
    'Technology', 'Healthcare', 'Financial Services', 'Consumer Cyclical',
    'Communication Services', 'Industrials', 'Consumer Defensive',
    'Energy', 'Basic Materials', 'Real Estate', 'Utilities',
]
PAGE_SIZE = 250
PAGE_DELAY = 0.35
RETRY_DELAYS = [5, 15, 30]


def screen_with_retry(query, offset=0, size=250):
    last_error = None
    for delay in [0] + RETRY_DELAYS:
        if delay:
            time.sleep(delay)
        try:
            return yf.screen(query, offset=offset, size=size)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            print(f'WARN screen failed offset={offset}: {exc}')
    raise last_error  # type: ignore[misc]


def cap_tier(mcap):
    if mcap is None or (isinstance(mcap, float) and math.isnan(mcap)):
        return 'Unknown'
    if mcap > 200e9:
        return 'Mega'
    if mcap > 10e9:
        return 'Large'
    if mcap > 2e9:
        return 'Mid'
    if mcap > 300e6:
        return 'Small'
    return 'Micro'


def safe_float(v):
    try:
        return float(v)
    except Exception:
        return None


def fmt_mcap(v):
    if not v:
        return 'N/A'
    if v >= 1e12:
        return f'${v/1e12:.2f}T'
    if v >= 1e9:
        return f'${v/1e9:.2f}B'
    return f'${v/1e6:.0f}M'


def fmt_price(v):
    return f'${v:.2f}' if v is not None else 'N/A'


def fmt_pct(v):
    return f'{v:+.1f}%' if v is not None and not pd.isna(v) else 'N/A'


def fmt_pe(v):
    return f'{v:.1f}' if v is not None and not pd.isna(v) else 'N/A'


def md_escape(value):
    return str(value).replace('|', '/').replace('\n', ' ').strip()


def md_table(headers, rows):
    lines = ['| ' + ' | '.join(headers) + ' |', '|' + '|'.join(['---'] * len(headers)) + '|']
    for row in rows:
        lines.append('| ' + ' | '.join(md_escape(x) for x in row) + ' |')
    return '\n'.join(lines)


OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
all_stocks = {}
errors = []
sector_exchange_counts = defaultdict(lambda: defaultdict(int))
scan_started = datetime.now(timezone.utc)

print('Fetching NASDAQ tickers by sector...')
for exchange in EXCHANGES:
    for sector in SECTORS:
        query = yf.EquityQuery('and', [
            yf.EquityQuery('eq', ['exchange', exchange]),
            yf.EquityQuery('eq', ['sector', sector]),
        ])
        offset = 0
        fetched = 0
        total = None
        while True:
            try:
                result = screen_with_retry(query, offset=offset, size=PAGE_SIZE)
            except Exception as exc:  # noqa: BLE001
                errors.append({'scope': f'{exchange}/{sector}', 'offset': offset, 'error': str(exc)})
                break
            quotes = result.get('quotes', [])
            total = result.get('total', total)
            if not quotes:
                break
            for q in quotes:
                symbol = q.get('symbol')
                if not symbol or symbol in all_stocks:
                    continue
                mcap = safe_float(q.get('marketCap'))
                perf = safe_float(q.get('ytdReturn'))
                if perf is not None and abs(perf) <= 5:
                    perf *= 100
                if perf is None:
                    perf = safe_float(q.get('fiftyTwoWeekChangePercent'))
                all_stocks[symbol] = {
                    'symbol': symbol,
                    'company': q.get('shortName') or q.get('longName') or symbol,
                    'sector': sector,
                    'industry': 'Unknown',
                    'exchange': exchange,
                    'marketCap': mcap,
                    'marketCapTier': cap_tier(mcap),
                    'price': safe_float(q.get('regularMarketPrice')),
                    'forwardPE': safe_float(q.get('forwardPE')),
                    'perfPct': perf,
                    'perfLabel': 'YTD %' if q.get('ytdReturn') is not None else '52Wk % proxy',
                }
            fetched += len(quotes)
            sector_exchange_counts[sector][exchange] += len(quotes)
            print(f'{exchange} {sector}: {fetched}/{total or fetched}')
            offset += len(quotes)
            if len(quotes) < PAGE_SIZE:
                break
            time.sleep(PAGE_DELAY)

print('Fetching uncategorized NASDAQ tickers...')
for exchange in EXCHANGES:
    query = yf.EquityQuery('eq', ['exchange', exchange])
    offset = 0
    while True:
        try:
            result = screen_with_retry(query, offset=offset, size=PAGE_SIZE)
        except Exception as exc:  # noqa: BLE001
            errors.append({'scope': exchange, 'offset': offset, 'error': str(exc)})
            break
        quotes = result.get('quotes', [])
        if not quotes:
            break
        for q in quotes:
            symbol = q.get('symbol')
            if not symbol or symbol in all_stocks:
                continue
            mcap = safe_float(q.get('marketCap'))
            perf = safe_float(q.get('ytdReturn'))
            if perf is not None and abs(perf) <= 5:
                perf *= 100
            if perf is None:
                perf = safe_float(q.get('fiftyTwoWeekChangePercent'))
            all_stocks[symbol] = {
                'symbol': symbol,
                'company': q.get('shortName') or q.get('longName') or symbol,
                'sector': 'Unknown',
                'industry': 'Unknown',
                'exchange': exchange,
                'marketCap': mcap,
                'marketCapTier': cap_tier(mcap),
                'price': safe_float(q.get('regularMarketPrice')),
                'forwardPE': safe_float(q.get('forwardPE')),
                'perfPct': perf,
                'perfLabel': 'YTD %' if q.get('ytdReturn') is not None else '52Wk % proxy',
            }
        print(f'{exchange} uncategorized offset {offset} scanned')
        offset += len(quotes)
        if len(quotes) < PAGE_SIZE:
            break
        time.sleep(PAGE_DELAY)

stocks = sorted(all_stocks.values(), key=lambda row: row['marketCap'] or 0, reverse=True)
df = pd.DataFrame(stocks)
for col in ['marketCap', 'price', 'forwardPE', 'perfPct']:
    df[col] = pd.to_numeric(df[col], errors='coerce')

sector_metrics = (
    df.groupby('sector', dropna=False)
    .agg(
        Count=('symbol', 'count'),
        TotalMarketCap=('marketCap', 'sum'),
        AvgForwardPE=('forwardPE', lambda s: s[(s > 0) & (s < 500)].mean()),
        MedianMarketCap=('marketCap', 'median'),
        AvgPerfPct=('perfPct', 'mean'),
    )
    .reset_index()
    .sort_values(['Count', 'TotalMarketCap'], ascending=[False, False])
)

matrix = (
    df.pivot_table(index='sector', columns='marketCapTier', values='symbol', aggfunc='count', fill_value=0)
    .reindex(columns=['Mega', 'Large', 'Mid', 'Small', 'Micro', 'Unknown'], fill_value=0)
    .astype(int)
)
matrix['Total'] = matrix.sum(axis=1)
matrix = matrix.sort_values(['Total', 'Mega', 'Large'], ascending=False)

report_path = OUTPUT_DIR / f'nasdaq-universe-{TODAY}.md'
full_csv_path = OUTPUT_DIR / f'nasdaq-universe-{TODAY}.csv'
sector_csv_path = OUTPUT_DIR / f'sector-metrics-{TODAY}.csv'
matrix_csv_path = OUTPUT_DIR / f'sector-marketcap-matrix-{TODAY}.csv'
summary_json_path = OUTPUT_DIR / f'summary-{TODAY}.json'
error_json_path = OUTPUT_DIR / f'scan-errors-{TODAY}.json'

full_csv = df[['symbol', 'company', 'sector', 'industry', 'exchange', 'marketCapTier', 'marketCap', 'price', 'forwardPE', 'perfPct', 'perfLabel']].copy()
full_csv.to_csv(full_csv_path, index=False)
sector_metrics.to_csv(sector_csv_path, index=False)
matrix.reset_index().to_csv(matrix_csv_path, index=False)
error_json_path.write_text(json.dumps(errors, indent=2), encoding='utf-8')
summary = {
    'data_date': TODAY,
    'source': 'Yahoo Finance via yfinance',
    'scan_started_utc': scan_started.isoformat(),
    'scan_finished_utc': datetime.now(timezone.utc).isoformat(),
    'unique_symbols': int(len(df)),
    'sector_count': int(sector_metrics.shape[0]),
    'unknown_sector_count': int((df['sector'] == 'Unknown').sum()),
    'market_cap_available': int(df['marketCap'].notna().sum()),
    'performance_available': int(df['perfPct'].notna().sum()),
    'notes': 'Sector classification comes from Yahoo screener filters. Industry fields were not present in screener payloads, and 52-week change is used where YTD return is absent.',
}
summary_json_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')

matrix_rows = []
for _, row in matrix.reset_index().iterrows():
    matrix_rows.append([row['sector'], int(row['Mega']), int(row['Large']), int(row['Mid']), int(row['Small']), int(row['Micro']), int(row['Unknown']), int(row['Total'])])
matrix_rows.append(['**Total**', int(matrix['Mega'].sum()), int(matrix['Large'].sum()), int(matrix['Mid'].sum()), int(matrix['Small'].sum()), int(matrix['Micro'].sum()), int(matrix['Unknown'].sum()), int(matrix['Total'].sum())])

sector_rows = []
for _, row in sector_metrics.iterrows():
    sector_rows.append([row['sector'], int(row['Count']), fmt_mcap(row['TotalMarketCap']) if pd.notna(row['TotalMarketCap']) else 'N/A', fmt_pe(row['AvgForwardPE']), fmt_mcap(row['MedianMarketCap']) if pd.notna(row['MedianMarketCap']) else 'N/A', fmt_pct(row['AvgPerfPct'])])

lines = [
    f'# NASDAQ Universe Map — {TODAY}',
    '',
    'Research/educational output only. Not financial advice.',
    '',
    '## Summary',
    f'- Total unique NASDAQ symbols mapped: {len(df):,}',
    f'- Sectors identified from Yahoo screener: {sector_metrics.shape[0]}',
    f'- Unknown-sector symbols: {int((df["sector"] == "Unknown").sum()):,}',
    f'- Market cap coverage: {int(df["marketCap"].notna().sum()):,} symbols',
    f'- Performance coverage: {int(df["perfPct"].notna().sum()):,} symbols',
    f'- Data date: {TODAY} (source: Yahoo Finance via yfinance)',
    f'- Scan timestamp: {datetime.now(timezone.utc).strftime("%H:%M UTC")}',
    '- Note: industry fields were not available from the Yahoo screener payload, and 52-week change is used when YTD return is absent.',
    '',
    '## Sector × Market Cap Matrix',
    md_table(['Sector', 'Mega', 'Large', 'Mid', 'Small', 'Micro', 'Unknown', 'Total'], matrix_rows),
    '',
    '## Sector Metrics',
    md_table(['Sector', 'Count', 'Total MCap', 'Avg Fwd P/E', 'Median MCap', 'Avg Perf %'], sector_rows),
    '',
    '## Top 10 Sectors by Stock Count',
]
for idx, (_, row) in enumerate(sector_metrics.head(10).iterrows(), start=1):
    share = (row['Count'] / len(df) * 100) if len(df) else 0
    lines.append(f'{idx}. {row["sector"]} — {int(row["Count"]):,} symbols ({share:.1f}% of universe), total mcap {fmt_mcap(row["TotalMarketCap"])}')
lines.extend(['', '## Full Ticker List by Sector', ''])
for sector in sector_metrics['sector']:
    lines.extend([f'### {sector}', '', f'*{int(df[df["sector"] == sector].shape[0]):,} symbols*', '', '| Ticker | Company | Exchange | Tier | MCap | Price | Fwd P/E | Perf % | Perf Basis |', '|---|---|---|---|---:|---:|---:|---:|---|'])
    sector_slice = df[df['sector'] == sector].sort_values(['marketCap', 'symbol'], ascending=[False, True])
    for _, row in sector_slice.iterrows():
        lines.append(f"| {md_escape(row['symbol'])} | {md_escape(row['company'])} | {md_escape(row['exchange'])} | {md_escape(row['marketCapTier'])} | {fmt_mcap(row['marketCap']) if pd.notna(row['marketCap']) else 'N/A'} | {fmt_price(row['price']) if pd.notna(row['price']) else 'N/A'} | {fmt_pe(row['forwardPE'])} | {fmt_pct(row['perfPct'])} | {md_escape(row['perfLabel'])} |")
    lines.append('')
lines.extend(['## Output Files', f'- `{report_path.name}` — markdown report', f'- `{full_csv_path.name}` — full NASDAQ ticker universe with sector assignment', f'- `{sector_csv_path.name}` — sector metrics summary', f'- `{matrix_csv_path.name}` — sector × market cap matrix', f'- `{summary_json_path.name}` — scan metadata', f'- `{error_json_path.name}` — API retries/failures, if any'])
report_path.write_text('\n'.join(lines), encoding='utf-8')
print(f'Wrote {report_path}')
print(f'Wrote {full_csv_path}')
print(f'Wrote {sector_csv_path}')
print(f'Wrote {matrix_csv_path}')
print(f'Wrote {summary_json_path}')
print(f'Wrote {error_json_path}')
