---
name: networking-interconnect-analysis
description: Use when analyzing NASDAQ networking and interconnect stocks tied to AI data center fabric. Trigger on networking stocks, data center interconnect, optical networking, custom ASIC analysis, AVGO, MRVL, CRDO, CSCO, ALAB, LITE, CIEN, VIAV, InfiniBand, Ethernet AI, NVLink, Ultra Ethernet, optical transceiver, switch ASIC, PCIe/CXL, SerDes, PAM4, 400G, 800G, 1.6T, hyperscaler concentration, or data center fabric debates.
---

# Networking & Interconnect Analysis

Analyze the **data center fabric** of the AI supply chain. Treat this group as the layer that connects GPU clusters at scale: without networking, GPUs cannot train efficiently. Start from the thematic view that this sub-sector is still in an **early-cycle AI ramp**, with strong growth but high customer concentration risk.

**Anchor context from the thematic report**
- Universe: ~20 stocks; core tickers include **AVGO, MRVL, CRDO, CSCO, ALAB, LITE, CIEN, VIAV**
- Average revenue growth: **+50.6%**
- Median forward P/E: **24.5x**
- SEPA pass rate: **13/20**
- Main roles: custom ASICs, optical interconnects, switches, PCIe/CXL connectivity
- Critical risk: **hyperscaler concentration**; quantify it whenever possible

**Research standard:** Educational only, not financial advice. State the **data date** and **source** for every important number. Do not guess missing data.

---

## Step 1: Ensure yfinance Is Available

Use yfinance first because this skill should work with the core data stack alone.

```bash
python3 -c "import yfinance; print(yfinance.__version__)" 2>/dev/null || python3 -m pip install -q yfinance
```

Import the exact interfaces you will rely on:

```python
import yfinance as yf
from yfinance.screener.screener import screen
```

Use these core patterns throughout the workflow:

```python
query = yf.EquityQuery("and", [
    yf.EquityQuery("eq", ["exchange", "NMS"]),
    yf.EquityQuery("eq", ["sector", "Technology"]),
])

quotes = screen(query, offset=0, size=250).get("quotes", [])
prices = yf.download(["AVGO", "MRVL", "CRDO"], period="1y", auto_adjust=True, progress=False)
info = yf.Ticker("AVGO").info
```

If `screen` fails in the installed version, fall back to `yf.screen(query, offset=0, size=250)` and note the fallback.

---

## Step 2: Build the Networking Universe & Segment It

Start with the required anchor list, then expand from the NASDAQ screener so the analysis covers both leaders and adjacent names.

**Seed universe**
- AVGO, MRVL, CRDO, CSCO, ALAB, LITE, CIEN, VIAV
- Add relevant names from the screener when they fit networking/interconnect roles, such as optical, switching, connectivity silicon, or test infrastructure

Use the screener to collect the broader NASDAQ candidate set:

```python
import pandas as pd

seed = ["AVGO", "MRVL", "CRDO", "CSCO", "ALAB", "LITE", "CIEN", "VIAV"]
query = yf.EquityQuery("and", [
    yf.EquityQuery("eq", ["exchange", "NMS"]),
    yf.EquityQuery("eq", ["sector", "Technology"]),
])
rows = screen(query, offset=0, size=250).get("quotes", [])
base = pd.DataFrame(rows)
```

Filter for product exposure keywords in `shortName`, `longName`, `industry`, and business description: networking, interconnect, ethernet, optical, transceiver, switch, router, serdes, retimer, cxl, pcie, coherent, dci.

Classify each stock by **product type**, because the business model drives valuation and risk:

| Product type | What to include | Why it matters |
|---|---|---|
| **Custom ASICs** | AVGO, MRVL | Long design cycles, sticky wins, high margin, heavy hyperscaler dependence |
| **Optical transceivers / components** | LITE, AAOI, COHR | Volume ramps follow 400G/800G/1.6T transitions; margins lower but cycles sharper |
| **Connectivity silicon** | CRDO, ALAB | SerDes, PAM4, retimers, PCIe/CXL switches; direct beneficiaries of bandwidth bottlenecks |
| **Switches & routers** | CSCO, AVGO-linked switching silicon | Ethernet fabric and switch ASIC exposure; key in scale-out clusters |
| **Optical systems / DCI / test** | CIEN, VIAV | Exposure to network buildout, inter-building links, and validation tools |

Map each company's **revenue mix** by end market:
- AI/cloud data center
- Enterprise
- Telecom / carrier
- Other

Do this because a company with the same headline growth can deserve a very different multiple depending on how much of revenue is actually tied to AI data center scaling.

---

## Step 3: Map Supply Chain Position

Place each company in the AI networking stack.

**Upstream inputs**
- TSMC or other foundry exposure
- Optical component suppliers
- PCB, packaging, advanced substrate dependencies

**Downstream customers**
- Google, Amazon, Microsoft, Meta, Oracle, and other hyperscalers
- OEMs or networking equipment integrators when relevant

**Competitive frame**
- Compare **NVDA NVLink / InfiniBand** versus **open Ethernet / Ultra Ethernet** ecosystems
- Ask who benefits if AI clusters standardize on Ethernet, and who is advantaged if proprietary fabrics remain dominant
- Explicitly discuss whether the company is helping **scale-up** networking, **scale-out** networking, or both

**Product-cycle frame**
- Track optical speed transitions: **400G → 800G → 1.6T**
- Track electrical I/O transitions: **112G → 224G PAM4**
- Treat each transition as a new content cycle, not just a replacement cycle

If the stock thesis depends on Ethernet winning share versus InfiniBand, say that clearly. That debate is central to stock selection in this sub-sector.

---

## Step 4: Measure Sector-Specific KPIs

Use networking-specific KPIs instead of generic semiconductor metrics alone.

| KPI | How to use it | Why it matters |
|---|---|---|
| **AI / cloud revenue %** | Estimate or disclose AI/cloud mix | Higher AI leverage supports premium multiples |
| **Hyperscaler concentration** | Quantify top customer or top-5 customer % | This is the defining risk of the group |
| **Design-win pipeline** | Track wins, ramps, and backlog commentary | Custom ASIC wins take years to land but can run for years |
| **Optical volume + ASP** | Watch 800G and 1.6T unit and pricing commentary | Optical cycles can expand both units and dollar content |
| **SerDes speed** | Track 112G to 224G PAM4 product positioning | Signals technology leadership for CRDO / ALAB-type names |
| **Gross margin** | Compare against model ranges below | Mix shift reveals pricing power and product quality |
| **Revenue visibility** | Backlog, booked business, design-win disclosures | Helps separate real ramps from hype |
| **R&D / revenue** | Measure innovation intensity | Critical in fast protocol and speed transitions |

Use these rough margin bands as a first-pass benchmark:
- **Custom ASICs:** 60-75%
- **Optical:** 30-45%
- **Switches / networking silicon:** 50-65%

**Non-negotiable concentration rule:** never write “customer concentration is a risk” without a number if a number is available. Pull the exact percentage from company filings, presentations, or earnings commentary. If it is not disclosed, write **“not disclosed”** rather than inventing one.

---

## Step 5: Explain the AI Networking Architecture

Describe the architecture before judging the stocks, because winners depend on where the bottleneck sits.

Cover these points:
1. **NVLink within the node; InfiniBand or Ethernet between nodes**
2. **Scale-up vs scale-out** networking
3. Why network bandwidth must rise with GPU performance, otherwise the fabric becomes the bottleneck
4. The investment implications of **InfiniBand vs Ethernet**
5. Optical distance tiers: **intra-rack, inter-rack, inter-building, DCI**
6. **Co-packaged optics (CPO)** as the next frontier and potential disruption risk

Explain which companies are best positioned if the architecture tilts toward:
- proprietary GPU-linked fabrics
- open Ethernet clusters
- optical-heavy long-distance deployments
- PCIe/CXL memory disaggregation

---

## Step 6: Identify the Growth Drivers

Tie the stock case to concrete demand drivers, not just “AI demand.”

Primary growth drivers:
- Hyperscaler AI capex and cluster buildout
- **800G → 1.6T** optical upgrade cycle from 2025-2027
- Custom ASIC proliferation as hyperscalers design more in-house silicon
- **CXL** memory pooling and composable infrastructure
- Edge AI networking and inference buildout

For each company, state which driver matters most and why. Example:
- AVGO / MRVL: hyperscaler custom silicon and switching content
- CRDO / ALAB: bandwidth bottlenecks, retimers, connectivity density
- LITE / optical names: 800G and 1.6T transceiver volume ramps
- CIEN / VIAV: DCI buildout and network test complexity

---

## Step 7: Run the Financial Deep Dive

Use yfinance for the financial base case, then supplement concentration and design-win detail from company disclosures if needed.

```python
import pandas as pd

t = yf.Ticker("MRVL")
info = t.info
income_a = t.income_stmt
income_q = t.quarterly_income_stmt
cashflow_a = t.cashflow
balance_a = t.balance_sheet
est = t.earnings_estimate
hist = yf.download("MRVL", period="2y", auto_adjust=True, progress=False)
```

Collect and compare:
- Revenue by segment where available
- Total revenue growth and margin trend
- Gross margin, operating margin, FCF trend
- Net cash / debt profile
- Earnings estimates and revision trend
- Design-win-to-revenue conversion timeline based on management commentary

Make the comparison explicit:
- **AVGO**: diversified, higher quality, dividend support, VMware/software complexity, less pure-play
- **MRVL**: diversified but more direct AI networking/custom compute leverage
- **CRDO / ALAB**: higher-growth pure-play connectivity, higher multiple sensitivity, more volatile
- **CSCO / CIEN / VIAV**: more legacy or mixed end-market exposure; multiple discounts can be justified if telecom or enterprise dominates

If yfinance does not expose segment or concentration detail, say so and flag the gap. Do not backfill with guesses.

---

## Step 8: Evaluate the Technical Setup (SEPA)

Run a standard SEPA trend-template review, then adjust interpretation for higher-volatility mid-cap names.

```python
px = yf.download(["CRDO", "QQQ", "^SOX"], period="1y", auto_adjust=True, progress=False)["Close"]
stock = px["CRDO"].dropna()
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
- Base structure and breakout quality

Note that many names in this group are mid-cap or small-cap and can swing harder than mega-cap semis. That means position sizing and stop placement matter more than usual.

---

## Step 9: Apply the Right Valuation Framework

Use valuation by business model, because one multiple does not fit the whole group.

| Type | Preferred lens | Notes |
|---|---|---|
| **High-growth pure-play networking** | EV/Revenue, growth-adjusted EV/EBITDA | Best for CRDO, ALAB-type names when earnings are ramping fast |
| **Mature compounders** | Forward P/E, PEG, EV/EBITDA | Best for AVGO, CSCO |
| **Optical names** | EV/Revenue plus gross-margin context | Optical cycles are more boom-bust and need product-cycle context |
| **Mixed telecom exposure** | Discounted peer multiple | Legacy carrier exposure can justify lower multiples |

Minimum valuation tasks:
- Compare **forward P/E** versus revenue growth
- Use **EV/Revenue** for CRDO and ALAB when growth is outrunning earnings
- Use **PEG** for AVGO and CSCO
- Separate **AI premium** from **legacy telecom discount**
- Treat **AVGO separately** because VMware/software plus semis makes it a hybrid, not a pure networking comp

Avoid shallow conclusions such as “high multiple means expensive.” A pure-play AI networking name can deserve a premium if design wins, margin structure, and architectural relevance support it.

---

## Step 10: Rank the Stocks and Issue a Verdict

Rank by three lenses together:
1. **AI exposure**
2. **Growth quality**
3. **Valuation support**

Use these buckets:
- **AI pure-play networking:** CRDO, ALAB, selected optical/connectivity names
- **AI-leveraged diversified:** AVGO, MRVL
- **Legacy transitioning / mixed exposure:** CSCO, CIEN, VIAV

For each stock, include:
- AI revenue exposure estimate
- Customer concentration assessment
- Key architectural tailwind
- Main risk that breaks the thesis
- Entry zone, stop logic, and risk parameters
- Final verdict: **🟢 BUY / 🟡 WATCH / 🔴 PASS / ⚪ NEUTRAL**

A strong verdict should answer:
- Why this company wins in the fabric layer
- What protocol or product transition drives upside
- Whether concentration risk is acceptable at the current valuation

---

## Step 11: Generate the Report

Save the output to one of these paths:
- `reports/networking-[TICKER]-YYYY-MM-DD.md`
- `reports/networking-sector-YYYY-MM-DD.md`

Use this structure:

```markdown
# Networking & Interconnect Analysis — [Ticker or Sector]
- Data date:
- Sources:
- Verdict:

## Executive summary
## Universe position and product type
## Supply-chain role
## AI networking architecture view
## Sector-specific KPIs
## Financial review
## Technical setup
## Valuation
## Risks
## Entry plan
## Conclusion
```

Always include a dedicated **Risks** section with:
- customer concentration
- protocol/platform risk (InfiniBand vs Ethernet)
- optical or ASIC cycle timing risk
- valuation compression risk

## Common Mistakes to Avoid

- Do not treat all networking names like generic semis; architecture matters
- Do not ignore **customer concentration** just because growth is strong
- Do not forget the **InfiniBand vs Ethernet** debate; it changes winners and losers
- Do not miss the **400G → 800G → 1.6T** and **112G → 224G** transitions
- Do not use AVGO as a clean pure-play comp; VMware changes the mix
- Do not hide missing data; state the gap explicitly

## Quick Reference

| Question | What to check first |
|---|---|
| Is the company a real AI networking winner? | AI/cloud mix, architectural role, design wins |
| Is the risk acceptable? | Top-customer concentration, protocol exposure, valuation |
| Is the cycle early or late? | Hyperscaler capex, optical speed ramp, estimate revisions |
| Which names deserve premium multiples? | Pure-play AI exposure plus credible technology leadership |
