# Entry Decision: MSFT — Microsoft Corporation
**Date:** 2026-05-29 | **Source:** Yahoo Finance via yfinance

## Headline
Blended fair value ≈ $369.91 vs current $442.87 → -16.5% downside.
Most bullish method: Relative at $407.87. Most bearish: DCF at $331.94.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | $331.94 | 50% | WACC 10.1%, terminal g 2.5% |
| Relative | $407.87 | 50% | Median of 5 peers, adjusted by +15% |
| SOTP | N/A | — | No segment data in yfinance; skipped per skill |
| **Blended** | **$369.91** | **100%** | |

**vs Current Price ($442.87):** -16.5% downside

## DCF Build

### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | 16.5% | consensus revenue estimate |
| Revenue growth Y5 | 3.5% | Faded to near-terminal |
| Terminal growth | 2.5% | Long-run GDP |
| EBIT margin | 44.6% | 3yr median |
| D&A % of revenue | 6.9% | 3yr median |
| CapEx % of revenue | 12.7% | 3yr median |
| WACC | 10.1% | CAPM (rf=4.4%, β=1.09, ERP=5.5%) |
| Risk-free rate | 4.4% | live 10Y UST via ^TNX |
| Cost of equity | 10.5% | CAPM |
| Cost of debt | 1.9% | Effective rate |
| Tax rate | 18.2% | 3yr median effective |

### 5-Year FCFF Projection ($M)
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|
| Y1 | 328,321.2 | 146,576.7 | 119,853.8 | 22,709.8 | 41,549.9 | 2,219.1 | 98,794.6 |
| Y2 | 371,922.2 | 166,042.1 | 135,770.4 | 25,725.7 | 47,067.8 | 2,513.8 | 111,914.5 |
| Y3 | 409,188.8 | 182,679.5 | 149,374.6 | 28,303.4 | 51,784.0 | 2,765.7 | 123,128.3 |
| Y4 | 436,850.0 | 195,028.6 | 159,472.3 | 30,216.7 | 55,284.6 | 2,952.7 | 131,451.8 |
| Y5 | 452,139.7 | 201,854.6 | 165,053.8 | 31,274.3 | 57,219.5 | 3,056.0 | 136,052.6 |

### EV-to-Equity Bridge ($M)
| Component | Value |
|---|---|
| PV of FCFF | 447,460.7 |
| PV of Terminal Value | 2,065,568.9 |
| Terminal Value % of EV | 82.2% |
| Enterprise Value | 2,513,029.5 |
| + Cash | 78,228.0 |
| − Total Debt | 125,432.0 |
| Equity Value | 2,465,825.5 |
| ÷ Shares Outstanding | 7,428.4M |
| **Implied Price** | **$331.94** |

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
| ORCL | 27.1x | 11.1x | 26.0x | 67.1% | 21.7% |
| CRM | 12.3x | 4.3x | 14.2x | 77.6% | 13.3% |
| NOW | 24.3x | 7.8x | 37.9x | 76.6% | 22.1% |
| SAP | 18.3x | 5.4x | 17.4x | 73.7% | 6.0% |
| WDAY | 11.0x | 3.2x | 20.9x | 75.8% | 13.5% |
| **Peer Median** | **18.3x** | **5.4x** | **20.9x** | **75.8%** | **13.5%** |
| **MSFT** | **22.9x** | **10.1x** | **17.5x** | **68.3%** | **18.3%** |
| **Premium/Discount** | **24.9%** | **86.6%** | **-16.4%** | **-9.8%** | **35.6%** |

Relative valuation applies a +15% adjustment to raw peer medians because operating margin (46.3%) is >300 bps above peer median (21.8%); dominant platform scale and moat support above-median trading multiples.

## Sensitivity Matrix (Implied Share Price)
| WACC ↓ \ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
| 9.1% (W-1.0%) | $213 | $225 | $238 | $254 | $273 |
| 9.6% (W-0.5%) | $199 | $209 | $221 | $234 | $250 |
| **10.1% (Base)** | $187 | $196 | **$206** | $217 | $230 |
| 10.6% (W+0.5%) | $176 | $184 | $192 | $202 | $213 |
| 11.1% (W+1.0%) | $166 | $173 | $181 | $189 | $199 |

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | −1% | 3.0% | $421.77 | -4.8% |
| 📊 Base | — | — | — | 2.5% | $369.91 | -16.5% |
| 🐻 Bear | −3% | −2% | +1% | 1.5% | $330.67 | -25.3% |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | $442.87 |
| Buy Zone | $442.91 – $465.06 |
| In Buy Zone? | ⏳ Not yet |
| Stop Loss | $411.91 (-7.0% from entry) |
| Position Size | Formula: Shares = (Account × 1%) ÷ ($442.91 − $411.91) = (Account × 1%) ÷ $31.00; provide account size for exact sizing |
| Risk Per Trade | 1.0% of account value (e.g. $1,000 on a $100,000 account) |
| Target 1 (+15%) | $509.35 |
| Target 2 (+30%) | $575.78 |
| Reward/Risk | 2.14:1 |
| Earnings Proximity | ✅ Clear (62 days away) |
| Volume Confirmation | ❌ 0.51x avg |

## Options Strategy
Nearest expiry 2026-05-29; ATM strike ≈ $442 with implied volatility around 7.4%. Historical IV percentile is not available from yfinance. Suggested strategy: Protective put or bear put spread if hedging downside.

## Verdict
**🔴 PASS**
**Confidence:** High

Blended valuation points to $369.91 versus the 2026-05-29 price of $442.87, implying -16.5% downside. Consensus remains constructive (FY+1 revenue growth 16.5%, EPS growth 15.0%), but yfinance does not expose revision-history tables. Technically, MSFT is below the pivot-based buy zone with volume at 0.51x 20-day average, so timing is better on a confirmed breakout.

## Key Risks
1. Terminal value still drives 82.2% of DCF EV, so WACC/terminal-growth assumptions can move fair value materially.
2. Microsoft's premium multiple depends on sustained Azure and AI monetization; any cloud deceleration or heavier AI capex burden could compress margins and valuation.
3. Technical timing risk remains real because the stock is outside the pivot buy zone and current breakout volume is only 0.51x 20-day average.
4. Higher long-end Treasury yields or a rotation out of mega-cap software could pressure both the DCF discount rate and peer multiples simultaneously.

## Caveats
- TTM data may lag real-time; peer multiples reflect current market sentiment
- DCF sensitivity table matters more than the point estimate
- yfinance data is unofficial; cross-check any decision with primary SEC filings
- Not financial advice — research and educational purposes only
