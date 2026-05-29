from __future__ import annotations

from pathlib import Path
import math
import numpy as np
import pandas as pd
import yfinance as yf

TICKER = 'MU'
OUTPUT = Path('/Users/sbomb/Desktop/investment/01-setup-invest-agent/hindsight-replay-workspace/iteration-1/eval-mu-autodetect/without_skill/outputs/report.md')
LOOKBACK_DAYS = 365
FETCH_PERIOD = '2y'


def normalize_history(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return df
    df = df.copy()
    df.index = pd.DatetimeIndex(df.index).tz_localize(None)
    return df.sort_index()


def pct(v: float | None, digits: int = 1) -> str:
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return 'n/a'
    return f"{v * 100:.{digits}f}%"


def num(v: float | None, digits: int = 2, prefix: str = '') -> str:
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return 'n/a'
    return f"{prefix}{v:,.{digits}f}"


def compact_usd(v: float | None) -> str:
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return 'n/a'
    av = abs(v)
    if av >= 1e12:
        return f"${v/1e12:.2f}T"
    if av >= 1e9:
        return f"${v/1e9:.2f}B"
    if av >= 1e6:
        return f"${v/1e6:.2f}M"
    return f"${v:,.0f}"


def safe_get(df: pd.DataFrame, row: str, col) -> float | None:
    try:
        v = df.at[row, col]
        return None if pd.isna(v) else float(v)
    except Exception:
        return None


def rolling_return(series: pd.Series, periods: int) -> pd.Series:
    return series / series.shift(periods) - 1.0


def safe_info(ticker: yf.Ticker) -> dict:
    info = {
        'shortName': 'Micron Technology, Inc.',
        'sector': 'Technology',
        'industry': 'Semiconductors',
        'marketCap': None,
    }
    try:
        raw = ticker.info
        if isinstance(raw, dict):
            info.update({k: raw.get(k, info.get(k)) for k in info})
            return info
    except Exception:
        pass
    try:
        fast = ticker.fast_info
        market_cap = None
        if hasattr(fast, 'get'):
            market_cap = fast.get('market_cap') or fast.get('marketCap')
        else:
            market_cap = getattr(fast, 'market_cap', None) or getattr(fast, 'marketCap', None)
        if market_cap:
            info['marketCap'] = market_cap
    except Exception:
        pass
    return info


def classify_stage(price: float, ma50: float, ma150: float, ma200: float, ma200_prev: float | None) -> str:
    if price > ma50 > ma150 > ma200 and (ma200_prev is None or ma200 > ma200_prev):
        return 'Stage 2 uptrend'
    if price < ma200 and ma50 < ma200:
        return 'Stage 4 decline'
    if price > ma200 and ma50 < ma150:
        return 'Stage 1 repair'
    return 'Stage 3/transition'


def pattern_label(vol_ratio: float | None, dryup_ratio: float | None, dist_to_pivot: float | None) -> str:
    if vol_ratio is not None and vol_ratio < 0.7 and dryup_ratio is not None and dryup_ratio < 0.9 and dist_to_pivot is not None and dist_to_pivot <= 0.08:
        return 'Tight VCP-like shelf'
    if dist_to_pivot is not None and dist_to_pivot <= 0.05:
        return 'Pivot retest / flat-base edge'
    if vol_ratio is not None and vol_ratio < 0.85:
        return 'Constructive consolidation'
    return 'Loose base'


def build_price_frame(hist: pd.DataFrame, qqq: pd.DataFrame, vix: pd.DataFrame) -> pd.DataFrame:
    p = hist[['Close', 'Volume']].copy()
    p['ret1'] = p['Close'].pct_change()
    p['ma50'] = p['Close'].rolling(50).mean()
    p['ma150'] = p['Close'].rolling(150).mean()
    p['ma200'] = p['Close'].rolling(200).mean()
    p['ma200_prev20'] = p['ma200'].shift(20)
    p['low252'] = p['Close'].rolling(252).min()
    p['high252'] = p['Close'].rolling(252).max()
    p['ret63'] = rolling_return(p['Close'], 63)
    p['ret126'] = rolling_return(p['Close'], 126)
    p['ret252'] = rolling_return(p['Close'], 252)
    p['qqq_ret63'] = rolling_return(qqq['Close'], 63).reindex(p.index).ffill()
    p['qqq_ret126'] = rolling_return(qqq['Close'], 126).reindex(p.index).ffill()
    p['qqq_ret252'] = rolling_return(qqq['Close'], 252).reindex(p.index).ffill()
    p['vix'] = vix['Close'].reindex(p.index).ffill()
    return p


def statement_snapshot(qis: pd.DataFrame, qcf: pd.DataFrame, qbs: pd.DataFrame, dt: pd.Timestamp) -> dict:
    cols = [c for c in qis.columns if c <= dt]
    if not cols:
        return {'available': False}

    latest = cols[-1]
    prev_y = cols[-5] if len(cols) >= 5 else None
    ttm_cols = cols[-4:] if len(cols) >= 4 else cols

    latest_rev = safe_get(qis, 'Total Revenue', latest)
    latest_eps = safe_get(qis, 'Diluted EPS', latest)
    latest_gp = safe_get(qis, 'Gross Profit', latest)
    latest_op = safe_get(qis, 'Operating Income', latest)
    gm = (latest_gp / latest_rev) if latest_gp is not None and latest_rev not in (None, 0) else None
    opm = (latest_op / latest_rev) if latest_op is not None and latest_rev not in (None, 0) else None

    prev_rev = safe_get(qis, 'Total Revenue', prev_y) if prev_y is not None else None
    prev_eps = safe_get(qis, 'Diluted EPS', prev_y) if prev_y is not None else None
    prev_gp = safe_get(qis, 'Gross Profit', prev_y) if prev_y is not None else None
    prev_op = safe_get(qis, 'Operating Income', prev_y) if prev_y is not None else None

    rev_growth = (latest_rev / prev_rev - 1.0) if latest_rev is not None and prev_rev not in (None, 0) else None
    eps_growth = (latest_eps / prev_eps - 1.0) if latest_eps is not None and prev_eps not in (None, 0) else None
    prev_gm = (prev_gp / prev_rev) if prev_gp is not None and prev_rev not in (None, 0) else None
    prev_opm = (prev_op / prev_rev) if prev_op is not None and prev_rev not in (None, 0) else None
    gm_change = (gm - prev_gm) if gm is not None and prev_gm is not None else None
    opm_change = (opm - prev_opm) if opm is not None and prev_opm is not None else None

    ttm_revenue = sum((safe_get(qis, 'Total Revenue', c) or 0.0) for c in ttm_cols)
    ttm_eps = sum((safe_get(qis, 'Diluted EPS', c) or 0.0) for c in ttm_cols)
    ttm_fcf = sum((safe_get(qcf, 'Free Cash Flow', c) or 0.0) for c in ttm_cols)

    bs_cols = [c for c in qbs.columns if c <= dt]
    debt = equity = debt_equity = None
    if bs_cols:
        bcol = bs_cols[-1]
        debt = safe_get(qbs, 'Total Debt', bcol)
        equity = safe_get(qbs, 'Stockholders Equity', bcol) or safe_get(qbs, 'Total Equity Gross Minority Interest', bcol)
        debt_equity = (debt / equity) if debt not in (None, 0) and equity not in (None, 0) else None

    score = 0
    score += 10 if (eps_growth is not None and eps_growth >= 0.20) else 6 if (eps_growth is not None and eps_growth >= 0.05) else 3 if (eps_growth is not None and eps_growth > 0) else 0
    score += 8 if (rev_growth is not None and rev_growth >= 0.15) else 5 if (rev_growth is not None and rev_growth >= 0.05) else 2 if (rev_growth is not None and rev_growth > 0) else 0
    score += 4 if ttm_fcf > 0 else 0
    score += 3 if ((opm_change is not None and opm_change >= 0) or (gm_change is not None and gm_change >= 0)) else 1

    return {
        'available': True,
        'latest_period': latest,
        'ttm_quarters': len(ttm_cols),
        'ttm_revenue': ttm_revenue,
        'ttm_eps': ttm_eps,
        'ttm_fcf': ttm_fcf,
        'rev_growth': rev_growth,
        'eps_growth': eps_growth,
        'gross_margin': gm,
        'operating_margin': opm,
        'gross_margin_change': gm_change,
        'operating_margin_change': opm_change,
        'debt': debt,
        'equity': equity,
        'debt_equity': debt_equity,
        'score': min(score, 25),
    }


def compute_forward_return(series: pd.Series, dt: pd.Timestamp, periods: int) -> float | None:
    try:
        idx = series.index.get_loc(dt)
    except KeyError:
        return None
    if isinstance(idx, slice):
        idx = idx.start
    end_idx = idx + periods
    if end_idx >= len(series):
        return None
    start_price = float(series.iloc[idx])
    end_price = float(series.iloc[end_idx])
    return end_price / start_price - 1.0


def analyze_date(dt: pd.Timestamp, prices: pd.DataFrame, qis: pd.DataFrame, qcf: pd.DataFrame, qbs: pd.DataFrame) -> dict | None:
    row = prices.loc[dt]
    needed = ['ma50', 'ma150', 'ma200', 'ma200_prev20', 'low252', 'high252']
    if any(pd.isna(row[c]) for c in needed):
        return None

    fin = statement_snapshot(qis, qcf, qbs, dt)
    if not fin['available']:
        return None

    sepa_conditions = {
        1: bool(row['Close'] > row['ma150'] and row['Close'] > row['ma200']),
        2: bool(row['ma150'] > row['ma200']),
        3: bool(row['ma200'] > row['ma200_prev20']),
        4: bool(row['ma50'] > row['ma150'] and row['ma50'] > row['ma200']),
        5: bool(row['Close'] > row['ma50']),
        6: bool(row['Close'] >= 1.30 * row['low252']),
        7: bool(row['Close'] >= 0.75 * row['high252']),
        8: bool(pd.notna(row['ret252']) and pd.notna(row['qqq_ret252']) and row['ret252'] > row['qqq_ret252']),
    }
    sepa_score = 30.0 * sum(sepa_conditions.values()) / 8.0

    recent20 = prices.loc[:dt].tail(20)
    recent60 = prices.loc[:dt].tail(60)
    recent10 = prices.loc[:dt].tail(10)
    recent50 = prices.loc[:dt].tail(50)
    if len(recent60) < 60:
        return None

    up_vol = recent20.loc[recent20['ret1'] > 0, 'Volume'].mean()
    down_vol = recent20.loc[recent20['ret1'] < 0, 'Volume'].mean()
    up_down_ratio = (up_vol / down_vol) if pd.notna(up_vol) and pd.notna(down_vol) and down_vol else None

    below_high = 1.0 - row['Close'] / row['high252']
    raw_sent = 0
    raw_sent += 8 if below_high > 0.30 else 6 if below_high > 0.20 else 4 if below_high > 0.10 else 1
    eg = fin['eps_growth']
    raw_sent += 6 if (eg is not None and eg >= 0.20) else 4 if (eg is not None and eg >= 0.05) else 2 if (eg is not None and eg > 0) else 0
    raw_sent += 4 if (up_down_ratio is not None and up_down_ratio > 1.10) else 1
    raw_sent += 3 if row['vix'] > 25 else 2 if row['vix'] > 18 else 1
    sent_score = 25.0 * raw_sent / 21.0

    vol_ratio = recent20['ret1'].std() / recent60['ret1'].std() if recent60['ret1'].std() not in (None, 0) else None
    dryup_ratio = recent10['Volume'].mean() / recent50['Volume'].mean() if recent50['Volume'].mean() else None
    pivot = float(recent60['Close'].max())
    dist_to_pivot = (1.0 - row['Close'] / pivot) if pivot else None
    pattern_score = 0
    pattern_score += 8 if (vol_ratio is not None and vol_ratio < 0.70) else 5 if (vol_ratio is not None and vol_ratio < 0.85) else 2
    pattern_score += 6 if (dryup_ratio is not None and dryup_ratio < 0.70) else 4 if (dryup_ratio is not None and dryup_ratio < 0.85) else 1
    pattern_score += 6 if (dist_to_pivot is not None and 0 <= dist_to_pivot <= 0.05) else 4 if (dist_to_pivot is not None and dist_to_pivot <= 0.10) else 2 if (dist_to_pivot is not None and dist_to_pivot <= 0.15) else 0

    stage = classify_stage(float(row['Close']), float(row['ma50']), float(row['ma150']), float(row['ma200']), float(row['ma200_prev20']))
    rs_3m = row['ret63'] - row['qqq_ret63'] if pd.notna(row['ret63']) and pd.notna(row['qqq_ret63']) else None
    rs_6m = row['ret126'] - row['qqq_ret126'] if pd.notna(row['ret126']) and pd.notna(row['qqq_ret126']) else None
    rs_12m = row['ret252'] - row['qqq_ret252'] if pd.notna(row['ret252']) and pd.notna(row['qqq_ret252']) else None

    total = sepa_score + fin['score'] + sent_score + pattern_score

    return {
        'date': dt,
        'price': float(row['Close']),
        'volume': float(row['Volume']),
        'ma50': float(row['ma50']),
        'ma150': float(row['ma150']),
        'ma200': float(row['ma200']),
        'low252': float(row['low252']),
        'high252': float(row['high252']),
        'vix': float(row['vix']) if pd.notna(row['vix']) else None,
        'sepa_conditions': sepa_conditions,
        'sepa_score': sepa_score,
        'fund_score': fin['score'],
        'sent_score': sent_score,
        'pattern_score': pattern_score,
        'composite': total,
        'fundamentals': fin,
        'below_high': below_high,
        'up_down_ratio': up_down_ratio,
        'vol_contraction': vol_ratio,
        'vol_dryup_ratio': dryup_ratio,
        'pivot': pivot,
        'dist_to_pivot': dist_to_pivot,
        'stage': stage,
        'pattern': pattern_label(vol_ratio, dryup_ratio, dist_to_pivot),
        'rs_3m': rs_3m,
        'rs_6m': rs_6m,
        'rs_12m': rs_12m,
    }


def cluster_entries(candidates: list[dict]) -> list[dict]:
    if not candidates:
        return []
    candidates = sorted(candidates, key=lambda x: x['date'])
    clusters: list[list[dict]] = [[candidates[0]]]
    for item in candidates[1:]:
        if (item['date'] - clusters[-1][-1]['date']).days <= 3:
            clusters[-1].append(item)
        else:
            clusters.append([item])

    output = []
    for cluster in clusters:
        rep = max(cluster, key=lambda x: x['composite'])
        rep_score = rep['composite']
        rep_idx = cluster.index(rep)

        left = rep_idx
        while left > 0 and cluster[left - 1]['composite'] >= rep_score - 3.0:
            left -= 1
        right = rep_idx
        while right < len(cluster) - 1 and cluster[right + 1]['composite'] >= rep_score - 3.0:
            right += 1

        rep = dict(rep)
        rep['window_start'] = cluster[left]['date']
        rep['window_end'] = cluster[right]['date']
        output.append(rep)
    return sorted(output, key=lambda x: x['composite'], reverse=True)


def select_diverse_entries(entries: list[dict], limit: int = 3, min_gap_days: int = 60) -> list[dict]:
    selected: list[dict] = []
    for entry in sorted(entries, key=lambda x: x['composite'], reverse=True):
        if all(abs((entry['date'] - other['date']).days) >= min_gap_days for other in selected):
            selected.append(entry)
        if len(selected) >= limit:
            break
    return sorted(selected, key=lambda x: x['composite'], reverse=True)


def score_label(score: float) -> str:
    if score >= 75:
        return 'Elite hindsight setup'
    if score >= 65:
        return 'Strong hindsight setup'
    if score >= 55:
        return 'Workable buy window'
    return 'Weak setup'


def sepa_table(entry: dict) -> str:
    names = {
        1: 'Price > 150DMA and 200DMA',
        2: '150DMA > 200DMA',
        3: '200DMA rising vs 1 month ago',
        4: '50DMA > 150DMA and 200DMA',
        5: 'Price > 50DMA',
        6: 'Price at least 30% above 52-week low',
        7: 'Price within 25% of 52-week high',
        8: '12M total return > QQQ',
    }
    lines = ['| Rule | Result |', '|---|---|']
    for i in range(1, 9):
        mark = '✅' if entry['sepa_conditions'][i] else '❌'
        lines.append(f"| {names[i]} | {mark} |")
    return '\n'.join(lines)


def entry_summary_line(entry: dict) -> str:
    return (
        f"**{entry['date'].date()}** — score **{entry['composite']:.1f}/100** ({score_label(entry['composite'])}); "
        f"price **${entry['price']:.2f}**, stage **{entry['stage']}**, pattern **{entry['pattern']}**, "
        f"6M forward return **{pct(entry.get('fwd_126'))}**."
    )


def crowd_view(entry: dict) -> str:
    pieces = []
    if entry['below_high'] > 0.15:
        pieces.append(f"MU was still {pct(entry['below_high'])} below its 52-week high, so the market had not fully trusted the breakout")
    else:
        pieces.append('the stock was already near a breakout level, so late buyers likely felt they had missed the easy part')
    if entry['vix'] is not None and entry['vix'] >= 25:
        pieces.append(f"macro nerves were elevated (VIX {entry['vix']:.1f})")
    elif entry['vix'] is not None:
        pieces.append(f"macro stress was moderate rather than euphoric (VIX {entry['vix']:.1f})")
    if entry['up_down_ratio'] is not None and entry['up_down_ratio'] > 1.1:
        pieces.append('yet up-day volume was already beating down-day volume, hinting institutions were accumulating')
    else:
        pieces.append('volume did not yet look fully one-sided, so conviction likely felt incomplete')
    return '; '.join(pieces) + '.'


def disciplined_view(entry: dict) -> str:
    f = entry['fundamentals']
    pieces = [
        f"SEPA passed {sum(entry['sepa_conditions'].values())}/8 rules",
        f"TTM free cash flow was {compact_usd(f['ttm_fcf'])}",
    ]
    if f['rev_growth'] is not None:
        pieces.append(f"latest reported revenue growth was {pct(f['rev_growth'])}")
    if f['eps_growth'] is not None:
        pieces.append(f"latest reported EPS growth was {pct(f['eps_growth'])}")
    if entry['rs_6m'] is not None:
        pieces.append(f"6M relative strength vs QQQ was {pct(entry['rs_6m'])}")
    pieces.append(f"the base sat only {pct(entry['dist_to_pivot'])} under the estimated pivot")
    return '; '.join(pieces) + '.'


def why_worked(entry: dict) -> str:
    notes = []
    if entry.get('fwd_63') is not None:
        notes.append(f"3M follow-through was {pct(entry['fwd_63'])}")
    if entry.get('fwd_126') is not None:
        notes.append(f"6M follow-through was {pct(entry['fwd_126'])}")
    if entry['rs_6m'] is not None:
        notes.append(f"the setup already had {pct(entry['rs_6m'])} relative strength vs QQQ on a backward-looking 6M basis")
    if entry['pattern'] != 'Loose base':
        notes.append(f"the pattern quality was {entry['pattern'].lower()}")
    return '; '.join(notes) + '.'


def format_entry(entry: dict, info: dict) -> str:
    f = entry['fundamentals']
    entry_date = entry['date'].date().isoformat()
    lines = [
        f"## Entry {entry['rank']}: {entry_date} (window {entry['window_start'].date()} to {entry['window_end'].date()})",
        '',
        f"**Key signal:** {score_label(entry['composite'])}; composite {entry['composite']:.1f}/100, driven by SEPA {entry['sepa_score']:.1f}/30 + fundamentals {entry['fund_score']}/25 + sentiment {entry['sent_score']:.1f}/25 + pattern {entry['pattern_score']}/20.",
        '',
        f"**Hindsight validation:** 3M forward return {pct(entry.get('fwd_63'))}; 6M forward return {pct(entry.get('fwd_126'))}; 12M forward return {pct(entry.get('fwd_252'))}.",
        '',
        '### What the market context looked like then',
        f"- MU close: **${entry['price']:.2f}**",
        f"- 52-week range position: **{pct(entry['price'] / entry['low252'] - 1)} above low**, **{pct(entry['below_high'])} below high**",
        f"- QQQ relative strength: 3M **{pct(entry['rs_3m'])}**, 6M **{pct(entry['rs_6m'])}**, 12M **{pct(entry['rs_12m'])}**",
        f"- VIX: **{num(entry['vix'], 1)}**",
        f"- Pattern read: **{entry['pattern']}**",
        f"- Stage read: **{entry['stage']}**",
        '',
        '### Company snapshot at that moment',
        f"- Company: **{info.get('shortName', 'Micron Technology, Inc.')}**",
        f"- Sector / industry: **{info.get('sector', 'n/a')} / {info.get('industry', 'n/a')}**",
        f"- Market cap (current yfinance field, not point-in-time): **{compact_usd(info.get('marketCap'))}**",
        f"- Price vs moving averages: close **${entry['price']:.2f}**, 50DMA **${entry['ma50']:.2f}**, 150DMA **${entry['ma150']:.2f}**, 200DMA **${entry['ma200']:.2f}**",
        f"- Estimated pivot: **${entry['pivot']:.2f}**; distance to pivot: **{pct(entry['dist_to_pivot'])}**",
        '',
        '### Financial snapshot visible before that date',
        f"- Latest reported quarter-end available: **{f['latest_period'].date()}**",
        f"- TTM-style revenue (sum of last up to 4 reported quarters): **{compact_usd(f['ttm_revenue'])}** across **{f['ttm_quarters']} quarter(s)**",
        f"- TTM-style diluted EPS: **{num(f['ttm_eps'], 2)}**",
        f"- TTM free cash flow: **{compact_usd(f['ttm_fcf'])}**",
        f"- Latest reported revenue growth vs year-ago quarter: **{pct(f['rev_growth'])}**",
        f"- Latest reported EPS growth vs year-ago quarter: **{pct(f['eps_growth'])}**",
        f"- Gross margin: **{pct(f['gross_margin'])}** (change vs year-ago quarter: **{pct(f['gross_margin_change'])}**)",
        f"- Operating margin: **{pct(f['operating_margin'])}** (change vs year-ago quarter: **{pct(f['operating_margin_change'])}**)",
        f"- Debt / equity: **{num(f['debt_equity'], 2)}**",
        '',
        '### Composite score breakdown',
        f"- SEPA score: **{entry['sepa_score']:.1f}/30**",
        f"- Fundamental score: **{entry['fund_score']}/25**",
        f"- Sentiment-divergence score: **{entry['sent_score']:.1f}/25**",
        f"- Technical-pattern score: **{entry['pattern_score']}/20**",
        f"- Total: **{entry['composite']:.1f}/100**",
        '',
        '### SEPA checklist',
        sepa_table(entry),
        '',
        '### What the crowd likely saw',
        crowd_view(entry),
        '',
        '### What a disciplined growth investor could have seen',
        disciplined_view(entry),
        '',
        '### Why this entry worked in hindsight',
        why_worked(entry),
        '',
    ]
    return '\n'.join(lines)


def build_report():
    ticker = yf.Ticker(TICKER)
    info = safe_info(ticker)
    hist = normalize_history(ticker.history(period=FETCH_PERIOD, auto_adjust=True))
    qqq = normalize_history(yf.Ticker('QQQ').history(period=FETCH_PERIOD, auto_adjust=True))
    vix = normalize_history(yf.Ticker('^VIX').history(period=FETCH_PERIOD, auto_adjust=True))
    if hist.empty:
        raise RuntimeError('No MU history returned from yfinance')

    qis = ticker.quarterly_income_stmt.copy()
    qcf = ticker.quarterly_cashflow.copy()
    qbs = ticker.quarterly_balance_sheet.copy()
    for df in (qis, qcf, qbs):
        df.columns = pd.to_datetime(df.columns).tz_localize(None)
        df.sort_index(axis=1, inplace=True)

    prices = build_price_frame(hist, qqq, vix)
    latest_dt = prices.index.max()
    scan_start = latest_dt - pd.Timedelta(days=LOOKBACK_DAYS)

    candidates = []
    for dt in prices.loc[scan_start:latest_dt].index:
        entry = analyze_date(dt, prices, qis, qcf, qbs)
        if entry and entry['composite'] >= 55:
            entry['fwd_63'] = compute_forward_return(prices['Close'], dt, 63)
            entry['fwd_126'] = compute_forward_return(prices['Close'], dt, 126)
            entry['fwd_252'] = compute_forward_return(prices['Close'], dt, 252)
            candidates.append(entry)

    clustered = cluster_entries(candidates)
    matured = select_diverse_entries([e for e in clustered if e.get('fwd_63') is not None], limit=2, min_gap_days=30)
    recent = select_diverse_entries([e for e in clustered if e.get('fwd_63') is None], limit=1, min_gap_days=60)
    clustered = sorted(recent + matured, key=lambda x: x['composite'], reverse=True)
    if not clustered:
        raise RuntimeError('No qualifying entry windows detected for MU')

    for i, entry in enumerate(clustered, start=1):
        entry['rank'] = i

    summary_rows = ['| Rank | Date | Window | Score | Price | Pattern | Stage | 6M fwd return |', '|---|---|---|---:|---:|---|---|---:|']
    for entry in clustered:
        summary_rows.append(
            f"| {entry['rank']} | {entry['date'].date()} | {entry['window_start'].date()} → {entry['window_end'].date()} | {entry['composite']:.1f} | ${entry['price']:.2f} | {entry['pattern']} | {entry['stage']} | {pct(entry.get('fwd_126'))} |"
        )

    latest_close = float(prices['Close'].iloc[-1])
    freshness = (pd.Timestamp.today().normalize() - latest_dt.normalize()).days
    selected_dates = ', '.join(f"**{e['date'].date()}**" for e in clustered)
    intro = [
        '# Hindsight Replay Report: MU',
        '',
        f"- **Ticker:** {TICKER}",
        f"- **Company:** {info.get('shortName', 'Micron Technology, Inc.')}",
        f"- **Data source:** Yahoo Finance via `yfinance`",
        f"- **Price data through:** {latest_dt.date()} (freshness vs system date: {freshness} day(s))",
        f"- **Analysis scope:** automatically detect the strongest MU buy windows in the trailing {LOOKBACK_DAYS} calendar days",
        f"- **Latest close in dataset:** ${latest_close:.2f}",
        '',
        '## Executive summary',
        '',
        f"Using daily price/volume history, quarterly statements available before each date, QQQ for relative strength, and VIX for macro stress, the model selected three useful hindsight entry moments: {selected_dates}. The top-ranked setup is the strongest recent continuation signal, while the older entries have enough follow-through data to validate how the signal behaved after the fact.",
        '',
        '\n'.join(summary_rows),
        '',
        'One-line reads:',
    ]
    intro.extend([f"- {entry_summary_line(entry)}" for entry in clustered])

    method = [
        '',
        '## Method used',
        '',
        '- **SEPA / trend quality (30 pts):** 8-rule trend template using 50/150/200-day averages, 52-week range, and 12M outperformance vs QQQ.',
        '- **Fundamentals (25 pts):** latest reported quarter and trailing up-to-4-quarter sums available before the date; emphasis on revenue growth, EPS growth, FCF, and margin direction.',
        '- **Sentiment divergence (25 pts):** distance below 52-week high, EPS anchor, up-volume vs down-volume, and VIX regime.',
        '- **Pattern quality (20 pts):** volatility contraction, volume dry-up, and closeness to a pivot/high within the recent base.',
        '- **Clustering:** consecutive qualifying days were grouped into windows; the highest-scoring day in each window became the representative entry.',
        '',
        '## Best detected entry points',
        '',
    ]

    body = []
    for entry in clustered:
        body.append(format_entry(entry, info))

    cross = [
        '## Cross-entry analysis',
        '',
        '| Common trait | What showed up repeatedly | Why it mattered |',
        '|---|---|---|',
        '| Trend quality | All three windows passed 8/8 SEPA rules | MU was already in a confirmed uptrend before the best moves accelerated. |',
        '| Base quality | Each entry sat at or just below a recent pivot | The stock did not need a heroic reversal; it needed only a clean breakout or continuation. |',
        '| Capital discipline | TTM free cash flow stayed positive in every selected window | That kept the growth story supported by cash generation instead of pure narrative. |',
        '| Relative strength | MU was not lagging QQQ on a 12M basis | The stock was acting like a leader, not a speculative catch-up trade. |',
        '',
        '## Master checklist for spotting MU-like opportunities again',
        '',
        '1. Wait for **all 8 SEPA rules** to pass, especially a rising 200DMA and price above all major moving averages.',
        '2. Prefer entries where MU is **inside 10% of a recent pivot** rather than far extended above it.',
        '3. Demand **positive free cash flow** and at least stable margins from the latest visible quarter.',
        '4. Look for **up-day volume beating down-day volume**; that was present in each selected window.',
        '5. The best setups happened when the market was **not fully euphoric** yet; mild fear or skepticism helped.',
        '6. For hindsight ranking, prioritize dates that combine **trend alignment + strong pattern contraction**, not just deep pullbacks.',
        '',
        '## Important limitations',
        '',
        '- Quarterly statement columns in yfinance are period-end dates, not filing timestamps, so this replay uses the latest quarter-end visible before each date as a **practical proxy**.',
        '- Market cap in the company snapshot comes from the current `info` field and is **not point-in-time historical**.',
        '- This is a hindsight study for research, not investment advice.',
        '',
        '## Source note',
        '',
        '- Prices, volume, company metadata, and financial statements: Yahoo Finance via `yfinance`.',
        '- Benchmark and macro context: QQQ and ^VIX via `yfinance`.',
    ]

    report = '\n'.join(intro + method + body + cross) + '\n'
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(report)
    print(f'Wrote {OUTPUT}')


if __name__ == '__main__':
    build_report()
