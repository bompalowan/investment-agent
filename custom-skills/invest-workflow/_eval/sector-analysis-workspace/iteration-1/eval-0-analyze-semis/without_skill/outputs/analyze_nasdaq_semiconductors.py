from __future__ import annotations

import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

OUTPUT_DIR = Path(__file__).resolve().parent
UTC_NOW = datetime.now(timezone.utc)
DATE_STR = UTC_NOW.date().isoformat()
TIMESTAMP_STR = UTC_NOW.strftime('%Y-%m-%d %H:%M:%S UTC')
EXCHANGES = ['NMS', 'NGM', 'NCM']
INDUSTRY = 'Semiconductors'
MIN_MARKET_CAP = 300_000_000
MIN_AVG_VOLUME = 100_000


def safe_num(value):
    try:
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        number = float(value)
        if math.isnan(number) or math.isinf(number):
            return None
        return number
    except Exception:
        return None


def pct_text(value: float | None, digits: int = 1) -> str:
    return f'{value:+.{digits}f}%' if value is not None and pd.notna(value) else 'N/A'


def money_text(value: float | None) -> str:
    if value is None or pd.isna(value):
        return 'N/A'
    value = float(value)
    if abs(value) >= 1e12:
        return f'${value/1e12:.2f}T'
    if abs(value) >= 1e9:
        return f'${value/1e9:.2f}B'
    if abs(value) >= 1e6:
        return f'${value/1e6:.0f}M'
    return f'${value:,.0f}'


def number_text(value: float | None, digits: int = 1) -> str:
    return f'{value:,.{digits}f}' if value is not None and pd.notna(value) else 'N/A'


def parse_rating(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return float(str(value).split(' - ')[0])
    except Exception:
        return None


def zscore(series: pd.Series, invert: bool = False) -> pd.Series:
    numeric = pd.to_numeric(series, errors='coerce')
    std = numeric.std(skipna=True)
    if std and not pd.isna(std) and std > 0:
        z = (numeric - numeric.mean(skipna=True)) / std
    else:
        z = numeric * 0
    if invert:
        z = -z
    return z.fillna(0.0)


def screening_query() -> object:
    return yf.EquityQuery(
        'and',
        [
            yf.EquityQuery('is-in', ['exchange', *EXCHANGES]),
            yf.EquityQuery('eq', ['industry', INDUSTRY]),
        ],
    )


def fetch_semiconductor_quotes() -> list[dict]:
    query = screening_query()
    offset = 0
    size = 250
    quotes: list[dict] = []
    while True:
        response = yf.screen(query, offset=offset, size=size, sortField='intradaymarketcap', sortAsc=False)
        batch = response.get('quotes', []) or []
        if not batch:
            break
        quotes.extend(batch)
        offset += len(batch)
        if len(batch) < size:
            break
        time.sleep(0.25)
    return quotes


def flatten_quotes(quotes: list[dict]) -> pd.DataFrame:
    rows = []
    for quote in quotes:
        rows.append(
            {
                'symbol': quote.get('symbol'),
                'name': quote.get('shortName') or quote.get('longName') or quote.get('displayName') or quote.get('symbol'),
                'exchange': quote.get('exchange'),
                'industry': quote.get('industry') or INDUSTRY,
                'market_cap': safe_num(quote.get('marketCap') or quote.get('intradaymarketcap')),
                'price': safe_num(quote.get('regularMarketPrice')),
                'avg_volume_3m': safe_num(quote.get('averageDailyVolume3Month')),
                'forward_pe': safe_num(quote.get('forwardPE')),
                'trailing_pe': safe_num(quote.get('trailingPE')),
                'eps_current_year': safe_num(quote.get('epsCurrentYear')),
                'eps_forward': safe_num(quote.get('epsForward')),
                'rating_text': quote.get('averageAnalystRating'),
                'analyst_rating_num': parse_rating(quote.get('averageAnalystRating')),
                'target_mean_price': safe_num(quote.get('targetMeanPrice')),
                'fifty_day_avg_screen': safe_num(quote.get('fiftyDayAverage')),
                'two_hundred_day_avg_screen': safe_num(quote.get('twoHundredDayAverage')),
                'fifty_two_week_change_pct_screen': safe_num(quote.get('fiftyTwoWeekChangePercent')),
                'fifty_two_week_high_screen': safe_num(quote.get('fiftyTwoWeekHigh')),
                'fifty_two_week_low_screen': safe_num(quote.get('fiftyTwoWeekLow')),
            }
        )
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.drop_duplicates(subset=['symbol']).sort_values('market_cap', ascending=False, na_position='last').reset_index(drop=True)
    return df


def download_price_history(symbols: list[str]) -> pd.DataFrame:
    data = yf.download(symbols + ['QQQ'], period='1y', interval='1d', auto_adjust=True, progress=False, threads=True)
    close = data['Close'] if isinstance(data.columns, pd.MultiIndex) else data
    return close.ffill()


def compute_return(series: pd.Series, lookback: int) -> float | None:
    clean = series.dropna()
    if len(clean) <= lookback:
        return None
    last = clean.iloc[-1]
    base = clean.iloc[-(lookback + 1)]
    if base == 0 or pd.isna(last) or pd.isna(base):
        return None
    return ((last / base) - 1) * 100


def compute_history_metrics(close: pd.DataFrame, symbols: list[str]) -> pd.DataFrame:
    rows = []
    qqq_series = close['QQQ'].dropna()
    qqq_returns = {
        'qqq_return_3m_pct': compute_return(qqq_series, 63),
        'qqq_return_6m_pct': compute_return(qqq_series, 126),
        'qqq_return_12m_pct': compute_return(qqq_series, min(250, max(len(qqq_series) - 2, 1))),
    }
    for symbol in symbols:
        if symbol not in close.columns:
            continue
        series = close[symbol].dropna()
        if len(series) < 210:
            continue
        price = safe_num(series.iloc[-1])
        ma50 = safe_num(series.tail(50).mean())
        ma150 = safe_num(series.tail(150).mean())
        ma200 = safe_num(series.tail(200).mean())
        ma200_old = safe_num(series.iloc[-220:-20].tail(200).mean()) if len(series) >= 220 else None
        high_52w = safe_num(series.tail(252).max())
        low_52w = safe_num(series.tail(252).min())
        return_3m = compute_return(series, 63)
        return_6m = compute_return(series, 126)
        return_12m = compute_return(series, min(250, max(len(series) - 2, 1)))
        rows.append(
            {
                'symbol': symbol,
                'price_hist': price,
                'ma50_hist': ma50,
                'ma150_hist': ma150,
                'ma200_hist': ma200,
                'ma200_old_hist': ma200_old,
                'high_52w_hist': high_52w,
                'low_52w_hist': low_52w,
                'return_3m_pct': return_3m,
                'return_6m_pct': return_6m,
                'return_12m_pct': return_12m,
                'vs_qqq_3m_pct': None if return_3m is None or qqq_returns['qqq_return_3m_pct'] is None else return_3m - qqq_returns['qqq_return_3m_pct'],
                'vs_qqq_6m_pct': None if return_6m is None or qqq_returns['qqq_return_6m_pct'] is None else return_6m - qqq_returns['qqq_return_6m_pct'],
                'vs_qqq_12m_pct': None if return_12m is None or qqq_returns['qqq_return_12m_pct'] is None else return_12m - qqq_returns['qqq_return_12m_pct'],
                'ma200_rising': ma200_old is not None and ma200 is not None and ma200 > ma200_old,
                'below_52w_high_pct': None if price is None or high_52w in (None, 0) else ((high_52w - price) / high_52w) * 100,
                'above_52w_low_pct': None if price is None or low_52w in (None, 0) else ((price / low_52w) - 1) * 100,
            }
        )
    return pd.DataFrame(rows), qqq_returns


def enrich_and_rank(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    if df.empty:
        return df, df
    df = df.copy()
    df['market_cap_tier'] = pd.cut(
        df['market_cap'],
        bins=[-1, 2e9, 10e9, 200e9, float('inf')],
        labels=['Small', 'Mid', 'Large', 'Mega'],
    ).astype('object').fillna('Unknown')
    df['eps_growth_forward_pct'] = df.apply(
        lambda row: None
        if row['eps_current_year'] in (None, 0) or row['eps_forward'] is None or row['eps_current_year'] <= 0
        else ((row['eps_forward'] / row['eps_current_year']) - 1) * 100,
        axis=1,
    )
    df['target_upside_pct'] = df.apply(
        lambda row: None
        if row['price'] in (None, 0) or row['target_mean_price'] is None
        else ((row['target_mean_price'] / row['price']) - 1) * 100,
        axis=1,
    )
    df['meets_liquidity_filter'] = (df['market_cap'].fillna(0) >= MIN_MARKET_CAP) & (df['avg_volume_3m'].fillna(0) >= MIN_AVG_VOLUME)
    df['price_over_50d'] = df['price_hist'] > df['ma50_hist']
    df['price_over_150d'] = df['price_hist'] > df['ma150_hist']
    df['price_over_200d'] = df['price_hist'] > df['ma200_hist']
    df['ma_stack_bullish'] = (df['ma50_hist'] > df['ma150_hist']) & (df['ma150_hist'] > df['ma200_hist'])
    df['within_15pct_high'] = df['below_52w_high_pct'].apply(lambda x: x is not None and pd.notna(x) and x <= 15)
    df['above_30pct_low'] = df['above_52w_low_pct'].apply(lambda x: x is not None and pd.notna(x) and x >= 30)
    df['sepa_points'] = (
        df['price_over_50d'].astype(int)
        + df['price_over_150d'].astype(int)
        + df['price_over_200d'].astype(int)
        + df['ma_stack_bullish'].astype(int)
        + df['ma200_rising'].fillna(False).astype(int)
        + df['within_15pct_high'].astype(int)
        + df['above_30pct_low'].astype(int)
    )
    df['trend_pass'] = df['sepa_points'] >= 5

    coverage = df[df['meets_liquidity_filter']].copy()
    coverage['composite_score'] = (
        zscore(coverage['return_12m_pct']) * 0.30
        + zscore(coverage['return_6m_pct']) * 0.20
        + zscore(coverage['return_3m_pct']) * 0.10
        + zscore(coverage['eps_growth_forward_pct']) * 0.20
        + zscore(coverage['target_upside_pct']) * 0.10
        + zscore(coverage['analyst_rating_num'], invert=True) * 0.10
    )
    coverage['value_score'] = zscore(coverage['forward_pe'], invert=True) * 0.5 + zscore(coverage['eps_growth_forward_pct']) * 0.5
    coverage = coverage.sort_values(['composite_score', 'market_cap'], ascending=[False, False]).reset_index(drop=True)
    coverage['rank'] = range(1, len(coverage) + 1)
    return df, coverage


def median_or_none(series: pd.Series) -> float | None:
    numeric = pd.to_numeric(series, errors='coerce').dropna()
    return None if numeric.empty else float(numeric.median())


def mean_or_none(series: pd.Series) -> float | None:
    numeric = pd.to_numeric(series, errors='coerce').dropna()
    return None if numeric.empty else float(numeric.mean())


def render_markdown(raw_df: pd.DataFrame, ranked_df: pd.DataFrame, qqq_returns: dict, output_path: Path) -> None:
    total_count = len(raw_df)
    filtered_count = int(raw_df['meets_liquidity_filter'].sum()) if not raw_df.empty else 0
    total_mcap = raw_df['market_cap'].fillna(0).sum()
    median_mcap = median_or_none(raw_df['market_cap'])
    avg_forward_pe = mean_or_none(raw_df['forward_pe'])
    avg_eps_growth = mean_or_none(ranked_df['eps_growth_forward_pct'])
    median_12m = median_or_none(ranked_df['return_12m_pct'])
    median_vs_qqq = median_or_none(ranked_df['vs_qqq_12m_pct'])
    trend_pass_count = int(ranked_df['trend_pass'].sum()) if not ranked_df.empty else 0

    leaders = ranked_df.head(15)
    quality_leaders = ranked_df[(ranked_df['eps_current_year'] > 0) & (ranked_df['forward_pe'] > 0)].sort_values(['composite_score', 'market_cap'], ascending=[False, False]).head(10)
    large_cap_leaders = ranked_df[ranked_df['market_cap'] >= 10_000_000_000].sort_values(['composite_score', 'market_cap'], ascending=[False, False]).head(10)
    value_names = ranked_df[(ranked_df['forward_pe'] > 0) & (ranked_df['eps_growth_forward_pct'] > 0)].sort_values(['value_score', 'market_cap'], ascending=[False, False]).head(10)
    strong_trend = ranked_df.sort_values(['sepa_points', 'return_6m_pct', 'market_cap'], ascending=[False, False, False]).head(10)
    laggards = ranked_df.sort_values(['return_12m_pct', 'return_6m_pct'], ascending=[True, True]).head(10)
    mega_caps = ranked_df.sort_values('market_cap', ascending=False).head(10)
    tier_counts = ranked_df['market_cap_tier'].value_counts().reindex(['Mega', 'Large', 'Mid', 'Small'], fill_value=0)

    lines: list[str] = []
    lines.append(f'# NASDAQ semiconductor stocks analysis — {DATE_STR}')
    lines.append('')
    lines.append('> Research only, not financial advice.')
    lines.append(f'> Data date: {DATE_STR}  ') 
    lines.append(f'> Scan timestamp: {TIMESTAMP_STR}  ')
    lines.append('> Source: Yahoo Finance via yfinance')
    lines.append('')
    lines.append('## Scope and method')
    lines.append('')
    lines.append(f'- Universe: NASDAQ-listed equities on NMS/NGM/NCM where `industry = "{INDUSTRY}"` in the Yahoo Finance screener.')
    lines.append(f'- Total semiconductor tickers returned: **{total_count}**.')
    lines.append(f'- Investable screen used for ranking: **market cap ≥ {money_text(MIN_MARKET_CAP)}** and **3-month average volume ≥ {MIN_AVG_VOLUME:,} shares/day** ({filtered_count} names passed).')
    lines.append('- Ranking blends momentum, forward EPS growth, analyst stance, and target-price upside. Technicals use price history versus 50/150/200-day moving averages and 52-week range.')
    lines.append('- Caveat: this captures the screener industry `Semiconductors`; adjacent equipment/materials names may sit in separate industries.')
    lines.append('')
    lines.append('## Sector snapshot')
    lines.append('')
    lines.append(f'- Aggregate market cap: **{money_text(total_mcap)}**')
    lines.append(f'- Median market cap: **{money_text(median_mcap)}**')
    lines.append(f'- Average forward P/E: **{number_text(avg_forward_pe, 1)}x**')
    lines.append(f'- Average forward EPS growth proxy (`epsForward / epsCurrentYear - 1`): **{pct_text(avg_eps_growth)}**')
    lines.append(f'- Median 12-month return across ranked names: **{pct_text(median_12m)}**')
    lines.append(f'- Median 12-month excess return vs QQQ: **{pct_text(median_vs_qqq)}**')
    lines.append(f'- QQQ benchmark returns: **3M {pct_text(qqq_returns.get("qqq_return_3m_pct"))}**, **6M {pct_text(qqq_returns.get("qqq_return_6m_pct"))}**, **12M {pct_text(qqq_returns.get("qqq_return_12m_pct"))}**')
    lines.append(f'- Trend-pass count (SEPA-style 7-point check, pass = 5+): **{trend_pass_count} / {len(ranked_df)}**')
    lines.append(f'- Ranked universe by market-cap tier: **Mega {int(tier_counts["Mega"])}**, **Large {int(tier_counts["Large"])}**, **Mid {int(tier_counts["Mid"])}**, **Small {int(tier_counts["Small"])}**')
    lines.append('')

    def add_table(title: str, df: pd.DataFrame, cols: list[tuple[str, str]]):
        lines.append(f'## {title}')
        lines.append('')
        headers = '| ' + ' | '.join(label for _, label in cols) + ' |'
        sep = '| ' + ' | '.join(['---'] * len(cols)) + ' |'
        lines.append(headers)
        lines.append(sep)
        for _, row in df.iterrows():
            rendered = []
            for col, _label in cols:
                value = row[col]
                if col in {'market_cap'}:
                    rendered.append(money_text(value))
                elif col in {'price', 'forward_pe', 'trailing_pe'}:
                    rendered.append(number_text(value, 1))
                elif col in {'return_3m_pct', 'return_6m_pct', 'return_12m_pct', 'vs_qqq_12m_pct', 'eps_growth_forward_pct', 'target_upside_pct'}:
                    rendered.append(pct_text(value))
                elif col == 'sepa_points':
                    rendered.append(str(int(value)) if pd.notna(value) else 'N/A')
                elif col == 'analyst_rating_num':
                    rendered.append(number_text(value, 1))
                elif col == 'trend_pass':
                    rendered.append('Yes' if bool(value) else 'No')
                else:
                    rendered.append(str(value))
            lines.append('| ' + ' | '.join(rendered) + ' |')
        lines.append('')

    add_table(
        'Top ranked semiconductor names',
        leaders[['rank', 'symbol', 'name', 'market_cap', 'return_12m_pct', 'vs_qqq_12m_pct', 'eps_growth_forward_pct', 'forward_pe', 'sepa_points', 'trend_pass']].copy(),
        [('rank', 'Rank'), ('symbol', 'Ticker'), ('name', 'Company'), ('market_cap', 'MCap'), ('return_12m_pct', '12M Return'), ('vs_qqq_12m_pct', 'vs QQQ'), ('eps_growth_forward_pct', 'Fwd EPS Growth'), ('forward_pe', 'Fwd P/E'), ('sepa_points', 'Trend Pts'), ('trend_pass', 'Trend Pass')],
    )
    add_table(
        'Largest NASDAQ semiconductor stocks',
        mega_caps[['symbol', 'name', 'market_cap', 'return_12m_pct', 'forward_pe', 'eps_growth_forward_pct', 'analyst_rating_num']].copy(),
        [('symbol', 'Ticker'), ('name', 'Company'), ('market_cap', 'MCap'), ('return_12m_pct', '12M Return'), ('forward_pe', 'Fwd P/E'), ('eps_growth_forward_pct', 'Fwd EPS Growth'), ('analyst_rating_num', 'Rating')],
    )
    add_table(
        'Quality leaders (positive EPS + positive forward P/E)',
        quality_leaders[['symbol', 'name', 'market_cap', 'return_12m_pct', 'eps_growth_forward_pct', 'forward_pe', 'sepa_points']].copy(),
        [('symbol', 'Ticker'), ('name', 'Company'), ('market_cap', 'MCap'), ('return_12m_pct', '12M Return'), ('eps_growth_forward_pct', 'Fwd EPS Growth'), ('forward_pe', 'Fwd P/E'), ('sepa_points', 'Trend Pts')],
    )
    add_table(
        'Best large-cap setups ($10B+ market cap)',
        large_cap_leaders[['symbol', 'name', 'market_cap', 'return_12m_pct', 'eps_growth_forward_pct', 'forward_pe', 'sepa_points']].copy(),
        [('symbol', 'Ticker'), ('name', 'Company'), ('market_cap', 'MCap'), ('return_12m_pct', '12M Return'), ('eps_growth_forward_pct', 'Fwd EPS Growth'), ('forward_pe', 'Fwd P/E'), ('sepa_points', 'Trend Pts')],
    )
    add_table(
        'Best value-growth setups',
        value_names[['symbol', 'name', 'market_cap', 'forward_pe', 'eps_growth_forward_pct', 'target_upside_pct', 'return_12m_pct']].copy(),
        [('symbol', 'Ticker'), ('name', 'Company'), ('market_cap', 'MCap'), ('forward_pe', 'Fwd P/E'), ('eps_growth_forward_pct', 'Fwd EPS Growth'), ('target_upside_pct', 'Target Upside'), ('return_12m_pct', '12M Return')],
    )
    add_table(
        'Strongest technical trend setups',
        strong_trend[['symbol', 'name', 'sepa_points', 'trend_pass', 'return_6m_pct', 'return_12m_pct', 'market_cap']].copy(),
        [('symbol', 'Ticker'), ('name', 'Company'), ('sepa_points', 'Trend Pts'), ('trend_pass', 'Trend Pass'), ('return_6m_pct', '6M Return'), ('return_12m_pct', '12M Return'), ('market_cap', 'MCap')],
    )
    add_table(
        'Weakest momentum names',
        laggards[['symbol', 'name', 'return_6m_pct', 'return_12m_pct', 'vs_qqq_12m_pct', 'forward_pe', 'sepa_points']].copy(),
        [('symbol', 'Ticker'), ('name', 'Company'), ('return_6m_pct', '6M Return'), ('return_12m_pct', '12M Return'), ('vs_qqq_12m_pct', 'vs QQQ'), ('forward_pe', 'Fwd P/E'), ('sepa_points', 'Trend Pts')],
    )

    lines.append('## Takeaways')
    lines.append('')
    if not leaders.empty:
        top = leaders.iloc[0]
        lines.append(f'- **Leadership remains concentrated in large caps.** The top-ranked name is **{top["symbol"]}**, supported by {pct_text(top["return_12m_pct"])} 12-month performance, {pct_text(top["eps_growth_forward_pct"])} forward EPS growth, and a {number_text(top["forward_pe"], 1)}x forward P/E.')
    if not value_names.empty:
        vg = value_names.iloc[0]
        lines.append(f'- **Value is not dead in semis.** **{vg["symbol"]}** screens best on value-growth balance with {number_text(vg["forward_pe"], 1)}x forward P/E and {pct_text(vg["eps_growth_forward_pct"])} forward EPS growth.')
    if not laggards.empty:
        weak = laggards.iloc[0]
        lines.append(f'- **Dispersion is wide.** The weakest ranked momentum profile is **{weak["symbol"]}**, lagging QQQ by {pct_text(weak["vs_qqq_12m_pct"])} over 12 months.')
    lines.append(f'- **Breadth is decent but not universal.** Only **{trend_pass_count}** names cleared the 5-of-7 technical trend test, so stock selection still matters inside the group.')
    lines.append('')
    lines.append('## Key risks to monitor')
    lines.append('')
    lines.append('- AI/data-center demand may stay strong, but the group remains cyclical; a digestion in hyperscaler capex would hit earnings expectations quickly.')
    lines.append('- Export controls and geopolitics still matter, especially for names with meaningful China exposure or advanced-node dependencies.')
    lines.append('- Several leaders trade on aggressive growth expectations; if EPS revisions flatten, multiple compression can overwhelm still-positive revenue growth.')
    lines.append('- Smaller fabless and memory names can swing sharply with pricing cycles, inventory corrections, and customer concentration.')
    lines.append('')
    lines.append('## Output files')
    lines.append('')
    lines.append('- `nasdaq_semiconductors_raw.csv` — screener output plus derived price-history metrics.')
    lines.append('- `nasdaq_semiconductors_ranked.csv` — ranked investable universe with composite scores.')
    lines.append('- `nasdaq_semiconductors_summary.json` — metadata and benchmark stats.')
    lines.append('')
    output_path.write_text('\n'.join(lines), encoding='utf-8')


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    quotes = fetch_semiconductor_quotes()
    raw_df = flatten_quotes(quotes)
    if raw_df.empty:
        raise RuntimeError('No semiconductor tickers were returned by yfinance screen.')

    symbols = raw_df['symbol'].dropna().tolist()
    close = download_price_history(symbols)
    history_df, qqq_returns = compute_history_metrics(close, symbols)
    merged = raw_df.merge(history_df, on='symbol', how='left')
    merged['price'] = merged['price'].fillna(merged['price_hist'])
    enriched_df, ranked_df = enrich_and_rank(merged)

    raw_csv = OUTPUT_DIR / 'nasdaq_semiconductors_raw.csv'
    ranked_csv = OUTPUT_DIR / 'nasdaq_semiconductors_ranked.csv'
    summary_json = OUTPUT_DIR / 'nasdaq_semiconductors_summary.json'
    report_md = OUTPUT_DIR / 'nasdaq_semiconductor_analysis.md'

    enriched_df.sort_values(['market_cap', 'symbol'], ascending=[False, True]).to_csv(raw_csv, index=False)
    ranked_df.to_csv(ranked_csv, index=False)

    summary = {
        'data_date': DATE_STR,
        'scan_timestamp_utc': TIMESTAMP_STR,
        'source': 'Yahoo Finance via yfinance',
        'universe': {
            'industry': INDUSTRY,
            'exchanges': EXCHANGES,
            'total_screened': int(len(enriched_df)),
            'passed_liquidity_filter': int(len(ranked_df)),
            'min_market_cap': MIN_MARKET_CAP,
            'min_avg_volume_3m': MIN_AVG_VOLUME,
        },
        'benchmark': qqq_returns,
        'top_ranked_symbols': ranked_df['symbol'].head(10).tolist(),
        'trend_pass_symbols': ranked_df.loc[ranked_df['trend_pass'], 'symbol'].tolist(),
    }
    summary_json.write_text(json.dumps(summary, indent=2), encoding='utf-8')
    render_markdown(enriched_df, ranked_df, qqq_returns, report_md)

    print(f'Wrote {report_md.name}, {raw_csv.name}, {ranked_csv.name}, and {summary_json.name}')


if __name__ == '__main__':
    main()
