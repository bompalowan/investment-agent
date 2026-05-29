# Default Peer Universes

Pre-configured peer groups for automatic peer selection when the user doesn't specify comparison stocks.

---

## By Sector / Theme

### AI & Semiconductors
```
NVDA, AMD, AVGO, GOOGL, TSLA, QCOM
```
Use for: MU, NVDA, AMD, AVGO, MRVL, QCOM, INTC, ARM, SMCI

### Mega-Cap Tech (Magnificent 7+)
```
AAPL, MSFT, GOOGL, AMZN, META, NVDA, TSLA
```
Use for: Any mega-cap comparison or broad tech benchmark

### Cloud & Enterprise Software
```
MSFT, GOOGL, AMZN, CRM, NOW, SNOW, DDOG, PLTR
```
Use for: CRM, NOW, SNOW, DDOG, PLTR, PANW, ZS, CRWD, MDB

### Consumer Internet
```
GOOGL, META, AMZN, NFLX, ABNB, BKNG, UBER, DASH
```
Use for: META, NFLX, ABNB, BKNG, UBER, DASH, PINS, SNAP

### Fintech & Payments
```
V, MA, PYPL, SQ, COIN, HOOD, SOFI, AFRM
```
Use for: V, MA, PYPL, SQ (Block), COIN, HOOD, SOFI, AFRM

### Biotech & Healthcare
```
AMGN, GILD, VRTX, REGN, BIIB, MRNA, ISRG, DXCM
```
Use for: Any NASDAQ-listed biotech or healthcare name

### EV & Clean Energy
```
TSLA, RIVN, LCID, ENPH, FSLR, ON, CHPT
```
Use for: TSLA, RIVN, LCID, and clean energy plays

### Networking & Communications
```
CSCO, ANET, JNPR, ZS, PANW, CRWD, NET, FTNT
```
Use for: Networking infrastructure and cybersecurity

---

## Selection Rules

1. **User specifies peers** → Use exactly those tickers
2. **User specifies a theme** (e.g., "vs AI stocks") → Use the matching theme group above
3. **Neither specified** → Auto-detect based on target stock's sector/industry:
   - Look up target's `info["sector"]` and `info["industry"]`
   - Match to the closest group above
   - Remove the target ticker from the peer list if present
   - Aim for 5–7 peers (trim the largest list, never fewer than 3)

4. **Mixed sectors** → If user asks "MU vs AAPL, TSLA, GOOGL" — use exactly what they say regardless of sector mismatch

---

## Market Benchmarks (Non-Peers)

These are used as reference bands in Chart 3, not as P/E lines (ETFs lack earnings_dates):

| Benchmark | Ticker | Typical P/E | Use |
|-----------|--------|-------------|-----|
| NASDAQ-100 | QQQ | 25–35x | Primary benchmark for NASDAQ stocks |
| S&P 500 | SPY | 18–25x | Broad market reference |
| Russell 2000 | IWM | 15–30x | Small-cap reference |

Access current P/E via `yf.Ticker("QQQ").info["trailingPE"]`.
