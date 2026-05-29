---
name: nasdaq-universe
description: >
  Scan and map the full NASDAQ stock universe by sector, industry, and market cap tier.
  Use this skill whenever the user asks to map NASDAQ, scan all NASDAQ stocks, see sector
  breakdowns, market cap distributions, or explore the NASDAQ universe.
  Triggers: "map NASDAQ", "NASDAQ universe", "scan all NASDAQ stocks", "sector breakdown",
  "market cap tiers", "which sectors are on NASDAQ", "show me all NASDAQ tickers",
  "NASDAQ market map", "how many stocks on NASDAQ", "universe exploration",
  "list all NASDAQ companies", "NASDAQ by sector".
---

# NASDAQ Universe Scan

Scans and maps all NASDAQ-listed stocks by sector, industry, and market cap tier. Produces a comprehensive universe report for downstream sector and stock analysis.

**Disclaimer:** Research/educational output only. Not financial advice. Data sourced from Yahoo Finance via yfinance.

---

## Step 1: Ensure yfinance Is Available

```
!`python3 -c "import yfinance; print('yfinance ' + yfinance.__version__ + ' installed')" 2>/dev/null || echo "YFINANCE_NOT_INSTALLED"`
```

If `YFINANCE_NOT_INSTALLED`, install before proceeding:

```python
import subprocess, sys
subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "yfinance"])
```

---

## Step 2: Fetch All NASDAQ Tickers

Use yfinance's Screener with EquityQuery to pull all NASDAQ-listed equities.

```python
import yfinance as yf

# Build screener query for NASDAQ exchange
eq = yf.EquityQuery("eq", ["exchange", "NMS"])  # NMS = NASDAQ Global Select Market
sc = yf.Screener()
sc.set_default_body(eq)

# Fetch results — paginate if needed
offset = 0
all_tickers = []
while True:
    sc.set_default_body(eq, offset=offset, size=250)
    result = sc.response
    quotes = result.get("quotes", [])
    if not quotes:
        break
    all_tickers.extend(quotes)
    offset += len(quotes)
    if len(quotes) < 250:
        break
```

Also try broader exchange codes if NMS returns limited results:
- `NMS` — NASDAQ Global Select Market
- `NGM` — NASDAQ Global Market
- `NCM` — NASDAQ Capital Market

Combine all three for full coverage. Remove duplicates by symbol.

---

## Step 3: Enrich Each Ticker

For each ticker, pull key metadata. Batch to avoid rate limits (0.5s delay per 50 tickers).

| Field | Source | Fallback |
|---|---|---|
| Sector | `ticker.info["sector"]` | "Unknown" |
| Industry | `ticker.info["industry"]` | "Unknown" |
| Market Cap | `ticker.info["marketCap"]` | Skip ticker |
| Current Price | `ticker.fast_info["lastPrice"]` | `ticker.info["currentPrice"]` |
| YTD Return | Computed from `ticker.history(period="ytd")` | N/A |
| Country | `ticker.info["country"]` | "Unknown" |

### Market Cap Tiers

| Tier | Range |
|---|---|
| Mega | > $200B |
| Large | $10B – $200B |
| Mid | $2B – $10B |
| Small | $300M – $2B |
| Micro | < $300M |

---

## Step 4: Group and Aggregate

1. **Group by sector** → count tickers, sum market cap
2. **Within each sector**, group by industry
3. **Cross-tabulate** sector × market cap tier (count matrix)
4. **Sector-level aggregates:**
   - Stock count
   - Average forward P/E (from `info["forwardPE"]`)
   - Median market cap
   - Average YTD return
   - Total sector market cap

---

## Step 5: Generate Report

Save to `reports/nasdaq-universe-YYYY-MM-DD.md` with this structure:

```markdown
# NASDAQ Universe Map — YYYY-MM-DD

## Summary
- Total tickers scanned: X
- Successfully enriched: Y
- Data date: YYYY-MM-DD (source: Yahoo Finance via yfinance)
- Scan timestamp: HH:MM UTC

## Sector × Market Cap Matrix
| Sector | Mega | Large | Mid | Small | Micro | Total |
|---|---|---|---|---|---|---|
| Technology | X | X | X | X | X | X |
| Health Care | ... | | | | | |
| ... | | | | | | |
| **Total** | | | | | | |

## Sector Metrics
| Sector | Count | Total MCap | Avg Fwd P/E | Median MCap | Avg YTD % |
|---|---|---|---|---|---|
| Technology | | | | | |
| ... | | | | | |

## Top 10 Sectors by Stock Count
[Ranked list with count and % of total]

## Full Ticker List by Sector

### Technology
| Ticker | Company | Industry | MCap Tier | MCap ($B) | Price | Fwd P/E | YTD % |
|---|---|---|---|---|---|---|---|
| AAPL | Apple Inc | Consumer Electronics | Mega | 3,200 | 198.50 | 28.5 | +12.3% |
| ... | | | | | | | |

### Health Care
...

[Repeat for all sectors]
```

---

## Step 6: Error Handling

| Condition | Action |
|---|---|
| Screener returns 0 results | Try alternative exchange codes, report error if all fail |
| Rate limited by Yahoo Finance | Increase delay to 1s per ticker, retry after 60s |
| Individual ticker enrichment fails | Skip ticker, log to "Skipped Tickers" section at end of report |
| Market cap is None/0 | Exclude from tier classification, include in "Unclassified" |
| Sector is None/"" | Group under "Unknown" sector |

---

## Step 7: Optional Enhancements

If `funda-data` is available, enrich with:
- Real-time quotes for more accurate prices
- Additional screening criteria

If a recent universe scan exists (< 7 days old), offer to refresh incrementally rather than full rescan.

---

## Reference Files

- `api_reference.md` — yfinance API reference with screener examples and data field documentation
