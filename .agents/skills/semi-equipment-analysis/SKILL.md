---
name: semi-equipment-analysis
description: Use when analyzing semiconductor equipment stocks, WFE (wafer fab equipment), LRCX, AMAT, KLAC, ASML, NVMI, ONTO, CAMT, UCTT, ACLS, lithography, EUV, etch, deposition, metrology, inspection, chip manufacturing equipment, fab capex, foundry spending, memory capex, semi capital equipment cycle, or picks-and-shovels semiconductor themes. Triggers: "semiconductor equipment", "semi equipment", "WFE", "wafer fab equipment", "ASML analysis", "LRCX analysis", "AMAT analysis", "KLAC analysis", "lithography", "EUV", "etch/deposition", "fab capex", "foundry spending", "semi cap equipment", "picks and shovels semiconductor"
---

# Semiconductor Equipment Analysis

Analyze Semiconductor Equipment as the **picks & shovels** layer of the AI and semiconductor supply chain. Start with **process-step ownership, book-to-bill, backlog, and customer capex** before forcing valuation conclusions, because this group is driven by the **equipment cycle**, not just headline chip demand.

**Anchor context from the thematic report**
- Universe: **17 stocks**
- Key tickers: **LRCX, AMAT, KLAC, ASML, NVMI, ONTO, CAMT, UCTT, ACLS**
- Average revenue growth: **+4.1%**
- Median forward P/E: **37.8x**
- SEPA pass rate: **12/17**
- Supply-chain role: **lithography, etch, deposition, inspection, metrology equipment**
- AI cycle phase: **Steady** capex cycle
- Critical risk: **order cancellations or delays if semiconductor capex spending slows**

**Research standard:** Educational only, not financial advice. State the **data date** and **source** for every important number. Do not guess missing data.

## Core Rule

**Book-to-bill is the leading indicator.** In semiconductor equipment, a stock can look optically expensive on trailing earnings right before the cycle accelerates, and optically cheap right when orders are peaking. Always decide **where the WFE cycle sits** before judging valuation.

## Quick Reference

| What matters most | Why it matters |
|---|---|
| **Book-to-bill** | Orders lead revenue; >1.0 usually means backlog is still building |
| **Backlog trend** | Multi-quarter visibility and early warning on demand softening |
| **Foundry + memory capex** | Customer spend drives tool demand 12-18 months ahead of revenue |
| **China revenue %** | Export controls can hit revenue and mix overnight |
| **Services / installed base** | Stabilizes margins and cash flow through the cycle |
| **Process-step market share** | Tells you where pricing power and moat are strongest |
| **Advanced-node exposure** | 3nm/2nm/EUV/GAA intensity changes tool demand per wafer |
| **Customer concentration** | TSMC, Samsung, Intel, and memory customers can dominate demand |

---

## Step 1: Ensure yfinance Is Available

Use yfinance first because this skill must work with the core stack alone.

```bash
python3 -c "import yfinance; print('yfinance ' + yfinance.__version__ + ' installed')" 2>/dev/null || echo "YFINANCE_NOT_INSTALLED"
```

If `YFINANCE_NOT_INSTALLED`:

```python
import subprocess, sys
subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "yfinance"])
```

Use these imports throughout:

```python
import yfinance as yf
import pandas as pd
import numpy as np
from yfinance.screener.screener import screen
```

Use these core access patterns repeatedly:

```python
query = yf.EquityQuery("and", [
    yf.EquityQuery("eq", ["exchange", "NMS"]),
    yf.EquityQuery("eq", ["sector", "Technology"]),
])

quotes = screen(query, offset=0, size=250).get("quotes", [])
prices = yf.download(["ASML", "LRCX", "AMAT", "KLAC"], period="1y", auto_adjust=True, progress=False)
info = yf.Ticker("ASML").info
```

If `screen` is unavailable in the installed yfinance version, fall back to `yf.screen(query, offset=0, size=250)` and note the fallback.

---

## Step 2: Build the Equipment Universe & Process Specialization Map

Start with the required anchor universe, then expand carefully. **Process-step ownership is the first job**, because each company controls a different choke point in wafer fabrication.

```python
SEED_UNIVERSE = {
    "ASML": {"name": "ASML", "bucket": "Lithography"},
    "LRCX": {"name": "Lam Research", "bucket": "Etch / Deposition"},
    "AMAT": {"name": "Applied Materials", "bucket": "Deposition / Etch / Broad WFE"},
    "KLAC": {"name": "KLA", "bucket": "Inspection / Metrology"},
    "NVMI": {"name": "Nova", "bucket": "Metrology"},
    "ONTO": {"name": "Onto Innovation", "bucket": "Inspection / Metrology / Packaging"},
    "CAMT": {"name": "Camtek", "bucket": "Inspection / Metrology"},
    "UCTT": {"name": "Ultra Clean", "bucket": "Subsystems / Wafer Handling"},
    "ACLS": {"name": "Axcelis", "bucket": "Ion Implant"},
    "TER":  {"name": "Teradyne", "bucket": "Test"},
    "COHU": {"name": "Cohu", "bucket": "Test / Handler"},
    "FORM": {"name": "FormFactor", "bucket": "Probe / Test"},
    "ICHR": {"name": "Ichor", "bucket": "Fluid Delivery / Subsystems"},
    "ACMR": {"name": "ACM Research", "bucket": "Cleaning / Plating"},
    "ENTG": {"name": "Entegris", "bucket": "Materials / Contamination Control"},
    "VECO": {"name": "Veeco", "bucket": "Deposition / Specialty"},
    "PLAB": {"name": "Photronics", "bucket": "Photomasks"},
}
```

Use the screener to expand candidates, then keep only names that actually fit semiconductor equipment, test, metrology, subsystems, or process-control roles.

```python
rows = screen(query, offset=0, size=250).get("quotes", [])
base = pd.DataFrame(rows)
```

Filter for business-description keywords such as: `equipment`, `wafer`, `metrology`, `inspection`, `etch`, `deposition`, `implant`, `lithography`, `probe`, `test`, `subsystem`, `clean`, `fab`.

### Required process-step map

| Process step | Core names | Why it matters |
|---|---|---|
| **Lithography** | **ASML** | Monopoly on EUV and dominant in advanced lithography; this is the hardest tool stack to replicate |
| **Etch** | **LRCX**, AMAT | Etch intensity rises at advanced nodes, 3D NAND, and GAA transistor transitions |
| **Deposition (CVD/PVD/ALD)** | **AMAT**, LRCX, VECO | More layers and more complexity increase deposition tool demand |
| **Inspection / Metrology** | **KLAC**, NVMI, ONTO, CAMT | Defect detection and process control become more valuable as yield complexity rises |
| **Ion implant** | **ACLS** | Critical in power semis and specialty process steps; more niche but can be high quality |
| **Wafer handling / cleaning / subsystems** | UCTT, ICHR, ACMR, ENTG | Less glamorous, but tied to fab buildout and tool shipments |
| **Test / probe / packaging-adjacent** | TER, COHU, FORM, ONTO | Often later-cycle than front-end WFE; do not blend them blindly with EUV/etch names |
| **Photomasks / enabling materials** | PLAB, ENTG | Important enabling layer, but different margin and cycle behavior |

### Market-share map

Approximate the moat by process step. State clearly when a figure is a public-industry estimate rather than a yfinance field.

| Company | Process strength | Moat framing |
|---|---|---|
| **ASML** | EUV monopoly; ~85% of advanced lithography and effectively 100% of EUV | Unique-in-tech monopoly; no credible full-stack EUV rival |
| **LRCX** | Etch leader; ~50% share in key etch segments | Advanced-node and memory process intensity drives durable pricing power |
| **AMAT** | Broad leader across deposition with major etch share | Breadth across process steps lowers single-tool risk |
| **KLAC** | ~55% inspection / process-control share | Software + hardware moat strengthens with yield complexity |
| **ACLS** | Ion-implant specialist | Niche leadership, especially where implant intensity matters |
| **NVMI / ONTO / CAMT** | Niche metrology / inspection positions | Smaller, more focused plays with higher volatility |

**Do this because market share determines pricing power, replacement risk, and who captures the richest part of future fab intensity.**

---

## Step 3: Map Supply Chain Position

Semiconductor equipment sits **furthest upstream** in the semiconductor value chain. Explain that clearly before analyzing individual stocks.

### Supply chain map

| Layer | Examples | Why it matters |
|---|---|---|
| **Upstream inputs** | Zeiss optics for ASML, specialty gases, subsystems, precision motion, materials | Equipment companies depend on extremely hard-to-source components |
| **Equipment vendors** | ASML, LRCX, AMAT, KLAC, NVMI, ONTO | These firms sell the tools that make wafers possible |
| **Customers** | TSMC, Samsung, Intel, Micron, SK Hynix, Samsung Memory, GlobalFoundries, IDMs | Customer capex plans drive orders |
| **Downstream output** | Logic chips, memory, advanced packaging, AI accelerators | Equipment benefits regardless of which chip vendor wins |

Key relationship rules:
- **TSMC is the most important customer** for many advanced-node equipment names.
- **Memory customers** matter most for etch and deposition cycles tied to DRAM and 3D NAND.
- **Lead times often run 12-18 months**, so orders come well before revenue recognition.
- **Equipment → wafers → chips → everything**. This is why the group is the classic picks-and-shovels exposure.

Always answer:
1. Who are the largest end customers?
2. Is exposure more **foundry/logic** or **memory**?
3. Is the company tied to **leading-edge nodes** or broader fab utilization?
4. How much revenue is exposed to **China**?

---

## Step 4: Measure Sector-Specific KPIs

Use equipment KPIs, not generic semiconductor metrics alone.

| KPI | What to check | Why it matters |
|---|---|---|
| **WFE market size** | Industry view, usually ~$80-100B per year | Sets the overall demand backdrop |
| **Book-to-bill** | Orders divided by revenue / shipments | Best leading indicator of cycle direction |
| **Backlog** | Unshipped orders | Measures visibility and demand durability |
| **Systems vs services revenue** | Tool sales versus recurring spares/service | Services are steadier and often higher quality |
| **Installed base growth** | Number of tools in the field / service opportunity | Larger installed base improves recurring revenue |
| **Gross margin** | Usually ~45-50% for leaders | Margin stability reveals moat quality |
| **China revenue %** | Geographic mix and restricted-tool exposure | Export controls can change the thesis quickly |
| **R&D / revenue** | Prefer roughly 12-15% for leaders | Under-investment risks technology slippage |
| **Customer concentration** | Top customer / top-5 customer share | TSMC or a few large customers can drive results |

### KPI priority rules

- **Book-to-bill first**: always try to assess it.
- **Backlog second**: if book-to-bill is unavailable, backlog trend is the best proxy.
- **China exposure always**: quantify it or say **not disclosed**.
- **Services mix matters**: higher services content usually means more resilience.
- **Installed base matters** because every new tool sold can create years of spares and service revenue.

If yfinance does not expose a KPI, pull it from filings or earnings commentary if available. If you still cannot verify it, write **not available from current sources**.

---

## Step 5: Run Capex Cycle Analysis First

**This is the most important section. Do not skip it.** Equipment revenue follows customer capex with a lag, so you must decide where the cycle sits before ranking stocks.

### 5A. Determine the cycle phase

Classify the group as:

`order recovery → backlog build → revenue ramp → peak → order slowdown → revenue decline`

Use this checklist:
1. **TSMC / Samsung / Intel capex guidance**: up, flat, or down?
2. **Memory capex** from Micron, SK Hynix, Samsung: recovering or restrained?
3. **Book-to-bill**: above or below 1.0?
4. **Backlog trend**: building, stable, or burning down?
5. **Lead times**: extending or normalizing?
6. **Estimate revisions**: up or down?
7. **Management commentary**: broadening demand or pockets of weakness?
8. **China demand**: sustainable or pull-forward ahead of export controls?

### 5B. Read the leading indicators

Prioritize these demand signals:
- **Foundry/logic capex**: especially TSMC advanced-node and packaging spend
- **Memory capex**: DRAM and NAND recovery can strongly benefit etch/deposition names
- **Government subsidies**: CHIPS Act, EU subsidies, and regional fab incentives can extend the cycle
- **Node transitions**: 3nm, 2nm, GAA, backside power, advanced packaging, and EUV intensity raise tool dollars per wafer

### 5C. Structural versus cyclical demand

Do not treat all upside as ordinary cycle recovery.

Separate:
- **Structural AI demand**: more compute, more memory, more advanced packaging, more process control
- **Normal cyclical demand**: utilization recovery, delayed memory capex, replacement orders

State which one is dominant. A good answer sounds like:
- "AI is adding a structural demand layer, but near-term revenue still depends on foundry and memory capex timing."

### 5D. China risk assessment

China risk is non-negotiable.

Quantify:
- China revenue share
- Whether the exposure is **advanced-node restricted** or **mature-node allowed**
- Whether prior demand may have been **pull-forward** ahead of restrictions
- How much of the current order book could be vulnerable to additional controls

**Never write "China is a risk" without a number if a number is available.**

---

## Step 6: Evaluate the Technology Moats

Equipment moats are among the deepest in tech because tools require decades of process know-how, co-development with customers, and huge switching costs.

### Required moat framework

| Company | Moat to emphasize | Why it is special |
|---|---|---|
| **ASML** | **EUV monopoly** | No competitor can build a competing EUV ecosystem at scale; this deserves special treatment |
| **KLAC** | Inspection software + process control | Yield management gets harder as nodes shrink |
| **LRCX** | Etch leadership at advanced nodes | More process steps and transistor complexity increase dependence |
| **AMAT** | Breadth across multiple process steps | Diversification across deposition, etch, services, and installed base |
| **ACLS** | Niche implant leadership | Narrower moat, but still meaningful in target segments |
| **NVMI / ONTO / CAMT** | Focused niche expertise | Smaller companies can win where precision matters |

When discussing moats, answer:
1. Is the moat a **monopoly**, **oligopoly**, or **niche specialist** position?
2. Does the moat strengthen with **advanced-node complexity**?
3. How hard is it for a customer to switch tools once qualified?
4. Does software / service / installed base deepen the moat after the original sale?

**ASML's EUV monopoly should always receive its own subsection.** It is unique across all of tech and deserves a premium framing.

---

## Step 7: Run the Financial Deep Dive

Use yfinance for the base case, then supplement with filings or earnings commentary for backlog, book-to-bill, or China detail.

```python
TICKER = "LRCX"
t = yf.Ticker(TICKER)
info = t.info
income_a = t.income_stmt
income_q = t.quarterly_income_stmt
cashflow_a = t.cashflow
cashflow_q = t.quarterly_cashflow
balance_a = t.balance_sheet
history = yf.download(TICKER, period="2y", auto_adjust=True, progress=False)
est = t.earnings_estimate
```

Collect and compare:
- Revenue growth and margin trend
- Gross margin and operating margin
- FCF generation
- Buybacks and dividends
- Net cash or leverage profile
- Earnings estimates and revision trend
- Geography mix, especially **China %**
- Segment mix, especially **systems vs services**

### Helpful calculations

```python
def fcf_ttm(ticker):
    cf = ticker.quarterly_cashflow
    try:
        ocf = cf.loc["Operating Cash Flow"].iloc[:4].sum()
        capex = cf.loc["Capital Expenditure"].iloc[:4].sum()
        return float(ocf + capex)
    except Exception:
        return None

def gross_margin_series(ticker):
    inc = ticker.quarterly_income_stmt
    try:
        gp = inc.loc["Gross Profit"]
        rev = inc.loc["Total Revenue"]
        return (gp / rev).round(3)
    except Exception:
        return None
```

### What to emphasize

- **Systems vs services**: services should make the model more durable.
- **Installed base**: rising installed base supports spares, upgrades, and sticky service revenue.
- **China mix**: treat as a standing risk, not a footnote.
- **Balance sheet**: this group is often well-capitalized and returns cash aggressively.
- **R&D intensity**: leaders should keep investing to protect their moat.

If yfinance does not expose segment or geography detail, say so explicitly. Do not backfill with guesses.

---

## Step 8: Evaluate the Technical Setup (SEPA)

Run the standard SEPA trend-template review, then interpret it with the cycle in mind. Equipment stocks often **lead the semiconductor cycle by 6-12 months**, so improving charts can matter before revenue peaks.

```python
px = yf.download([TICKER, "QQQ", "^SOX"], period="1y", auto_adjust=True, progress=False)["Close"]
stock = px[TICKER].dropna()
ma50 = stock.rolling(50).mean().iloc[-1]
ma150 = stock.rolling(150).mean().iloc[-1]
ma200 = stock.rolling(200).mean().iloc[-1]
price = stock.iloc[-1]
```

Check:
- Price vs 50DMA / 150DMA / 200DMA
- 200DMA slope
- Distance from 52-week high and low
- Relative strength vs **QQQ** and **SOX**
- Base pattern quality and breakout volume

Interpretation rules:
- **Strong SEPA + rising book-to-bill** = ideal setup
- **Strong SEPA + weak orders** = respect the chart but downgrade conviction
- **Weak SEPA + improving capex/order data** = early-cycle watchlist candidate
- **Extended chart into peak orders** = be careful not to buy the top of the cycle

---

## Step 9: Apply the Right Valuation Framework

Equipment is a quality cyclical group. It often deserves a premium, but you still need the right lens.

| Company type | Preferred lens | Why |
|---|---|---|
| **Monopoly / unique asset** | Forward P/E, EV/EBITDA, DCF | Best for **ASML** where moat quality justifies premium |
| **Oligopoly leaders** | Forward P/E, EV/EBITDA, Price/FCF | Best for **LRCX, AMAT, KLAC** |
| **Niche growers** | Forward P/E, EV/EBITDA, selective EV/Revenue | Best for **NVMI, ONTO, CAMT, ACLS** |
| **Test / subsystem names** | Discounted peer multiple | Lower-quality or later-cycle exposures may deserve lower multiples |

### Valuation rules

- Compare **forward P/E** with historical range for that exact stock.
- Compare **EV/EBITDA** and **Price/FCF** for cash-generative leaders.
- Separate **ASML's monopoly premium** from the rest of the group.
- Separate **oligopoly leaders** from **niche players**.
- Check whether current multiples assume a **recovery**, **mid-cycle**, or **peak** earnings state.

### Critical interpretation

- Equipment stocks **rarely get truly cheap** because quality commands a premium.
- A premium can be justified when the company has **dominant share, high service mix, strong backlog, and durable FCF**.
- A low multiple can be a trap if orders are already rolling over.
- A high multiple can still be acceptable if the cycle is early and the moat is exceptional.

Always say whether the stock is being valued on:
1. **recovery earnings**
2. **mid-cycle earnings**
3. **peak earnings**

That framing is mandatory.

---

## Step 10: Rank the Stocks and Deliver a Verdict

Rank the final view using these four factors:
1. **Market position**: monopoly, oligopoly, or niche
2. **Cycle exposure**: foundry/logic, memory, or mixed
3. **China risk**: lower is better, unless priced in clearly
4. **Valuation**: premium justified or stretched

### Required grouping

| Tier | What it means | Typical names |
|---|---|---|
| **Monopoly** | Unique asset with unmatched process control | **ASML** |
| **Oligopoly leaders** | Broad leaders with pricing power and service depth | **LRCX, AMAT, KLAC** |
| **Niche specialists** | Focused advantages with higher volatility | **NVMI, ONTO, CAMT, ACLS** |
| **Adjacent / later-cycle** | Test, subsystems, materials, photomasks | **TER, COHU, FORM, UCTT, ICHR, PLAB, ENTG** |

### Required verdict checklist

For each stock, state:
- Process-step ownership
- Major customers / end-market mix
- Book-to-bill or backlog signal
- China revenue exposure
- Services / installed-base quality
- Valuation lens and historical context
- SEPA status
- Entry zone and stop logic
- Final verdict: **🟢 BUY / 🟡 WATCH / 🔴 PASS / ⚪ NEUTRAL**

### Example ranking logic

- Prefer **ASML** when you want monopoly quality and can tolerate premium valuation.
- Prefer **LRCX / KLAC / AMAT** when the cycle is improving and you want oligopoly pricing power with strong cash flow.
- Prefer **NVMI / ONTO / ACLS** when you want narrower but faster-moving niches and accept more volatility.
- Downgrade names with **high China exposure + weakening orders + stretched valuation**.

---

## Step 11: Generate the Report

Save the output to:
- `reports/semi-equip-[TICKER]-YYYY-MM-DD.md` for a single-stock report
- `reports/semi-equip-sector-YYYY-MM-DD.md` for a sector report

Minimum report sections:
1. Data date and sources
2. Company or sector role in the fab process
3. WFE cycle assessment
4. KPI table including book-to-bill, backlog, services mix, China exposure
5. Financial summary
6. SEPA technical setup
7. Valuation framework
8. Risks
9. Verdict and entry plan

## Common Mistakes

| Mistake | Fix |
|---|---|
| Treating all semis the same | Split equipment from chip designers and memory makers |
| Ignoring process-step ownership | Start with lithography, etch, deposition, inspection, implant, or subsystems |
| Using only trailing P/E | Frame valuation versus cycle position and forward earnings |
| Mentioning China risk without quantifying it | Pull the percentage or write **not disclosed** |
| Ignoring services revenue | Show systems vs services because it changes resilience |
| Missing book-to-bill | Always try; use backlog trend as proxy if necessary |
| Treating ASML like a normal peer | Give EUV monopoly its own section and premium logic |
| Ignoring test / subsystem differences | Do not blend TER or UCTT with ASML/LRCX one-for-one |

## Final Output Standard

A strong semiconductor equipment analysis should answer, in plain language:
- **Where are we in the WFE cycle?**
- **Which process step does this company dominate?**
- **How exposed is it to China and a capex slowdown?**
- **How much stability comes from services and installed base?**
- **Is the current premium justified by moat and cycle position?**

If those five answers are not explicit, the analysis is incomplete.
