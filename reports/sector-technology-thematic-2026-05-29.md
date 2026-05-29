# Thematic Technology Sub-Sector Analysis — 2026-05-29

**Disclaimer:** Research/educational output only. Not financial advice.

## Overview

This report splits the broad NASDAQ Technology sector into **thematic/supply-chain sub-sectors**
instead of standard GICS industry classifications. It maps the AI & semiconductor supply chain
from chip design → equipment → memory → GPU → networking → software.

- **Total stocks analyzed:** 301
- **Thematic groups:** 12
- **Data date:** 2026-05-29 (source: Yahoo Finance via yfinance)

## Thematic Sub-Sector Overview

| # | Sub-Sector | Stocks | Avg Rev Growth | Median Fwd P/E | SEPA Pass | Supply Chain Role |
|---|---|---|---|---|---|---|
| 1 | **AI Infra (GPU/Accelerators)** | 2 | +32.5% | 47.2x | 2/2 | Core compute — GPUs/accelerators for AI training & inference |
| 2 | **AI Software & Platforms** | 3 | +107.9% | -74.3x | 0/3 | AI application layer — platforms, analytics, AI-as-a-service |
| 3 | **Memory & Storage (HBM/NAND/SSD)** | 5 | +31.8% | 27.9x | 5/5 | Memory supply chain — HBM for AI accelerators, NAND/SSD for data centers |
| 4 | **Networking & Interconnect** | 20 | +50.6% | 24.5x | 13/20 | Data center fabric — custom ASICs, optical interconnects, switches |
| 5 | **Semiconductor Equipment** | 17 | +4.1% | 37.8x | 12/17 | Picks & shovels — lithography, etch, deposition, inspection |
| 6 | **Chip Design IP & Analog** | 37 | +80.0% | 37.4x | 25/37 | Foundation — EDA tools (CDNS/SNPS), CPU/mobile IP (ARM), analog chips (ADI, TXN) |
| 7 | **Power & Components** | 16 | +11.7% | 24.0x | 11/16 | Power delivery & packaging — enables higher-wattage AI chips |
| 8 | **Cybersecurity** | 7 | +15.7% | 39.1x | 2/7 | Security infrastructure — endpoint, cloud, network security |
| 9 | **Enterprise & Cloud Software** | 136 | +50.6% | 14.0x | 13/136 | Application software — productivity, analytics, cloud |
| 10 | **Consumer Electronics & Devices** | 14 | +25.4% | 15.0x | 3/14 | Consumer hardware — devices integrating AI capabilities |
| 11 | **IT Services** | 23 | +36.6% | 12.5x | 3/23 | Technology consulting and managed services |
| 12 | **Other Technology** | 21 | +18.3% | 17.6x | 10/21 | Niche/specialty technology companies |

## 🔗 AI Supply Chain Map

```
                          ┌─────────────────────────┐
                          │   AI SOFTWARE/PLATFORMS  │
                          │  PLTR, CRWV, PATH, SOUN │
                          └────────────┬────────────┘
                                       │ runs on
                          ┌────────────▼────────────┐
                          │  AI INFRASTRUCTURE (GPU) │
                          │    NVDA, AMD, INTC       │
                          └──┬──────┬──────┬────────┘
                 needs ──────┤      │      ├────── needs
        ┌───────────────┐    │      │      │    ┌───────────────────┐
        │ MEMORY (HBM)  │◄───┘      │      └───►│ NETWORKING        │
        │ MU,WDC,STX    │           │           │ AVGO,MRVL,CRDO    │
        │ SNDK,SIMO     │           │           │ ALAB,LITE,CSCO    │
        └───────────────┘           │           └───────────────────┘
                          ┌─────────▼───────────┐
                          │  MANUFACTURED BY     │
              ┌───────────┤                      ├───────────┐
              │           └──────────────────────┘           │
   ┌──────────▼──────────┐                      ┌───────────▼─────────┐
   │ SEMI EQUIPMENT      │                      │ CHIP DESIGN IP      │
   │ LRCX,AMAT,KLAC     │                      │ ARM,CDNS,SNPS       │
   │ ASML,NVMI          │                      │ ADI,TXN,QCOM        │
   └─────────────────────┘                      └─────────────────────┘
              │                                             │
              └──────────────┐      ┌───────────────────────┘
                    ┌────────▼──────▼────────┐
                    │  POWER & COMPONENTS    │
                    │  VICR, TTMI            │
                    └────────────────────────┘
```

---

## AI Infra (GPU/Accelerators)

**Supply Chain Context:** Core compute — GPUs/accelerators for AI training & inference. Upstream: chip design IP (ARM), equipment (LRCX/AMAT). Downstream: cloud, enterprise.

- **Stocks:** 2
- **Avg Revenue Growth:** +32.5%
- **Median Fwd P/E:** 47.2x
- **SEPA Pass Rate:** 2/2

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **NVDA** | NVIDIA Corporation | +65.5% | +66.7% | 17.0 | ✅ | 64 |
| 2 | **INTC** | Intel Corporation | +-0.5% | N/A | 77.5 | ✅ | 46 |

**🏆 Theme Leaders:** NVDA

---

## AI Software & Platforms

**Supply Chain Context:** AI application layer — platforms, analytics, AI-as-a-service. Depends on GPU infrastructure. Serves enterprise & government.

- **Stocks:** 3
- **Avg Revenue Growth:** +107.9%
- **Median Fwd P/E:** -74.3x
- **SEPA Pass Rate:** 0/3

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **CRWV** | CoreWeave, Inc. | +167.9% | N/A | -165.5 | ❌ | 84 |
| 2 | **SOUN** | SoundHound AI, Inc. | +99.4% | N/A | -74.3 | ❌ | 84 |
| 3 | **PLTR** | Palantir Technologies Inc. | +56.2% | +231.1% | 75.2 | ❌ | 66 |

---

## Memory & Storage (HBM/NAND/SSD)

**Supply Chain Context:** Memory supply chain — HBM for AI accelerators, NAND/SSD for data centers. Key AI enabler: HBM (MU). Partners with NVDA, AMD.

- **Stocks:** 5
- **Avg Revenue Growth:** +31.8%
- **Median Fwd P/E:** 27.9x
- **SEPA Pass Rate:** 5/5

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **WDC** | Western Digital Corporation | +50.7% | N/A | 30.3 | ✅ | 80 |
| 2 | **STX** | Seagate Technology Holdings PL | +38.9% | N/A | 33.9 | ✅ | 78 |
| 3 | **MU** | Micron Technology, Inc. | +48.9% | +984.3% | 9.2 | ✅ | 67 |
| 4 | **SNDK** | Sandisk Corporation | +10.4% | N/A | 9.5 | ✅ | 58 |
| 5 | **SIMO** | Silicon Motion Technology Corp | +10.2% | +37.9% | 27.9 | ✅ | 38 |

**🏆 Theme Leaders:** WDC, STX, MU

---

## Networking & Interconnect

**Supply Chain Context:** Data center fabric — custom ASICs, optical interconnects, switches. Connects GPU clusters at scale.

- **Stocks:** 20
- **Avg Revenue Growth:** +50.6%
- **Median Fwd P/E:** 24.5x
- **SEPA Pass Rate:** 13/20

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **ONDS** | Ondas Inc | +605.3% | N/A | -237.2 | ✅ | 86 |
| 2 | **CRDO** | Credo Technology Group Holding | +126.3% | N/A | 41.9 | ✅ | 84 |
| 3 | **AAOI** | Applied Optoelectronics, Inc. | +82.8% | N/A | 33.0 | ❌ | 83 |
| 4 | **MRVL** | Marvell Technology, Inc. | +42.1% | N/A | 36.8 | ✅ | 79 |
| 5 | **VISN** | Vistance Networks, Inc. | +39.7% | N/A | 8.8 | ✅ | 78 |
| 6 | **LITE** | Lumentum Holdings Inc. | +21.0% | N/A | 46.2 | ❌ | 70 |
| 7 | **CLFD** | Clearfield, Inc. | +19.6% | N/A | 30.7 | ❌ | 69 |
| 8 | **FEIM** | Frequency Electronics, Inc. | +26.3% | +320.3% | 64.8 | ✅ | 59 |
| 9 | **AVGO** | Broadcom Inc. | +23.9% | +287.8% | 23.7 | ✅ | 57 |
| 10 | **VIAV** | Viavi Solutions Inc. | +8.4% | N/A | 36.5 | ✅ | 55 |
| 11 | **VSAT** | ViaSat, Inc. | +5.5% | N/A | 173.2 | ✅ | 51 |
| 12 | **GILT** | Gilat Satellite Networks Ltd. | +47.9% | +-22.0% | 22.3 | ❌ | 49 |
| 13 | **EXTR** | Extreme Networks, Inc. | +2.0% | N/A | 20.3 | ❌ | 48 |
| 14 | **TSAT** | Telesat Corporation | +-26.8% | N/A | -7.5 | ✅ | 39 |
| 15 | **DGII** | Digi International Inc. | +1.5% | +77.0% | 23.9 | ✅ | 30 |
| 16 | **ERIC** | Ericsson | +-4.5% | +85000.0% | 19.1 | ✅ | 30 |
| 17 | **ZBRA** | Zebra Technologies Corporation | +8.3% | +-19.6% | 11.9 | ❌ | 24 |
| 18 | **CSCO** | Cisco Systems, Inc. | +5.3% | +0.4% | 25.0 | ✅ | 23 |
| 19 | **NTGR** | NETGEAR, Inc. | +3.8% | +-250.0% | 42.6 | ❌ | 13 |
| 20 | **HLIT** | Harmonic Inc. | +-26.2% | +-215.2% | 19.4 | ✅ | 3 |

**🏆 Theme Leaders:** ONDS, CRDO, MRVL, VISN

---

## Semiconductor Equipment

**Supply Chain Context:** Picks & shovels — lithography, etch, deposition, inspection. Benefits from ALL chip demand.

- **Stocks:** 17
- **Avg Revenue Growth:** +4.1%
- **Median Fwd P/E:** 37.8x
- **SEPA Pass Rate:** 12/17

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **KLAC** | KLA Corporation | +23.9% | N/A | 39.0 | ✅ | 72 |
| 2 | **COHU** | Cohu, Inc. | +12.7% | N/A | 36.6 | ✅ | 61 |
| 3 | **ICHR** | Ichor Holdings | +11.6% | N/A | 26.6 | ✅ | 59 |
| 4 | **NVMI** | Nova Ltd. | +31.0% | +38.4% | 39.5 | ✅ | 57 |
| 5 | **LRCX** | Lam Research Corporation | +23.7% | +43.1% | 40.3 | ✅ | 53 |
| 6 | **IPGP** | IPG Photonics Corporation | +2.7% | N/A | 49.5 | ❌ | 49 |
| 7 | **KLIC** | Kulicke and Soffa Industries,  | +-7.4% | N/A | 24.7 | ✅ | 41 |
| 8 | **AXTI** | AXT Inc | +-11.1% | N/A | 138.0 | ❌ | 40 |
| 9 | **ATOM** | Atomera Incorporated | +-51.9% | N/A | -18.7 | ✅ | 38 |
| 10 | **TER** | Teradyne, Inc. | +13.1% | +4.5% | 38.9 | ✅ | 35 |
| 11 | **ACMR** | ACM Research, Inc. | +15.2% | +-10.5% | 38.9 | ✅ | 35 |
| 12 | **CAMT** | Camtek Ltd. | +15.6% | +-57.0% | 37.8 | ❌ | 32 |
| 13 | **PLAB** | Photronics, Inc. | +-2.0% | +9.1% | 14.7 | ❌ | 20 |
| 14 | **FORM** | FormFactor, Inc. | +2.8% | +-22.5% | 45.7 | ❌ | 18 |
| 15 | **ENTG** | Entegris, Inc. | +-1.4% | +-19.7% | 29.7 | ✅ | 15 |
| 16 | **VECO** | Veeco Instruments Inc. | +-7.4% | +-52.0% | 18.6 | ✅ | 8 |
| 17 | **UCTT** | Ultra Clean Holdings, Inc. | +-2.1% | +-869.2% | 22.5 | ✅ | 7 |

**🏆 Theme Leaders:** KLAC, COHU

---

## Chip Design IP & Analog

**Supply Chain Context:** Foundation — EDA tools (CDNS/SNPS), CPU/mobile IP (ARM), analog chips (ADI, TXN). Broad end-markets.

- **Stocks:** 37
- **Avg Revenue Growth:** +80.0%
- **Median Fwd P/E:** 37.4x
- **SEPA Pass Rate:** 25/37

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **POET** | POET Technologies Inc. | +2494.6% | N/A | inf | ❌ | 86 |
| 2 | **CBRS** | Cerebras Systems Inc. | +75.7% | N/A | N/A | ❌ | 83 |
| 3 | **LAES** | SEALSQ Corp | +66.2% | N/A | -23.0 | ❌ | 82 |
| 4 | **SITM** | SiTime Corporation | +61.2% | N/A | 65.0 | ✅ | 81 |
| 5 | **SLAB** | Silicon Laboratories, Inc. | +34.3% | N/A | 52.6 | ✅ | 77 |
| 6 | **LASR** | nLIGHT, Inc. | +31.6% | N/A | 107.2 | ✅ | 76 |
| 7 | **SKYT** | SkyWater Technology, Inc. | +29.2% | N/A | -190.1 | ✅ | 75 |
| 8 | **MXL** | MaxLinear, Inc | +29.7% | N/A | 46.6 | ✅ | 75 |
| 9 | **AIP** | Arteris, Inc. | +22.3% | N/A | 222.5 | ✅ | 71 |
| 10 | **SMTC** | Semtech Corporation | +15.5% | N/A | 39.8 | ✅ | 65 |
| 11 | **RMBS** | Rambus, Inc. | +27.1% | +27.9% | 40.1 | ✅ | 54 |
| 12 | **MCHP** | Microchip Technology Incorpora | +7.1% | N/A | 23.4 | ✅ | 53 |
| 13 | **CEVA** | CEVA, Inc. | +2.5% | N/A | 49.2 | ❌ | 48 |
| 14 | **GFS** | GlobalFoundries Inc. | +0.6% | N/A | 32.0 | ✅ | 47 |
| 15 | **INDI** | indie Semiconductor, Inc. | +0.3% | N/A | 35.0 | ❌ | 46 |
| 16 | **DIOD** | Diodes Incorporated | +13.0% | +50.5% | 21.0 | ✅ | 43 |
| 17 | **GSIT** | GSI Technology, Inc. | +-5.7% | N/A | -17.6 | ❌ | 42 |
| 18 | **MTSI** | MACOM Technology Solutions Hol | +32.6% | +-170.2% | 53.3 | ✅ | 42 |
| 19 | **MPWR** | Monolithic Power Systems, Inc. | +26.4% | +-64.9% | 53.0 | ✅ | 41 |
| 20 | **QUIK** | QuickLogic Corporation | +-29.9% | N/A | 148.4 | ✅ | 38 |
| 21 | **NVTS** | Navitas Semiconductor Corporat | +-44.9% | N/A | -186.8 | ✅ | 38 |
| 22 | **CDNS** | Cadence Design Systems, Inc. | +14.1% | +5.5% | 39.8 | ❌ | 37 |
| 23 | **TXN** | Texas Instruments Incorporated | +13.0% | +4.8% | 33.0 | ✅ | 35 |
| 24 | **QRVO** | Qorvo, Inc. | +-1.1% | +524.1% | 13.4 | ❌ | 32 |
| 25 | **SNPS** | Synopsys, Inc. | +15.1% | +-44.6% | 27.6 | ❌ | 32 |
| 26 | **CRUS** | Cirrus Logic, Inc. | +5.3% | +30.8% | 18.2 | ✅ | 31 |
| 27 | **QCOM** | QUALCOMM Incorporated | +13.7% | +-44.1% | 23.6 | ✅ | 30 |
| 28 | **TSEM** | Tower Semiconductor Ltd. | +9.1% | +4.9% | 44.7 | ✅ | 29 |
| 29 | **SYNA** | Synaptics Incorporated | +12.0% | +-138.6% | 26.6 | ✅ | 25 |
| 30 | **POWI** | Power Integrations, Inc. | +5.9% | +-30.4% | 45.8 | ✅ | 21 |
| 31 | **MRAM** | Everspin Technologies, Inc. | +9.5% | +-175.0% | 59.7 | ❌ | 20 |
| 32 | **NXPI** | NXP Semiconductors N.V. | +-2.7% | +-18.3% | 18.3 | ✅ | 14 |
| 33 | **LSCC** | Lattice Semiconductor Corporat | +2.7% | +-95.5% | 63.6 | ✅ | 14 |
| 34 | **SWKS** | Skyworks Solutions, Inc. | +-2.2% | +-16.5% | 15.5 | ❌ | 14 |
| 35 | **PI** | Impinj, Inc. | +-1.4% | +-126.6% | 53.6 | ❌ | 10 |
| 36 | **HIMX** | Himax Technologies, Inc. | +-8.2% | +-43.0% | 20.2 | ✅ | 9 |
| 37 | **ON** | ON Semiconductor Corporation | +-15.3% | +-92.0% | 28.5 | ✅ | 5 |

**🏆 Theme Leaders:** SITM, SLAB, LASR, SKYT, MXL, AIP, SMTC

---

## Power & Components

**Supply Chain Context:** Power delivery & packaging — enables higher-wattage AI chips. VICR: power modules. TTMI: advanced PCBs.

- **Stocks:** 16
- **Avg Revenue Growth:** +11.7%
- **Median Fwd P/E:** 24.0x
- **SEPA Pass Rate:** 11/16

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **OPTX** | Syntec Optics Holdings, Inc. | N/A | N/A | N/A | ✅ | 87 |
| 2 | **OUST** | Ouster, Inc. | +52.5% | N/A | 1464.5 | ❌ | 81 |
| 3 | **LPTH** | LightPath Technologies, Inc. | +17.3% | N/A | 126.9 | ✅ | 66 |
| 4 | **VICR** | Vicor Corporation | +26.1% | +1764.3% | 58.3 | ✅ | 60 |
| 5 | **BELFB** | Bel Fuse Inc. | +26.3% | +50.5% | 26.4 | ✅ | 55 |
| 6 | **TTMI** | TTM Technologies, Inc. | +19.0% | +211.1% | 32.7 | ✅ | 52 |
| 7 | **LYTS** | LSI Industries Inc. | +22.1% | +-4.8% | 17.6 | ❌ | 42 |
| 8 | **KOPN** | Kopin Corporation | +-23.6% | N/A | -140.8 | ✅ | 39 |
| 9 | **OSIS** | OSI Systems, Inc. | +11.3% | +18.0% | 19.2 | ❌ | 36 |
| 10 | **ALNT** | Allient Inc. | +4.6% | +67.1% | 24.0 | ✅ | 33 |
| 11 | **FLEX** | Flex Ltd. | +8.1% | +10.4% | 22.0 | ✅ | 30 |
| 12 | **PLXS** | Plexus Corp. | +1.8% | +56.1% | 28.3 | ✅ | 30 |
| 13 | **SANM** | Sanmina Corporation | +7.4% | +14.1% | 20.0 | ✅ | 30 |
| 14 | **OLED** | Universal Display Corporation | +0.5% | +9.2% | 18.9 | ❌ | 22 |
| 15 | **LFUS** | Littelfuse, Inc. | +8.9% | +-164.1% | 26.6 | ✅ | 20 |
| 16 | **DAKT** | Daktronics, Inc. | +-7.5% | +-128.4% | 17.4 | ❌ | 6 |

**🏆 Theme Leaders:** OPTX, LPTH, VICR

---

## Cybersecurity

**Supply Chain Context:** Security infrastructure — endpoint, cloud, network security. Recurring revenue, benefits from AI adoption.

- **Stocks:** 7
- **Avg Revenue Growth:** +15.7%
- **Median Fwd P/E:** 39.1x
- **SEPA Pass Rate:** 2/7

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **ZS** | Zscaler, Inc. | +23.3% | N/A | 29.2 | ❌ | 72 |
| 2 | **CRWD** | CrowdStrike Holdings, Inc. | +21.7% | N/A | 115.8 | ✅ | 70 |
| 3 | **VRNS** | Varonis Systems, Inc. | +13.2% | N/A | 87.5 | ❌ | 62 |
| 4 | **TENB** | Tenable Holdings, Inc. | +11.0% | N/A | 12.5 | ❌ | 58 |
| 5 | **OKTA** | Okta, Inc. | +11.8% | +2083.3% | 27.6 | ❌ | 46 |
| 6 | **FTNT** | Fortinet, Inc. | +14.2% | +7.1% | 39.1 | ✅ | 38 |
| 7 | **PANW** | Palo Alto Networks, Inc. | +14.9% | +-56.0% | 68.3 | ❌ | 31 |

**🏆 Theme Leaders:** CRWD

---

## Enterprise & Cloud Software

**Supply Chain Context:** Application software — productivity, analytics, cloud. Some AI beneficiaries, some disruption risk.

- **Stocks:** 136
- **Avg Revenue Growth:** +50.6%
- **Median Fwd P/E:** 14.0x
- **SEPA Pass Rate:** 13/136

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **ZSQR** | Z Squared Inc. | N/A | N/A | N/A | ❌ | 87 |
| 2 | **NAVN** | Navan, Inc. | N/A | N/A | 95.2 | ❌ | 87 |
| 3 | **RZLV** | Rezolve AI PLC | +2224.2% | N/A | N/A | ❌ | 86 |
| 4 | **DVLT** | Datavault AI Inc. | +1361.8% | N/A | N/A | ❌ | 86 |
| 5 | **BRUN** | Boost Run Inc. | +238.8% | N/A | N/A | ✅ | 85 |
| 6 | **XNDU** | Xanadu Quantum Technologies Li | +190.6% | N/A | -13.7 | ❌ | 85 |
| 7 | **HQ** | Horizon Quantum Holdings Ltd. | +599.5% | N/A | N/A | ❌ | 85 |
| 8 | **DUOT** | Duos Technologies Group, Inc. | +271.2% | N/A | 54.9 | ❌ | 85 |
| 9 | **AIOT** | PowerFleet, Inc. | +171.1% | N/A | 19.2 | ❌ | 85 |
| 10 | **WRD** | WERIDE INC. | +89.6% | N/A | -16.2 | ❌ | 84 |
| 11 | **BTDR** | Bitdeer Technologies Group | +77.3% | N/A | -86.4 | ❌ | 83 |
| 12 | **NUAI** | New Era Energy & Digital, Inc. | +66.2% | N/A | -4.5 | ❌ | 82 |
| 13 | **PICS** | PicS N.V. | +65.0% | N/A | 3.2 | ❌ | 81 |
| 14 | **TLS** | Telos Corporation | +52.2% | N/A | 18.2 | ❌ | 80 |
| 15 | **BULL** | Webull Corporation | +46.3% | N/A | 21.4 | ❌ | 79 |
| 16 | **DLO** | DLocal Limited | +46.6% | N/A | 10.7 | ❌ | 79 |
| 17 | **PTRN** | Pattern Group Inc. - Series A | +39.3% | N/A | 26.7 | ❌ | 78 |
| 18 | **PAYS** | Paysign, Inc. | +40.5% | N/A | 16.5 | ❌ | 78 |
| 19 | **LIF** | Life360, Inc. | +31.8% | N/A | 25.9 | ❌ | 77 |
| 20 | **GRRR** | Gorilla Technology Group Inc. | +35.7% | N/A | 7.0 | ❌ | 77 |
| 21 | **NTSK** | Netskope, Inc. | +31.7% | N/A | 1274.6 | ❌ | 77 |
| 22 | **CHYM** | Chime Financial, Inc. | +30.7% | N/A | 16.3 | ❌ | 76 |
| 23 | **SHOP** | Shopify Inc. | +30.1% | N/A | 50.6 | ❌ | 76 |
| 24 | **GEN** | Gen Digital Inc. | +27.1% | N/A | 7.6 | ❌ | 75 |
| 25 | **RELY** | Remitly Global, Inc. | +29.4% | N/A | 12.2 | ❌ | 75 |
| 26 | **AVPT** | AvePoint, Inc. | +26.9% | N/A | 21.1 | ❌ | 74 |
| 27 | **PGY** | Pagaya Technologies Ltd. | +25.6% | N/A | 4.0 | ❌ | 73 |
| 28 | **GTLB** | GitLab Inc. | +25.8% | N/A | 30.4 | ❌ | 73 |
| 29 | **SAIL** | SailPoint, Inc. | +24.4% | N/A | 45.5 | ❌ | 73 |
| 30 | **BRZE** | Braze, Inc. | +24.4% | N/A | 25.1 | ❌ | 73 |
| 31 | **TTAN** | ServiceTitan, Inc. | +24.5% | N/A | 42.9 | ❌ | 73 |
| 32 | **FROG** | JFrog Ltd. | +24.1% | N/A | 68.0 | ❌ | 72 |
| 33 | **MDB** | MongoDB, Inc. | +22.8% | N/A | 42.2 | ❌ | 71 |
| 34 | **KC** | Kingsoft Cloud Holdings Limite | +22.8% | N/A | -102.7 | ❌ | 71 |
| 35 | **MQ** | Marqeta, Inc. | +23.3% | N/A | 39.4 | ❌ | 71 |
| 36 | **GRAB** | Grab Holdings Limited | +20.5% | N/A | 25.6 | ❌ | 70 |
| 37 | **TEAM** | Atlassian Corporation | +19.7% | N/A | 16.4 | ❌ | 69 |
| 38 | **CLBT** | Cellebrite DI Ltd. | +18.6% | N/A | 21.3 | ❌ | 68 |
| 39 | **PAYP** | PayPay Corporation - American  | +17.8% | N/A | 25.8 | ❌ | 67 |
| 40 | **NTNX** | Nutanix, Inc. | +18.1% | N/A | 23.8 | ❌ | 67 |
| 41 | **APPN** | Appian Corporation | +17.8% | N/A | 18.0 | ❌ | 67 |
| 42 | **XNET** | Xunlei Limited | +42.5% | +87071.1% | N/A | ❌ | 66 |
| 43 | **INTA** | Intapp, Inc. | +17.1% | N/A | 14.0 | ❌ | 66 |
| 44 | **DAVE** | Dave Inc. | +59.7% | +222.9% | 13.7 | ✅ | 66 |
| 45 | **LSAK** | Lesaka Technologies, Inc. | +16.9% | N/A | 10.4 | ❌ | 66 |
| 46 | **FRSH** | Freshworks Inc. | +16.4% | N/A | 11.7 | ❌ | 65 |
| 47 | **STNE** | StoneCo Ltd. | +16.0% | N/A | 4.5 | ❌ | 65 |
| 48 | **FSLY** | Fastly, Inc. | +14.8% | N/A | 44.4 | ❌ | 64 |
| 49 | **AMPL** | Amplitude, Inc. | +14.7% | N/A | 54.5 | ❌ | 64 |
| 50 | **APPS** | Digital Turbine, Inc. | +15.2% | N/A | 8.1 | ❌ | 64 |
| 51 | **PAYO** | Payoneer Global Inc. | +13.9% | N/A | 14.0 | ❌ | 63 |
| 52 | **PCTY** | Paylocity Holding Corporation | +13.7% | N/A | 13.1 | ❌ | 63 |
| 53 | **BLZE** | Backblaze, Inc. | +14.3% | N/A | 48.4 | ❌ | 63 |
| 54 | **DUOL** | Duolingo, Inc. | +38.7% | +334.8% | 13.8 | ❌ | 63 |
| 55 | **CGNT** | Cognyte Software Ltd. | +14.1% | N/A | 14.5 | ✅ | 63 |
| 56 | **SPT** | Sprout Social, Inc | +12.7% | N/A | 6.0 | ❌ | 61 |
| 57 | **VERX** | Vertex, Inc. | +12.2% | N/A | 12.6 | ❌ | 61 |
| 58 | **FLYW** | Flywire Corporation - Voting | +26.6% | +450.0% | 12.9 | ✅ | 60 |
| 59 | **MNDY** | monday.com Ltd. | +26.7% | +261.3% | 15.1 | ❌ | 59 |
| 60 | **FIVN** | Five9, Inc. | +10.3% | N/A | 6.3 | ❌ | 57 |
| 61 | **NCNO** | nCino, Inc. | +10.0% | N/A | 10.4 | ❌ | 57 |
| 62 | **PRTH** | Priority Technology Holdings,  | +8.3% | N/A | 5.3 | ❌ | 55 |
| 63 | **KSPI** | Joint Stock Company Kaspi.kz - | +59.8% | +3.0% | 0.0 | ❌ | 54 |
| 64 | **PTC** | PTC Inc. | +19.2% | +94.9% | 15.8 | ❌ | 52 |
| 65 | **SVCO** | Silvaco Group, Inc. | +5.7% | N/A | 34.0 | ✅ | 52 |
| 66 | **DSP** | Viant Technology Inc. | +19.0% | +157.1% | 14.8 | ❌ | 52 |
| 67 | **RDVT** | Red Violet, Inc. | +20.0% | +82.0% | 35.6 | ❌ | 52 |
| 68 | **EVCM** | EverCommerce Inc. | +4.8% | N/A | 14.8 | ❌ | 51 |
| 69 | **PEGA** | Pegasystems Inc. | +16.6% | +283.8% | 11.4 | ❌ | 51 |
| 70 | **PRGS** | Progress Software Corporation | +29.8% | +7.8% | 5.2 | ❌ | 50 |
| 71 | **SRAD** | Sportradar Group AG | +16.6% | +210.0% | 15.1 | ❌ | 50 |
| 72 | **NTCT** | NetScout Systems, Inc. | +4.5% | N/A | 14.9 | ✅ | 50 |
| 73 | **MSTR** | Strategy Inc | +3.0% | N/A | 34.7 | ❌ | 49 |
| 74 | **BAND** | Bandwidth Inc. | +0.7% | N/A | 26.6 | ✅ | 47 |
| 75 | **SABR** | Sabre Corporation | +1.0% | N/A | 11.9 | ❌ | 47 |
| 76 | **RBBN** | Ribbon Communications Inc. | +1.3% | N/A | 15.3 | ❌ | 47 |
| 77 | **DBX** | Dropbox, Inc. | +-1.1% | N/A | 7.8 | ❌ | 46 |
| 78 | **SPSC** | SPS Commerce, Inc. | +17.8% | +20.6% | 10.5 | ❌ | 46 |
| 79 | **RPAY** | Repay Holdings Corporation | +-1.2% | N/A | 4.0 | ❌ | 45 |
| 80 | **RMNI** | Rimini Street, Inc. | +-1.7% | N/A | 7.4 | ❌ | 45 |
| 81 | **RXT** | Rackspace Technology, Inc. | +-1.9% | N/A | 91.0 | ❌ | 45 |
| 82 | **INTU** | Intuit Inc. | +15.6% | +31.1% | 11.9 | ❌ | 45 |
| 83 | **BLKB** | Blackbaud, Inc. | +-2.3% | N/A | 5.2 | ❌ | 44 |
| 84 | **DDOG** | Datadog, Inc. | +27.7% | +-40.4% | 83.9 | ✅ | 43 |
| 85 | **LYFT** | Lyft, Inc. | +9.2% | +11250.0% | 6.8 | ❌ | 43 |
| 86 | **WDAY** | Workday, Inc. | +13.1% | +32.8% | 11.1 | ❌ | 42 |
| 87 | **SWMR** | Swarmer, Inc | +-5.9% | N/A | 191.7 | ❌ | 42 |
| 88 | **DCBO** | Docebo Inc. | +11.9% | +48.8% | 9.0 | ❌ | 41 |
| 89 | **MSFT** | Microsoft Corporation | +14.9% | +15.6% | 23.0 | ❌ | 41 |
| 90 | **RDWR** | Radware Ltd. | +9.8% | +221.4% | 22.5 | ❌ | 41 |
| 91 | **OTEX** | Open Text Corporation | +-10.4% | N/A | 5.3 | ❌ | 40 |
| 92 | **DMRC** | Digimarc Corporation | +-11.7% | N/A | -41.6 | ❌ | 40 |
| 93 | **CVLT** | Commvault Systems, Inc. | +18.9% | +-6.0% | 18.9 | ❌ | 39 |
| 94 | **NN** | NextNav Inc. | +-19.3% | N/A | -28.5 | ✅ | 39 |
| 95 | **CURR** | Currenc Group Inc. | +-18.6% | N/A | -13.0 | ❌ | 39 |
| 96 | **CRNC** | Cerence Inc. | +-24.0% | N/A | 15.4 | ❌ | 39 |
| 97 | **PDYN** | Palladyne AI Corp. | +-32.6% | N/A | -11.4 | ❌ | 38 |
| 98 | **APPF** | AppFolio, Inc. | +19.7% | +-30.1% | 19.4 | ❌ | 38 |
| 99 | **CORZ** | Core Scientific, Inc. | +-37.5% | N/A | 85.2 | ✅ | 38 |
| 100 | **KDK** | Kodiak AI, Inc. | +-74.6% | N/A | -11.0 | ❌ | 37 |
| 101 | **BTQ** | BTQ Technologies Corp. | +-52.7% | N/A | -317.6 | ❌ | 37 |
| 102 | **BSY** | Bentley Systems, Incorporated | +11.0% | +18.1% | 20.5 | ❌ | 36 |
| 103 | **PDFS** | PDF Solutions, Inc. | +22.0% | +-120.0% | 30.9 | ✅ | 36 |
| 104 | **DSGX** | The Descartes Systems Group In | +12.0% | +14.0% | 22.5 | ❌ | 36 |
| 105 | **GTM** | ZoomInfo Technologies Inc. | +2.9% | +375.0% | 3.0 | ❌ | 35 |
| 106 | **NICE** | NICE Ltd | +7.7% | +43.0% | 7.2 | ❌ | 35 |
| 107 | **GCT** | GigaCloud Technology Inc | +11.1% | +17.7% | 7.4 | ❌ | 35 |
| 108 | **FFIV** | F5, Inc. | +9.7% | +23.6% | 22.0 | ❌ | 35 |
| 109 | **MITK** | Mitek Systems, Inc. | +4.4% | +171.4% | 14.0 | ✅ | 34 |
| 110 | **QLYS** | Qualys, Inc. | +10.1% | +17.0% | 12.7 | ❌ | 34 |
| 111 | **ROP** | Roper Technologies, Inc. | +12.3% | +-1.0% | 13.5 | ❌ | 33 |
| 112 | **ZM** | Zoom Communications, Inc. | +4.4% | +92.5% | 16.2 | ✅ | 33 |
| 113 | **WLTH** | Wealthfront Corporation | +18.2% | +-170.9% | 15.1 | ❌ | 32 |
| 114 | **CHKP** | Check Point Software Technolog | +6.3% | +29.0% | 11.7 | ❌ | 32 |
| 115 | **NTAP** | NetApp, Inc. | +4.9% | +22.5% | 21.4 | ❌ | 30 |
| 116 | **WIX** | Wix.com Ltd. | +13.2% | +-62.7% | 7.5 | ❌ | 29 |
| 117 | **OCTVV** | Octave Intelligence plc Class  | +4.1% | +26.7% | 13.4 | ❌ | 29 |
| 118 | **VRSN** | VeriSign, Inc. | +6.4% | +10.1% | 26.7 | ❌ | 28 |
| 119 | **SSNC** | SS&C Technologies Holdings, In | +6.6% | +5.0% | 8.9 | ❌ | 27 |
| 120 | **EEFT** | Euronet Worldwide, Inc. | +6.4% | +6.0% | 6.0 | ❌ | 27 |
| 121 | **OSPN** | OneSpan Inc. | +0.0% | +28.8% | 10.7 | ❌ | 26 |
| 122 | **IIIV** | i3 Verticals, Inc. | +11.5% | +-84.9% | 16.1 | ❌ | 25 |
| 123 | **CCC** | CCC Intelligent Solutions Hold | +11.9% | +-100.0% | 9.0 | ❌ | 25 |
| 124 | **PAYX** | Paychex, Inc. | +5.6% | +-1.9% | 16.4 | ❌ | 24 |
| 125 | **UPBD** | Upbound Group, Inc. | +8.7% | +-43.4% | 4.0 | ❌ | 23 |
| 126 | **MANH** | Manhattan Associates, Inc. | +3.7% | +2.6% | 24.7 | ❌ | 22 |
| 127 | **DOCU** | DocuSign, Inc. | +8.2% | +-70.9% | 10.2 | ❌ | 21 |
| 128 | **BL** | BlackLine, Inc. | +7.2% | +-73.1% | 10.2 | ❌ | 20 |
| 129 | **RPD** | Rapid7, Inc. | +1.9% | +-10.0% | 5.1 | ❌ | 19 |
| 130 | **DOX** | Amdocs Limited | +-9.4% | +18.8% | 7.7 | ❌ | 18 |
| 131 | **CCSI** | Consensus Cloud Solutions, Inc | +-0.2% | +-5.8% | 5.4 | ❌ | 17 |
| 132 | **IDCC** | InterDigital, Inc. | +-4.0% | +-2.2% | 22.4 | ❌ | 14 |
| 133 | **PLUS** | ePlus inc. | +-7.0% | +-6.5% | 11.8 | ❌ | 12 |
| 134 | **IMXI** | International Money Express, I | +-7.7% | +-39.7% | 8.4 | ❌ | 9 |
| 135 | **PUBM** | PubMatic, Inc. | +-2.9% | +-234.8% | 23.7 | ❌ | 7 |
| 136 | **SUPX** | SuperX AI Technology Limited | +-52.7% | +-2631.2% | N/A | ❌ | 0 |

**🏆 Theme Leaders:** BRUN, DAVE, CGNT, FLYW

---

## Consumer Electronics & Devices

**Supply Chain Context:** Consumer hardware — devices integrating AI capabilities.

- **Stocks:** 14
- **Avg Revenue Growth:** +25.4%
- **Median Fwd P/E:** 15.0x
- **SEPA Pass Rate:** 3/14

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **BRAI** | Braiin Limited | N/A | N/A | N/A | ❌ | 87 |
| 2 | **CAN** | Canaan Inc. | +96.7% | N/A | -1.8 | ❌ | 84 |
| 3 | **NNDM** | Nano Dimension Ltd. | +77.3% | N/A | 175.9 | ❌ | 83 |
| 4 | **QUBT** | Quantum Computing Inc. | +82.8% | N/A | -54.6 | ❌ | 83 |
| 5 | **OSS** | One Stop Systems, Inc. | +31.2% | N/A | 158.5 | ✅ | 76 |
| 6 | **CRSR** | Corsair Gaming, Inc. | +11.9% | N/A | 15.4 | ❌ | 60 |
| 7 | **VELO** | Velo3D, Inc. | +12.1% | N/A | N/A | ✅ | 60 |
| 8 | **VUZI** | Vuzix Corporation | +9.1% | N/A | -10.9 | ✅ | 56 |
| 9 | **SMCI** | Super Micro Computer, Inc. | +46.6% | +-16.4% | 14.5 | ❌ | 50 |
| 10 | **SSYS** | Stratasys, Ltd. | +-3.7% | N/A | 57.4 | ❌ | 43 |
| 11 | **SONO** | Sonos, Inc. | +-4.9% | N/A | 14.6 | ❌ | 42 |
| 12 | **RGTI** | Rigetti Computing, Inc. | +-34.3% | N/A | -123.4 | ❌ | 38 |
| 13 | **LOGI** | Logitech International S.A. -  | +6.3% | +16.2% | 19.5 | ❌ | 29 |
| 14 | **CRCT** | Cricut, Inc. | +-0.5% | +20.7% | 22.1 | ❌ | 24 |

**🏆 Theme Leaders:** OSS, VELO

---

## IT Services

**Supply Chain Context:** Technology consulting and managed services.

- **Stocks:** 23
- **Avg Revenue Growth:** +36.6%
- **Median Fwd P/E:** 12.5x
- **SEPA Pass Rate:** 3/23

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **CHRN** | ChronoScale Corporation | N/A | N/A | N/A | ✅ | 87 |
| 2 | **SHAZ** | SharonAI Holdings, Inc. | +257.4% | N/A | 22.7 | ❌ | 85 |
| 3 | **KEEL** | Keel Infrastructure Corp. | +72.0% | N/A | -82.8 | ✅ | 83 |
| 4 | **TTGT** | TechTarget, Inc. | +70.9% | N/A | 5.5 | ❌ | 82 |
| 5 | **TSSI** | TSS, Inc. | +65.9% | N/A | 63.6 | ❌ | 82 |
| 6 | **CIFR** | Cipher Digital Inc. | +48.0% | N/A | 34.7 | ✅ | 80 |
| 7 | **PONY** | Pony AI Inc. | +20.0% | N/A | -16.8 | ❌ | 69 |
| 8 | **PENG** | Penguin Solutions, Inc. | +16.9% | N/A | 22.2 | ❌ | 66 |
| 9 | **INOD** | Innodata Inc. | +47.6% | +3.4% | 50.8 | ❌ | 53 |
| 10 | **TASK** | TaskUs, Inc. | +19.0% | +120.0% | 4.1 | ❌ | 52 |
| 11 | **GDYN** | Grid Dynamics Holdings, Inc. | +17.5% | +120.0% | 13.3 | ❌ | 50 |
| 12 | **VRRM** | Verra Mobility Corporation | +11.4% | +347.4% | 4.2 | ❌ | 45 |
| 13 | **WYFI** | WhiteFiber, Inc. | +66.2% | +-2173.7% | 56.7 | ❌ | 45 |
| 14 | **WSE** | Wise Group plc | +17.5% | +17.8% | 23.1 | ❌ | 44 |
| 15 | **EXLS** | ExlService Holdings, Inc. | +13.6% | +27.3% | 11.6 | ❌ | 42 |
| 16 | **IBEX** | IBEX Limited | +9.8% | +28.3% | 8.9 | ❌ | 36 |
| 17 | **VNET** | VNET Group, Inc. | +20.5% | +-900.0% | 24.6 | ❌ | 33 |
| 18 | **JKHY** | Jack Henry & Associates, Inc. | +7.2% | +19.3% | 19.3 | ❌ | 32 |
| 19 | **CTSH** | Cognizant Technology Solutions | +7.0% | +1.1% | 8.8 | ❌ | 26 |
| 20 | **CDW** | CDW Corporation | +6.8% | +1.4% | 10.6 | ❌ | 26 |
| 21 | **GDS** | GDS Holdings Limited | +10.8% | +-76.0% | 222.1 | ❌ | 24 |
| 22 | **SAIC** | Science Applications Internati | +-2.9% | +7.4% | 9.7 | ❌ | 18 |
| 23 | **CNXC** | Concentrix Corporation | +2.2% | +-648.8% | 2.1 | ❌ | 11 |

**🏆 Theme Leaders:** CHRN, KEEL, CIFR

---

## Other Technology

**Supply Chain Context:** Niche/specialty technology companies.

- **Stocks:** 21
- **Avg Revenue Growth:** +18.3%
- **Median Fwd P/E:** 17.6x
- **SEPA Pass Rate:** 10/21

| Rank | Ticker | Company | Rev Growth | EPS Growth | Fwd P/E | SEPA | Score |
|---|---|---|---|---|---|---|---|
| 1 | **RUN** | Sunrun Inc. | +45.1% | N/A | 20.6 | ❌ | 79 |
| 2 | **ARRY** | Array Technologies, Inc. | +40.2% | N/A | 9.9 | ❌ | 78 |
| 3 | **SEDG** | SolarEdge Technologies, Inc. | +31.4% | N/A | 48.6 | ✅ | 76 |
| 4 | **NXT** | Nextpower Inc. | +20.3% | N/A | 27.7 | ✅ | 70 |
| 5 | **MLAB** | Mesa Laboratories, Inc. | +11.5% | N/A | 18.5 | ✅ | 59 |
| 6 | **TOYO** | TOYO Co., Ltd | +141.5% | +3.7% | 3.7 | ✅ | 58 |
| 7 | **CLMB** | Climb Global Solutions, Inc. | +40.1% | +14.3% | 11.9 | ❌ | 54 |
| 8 | **SHLS** | Shoals Technologies Group, Inc | +19.1% | +42.9% | 23.7 | ❌ | 50 |
| 9 | **FSLR** | First Solar, Inc. | +24.1% | +18.2% | 12.8 | ❌ | 50 |
| 10 | **ENPH** | Enphase Energy, Inc. | +10.7% | +72.0% | 27.9 | ✅ | 40 |
| 11 | **MKSI** | MKS Inc. | +9.6% | +55.5% | 21.4 | ✅ | 38 |
| 12 | **CGNX** | Cognex Corporation | +8.7% | +9.7% | 36.8 | ✅ | 31 |
| 13 | **ITRN** | Ituran Location and Control Lt | +6.8% | +8.1% | 17.6 | ✅ | 28 |
| 14 | **FISV** | Fiserv, Inc. | +3.6% | +17.8% | 6.3 | ❌ | 27 |
| 15 | **ITRI** | Itron, Inc. | +-3.0% | +25.5% | 12.4 | ❌ | 22 |
| 16 | **NOVT** | Novanta Inc. | +3.3% | +-16.9% | 37.8 | ✅ | 19 |
| 17 | **SCSC** | ScanSource, Inc. | +-6.7% | +-2.0% | 10.5 | ❌ | 13 |
| 18 | **NSIT** | Insight Enterprises, Inc. | +-5.2% | +-25.8% | 8.8 | ❌ | 11 |
| 19 | **TRMB** | Trimble Inc. | +-2.6% | +-71.1% | 13.6 | ❌ | 10 |
| 20 | **AVT** | Avnet, Inc. | +-6.6% | +-49.4% | 11.0 | ✅ | 9 |
| 21 | **CSIQ** | Canadian Solar Inc. | +-6.6% | +-563.0% | 23.3 | ❌ | 5 |

**🏆 Theme Leaders:** SEDG, NXT

---

## Cross-Theme Analysis: Where Is the Growth?

### Revenue Growth Ranking

| Rank | Sub-Sector | Avg Rev Growth | Median Fwd P/E | Growth/PE Ratio |
|---|---|---|---|---|
| 1 | AI Software & Platforms | +107.9% | -74.3x | N/A |
| 2 | Chip Design IP & Analog | +80.0% | 37.4x | 2.14 |
| 3 | Networking & Interconnect | +50.6% | 24.5x | 2.07 |
| 4 | Enterprise & Cloud Software | +50.6% | 14.0x | 3.63 |
| 5 | IT Services | +36.6% | 12.5x | 2.93 |
| 6 | AI Infra (GPU/Accelerators) | +32.5% | 47.2x | 0.69 |
| 7 | Memory & Storage (HBM/NAND/SSD) | +31.8% | 27.9x | 1.14 |
| 8 | Consumer Electronics & Devices | +25.4% | 15.0x | 1.69 |
| 9 | Other Technology | +18.3% | 17.6x | 1.04 |
| 10 | Cybersecurity | +15.7% | 39.1x | 0.40 |
| 11 | Power & Components | +11.7% | 24.0x | 0.48 |
| 12 | Semiconductor Equipment | +4.1% | 37.8x | 0.11 |

> **Growth/PE Ratio** = Avg Rev Growth % ÷ Median Fwd P/E. Higher = better growth-for-valuation.

## 💡 Key Thematic Insights

1. **Fastest Growth:** AI Software & Platforms (+107.9% avg rev growth)
2. **Strongest Technicals:** AI Infra (GPU/Accelerators) (2/2 SEPA pass)
3. **Cheapest Valuation:** IT Services (12.5x median fwd P/E)

## AI Supply Chain Investment Thesis

The AI trade is a **layered supply chain** — each layer has different growth, margins, and cycle timing:

| Layer | Position | AI Cycle Phase | Key Risk |
|---|---|---|---|
| GPU/Accelerators | Core compute | Mid-cycle (demand >> supply) | Commoditization, custom ASIC shift |
| Memory (HBM) | Capacity enabler | Early-mid (HBM shortage) | Oversupply in commodity DRAM/NAND |
| Networking | Scale-out fabric | Early cycle (ramping) | Customer concentration (hyperscalers) |
| Semi Equipment | Picks & shovels | Steady (capex cycle) | Order cancellations if capex slows |
| Chip Design IP | Foundation | Mature (always needed) | Slower growth, less direct AI leverage |
| AI Software | Application layer | Very early (pre-monetization) | Revenue model validation, competition |
| Power/Components | Infrastructure | Early (power = bottleneck) | Small caps, concentration risk |

---

*Report generated on 2026-05-29. Data source: Yahoo Finance via yfinance v1.4.0.*

*All outputs are for research and informational purposes only — not financial advice.*