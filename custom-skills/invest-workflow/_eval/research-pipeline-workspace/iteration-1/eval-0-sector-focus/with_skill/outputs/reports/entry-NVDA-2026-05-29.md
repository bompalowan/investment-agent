# Entry Decision: NVDA — NVIDIA Corporation
**Date:** 2026-05-29 | **Source:** Yahoo Finance via yfinance

## Headline
Blended fair value ≈ $363.92 vs current $216.45 → +68.1% upside/downside.
Most bullish method: Relative at $441.61. Most bearish: DCF at $286.23.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | $286.23 | 50% | WACC 16.7%, terminal g 2.5% |
| Relative | $441.61 | 50% | Median of 5 peers; Applied +10% peer multiple adjustment for above-peer growth |
| SOTP | N/A | — | No segment data available in yfinance |
| **Blended** | **$363.92** | **100%** | |

**vs Current Price ($216.45):** +68.1% upside/downside

## DCF Build

### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | 39.9% | Consensus / hist CAGR |
| Revenue growth Y5 | 3.5% | Faded toward terminal |
| Terminal growth | 2.5% | Long-run GDP proxy |
| EBIT margin | 60.4% | 3yr median |
| D&A % of revenue | 1.4% | 3yr median |
| CapEx % of revenue | 2.5% | 3yr median |
| WACC | 16.7% | CAPM / debt mix |
| Risk-free rate | 4.4% | live 10Y UST (^TNX) |
| Cost of equity | 16.8% | CAPM |
| Cost of debt | 2.0% | Effective rate |
| Tax rate | 15.0% | 3yr median effective |

### 5-Year FCFF Projection ($M)
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|
| Y1 | 302,097 | 182,411 | 155,050 | 4,315 | 7,491 | 21,721 | 130,152 |
| Y2 | 395,143 | 238,594 | 202,805 | 5,644 | 9,799 | 28,412 | 170,239 |
| Y3 | 480,889 | 290,369 | 246,814 | 6,869 | 11,925 | 34,577 | 207,181 |
| Y4 | 541,481 | 326,956 | 277,912 | 7,734 | 13,427 | 38,934 | 233,286 |
| Y5 | 560,433 | 338,399 | 287,639 | 8,005 | 13,897 | 40,296 | 241,451 |

### EV-to-Equity Bridge ($M)
| Component | Value |
|---|---|
| PV of FCFF | 603,560 |
| PV of Terminal Value | 6,288,809 |
| Terminal Value % of EV | 91.2% |
| Enterprise Value | 6,892,368 |
| + Cash | 53,172 |
| − Total Debt | 12,814 |
| Equity Value | 6,932,726 |
| ÷ Shares Outstanding | 24,221 |
| **Implied Price** | **$286.23** |

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
| AVGO | 24.0x | 30.3x | 55.7x | 76.7% | +29.5% |
| AMD | 39.7x | 22.3x | 112.6x | 53.1% | +37.8% |
| MU | 9.3x | 17.9x | 28.2x | 58.4% | +196.3% |
| MRVL | 36.8x | 20.9x | 67.0x | 51.5% | +27.6% |
| ARM | 113.2x | 72.2x | 333.4x | 97.5% | +20.1% |
| **Peer Median** | 36.8x | 22.3x | 67.0x | 58.4% | +29.5% |
| **NVDA** | 17.1x | 20.3x | 31.1x | 74.1% | +85.2% |

## Sensitivity Matrix (Implied Share Price)
| WACC ↓ \ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
| 15.7% | $298.12 | $298.83 | $299.60 | $300.42 | $301.31 |
| 16.2% | $291.45 | $292.10 | $292.80 | $293.55 | $294.36 |
| **16.7% (Base)** | $284.99 | $285.59 | $286.23 | $286.91 | $287.65 |
| 17.2% | $278.74 | $279.29 | $279.87 | $280.50 | $281.17 |
| 17.7% | $272.67 | $273.18 | $273.72 | $274.30 | $274.91 |

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | -1% | 3.0% | $349.33 | +61.4% |
| 📊 Base | — | — | — | 2.5% | $286.23 | +32.2% |
| 🐻 Bear | -3% | -2% | +1% | 1.5% | $233.73 | +8.0% |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | $216.45 |
| Buy Zone | $235.74 – $247.53 |
| In Buy Zone? | ⏳ Not yet |
| Stop Loss | $199.13 (-8.0% from entry) |
| Position Size | Illustrative 57 shares ($12,338 = 12.3% of $100,000 account) |
| Risk Per Trade | $1,000 (1.0%) |
| Target 1 (+15%) | $248.92 |
| Target 2 (+30%) | $281.38 |
| Reward/Risk | 1.87:1 |
| Earnings Proximity | ✅ Clear |
| Volume Confirmation | ❌ 0.36x avg |

## Options Strategy
Nearest expiry 2026-05-29; approximate ATM IV 15.3%. If using options, prefer a bull call spread or cash-secured put.

## Verdict
**🟢 BUY**
**Confidence:** Medium
Valuation still offers a meaningful cushion versus spot, the trend remains constructive, and the setup is close enough to a proper entry to justify actionable follow-up.

## Key Risks
1. DCF output is highly sensitive to WACC and terminal value assumptions.
2. Semiconductor demand can swing sharply with AI capex, memory pricing, and broader cyclicality.
3. Technical timing risk increases if the stock is extended above its pivot or if earnings are near.
4. Rates, export controls, and geopolitical shocks can compress multiples quickly across the group.

## Caveats
- TTM data may lag real-time; peer multiples reflect current market sentiment
- DCF sensitivity table matters more than the point estimate
- yfinance data is unofficial; cross-check any decision with primary SEC filings
- Not financial advice — research and educational purposes only