---
name: cybersecurity-analysis
description: >
  Use when analyzing cybersecurity stocks or the cybersecurity software sub-sector,
  including CRWD, PANW, FTNT, ZS, OKTA, CYBR, S, VRNS, and TENB. Trigger on
  endpoint security, XDR, SIEM, zero trust, SASE, identity security, cloud
  security, ARR, net retention, NRR, Rule of 40, cybersecurity spending,
  threat landscape, or security platform consolidation. Example prompts:
  "analyze CRWD", "PANW vs
  ZS", "cybersecurity stocks", "endpoint security", "zero trust names", "SIEM/XDR",
  "identity security", "cloud security", "is OKTA at risk", "who is winning cyber
  consolidation".
---

# Cybersecurity Analysis

Analyze cybersecurity as a **security infrastructure** software layer. Treat the group as recurring-revenue, high-gross-margin, land-and-expand software businesses rather than hardware vendors.

**Thematic anchor:** CRWD, PANW, FTNT, ZS, OKTA, CYBR, and S form the core NASDAQ cyber cohort. The group benefits from digital transformation and AI adoption because more attack surface usually means more security spending.

**Sub-sector snapshot from the thematic report:** 7 core stocks, avg revenue growth **+15.7%**, median forward P/E **39.1x**, SEPA pass **2/7**. Key risk: **platform consolidation** and **valuation premium**.

**Disclaimer:** Research output only. Not financial advice.

---

## Step 1: Ensure yfinance is available

Check the dependency first because the workflow depends on price, statement, and estimate data.

```bash
python3 -c "import yfinance; print(yfinance.__version__)" 2>/dev/null || python3 -m pip install -q yfinance
```

Use these objects throughout the workflow:

```python
from yfinance.screener.screener import screen
import yfinance as yf

t = yf.Ticker("CRWD")
prices = yf.download(["CRWD", "QQQ", "BUG", "HACK"], period="1y", auto_adjust=True)
```

---

## Step 2: Build the cybersecurity universe and segment the market

Start with a **curated universe** because sector labels are inconsistent. Use the screener to find candidates, then override with a known cyber list so you do not miss pure-play names.

```python
from yfinance.screener.screener import screen
import yfinance as yf

query = yf.EquityQuery("and", [
    yf.EquityQuery("eq", ["exchange", "NMS"]),
    yf.EquityQuery("or", [
        yf.EquityQuery("eq", ["industry", "Software - Infrastructure"]),
        yf.EquityQuery("eq", ["industry", "Information Technology Services"]),
    ]),
])

quotes = screen(query=query, size=250, sortField="marketCap", sortAsc=False).get("quotes", [])
screener_symbols = {q["symbol"] for q in quotes if q.get("symbol")}

core_universe = ["CRWD", "PANW", "FTNT", "ZS", "OKTA", "CYBR", "S", "VRNS", "TENB"]
universe = sorted(screener_symbols.union(core_universe))
```

Classify each company by security domain because **cyber winners are defined by product breadth and overlap**, not just by sector tags.

| Domain | Companies | Why it matters |
|---|---|---|
| Endpoint / XDR | **CRWD** (leader), **S** (challenger) | Device and workload protection is a control point for platform expansion |
| Network / Firewall | **PANW** (leader), **FTNT** (SMB/appliance-heavy) | Installed base creates upsell paths into cloud and XDR |
| Cloud Security / SASE / Zero Trust | **ZS** (leader), **PANW** (Prisma) | Cloud access and zero-trust budgets are structural growth buckets |
| Identity Security | **OKTA** (workforce identity), **CYBR** (privileged access) | Identity is a core attack surface and a common consolidation target |
| Data Security | **VRNS** | Data classification and protection benefit from AI/data-governance demand |
| Vulnerability Management | **TENB** | Exposure management is useful but vulnerable to suite bundling |

Always map **product overlap**. PANW and CRWD are expanding into each other’s domains, so note where a “specialist” competes with a growing platform.

---

## Step 3: Map the cybersecurity value chain

Treat cybersecurity as a **software value chain**, not a physical supply chain.

- **Upstream:** threat-intelligence feeds, cloud infrastructure (AWS/Azure/GCP), telemetry sources
- **Channel:** MSSPs, VARs, GSIs, direct enterprise sales
- **Downstream:** enterprise customers, government, SMB, regulated industries
- **Strategic split:** platform vendors vs point solutions
- **AI context:** AI helps attackers scale and defenders automate detection/remediation

Call out why this matters:
- Fewer vendors often wins the budget conversation with CISOs
- Channel-heavy models can improve reach but compress gross margin
- Cloud-hosted delivery creates sticky recurring revenue but raises uptime/reputation risk

---

## Step 4: Pull cybersecurity KPIs first

Use **SaaS metrics**, not hardware metrics, because recurring revenue quality drives valuation.

| KPI | What good looks like | Why it matters |
|---|---|---|
| **ARR** | Large and rising | Best measure of recurring revenue base |
| **ARR growth YoY** | **20%+** for premium growth names | Growth durability justifies high EV/Revenue |
| **NRR / DBNRR** | **>120% excellent**, **>130% elite** | Shows expansion inside the installed base |
| **RPO / cRPO** | Rising with healthy conversion | Gives forward revenue visibility |
| **Gross margin** | **70-80%** | Pure software economics; below 70% can imply hardware/services drag |
| **Rule of 40** | **>40** | Balances growth and profitability |
| **FCF margin** | **25-35%** for mature leaders | Distinguishes quality compounding from cash-burn stories |
| **Module adoption** | Rising 5+, 6+, 7+ product usage | Tells you who is winning the platformization war |
| **Large-customer growth** | Rising $100K+ / $1M+ customer counts | Tracks enterprise penetration |
| **Payback period** | Shortening or stable | Indicates efficient growth |
| **SBC / revenue** | Low or falling | Protects true per-share economics |

**Always try to get ARR, NRR, RPO, module adoption, and large-customer data from earnings releases, investor decks, or web search.** yfinance usually does **not** expose them directly.

If direct cyber KPIs are missing, say so clearly and fall back to proxies:
- subscription revenue growth
- deferred revenue growth
- current remaining obligations if disclosed
- large customer count growth
- billings commentary in the shareholder letter

Calculate Rule of 40 for every company:

```python
def rule_of_40(revenue_growth_pct, fcf_margin_pct):
    if revenue_growth_pct is None or fcf_margin_pct is None:
        return None
    return revenue_growth_pct + fcf_margin_pct
```

---

## Step 5: Score competitive dynamics and platformization

Analyze the **platformization war** because it is the defining strategic theme in cybersecurity.

### Core narratives
- **PANW:** firewall base + Prisma cloud + Cortex XDR; explicit vendor-consolidation pitch
- **CRWD:** Falcon endpoint base expanding into cloud, identity, data, SIEM, and log management
- **ZS:** strong zero-trust and SASE position but must defend against larger suites
- **FTNT:** network/security fabric with stronger SMB and appliance exposure
- **OKTA / TENB / VRNS / S:** stronger point-solution risk unless attach rates and innovation stay high
- **CYBR:** privileged identity leadership with better defensibility than many narrow specialists

### Score each company on
1. **Platform breadth** — how many major control planes it covers
2. **Cross-sell evidence** — module adoption, NRR, customer spend expansion
3. **Replacement risk** — chance a larger suite absorbs its use case
4. **AI leverage** — copilots, automation, SOC workflow gains, detection efficacy
5. **Execution consistency** — history of clean quarters vs disruption/breach/reorg risk

Explicitly answer: **Who is winning the consolidation war, and who is becoming a feature inside someone else’s suite?**

---

## Step 6: Frame the growth drivers

Tie the thesis to structural demand drivers, not just one quarter.

- Expanding attack surface: cloud, remote work, IoT, AI agents
- Regulatory pressure: SEC cyber disclosure, GDPR, sector-specific compliance
- AI-powered threats: higher attack volume raises security urgency
- Government and defense cyber budgets: long-duration demand
- SMB adoption: underpenetrated market for easier-to-deploy offerings
- Cyber insurance requirements: security stack becoming mandatory spend

Then test whether each stock is exposed to the **best budget pools** or to a category at risk of bundling pressure.

---

## Step 7: Run the financial deep dive with yfinance

Use yfinance for market data and statements, then supplement cyber KPIs from filings or web search.

```python
import yfinance as yf
import pandas as pd

TICKER = "CRWD"
t = yf.Ticker(TICKER)
info = t.info
income_a = t.income_stmt
income_q = t.quarterly_income_stmt
cashflow_a = t.cashflow
cashflow_q = t.quarterly_cashflow
balance_a = t.balance_sheet
earnings_est = t.earnings_estimate
revenue_est = t.revenue_estimate
hist = t.history(period="2y", auto_adjust=True)
```

Focus on these outputs because they explain cyber quality better than headline EPS alone:

1. **Revenue growth trend** — check quarterly acceleration/deceleration
2. **Gross margin** — separate software strength from appliance/services mix
3. **Operating leverage** — especially for unprofitable names like S
4. **FCF and FCF margin** — quality of growth and self-funding ability
5. **SBC / revenue** — dilution risk matters in SaaS
6. **Estimate revisions** — premium cyber multiples react hard to revision changes
7. **Balance sheet** — acquisition debt or excess cash can change valuation context

Useful calculations:

```python
# Revenue growth from annual statements
rev = income_a.loc["Total Revenue"] if "Total Revenue" in income_a.index else None
rev_growth = (float(rev.iloc[0]) / float(rev.iloc[1]) - 1) if rev is not None and len(rev) >= 2 else None

# TTM free cash flow margin
ocf = cashflow_q.loc["Operating Cash Flow"].iloc[:4].sum() if "Operating Cash Flow" in cashflow_q.index else None
capex = cashflow_q.loc["Capital Expenditure"].iloc[:4].sum() if "Capital Expenditure" in cashflow_q.index else None
rev_ttm = income_q.loc["Total Revenue"].iloc[:4].sum() if "Total Revenue" in income_q.index else None
fcf = (ocf + capex) if ocf is not None and capex is not None else None
fcf_margin = (fcf / rev_ttm) if fcf is not None and rev_ttm else None

# SBC as % of revenue
sbc = cashflow_a.loc["Stock Based Compensation"].iloc[0] if "Stock Based Compensation" in cashflow_a.index else None
sbc_pct = (sbc / float(rev.iloc[0])) if sbc is not None and rev is not None else None
```

Always say whether the company looks like a **durable compounding platform**, a **profitable specialist**, or a **still-proving growth story**.

---

## Step 8: Run the technical setup and relative strength check

Apply the standard SEPA checklist, but interpret cyber charts with extra respect for **earnings volatility** and **multiple compression risk**.

```python
prices = yf.download([TICKER, "QQQ", "BUG", "HACK"], period="1y", auto_adjust=True)["Close"]
stock = prices[TICKER].dropna()
qqq = prices["QQQ"].dropna()
bug = prices["BUG"].dropna() if "BUG" in prices else None
hack = prices["HACK"].dropna() if "HACK" in prices else None
```

Check:
- price vs 50/150/200-day moving averages
- 200-day slope
- distance from 52-week high and low
- relative strength vs **QQQ** and cyber ETFs **BUG** / **HACK**
- earnings date proximity, because ARR beat/miss reactions can be violent

A cyber stock can look strong on generic momentum but still be a poor entry if it is **too extended into earnings**.

---

## Step 9: Use a SaaS-first valuation framework

Do **not** default to hardware or legacy-security valuation logic. Use recurring-revenue multiples first.

| Metric | Best use case | Why |
|---|---|---|
| **EV / Revenue (NTM)** | High-growth cyber names | Standard for premium software valuation |
| **EV / ARR** | Best when ARR is disclosed | Most direct recurring-revenue lens |
| **P / FCF** | CRWD, PANW, FTNT, mature quality names | Good for cash-generative leaders |
| **Rule of 40** | All names | Quick quality screen |
| **PEG** | Positive-EPS names | Helpful only after earnings quality is established |

Compute enterprise value with yfinance:

```python
price = info.get("currentPrice") or info.get("regularMarketPrice")
shares = info.get("sharesOutstanding")
debt = info.get("totalDebt") or 0
cash = info.get("totalCash") or 0
market_cap = (price * shares) if price and shares else info.get("marketCap")
ev = market_cap + debt - cash if market_cap else None
```

Then compare the stock against:
- its own historical EV/Revenue range
- cyber peer groups by domain
- the premium hierarchy: **platform leaders (CRWD, PANW) > category leaders (ZS, FTNT) > point solutions (S, OKTA, TENB)**

Always ask **why** the company deserves a premium or discount:
- higher ARR growth?
- better NRR?
- stronger FCF?
- wider platform?
- lower consolidation risk?

If ARR is available, prefer **EV/ARR** over P/E. If ARR is unavailable, say that explicitly rather than pretending P/E is the primary cyber metric.

---

## Step 10: Rank the stocks and give a verdict

Rank by the metrics that actually matter in cyber:
- **ARR growth**
- **NRR / expansion quality**
- **platform breadth**
- **FCF generation**
- **valuation discipline**
- **platformization risk**

A simple ranking template works well:

| Factor | Weight |
|---|---:|
| ARR growth / recurring growth quality | 25% |
| NRR / customer expansion | 15% |
| Platform breadth and consolidation edge | 20% |
| FCF margin / Rule of 40 | 20% |
| Valuation attractiveness | 20% |

Classify each stock before the final call:
- **Platform winners:** CRWD, PANW
- **Category specialists:** ZS, FTNT, CYBR
- **At-risk point solutions:** S, OKTA, TENB, sometimes VRNS unless execution clearly improves

For each name, provide:
1. **Category**
2. **Platformization risk** — low / medium / high
3. **Entry zone** — ideally tied to EV/Revenue history and SEPA setup
4. **Verdict** — 🟢 BUY / 🟡 WATCH / 🔴 PASS / ⚪ NEUTRAL

Reason about entries like a SaaS investor:
- prefer pullbacks toward historical median multiples if growth is intact
- avoid chasing parabolic moves into earnings
- be stricter on point solutions because takeout/bundling risk compresses multiples fast

---

## Step 11: Generate the report

Save to one of these files:
- `reports/cybersec-[TICKER]-YYYY-MM-DD.md`
- `reports/cybersec-sector-YYYY-MM-DD.md`

Use this structure:

```markdown
# Cybersecurity Analysis: [TICKER or Sector]
**Date:** YYYY-MM-DD
**Sources:** Yahoo Finance via yfinance; earnings release / investor relations / web search if used
**Verdict:** 🟢 BUY / 🟡 WATCH / 🔴 PASS / ⚪ NEUTRAL

## Executive Summary
- One-sentence thesis
- Why this company wins or loses in cybersecurity
- Key risk

## Market Position
- Security domain
- Platform vs point solution
- Overlap with PANW / CRWD / ZS / Microsoft / others

## Cyber KPIs
| Metric | Value | Comment |
|---|---|---|
| ARR | | |
| ARR growth | | |
| NRR | | |
| RPO | | |
| Gross margin | | |
| FCF margin | | |
| Rule of 40 | | |
| SBC / revenue | | |

## Financial Review
- Revenue growth trend
- Margin profile
- Balance-sheet notes
- Estimate revisions

## Competitive Dynamics
- Platformization assessment
- AI product positioning
- Consolidation risk

## Technical Setup
- SEPA score
- Relative strength vs QQQ and BUG/HACK
- Entry notes

## Valuation
- EV/Revenue
- EV/ARR if available
- P/FCF if relevant
- Historical range vs current

## Risks
- At least 3 company-specific risks

## Verdict
- Final rating
- Why
- What would change the thesis
```

---

## Guardrails

- Always state the **data date**.
- Always flag when **ARR, NRR, or RPO are unavailable**.
- Always calculate or approximate **Rule of 40**.
- Always discuss **platformization** and **consolidation risk**.
- Always check **SBC / revenue** for SaaS names.
- Do not treat FTNT like a pure SaaS business without noting appliance exposure.
- Do not rely on P/E alone for high-growth cyber names.
- Do not ignore Microsoft or bundled-suite competition when assessing moat.
- Never abort the report because one KPI is missing; note the gap and continue.
