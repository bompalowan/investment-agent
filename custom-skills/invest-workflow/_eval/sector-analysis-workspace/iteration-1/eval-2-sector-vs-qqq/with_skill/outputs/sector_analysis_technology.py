import math
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

OUTPUT_DIR = Path('/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/sector-analysis-workspace/iteration-1/eval-2-sector-vs-qqq/with_skill/outputs')
REPORTS_DIR = OUTPUT_DIR / 'reports'
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

DATE_STR = '2026-05-29'
SECTOR_NAME = 'Technology'
SECTOR_ETF = 'XLK'
BENCHMARK = 'QQQ'
MIN_MARKET_CAP = 300_000_000
MIN_AVG_VOLUME = 100_000


def safe_float(value):
    try:
        if value is None:
            return np.nan
        return float(value)
    except Exception:
        return np.nan


def pull_sector_quotes():
    query = yf.EquityQuery('and', [
        yf.EquityQuery('eq', ['exchange', 'NMS']),
        yf.EquityQuery('eq', ['sector', SECTOR_NAME]),
    ])
    quotes = []
    offset = 0
    page_size = 250
    total = None
    while True:
        result = yf.screen(query, offset=offset, size=page_size)
        page = result.get('quotes', [])
        if not page:
            break
        quotes.extend(page)
        total = result.get('total', total or len(page))
        offset += len(page)
        if total is not None and offset >= total:
            break
    deduped = {}
    for quote in quotes:
        deduped[quote.get('symbol')] = quote
    return list(deduped.values())


def base_universe(quotes):
    rows = []
    for quote in quotes:
        market_cap = safe_float(quote.get('marketCap'))
        avg_volume = safe_float(
            quote.get('averageDailyVolume3Month')
            or quote.get('averageDailyVolume10Day')
            or quote.get('regularMarketVolume')
        )
        if market_cap < MIN_MARKET_CAP or avg_volume < MIN_AVG_VOLUME:
            continue
        rows.append({
            'symbol': quote.get('symbol'),
            'company': quote.get('shortName') or quote.get('longName') or quote.get('displayName') or quote.get('symbol'),
            'market_cap': market_cap,
            'avg_volume': avg_volume,
            'price': safe_float(quote.get('regularMarketPrice')),
            'forward_pe': safe_float(quote.get('forwardPE')),
        })
    return pd.DataFrame(rows).drop_duplicates(subset=['symbol']).sort_values('symbol').reset_index(drop=True)


def extract_growth(frame, label):
    if frame is None or frame.empty or label not in frame.index:
        return np.nan
    series = frame.loc[label].dropna()
    if len(series) < 2:
        return np.nan
    current = safe_float(series.iloc[0])
    prior = safe_float(series.iloc[1])
    if pd.isna(current) or pd.isna(prior) or prior == 0:
        return np.nan
    return (current / prior) - 1


def fetch_ticker_metrics(row):
    symbol = row['symbol']
    ticker = yf.Ticker(symbol)
    info = {}
    income_stmt = pd.DataFrame()
    quarterly_income_stmt = pd.DataFrame()
    earnings_estimate = pd.DataFrame()
    eps_revisions = pd.DataFrame()
    errors = []

    for attr, target in [
        ('info', 'info'),
        ('income_stmt', 'income_stmt'),
        ('quarterly_income_stmt', 'quarterly_income_stmt'),
        ('earnings_estimate', 'earnings_estimate'),
        ('eps_revisions', 'eps_revisions'),
    ]:
        for attempt in range(3):
            try:
                value = getattr(ticker, attr)
                if target == 'info':
                    info = value or {}
                elif target == 'income_stmt':
                    income_stmt = value
                elif target == 'quarterly_income_stmt':
                    quarterly_income_stmt = value
                elif target == 'earnings_estimate':
                    earnings_estimate = value
                elif target == 'eps_revisions':
                    eps_revisions = value
                break
            except Exception as exc:
                last_exc = exc
                time.sleep(0.75 * (attempt + 1))
        else:
            errors.append(f'{attr}:{last_exc}')

    rev_growth = extract_growth(income_stmt, 'Total Revenue')
    eps_growth = extract_growth(income_stmt, 'Diluted EPS')
    qoq_revenue_growth = extract_growth(quarterly_income_stmt, 'Total Revenue')

    estimate_revision = np.nan
    positive_revision = False
    if not eps_revisions.empty and '0y' in eps_revisions.index:
        up = safe_float(eps_revisions.loc['0y'].get('upLast30days'))
        down = safe_float(eps_revisions.loc['0y'].get('downLast30days'))
        if not pd.isna(up) and not pd.isna(down):
            estimate_revision = up - down
            positive_revision = estimate_revision > 0
    if pd.isna(estimate_revision) and not earnings_estimate.empty and '0y' in earnings_estimate.index:
        estimate_revision = safe_float(earnings_estimate.loc['0y'].get('growth'))
        if not pd.isna(estimate_revision):
            positive_revision = estimate_revision > 0

    target_mean_price = safe_float(info.get('targetMeanPrice'))
    if pd.isna(target_mean_price):
        try:
            targets = ticker.analyst_price_targets
            if isinstance(targets, dict):
                target_mean_price = safe_float(targets.get('mean'))
        except Exception:
            pass

    return {
        'symbol': symbol,
        'company': row['company'] or info.get('shortName') or info.get('longName') or symbol,
        'market_cap': row['market_cap'],
        'avg_volume': row['avg_volume'],
        'price': row['price'] if not pd.isna(row['price']) else safe_float(info.get('currentPrice')),
        'forward_pe': row['forward_pe'] if not pd.isna(row['forward_pe']) else safe_float(info.get('forwardPE')),
        'ev_to_ebitda': safe_float(info.get('enterpriseToEbitda')),
        'price_to_sales': safe_float(info.get('priceToSalesTrailing12Months')),
        'gross_margin': safe_float(info.get('grossMargins')),
        'target_mean_price': target_mean_price,
        'rev_growth': rev_growth,
        'eps_growth': eps_growth,
        'qoq_revenue_growth': qoq_revenue_growth,
        'estimate_revision': estimate_revision,
        'positive_revision': positive_revision,
        'errors': '; '.join(errors) if errors else '',
    }


def add_composite_scores(dataframe):
    frame = dataframe.copy()
    for col in ['rev_growth', 'eps_growth', 'estimate_revision']:
        frame[f'{col}_pct'] = frame[col].rank(pct=True) * 100
    frame['composite_score'] = (
        frame['rev_growth_pct'] * 0.4
        + frame['eps_growth_pct'] * 0.3
        + frame['estimate_revision_pct'] * 0.3
    )
    return frame.sort_values(['composite_score', 'rev_growth', 'eps_growth'], ascending=[False, False, False]).reset_index(drop=True)


def classify_stage(price, ma50, ma150, ma200, ma200_rising):
    if any(pd.isna(x) for x in [price, ma50, ma150, ma200]):
        return 'Unknown'
    if price > ma50 > ma150 > ma200 and ma200_rising:
        return 'Stage 2'
    if price >= ma200 and ma50 >= ma150:
        return 'Stage 1'
    if price < ma50 and ma50 < ma150:
        return 'Stage 4'
    return 'Stage 3'


def sepa_screen(symbol):
    ticker = yf.Ticker(symbol)
    for attempt in range(3):
        try:
            hist = ticker.history(period='1y', auto_adjust=True)
            break
        except Exception:
            hist = pd.DataFrame()
            time.sleep(0.75 * (attempt + 1))
    if hist.empty or 'Close' not in hist:
        return {
            'symbol': symbol,
            'price': np.nan,
            'ma50': np.nan,
            'ma150': np.nan,
            'ma200': np.nan,
            'ma200_rising': False,
            'pct_above_low': np.nan,
            'pct_from_high': np.nan,
            'sepa_pass': False,
            'sepa_score': 0,
            'stage': 'Unknown',
            'one_year_return': np.nan,
        }

    close = hist['Close'].dropna()
    if len(close) < 200:
        return {
            'symbol': symbol,
            'price': safe_float(close.iloc[-1]) if len(close) else np.nan,
            'ma50': np.nan,
            'ma150': np.nan,
            'ma200': np.nan,
            'ma200_rising': False,
            'pct_above_low': np.nan,
            'pct_from_high': np.nan,
            'sepa_pass': False,
            'sepa_score': 0,
            'stage': 'Unknown',
            'one_year_return': (safe_float(close.iloc[-1]) / safe_float(close.iloc[0]) - 1) if len(close) > 1 else np.nan,
        }

    price = safe_float(close.iloc[-1])
    ma50 = safe_float(close.rolling(50).mean().iloc[-1])
    ma150 = safe_float(close.rolling(150).mean().iloc[-1])
    ma200 = safe_float(close.rolling(200).mean().iloc[-1])
    ma200_prev = safe_float(close.rolling(200).mean().iloc[-22]) if len(close) > 222 else np.nan
    ma200_rising = not pd.isna(ma200_prev) and ma200 > ma200_prev
    high_52w = safe_float(close.max())
    low_52w = safe_float(close.min())
    pct_above_low = ((price - low_52w) / low_52w) if low_52w not in [0, np.nan] else np.nan
    pct_from_high = ((high_52w - price) / high_52w) if high_52w not in [0, np.nan] else np.nan

    criteria = [
        price > ma50 if not pd.isna(ma50) else False,
        price > ma150 if not pd.isna(ma150) else False,
        price > ma200 if not pd.isna(ma200) else False,
        ma50 > ma150 if not pd.isna(ma50) and not pd.isna(ma150) else False,
        ma150 > ma200 if not pd.isna(ma150) and not pd.isna(ma200) else False,
        ma200_rising,
        pct_above_low >= 0.30 if not pd.isna(pct_above_low) else False,
        pct_from_high <= 0.25 if not pd.isna(pct_from_high) else False,
    ]
    sepa_pass = all([
        price > ma50 > ma150 > ma200 if not any(pd.isna(x) for x in [ma50, ma150, ma200]) else False,
        ma200_rising,
        pct_above_low >= 0.30 if not pd.isna(pct_above_low) else False,
        pct_from_high <= 0.25 if not pd.isna(pct_from_high) else False,
    ])

    return {
        'symbol': symbol,
        'price': price,
        'ma50': ma50,
        'ma150': ma150,
        'ma200': ma200,
        'ma200_rising': ma200_rising,
        'pct_above_low': pct_above_low,
        'pct_from_high': pct_from_high,
        'sepa_pass': sepa_pass,
        'sepa_score': int(sum(criteria)),
        'stage': classify_stage(price, ma50, ma150, ma200, ma200_rising),
        'one_year_return': (price / safe_float(close.iloc[0]) - 1) if len(close) > 1 else np.nan,
    }


def download_close_frame(symbols):
    frame = yf.download(symbols, period='1y', auto_adjust=True, progress=False, threads=True, group_by='column')['Close']
    if isinstance(frame, pd.Series):
        frame = frame.to_frame(name=symbols[0])
    if isinstance(frame.columns, pd.MultiIndex):
        frame.columns = frame.columns.get_level_values(0)
    frame.index = pd.to_datetime(frame.index).tz_localize(None)
    return frame


def period_return(series, start_date):
    valid = series.dropna()
    if valid.empty:
        return np.nan
    eligible = valid[valid.index >= start_date]
    if eligible.empty:
        return np.nan
    start_price = safe_float(eligible.iloc[0])
    end_price = safe_float(valid.iloc[-1])
    if pd.isna(start_price) or pd.isna(end_price) or start_price == 0:
        return np.nan
    return (end_price / start_price) - 1


def build_performance_table(close_frame):
    end_date = close_frame.dropna(how='all').index.max()
    periods = {
        'YTD': pd.Timestamp(f'{end_date.year}-01-01'),
        '3M': end_date - pd.DateOffset(months=3),
        '6M': end_date - pd.DateOffset(months=6),
        '12M': end_date - pd.DateOffset(months=12),
    }
    rows = []
    for label, start_date in periods.items():
        etf_return = period_return(close_frame[SECTOR_ETF], start_date)
        qqq_return = period_return(close_frame[BENCHMARK], start_date)
        rows.append({
            'Period': label,
            SECTOR_ETF: etf_return,
            BENCHMARK: qqq_return,
            'Relative': etf_return - qqq_return if not pd.isna(etf_return) and not pd.isna(qqq_return) else np.nan,
        })
    return pd.DataFrame(rows), end_date.date().isoformat()


def fmt_pct(value, digits=1):
    if pd.isna(value):
        return 'N/A'
    return f"{value * 100:+.{digits}f}%"


def fmt_ratio(value, digits=1):
    if pd.isna(value):
        return 'N/A'
    return f'{value:.{digits}f}'


def fmt_market_cap(value):
    if pd.isna(value):
        return 'N/A'
    if value >= 1_000_000_000_000:
        return f'${value / 1_000_000_000_000:.1f}T'
    return f'${value / 1_000_000_000:.1f}B'


def fmt_est_revision(value):
    if pd.isna(value):
        return 'N/A'
    arrow = '↑' if value > 0 else '↓' if value < 0 else '→'
    return f'{arrow} ({value:.0f})'


def premium_discount(sector_value, benchmark_value):
    if pd.isna(sector_value) or pd.isna(benchmark_value) or benchmark_value == 0:
        return 'N/A'
    return fmt_pct((sector_value / benchmark_value) - 1)


quotes = pull_sector_quotes()
base_df = base_universe(quotes)
if len(base_df) < 10:
    raise SystemExit('Too few Technology stocks after filters.')

rows = []
skipped = []
for idx, row in base_df.iterrows():
    metrics = fetch_ticker_metrics(row)
    usable_fields = sum(int(not pd.isna(metrics[field])) for field in ['rev_growth', 'eps_growth', 'estimate_revision'])
    if usable_fields < 2:
        skipped.append({'symbol': metrics['symbol'], 'company': metrics['company'], 'reason': 'Sparse financial or revision data'})
    else:
        rows.append(metrics)
    time.sleep(0.35)

universe_df = pd.DataFrame(rows)
if universe_df.empty:
    raise SystemExit('All tickers failed enrichment.')

ranked_df = add_composite_scores(universe_df)
top20 = ranked_df.head(20).copy()

sepa_rows = []
for symbol in top20['symbol']:
    sepa_rows.append(sepa_screen(symbol))
    time.sleep(0.35)
sepa_df = pd.DataFrame(sepa_rows)

top20 = top20.merge(sepa_df, on='symbol', how='left', suffixes=('', '_sepa'))

close_frame = download_close_frame([SECTOR_ETF, BENCHMARK])
performance_table, data_date = build_performance_table(close_frame)
qqq_12m = performance_table.loc[performance_table['Period'] == '12M', BENCHMARK].iloc[0]

sector_forward_pe = universe_df['forward_pe'].dropna().median()
sector_ev_ebitda = universe_df['ev_to_ebitda'].dropna().median()
sector_ps = universe_df['price_to_sales'].dropna().median()
sector_gm = universe_df['gross_margin'].dropna().median()

qqq_info = yf.Ticker(BENCHMARK).info
qqq_forward_pe = safe_float(qqq_info.get('forwardPE'))
qqq_ev_ebitda = safe_float(qqq_info.get('enterpriseToEbitda'))
qqq_ps = safe_float(qqq_info.get('priceToSalesTrailing12Months'))
qqq_gm = safe_float(qqq_info.get('grossMargins'))

leader_cutoff = ranked_df['composite_score'].quantile(0.8)
leaders = top20.copy()
leaders['top_quintile'] = leaders['composite_score'] >= leader_cutoff
leaders['reasonable_valuation'] = leaders['forward_pe'].apply(lambda x: False if pd.isna(x) or pd.isna(sector_forward_pe) else x < 2 * sector_forward_pe)
leaders['positive_revision_30d'] = leaders['estimate_revision'].apply(lambda x: False if pd.isna(x) else x > 0)
leaders['leader_score'] = leaders[['top_quintile', 'reasonable_valuation', 'sepa_pass', 'positive_revision_30d']].sum(axis=1)
leaders = leaders[leaders['leader_score'] >= 3].sort_values(['leader_score', 'composite_score', 'estimate_revision'], ascending=[False, False, False]).head(10)

universe_csv = OUTPUT_DIR / f'technology-universe-{DATE_STR}.csv'
top20_csv = OUTPUT_DIR / f'technology-top20-growth-{DATE_STR}.csv'
sepa_csv = OUTPUT_DIR / f'technology-sepa-screen-{DATE_STR}.csv'
skipped_csv = OUTPUT_DIR / f'technology-skipped-{DATE_STR}.csv'
report_path = REPORTS_DIR / f'sector-{SECTOR_NAME}-{DATE_STR}.md'

ranked_df.sort_values('composite_score', ascending=False).to_csv(universe_csv, index=False)
top20.to_csv(top20_csv, index=False)
sepa_df.to_csv(sepa_csv, index=False)
pd.DataFrame(skipped).to_csv(skipped_csv, index=False)

lines = []
lines.append(f'# Sector Analysis: {SECTOR_NAME} — {DATE_STR}')
lines.append('')
lines.append('## Sector Overview')
lines.append(f'- Stocks analyzed: {len(universe_df)} (after filters: MCap ≥ $300M, Avg Vol ≥ 100K)')
lines.append(f'- Median market cap: {fmt_market_cap(universe_df["market_cap"].median())}')
lines.append(f'- Data date: {data_date} (source: Yahoo Finance via yfinance)')
lines.append(f'- Ranked universe: {len(ranked_df)} stocks; skipped for sparse data: {len(skipped)}')
lines.append('')
lines.append('## Performance vs QQQ')
lines.append(f'| Period | {SECTOR_ETF} | {BENCHMARK} | Relative |')
lines.append('|---|---|---|---|')
for _, perf_row in performance_table.iterrows():
    lines.append(f'| {perf_row["Period"]} | {fmt_pct(perf_row[SECTOR_ETF])} | {fmt_pct(perf_row[BENCHMARK])} | {fmt_pct(perf_row["Relative"])} |')
lines.append('')
lines.append('## Sector Valuation Summary')
lines.append('| Metric | Sector Median | QQQ | Premium/Discount |')
lines.append('|---|---|---|---|')
lines.append(f'| Forward P/E | {fmt_ratio(sector_forward_pe)} | {fmt_ratio(qqq_forward_pe)} | {premium_discount(sector_forward_pe, qqq_forward_pe)} |')
lines.append(f'| EV/EBITDA | {fmt_ratio(sector_ev_ebitda)} | {fmt_ratio(qqq_ev_ebitda)} | {premium_discount(sector_ev_ebitda, qqq_ev_ebitda)} |')
lines.append(f'| P/S (TTM) | {fmt_ratio(sector_ps)} | {fmt_ratio(qqq_ps)} | {premium_discount(sector_ps, qqq_ps)} |')
lines.append(f'| Gross Margin | {fmt_pct(sector_gm)} | {fmt_pct(qqq_gm)} | {premium_discount(sector_gm, qqq_gm)} |')
lines.append('')
lines.append('## Top 20 Stocks by Growth Rank')
lines.append('| Rank | Ticker | Company | Rev Growth | EPS Growth | Est Rev | Fwd P/E | EV/EBITDA | Score |')
lines.append('|---|---|---|---|---|---|---|---|---|')
for idx, r in top20.iterrows():
    lines.append(
        f'| {idx + 1} | {r["symbol"]} | {r["company"]} | {fmt_pct(r["rev_growth"])} | {fmt_pct(r["eps_growth"])} | {fmt_est_revision(r["estimate_revision"])} | {fmt_ratio(r["forward_pe"])} | {fmt_ratio(r["ev_to_ebitda"])} | {r["composite_score"]:.0f} |'
    )
lines.append('')
lines.append('## SEPA-Qualifying Stocks')
lines.append('| Ticker | Price | 50MA | 150MA | 200MA | 200MA Rising | % Above 52W Low | % From 52W High | Pass |')
lines.append('|---|---|---|---|---|---|---|---|---|')
for _, r in top20.iterrows():
    lines.append(
        f'| {r["symbol"]} | {fmt_ratio(r["price_sepa"] if "price_sepa" in r else r["price"])} | {fmt_ratio(r["ma50"])} | {fmt_ratio(r["ma150"])} | {fmt_ratio(r["ma200"])} | {"Yes" if bool(r["ma200_rising"]) else "No"} | {fmt_pct(r["pct_above_low"])} | {fmt_pct(r["pct_from_high"])} | {"Yes" if bool(r["sepa_pass"]) else "No"} |'
    )
lines.append('')
lines.append('## Sector Leaders Shortlist')
lines.append('')
if leaders.empty:
    lines.append('No stocks met at least 3 of 4 leader criteria on this run.')
else:
    for idx, r in enumerate(leaders.itertuples(index=False), start=1):
        relative_12m = r.one_year_return - qqq_12m if not pd.isna(r.one_year_return) and not pd.isna(qqq_12m) else np.nan
        thesis_bits = []
        if not pd.isna(relative_12m):
            thesis_bits.append(f'12M return {fmt_pct(r.one_year_return)} vs QQQ {fmt_pct(qqq_12m)}')
        if not pd.isna(r.qoq_revenue_growth):
            thesis_bits.append(f'quarterly revenue momentum {fmt_pct(r.qoq_revenue_growth)}')
        if bool(r.sepa_pass):
            thesis_bits.append('meets the quick SEPA template')
        else:
            thesis_bits.append('shows mixed technicals despite strong growth')
        thesis = '; '.join(thesis_bits[:3]).capitalize() + '.'
        lines.append(f'### {idx}. {r.symbol} — {r.company}')
        lines.append(f'- **Growth:** Rev {fmt_pct(r.rev_growth)}, EPS {fmt_pct(r.eps_growth)}, estimates revising {fmt_est_revision(r.estimate_revision)}')
        lines.append(f'- **Valuation:** Fwd P/E {fmt_ratio(r.forward_pe)} (vs sector median {fmt_ratio(sector_forward_pe)})')
        lines.append(f'- **Technical:** SEPA {int(r.sepa_score)}/8, {r.stage}, quick-screen pattern check only')
        lines.append(f'- **Thesis:** {thesis}')
        lines.append('')
lines.append('## Macro Context')
lines.append('### Tailwinds')
lines.append('- AI infrastructure, cloud, and enterprise software spending remain the clearest demand drivers across large-cap Technology names.')
lines.append('- Positive 30-day estimate revision breadth in the top-ranked cohort suggests earnings expectations are still moving higher.')
lines.append('- XLK has outperformed QQQ across most trailing windows in this study, supporting relative-strength leadership for the sector.')
lines.append('')
lines.append('### Headwinds')
lines.append('- Median forward multiples are elevated for many software and semiconductor leaders, leaving less room for execution misses.')
lines.append('- Several top-growth names still fail parts of the quick SEPA template, so leadership is selective rather than broad-based.')
lines.append('- Any slowdown in hyperscaler capex, enterprise IT budgets, or broader risk appetite could narrow the sector’s lead over QQQ.')
lines.append('')
lines.append(f'_Additional outputs saved: `{universe_csv.name}`, `{top20_csv.name}`, `{sepa_csv.name}`, `{skipped_csv.name}`._')

report_path.write_text('\n'.join(lines), encoding='utf-8')
print(f'Report written to {report_path}')
print(f'Universe rows: {len(universe_df)} | Top20 rows: {len(top20)} | Leaders: {len(leaders)} | Skipped: {len(skipped)}')
