---
name: memory-hbm-analysis
description: >
  Use when analyzing memory and storage stocks, HBM supply-demand, DRAM/NAND cycle timing,
  MU/WDC/STX/SNDK/SIMO, HBM shortage, storage stocks, bit growth, ASP trends,
  memory cycle timing, or whether Micron is an AI memory play versus a cyclical memory
  stock. Triggers: "memory stocks", "HBM analysis", "DRAM cycle", "NAND cycle",
  "MU analysis", "Micron HBM", "WDC analysis", "STX analysis", "SNDK analysis",
  "SIMO analysis", "memory supply-demand", "HBM shortage", "storage stocks",
  "bit growth", "ASP trends", "memory cycle timing", "HBM vs commodity DRAM",
  "SSD controllers", "AI memory play".
---

# Memory & HBM Analysis

Analyze Memory & Storage as a **cycle-first** sub-sector. Start with pricing, inventory, and capex discipline before valuation. Separate **HBM** from commodity **DRAM/NAND** because HBM is shortage-driven, qualification-heavy, and structurally tied to AI accelerators.

**Disclaimer:** Research/educational output only. Not financial advice.

## Core Rule

**Cyclicality is everything.** In memory, a **high P/E can be bullish** if earnings are depressed near trough and pricing is turning up. A **low P/E can be bearish** if margins are peaking and the cycle is about to roll over.

## Quick Cycle Map

| Cycle phase | What you should see | What it usually means |
|---|---|---|
| Trough | Falling capex, inventories still high but stabilizing, ASP declines slowing | Risk is still high, but upside begins when pricing stops getting worse |
| Recovery | ASPs turn up, inventories burn down, gross margin inflects, estimate cuts stop | Usually the best setup for cyclicals |
| Expansion | Broad-based pricing strength, high utilization, revisions up, margins above mid-cycle | Bullish, but watch for over-earning |
| Peak | Very low P/E, very high margins, easy comps, capacity additions, lead times easing | Often the most dangerous point to buy |
| Downturn | ASPs fall, inventory rebuilds, revisions cut, management shifts to utilization defense | Avoid forcing valuation calls off trailing earnings |

---

## Step 1: Ensure yfinance Is Available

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

---

## Step 2: Build the Memory Universe & Product Segmentation

Define the working universe first.

```python
UNIVERSE = {
    "MU":    {"name": "Micron",           "role": "HBM + DRAM + NAND",      "exchange": "NASDAQ"},
    "WDC":   {"name": "Western Digital",  "role": "NAND + SSD + HDD",       "exchange": "NASDAQ"},
    "STX":   {"name": "Seagate",          "role": "HDD + cold storage",     "exchange": "NASDAQ"},
    "SNDK":  {"name": "SanDisk",          "role": "NAND + flash storage",   "exchange": "NASDAQ"},
    "SIMO":  {"name": "Silicon Motion",   "role": "SSD controllers",        "exchange": "NASDAQ"},
    "HXSCL": {"name": "SK Hynix",         "role": "HBM + DRAM + NAND",      "exchange": "OTC ref"},
    "SSNLF": {"name": "Samsung",          "role": "HBM + DRAM + NAND",      "exchange": "OTC ref"},
}

tickers = {symbol: yf.Ticker(symbol) for symbol in UNIVERSE}
```

If you want a broader screen first, use yfinance screener tools, then intersect with the manual universe:

```python
query = yf.EquityQuery("and", [
    yf.EquityQuery("eq", ["exchange", "NMS"]),
    yf.EquityQuery("eq", ["sector", "Technology"]),
])
quotes = screen(query, size=250).get("quotes", [])
```

### Product map

| Product bucket | Main tickers | Why it matters |
|---|---|---|
| HBM | MU, HXSCL, SSNLF | AI accelerator content, shortage pricing, structural margin premium |
| Commodity DRAM | MU, HXSCL, SSNLF | Classic memory cycle, volatile ASPs and margins |
| NAND | MU, WDC, SNDK, HXSCL, SSNLF | Still cyclical, tied to enterprise/client/consumer storage demand |
| SSD / enterprise storage | WDC, SNDK | Read-through on data center and client flash demand |
| SSD controllers | SIMO | Picks-and-shovels exposure to SSD unit growth without owning fabs |
| HDD / cold storage | STX, WDC | Cloud archive demand, less AI-pure but linked to hyperscaler capex |

Map each company's **revenue mix by product type** from company filings, investor decks, or management commentary. If yfinance does not expose segment detail, say so explicitly and do **not** invent mix percentages.

---

## Step 3: Run Memory Cycle Analysis First

**This is the most important section. Do not skip it.** Before stock picks or valuation, decide where the industry sits in the cycle.

### 3A. Determine cycle position

Classify the sector as **trough → recovery → expansion → peak → downturn**.

Use this checklist:
1. **DRAM ASP trend**: rising, flat, or falling?
2. **NAND ASP trend**: rising, flat, or falling?
3. **Inventory direction**: customers/channel burning down or rebuilding?
4. **Gross margin direction**: inflecting up or rolling over?
5. **Estimate revisions**: moving up or down?
6. **CapEx discipline**: restrained or aggressive?
7. **HBM tightness**: still shortage-driven or easing?

Do not force one sector-wide answer if the sub-buckets differ. It is common for **HBM to be in shortage expansion while commodity NAND is only in recovery**.

### 3B. Bit growth vs demand growth

This is the core supply-demand question.

- Track **industry bit shipment growth** for **DRAM** and **NAND** separately.
- Compare it with **end-demand growth** from AI servers, enterprise SSD, client devices, and hyperscalers.
- If **supply bit growth > demand growth**, prices usually crack next.
- If **demand growth > supply bit growth**, pricing and margins usually improve.

Source order: company commentary, investor materials, public industry trackers, then revision/margin proxies. If exact bit-growth numbers are missing, use management guidance plus shipment/margin trends as a proxy and label confidence accordingly.

### 3C. ASP trends

**ASP is the leading indicator.** Revenue growth can lag; pricing usually turns first.

Interpretation:
- **Rising DRAM/NAND contract prices** = bullish cycle confirmation
- **Flat prices after deep declines** = early recovery
- **Falling prices despite AI excitement** = likely commodity oversupply risk
- If exact contract data is unavailable, use management pricing commentary and gross-margin inflection as labeled proxies

Separate:
- **HBM ASPs**: structurally higher, often supported by long-term contracts
- **Commodity DRAM ASPs**: highly cyclical
- **NAND ASPs**: highly cyclical and sensitive to inventory digestion

### 3D. Inventory levels

Compute company inventory and infer customer/channel stress.

```python
def inventory_days(ticker):
    bs_q = ticker.quarterly_balance_sheet
    inc_q = ticker.quarterly_income_stmt
    try:
        inv = bs_q.loc["Inventory"].iloc[:4]
        cogs = inc_q.loc["Cost Of Revenue"].abs().iloc[:4]
        return (inv / (cogs / 90)).round(1)
    except Exception:
        return None
```

Interpretation:
- **High and rising inventory days** = coming price pressure
- **High but falling inventory days** = digestion, often recovery setup
- **Low inventory + rising ASPs** = strongest cycle backdrop

Always distinguish between:
- company inventory
- channel inventory
- customer inventory

If only company inventory is observable, say that the channel view is incomplete.

### 3E. CapEx discipline

Memory cycles extend when supply stays disciplined.

```python
def capex_to_revenue(ticker):
    cf_q = ticker.quarterly_cashflow
    inc_q = ticker.quarterly_income_stmt
    try:
        capex = cf_q.loc["Capital Expenditure"].abs().iloc[:4].sum()
        revenue = inc_q.loc["Total Revenue"].iloc[:4].sum()
        return float(capex / revenue)
    except Exception:
        return None
```

Interpretation:
- **CapEx cuts / wafer-start restraint** = bullish for later pricing
- **Aggressive capacity adds into strong pricing** = cycle risk rising
- Ask not only "how much capex?" but **what type**: HBM conversion, node migration, or commodity capacity?

### 3F. HBM vs commodity split

Do not blend HBM economics into generic DRAM.

HBM is different because:
- supply is concentrated
- pricing is contract-driven
- qualification cycles are long
- packaging/yield matter as much as wafer supply
- margins are structurally higher than commodity DRAM

Your output should clearly answer:
1. What share of revenue/profit is exposed to HBM?
2. Is the thesis **AI-HBM-driven** or **commodity cycle-driven**?
3. What happens if HBM stays tight but commodity DRAM/NAND weakens?

---

## Step 4: Map Supply Chain Position

Map where each stock sits in the stack.

| Layer | Examples | Why it matters |
|---|---|---|
| Upstream equipment | LRCX, AMAT | Etch/deposition and memory capacity adds |
| Upstream packaging | Advanced packaging / HBM stacking ecosystem | HBM scaling depends on packaging and yields |
| Memory makers | MU, HXSCL, SSNLF | Only a few players control HBM and commodity memory supply |
| HBM downstream | NVDA, AMD | HBM demand is tied to accelerator ramps like H100, B200, GB200 |
| NAND/SSD downstream | Data centers, enterprise, consumer OEMs | NAND cycles depend on storage demand and inventory digestion |
| HDD downstream | Hyperscalers / cloud cold storage | STX/WDC benefit from archive and exabyte growth |

Explicitly note **HBM concentration risk**: only three global makers matter at scale — **SK Hynix, Samsung, Micron**.

---

## Step 5: Focus on Memory-Specific KPIs

Memory names need different metrics than typical software or semiconductor stocks.

| KPI | What to check | Why it matters |
|---|---|---|
| DRAM bit shipment growth | YoY / QoQ | Supply-demand signal |
| NAND bit shipment growth | YoY / QoQ | Supply-demand signal |
| ASP trend | Rising / flat / falling | The leading indicator |
| Gross margin | Current vs trough / mid-cycle / peak | Best financial read on cycle health |
| HBM revenue share | % of total revenue or gross profit | AI leverage and reduced cyclicality |
| CapEx / Revenue | Current vs history | Supply discipline |
| Days of inventory | Company and, if possible, channel | Early warning for cycle turns |
| Free cash flow | Trough resilience | Balance-sheet survival test |
| Book-to-bill | Orders vs shipments | Demand health |

**Gross margin is the key financial metric.** Revenue can rebound for the wrong reason; margins tell you whether pricing power is real.

---

## Step 6: Do an HBM Deep Dive

This is the AI-specific section.

### What to analyze
- **Roadmap:** HBM3 → HBM3E → HBM4 → HBM4E
- **Pricing:** HBM ASPs can run **5-10x** regular DRAM
- **Capacity allocation:** what share of DRAM capacity is being redirected toward HBM?
- **Qualification:** 6-12 month customer qualification cycles create barriers and slow competitive catch-up
- **Margins:** HBM gross margins should exceed commodity DRAM margins materially

### Questions to answer
1. Which customers are qualified today: **NVDA, AMD, custom AI ASIC programs**?
2. Is the company supply-constrained, demand-constrained, or packaging-constrained?
3. Is HBM revenue large enough to change the corporate margin profile?
4. Is management prioritizing HBM over lower-return commodity output?
5. If HBM mix is only partially disclosed, can you bound it with management commentary, segment growth, and margin bridge logic? Present a range, not a fake point estimate.

### Interpretation
- **MU**: primary NASDAQ HBM beneficiary; treat as both AI memory play and cyclical memory name
- **HXSCL / SSNLF**: reference benchmarks for HBM leadership, pricing, and share
- **WDC / STX / SNDK / SIMO**: indirect AI/storage beneficiaries, not pure HBM leaders

---

## Step 7: Run the Financial Deep Dive with yfinance

Use yfinance for financial statements, estimates, balance sheet, price history, and revisions.

```python
TICKER = "MU"
t = yf.Ticker(TICKER)
info = t.info
income_a = t.income_stmt
income_q = t.quarterly_income_stmt
cashflow_a = t.cashflow
cashflow_q = t.quarterly_cashflow
balance_q = t.quarterly_balance_sheet
est = t.earnings_estimate
```

### Minimum financial outputs
- Revenue trend by year and quarter
- Gross margin trend by year and quarter
- Operating margin and EBITDA trend
- Free cash flow trend
- Net cash / debt position
- Earnings estimates and revisions
- Current margin vs historical **trough / mid-cycle / peak**

### Core calculations

```python
def gross_margin_series(ticker):
    inc = ticker.quarterly_income_stmt
    try:
        gp = inc.loc["Gross Profit"]
        rev = inc.loc["Total Revenue"]
        return (gp / rev).round(3)
    except Exception:
        return None

def fcf_ttm(ticker):
    cf = ticker.quarterly_cashflow
    try:
        ocf = cf.loc["Operating Cash Flow"].iloc[:4].sum()
        capex = cf.loc["Capital Expenditure"].iloc[:4].sum()
        return float(ocf + capex)
    except Exception:
        return None
```

### What matters most
- **Gross margin inflecting up from depressed levels** is often more important than raw revenue growth.
- **Positive FCF at trough** signals financial strength.
- Weak balance sheets force supply decisions and dilute upside.

If product-level revenue mix is unavailable from yfinance, supplement with company disclosures and label the source.

---

## Step 8: Check Technical Setup (SEPA)

Run the standard SEPA checklist, but interpret it through a cyclical lens. Memory stocks often move **200-300% from trough to peak**, so timing matters.

```python
prices = yf.download([TICKER, "QQQ", "SOXX"], period="1y", auto_adjust=True)["Close"]
rel_vs_qqq = prices[TICKER] / prices["QQQ"]
rel_vs_soxx = prices[TICKER] / prices["SOXX"]
```

Evaluate:
- Price vs 50DMA / 150DMA / 200DMA
- 200DMA slope
- Distance from 52-week high
- Relative strength vs **QQQ** and **SOXX**
- Volume confirmation on breakouts

Interpretation:
- Strong SEPA during **recovery/expansion** = powerful setup
- Strong chart but **falling ASPs / rising inventory** = suspect rally
- Weak chart at **trough with pricing stabilizing** may still be early-cycle attractive

---

## Step 9: Use Cycle-Adjusted Valuation

Use valuation methods appropriate for cyclicals.

### Preferred methods
1. **P/B ratio** — book value is usually more stable than earnings through the cycle
2. **Normalized EV/EBITDA** — use mid-cycle margins, not current spot margins
3. **P/E with cycle context** — never read it like a software stock

### Memory valuation rule

| Signal | Usually means |
|---|---|
| High P/E or N/M earnings near trough | Can be bullish if pricing and margins are recovering |
| Low P/E at peak margins | Can be bearish if the cycle is close to rolling over |

### What to do
- Compare current gross margin to **historical trough / mid-cycle / peak**
- Normalize EBITDA to mid-cycle margin assumptions
- Compare current **P/B** to historical bands
- Treat DCF as lower-confidence for commodity memory; use it only with explicit cycle assumptions

```python
def normalized_ebitda(revenue_ttm, midcycle_gm, opex_ratio):
    gross_profit = revenue_ttm * midcycle_gm
    opex = revenue_ttm * opex_ratio
    return gross_profit - opex
```

Never say a memory stock is cheap just because the trailing or forward P/E looks low.

---

## Step 10: Rank the Stocks and Give a Verdict

Rank the sub-sector with cycle-awareness.

### Suggested ranking lenses
- **Cycle position / timing**
- **HBM leverage**
- **Gross-margin inflection**
- **Balance-sheet resilience / FCF**
- **CapEx discipline**
- **Technical alignment (SEPA)**

### Stock archetypes
- **MU**: best NASDAQ HBM + AI-memory exposure, but still cyclical
- **WDC / SNDK**: NAND and storage-cycle exposure, less pure AI leverage
- **STX**: HDD / cloud cold storage play; more infrastructure storage than HBM
- **SIMO**: controller leverage to SSD demand, fabless and asset-light

### Timing guidance
- Best entries often appear in **late trough / early recovery**, not when reported earnings are strongest
- For HBM leaders, a valid breakout can happen before commodity DRAM/NAND fully recover
- Entry zones should consider both **SEPA buy zone** and **cycle state**

### Verdict template
- **Cycle position:** [trough / recovery / expansion / peak / downturn]
- **AI angle:** [HBM leader / indirect beneficiary / mostly commodity]
- **What matters next:** [ASP trend, inventory burn, HBM qualification, capex discipline]
- **Verdict:** 🟢 BUY / 🟡 WATCH / 🔴 PASS / ⚪ NEUTRAL

Always explain **why** the verdict fits the cycle.

---

## Step 11: Generate the Report

Save output to:
- `reports/memory-hbm-[TICKER]-YYYY-MM-DD.md`
- `reports/memory-hbm-sector-YYYY-MM-DD.md`

### Minimum report sections
1. Data date and sources
2. Universe / company scope
3. Cycle position summary
4. Bit growth vs demand
5. ASP and inventory readout
6. HBM deep dive
7. Financial summary with gross margin emphasis
8. Technical setup vs QQQ and SOXX
9. Cycle-adjusted valuation
10. Key risks
11. Verdict and entry zone

## Key Risks to Always State

- Commodity **oversupply** in DRAM/NAND
- HBM yield / packaging bottlenecks
- Customer concentration, especially **NVDA**
- CapEx overshoot after a strong pricing period
- Inventory rebuild in channel or at hyperscalers
- Fast reversion from peak margins

## Error Handling

| Condition | Action |
|---|---|
| yfinance lacks product-segment detail | Use company disclosures and cite them |
| No reliable ASP dataset available | Use management commentary, gross margin, and revisions as proxies; lower confidence |
| OTC reference data is thin | Use SK Hynix and Samsung qualitatively as reference benchmarks |
| Signals conflict across HBM and commodity memory | Split the conclusion; do not force one blended verdict |
| Gross margin near peak but P/E looks cheap | Flag as possible late-cycle trap |

## Final Reminder

If you skip cycle work and jump straight to P/E or DCF, you will misread this sub-sector. **Memory analysis starts with ASPs, inventory, bit growth, and capex discipline.** HBM is the AI wedge; commodity memory remains cyclical.