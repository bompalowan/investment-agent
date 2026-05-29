# Entry Decision: LRCX — Lam Research Corporation
**Date:** 2026-05-29 | **Source:** Yahoo Finance via yfinance

## Headline
Blended fair value ≈ $232.56 vs current $320.08 → -27.3% upside/downside.
Most bullish method: Relative at $301.66. Most bearish: DCF at $163.45.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | $163.45 | 50% | WACC 14.3%, terminal g 2.5% |
| Relative | $301.66 | 50% | Median of 5 peers; Applied +10% peer multiple adjustment for above-peer growth |
| SOTP | N/A | — | No segment data available in yfinance |
| **Blended** | **$232.56** | **100%** | |

**vs Current Price ($320.08):** -27.3% upside/downside

## DCF Build

### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | 31.6% | Consensus / hist CAGR |
| Revenue growth Y5 | 3.5% | Faded toward terminal |
| Terminal growth | 2.5% | Long-run GDP proxy |
| EBIT margin | 29.9% | 3yr median |
| D&A % of revenue | 2.1% | 3yr median |
| CapEx % of revenue | 2.9% | 3yr median |
| WACC | 14.3% | CAPM / debt mix |
| Risk-free rate | 4.4% | live 10Y UST (^TNX) |
| Cost of equity | 14.4% | CAPM |
| Cost of debt | 4.8% | Effective rate |
| Tax rate | 15.0% | 3yr median effective |

### 5-Year FCFF Projection ($M)
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|
| Y1 | 24,265 | 7,263 | 6,174 | 508 | 698 | 581 | 5,403 |
| Y2 | 30,232 | 9,049 | 7,692 | 633 | 870 | 724 | 6,731 |
| Y3 | 35,540 | 10,639 | 9,043 | 745 | 1,023 | 852 | 7,913 |
| Y4 | 39,283 | 11,759 | 9,995 | 823 | 1,131 | 941 | 8,746 |
| Y5 | 40,658 | 12,170 | 10,345 | 852 | 1,170 | 974 | 9,052 |

### EV-to-Equity Bridge ($M)
| Component | Value |
|---|---|
| PV of FCFF | 24,912 |
| PV of Terminal Value | 178,481 |
| Terminal Value % of EV | 87.8% |
| Enterprise Value | 203,393 |
| + Cash | 4,751 |
| − Total Debt | 3,734 |
| Equity Value | 204,410 |
| ÷ Shares Outstanding | 1,251 |
| **Implied Price** | **$163.45** |

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
| AMAT | 27.9x | 12.3x | 38.4x | 49.0% | +11.4% |
| KLAC | 39.0x | 19.3x | 43.2x | 61.4% | +11.5% |
| ASML | 34.1x | 18.2x | 48.3x | 52.6% | +13.2% |
| TER | 39.0x | 15.8x | 51.4x | 58.7% | +87.0% |
| ACLS | 32.8x | 5.3x | 41.5x | 43.6% | +3.3% |
| **Peer Median** | 34.1x | 15.8x | 43.2x | 52.6% | +11.5% |
| **LRCX** | 40.3x | 18.3x | 50.5x | 50.0% | +23.8% |

## Sensitivity Matrix (Implied Share Price)
| WACC ↓ \ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
| 13.3% | $170.23 | $171.05 | $171.94 | $172.91 | $173.99 |
| 13.8% | $166.06 | $166.80 | $167.60 | $168.48 | $169.44 |
| **14.3% (Base)** | $162.06 | $162.73 | $163.45 | $164.24 | $165.10 |
| 14.8% | $158.22 | $158.82 | $159.48 | $160.19 | $160.97 |
| 15.3% | $154.52 | $155.07 | $155.67 | $156.31 | $157.01 |

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | -1% | 3.0% | $207.73 | -35.1% |
| 📊 Base | — | — | — | 2.5% | $163.45 | -48.9% |
| 🐻 Bear | -3% | -2% | +1% | 1.5% | $127.85 | -60.1% |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | $320.08 |
| Buy Zone | $302.24 – $317.35 |
| In Buy Zone? | ❌ No (extended) |
| Stop Loss | $294.47 (-8.0% from entry) |
| Position Size | Illustrative 39 shares ($12,483 = 12.5% of $100,000 account) |
| Risk Per Trade | $1,000 (1.0%) |
| Target 1 (+15%) | $368.09 |
| Target 2 (+30%) | $416.10 |
| Reward/Risk | 1.87:1 |
| Earnings Proximity | ✅ Clear |
| Volume Confirmation | ❌ 0.22x avg |

## Options Strategy
Nearest expiry 2026-05-29; approximate ATM IV 57.2%. If using options, prefer a defined-risk protective put / bear put spread.

## Verdict
**🔴 PASS**
**Confidence:** Medium
Either fair value sits below spot or the technical/timing picture is poor enough that the stock does not clear an actionable entry threshold today.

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