# Entry Decision: GOOGL — Alphabet Inc.
**Date:** 2026-05-29 | **Source:** Yahoo Finance via yfinance

## Headline
Blended fair value ≈ $270.94 vs current $382.49 → -29.2% downside.
Most bullish method: Relative at $352.97. Most bearish: DCF at $188.90.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | $188.90 | 50% | WACC 11.2%, terminal g 2.5% |
| Relative | $352.97 | 50% | 4-peer median with 5% premium for net cash + moat |
| SOTP | N/A | — | Skipped: no segment data in yfinance |
| **Blended** | **$270.94** | **100%** | |

**vs Current Price ($382.49):** -29.2% downside

## DCF Build

### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | 18.4% | Consensus revenue estimate (+1y) |
| Revenue growth Y5 | 3.5% | Faded to near-terminal |
| Terminal growth | 2.5% | Long-run GDP |
| EBIT margin | 32.0% | 3yr median |
| D&A % of revenue | 4.3% | 3yr median |
| CapEx % of revenue | 10.8% | 3yr median |
| WACC | 11.2% | CAPM (rf=4.5%, β=1.27, ERP=5.5%) |
| Risk-free rate | 4.5% | live 10Y UST |
| Cost of equity | 11.4% | CAPM |
| Cost of debt | 0.8% | Effective rate |
| Tax rate | 16.4% | 3yr median effective |

### 5-Year FCFF Projection ($M)
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|
| Y1 | 477,038.4 | 152,808.0 | 127,687.1 | 20,633.0 | 51,576.5 | 4,868.3 | 91,875.3 |
| Y2 | 547,115.3 | 175,255.5 | 146,444.3 | 23,664.0 | 59,153.1 | 5,583.4 | 105,371.8 |
| Y3 | 607,079.2 | 194,463.5 | 162,494.6 | 26,257.6 | 65,636.3 | 6,195.4 | 116,920.5 |
| Y4 | 650,971.0 | 208,523.2 | 174,243.0 | 28,156.0 | 70,381.8 | 6,643.3 | 125,373.9 |
| Y5 | 673,755.0 | 215,821.5 | 180,341.5 | 29,141.5 | 72,845.2 | 6,875.8 | 129,762.0 |

### EV-to-Equity Bridge ($M)
| Component | Value |
|---|---|
| PV of FCFF | 411,125.5 |
| PV of Terminal Value | 1,846,529.9 |
| Terminal Value % of EV | 81.8% |
| Enterprise Value | 2,257,655.4 |
| + Cash | 126,840.0 |
| − Total Debt | 95,876.0 |
| Equity Value | 2,288,619.4 |
| ÷ Shares Outstanding | 12,115.4 (impliedSharesOutstanding (dual-class adjusted)) |
| **Implied Price** | **$188.90** |

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
| META | 17.3x | 7.5x | 14.8x | 81.9% | 33.1% |
| AMZN | 27.5x | 4.1x | 19.5x | 50.6% | 16.6% |
| MSFT | 22.9x | 10.1x | 17.5x | 68.3% | 18.3% |
| AAPL | 32.5x | 10.2x | 28.8x | 47.9% | 16.6% |
| **Peer Median** | **25.2x** | **8.8x** | **18.5x** | **59.5%** | **17.4%** |
| **GOOGL** | **26.4x** | **11.1x** | **29.1x** | **60.4%** | **21.8%** |
| **Premium/Discount** | **4.7%** | **26.0%** | **57.5%** | **1.5%** | **24.9%** |

Applied a 5% premium to peer medians in the valuation output (and the exit multiple) to reflect Alphabet's net cash balance and franchise quality, but not more than that because growth and margins are only modestly above the peer median.

## Sensitivity Matrix (Implied Share Price)
| WACC ↓ \ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
| 10.2% (W-1.0%) | $114 | $119 | $125 | $132 | $139 |
| 10.7% (W-0.5%) | $108 | $112 | $117 | $123 | $129 |
| **11.2% (Base)** | $102 | $106 | **$111** | $116 | $121 |
| 11.7% (W+0.5%) | $97 | $101 | $105 | $109 | $114 |
| 12.2% (W+1.0%) | $93 | $96 | $99 | $103 | $107 |

Per the skill reference, this grid uses the Gordon terminal-value method only; the headline DCF averages Gordon and exit-multiple terminal values, so the center cell is lower than the headline DCF.

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | −1% | 3.0% | $247.54 | -35.3% |
| 📊 Base | — | — | — | 2.5% | $188.90 | -50.6% |
| 🐻 Bear | −3% | −2% | +1% | 1.5% | $145.80 | -61.9% |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | $382.49 |
| Buy Zone | $402.62 – $422.75 |
| In Buy Zone? | ⏳ Not yet |
| Stop Loss | $374.44 (−7.0% from hypothetical pivot entry) |
| Position Size | (Account × 1.0%) ÷ ($402.62 − $374.44) — provide account size for exact shares |
| Risk Per Trade | 1.0% of account |
| Target 1 (+15%) | $463.01 |
| Target 2 (+30%) | $523.41 |
| Reward/Risk | 2.14:1 |
| Earnings Proximity | ✅ Clear (56 days away) |
| Volume Confirmation | ❌ 0.39x avg |

## Options Strategy
Nearest liquid expiry used: 2026-06-05. ATM 380C IV ≈ 28.5% and 380P IV ≈ 26.7%; yfinance does not provide IV percentile. Given valuation downside but a still-strong Stage 2 trend, existing holders could consider a protective put; aggressive bearish traders could use a defined-risk bear put spread instead of shorting outright.

## Verdict
**🔴 PASS**
**Confidence:** Medium

Alphabet screens as overvalued on both valuation methods: blended fair value is $270.94 versus $382.49, or -29.2% downside. The operating trend is still constructive (Stage 2 with EPS revisions up 23.9% for FY0 and 8.6% for FY+1), but the stock is below the approximate $402.62 pivot and today's volume was only 0.39x average, so there is no clean fresh entry.

## Key Risks
1. DCF output is highly sensitive to cost of capital and terminal assumptions; even the base case still derives 81.8% of EV from terminal value, while Alphabet's AI infrastructure spending keeps near-term FCFF heavy on CapEx.
2. The business still faces material antitrust/regulatory risk and ongoing uncertainty around how AI changes search monetization, traffic acquisition economics, and ad pricing.
3. Technically, the stock remains in a broad Stage 2 trend, but it is still below the approximate pivot and today's volume was weak, so a failed breakout or pullback toward the 50-day moving average remains possible.
4. Macro risk remains real: higher real rates or a rotation out of mega-cap growth could compress multiples further even if earnings estimates continue to rise.

## Caveats
- TTM data may lag real-time; peer multiples reflect current market sentiment
- DCF sensitivity table matters more than the point estimate
- yfinance data is unofficial; cross-check any decision with primary SEC filings
- Alphabet uses a dual-class structure; this report uses implied diluted shares to keep market cap and per-share math aligned
- Not financial advice — research and educational purposes only
