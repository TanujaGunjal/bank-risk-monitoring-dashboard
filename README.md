# Bank Risk Health Monitoring Dashboard

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-2.x-150458?logo=pandas&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-Dashboard-F2C811?logo=powerbi&logoColor=black)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)
![License](https://img.shields.io/badge/License-MIT-blue)

An end-to-end Python pipeline that ingests public financial disclosures for Indian banks, computes a weighted composite Risk Health Score, applies Basel III–referenced RAG (Red / Amber / Green) flags, and exports a clean dataset to Power BI for executive reporting.

**Covers:** Capital Adequacy · Asset Quality (NPA) · Liquidity (LCR) · Net Interest Margin  
**Banks:** HDFC Bank · ICICI Bank · State Bank of India  
**Period:** FY2021 – FY2025 (standalone, April–March basis)

---

## Dashboard Preview

### Executive Overview — Health Score & RAG Status (FY2025)
![Executive Overview](screenshots/executive_overview.png)

### Risk Monitoring & Trend Analysis
![Trend Analysis](screenshots/trend_analysis.png)

---

## Table of Contents

- [Problem Statement](#problem-statement)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Methodology](#methodology)
- [Key Results](#key-results)
- [Repository Structure](#repository-structure)
- [Quick Start](#quick-start)
- [Dashboard Structure](#dashboard-structure)
- [Limitations & Design Decisions](#limitations--design-decisions)
- [Author](#author)

---

## Problem Statement

Risk teams in banking monitor a small set of regulatory ratios — Capital Adequacy Ratio (CAR), Non-Performing Asset ratios (NPA), and Liquidity Coverage Ratio (LCR) — continuously across peer institutions. Doing this manually (copy-paste from annual reports → spreadsheet → chart rebuild) is slow, error-prone, and not reproducible.

**This project replaces that manual process with a fully automated, auditable pipeline:**

- Raw sourced figures in → validated, scored, flagged data out
- Every data point is traceable to a named source
- The pipeline prints an explicit checklist of any unverified fields at runtime — it cannot silently pass bad data

---

## Architecture

```
bank_data.csv
(raw public figures, source-tagged per cell)
        │
        ▼
risk_pipeline.py  ──  pandas
  ├── validate()         Range checks · missing values · UNVERIFIED field detection
  ├── normalize()        Min-max scaling → 0–100 per metric (relative to sample)
  ├── Health Score       Weighted composite: CAR 43.75% | GNPA 25% | NNPA 18.75% | LCR 12.5%
  ├── rag_status()       Overall Green / Amber / Red (absolute + relative distinction)
  ├── flag_metric()      Per-metric Basel III–referenced threshold flags
  ├── YoY diff           CAR · NPA · LCR · Health Score year-over-year change
  └── build_commentary() Auto-generated "what / so what" text per bank per year
        │
        ▼
bank_risk_processed.csv     ← 25 clean columns, Power BI ready
latest_year_summary.csv     ← executive snapshot (FY2025 only)
        │
        ▼
Power BI Dashboard
  ├── Page 1 — Executive Overview
  ├── Page 2 — Trend Analysis
  └── Page 3 — Bank Drill-Down
```

---

## Tech Stack

| Layer | Tool | Purpose |
|---|---|---|
| Language | Python 3.10+ | Pipeline logic |
| Data | pandas | Ingestion, transformation, export |
| Validation | Custom `validate()` + `list_unverified_fields()` | Runtime data quality checks |
| Scoring | Min-max normalization + weighted sum | Composite Health Score |
| RAG Logic | `flag_metric()` + `rag_status()` | Per-metric and overall status |
| Reporting | Power BI Desktop | 3-page interactive dashboard |
| Data Format | CSV | Structured input/output (source-tagged) |
| Version Control | Git + GitHub | Full commit history |

---

## Methodology

### Composite Health Score

The Health Score is a **self-defined, illustrative composite monitoring score** — not a regulatory rating.

| Metric | Weight | Direction | Rationale |
|---|---|---|---|
| Capital Adequacy Ratio (CAR) | **43.75%** | Higher = better | Primary solvency indicator; Basel III minimum 11.5% (RBI) |
| Gross NPA % | **25.00%** | Lower = better | Primary credit risk / asset quality signal |
| Net NPA % | **18.75%** | Lower = better | Provisioning adequacy; uncovered stressed exposure |
| Liquidity Coverage Ratio (LCR) | **12.50%** | Higher = better | 30-day stress liquidity buffer; Basel III minimum 100% |
| NIM | **Excluded** | — | Three different reporting bases across banks; not cross-comparable |

> Weights sum exactly to 1.0. Each metric is min-max normalised to 0–100 relative to the peer group before weighting. The rescaling and the assertion `abs(sum(WEIGHTS) - 1.0) < 0.005` are verified in code.

### RAG Thresholds (Absolute, per metric)

| Metric | 🟢 Green | 🟡 Amber | 🔴 Red | Source |
|---|---|---|---|---|
| CAR | ≥ 13.0% | 11.5%–13.0% | < 11.5% | RBI Basel III guidelines |
| CET1 | ≥ 9.5% | 8.0%–9.5% | < 8.0% | Basel III Tier 1 minimum |
| LCR | ≥ 110% | 100%–110% | < 100% | Basel III LCR standard |
| Gross NPA | ≤ 2.0% | 2.0%–4.0% | > 4.0% | Industry watch-level |
| Net NPA | ≤ 0.7% | 0.7%–1.5% | > 1.5% | Industry watch-level |

> **Relative vs. Absolute Red:** The pipeline explicitly distinguishes a bank that breaches a regulatory floor (absolute Red) from one that simply scores lowest in the peer sample (relative Red). Auto-generated commentary in `latest_year_summary.csv` states which case applies per bank.

### NIM Handling

NIM is intentionally excluded from the composite score. Reporting bases differ across banks:

| Bank | NIM Basis |
|---|---|
| HDFC Bank | Total assets |
| ICICI Bank | Interest-earning assets |
| SBI | Domestic operations (FY2025); unconfirmed for FY2021–24 |

Cross-bank NIM comparisons using different denominators are not equivalent. NIM is retained in the output as a `NIM_Basis`-tagged informational column for same-bank trend analysis only.

---

## Key Results

### FY2025 Snapshot

| Bank | CAR | Gross NPA | LCR | Health Score | Status |
|---|---|---|---|---|---|
| HDFC Bank | 19.6% | 1.33% | 119% | **87.3 / 100** | 🟢 Green |
| ICICI Bank | 16.55% | 1.67% | 123% | **63.9 / 100** | 🟡 Amber |
| SBI | 14.25% | 1.82% | 120% | **43.3 / 100** | 🔴 Red* |

> *SBI's Red is a **relative peer-group result** — no individual metric breaches its regulatory floor. CAR (14.25%) is above the 11.5% RBI minimum; LCR (120%) is above the 100% Basel floor. Commentary in the output file explicitly states this.

### Five-Year Health Score Trajectory

| Bank | FY2021 | FY2022 | FY2023 | FY2024 | FY2025 | Δ (5yr) |
|---|---|---|---|---|---|---|
| HDFC Bank | 88.2 | 82.0 | 86.5 | 81.5 | 87.3 | −0.9 (stable) |
| ICICI Bank | 57.0 | 67.4 | 68.7 | 58.2 | 63.9 | +6.9 |
| SBI | 12.5 | 24.0 | 39.7 | 39.6 | 43.3 | **+30.8** |

SBI's Health Score improvement of +30.8 points over five years is driven primarily by sustained NPA resolution: Gross NPA fell from 4.98% (FY2021) to 1.82% (FY2025).

---

## Repository Structure

```
bank-risk-monitoring-dashboard/
│
├── risk_pipeline.py              # Main pipeline — validate, score, flag, export
├── bank_data.csv                 # Source data: 3 banks × 5 years × 8 metrics, source-tagged
├── bank_risk_processed.csv       # Pipeline output: 25 columns, Power BI ready
├── latest_year_summary.csv       # Executive snapshot: FY2025 scores + commentary
│
├── screenshots/
│   ├── executive_overview.png    # Power BI Page 1
│   └── trend_analysis.png        # Power BI Page 2
│
├── .gitignore
└── README.md
```

---

## Quick Start

**Requirements:** Python 3.10+ · pandas

```bash
# Clone
git clone https://github.com/TanujaGunjal/bank-risk-monitoring-dashboard.git
cd bank-risk-monitoring-dashboard

# Install dependency
pip install pandas

# Run
python risk_pipeline.py
```

**Expected output:**

```
Loaded 15 rows covering 3 banks across 5 years.

VALIDATION WARNINGS:
  - 15 row(s) contain UNVERIFIED field(s) in Notes ...

OPEN ITEMS -- 15 row(s) with unverified fields:
  [ ] HDFC Bank   FY2021  -- NIM=UNVERIFIED
  ...

Processed file saved: bank_risk_processed.csv
Executive summary saved: latest_year_summary.csv

=== Latest Year Snapshot ===
      Bank   Year  Health_Score Overall_Status
 HDFC Bank  FY2025         87.3          Green
ICICI Bank  FY2025         63.9          Amber
       SBI  FY2025         43.3            Red
```

The UNVERIFIED checklist is non-blocking — the pipeline runs and produces output regardless. It exists to ensure no unverified data point is silently treated as confirmed.

---

## Dashboard Structure

| Page | Contents |
|---|---|
| **Executive Overview** | Health Score KPI cards · RAG status table · auto-generated commentary panel |
| **Trend Analysis** | 5-year time series per metric with Basel III regulatory threshold reference lines |
| **Bank Drill-Down** | Per-bank metric flags · YoY change table · NIM trend (same-bank only, basis-labelled) |

Power BI source: `bank_risk_processed.csv` (25 columns — raw metrics, normalised scores, flags, YoY deltas, `NIM_Basis` tag). Notes and Source columns are filtered out at the pipeline's export step and are not loaded into the data model.

---

## Limitations & Design Decisions

| Limitation | Detail |
|---|---|
| Self-defined scoring | The Health Score is an illustrative monitoring tool, not a regulatory, CAMELS, or credit-agency rating |
| Relative normalization | Min-max is relative to this 3-bank sample — adding or removing a bank shifts all scores |
| Peer-group Red | A bank can score Red by ranking lowest in the sample without breaching any threshold; commentary distinguishes this explicitly |
| NIM comparability | Three different NIM reporting bases — excluded from composite score, retained as informational trend only |
| Sample size | 3 banks, 5 years — sufficient for full data traceability, not for statistical inference |
| LCR verification | LCR values for 12 of 15 rows are sourced from estimates; primary source is bank-level Basel III Pillar 3 disclosures |
| CET1 double-count | CET1 is a subset of CAR — tracked as a standalone KPI but excluded from the composite to avoid double-counting capital strength |

---

## Author

**Tanuja Gunjal**  
[GitHub](https://github.com/TanujaGunjal) · [LinkedIn](https://www.linkedin.com/in/tanuja-gunjal)