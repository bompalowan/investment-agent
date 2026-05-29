# NASDAQ sectors with the most mega-cap stocks — 2026-05-29

> Research/educational output only. Not financial advice.
> Source: Yahoo Finance via yfinance | Data date: 2026-05-29 | Generated: 2026-05-29 02:43 UTC

## What stands out

- **Most mega-cap-heavy sector:** Technology with **19** NASDAQ-listed mega-cap tickers.
- **Best cap-weighted mega-cap YTD performance:** Technology at **+44.3%**.
- **Runner-up YTD sector:** Communication Services at **+17.9%**.
- **Mega-cap threshold used:** market cap > **$200B**.
- **Universe scanned:** 3,966 NASDAQ tickers across NMS, NGM, and NCM. YTD returns were computed from adjusted close history for the **30** mega-cap tickers found.

## Sector ranking — mega-cap count and YTD

| Rank | Sector | Mega-cap tickers | Sector tickers | Mega-cap share | Mega-cap total mcap | Cap-weighted mega-cap YTD | Equal-weight mega-cap YTD | Median mega-cap YTD | Best mega-cap |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Technology | 19 | 641 | 3.0% | $21.46T | +44.3% | +92.3% | +53.5% | SNDK (+496.4%) |
| 2 | Communication Services | 6 | 207 | 2.9% | $11.79T | +17.9% | +5.2% | -2.6% | GOOGL (+23.9%) |
| 3 | Consumer Cyclical | 2 | 311 | 0.6% | $4.61T | +13.7% | +10.9% | +10.9% | AMZN (+21.0%) |
| 4 | Consumer Defensive | 2 | 147 | 1.4% | $1.39T | +9.3% | +11.3% | +11.3% | COST (+16.8%) |
| 5 | Basic Materials | 1 | 105 | 1.0% | $232.1B | +17.4% | +17.4% | +17.4% | LIN (+17.4%) |

## Mega-cap constituents

| Sector | Ticker | Company | Market cap | YTD | Price | Fwd P/E |
|---|---|---|---:|---:|---:|---:|
| Basic Materials | LIN | Linde plc | $232.1B | +17.4% | $501.98 | 25.5 |
| Communication Services | GOOGL | Alphabet Inc. | $4.73T | +23.9% | $390.13 | 26.9 |
| Communication Services | GOOG | Alphabet Inc. | $4.68T | +22.5% | $386.12 | 26.7 |
| Communication Services | META | Meta Platforms, Inc. | $1.61T | -2.2% | $635.29 | 17.6 |
| Communication Services | NFLX | Netflix, Inc. | $363.6B | -5.1% | $86.36 | 22.5 |
| Communication Services | TMUS | T-Mobile US, Inc. | $204.5B | -4.8% | $189.01 | 13.5 |
| Communication Services | APP | Applovin Corporation | $201.5B | -3.0% | $599.89 | 27.4 |
| Consumer Cyclical | AMZN | Amazon.com, Inc. | $2.95T | +21.0% | $274.00 | 27.8 |
| Consumer Cyclical | TSLA | Tesla, Inc. | $1.66T | +0.9% | $442.10 | 176.2 |
| Consumer Defensive | WMT | Walmart Inc. | $947.8B | +5.9% | $118.90 | 36.2 |
| Consumer Defensive | COST | Costco Wholesale Corporation | $441.5B | +16.8% | $995.20 | 44.1 |
| Technology | NVDA | NVIDIA Corporation | $5.19T | +13.5% | $214.25 | 16.9 |
| Technology | AAPL | Apple Inc. | $4.59T | +15.5% | $312.51 | 32.5 |
| Technology | MSFT | Microsoft Corporation | $3.17T | -9.3% | $426.99 | 22.1 |
| Technology | AVGO | Broadcom Inc. | $2.02T | +23.0% | $426.58 | 23.2 |
| Technology | MU | Micron Technology, Inc. | $1.04T | +192.9% | $923.52 | 8.8 |
| Technology | AMD | Advanced Micro Devices, Inc. | $844.8B | +131.8% | $518.09 | 40.0 |
| Technology | ASML | ASML Holding N.V. - New York Re | $618.9B | +38.5% | $1,605.77 | 33.8 |
| Technology | INTC | Intel Corporation | $607.6B | +207.0% | $120.89 | 78.5 |
| Technology | CSCO | Cisco Systems, Inc. | $467.6B | +56.9% | $118.64 | 24.9 |
| Technology | LRCX | Lam Research Corporation | $397.7B | +72.0% | $318.00 | 40.0 |
| Technology | ARM | Arm Holdings plc | $358.1B | +192.2% | $335.27 | 109.7 |
| Technology | AMAT | Applied Materials, Inc. | $357.0B | +67.7% | $449.68 | 27.8 |
| Technology | PLTR | Palantir Technologies Inc. | $343.6B | -14.6% | $143.34 | 69.1 |
| Technology | TXN | Texas Instruments Incorporated | $287.5B | +80.1% | $315.95 | 33.6 |
| Technology | QCOM | QUALCOMM Incorporated | $256.4B | +41.5% | $243.29 | 22.9 |
| Technology | KLAC | KLA Corporation | $251.8B | +51.6% | $1,927.63 | 38.7 |
| Technology | SNDK | Sandisk Corporation | $243.1B | +496.4% | $1,641.64 | 9.3 |
| Technology | PANW | Palo Alto Networks, Inc. | $209.1B | +43.7% | $257.77 | 64.8 |
| Technology | ADI | Analog Devices, Inc. | $204.1B | +53.5% | $419.01 | 28.4 |

## Method

1. Pulled NASDAQ-listed equities from Yahoo Finance's screener for NMS, NGM, and NCM, grouped by sector.
2. Classified mega caps as market cap greater than $200B.
3. Computed YTD return for each mega-cap ticker from yfinance adjusted close history (`history/download(period="ytd")`).
4. Ranked sectors by mega-cap ticker count; YTD performance is shown as both market-cap-weighted and equal-weight averages of those mega-cap constituents.

## Output files

- `sector_mega_cap_summary.csv`
- `mega_cap_constituents.csv`
- `scan_log.csv`
