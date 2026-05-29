# Hindsight Replay — Report Template

Use this exact template structure for all hindsight replay reports.

---

```markdown
# Hindsight Replay: [TICKER] — [Company Name]
**Analysis Date:** YYYY-MM-DD | **Lookback:** YYYY-MM-DD to YYYY-MM-DD
**Source:** Yahoo Finance via yfinance
**Mode:** Auto-detect / Manual ([specified date])

---

## Summary

Found [N] optimal entry points for [TICKER] in the past [X] months.
Best composite score: [date] at $X.XX (Score: XX/100).

| Rank | Date | Price | Score | SEPA | Fund | Sent | Pattern | Key Signal |
|---|---|---|---|---|---|---|---|---|
| #1 | YYYY-MM-DD | $X.XX | XX/100 | XX/30 | XX/25 | XX/25 | XX/20 | [one-line summary] |
| #2 | YYYY-MM-DD | $X.XX | XX/100 | XX/30 | XX/25 | XX/25 | XX/20 | [one-line summary] |
| #3 | YYYY-MM-DD | $X.XX | XX/100 | XX/30 | XX/25 | XX/25 | XX/20 | [one-line summary] |

---

## Entry Point #1: YYYY-MM-DD — Score: XX/100

### The Moment

[Present-tense narrative. 2-3 paragraphs setting the scene. Date, price, decline from
highs, market environment.]

> "It's [date]. [TICKER] is trading at $XX, down XX% from its [month] high of $XX.
> The [sector] is under pressure because [context]. Most investors are staying away..."

### What the Crowd Saw

[The bearish narrative. Why people are afraid.]

- [Bearish point 1 — sector/macro headwind]
- [Bearish point 2 — price action/chart damage]
- [Bearish point 3 — sentiment/news tone]
- [Bearish point 4 — specific fear narrative for this stock]

### What the Data Actually Shows

#### SEPA Scorecard (as of YYYY-MM-DD)

| # | Condition | Status | Value |
|---|---|---|---|
| 1 | Price > 150MA & 200MA | ✅/❌ | $X.XX vs $Y.YY & $Z.ZZ |
| 2 | 150MA > 200MA | ✅/❌ | $X.XX vs $Y.YY |
| 3 | 200MA rising ≥1 month | ✅/❌ | $X.XX → $Y.YY (+Z.Z%) |
| 4 | 50MA > 150MA & 200MA | ✅/❌ | $X.XX vs $Y.YY & $Z.ZZ |
| 5 | Price > 50MA | ✅/❌ | $X.XX vs $Y.YY |
| 6 | Price ≥30% above 52W low | ✅/❌ | +X.X% from $Y.YY |
| 7 | Price within 25% of 52W high | ✅/❌ | -X.X% from $Y.YY |
| 8 | RS > QQQ (12M) | ✅/❌ | +X.X% vs QQQ +Y.Y% |

**SEPA Score:** X/8 | **Stage:** X | **Pattern:** [name or "forming" or "none"]

#### Financial Snapshot (most recent filing before YYYY-MM-DD)

| Metric | Value | YoY Change |
|---|---|---|
| Revenue (Annual) | $X.XB | +/-X.X% |
| EPS (Diluted) | $X.XX | +/-X.X% |
| Gross Margin | X.X% | +/-X.Xpp |
| Operating Margin | X.X% | +/-X.Xpp |
| FCF | $X.XB | +/-X.X% |
| Debt/Equity | X.X | |

*Filing date: YYYY-MM-DD | Period ending: YYYY-MM-DD*

#### Sentiment Divergence Signals

| Signal | Value | Reading |
|---|---|---|
| Price vs 52W High | -X.X% | [Extreme Fear / High Fear / Moderate Fear / Low Fear] |
| EPS Growth (YoY) | +X.X% | [Strong Anchor / Moderate Anchor / Weak Anchor / Broken] |
| Volume Pattern (20d) | Up/Down ratio: X.Xx | [Accumulation / Neutral / Distribution] |
| VIX | X.X | [Elevated Fear / Moderate / Complacent] |
| RS vs QQQ (3M) | +/-X.X% | [Outperforming / Inline / Lagging] |

**Divergence Score:** XX/25 — [Summary: "Strong divergence: fear-driven selloff with intact fundamentals"]

### The Divergence

[2-3 paragraphs. The analytical core. Connect the price-implied fear to the
fundamental reality. Be specific about the disconnect.]

### The Setup

[Technical pattern description. What's forming, where's the pivot, buy zone,
confirmation signals.]

- **Pattern:** [VCP / Cup / Flat Base / Flag / Early basing / None clear]
- **Pivot Point:** ~$X.XX (based on [how determined])
- **Buy Zone:** $X.XX – $X.XX (pivot to +5%)
- **Stop Level:** $X.XX (-X.X% from pivot)
- **Volume Confirmation:** Watch for X.Xx+ average on breakout day

### The Framework

[3-4 paragraphs. WHY this combination works. Connect the specific to the general.
Teach the reader how to think about this type of setup.]

### Entry #1 Checklist

```
✅ Conditions present at this entry:
1. [Condition with specific threshold]
2. [Condition with specific threshold]
3. [Condition with specific threshold]
4. [Condition with specific threshold]
5. [Condition with specific threshold]
6. [Stock-specific signal]
7. [Stock-specific signal]
```

---

## Entry Point #2: YYYY-MM-DD — Score: XX/100

[Identical structure to Entry #1]

---

## Entry Point #3: YYYY-MM-DD — Score: XX/100

[Identical structure to Entry #1]

---

## Cross-Entry Pattern Analysis

### What Was Common Across All Entries

| Signal | Entry #1 | Entry #2 | Entry #3 | Consistent? |
|---|---|---|---|---|
| Price vs 52W High | -X% | -X% | -X% | ✅/❌ |
| SEPA Score | X/8 | X/8 | X/8 | ✅/❌ |
| Stage | X | X | X | ✅/❌ |
| EPS Growth | +X% | +X% | +X% | ✅/❌ |
| Revenue Growth | +X% | +X% | +X% | ✅/❌ |
| Volume Pattern | [type] | [type] | [type] | ✅/❌ |
| VIX | X.X | X.X | X.X | ✅/❌ |
| Divergence Score | XX/25 | XX/25 | XX/25 | ✅/❌ |

### Key Insight

[2-3 paragraphs synthesizing the meta-lesson. What is the "signature" of a
[TICKER] buy moment? What repeating pattern emerges?]

---

## Master Checklist for [TICKER]

Synthesized from all entry points — the unified framework for recognizing
future buy moments in [TICKER]:

```
🎯 [TICKER] Buy Signal Checklist:

FEAR SIGNALS (the setup — what creates the opportunity):
□ 1. Price is [X-Y]% below 52W high
□ 2. Sector narrative is [type of fear]
□ 3. Volume declining on pullback days (selling exhaustion)
□ 4. VIX [range] (fear present but not panic)

REALITY ANCHORS (the confirmation — what proves fear is overblown):
□ 5. TTM EPS growth ≥ [X]%
□ 6. Revenue growth still positive (≥ [X]%)
□ 7. Operating margins [stable/expanding]
□ 8. FCF positive

TECHNICAL STRUCTURE (the timing — when to act):
□ 9. SEPA score ≥ [X]/8
□ 10. Stage [X] — [description]
□ 11. [Pattern type] forming with volatility contraction
□ 12. Volume dry-up in final contraction

STOCK-SPECIFIC:
□ 13. [Industry signal, e.g., "DRAM spot prices stabilizing"]
□ 14. [Company signal, e.g., "CapEx cycle peak passing"]

MINIMUM THRESHOLD: [X] of [Y] conditions present for high-confidence entry.
```

---

## Data Limitations

- **Historical consensus estimates:** yfinance provides only current consensus
  estimates, not what analysts were projecting at each historical entry date.
  Actual reported earnings are used as a proxy.
- **Analyst price targets:** Current targets shown; historical targets at each
  entry date are not available and may have differed.
- **News and headlines:** Inferred from price action, sector context, and VIX
  levels unless web search data was available to retrieve actual headlines.
- **Insider transactions:** Historical context may be incomplete.
- [Any other gaps specific to this analysis]

---

## Disclaimer

Research and educational output only. Not financial advice. This is a hindsight
analysis using historical data reconstruction — past patterns do not guarantee
future results. The framework is designed to build analytical muscle and pattern
recognition, not to provide trading signals.

Always do your own due diligence before making investment decisions.

**Source:** Yahoo Finance via yfinance | **Analysis Date:** YYYY-MM-DD
```
