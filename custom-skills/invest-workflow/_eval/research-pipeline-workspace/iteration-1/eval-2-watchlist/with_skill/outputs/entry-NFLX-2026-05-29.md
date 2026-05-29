# Entry Decision: NFLX — Netflix, Inc.
**Date:** 2026-05-29 | **Source:** Yahoo Finance via yfinance

> Research/educational output only. Not financial advice.

## Headline
Blended fair value ≈ $82.17 vs current $86.25 → -4.7% upside/downside.
Most bullish method: DCF at $94.34. Most bearish: Relative at $70.01.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | $94.34 | 50% | WACC 12.6%, terminal g 2.5% |
| Relative | $70.01 | 50% | Median of 5 peers; Applied +5% peer multiple adjustment for target growth/margin versus peers. |
| SOTP | Skipped | — | No segment data available from yfinance |
| **Blended** | **$82.17** | **100%** | DCF + Relative only |

**vs Current Price ($86.25):** -4.7%

## DCF Build
### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | 11.7% | Consensus if available, else historical CAGR |
| Revenue growth Y5 | 3.5% | Faded toward terminal |
| Terminal growth | 2.5% | Long-run GDP ceiling |
| EBIT margin | 26.7% | 3yr median |
| D&A % of revenue | 40.1% | 3yr median |
| CapEx % of revenue | 1.1% | 3yr median |
| WACC | 12.6% | CAPM + debt cost |
| Risk-free rate | 4.44% | live 10Y UST via ^TNX |
| Cost of equity | 12.9% | rf + beta × ERP |
| Cost of debt | 4.6% | Effective or fallback |
| Tax rate | 15.0% | 3yr median effective |

### 5-Year FCFF Projection ($M)
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|
| Y1 | 50,460 | 13,479 | 11,457 | 20,223 | 569 | 174 | 30,937 |
| Y2 | 55,322 | 14,777 | 12,561 | 22,172 | 623 | 191 | 33,918 |
| Y3 | 59,521 | 15,899 | 13,514 | 23,854 | 671 | 205 | 36,493 |
| Y4 | 62,822 | 16,780 | 14,263 | 25,177 | 708 | 216 | 38,516 |
| Y5 | 65,020 | 17,368 | 14,763 | 26,058 | 733 | 224 | 39,864 |

### EV-to-Equity Bridge ($M)
| Component | Value |
|---|---|
| PV of FCFF | 125,925 |
| PV of Terminal Value | 275,761 |
| Terminal Value % of EV | 68.7% |
| Enterprise Value | 401,686 |
| + Cash | 12,288 |
| − Total Debt | 16,742 |
| Equity Value | 397,232 |
| ÷ Shares Outstanding | 4,211M |
| **Implied Price** | **$94.34** |

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
| DIS | 13.8x | 2.3x | 11.6x | 37.2% | +6.5% |
| WBD | 1802.3x | 2.6x | 12.9x | 45.7% | -1.0% |
| CMCSA | 6.5x | 1.4x | 5.0x | 70.1% | +5.3% |
| GOOGL | 26.5x | 11.1x | 29.1x | 60.4% | +21.8% |
| META | 17.4x | 7.5x | 14.8x | 81.9% | +33.1% |
| **Peer Median** | 18.2x | 2.8x | 13.6x | 60.4% | +6.5% |
| **NFLX** | 22.4x | 7.9x | 25.8x | 49.0% | +16.2% |
| **Premium/Discount Note** | — | — | — | — | Applied +5% peer multiple adjustment for target growth/margin versus peers. |

## Sensitivity Matrix (Implied Share Price)
| WACC ↓ \ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
| 11.6% | $85 | $88 | $92 | $96 | $100 |
| 12.1% | $81 | $84 | $87 | $90 | $94 |
| 12.6% | $77 | $80 | $82 | $85 | $89 |
| 13.1% | $74 | $76 | $78 | $81 | $84 |
| 13.6% | $70 | $72 | $75 | $77 | $80 |

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | −1% | 3.0% | $119.93 | +39.1% |
| 📊 Base | — | — | — | 2.5% | $94.34 | +9.4% |
| 🐻 Bear | −3% | −2% | +1% | 1.5% | $74.18 | -14.0% |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | $86.25 |
| Buy Zone | $92.06 – $96.66 |
| In Buy Zone? | ⏳ Not yet |
| Stop Loss | $79.35 (-8.0% from entry) |
| Position Size | Shares = (Account × 1%) / ($86.25 − $79.35) |
| Risk Per Trade | 1.0% of account |
| Target 1 (+15%) | $99.18 |
| Target 2 (+30%) | $112.12 |
| Reward/Risk | 1.88:1 |
| Earnings Proximity | ✅ Clear (>14 days or unavailable) |
| Volume Confirmation | ⚠️ 0.31x avg |

## Options Strategy
Options chain not used in this abbreviated test run; yfinance options overlay skipped.

## Verdict
**🔴 PASS**
**Confidence:** Low

The blended value range points to -4.7% versus spot, while the chart is Stage 4 with SEPA 0/8 and entry status '⏳ Not yet'. Revision trend is N/A over 30 days; the key swing factor is whether the stock can improve/hold relative strength without running into the next earnings catalyst.

## Key Risks
1. DCF output is sensitive to WACC (12.6%) and terminal growth (2.5%).
2. Business risk: competition and ad/streaming/cloud demand can compress revenue expectations quickly in this group.
3. Technical/timing risk: current entry status is ⏳ not yet with buy zone anchored to the recent 20-day high.
4. Macro risk: rate volatility and sector rotation can compress large-cap growth multiples even if fundamentals remain solid.

## Caveats
- TTM data may lag real-time; peer multiples reflect current market sentiment.
- DCF sensitivity table matters more than the point estimate.
- yfinance data is unofficial; cross-check any decision with primary SEC filings.
- Not financial advice — research and educational purposes only.