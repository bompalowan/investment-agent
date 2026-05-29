from __future__ import annotations

import csv
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import yfinance as yf

OUTPUT_DIR = Path(__file__).resolve().parent
UTC_NOW = datetime.now(timezone.utc)
DATE_STR = UTC_NOW.date().isoformat()
TIMESTAMP_STR = UTC_NOW.strftime('%Y-%m-%d %H:%M:%S UTC')

SECTORS = [
    'Technology',
    'Healthcare',
    'Financial Services',
    'Consumer Cyclical',
    'Consumer Defensive',
    'Industrials',
    'Energy',
    'Real Estate',
    'Basic Materials',
    'Utilities',
    'Communication Services',
]

EXCHANGES = ['NMS', 'NGM', 'NCM']


@dataclass(frozen=True)
class Tier:
    name: str
    builder: Callable[[], object]


def exchange_query() -> object:
    return yf.EquityQuery('is-in', ['exchange', *EXCHANGES])


def tier_gt_lt(name: str, low: float | None, high: float | None, low_inclusive: bool = True, high_inclusive: bool = False) -> Tier:
    def build() -> object:
        parts = [exchange_query()]
        if low is not None:
            op = 'gte' if low_inclusive else 'gt'
            parts.append(yf.EquityQuery(op, ['intradaymarketcap', low]))
        if high is not None:
            op = 'lte' if high_inclusive else 'lt'
            parts.append(yf.EquityQuery(op, ['intradaymarketcap', high]))
        return yf.EquityQuery('and', parts)

    return Tier(name, build)


TIERS = [
    tier_gt_lt('Mega', 200_000_000_000, None, low_inclusive=False),
    tier_gt_lt('Large', 10_000_000_000, 200_000_000_000, low_inclusive=True, high_inclusive=True),
    tier_gt_lt('Mid', 2_000_000_000, 10_000_000_000, low_inclusive=True, high_inclusive=False),
    tier_gt_lt('Small', 300_000_000, 2_000_000_000, low_inclusive=True, high_inclusive=False),
    tier_gt_lt('Micro', None, 300_000_000, high_inclusive=False),
]


def with_retry(func: Callable[[], dict], label: str, retries: int = 4, sleep_seconds: float = 1.5) -> dict:
    last_exc = None
    for attempt in range(1, retries + 1):
        try:
            return func()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt == retries:
                raise RuntimeError(f'{label} failed after {retries} attempts: {exc}') from exc
            time.sleep(sleep_seconds * attempt)
    raise RuntimeError(f'{label} failed unexpectedly: {last_exc}')


def get_total(query: object, label: str) -> int:
    response = with_retry(lambda: yf.screen(query, offset=0, size=1), label)
    return int(response.get('total', 0))


def fetch_symbols_for_exchange(exchange: str) -> list[dict]:
    quotes: list[dict] = []
    base_query = yf.EquityQuery('eq', ['exchange', exchange])
    offset = 0
    size = 250
    while True:
        response = with_retry(
            lambda q=base_query, off=offset, sz=size: yf.screen(q, offset=off, size=sz, sortField='ticker', sortAsc=True),
            f'fetch {exchange} offset {offset}',
        )
        batch = response.get('quotes', []) or []
        if not batch:
            break
        for item in batch:
            quotes.append(
                {
                    'symbol': item.get('symbol'),
                    'exchange': item.get('exchange'),
                    'fullExchangeName': item.get('fullExchangeName'),
                    'quoteType': item.get('quoteType'),
                    'longName': item.get('longName') or item.get('shortName') or '',
                }
            )
        offset += len(batch)
        if len(batch) < size:
            break
        time.sleep(0.2)
    return quotes


def build_sector_query(sector: str, tier: Tier | None = None) -> object:
    parts = [exchange_query(), yf.EquityQuery('eq', ['sector', sector])]
    if tier is not None:
        tier_query = tier.builder()
        tier_parts = tier_query.operands if getattr(tier_query, 'operator', '').lower() == 'and' else [tier_query]
        parts.extend(tier_parts)
    return yf.EquityQuery('and', parts)


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open('w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def fmt_count(value: int) -> str:
    return f'{value:,}'


def fmt_pct(value: float) -> str:
    return f'{value:.1f}%'


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    exchange_quotes: list[dict] = []
    exchange_totals: dict[str, int] = {}
    for exchange in EXCHANGES:
        quotes = fetch_symbols_for_exchange(exchange)
        exchange_quotes.extend(quotes)
        exchange_totals[exchange] = len(quotes)

    unique_symbols = {}
    duplicate_symbols = set()
    for row in exchange_quotes:
        symbol = row['symbol']
        if symbol in unique_symbols:
            duplicate_symbols.add(symbol)
        else:
            unique_symbols[symbol] = row

    total_unique = len(unique_symbols)
    overall_query = exchange_query()
    reported_total = get_total(overall_query, 'overall total')

    tier_totals = {tier.name: get_total(tier.builder(), f'{tier.name} total') for tier in TIERS}
    overall_unknown_market_cap = total_unique - sum(tier_totals.values())

    matrix: dict[str, dict[str, int]] = {}
    sector_totals: dict[str, int] = {}
    for sector in SECTORS:
        sector_total = get_total(build_sector_query(sector), f'{sector} total')
        sector_totals[sector] = sector_total
        matrix[sector] = {}
        for tier in TIERS:
            matrix[sector][tier.name] = get_total(build_sector_query(sector, tier), f'{sector} {tier.name}')

    known_sector_total = sum(sector_totals.values())
    unknown_sector_total = total_unique - known_sector_total
    unknown_sector_tiers = {
        tier.name: tier_totals[tier.name] - sum(matrix[sector][tier.name] for sector in SECTORS)
        for tier in TIERS
    }
    unknown_sector_unknown_market_cap = unknown_sector_total - sum(unknown_sector_tiers.values())

    sector_rows: list[dict] = []
    for sector in SECTORS:
        row = {'Sector': sector}
        row.update({tier.name: matrix[sector][tier.name] for tier in TIERS})
        unknown_mcap = sector_totals[sector] - sum(matrix[sector][tier.name] for tier in TIERS)
        row['Unknown MCap'] = unknown_mcap
        row['Total'] = sector_totals[sector]
        row['Share %'] = round((sector_totals[sector] / total_unique) * 100, 2) if total_unique else 0.0
        sector_rows.append(row)

    sector_rows.append(
        {
            'Sector': 'Unclassified',
            **unknown_sector_tiers,
            'Unknown MCap': unknown_sector_unknown_market_cap,
            'Total': unknown_sector_total,
            'Share %': round((unknown_sector_total / total_unique) * 100, 2) if total_unique else 0.0,
        }
    )

    sector_rows_sorted = sorted(sector_rows[:-1], key=lambda x: x['Total'], reverse=True) + [sector_rows[-1]]

    total_row = {
        'Sector': 'Total',
        **tier_totals,
        'Unknown MCap': overall_unknown_market_cap,
        'Total': total_unique,
        'Share %': 100.0,
    }

    sector_csv = OUTPUT_DIR / 'nasdaq_sector_market_cap_matrix.csv'
    write_csv(
        sector_csv,
        sector_rows_sorted + [total_row],
        ['Sector', 'Mega', 'Large', 'Mid', 'Small', 'Micro', 'Unknown MCap', 'Total', 'Share %'],
    )

    exchange_csv = OUTPUT_DIR / 'nasdaq_exchange_counts.csv'
    write_csv(
        exchange_csv,
        [{'Exchange': ex, 'Count': exchange_totals[ex]} for ex in EXCHANGES] + [{'Exchange': 'Unique symbols', 'Count': total_unique}],
        ['Exchange', 'Count'],
    )

    tickers_csv = OUTPUT_DIR / 'nasdaq_tickers_by_exchange.csv'
    write_csv(
        tickers_csv,
        sorted(unique_symbols.values(), key=lambda x: (x['exchange'] or '', x['symbol'] or '')),
        ['symbol', 'exchange', 'fullExchangeName', 'quoteType', 'longName'],
    )

    metadata = {
        'data_date': DATE_STR,
        'scan_timestamp_utc': TIMESTAMP_STR,
        'source': 'Yahoo Finance via yfinance',
        'exchange_totals': exchange_totals,
        'reported_total_from_screen': reported_total,
        'unique_symbol_total': total_unique,
        'duplicate_symbol_count': len(duplicate_symbols),
        'market_cap_tier_totals': tier_totals,
        'unknown_market_cap_total': overall_unknown_market_cap,
        'known_sector_total': known_sector_total,
        'unknown_sector_total': unknown_sector_total,
    }
    (OUTPUT_DIR / 'nasdaq_sector_breakdown_metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')

    top_sectors = sorted(sector_rows_sorted[:-1], key=lambda x: x['Total'], reverse=True)

    lines: list[str] = []
    lines.append(f'# NASDAQ stock count by sector and market cap — {DATE_STR}')
    lines.append('')
    lines.append('## Summary')
    lines.append(f'- Total NASDAQ-listed equities scanned (NMS + NGM + NCM): **{fmt_count(total_unique)}**')
    lines.append(f'- Exchange totals: NMS **{fmt_count(exchange_totals['NMS'])}**, NGM **{fmt_count(exchange_totals['NGM'])}**, NCM **{fmt_count(exchange_totals['NCM'])}**')
    lines.append(f'- Data date: **{DATE_STR}**')
    lines.append(f'- Scan timestamp: **{TIMESTAMP_STR}**')
    lines.append('- Source: **Yahoo Finance via yfinance**')
    lines.append(f'- Note: **{fmt_count(unknown_sector_total)}** tickers were unclassified by sector, and **{fmt_count(overall_unknown_market_cap)}** lacked usable market cap data in the screener response.')
    lines.append('')
    lines.append('## Sector × Market Cap Matrix')
    lines.append('')
    lines.append('| Sector | Mega | Large | Mid | Small | Micro | Unknown MCap | Total | Share |')
    lines.append('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    for row in sector_rows_sorted + [total_row]:
        lines.append(
            f"| {row['Sector']} | {fmt_count(row['Mega'])} | {fmt_count(row['Large'])} | {fmt_count(row['Mid'])} | {fmt_count(row['Small'])} | {fmt_count(row['Micro'])} | {fmt_count(row['Unknown MCap'])} | {fmt_count(row['Total'])} | {fmt_pct(row['Share %'])} |"
        )
    lines.append('')
    lines.append('## Top sectors by stock count')
    lines.append('')
    for idx, row in enumerate(top_sectors[:10], start=1):
        lines.append(f"{idx}. **{row['Sector']}** — {fmt_count(row['Total'])} stocks ({fmt_pct(row['Share %'])})")
    lines.append('')
    lines.append('## Overall market cap distribution')
    lines.append('')
    lines.append('| Tier | Count | Share |')
    lines.append('|---|---:|---:|')
    for tier in TIERS:
        count = tier_totals[tier.name]
        share = (count / total_unique) * 100 if total_unique else 0
        lines.append(f'| {tier.name} | {fmt_count(count)} | {fmt_pct(share)} |')
    lines.append(f"| Unknown MCap | {fmt_count(overall_unknown_market_cap)} | {fmt_pct((overall_unknown_market_cap / total_unique) * 100 if total_unique else 0)} |")
    lines.append('')
    lines.append('## Notes')
    lines.append('')
    lines.append('- Sector counts were derived from Yahoo Finance screener sector filters across NASDAQ Global Select (NMS), Global Market (NGM), and Capital Market (NCM).')
    lines.append('- Market cap tiers use intraday market cap from the screener: Mega > $200B; Large $10B–$200B; Mid $2B–$10B; Small $300M–$2B; Micro < $300M.')
    lines.append('- Because Yahoo Finance does not sector-classify every listing, the **Unclassified** row captures tickers with missing/non-standard sector labels.')
    lines.append('- This output is for research/education only, not investment advice.')

    report_path = OUTPUT_DIR / 'nasdaq-sector-breakdown-report.md'
    report_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')

    print(f'Wrote {report_path.name}, {sector_csv.name}, {exchange_csv.name}, {tickers_csv.name}, and metadata JSON to {OUTPUT_DIR}')
    print(f'Total unique NASDAQ-listed equities: {total_unique}')
    print(f'Known sectors: {known_sector_total}; Unclassified: {unknown_sector_total}')


if __name__ == '__main__':
    main()
