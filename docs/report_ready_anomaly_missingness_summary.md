# Report-Ready Anomaly and Missingness Summary

## Method

This summary is generated from `output/fact_ed_hospital_quarter.csv` and focuses only on the selected measures used in the final BI fact table. Missingness is assessed from the numeric `measure_value` field after safe casting. Source caution/suppression evidence is assessed from `note_symbol` and `note_text`. Potential outliers are screened within each measure using the standard 1.5 x IQR rule. Outliers are not automatically treated as errors because high ED times and high demand can be genuine operational pressure signals.

## Headline Findings

- Final fact scope: 21,610 rows across 79 hospitals, 28 quarters and 10 selected measures.
- Numeric missing values: 164 rows (0.76% of the final fact table).
- Rows with source notes/caution flags: 500 rows (2.31% of the final fact table).
- Highest missingness measure: `90th percentile time to transfer care from paramedics to ED staff` at 3.15%.
- Measures with source notes/caution flags: 4 of 10 selected measures.
- Measures with potential IQR outliers: 9 of 10 selected measures.

## Report-Ready Summary Table

| measure_name | rows | missing_value_count | missing_value_pct | suppressed_or_note_count | suppressed_or_note_pct | potential_outlier_flag | issue_summary | impact_on_analysis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 90th percentile time to transfer care from paramedics to ED staff | 2161 | 68 | 3.15 | 125 | 5.78 | True | Numeric missingness is material for this measure (3.15%). Source notes/caution flags appear on 5.78% of rows. IQR screening flagged 179 potential extreme values. | Usable for benchmarking, but note/caution flags should be visible in the report or dashboard. |
| Median time to transfer care from paramedics to ED staff | 2161 | 46 | 2.13 | 125 | 5.78 | True | Numeric missingness is material for this measure (2.13%). Source notes/caution flags appear on 5.78% of rows. IQR screening flagged 187 potential extreme values. | Usable for benchmarking, but note/caution flags should be visible in the report or dashboard. |
| Percentage of patients transferred from paramedics to ED staff within 30 minutes | 2161 | 46 | 2.13 | 125 | 5.78 | True | Numeric missingness is material for this measure (2.13%). Source notes/caution flags appear on 5.78% of rows. IQR screening flagged 89 potential extreme values. | Usable for benchmarking, but note/caution flags should be visible in the report or dashboard. |
| 90th percentile time from arrival at ED to leaving | 2161 | 1 | 0.05 | 0 | 0.0 | True | Numeric missingness is low (0.05%). IQR screening flagged 75 potential extreme values. | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |
| Percentage of patients starting treatment on time | 2161 | 1 | 0.05 | 0 | 0.0 | True | Numeric missingness is low (0.05%). IQR screening flagged 29 potential extreme values. | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |
| Median time from arrival at ED to leaving | 2161 | 1 | 0.05 | 0 | 0.0 | True | Numeric missingness is low (0.05%). IQR screening flagged 4 potential extreme values. | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |
| Percentage of patients leaving ED within four hours | 2161 | 1 | 0.05 | 0 | 0.0 | False | Numeric missingness is low (0.05%). No IQR outliers detected. | Low impact on benchmarking; measure is suitable for the selected analytical scope. |
| Arrivals by ambulance | 2161 | 0 | 0.0 | 125 | 5.78 | True | No numeric missingness in the final fact table. Source notes/caution flags appear on 5.78% of rows. IQR screening flagged 25 potential extreme values. | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |
| Attendances | 2161 | 0 | 0.0 | 0 | 0.0 | True | No numeric missingness in the final fact table. IQR screening flagged 6 potential extreme values. | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |
| Emergency presentations | 2161 | 0 | 0.0 | 0 | 0.0 | True | No numeric missingness in the final fact table. IQR screening flagged 6 potential extreme values. | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |

## Treatment Decisions

- Missing numeric values are retained as missing and are not imputed.
- Source notes/caution flags are preserved so they can be disclosed in the report or dashboard tooltips.
- Potential outliers are retained. They should be interpreted through measure context and hospital drill-down rather than removed automatically.
- Percentage measures were checked for values outside 0-100 and time/count measures were checked for negative values.

## Benchmarking Impact

The final dataset remains suitable for hospital benchmarking because missingness is low overall and is concentrated mainly in transfer-of-care-related measures. These measures remain useful, but report interpretation should acknowledge source caution flags where they appear. Extreme values should be treated as possible pressure indicators and investigated in Tableau or Power BI rather than suppressed in preprocessing.
