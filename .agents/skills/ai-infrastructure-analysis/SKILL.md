---
name: ai-infrastructure-analysis
description: >
  Use when the user asks about GPU stocks, AI chip companies, accelerators,
  AI compute supply chain, data center compute demand, custom ASIC threats, or
  wants analysis of NVDA, AMD, INTC, ARM, AVGO, MRVL, or similar AI infrastructure
  names. Trigger on requests like "analyze NVDA vs AMD", "GPU demand outlook",
  "AI accelerator market", "custom ASIC threat", "AI training vs inference chips",
  "data center semis", "AI compute supply chain", "which GPU stock is best",
  or "deep dive AI infrastructure sector".
---

# AI Infrastructure Analysis

Analyze the AI Infrastructure (GPU/Accelerators) sub-sector as the core compute layer of the AI supply chain. Focus on demand durability, supply-chain leverage, software moats, and whether data center growth is strong enough to justify premium multiples.

**Disclaimer:** Research/educational output only. Not financial advice. Always state the data date and source for each key figure.

---

## Step 1: Ensure yfinance Is Available

```bash
python3 -c "import yfinance; print('yfinance ' + yfinance.__version__)" 2>/dev/null || echo "YFINANCE_NOT_INSTALLED"
```

If `YFINANCE_NOT_INSTALLED`:

```python
import subprocess, sys
subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "yfinance"])
```

Use `yf.download()` for bulk price history and `yf.Ticker()` for company-level data.

---

## Step 2: Build the Sub-Sector Universe and Classify It

Start with the core universe:
- **NVDA** — training GPU leader, inference leader, CUDA software moat
- **AMD** — challenger in training/inference GPU, CPU exposure via EPYC
- **INTC** — CPU incumbent, Gaudi/custom accelerator relevance still developing

Add emerging or adjacent names when relevant:
- **ARM** — CPU/IP layer upstream to AI compute
- **AVGO, MRVL** — custom ASIC and data center silicon exposure
- **MU** — HBM memory bottleneck exposure
- **SMCI** — system-level server exposure
- **QCOM, AMBA, ADI** — edge inference or enabling silicon if user broadens scope

Use the screener to discover NASDAQ semiconductor candidates, then filter manually for AI compute relevance.

```python
from yfinance.screener.screener import screen
import yfinance as yf

queries = [
    yf.EquityQuery("is-in", ["exchange", ["NMS", "NGM", "NCM"]]),
    yf.EquityQuery("eq", ["sector", "Technology"]),
]

resp = screen(yf.EquityQuery("and", queries), size=100)
candidates = [q.get("symbol") for q in resp.get("quotes", [])]
core = ["NVDA", "AMD", "INTC"]
watch = [t for t in candidates if t in {"ARM", "AVGO", "MRVL", "MU", "SMCI", "QCOM", "AMBA"}]
universe = core + [t for t in watch if t not in core]
```

For each company, classify:
- **Primary role:** training GPU / inference GPU / CPU / custom ASIC / memory / system OEM / IP
- **Business mix:** data center %, gaming %, client CPU %, automotive %, embedded %, other
- **AI relevance:** core beneficiary / enabling beneficiary / indirect beneficiary

Use `Ticker.info` and `longBusinessSummary` to anchor the classification, but override vague labels with known industry structure.

```python
import yfinance as yf

profiles = {}
for ticker in universe:
    info = yf.Ticker(ticker).info
    profiles[ticker] = {
        "name": info.get("longName") or info.get("shortName"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "summary": info.get("longBusinessSummary", ""),
        "market_cap": info.get("marketCap"),
        "forward_pe": info.get("forwardPE"),
    }
```

**Why this matters:** classification prevents false comparisons. A GPU vendor, a CPU supplier, and a custom ASIC designer can all benefit from AI, but their margin structure, competitive moat, and cycle risk differ materially.

---

## Step 3: Analyze Supply-Chain Position

Map each company inside the AI compute stack.

### Upstream dependencies
Track whether the thesis depends on:
- **TSMC** or other foundry concentration
- **HBM supply** from Micron / SK Hynix / Samsung
- **ARM IP** or other design dependencies
- advanced packaging / CoWoS bottlenecks
- networking/interconnect dependencies

### Downstream customers
Map exposure to:
- **Hyperscalers:** MSFT, GOOG, AMZN, META, ORCL
- **Neo-cloud / GPU cloud:** CoreWeave and similar buyers if discussed
- **Enterprise AI** deployments
- sovereign/government AI clusters

### Risk checks
- Identify customer concentration risk
- Identify whether demand is broad-based or dominated by a few hyperscalers
- Track the standing **custom ASIC threat**: Google TPU, Amazon Trainium/Inferentia, Microsoft Maia, Meta MTIA

Build a simple map like this:

| Ticker | Upstream dependency | Downstream customer base | Main supply-chain risk | Main demand driver |
|---|---|---|---|---|
| NVDA | TSMC + HBM + packaging | Hyperscalers + enterprise + sovereign AI | supply bottlenecks, ASIC substitution | training + inference GPU demand |

**Why this matters:** AI infrastructure winners capture value only if they hold their position between scarce upstream inputs and powerful downstream buyers. A great product can still see multiple compression if customers internalize the silicon.

---

## Step 4: Measure Sector-Specific KPIs

Treat **data center revenue growth** as the anchor metric. Do not bury it behind total company growth.

### 4.1 Data center revenue growth (QoQ and YoY)
- Pull segment figures from company filings or earnings releases when available.
- If yfinance does not expose segment revenue directly, state that clearly and supplement from company-reported figures.
- Always compare QoQ and YoY because AI ramps can look strong on one basis and weak on the other.

**Why it matters:** this is the cleanest read on AI compute demand, product fit, and share gains.

### 4.2 Gross margin trend
- Use `grossMargins` from `info` and statement-derived gross margin trend.
- Flag if AI mix is expanding margins toward elite levels.

**Why it matters:** AI accelerators command premium pricing; sustained 70%+ gross margins usually signal real pricing power and software lock-in, not just temporary shortage.

### 4.3 R&D intensity (% of revenue)

```python
import yfinance as yf

def rd_intensity(ticker):
    t = yf.Ticker(ticker)
    income = t.income_stmt
    try:
        rd = income.loc["Research And Development"].iloc[0]
        rev = income.loc["Total Revenue"].iloc[0]
        return float(rd / rev)
    except Exception:
        return None
```

**Why it matters:** AI silicon leadership decays quickly if the company underinvests in architecture, networking, software, and developer tooling.

### 4.4 Market share estimates
- Use reported commentary and industry context.
- Default framing:
  - training GPU: NVDA still dominant
  - inference: more competitive
  - CPU attach and custom ASIC: highly contested

**Why it matters:** revenue growth without share context can hide a temporary demand spike.

### 4.5 ASP trend
- Infer from revenue growth vs unit commentary, mix shift, and margin expansion.

**Why it matters:** rising ASPs signal pricing power and product scarcity; falling ASPs can mean competition or mix deterioration.

### 4.6 Backlog and demand signals
- Note lead times, allocation, capacity constraints, and management commentary.

**Why it matters:** in mid-cycle AI demand, shortage conditions can support near-term estimates even when valuations look stretched.

Present a KPI table:

| Ticker | Data center growth YoY | Data center growth QoQ | Gross margin | R&D % rev | Share view | ASP trend | Backlog signal |
|---|---|---|---|---|---|---|---|

---

## Step 5: Evaluate Competitive Dynamics

Compare NVDA, AMD, and INTC directly on:
- **Performance per watt**
- **Software ecosystem**: CUDA vs ROCm vs oneAPI
- **Customer adoption** and production deployments
- **Pricing / total cost of ownership**
- **Roadmap credibility** and release cadence

Also assess:
- Which workloads are staying on GPUs
- Which workloads are migrating to ASICs
- Whether inference becomes structurally less favorable to GPU incumbents
- Whether emerging competitors such as Cerebras, Groq, and Tenstorrent are real threats or still niche

Use a head-to-head grid:

| Factor | NVDA | AMD | INTC | What matters |
|---|---|---|---|---|
| Training performance | | | | raw capability drives flagship cluster wins |
| Software moat | | | | switching costs often matter more than silicon specs |
| Customer adoption | | | | production usage matters more than benchmark claims |
| Pricing | | | | lower price only matters if software and support are good enough |

**Software moat analysis is mandatory.** Explain CUDA stickiness explicitly.

**Why this matters:** AI compute is not a pure hardware market. Ecosystem friction can preserve share even when hardware gaps narrow.

---

## Step 6: Build a Demand Model

Break demand into four buckets:

1. **AI training**
   - Larger models, multimodal workloads, higher parameter counts
   - Cluster refresh cycles and networking intensity
2. **AI inference**
   - Enterprise deployment at scale
   - Cost pressure per token/query
   - Edge vs cloud split
3. **Sovereign AI**
   - Government and national-cloud buildouts
4. **Non-AI stabilizers**
   - Gaming
   - client CPU
   - automotive
   - embedded / edge

For each stock, separate:
- what drives upside
- what keeps revenue resilient if AI spending moderates
- what makes estimates fragile

**Why this matters:** the best stock is not always the highest AI purity name. Sometimes diversified revenue lowers downside risk without killing upside.

---

## Step 7: Run the Financial Deep Dive with yfinance

Use yfinance for comparable financials.

```python
import yfinance as yf
import pandas as pd

TICKERS = ["NVDA", "AMD", "INTC"]
price_data = yf.download(TICKERS + ["QQQ"], period="1y", auto_adjust=True, progress=False)

rows = []
for ticker in TICKERS:
    t = yf.Ticker(ticker)
    info = t.info
    income = t.income_stmt
    cashflow = t.cashflow
    balance = t.balance_sheet
    est = t.earnings_estimate

    try:
        rev = float(income.loc["Total Revenue"].iloc[0])
        gp = float(income.loc["Gross Profit"].iloc[0])
        op = float(income.loc["Operating Income"].iloc[0])
        ni = float(income.loc["Net Income"].iloc[0])
        ocf = float(cashflow.loc["Operating Cash Flow"].iloc[0])
        capex = float(cashflow.loc["Capital Expenditure"].iloc[0])
        fcf = ocf + capex
    except Exception:
        rev = gp = op = ni = ocf = capex = fcf = None

    rows.append({
        "ticker": ticker,
        "price": info.get("currentPrice") or info.get("regularMarketPrice"),
        "market_cap": info.get("marketCap"),
        "forward_pe": info.get("forwardPE"),
        "ev_to_ebitda": info.get("enterpriseToEbitda"),
        "gross_margin": (gp / rev) if rev and gp is not None else info.get("grossMargins"),
        "operating_margin": (op / rev) if rev and op is not None else None,
        "net_margin": (ni / rev) if rev and ni is not None else None,
        "fcf": fcf,
        "cash": info.get("totalCash"),
        "debt": info.get("totalDebt"),
        "current_ratio": info.get("currentRatio"),
        "beta": info.get("beta"),
        "eps_revisions": None if est is None else str(est.head(3).to_dict()),
    })

peer_df = pd.DataFrame(rows)
```

Cover:
- revenue breakdown by segment where available
- gross / operating / net margin comparison
- FCF generation and whether capital allocation supports the thesis
- balance sheet strength and net cash vs leverage
- forward EPS estimate revision direction

**Why this matters:** AI stories can look identical at the narrative layer but diverge sharply in cash generation, margin quality, and balance-sheet resilience.

---

## Step 8: Score the Technical Setup (SEPA)

Run the standard SEPA checklist for each ticker.

```python
import yfinance as yf

def sepa_snapshot(ticker):
    hist = yf.Ticker(ticker).history(period="1y")
    close = hist["Close"]
    volume = hist["Volume"]
    ma50 = close.rolling(50).mean()
    ma150 = close.rolling(150).mean()
    ma200 = close.rolling(200).mean()
    return {
        "price": float(close.iloc[-1]),
        "ma50": float(ma50.iloc[-1]),
        "ma150": float(ma150.iloc[-1]),
        "ma200": float(ma200.iloc[-1]),
        "avg_vol_50": float(volume.rolling(50).mean().iloc[-1]),
        "high_52w": float(close.max()),
        "low_52w": float(close.min()),
    }
```

Report:
- SEPA score out of 8
- stage analysis
- relative strength vs QQQ
- whether volume confirms institutional demand

**Why this matters:** even the best AI infrastructure names can become poor entries when extended far above a valid base.

---

## Step 9: Apply the Valuation Framework

Use valuation methods that fit high-growth semis:
- **Forward P/E** and **PEG** for mature profitable names
- **EV/Revenue** when growth is high and earnings are distorted by cycle or investment phase
- **DCF sensitivity** with revenue growth as the key swing factor
- compare current multiple vs the stock's historical range and peer set

Minimum valuation outputs:
- current price vs forward P/E
- peer median forward P/E
- PEG ratio using next-year EPS growth
- bull / base / bear valuation range
- explicit note on whether premium is justified by data center growth durability

**Why this matters:** multiple compression is the main risk when AI enthusiasm outruns the duration of growth.

---

## Step 10: Rank Stocks and State the Verdict

Rank the sub-sector by combining:
- data center growth quality
- software moat / competitive position
- valuation sanity
- estimate revision trend
- SEPA readiness
- custom ASIC risk exposure

For the top 1-2 ideas, state:
- **Bull case**
- **Bear case**
- **Key catalyst**
- **Entry zone**
- **Stop / risk parameter**
- **Verdict:** 🟢 BUY / 🟡 WATCH / 🔴 PASS / ⚪ NEUTRAL

Use clear logic:
- **🟢 BUY** when demand is durable, moat is strong, revisions are positive, and chart is actionable
- **🟡 WATCH** when fundamentals are strong but valuation or entry is stretched
- **🔴 PASS** when ASIC risk, weak execution, or poor setup overwhelms the upside
- **⚪ NEUTRAL** when signals conflict

**Custom ASIC threat is a standing risk factor for every name. Do not omit it.**

---

## Step 11: Generate the Report

Save output to:
- `reports/ai-infra-[TICKER]-YYYY-MM-DD.md` for single-stock analysis
- `reports/ai-infra-sector-YYYY-MM-DD.md` for sub-sector overview

Use this structure:

```markdown
# AI Infrastructure Analysis: [Ticker or Sector]
**Date:** YYYY-MM-DD
**Data Date:** YYYY-MM-DD
**Sources:** Yahoo Finance via yfinance + company-reported segment data where noted
**Verdict:** 🟢 / 🟡 / 🔴 / ⚪

## Executive Summary
- 2-4 bullets on the main conclusion

## Sub-Sector Context
- AI cycle phase
- supply vs demand
- custom ASIC threat

## Universe and Classification
| Ticker | Role | AI exposure | Data center mix | Notes |

## Supply-Chain Position
| Ticker | Upstream | Downstream | Concentration risk | ASIC risk |

## KPI Dashboard
| Ticker | DC rev YoY | GM | R&D % rev | Share view | ASP trend | Backlog |

## Competitive Dynamics
- CUDA / ROCm / oneAPI
- performance / watt
- pricing and adoption

## Financial Deep Dive
| Ticker | Revenue | Gross Margin | Operating Margin | FCF | Net Cash/(Debt) | Fwd P/E |

## Technical Setup
| Ticker | SEPA score | Stage | RS vs QQQ | Volume confirmation |

## Valuation
- bull / base / bear range
- peer comparison
- historical multiple context

## Top Picks
### [Ticker]
- Bull case:
- Bear case:
- Catalyst:
- Entry zone:
- Risk parameters:
- Verdict:

## Risks
- demand normalization
- custom ASIC substitution
- foundry / HBM bottlenecks
- customer concentration
- export controls / geopolitics
```

---

## Error Handling

- If yfinance lacks segment data, state that plainly and supplement only with clearly labeled company-reported figures.
- If the screener misses a known AI compute name, add it manually and note why.
- If a company has less than 3 years of clean financial history, lower confidence.
- If valuation inputs are unstable, widen the bull/base/bear range instead of forcing precision.
- If optional web research is unavailable, still complete the report using yfinance plus explicit qualitative mapping.

---

## Final Reminders

- Keep the analysis supply-chain aware.
- Lead with **data center revenue growth**.
- Explain **why** each KPI matters.
- Compare GPUs, CPUs, and ASICs only after classifying their roles correctly.
- Treat the custom ASIC shift as a recurring structural risk, not a footnote.
