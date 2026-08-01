"""
Bank Risk Health Monitoring Pipeline
-------------------------------------
Automates the calculation and monitoring of key public risk indicators
(Capital Adequacy, Liquidity, Asset Quality, Net Interest Margin) across
multiple banks and years, producing a decision-ready output for Power BI.

Pillars this script covers:
  1. Python Automation   -> replaces manual recalculation with a repeatable pipeline
  2. Risk Metric Monitoring -> tracks Credit / Capital / Liquidity risk indicators
  3. (feeds) Executive Reporting -> clean output ready for dashboarding

METHODOLOGY NOTE (read before presenting this project):
  - The "Health Score" below is a SELF-DEFINED composite monitoring score,
    built for illustrative purposes. It is NOT an official regulatory or
    credit-rating-agency score.
  - Normalization is MIN-MAX and RELATIVE to the banks included in this sample.
    Adding/removing a bank will shift all scores. This is a stated design choice,
    appropriate for a small illustrative sample -- not a claim of absolute scoring.
  - All figures should be standalone (not consolidated), FY-basis (Apr-Mar),
    and traceable to a specific source (see Source column in bank_data.csv).
"""

import pandas as pd

# -----------------------------------------------------------------------
# STEP 1: Load raw data
# -----------------------------------------------------------------------
df = pd.read_csv('bank_data.csv')

print(f"Loaded {len(df)} rows covering {df['Bank'].nunique()} banks "
      f"across {df['Year'].nunique()} years.\n")

# -----------------------------------------------------------------------
# STEP 2: Data validation (sanity checks)
# -----------------------------------------------------------------------
def validate(df):
    issues = []
    if (df['CAR'] < 0).any() or (df['CAR'] > 30).any():
        issues.append("CAR value outside plausible range (0-30%)")
    if (df['LCR'] < 0).any() or (df['LCR'] > 300).any():
        issues.append("LCR value outside plausible range (0-300%)")
    if (df['Gross_NPA'] < 0).any() or (df['Gross_NPA'] > 20).any():
        issues.append("NPA value outside plausible range (0-20%)")
    if (df['NIM'] < 0).any() or (df['NIM'] > 10).any():
        issues.append("NIM value outside plausible range (0-10%)")
    if df.isnull().values.any():
        issues.append("Missing values detected in dataset")
    if df['Source'].astype(str).str.contains('REPLACE_WITH_SOURCE').any():
        issues.append("Placeholder sources still present -- replace before finalizing")
    if 'Notes' in df.columns and df['Notes'].isnull().any():
        issues.append("Missing Notes entries -- e.g. basis (standalone/consolidated) not specified")
    if 'Notes' in df.columns:
        unverified_rows = df[df['Notes'].astype(str).str.contains('UNVERIFIED', na=False)]
        if len(unverified_rows) > 0:
            issues.append(
                f"{len(unverified_rows)} row(s) contain UNVERIFIED field(s) in Notes -- "
                f"not blocking, but confirm against a primary source before final submission "
                f"(see 'Open Items' printed below for the full list)"
            )
    return issues

def list_unverified_fields(df):
    """Explicit checklist of which (Bank, Year) rows are still flagged UNVERIFIED
    in the Notes column, so this never passes silently again."""
    if 'Notes' not in df.columns:
        return []
    checklist = []
    for _, row in df.iterrows():
        note = str(row['Notes'])
        if 'UNVERIFIED' in note:
            checklist.append((row['Bank'], row['Year'], note))
    return checklist

validation_issues = validate(df)
if validation_issues:
    print("VALIDATION WARNINGS:")
    for issue in validation_issues:
        print(f"  - {issue}")
    print()
else:
    print("Validation passed: no issues found.\n")

unverified = list_unverified_fields(df)
if unverified:
    print(f"OPEN ITEMS -- {len(unverified)} row(s) with unverified fields (not blocking, but confirm before final submission):")
    for bank, year, note in unverified:
        print(f"  [ ] {bank:15s} {year}  -- {note}")
    print()

# -----------------------------------------------------------------------
# STEP 3: Normalize each metric to a 0-100 scale (relative to this sample)
# -----------------------------------------------------------------------
def normalize(series, higher_is_better=True):
    min_v, max_v = series.min(), series.max()
    if max_v == min_v:  # avoid divide-by-zero if only one bank/value
        return pd.Series([100] * len(series), index=series.index)
    if higher_is_better:
        return 100 * (series - min_v) / (max_v - min_v)
    else:
        return 100 * (max_v - series) / (max_v - min_v)

df['CAR_norm'] = normalize(df['CAR'], higher_is_better=True).round(1)
df['LCR_norm'] = normalize(df['LCR'], higher_is_better=True).round(1)
df['GNPA_norm'] = normalize(df['Gross_NPA'], higher_is_better=False).round(1)  # lower is better
df['NNPA_norm'] = normalize(df['Net_NPA'], higher_is_better=False).round(1)    # lower is better
df['NIM_norm'] = normalize(df['NIM'], higher_is_better=True).round(1)
# Note: CET1 is tracked as a standalone KPI (shown on dashboard) but intentionally
# excluded from the composite score, since it is highly correlated with CAR
# (CET1 is a subset of CAR) and including both would double-count capital strength.

# -----------------------------------------------------------------------
# STEP 4: Composite Health Score
# Weights rationale: Capital Adequacy and Asset Quality (NPA) are the primary
# solvency indicators emphasized under Basel III, so weighted highest.
# Liquidity (LCR) weighted lower as a secondary monitoring indicator.
#
# NIM IS EXCLUDED FROM THE COMPOSITE SCORE. Per audit finding: HDFC reports
# NIM on a total-assets basis, ICICI on interest-earning-assets basis, and
# SBI's basis is unconfirmed for 4 of 5 years. These are not directly
# comparable, so including NIM in a cross-bank composite score would silently
# bias the result. NIM is retained in the output as an INFORMATIONAL,
# same-bank-only trend indicator (see NIM_Basis column) -- do not chart it
# as a cross-bank comparison without first confirming all bases match.
#
# FINAL weights (sum to 1.0 exactly -- these ARE the percentages to cite in
# the README, dashboard, or an interview):
#   CAR 43.75% | GNPA 25% | NNPA 18.75% | LCR 12.5%
# (Redistributed proportionally from the original 35/20/15/10/10 split after
# removing NIM's 10%, so relative weighting among the remaining 4 metrics is
# unchanged.)
# -----------------------------------------------------------------------
WEIGHTS = {'CAR': 0.4375, 'GNPA': 0.25, 'NNPA': 0.1875, 'LCR': 0.125}
assert abs(sum(WEIGHTS.values()) - 1.0) < 0.005, "Weights must sum to ~1.0"

df['Health_Score'] = (
    df['CAR_norm']  * WEIGHTS['CAR']  +
    df['GNPA_norm'] * WEIGHTS['GNPA'] +
    df['NNPA_norm'] * WEIGHTS['NNPA'] +
    df['LCR_norm']  * WEIGHTS['LCR']
).round(1)

# -----------------------------------------------------------------------
# STEP 5: RAG classification (overall + per-metric)
# -----------------------------------------------------------------------
def rag_status(score):
    if score >= 75:
        return "Green"
    elif score >= 50:
        return "Amber"
    else:
        return "Red"

df['Overall_Status'] = df['Health_Score'].apply(rag_status)

def flag_metric(value, green_th, red_th, higher_is_better=True):
    if higher_is_better:
        if value >= green_th:
            return "Green"
        elif value >= red_th:
            return "Amber"
        else:
            return "Red"
    else:
        if value <= green_th:
            return "Green"
        elif value <= red_th:
            return "Amber"
        else:
            return "Red"

# Thresholds referenced to Basel III minimums / common industry watch-levels
df['CAR_Flag'] = df['CAR'].apply(lambda x: flag_metric(x, green_th=13.0, red_th=11.5, higher_is_better=True))
df['CET1_Flag'] = df['CET1'].apply(lambda x: flag_metric(x, green_th=9.5, red_th=8.0, higher_is_better=True))
df['LCR_Flag'] = df['LCR'].apply(lambda x: flag_metric(x, green_th=110, red_th=100, higher_is_better=True))
df['GNPA_Flag'] = df['Gross_NPA'].apply(lambda x: flag_metric(x, green_th=2.0, red_th=4.0, higher_is_better=False))
df['NNPA_Flag'] = df['Net_NPA'].apply(lambda x: flag_metric(x, green_th=0.7, red_th=1.5, higher_is_better=False))

# -----------------------------------------------------------------------
# STEP 6: Year-over-year change (for trend commentary)
# -----------------------------------------------------------------------
df = df.sort_values(['Bank', 'Year']).reset_index(drop=True)
df['CAR_YoY'] = df.groupby('Bank')['CAR'].diff().round(2)
df['NPA_YoY'] = df.groupby('Bank')['Gross_NPA'].diff().round(2)
df['LCR_YoY'] = df.groupby('Bank')['LCR'].diff().round(2)
df['Health_Score_YoY'] = df.groupby('Bank')['Health_Score'].diff().round(1)

# -----------------------------------------------------------------------
# STEP 7: Auto-generated commentary (What / So what) per latest year
# -----------------------------------------------------------------------
latest_year = df['Year'].max()
latest = df[df['Year'] == latest_year].copy()

def build_commentary(row):
    notes = []
    if row['CAR_Flag'] == 'Red':
        notes.append(f"CAR at {row['CAR']}% is near/below the Basel III minimum -- capital risk watch item.")
    if row['GNPA_Flag'] == 'Red':
        notes.append(f"Gross NPA at {row['Gross_NPA']}% signals elevated asset quality risk.")
    if row['NNPA_Flag'] == 'Red':
        notes.append(f"Net NPA at {row['Net_NPA']}% indicates weaker provisioning buffer.")
    if row['LCR_Flag'] == 'Red':
        notes.append(f"LCR at {row['LCR']}% is below the 100% regulatory minimum -- liquidity risk watch item.")

    absolute_breach = len(notes) > 0

    if not absolute_breach and row['Overall_Status'] == 'Red':
        # No regulatory threshold is actually breached -- the low score is purely
        # a RELATIVE result of this bank scoring lowest among the sample, not an
        # absolute solvency/liquidity concern. Say so explicitly to avoid a
        # misleading "Red = breach" implication.
        notes.append(
            "No individual metric breaches its regulatory minimum. 'Red' here reflects "
            "this bank scoring lowest RELATIVE to the other banks in this sample on the "
            "composite Health Score, not an absolute threshold breach."
        )
    elif not absolute_breach:
        notes.append("All tracked metrics within healthy range, both in absolute terms and relative to peers.")

    return " ".join(notes)

latest['Commentary'] = latest.apply(build_commentary, axis=1)

# -----------------------------------------------------------------------
# STEP 8: Export for Power BI
#
# Notes and Source are audit-trail columns for the analyst, not for the
# dashboard. NIM_Basis is kept because it is needed to caveat NIM charts
# (do not compare HDFC / ICICI / SBI NIM directly -- different bases).
# -----------------------------------------------------------------------
PBI_COLS = [
    'Bank', 'Year',
    'CAR', 'CET1', 'Gross_NPA', 'Net_NPA', 'LCR', 'NIM', 'NIM_Basis',
    'CAR_norm', 'LCR_norm', 'GNPA_norm', 'NNPA_norm', 'NIM_norm',
    'Health_Score', 'Overall_Status',
    'CAR_Flag', 'CET1_Flag', 'LCR_Flag', 'GNPA_Flag', 'NNPA_Flag',
    'CAR_YoY', 'NPA_YoY', 'LCR_YoY', 'Health_Score_YoY',
]
df[PBI_COLS].to_csv('bank_risk_processed.csv', index=False)
latest[['Bank', 'Year', 'Health_Score', 'Overall_Status', 'Commentary']].to_csv(
    'latest_year_summary.csv', index=False
)

print("Processed file saved: bank_risk_processed.csv")
print("Executive summary saved: latest_year_summary.csv\n")

print("=== Latest Year Snapshot ===")
print(latest[['Bank', 'Year', 'Health_Score', 'Overall_Status']].to_string(index=False))
print()
print("=== Commentary ===")
for _, row in latest.iterrows():
    print(f"{row['Bank']} ({row['Overall_Status']}): {row['Commentary']}")