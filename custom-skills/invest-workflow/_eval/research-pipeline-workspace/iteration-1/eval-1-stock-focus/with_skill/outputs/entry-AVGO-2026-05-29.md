# Entry Decision: AVGO — Broadcom Inc.
**Date:** 2026-05-29 | **Data Date:** 2026-05-29 | **Source:** Yahoo Finance via yfinance

## Headline
Blended fair value ≈ $308.06 vs current $441.69 → -30.3% upside/downside.
Most bullish method: **DCF** at $358.01. Most bearish: **Relative** at $258.12.

## Valuation Summary
| Method | Implied Price | Weight | Key Assumption |
|---|---|---|---|
| DCF | $358.01 | 50% | WACC 12.1%, terminal g 2.5% |
| Relative | $258.12 | 50% | Median of 6 semiconductor peers |
| SOTP | Skipped | — | yfinance lacks segment detail for AVGO |
| **Blended** | **$308.06** | **100%** | DCF + Relative only |

**vs Current Price ($441.69):** -30.3%

## DCF Build

### Assumptions
| Parameter | Value | Source |
|---|---|---|
| Revenue growth Y1 | 55.2% | Yahoo Finance revenue_estimate (+1y growth) |
| Revenue growth Y5 | 3.5% | Faded toward near-terminal |
| Terminal growth | 2.5% | Long-run GDP proxy |
| EBIT margin | 40.8% | 3-year median |
| D&A % of revenue | 13.7% | 3-year median |
| CapEx % of revenue | 1.1% | 3-year median |
| ΔNWC assumption | 2% of incremental revenue (normalized; historical working-capital cash flow is distorted by large M&A integration swings) | Normalized assumption |
| WACC | 12.1% | CAPM (yfinance beta, ERP 5.5%) |
| Risk-free rate | 4.4% | live 10Y UST via yfinance (^TNX) |
| Cost of equity | 12.4% | CAPM |
| Cost of debt | 4.9% | Interest expense / total debt |
| Tax rate | 15.0% | 3-year median effective, floored/capped per skill |

### 5-Year FCFF Projection ($M)
| Year | Revenue | EBIT | NOPAT | D&A | CapEx | ΔNWC | FCFF |
|---|---|---|---|---|---|---|---|
| Y1 | $99,172M | $40,476M | $34,405M | $13,621M | $1,054M | $706M | $46,267M |
| Y2 | $141,119M | $57,597M | $48,957M | $19,383M | $1,499M | $839M | $66,002M |
| Y3 | $182,559M | $74,510M | $63,333M | $25,075M | $1,940M | $829M | $85,640M |
| Y4 | $212,558M | $86,754M | $73,741M | $29,195M | $2,259M | $600M | $100,077M |
| Y5 | $219,997M | $89,790M | $76,322M | $30,217M | $2,338M | $149M | $104,052M |

### EV-to-Equity Bridge ($M)
| Component | Value |
|---|---|
| PV of FCFF | $276,703M |
| PV of Terminal Value | $1,470,224M |
| Terminal Value % of EV | 84.2% |
| Enterprise Value | $1,746,927M |
| + Cash | $14,174M |
| − Total Debt | $66,057M |
| Equity Value | $1,695,044M |
| ÷ Shares Outstanding | 4.735B |
| **Implied Price** | **$358.01** |

> Terminal value is about 84.2% of enterprise value, which is above the ideal 60-80% band and makes the DCF especially sensitive to WACC and terminal growth.

## Peer Comparison
| Peer | Fwd P/E | EV/Rev | EV/EBITDA | Gross Margin | Rev Growth |
|---|---|---|---|---|---|
| NVDA | 17.1 | 20.3 | 31.1 | 74.1% | +85.2% |
| AMD | 39.6 | 22.3 | 112.6 | 53.1% | +37.8% |
| QCOM | 23.4 | 5.9 | 20.1 | 54.8% | -3.5% |
| MRVL | 36.7 | 20.9 | 67.0 | 51.5% | +27.6% |
| ADI | 27.7 | 16.4 | 34.0 | 64.5% | +37.2% |
| TXN | 32.8 | 16.1 | 34.2 | 57.3% | +18.6% |
| **Peer Median** | 30.3 | 18.4 | 34.1 | 56.1% | +32.4% |
| **AVGO** | 24.0 | 30.3 | 55.7 | 76.7% | +29.5% |
| **Premium/Discount** | -20.7% | +65.2% | +63.1% | +36.9% | -9.0% |

> No premium/discount adjustment was applied to peer medians. AVGO's superior margin profile is offset by the fact that yfinance-only comp work cannot cleanly separate its software mix, so the relative valuation should be treated as conservative.

## Sensitivity Matrix (Implied Share Price)
| WACC ↓ \ g → | 1.5% | 2.0% | 2.5% | 3.0% | 3.5% |
|---|---|---|---|---|---|
| 11.1% | $373 | $377 | $382 | $387 | $393 |
| 11.6% | $362 | $366 | $370 | $374 | $379 |
| 12.1% | $351 | $354 | $358 | $362 | $366 |
| 12.6% | $341 | $344 | $347 | $351 | $355 |
| 13.1% | $331 | $334 | $337 | $340 | $344 |

## Scenarios
| Scenario | Rev Growth Δ | Margin Δ | WACC Δ | Terminal g | Implied Price | vs Current |
|---|---|---|---|---|---|---|
| 🐂 Bull | +3% | +2% | −1% | 3.0% | $449.47 | +1.8% |
| 📊 Base | — | — | — | 2.5% | $358.01 | -18.9% |
| 🐻 Bear | −3% | −2% | +1% | 1.5% | $284.31 | -35.6% |

## Entry Plan
| Parameter | Value |
|---|---|
| Current Price | $441.69 |
| Buy Zone | $439.79 – $461.78 |
| In Buy Zone? | ⏳ Wait until after earnings |
| Stop Loss | $406.96 (-7.9%) |
| Position Size | Shares = (Account Value × Risk %) ÷ ($441.69 − $406.96) (account size not provided) |
| Risk Per Trade | Use 0.5%-1.0% of account capital per trade |
| Target 1 (+15%) | $507.94 |
| Target 2 (+30%) | $574.20 |
| Reward/Risk | 1.91:1 to Target 1 |
| Earnings Proximity | ⚠️ 6 days away |
| Volume Confirmation | ❌ 0.60x 20-day average (latest session may be partial) |

### What Would Improve the Setup
- A clean post-earnings close above $439.79 with **≥1.5x** the 20-day average volume.
- Or a constructive reset toward the 50DMA ($385.57) that builds a fresh base without violating the 150DMA/200DMA staircase.
- Clearer estimate breadth improvement (more upward than downward revisions over 30 days).

## Options Strategy
Nearest listed expiry 2026-05-29; ATM call strike 442 has implied volatility around 15.8%. Given rich valuation and the earnings event, holders may prefer a covered call/collar approach over fresh premium-buying.

## Verdict
**🔴 PASS**
**Confidence:** Medium-High

Our yfinance-only valuation work lands below the current tape: DCF implies about $358.01 and relative comps about $258.12, for a blended fair value near $308.06 versus $441.69 today. Technically AVGO still looks strong, but the setup fails the SEPA timing rules for a fresh trade because breakout volume is only 0.60x the 20-day average and earnings are only 6 days away. That combination supports PASS for new entries now; reassess after the print, especially if price can hold above the $439.79 pivot on >=1.5x volume.

## Key Risks
1. **Valuation-model sensitivity:** WACC and terminal value assumptions drive a large share of DCF value; a higher discount rate or slower AI/custom-ASIC growth compresses fair value quickly.
2. **Business execution:** AVGO still has to integrate VMware cleanly while scaling AI networking/custom silicon; any stumble could pressure the premium multiple.
3. **Technical/timing risk:** The stock is near a pivot, but confirmed breakout volume is missing and earnings are imminent.
4. **Macro/external risk:** Semiconductors remain exposed to capex cycles, customer concentration, and any rates-driven compression in long-duration growth multiples.

## Caveats
- Skipped: Broadcom is multi-segment, but yfinance does not provide segment EBIT/revenue splits needed for a defensible SOTP.
- TTM data may lag real-time and yfinance is unofficial; cross-check with SEC filings before acting.
- DCF sensitivity matters more than the point estimate.
- Research and educational purposes only; not financial advice.
