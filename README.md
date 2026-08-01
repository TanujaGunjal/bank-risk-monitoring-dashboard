# 🏦 Bank Risk Health Monitoring Dashboard

An automated pipeline that tracks Credit, Capital, and Liquidity Risk indicators for
Indian banks and delivers a decision-ready Power BI dashboard for risk monitoring.

## Project Overview

Banking regulators and internal risk teams continuously monitor a small set of core
ratios to gauge institutional health. This project automates that monitoring process
end-to-end: raw public financial ratios go in, a Python pipeline validates and scores
them, and a Power BI dashboard delivers the output in a format built for fast,
confident decision-making.

**Primary focus areas:** Python automation · Risk metric monitoring · Executive
reporting · Power BI

## Business Problem

Tracking bank health across Credit Risk (NPA), Capital Risk (CAR), and Liquidity Risk
(LCR) manually — recalculating each quarter, comparing against regulatory thresholds,
spotting deterioration — is repetitive and error-prone. This project automates that
workflow and packages it into a stakeholder-ready reporting layer.

## Pipeline

```
bank_data.csv (raw, sourced figures)
        ↓
Python (pandas)
  - Validate data (range checks, missing values, placeholder-source checks)
  - Normalize each metric (0-100 scale)
  - Compute weighted composite Health Score
  - Apply RAG threshold flags (overall + per-metric)
  - Calculate YoY change
  - Auto-generate commentary for out-of-range metrics
        ↓
bank_risk_processed.csv + latest_year_summary.csv
        ↓
Power BI (3-page dashboard)
```

## Dashboard Preview

### Executive Overview — Health Score & RAG Status (FY2025)
![Executive Overview](screenshots/executive_overview.png)

### Risk Monitoring & Trend Analysis
![Trend Analysis](screenshots/trend_analysis.png)

## Data Sources & Methodology

- **Banks covered:** 3 — HDFC Bank, ICICI Bank, SBI (mix of large private and PSU
  banks for comparison range)
- **Period:** FY2021–FY2025, standalone basis
- **Metrics tracked:** Capital Adequacy Ratio (CAR), CET1 Ratio, Gross NPA %,
  Net NPA %, Liquidity Coverage Ratio (LCR), Net Interest Margin (NIM) — each
  sourced from bank annual reports / investor presentations / press releases
  (see `Source` and `Notes` columns in `bank_data.csv` for the exact reference
  and verification status per data point)
- **Composite Health Score inputs:** CAR, Gross NPA, Net NPA, LCR — weighted as
  CAR 43.75%, Gross NPA 25%, Net NPA 18.75%, LCR 12.5%. Weights reflect Basel
  III's emphasis on capital adequacy and asset quality as primary solvency
  indicators.
- **CET1** is tracked and displayed as a standalone KPI but excluded from the
  score, since it is a subset of CAR and including both would double-count
  capital strength.
- **NIM is tracked as an informational, same-bank trend indicator only** and is
  **excluded from the composite score**. HDFC reports NIM on a total-assets
  basis, ICICI on an interest-earning-assets basis, and SBI's basis is
  unconfirmed for most years (see `NIM_Basis` column) — these are not directly
  comparable across banks, so NIM should only be charted as a per-bank trend,
  not a cross-bank ranking.
- **Normalization:** min-max, relative to the banks included in this sample.
  Adding or removing a bank shifts all scores — an appropriate simplification
  for a small illustrative sample, not a claim of absolute scoring.
- **Thresholds:** Basel III regulatory minimums used where applicable
  (CAR ≥ 11.5%, LCR ≥ 100%); NPA watch-levels based on common industry practice.
- **Data verification status:** figures are sourced from named references per
  row; not every field has been independently cross-checked against a second
  primary source. See the `Notes` column and the pipeline's printed "Open
  Items" checklist for exactly which fields are flagged.

## Skills Demonstrated

| Area | Details |
|---|---|
| Python Automation | Data validation, normalization, scoring, RAG logic, auto-commentary — fully repeatable pipeline |
| Risk Monitoring | Credit / Capital / Liquidity risk indicators tracked against regulatory thresholds |
| Data Analysis | YoY trend calculation, threshold-breach detection |
| Executive Reporting | 3-page Power BI dashboard: KPI overview, trend analysis, bank drill-down |
| Documentation | Sourced dataset, stated methodology and limitations |

## Dashboard Structure (Power BI)

1. **Executive Overview** — KPI cards, RAG summary table, written commentary panel
2. **Trend Analysis** — 5-year time series per metric with regulatory threshold lines
3. **Bank Drill-Down** — bank-level detail with metric-level flags

## Limitations

- This is a **self-defined composite score for illustration**, not a regulatory or
  industry-standard rating. It does not replace internal risk models, which
  incorporate proprietary, more granular data (e.g., maturity-bucketed exposures)
  not available in public disclosures.
- Normalization is relative to the sample, not an absolute benchmark — a bank's
  RAG status can reflect its rank within this 3-bank sample rather than an
  absolute regulatory breach (the auto-generated commentary distinguishes these
  two cases explicitly).
- NIM is shown for informational, per-bank trend purposes only, due to differing
  disclosure bases across banks (see Methodology above).
- Sample size (3 banks) is intentionally kept small for full data traceability
  rather than breadth.
- Not all data points have been cross-verified against a second independent
  source; see `Notes` column in `bank_data.csv` for verification status per row.

## How to Run

```bash
pip install pandas
python risk_pipeline.py
```
Outputs `bank_risk_processed.csv` (full dataset with scores/flags) and
`latest_year_summary.csv` (executive snapshot) — both ready to import into Power BI.

## Author
Tanuja Gunjal