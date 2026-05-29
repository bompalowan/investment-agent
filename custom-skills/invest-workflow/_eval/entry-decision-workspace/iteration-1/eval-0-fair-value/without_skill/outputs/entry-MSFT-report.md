# Entry Decision: MSFT — Microsoft Corporation
**Date:** 2026-05-29 | **Data date:** 2026-05-29 | **Source:** Yahoo Finance via yfinance

## Headline
Blended fair value ≈ $325.09 vs current $441.64 → -26.4% upside/downside.
Most bullish method: DCF at $325.52. Most bearish: Relative at $324.66.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---:|---:|---|
| DCF | $325.52 | 50% | WACC 10.1%, terminal g 2.5%, exit EV/EBITDA 21.1x |
| Relative | $324.66 | 50% | Median of 6 peers with 10% premium |
| SOTP | N/A | 0% | No segment-level data in yfinance |
| **Blended** | **$325.09** | **100%** | DCF + relative average |

**vs Current Price ($441.64):** -26.4% upside/downside

## DCF Build

### Assumptions
| Parameter | Value | Source |
|---|---:|---|
| Revenue growth Y1 | 16.5% | Consensus revenue estimate (+1y) when available |
| Revenue growth Y5 | 3.5% | Linear fade toward near-terminal |
| Terminal growth | 2.5% | Long-run GDP anchor |
| EBIT margin | 44.6% | 3-year median |
| D&A % of revenue | 9.1% | 3-year median |
| CapEx % of revenue | 18.1% | 3-year median |
| ΔNWC % of revenue | 1.1% | 3-year median |
| WACC | 10.1% | CAPM + after-tax debt |
| Risk-free rate | 4.4% | Yahoo Finance ^TNX live 10Y UST |
| Beta | 1.09 | Yahoo Finance beta |
| ERP | 5.5% | Damodaran-style US ERP default |
| Cost of equity | 10.5% | CAPM |
| Cost of debt | 1.9% | Interest expense / debt fallback |
| Tax rate | 18.2% | Historical median, bounded 15%-30% |

### 5-Year FCFF Projection
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---:|---:|---:|---:|---:|---:|---:|
| Y1 | $328.3B | $146.6B | $119.9B | $29.9B | $59.6B | $3.7B | $86.5B |
| Y2 | $371.9B | $166.0B | $135.8B | $33.8B | $67.5B | $4.2B | $98.0B |
| Y3 | $409.2B | $182.7B | $149.4B | $37.2B | $74.2B | $4.6B | $107.8B |
| Y4 | $436.8B | $195.0B | $159.5B | $39.7B | $79.3B | $4.9B | $115.1B |
| Y5 | $452.1B | $201.9B | $165.1B | $41.1B | $82.0B | $5.1B | $119.1B |


### EV-to-Equity Bridge
| Component | Value |
|---|---:|
| PV of FCFF | $391.7B |
| PV of Terminal Value | $2,073.7B |
| Terminal Value % of EV | 84.1% |
| Enterprise Value | $2,465.3B |
| + Cash | $78.2B |
| − Total Debt | $125.4B |
| Equity Value | $2,418.1B |
| ÷ Shares Outstanding | 7.43B |
| **Implied Price** | **$325.52** |

## Peer Comparison
Applied +10% premium to peer medians because MSFT has stronger gross margins, a better balance sheet, and a wider platform moat than the selected software peers.

| Peer | Market Cap | Rev Growth | Gross Margin | Op Margin | Fwd P/E | EV/Rev | EV/EBITDA |
|---|---:|---:|---:|---:|---:|---:|---:|
| ORCL | $621B | 21.7% | 67.1% | 32.7% | 26.9 | 11.1 | 26.0 |
| CRM | $155B | 13.3% | 77.6% | 21.8% | 12.2 | 4.3 | 14.2 |
| NOW | $125B | 22.1% | 76.6% | 13.3% | 24.1 | 7.8 | 37.9 |
| ADBE | $102B | 12.0% | 89.4% | 38.8% | 9.5 | 4.0 | 10.2 |
| SAP | $213B | 6.0% | 73.7% | 30.0% | 18.3 | 5.4 | 17.4 |
| WDAY | $34B | 13.5% | 75.8% | 13.3% | 11.0 | 3.2 | 20.9 |
| Median | $140B | 13.4% | 76.2% | 25.9% | 15.3 | 4.9 | 19.2 |
| MSFT | $3,281B | 18.3% | 68.3% | 46.3% | 22.8 | 10.1 | 17.5 |
| Premium vs peer median | — | 4.9 pts | -7.9 pts | — | 49.6% | 108.4% | -8.9% |

Relative valuation outputs:
- Implied price from adjusted forward P/E: $324.66
- Implied price from adjusted EV/Revenue: $222.39
- Implied price from adjusted EV/EBITDA: $563.76
- **Relative fair value (median): $324.66**

## Sensitivity Matrix (DCF implied share price)
| WACC ↓ \ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---:|---:|---:|---:|---:|
| 9.1% | $339 | $345 | $350 | $357 | $366 |
| 9.6% | $328 | $332 | $337 | $343 | $350 |
| 10.1% | $317 | $321 | $326 | $331 | $336 |
| 10.6% | $307 | $311 | $315 | $319 | $324 |
| 11.1% | $298 | $301 | $304 | $308 | $312 |

## Scenarios (DCF-based)
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---:|---:|---:|---:|---:|---:|
| 🐂 Bull | +3% | +2 pts | -1.0 pts | 3.0% | $403.81 | -8.6% |
| 📊 Base | — | — | — | 2.5% | $325.52 | -26.3% |
| 🐻 Bear | -3% | -2 pts | +1.0 pts | 1.5% | $260.39 | -41.0% |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | $441.64 |
| 50 / 150 / 200 DMA | $402.65 / $440.63 / $458.42 |
| Stage 2 Trend Template | ❌ No |
| Buy Zone | $441.58 – $463.66 |
| In Buy Zone? | ✅ Yes |
| Stop Loss | $406.31 (-8.0% from current price) |
| Position Size | Formula: (account_size × risk%) ÷ (entry − stop); provide account size for exact sizing. |
| Risk Per Trade | Formula: account_size × 1% |
| Target 1 (+15%) | $507.89 |
| Target 2 (+30%) | $574.13 |
| Reward/Risk | 1.87:1 |
| Earnings Proximity | ✅ 61 days away |
| Volume Confirmation | ❌ 0.50x 20-day avg |

## Options Strategy
Protective put or bear put spread around 440/420 for 2026-05-29; indicative IV 6.7%.

## Verdict
**🔴 PASS**
**Confidence:** Medium

MSFT screens as overvalued on the blended model. The technical backdrop is mixed, with price inside the modeled buy zone. Estimate-revision data is not cleanly exposed by yfinance, so the call leans more heavily on valuation + price trend than on revision momentum.

## Key Risks
1. AI/data-center CapEx stays elevated longer than modeled, which would pressure FCFF and make the DCF too optimistic.
2. Azure/cloud growth decelerates faster than the consensus-based 16.5% starting point, compressing both revenue growth and deserved multiple.
3. Peer comps may understate or overstate fair value because MSFT is broader than pure-play software peers; the +10% premium is a judgment call.
4. If the next earnings print or guidance update is within two weeks, entry timing risk rises sharply for a fresh position. Next earnings-related date from Yahoo Finance metadata: 2026-07-29.

## Caveats
- yfinance is unofficial and some fields can be stale or missing.
- DCF sensitivity matters more than the point estimate.
- Terminal value contributes 84.1% of modeled EV, so fair value is highly assumption-sensitive.
- No SOTP was run because yfinance does not provide segment-level profit disclosure.
- This is research/educational output, not financial advice.
