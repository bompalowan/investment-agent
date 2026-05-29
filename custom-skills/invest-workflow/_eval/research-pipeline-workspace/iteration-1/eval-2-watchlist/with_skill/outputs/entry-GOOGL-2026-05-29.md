# Entry Decision: GOOGL — Alphabet Inc.
**Date:** 2026-05-29 | **Source:** Yahoo Finance via yfinance

> Research/educational output only. Not financial advice.

## Headline
Blended fair value ≈ $511.09 vs current $383.40 → +33.3% upside/downside.
Most bullish method: Relative at $626.40. Most bearish: DCF at $395.77.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | $395.77 | 50% | WACC 11.3%, terminal g 2.5% |
| Relative | $626.40 | 50% | Median of 5 peers; Applied +15% peer multiple adjustment for target growth/margin versus peers. |
| SOTP | Skipped | — | No segment data available from yfinance |
| **Blended** | **$511.09** | **100%** | DCF + Relative only |

**vs Current Price ($383.40):** +33.3%

## DCF Build
### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | 18.4% | Consensus if available, else historical CAGR |
| Revenue growth Y5 | 3.5% | Faded toward terminal |
| Terminal growth | 2.5% | Long-run GDP ceiling |
| EBIT margin | 32.0% | 3yr median |
| D&A % of revenue | 4.4% | 3yr median |
| CapEx % of revenue | 15.0% | 3yr median |
| WACC | 11.3% | CAPM + debt cost |
| Risk-free rate | 4.44% | live 10Y UST via ^TNX |
| Cost of equity | 11.4% | rf + beta × ERP |
| Cost of debt | 5.5% | Effective or fallback |
| Tax rate | 16.4% | 3yr median effective |

### 5-Year FCFF Projection ($M)
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|
| Y1 | 477,038 | 152,808 | 127,687 | 20,867 | 71,600 | 5,967 | 70,988 |
| Y2 | 547,115 | 175,255 | 146,444 | 23,933 | 82,118 | 6,844 | 81,416 |
| Y3 | 607,079 | 194,463 | 162,495 | 26,556 | 91,118 | 7,594 | 90,339 |
| Y4 | 650,971 | 208,523 | 174,243 | 28,476 | 97,706 | 8,143 | 96,870 |
| Y5 | 673,755 | 215,821 | 180,341 | 29,472 | 101,125 | 8,428 | 100,261 |

### EV-to-Equity Bridge ($M)
| Component | Value |
|---|---|
| PV of FCFF | 317,134 |
| PV of Terminal Value | 1,956,740 |
| Terminal Value % of EV | 86.1% |
| Enterprise Value | 2,273,874 |
| + Cash | 126,840 |
| − Total Debt | 95,876 |
| Equity Value | 2,304,838 |
| ÷ Shares Outstanding | 5,824M |
| **Implied Price** | **$395.77** |

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
| META | 17.3x | 7.5x | 14.8x | 81.9% | +33.1% |
| AMZN | 27.6x | 4.1x | 19.5x | 50.6% | +16.6% |
| MSFT | 23.0x | 10.1x | 17.5x | 68.3% | +18.3% |
| AAPL | 32.3x | 10.2x | 28.8x | 47.9% | +16.6% |
| NFLX | 22.4x | 7.9x | 25.8x | 49.0% | +16.2% |
| **Peer Median** | 26.5x | 9.0x | 22.4x | 50.6% | +16.6% |
| **GOOGL** | 26.5x | 11.1x | 29.1x | 60.4% | +21.8% |
| **Premium/Discount Note** | — | — | — | — | Applied +15% peer multiple adjustment for target growth/margin versus peers. |

## Sensitivity Matrix (Implied Share Price)
| WACC ↓ \ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
| 10.3% | $184 | $192 | $201 | $211 | $223 |
| 10.8% | $174 | $181 | $189 | $197 | $208 |
| 11.3% | $165 | $171 | $178 | $186 | $194 |
| 11.8% | $157 | $162 | $168 | $175 | $183 |
| 12.3% | $149 | $154 | $160 | $166 | $172 |

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | −1% | 3.0% | $517.19 | +34.9% |
| 📊 Base | — | — | — | 2.5% | $395.77 | +3.2% |
| 🐻 Bear | −3% | −2% | +1% | 1.5% | $302.25 | -21.2% |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | $383.40 |
| Buy Zone | $402.62 – $422.75 |
| In Buy Zone? | ⏳ Not yet |
| Stop Loss | $352.73 (-8.0% from entry) |
| Position Size | Shares = (Account × 1%) / ($383.40 − $352.73) |
| Risk Per Trade | 1.0% of account |
| Target 1 (+15%) | $440.91 |
| Target 2 (+30%) | $498.42 |
| Reward/Risk | 1.88:1 |
| Earnings Proximity | ✅ Clear (>14 days or unavailable) |
| Volume Confirmation | ⚠️ 0.42x avg |

## Options Strategy
Options chain not used in this abbreviated test run; yfinance options overlay skipped.

## Verdict
**🟡 WATCH**
**Confidence:** Medium

The blended value range points to +33.3% versus spot, while the chart is Stage 2 with SEPA 8/8 and entry status '⏳ Not yet'. Revision trend is N/A over 30 days; the key swing factor is whether the stock can improve/hold relative strength without running into the next earnings catalyst.

## Key Risks
1. DCF output is sensitive to WACC (11.3%) and terminal growth (2.5%).
2. Business risk: competition and ad/streaming/cloud demand can compress revenue expectations quickly in this group.
3. Technical/timing risk: current entry status is ⏳ not yet with buy zone anchored to the recent 20-day high.
4. Macro risk: rate volatility and sector rotation can compress large-cap growth multiples even if fundamentals remain solid.

## Caveats
- TTM data may lag real-time; peer multiples reflect current market sentiment.
- DCF sensitivity table matters more than the point estimate.
- yfinance data is unofficial; cross-check any decision with primary SEC filings.
- Not financial advice — research and educational purposes only.