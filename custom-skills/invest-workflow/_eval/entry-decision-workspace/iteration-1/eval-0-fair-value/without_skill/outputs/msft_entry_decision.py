from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import yfinance as yf

OUTPUT_DIR = Path('/Users/sbomb/Desktop/investment/01-setup-invest-agent/custom-skills/invest-workflow/entry-decision-workspace/iteration-1/eval-0-fair-value/without_skill/outputs')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
TICKER = 'MSFT'
PEERS = ['ORCL', 'CRM', 'NOW', 'ADBE', 'SAP', 'WDAY']
ACCOUNT_SIZE = None
RISK_PCT = 0.01
ERP = 0.055
TERMINAL_G = 0.025


def first_non_null(*values):
    for value in values:
        if value is None:
            continue
        try:
            if pd.isna(value):
                continue
        except Exception:
            pass
        return value
    return None


def get_row(df: pd.DataFrame, candidates: list[str]) -> pd.Series:
    if df is None or df.empty:
        raise KeyError(f'Missing dataframe for {candidates[0]}')
    normalized = {str(idx).strip().lower(): idx for idx in df.index}
    for candidate in candidates:
        idx = normalized.get(candidate.strip().lower())
        if idx is not None:
            return df.loc[idx]
    raise KeyError(f'Could not find any of {candidates}')


def safe_float(value, default=None):
    try:
        if value is None or pd.isna(value):
            return default
        return float(value)
    except Exception:
        return default


def pct(x):
    return f'{x*100:.1f}%' if x is not None and not pd.isna(x) else 'N/A'


def money(x, decimals=2):
    if x is None or (isinstance(x, float) and (np.isnan(x) or np.isinf(x))):
        return 'N/A'
    return f'${x:,.{decimals}f}'


def billions(x):
    if x is None or (isinstance(x, float) and (np.isnan(x) or np.isinf(x))):
        return 'N/A'
    return f'${x/1e9:,.1f}B'


def fmt_num(x, decimals=1, suffix=''):
    if x is None:
        return 'N/A'
    try:
        if pd.isna(x) or np.isinf(x):
            return 'N/A'
    except Exception:
        pass
    return f'{float(x):,.{decimals}f}{suffix}'


def compute_dcf_price(base_revenue, growth_path, ebit_margin, da_pct, capex_pct, nwc_pct, tax_rate, wacc, terminal_g, total_debt, cash, shares_out, exit_multiple=None):
    rev = base_revenue
    fcff = []
    rows = []
    for year, g in enumerate(growth_path, start=1):
        rev = rev * (1 + g)
        ebit = rev * ebit_margin
        nopat = ebit * (1 - tax_rate)
        da = rev * da_pct
        capex = rev * capex_pct
        d_nwc = rev * nwc_pct
        fcff_y = nopat + da - capex - d_nwc
        fcff.append(fcff_y)
        rows.append({
            'Year': f'Y{year}',
            'Revenue': rev,
            'EBIT': ebit,
            'NOPAT': nopat,
            'D&A': da,
            'CapEx': capex,
            'ΔNWC': d_nwc,
            'FCFF': fcff_y,
        })
    terminal_g_used = min(terminal_g, wacc - 0.005) if wacc <= terminal_g else terminal_g
    tv_gordon = fcff[-1] * (1 + terminal_g_used) / (wacc - terminal_g_used)
    ebitda_y5 = rows[-1]['EBIT'] + rows[-1]['D&A']
    if exit_multiple is None:
        tv_base = tv_gordon
    else:
        tv_exit = ebitda_y5 * exit_multiple
        tv_base = 0.5 * (tv_gordon + tv_exit)
    pv_fcff = sum(f / (1 + wacc) ** i for i, f in enumerate(fcff, start=1))
    pv_tv = tv_base / (1 + wacc) ** 5
    ev = pv_fcff + pv_tv
    equity = ev + cash - total_debt
    price = equity / shares_out
    return {
        'rows': rows,
        'fcff': fcff,
        'terminal_g_used': terminal_g_used,
        'tv_gordon': tv_gordon,
        'tv_base': tv_base,
        'pv_fcff': pv_fcff,
        'pv_tv': pv_tv,
        'ev': ev,
        'equity': equity,
        'price': price,
        'tv_pct_ev': pv_tv / ev if ev else None,
        'ebitda_y5': ebitda_y5,
    }


def fetch_peer_metrics(ticker):
    t = yf.Ticker(ticker)
    info = t.info
    hist = t.history(period='1y', auto_adjust=False)
    latest_close = safe_float(hist['Close'].dropna().iloc[-1]) if not hist.empty else safe_float(first_non_null(info.get('currentPrice'), info.get('regularMarketPrice')))
    return {
        'Ticker': ticker,
        'Name': info.get('shortName') or info.get('longName') or ticker,
        'Market Cap': safe_float(info.get('marketCap')),
        'Revenue Growth': safe_float(info.get('revenueGrowth')),
        'Gross Margin': safe_float(info.get('grossMargins')),
        'Operating Margin': safe_float(info.get('operatingMargins')),
        'Forward P/E': safe_float(info.get('forwardPE')),
        'EV/Revenue': safe_float(info.get('enterpriseToRevenue')),
        'EV/EBITDA': safe_float(info.get('enterpriseToEbitda')),
        'Price': latest_close,
    }


def main():
    t = yf.Ticker(TICKER)
    info = t.info
    income_a = t.income_stmt
    cashflow_a = t.cashflow
    balance_a = t.balance_sheet
    income_q = t.quarterly_income_stmt
    cashflow_q = t.quarterly_cashflow
    earnings_est = t.earnings_estimate
    revenue_est = t.revenue_estimate
    hist = t.history(period='1y', auto_adjust=False)

    data_date = pd.Timestamp(hist.index[-1]).date().isoformat()
    generated_at = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%SZ')
    price = safe_float(first_non_null(info.get('currentPrice'), info.get('regularMarketPrice'), hist['Close'].dropna().iloc[-1]))
    market_cap = safe_float(info.get('marketCap'))
    shares_out = safe_float(first_non_null(info.get('sharesOutstanding'), info.get('impliedSharesOutstanding'), balance_a.loc['Ordinary Shares Number'].iloc[0] if 'Ordinary Shares Number' in balance_a.index else None))
    total_debt = safe_float(first_non_null(info.get('totalDebt'), balance_a.loc['Total Debt'].iloc[0] if 'Total Debt' in balance_a.index else None), 0.0)
    cash = safe_float(first_non_null(info.get('totalCash'), balance_a.loc['Cash And Cash Equivalents'].iloc[0] if 'Cash And Cash Equivalents' in balance_a.index else None, balance_a.loc['Cash Cash Equivalents And Short Term Investments'].iloc[0] if 'Cash Cash Equivalents And Short Term Investments' in balance_a.index else None), 0.0)
    beta = safe_float(info.get('beta'))
    sector = info.get('sector') or 'Technology'
    industry = info.get('industry') or 'Software'
    company_name = info.get('shortName') or info.get('longName') or TICKER
    if beta is None or beta <= 0:
        beta = 1.15 if sector == 'Technology' else 1.0
        beta_source = 'sector default'
    else:
        beta_source = 'Yahoo Finance beta'

    try:
        rf = safe_float(yf.Ticker('^TNX').fast_info['lastPrice']) / 100
        rf_source = 'Yahoo Finance ^TNX live 10Y UST'
    except Exception:
        rf = 0.045
        rf_source = 'default 4.5%'

    revenue = get_row(income_a, ['Total Revenue']).dropna().astype(float)
    operating_income = get_row(income_a, ['Operating Income', 'EBIT']).dropna().astype(float)
    da = get_row(cashflow_a, ['Depreciation And Amortization', 'Depreciation Amortization Depletion', 'Depreciation']).dropna().astype(float)
    capex = get_row(cashflow_a, ['Capital Expenditure']).dropna().abs().astype(float)

    try:
        nwc_change = get_row(cashflow_a, ['Change In Working Capital', 'Changes In Working Capital']).dropna().abs().astype(float)
    except KeyError:
        nwc_change = pd.Series([0.0] * min(3, len(revenue)), index=revenue.index[:min(3, len(revenue))])

    ebit_margin = safe_float((operating_income.iloc[:3] / revenue.iloc[:3]).median())
    da_pct = safe_float((da.iloc[:3] / revenue.iloc[:3]).median())
    capex_pct = safe_float((capex.iloc[:3] / revenue.iloc[:3]).median())
    nwc_pct = safe_float((nwc_change.iloc[:3] / revenue.iloc[:3]).median(), 0.0)

    tax_rate = safe_float(first_non_null(
        (get_row(income_a, ['Tax Rate For Calcs']).dropna().astype(float).iloc[:3].median() if 'Tax Rate For Calcs' in income_a.index else None),
        None,
    ))
    if tax_rate is None:
        try:
            tax_provision = get_row(income_a, ['Tax Provision']).dropna().astype(float)
            pretax = get_row(income_a, ['Pretax Income', 'Pretax Income']).dropna().astype(float)
            tax_rate = safe_float((tax_provision.iloc[:3] / pretax.iloc[:3]).median())
        except Exception:
            tax_rate = 0.21
    tax_rate = max(0.15, min(0.30, tax_rate))

    hist_cagr = (float(revenue.iloc[0]) / float(revenue.iloc[min(3, len(revenue)-1)])) ** (1 / min(3, len(revenue)-1)) - 1 if len(revenue) > 1 else 0.08
    consensus_growth = None
    try:
        consensus_growth = safe_float(revenue_est.loc['+1y', 'growth'])
    except Exception:
        pass
    y1_growth = first_non_null(consensus_growth, hist_cagr, 0.08)
    growth_path = np.linspace(y1_growth, TERMINAL_G + 0.01, 5)

    ke = rf + beta * ERP
    try:
        interest_expense = abs(safe_float(get_row(income_a, ['Interest Expense']).dropna().astype(float).iloc[0], 0.0))
        kd = interest_expense / total_debt if total_debt > 0 else 0.055
    except Exception:
        kd = 0.055
    if kd <= 0 or kd > 0.12:
        kd = 0.055
    e_v = market_cap / (market_cap + total_debt) if market_cap and (market_cap + total_debt) > 0 else 1.0
    d_v = 1 - e_v
    wacc = e_v * ke + d_v * kd * (1 - tax_rate)

    peer_rows = [fetch_peer_metrics(p) for p in PEERS]
    peers_df = pd.DataFrame(peer_rows)
    med_pe = float(np.nanmedian(peers_df['Forward P/E']))
    med_ev_rev = float(np.nanmedian(peers_df['EV/Revenue']))
    med_ev_ebitda = float(np.nanmedian(peers_df['EV/EBITDA']))

    target_rev_growth = safe_float(info.get('revenueGrowth'), y1_growth)
    target_gross_margin = safe_float(info.get('grossMargins'))
    peer_rev_growth_med = float(np.nanmedian(peers_df['Revenue Growth']))
    peer_gross_margin_med = float(np.nanmedian(peers_df['Gross Margin']))

    premium_adjustment = 0.10
    adjustment_reason = 'Applied +10% premium to peer medians because MSFT has stronger gross margins, a better balance sheet, and a wider platform moat than the selected software peers.'
    if target_rev_growth is not None and peer_rev_growth_med is not None and target_rev_growth < peer_rev_growth_med - 0.05:
        premium_adjustment = 0.0
        adjustment_reason = 'No premium applied; growth is not above peer median.'
    adjusted_pe = med_pe * (1 + premium_adjustment)
    adjusted_ev_rev = med_ev_rev * (1 + premium_adjustment)
    adjusted_ev_ebitda = med_ev_ebitda * (1 + premium_adjustment)

    eps_fwd = safe_float(info.get('forwardEps'))
    revenue_ttm = safe_float(get_row(income_q, ['Total Revenue']).dropna().astype(float).iloc[:4].sum())
    ebitda_ttm = safe_float(get_row(income_q, ['EBITDA', 'Normalized EBITDA']).dropna().astype(float).iloc[:4].sum())
    net_debt = total_debt - cash

    implied_pe = adjusted_pe * eps_fwd if adjusted_pe and eps_fwd and eps_fwd > 0 else None
    implied_ev_rev = (adjusted_ev_rev * revenue_ttm - net_debt) / shares_out if adjusted_ev_rev and revenue_ttm and shares_out else None
    implied_ev_ebitda = (adjusted_ev_ebitda * ebitda_ttm - net_debt) / shares_out if adjusted_ev_ebitda and ebitda_ttm and shares_out else None
    valid_relative = [x for x in [implied_pe, implied_ev_rev, implied_ev_ebitda] if x is not None]
    implied_price_rel = float(np.median(valid_relative)) if valid_relative else None

    dcf = compute_dcf_price(
        base_revenue=float(revenue.iloc[0]),
        growth_path=growth_path,
        ebit_margin=ebit_margin,
        da_pct=da_pct,
        capex_pct=capex_pct,
        nwc_pct=nwc_pct,
        tax_rate=tax_rate,
        wacc=wacc,
        terminal_g=TERMINAL_G,
        total_debt=total_debt,
        cash=cash,
        shares_out=shares_out,
        exit_multiple=adjusted_ev_ebitda,
    )
    implied_price_dcf = dcf['price']

    blended = 0.5 * implied_price_dcf + 0.5 * implied_price_rel if implied_price_rel is not None else implied_price_dcf

    # Sensitivity grid (DCF only)
    base_fcff = dcf['fcff']
    sensitivity_rows = []
    for w in [wacc + dx for dx in (-0.01, -0.005, 0, 0.005, 0.01)]:
        row = {'WACC': w}
        for g in [0.015, 0.020, 0.025, 0.030, 0.035]:
            if w <= g:
                row[f'g_{g:.3f}'] = np.nan
            else:
                tv_gordon = base_fcff[-1] * (1 + g) / (w - g)
                tv_exit = dcf['ebitda_y5'] * adjusted_ev_ebitda
                tv = 0.5 * (tv_gordon + tv_exit)
                pv = sum(f / (1 + w) ** i for i, f in enumerate(base_fcff, start=1)) + tv / (1 + w) ** 5
                row[f'g_{g:.3f}'] = (pv + cash - total_debt) / shares_out
        sensitivity_rows.append(row)
    sensitivity_df = pd.DataFrame(sensitivity_rows)

    def scenario_price(growth_shift, margin_shift, wacc_shift, terminal_g):
        return compute_dcf_price(
            base_revenue=float(revenue.iloc[0]),
            growth_path=np.linspace(y1_growth + growth_shift, terminal_g + 0.01, 5),
            ebit_margin=max(0.05, ebit_margin + margin_shift),
            da_pct=da_pct,
            capex_pct=capex_pct,
            nwc_pct=nwc_pct,
            tax_rate=tax_rate,
            wacc=wacc + wacc_shift,
            terminal_g=terminal_g,
            total_debt=total_debt,
            cash=cash,
            shares_out=shares_out,
            exit_multiple=adjusted_ev_ebitda,
        )['price']

    bull_price = scenario_price(0.03, 0.02, -0.01, 0.03)
    bear_price = scenario_price(-0.03, -0.02, 0.01, 0.015)

    close = hist['Close'].dropna()
    volume = hist['Volume'].dropna()
    ma50 = float(close.rolling(50).mean().iloc[-1])
    ma150 = float(close.rolling(150).mean().iloc[-1])
    ma200 = float(close.rolling(200).mean().iloc[-1])
    ma200_20d_ago = float(close.rolling(200).mean().iloc[-21])
    stage2 = price > ma50 > ma150 > ma200 and ma200 > ma200_20d_ago
    pivot = float(close.iloc[-20:].max())
    buy_zone_low = pivot
    buy_zone_high = pivot * 1.05
    in_buy_zone = buy_zone_low <= price <= buy_zone_high
    extended = price > buy_zone_high
    avg_vol_20d = float(volume.iloc[-20:].mean())
    today_vol = float(volume.iloc[-1])
    vol_ratio = today_vol / avg_vol_20d if avg_vol_20d else None

    earnings_proximity = 'Unknown'
    earnings_warning = 'Could not confirm next earnings date from yfinance.'
    next_earnings = None
    candidates = []
    for key in ('earningsCallTimestampStart', 'earningsCallTimestampEnd', 'earningsTimestamp', 'earningsTimestampStart', 'earningsTimestampEnd'):
        value = info.get(key)
        if value:
            if isinstance(value, (list, tuple)):
                candidates.extend(value)
            else:
                candidates.append(value)
    valid_dates = []
    for ts in candidates:
        try:
            dt = pd.to_datetime(ts, unit='s', utc=True) if isinstance(ts, (int, float)) else pd.to_datetime(ts, utc=True)
            valid_dates.append(dt)
        except Exception:
            continue
    today_utc = pd.Timestamp.now('UTC').date()
    future_dates = [d for d in valid_dates if d.date() >= today_utc]
    if future_dates:
        next_earnings = min(future_dates)
        days_to_earnings = (next_earnings.date() - today_utc).days
        if days_to_earnings <= 14:
            earnings_proximity = f'⚠️ {days_to_earnings} days away'
        else:
            earnings_proximity = f'✅ {days_to_earnings} days away'
        earnings_warning = f'Next earnings-related date from Yahoo Finance metadata: {next_earnings.date().isoformat()}.'

    stop_price = price * 0.92
    stop_distance = price - stop_price
    target_1 = price * 1.15
    target_2 = price * 1.30
    rr_ratio = (target_1 - price) / stop_distance if stop_distance else None

    iv = None
    options_strategy = 'Options data not available.'
    try:
        options_dates = t.options
        if options_dates:
            nearest_expiry = options_dates[0]
            chain = t.option_chain(nearest_expiry)
            atm_strike = round(price / 5) * 5
            atm_call = chain.calls.loc[(chain.calls['strike'] - atm_strike).abs().sort_values().index[:1]]
            if not atm_call.empty:
                iv = safe_float(atm_call['impliedVolatility'].iloc[0])
                if iv is not None and 0.05 <= iv < 5:
                    if blended > price * 1.10 and stage2 and not extended:
                        options_strategy = f'ATM bull call spread around {atm_strike}/{atm_strike + 20} for {nearest_expiry} could express upside with defined risk; indicative IV {pct(iv)}.'
                    elif blended >= price * 0.95:
                        options_strategy = f'Covered call above {round(price * 1.1 / 5) * 5} or cash-secured put near {round(price * 0.95 / 5) * 5} for {nearest_expiry}; indicative IV {pct(iv)}.'
                    else:
                        options_strategy = f'Protective put or bear put spread around {atm_strike}/{atm_strike - 20} for {nearest_expiry}; indicative IV {pct(iv)}.'
                else:
                    iv = None
    except Exception:
        pass

    upside_pct = blended / price - 1 if price else None
    if blended > price * 1.10 and stage2 and in_buy_zone and (vol_ratio or 0) >= 1 and (rr_ratio or 0) >= 2:
        verdict = '🟢 BUY'
        confidence = 'High'
    elif blended > price and (stage2 or not extended):
        verdict = '🟡 WATCH'
        confidence = 'Medium'
    elif blended < price * 0.95:
        verdict = '🔴 PASS'
        confidence = 'Medium'
    else:
        verdict = '⚪ NEUTRAL'
        confidence = 'Low'

    summary = {
        'ticker': TICKER,
        'company_name': company_name,
        'generated_at_utc': generated_at,
        'data_date': data_date,
        'current_price': price,
        'dcf_price': implied_price_dcf,
        'relative_price': implied_price_rel,
        'blended_price': blended,
        'bull_price': bull_price,
        'bear_price': bear_price,
        'upside_pct': upside_pct,
        'wacc': wacc,
        'risk_free_rate': rf,
        'beta': beta,
        'beta_source': beta_source,
        'verdict': verdict,
        'confidence': confidence,
        'peer_adjustment': premium_adjustment,
        'peer_adjustment_reason': adjustment_reason,
        'technicals': {
            'stage2': stage2,
            'ma50': ma50,
            'ma150': ma150,
            'ma200': ma200,
            'pivot': pivot,
            'buy_zone_low': buy_zone_low,
            'buy_zone_high': buy_zone_high,
            'in_buy_zone': in_buy_zone,
            'extended': extended,
            'volume_ratio': vol_ratio,
            'earnings_proximity': earnings_proximity,
        },
    }

    fcff_df = pd.DataFrame(dcf['rows'])
    peers_out = peers_df.copy()
    for col in ['Revenue Growth', 'Gross Margin', 'Operating Margin']:
        peers_out[col] = peers_out[col].map(lambda x: round(x, 4) if pd.notna(x) else np.nan)
    fcff_df.to_csv(OUTPUT_DIR / 'msft_fcff_projection.csv', index=False)
    peers_out.to_csv(OUTPUT_DIR / 'msft_peer_comparison.csv', index=False)
    sensitivity_df.to_csv(OUTPUT_DIR / 'msft_sensitivity_matrix.csv', index=False)
    (OUTPUT_DIR / 'msft_valuation_summary.json').write_text(json.dumps(summary, indent=2))

    peer_median_row = {
        'Ticker': 'Median',
        'Name': 'Peer Median',
        'Market Cap': peers_df['Market Cap'].median(),
        'Revenue Growth': peers_df['Revenue Growth'].median(),
        'Gross Margin': peers_df['Gross Margin'].median(),
        'Operating Margin': peers_df['Operating Margin'].median(),
        'Forward P/E': peers_df['Forward P/E'].median(),
        'EV/Revenue': peers_df['EV/Revenue'].median(),
        'EV/EBITDA': peers_df['EV/EBITDA'].median(),
        'Price': peers_df['Price'].median(),
    }

    def peer_table(df):
        rows = []
        for _, r in df.iterrows():
            market_cap_b = f"${fmt_num(r['Market Cap'] / 1e9, 0)}B" if pd.notna(r['Market Cap']) else 'N/A'
            rows.append(
                f"| {r['Ticker']} | {market_cap_b} | {pct(r['Revenue Growth'])} | {pct(r['Gross Margin'])} | {pct(r['Operating Margin'])} | {fmt_num(r['Forward P/E'])} | {fmt_num(r['EV/Revenue'])} | {fmt_num(r['EV/EBITDA'])} |"
            )
        return '\n'.join(rows)

    peer_table_df = pd.concat([peers_df, pd.DataFrame([peer_median_row])], ignore_index=True)

    sensitivity_lines = []
    for _, row in sensitivity_df.iterrows():
        label = f"{row['WACC']*100:.1f}%"
        vals = []
        for g in [0.015, 0.020, 0.025, 0.030, 0.035]:
            v = row[f'g_{g:.3f}']
            vals.append('N/A' if pd.isna(v) else f"${v:,.0f}")
        sensitivity_lines.append(f"| {label} | {' | '.join(vals)} |")

    if ACCOUNT_SIZE:
        shares_to_buy = int((ACCOUNT_SIZE * RISK_PCT) / stop_distance)
        position_value = shares_to_buy * price
        position_size_line = f'{shares_to_buy} shares ({money(position_value,0)} = {position_value / ACCOUNT_SIZE:.1%} of {money(ACCOUNT_SIZE,0)} account)'
        risk_line = f'{money(ACCOUNT_SIZE * RISK_PCT,0)} ({RISK_PCT:.0%} of account)'
    else:
        shares_formula = '(account_size × risk%) ÷ (entry − stop)'
        position_size_line = f'Formula: {shares_formula}; provide account size for exact sizing.'
        risk_line = f'Formula: account_size × {RISK_PCT:.0%}'

    method_prices = {'DCF': implied_price_dcf, 'Relative': implied_price_rel}
    most_bullish_method = max(method_prices, key=method_prices.get)
    most_bearish_method = min(method_prices, key=method_prices.get)

    report = f"""# Entry Decision: {TICKER} — {company_name}
**Date:** {pd.Timestamp.now('UTC').date().isoformat()} | **Data date:** {data_date} | **Source:** Yahoo Finance via yfinance

## Headline
Blended fair value ≈ {money(blended)} vs current {money(price)} → {pct(upside_pct)} upside/downside.
Most bullish method: {most_bullish_method} at {money(method_prices[most_bullish_method])}. Most bearish: {most_bearish_method} at {money(method_prices[most_bearish_method])}.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---:|---:|---|
| DCF | {money(implied_price_dcf)} | 50% | WACC {pct(wacc)}, terminal g {pct(dcf['terminal_g_used'])}, exit EV/EBITDA {adjusted_ev_ebitda:.1f}x |
| Relative | {money(implied_price_rel)} | 50% | Median of {len(PEERS)} peers with {premium_adjustment:.0%} premium |
| SOTP | N/A | 0% | No segment-level data in yfinance |
| **Blended** | **{money(blended)}** | **100%** | DCF + relative average |

**vs Current Price ({money(price)}):** {pct(upside_pct)} upside/downside

## DCF Build

### Assumptions
| Parameter | Value | Source |
|---|---:|---|
| Revenue growth Y1 | {pct(y1_growth)} | Consensus revenue estimate (+1y) when available |
| Revenue growth Y5 | {pct(growth_path[-1])} | Linear fade toward near-terminal |
| Terminal growth | {pct(dcf['terminal_g_used'])} | Long-run GDP anchor |
| EBIT margin | {pct(ebit_margin)} | 3-year median |
| D&A % of revenue | {pct(da_pct)} | 3-year median |
| CapEx % of revenue | {pct(capex_pct)} | 3-year median |
| ΔNWC % of revenue | {pct(nwc_pct)} | 3-year median |
| WACC | {pct(wacc)} | CAPM + after-tax debt |
| Risk-free rate | {pct(rf)} | {rf_source} |
| Beta | {beta:.2f} | {beta_source} |
| ERP | {pct(ERP)} | Damodaran-style US ERP default |
| Cost of equity | {pct(ke)} | CAPM |
| Cost of debt | {pct(kd)} | Interest expense / debt fallback |
| Tax rate | {pct(tax_rate)} | Historical median, bounded 15%-30% |

### 5-Year FCFF Projection
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---:|---:|---:|---:|---:|---:|---:|
"""
    for row in dcf['rows']:
        report += f"| {row['Year']} | {billions(row['Revenue'])} | {billions(row['EBIT'])} | {billions(row['NOPAT'])} | {billions(row['D&A'])} | {billions(row['CapEx'])} | {billions(row['ΔNWC'])} | {billions(row['FCFF'])} |\n"

    report += f"""

### EV-to-Equity Bridge
| Component | Value |
|---|---:|
| PV of FCFF | {billions(dcf['pv_fcff'])} |
| PV of Terminal Value | {billions(dcf['pv_tv'])} |
| Terminal Value % of EV | {pct(dcf['tv_pct_ev'])} |
| Enterprise Value | {billions(dcf['ev'])} |
| + Cash | {billions(cash)} |
| − Total Debt | {billions(total_debt)} |
| Equity Value | {billions(dcf['equity'])} |
| ÷ Shares Outstanding | {shares_out/1e9:.2f}B |
| **Implied Price** | **{money(implied_price_dcf)}** |

## Peer Comparison
{adjustment_reason}

| Peer | Market Cap | Rev Growth | Gross Margin | Op Margin | Fwd P/E | EV/Rev | EV/EBITDA |
|---|---:|---:|---:|---:|---:|---:|---:|
{peer_table(peer_table_df)}
| MSFT | {f'${fmt_num(market_cap/1e9,0)}B' if market_cap else 'N/A'} | {pct(target_rev_growth)} | {pct(target_gross_margin)} | {pct(info.get('operatingMargins'))} | {fmt_num(info.get('forwardPE'))} | {fmt_num(info.get('enterpriseToRevenue'))} | {fmt_num(info.get('enterpriseToEbitda'))} |
| Premium vs peer median | — | {fmt_num((target_rev_growth - peer_rev_growth_med) * 100, 1, ' pts')} | {fmt_num((target_gross_margin - peer_gross_margin_med) * 100, 1, ' pts')} | — | {fmt_num(((info.get('forwardPE') / med_pe)-1)*100, 1, '%') if info.get('forwardPE') and med_pe else 'N/A'} | {fmt_num(((info.get('enterpriseToRevenue') / med_ev_rev)-1)*100, 1, '%') if info.get('enterpriseToRevenue') and med_ev_rev else 'N/A'} | {fmt_num(((info.get('enterpriseToEbitda') / med_ev_ebitda)-1)*100, 1, '%') if info.get('enterpriseToEbitda') and med_ev_ebitda else 'N/A'} |

Relative valuation outputs:
- Implied price from adjusted forward P/E: {money(implied_pe)}
- Implied price from adjusted EV/Revenue: {money(implied_ev_rev)}
- Implied price from adjusted EV/EBITDA: {money(implied_ev_ebitda)}
- **Relative fair value (median): {money(implied_price_rel)}**

## Sensitivity Matrix (DCF implied share price)
| WACC ↓ \\ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---:|---:|---:|---:|---:|
{chr(10).join(sensitivity_lines)}

## Scenarios (DCF-based)
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---:|---:|---:|---:|---:|---:|
| 🐂 Bull | +3% | +2 pts | -1.0 pts | 3.0% | {money(bull_price)} | {pct(bull_price/price - 1)} |
| 📊 Base | — | — | — | {pct(dcf['terminal_g_used'])} | {money(implied_price_dcf)} | {pct(implied_price_dcf/price - 1)} |
| 🐻 Bear | -3% | -2 pts | +1.0 pts | 1.5% | {money(bear_price)} | {pct(bear_price/price - 1)} |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | {money(price)} |
| 50 / 150 / 200 DMA | {money(ma50)} / {money(ma150)} / {money(ma200)} |
| Stage 2 Trend Template | {'✅ Yes' if stage2 else '❌ No'} |
| Buy Zone | {money(buy_zone_low)} – {money(buy_zone_high)} |
| In Buy Zone? | {'✅ Yes' if in_buy_zone else '❌ No — extended' if extended else '⏳ Not yet'} |
| Stop Loss | {money(stop_price)} (-8.0% from current price) |
| Position Size | {position_size_line} |
| Risk Per Trade | {risk_line} |
| Target 1 (+15%) | {money(target_1)} |
| Target 2 (+30%) | {money(target_2)} |
| Reward/Risk | {rr_ratio:.2f}:1 |
| Earnings Proximity | {earnings_proximity} |
| Volume Confirmation | {('✅' if (vol_ratio or 0) >= 1 else '❌')} {vol_ratio:.2f}x 20-day avg |

## Options Strategy
{options_strategy}

## Verdict
**{verdict}**
**Confidence:** {confidence}

MSFT screens as {'undervalued' if blended > price else 'overvalued' if blended < price else 'roughly fairly valued'} on the blended model. The technical backdrop is {'constructive' if stage2 else 'mixed'}, with price {'inside' if in_buy_zone else 'above' if extended else 'below'} the modeled buy zone. Estimate-revision data is not cleanly exposed by yfinance, so the call leans more heavily on valuation + price trend than on revision momentum.

## Key Risks
1. AI/data-center CapEx stays elevated longer than modeled, which would pressure FCFF and make the DCF too optimistic.
2. Azure/cloud growth decelerates faster than the consensus-based {pct(y1_growth)} starting point, compressing both revenue growth and deserved multiple.
3. Peer comps may understate or overstate fair value because MSFT is broader than pure-play software peers; the +10% premium is a judgment call.
4. If the next earnings print or guidance update is within two weeks, entry timing risk rises sharply for a fresh position. {earnings_warning}

## Caveats
- yfinance is unofficial and some fields can be stale or missing.
- DCF sensitivity matters more than the point estimate.
- Terminal value contributes {pct(dcf['tv_pct_ev'])} of modeled EV, so fair value is highly assumption-sensitive.
- No SOTP was run because yfinance does not provide segment-level profit disclosure.
- This is research/educational output, not financial advice.
"""

    (OUTPUT_DIR / 'entry-MSFT-report.md').write_text(report)
    print(json.dumps(summary, indent=2))
    print(f'Wrote outputs to {OUTPUT_DIR}')


if __name__ == '__main__':
    main()
