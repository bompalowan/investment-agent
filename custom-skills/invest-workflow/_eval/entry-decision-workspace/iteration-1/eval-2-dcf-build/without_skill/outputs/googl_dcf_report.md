# GOOGL DCF Valuation
**Date:** 2026-05-29  
**Price date:** 2026-05-29  
**Source:** Yahoo Finance via yfinance

## Headline
Base DCF (50/50 Gordon + exit terminal value) implies **$174.04** per share versus current **$382.64** (**-54.5%**).
Adjusted peer-relative value implies **$365.07** per share. A 50/50 blend of DCF and relative valuation implies **$269.56**, so **GOOGL looks overvalued** on this base case.

## Key Conclusion
- **DCF verdict:** Overvalued on the base case.
- **Confidence:** High
- **Why not higher confidence?** Relative comps are much less bearish than the DCF because the market is still paying up for Alphabet's growth, margin quality, and AI optionality.

## Valuation Summary
| Method | Implied Price | Notes |
|---|---:|---|
| DCF (Gordon-only terminal) | $87.47 | Most conservative terminal method |
| DCF (Exit multiple only) | $260.62 | Uses peer median EV/EBITDA of 19.50x |
| **DCF (50/50 terminal blend)** | **$174.04** | Base DCF used for verdict |
| Relative valuation (adjusted) | $365.07 | Includes 10% premium for stronger growth/margins |
| **50/50 DCF + Relative blend** | **$269.56** | Final triangulated fair value |

## DCF Assumptions
| Parameter | Value | Source |
|---|---:|---|
| Revenue Y1 growth | 18.4% | Yahoo Finance consensus revenue estimate (+1y) |
| Revenue growth path (Y1→Y5) | 18.4%, 14.7%, 11.0%, 7.2%, 3.5% | Faded to 3.5% pre-terminal |
| Terminal growth | 2.5% | Long-run GDP style anchor |
| EBIT margin | 32.0% | 3-year median operating margin |
| D&A / revenue | 4.4% | 3-year median |
| CapEx / revenue | 15.0% | 3-year median; reflects AI infra build |
| ΔNWC / revenue | 1.3% | 3-year median |
| Tax rate | 16.4% | 3-year median effective tax rate |
| Risk-free rate | 4.4% | Live 10Y U.S. Treasury (^TNX) |
| Beta | 1.27 | Yahoo Finance |
| ERP | 5.5% | Default assumption |
| Cost of equity | 11.4% | CAPM |
| Cost of debt | 1.2% | Interest expense / total debt |
| WACC | 11.3% | Market-value capital structure |

## 5-Year FCFF Projection ($B)
| Year | Growth | Revenue | EBIT | NOPAT | D&A ($B) | CapEx | ΔNWC ($B) | FCFF |
|---|---|---|---|---|---|---|---|---|
| Y1 | 18.4% | 477.0 | 152.8 | 127.7 | 20.9 | 71.6 | 6.0 | 71.0 |
| Y2 | 14.7% | 547.1 | 175.3 | 146.4 | 23.9 | 82.1 | 6.8 | 81.4 |
| Y3 | 11.0% | 607.1 | 194.5 | 162.5 | 26.6 | 91.1 | 7.6 | 90.3 |
| Y4 | 7.2% | 651.0 | 208.5 | 174.2 | 28.5 | 97.7 | 8.1 | 96.9 |
| Y5 | 3.5% | 673.8 | 215.8 | 180.3 | 29.5 | 101.1 | 8.4 | 100.3 |

## EV to Equity Bridge ($B)
| Component | Value |
|---|---:|
| PV of explicit FCFF | 317.0 |
| Terminal value (Gordon) | 1,169.6 |
| Terminal value (Exit) | 4,784.2 |
| Terminal value (50/50 blend) | 2,976.9 |
| PV of terminal value | 1,744.0 |
| Terminal value % of EV | 84.6% |
| Enterprise value | 2,061.0 |
| Cash & short-term investments | 126.8 |
| Total debt | 59.3 |
| Equity value | 2,128.6 |
| Shares used (diluted) | 12.23B |
| **Implied price** | **$174.04** |

## Relative Valuation
Adjustment applied to peer medians: **10%** (growth, margin).

| Ticker | Forward PE | EV/Revenue | EV/EBITDA | Gross Margin | Revenue Growth |
|---|---|---|---|---|---|
| META | 17.30 | 7.53 | 14.80 | 81.9% | 33.1% |
| AMZN | 27.47 | 4.09 | 19.50 | 50.6% | 16.6% |
| MSFT | 22.90 | 10.11 | 17.45 | 68.3% | 18.3% |
| AAPL | 32.50 | 10.20 | 28.79 | 47.9% | 16.6% |
| NFLX | 22.33 | 7.85 | 25.77 | 49.0% | 16.2% |
| Median | 22.90 | 7.85 | 19.50 | 50.6% | 16.6% |
| GOOGL | 26.40 | 11.11 | 29.11 | 60.4% | 21.8% |

### Relative Valuation Output
| Method | Implied Price | Adjusted Implied Price |
|---|---|---|
| Forward P/E | $331.88 | $365.07 |
| EV/Revenue | $276.85 | $304.53 |
| EV/EBITDA | $354.48 | $389.93 |

## Sensitivity Matrix (Gordon-only implied share price)
| WACC \ g | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---:|---:|---:|---:|---:|
| 10.29% | $90.19 | $93.99 | $98.29 | $103.17 | $108.77 |
| 10.79% | $85.48 | $88.81 | $92.55 | $96.77 | $101.56 |
| 11.29% | $81.25 | $84.19 | $87.47 | $91.14 | $95.28 |
| 11.79% | $77.44 | $80.05 | $82.94 | $86.15 | $89.76 |
| 12.29% | $73.98 | $76.31 | $78.87 | $81.71 | $84.87 |

## Scenarios
| Scenario | Implied Price | Upside_vs_Price |
|---|---|---|
| Bull | $227.26 | -40.6% |
| Base | $174.04 | -54.5% |
| Bear | $133.23 | -65.2% |

## Why the model says overvalued
1. **CapEx intensity is the main drag.** Using the 3-year median, CapEx runs at **15.0%** of revenue, far above D&A at **4.4%**, which compresses FCFF.
2. **Alphabet's WACC is still equity-heavy.** With modest leverage, the **11.3%** WACC is driven mostly by the **11.4%** cost of equity.
3. **The current price needs a richer terminal story.** The market is closer to the exit-multiple view than the Gordon-growth view.

## Key Risks to This Call
1. AI monetization could lift revenue and margins faster than this fade path assumes.
2. CapEx intensity may normalize sooner, which would raise FCFF materially.
3. A lower justified WACC (or lower beta) would move fair value up sharply.
4. Dual-class share count quirks in Yahoo data make per-share valuation trickier than for a single-class stock.

## Caveats
- GOOGL uses a dual-class share structure; yfinance sharesOutstanding looked inconsistent with market cap, so per-share value uses diluted shares (~12.23B) from statements / market-cap implied shares instead.
- DCF is highly sensitive to 2025-2026 AI infrastructure capex, which materially depresses near-term FCFF.
- Terminal value is 85% of EV in the base case, so the model is still long-duration and assumption-sensitive.
- Pure Gordon and exit-multiple terminal methods diverge sharply, which lowers conviction in the point estimate.
