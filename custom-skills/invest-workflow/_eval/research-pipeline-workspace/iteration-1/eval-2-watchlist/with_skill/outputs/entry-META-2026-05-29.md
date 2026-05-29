# Entry Decision: META — Meta Platforms, Inc.
**Date:** 2026-05-29 | **Source:** Yahoo Finance via yfinance

> Research/educational output only. Not financial advice.

## Headline
Blended fair value ≈ $1,027.15 vs current $627.12 → +63.8% upside/downside.
Most bullish method: Relative at $1,135.98. Most bearish: DCF at $918.32.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | $918.32 | 50% | WACC 10.7%, terminal g 2.5% |
| Relative | $1,135.98 | 50% | Median of 5 peers; Applied +15% peer multiple adjustment for target growth/margin versus peers. |
| SOTP | Skipped | — | No segment data available from yfinance |
| **Blended** | **$1,027.15** | **100%** | DCF + Relative only |

**vs Current Price ($627.12):** +63.8%

## DCF Build
### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | 19.3% | Consensus if available, else historical CAGR |
| Revenue growth Y5 | 3.5% | Faded toward terminal |
| Terminal growth | 2.5% | Long-run GDP ceiling |
| EBIT margin | 41.4% | 3yr median |
| D&A % of revenue | 9.3% | 3yr median |
| CapEx % of revenue | 22.6% | 3yr median |
| WACC | 10.7% | CAPM + debt cost |
| Risk-free rate | 4.44% | live 10Y UST via ^TNX |
| Cost of equity | 11.3% | rf + beta × ERP |
| Cost of debt | 1.3% | Effective or fallback |
| Tax rate | 17.6% | 3yr median effective |

### 5-Year FCFF Projection ($M)
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|
| Y1 | 239,712 | 99,332 | 81,886 | 22,205 | 54,290 | 1,527 | 48,274 |
| Y2 | 276,472 | 114,564 | 94,443 | 25,610 | 62,615 | 1,761 | 55,677 |
| Y3 | 307,962 | 127,613 | 105,200 | 28,527 | 69,747 | 1,962 | 62,018 |
| Y4 | 330,890 | 137,114 | 113,032 | 30,651 | 74,940 | 2,108 | 66,635 |
| Y5 | 342,471 | 141,913 | 116,988 | 31,724 | 77,562 | 2,182 | 68,968 |

### EV-to-Equity Bridge ($M)
| Component | Value |
|---|---|
| PV of FCFF | 220,339 |
| PV of Terminal Value | 1,801,916 |
| Terminal Value % of EV | 89.1% |
| Enterprise Value | 2,022,255 |
| + Cash | 81,180 |
| − Total Debt | 86,769 |
| Equity Value | 2,016,666 |
| ÷ Shares Outstanding | 2,196M |
| **Implied Price** | **$918.32** |

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
| GOOGL | 26.5x | 11.1x | 29.1x | 60.4% | +21.8% |
| AMZN | 27.6x | 4.1x | 19.5x | 50.6% | +16.6% |
| MSFT | 23.0x | 10.1x | 17.5x | 68.3% | +18.3% |
| AAPL | 32.3x | 10.2x | 28.8x | 47.9% | +16.6% |
| NFLX | 22.4x | 7.9x | 25.8x | 49.0% | +16.2% |
| **Peer Median** | 30.4x | 11.6x | 29.6x | 50.6% | +16.6% |
| **META** | 17.3x | 7.5x | 14.8x | 81.9% | +33.1% |
| **Premium/Discount Note** | — | — | — | — | Applied +15% peer multiple adjustment for target growth/margin versus peers. |

## Sensitivity Matrix (Implied Share Price)
| WACC ↓ \ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
| 9.7% | $343 | $360 | $380 | $402 | $427 |
| 10.2% | $323 | $338 | $354 | $373 | $395 |
| 10.7% | $305 | $318 | $332 | $348 | $367 |
| 11.2% | $288 | $300 | $312 | $327 | $343 |
| 11.7% | $274 | $284 | $295 | $307 | $321 |

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | −1% | 3.0% | $1,178.26 | +87.9% |
| 📊 Base | — | — | — | 2.5% | $918.32 | +46.4% |
| 🐻 Bear | −3% | −2% | +1% | 1.5% | $715.19 | +14.0% |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | $627.12 |
| Buy Zone | $635.29 – $667.05 |
| In Buy Zone? | ⏳ Not yet |
| Stop Loss | $576.95 (-8.0% from entry) |
| Position Size | Shares = (Account × 1%) / ($627.12 − $576.95) |
| Risk Per Trade | 1.0% of account |
| Target 1 (+15%) | $721.19 |
| Target 2 (+30%) | $815.26 |
| Reward/Risk | 1.88:1 |
| Earnings Proximity | ✅ Clear (>14 days or unavailable) |
| Volume Confirmation | ⚠️ 0.30x avg |

## Options Strategy
Options chain not used in this abbreviated test run; yfinance options overlay skipped.

## Verdict
**🔴 PASS**
**Confidence:** Low

The blended value range points to +63.8% versus spot, while the chart is Stage 4 with SEPA 2/8 and entry status '⏳ Not yet'. Revision trend is N/A over 30 days; the key swing factor is whether the stock can improve/hold relative strength without running into the next earnings catalyst.

## Key Risks
1. DCF output is sensitive to WACC (10.7%) and terminal growth (2.5%).
2. Business risk: competition and ad/streaming/cloud demand can compress revenue expectations quickly in this group.
3. Technical/timing risk: current entry status is ⏳ not yet with buy zone anchored to the recent 20-day high.
4. Macro risk: rate volatility and sector rotation can compress large-cap growth multiples even if fundamentals remain solid.

## Caveats
- TTM data may lag real-time; peer multiples reflect current market sentiment.
- DCF sensitivity table matters more than the point estimate.
- yfinance data is unofficial; cross-check any decision with primary SEC filings.
- Not financial advice — research and educational purposes only.