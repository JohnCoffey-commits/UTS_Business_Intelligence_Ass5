# Detailed Analysis Report

## 1. Executive Summary

The current processed dataset contains 21,610 hospital-quarter-measure rows covering 79 hospitals, 28 quarters and 10 selected measures. The analysis window runs from 2018 Q1 to 2024 Q4. The measure set includes 7 performance measures and 3 demand/context measures.

The final hospital dimension contains 76 hospitals matched to NSW Health services metadata and 3 hospitals retained as unmatched. The latest quarter in the fact table is 2024 Q4; in that quarter, 77 hospitals have benchmark-summary rows, with 23 classified as High priority, 26 as Elevated and 28 as Monitor.

The dataset is ready for Tableau or Power BI modelling. It is not a final interpretation by itself: the dashboard and written report still need source citations, human review of unmatched hospitals, and careful explanation of the analyst-defined priority score.

## 2. Business Question

Which NSW public hospitals show persistent emergency department performance pressure over time, how do they compare with their peer group and Local Health District (LHD), and which hospitals should be prioritised for operational intervention?

## 3. Target Audience

The intended audience is a BI/reporting audience supporting hospital executives, Local Health District planners, ED operations managers and health-system performance analysts. The outputs are designed to support prioritisation, comparison and drill-down, not to replace clinical or operational root-cause investigation.

## 4. Analytical Scope

The analysis focuses on hospital-level ED benchmarking because the assignment question is about identifying hospitals with persistent pressure and comparing them with peer and LHD contexts. The chosen grain is hospital x quarter x measure.

The main window is 2018 Q1 to 2024 Q4. This gives a recent multi-year trend window while avoiding the 2025 specified-time measure changes that would complicate like-for-like trend comparisons.

`Overall results` is the main fact source because it provides total hospital-level ED measures without mixing triage or separation subcategory grains. Triage and separation files are staged and available for supplementary investigation, but they are not mixed into the primary fact table.

## 5. Data Sources Used

- `dataset/BHI_DATA_HQ_ED_Jan2010Dec2025.xlsx`: BHI Healthcare Quarterly Emergency Department workbook.
- `dataset/20260416 NSW Health services.csv`: NSW Health services facility metadata source.

The BHI workbook provides ED performance and demand results over time. The NSW services CSV provides facility metadata such as LHD, address and ED wait-time reporting status. Public source URLs and access dates still need to be cited in the final written report.

## 6. Data Integration Summary

The project standardises hospital names from both sources, applies accepted manual aliases for clear source-name variants, and preserves unresolved candidates for review. Joined metadata is only applied when the match is accepted.

| join_status | hospital_count |
| --- | --- |
| matched | 76 |
| unmatched | 3 |

ED status values in the hospital dimension are:

| ed_status | hospital_count |
| --- | --- |
| Reporting wait times | 60 |
| Not reporting wait times | 15 |
| Unmatched / not available | 3 |
| No emergency department | 1 |

The unmatched hospitals remain in the analytical fact table but do not inherit NSW services metadata. This protects the validity of the final BI outputs while keeping the BHI performance records available.

## 7. Selected Measures And Why They Matter

The selected measures are hospital-level quarterly measures from `Overall results` with sufficient completeness across the analysis window. They include time-based pressure indicators, percentage target indicators and demand/context measures.

| measure_name | metric | measure_role | direction | available_quarters_in_window | distinct_hospitals_in_window | non_null_pct_in_window |
| --- | --- | --- | --- | --- | --- | --- |
| 90th percentile time from arrival at ED to leaving | Minutes | performance | lower_is_better | 28 | 79 | 0.9995 |
| 90th percentile time to transfer care from paramedics to ED staff | Minutes | performance | lower_is_better | 28 | 79 | 0.9685 |
| Arrivals by ambulance | Number | demand_context | context | 28 | 79 | 1.0 |
| Attendances | Number | demand_context | context | 28 | 79 | 1.0 |
| Emergency presentations | Number | demand_context | context | 28 | 79 | 1.0 |
| Median time from arrival at ED to leaving | Minutes | performance | lower_is_better | 28 | 79 | 0.9995 |
| Median time to transfer care from paramedics to ED staff | Minutes | performance | lower_is_better | 28 | 79 | 0.9787 |
| Percentage of patients leaving ED within four hours | % | performance | higher_is_better | 28 | 79 | 0.9995 |
| Percentage of patients starting treatment on time | % | performance | higher_is_better | 28 | 79 | 0.9995 |
| Percentage of patients transferred from paramedics to ED staff within 30 minutes | % | performance | higher_is_better | 28 | 79 | 0.9787 |

The performance measures support benchmarking because they can be directionally interpreted: lower times are better, while higher target-compliance percentages are better. Demand measures are retained as context and are not assigned a priority score.

## 8. Data Quality Summary

The report-ready quality summary shows that missingness is low overall but not evenly distributed. Transfer-of-care measures have the highest missingness and source caution rates. Core ED time and percentage measures have near-complete numeric coverage.

| measure_name | rows | missing_value_pct | suppressed_or_note_pct | potential_outlier_flag | impact_on_analysis |
| --- | --- | --- | --- | --- | --- |
| 90th percentile time to transfer care from paramedics to ED staff | 2161 | 3.15 | 5.78 | True | Usable for benchmarking, but note/caution flags should be visible in the report or dashboard. |
| Median time to transfer care from paramedics to ED staff | 2161 | 2.13 | 5.78 | True | Usable for benchmarking, but note/caution flags should be visible in the report or dashboard. |
| Percentage of patients transferred from paramedics to ED staff within 30 minutes | 2161 | 2.13 | 5.78 | True | Usable for benchmarking, but note/caution flags should be visible in the report or dashboard. |
| 90th percentile time from arrival at ED to leaving | 2161 | 0.05 | 0.0 | True | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |
| Percentage of patients starting treatment on time | 2161 | 0.05 | 0.0 | True | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |
| Median time from arrival at ED to leaving | 2161 | 0.05 | 0.0 | True | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |
| Percentage of patients leaving ED within four hours | 2161 | 0.05 | 0.0 | False | Low impact on benchmarking; measure is suitable for the selected analytical scope. |
| Arrivals by ambulance | 2161 | 0.0 | 5.78 | True | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |
| Attendances | 2161 | 0.0 | 0.0 | True | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |
| Emergency presentations | 2161 | 0.0 | 0.0 | True | Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed. |

No imputation is applied. Missing values remain missing, source notes are retained, and outliers are kept because extreme ED times or demand values may represent real operational pressure.

## 9. Hospital Coverage And Join Coverage

The final fact table covers 79 hospitals across the selected period. The hospital dimension has 76 matched hospitals and 3 unmatched hospitals. The unmatched records are suitable for BHI-only performance analysis but should not be used for NSW services metadata interpretation until reviewed.

The latest quarter (2024 Q4) includes 77 hospitals. Hospitals present in the full window but absent from the latest quarter are:

| hospital_name_raw | first_quarter | last_quarter | quarters_with_records |
| --- | --- | --- | --- |
| Manly Hospital | 2018 Q1 | 2018 Q4 | 4 |
| Mona Vale Hospital | 2018 Q1 | 2018 Q4 | 4 |

This matters because the NSW services metadata is a current facility metadata source, while the BHI performance workbook includes historical hospital records. Dashboard filters should therefore distinguish full-period coverage from latest-quarter coverage.

Manual alias and unresolved mapping evidence is summarised in `output/manual_alias_evidence_table.csv` and `docs/manual_alias_evidence_table.md`. Accepted manual aliases are high-confidence source-name variants supported by LHD consistency. Unresolved candidates are retained only for transparency.

## 10. Benchmark Feature Summary

The final fact table includes features designed for BI interpretation:

- `qoq_change` and `yoy_change` for short-term and annual trend movement.
- `rolling_4q_avg` for smoothing quarterly volatility.
- `rank_statewide_qtr` and `rank_lhd_qtr` for pressure ranking.
- `gap_to_peer_group_avg` and `gap_to_lhd_avg` for benchmark comparison.
- `persistent_underperformance_flag` for repeated worse-than-peer performance.
- `volatility_score` for instability in recent quarter-to-quarter changes.
- `priority_score` for ranking likely intervention priority.

## 11. High-Level Findings

In 2024 Q4, the top hospitals by average priority score were:

| hospital_name_raw | lhd_std | peer_group | avg_priority_score | persistent_underperforming_measure_count | underperforming_measure_count | priority_tier |
| --- | --- | --- | --- | --- | --- | --- |
| Campbelltown Hospital | south western sydney | Major | 92.08 | 7 | 7 | High |
| Maitland Hospital | hunter new england | Major | 91.85 | 7 | 7 | High |
| Westmead Hospital | western sydney | Principal referral | 91.74 | 7 | 7 | High |
| Liverpool Hospital | south western sydney | Principal referral | 82.24 | 6 | 6 | High |
| Wyong Hospital | central coast | Major | 81.68 | 6 | 6 | High |
| Hawkesbury District Hospital | nepean blue mountains | District group 1 | 81.04 | 7 | 7 | High |
| Blacktown Hospital | western sydney | Major | 80.8 | 6 | 5 | High |
| Nepean Hospital | nepean blue mountains | Principal referral | 80.55 | 6 | 7 | High |
| Cessnock Hospital | hunter new england | District group 2 | 77.49 | 7 | 7 | High |
| Ballina District Hospital | northern nsw | District group 2 | 76.48 | 7 | 7 | High |
| Calvary Mater Newcastle | hunter new england | Ungrouped acute - tertiary referral | 75.03 | 6 | 6 | High |
| The Children's Hospital at Westmead | sydney children s hospitals network | Paediatric specialist | 74.41 | 6 | 7 | High |
| John Hunter Hospital | hunter new england | Principal referral | 72.95 | 6 | 6 | High |
| Lismore Base Hospital | northern nsw | Major | 72.89 | 5 | 5 | High |
| Dubbo Hospital | western nsw | Major | 71.59 | 5 | 5 | High |

This does not prove causation or operational failure. It identifies hospitals that should be prioritised for deeper review because they combine relative underperformance, persistence, volatility and demand context.

## 12. Persistent Underperformance Patterns

Persistent underperformance is measured at hospital-measure-quarter level. A flag is set when a hospital performs worse than its peer-group average in at least three of the previous four quarters for the same performance measure.

| hospital_name_raw | lhd_std | persistent_measure_quarters | underperforming_measure_quarters | avg_priority_score |
| --- | --- | --- | --- | --- |
| Ballina District Hospital | northern nsw | 172 | 190 | 69.52 |
| Blue Mountains District ANZAC Memorial Hospital | nepean blue mountains | 169 | 187 | 72.04 |
| Shoalhaven District Memorial Hospital | illawarra shoalhaven | 165 | 185 | 78.0 |
| Moruya Hospital and Health Service | southern nsw | 155 | 178 | 67.06 |
| Belmont Hospital | hunter new england | 152 | 167 | 68.54 |
| Blacktown Hospital | western sydney | 151 | 176 | 81.13 |
| Milton Ulladulla Hospital | illawarra shoalhaven | 151 | 172 | 65.18 |
| Westmead Hospital | western sydney | 150 | 171 | 78.72 |
| Cessnock Hospital | hunter new england | 150 | 166 | 60.61 |
| Calvary Mater Newcastle | hunter new england | 149 | 170 | 73.71 |
| Kempsey District Hospital | mid north coast | 148 | 164 | 60.13 |
| Shellharbour Hospital | illawarra shoalhaven | 145 | 164 | 67.82 |
| Lismore Base Hospital | northern nsw | 143 | 159 | 67.3 |
| Nepean Hospital | nepean blue mountains | 142 | 162 | 72.56 |
| Mount Druitt Hospital | western sydney | 141 | 159 | 69.09 |

The pattern suggests that persistent pressure is not limited to one peer group. It appears across district, major and principal referral hospitals, which supports using both peer-group and LHD comparisons in the dashboard.

## 13. Peer-Group And LHD Comparison Insights

LHD-level priority patterns in 2024 Q4:

| lhd_std | hospitals | avg_priority_score | high_priority_hospitals | elevated_priority_hospitals |
| --- | --- | --- | --- | --- |
| central coast | 2 | 72.92 | 1 | 1 |
| nepean blue mountains | 4 | 68.92 | 3 | 1 |
| illawarra shoalhaven | 4 | 67.4 | 3 | 1 |
| western sydney | 4 | 66.65 | 3 | 0 |
| south western sydney | 5 | 57.73 | 2 | 0 |
| hunter new england | 15 | 51.38 | 6 | 4 |
| sydney children s hospitals network | 2 | 50.79 | 1 | 0 |
| western nsw | 6 | 49.74 | 2 | 3 |
| northern nsw | 8 | 48.12 | 2 | 4 |
| south eastern sydney | 4 | 42.73 | 0 | 3 |
| mid north coast | 4 | 41.28 | 0 | 3 |
| southern nsw | 6 | 38.71 | 0 | 3 |
| st vincent s network | 1 | 36.02 | 0 | 0 |
| northern sydney | 4 | 35.98 | 0 | 2 |
| murrumbidgee | 4 | 34.22 | 0 | 1 |
| sydney | 3 | 29.68 | 0 | 0 |
| far west | 1 | 29.29 | 0 | 0 |

Peer-group priority patterns in 2024 Q4:

| peer_group | hospitals | avg_priority_score | high_priority_hospitals | elevated_priority_hospitals |
| --- | --- | --- | --- | --- |
| Principal referral | 13 | 56.0 | 5 | 4 |
| Major | 20 | 55.3 | 8 | 6 |
| Ungrouped acute - tertiary referral | 2 | 51.44 | 1 | 0 |
| Paediatric specialist | 2 | 50.79 | 1 | 0 |
| District group 1 | 14 | 48.36 | 4 | 4 |
| District group 2 | 26 | 41.93 | 4 | 12 |

These tables indicate where dashboard filters should be focused. LHD views are useful for service-planning accountability, while peer-group views are useful for comparing hospitals with more similar roles and service scale.

## 14. Volatility / Instability Observations

The highest volatility scores in 2024 Q4 were concentrated in time-based measures, especially 90th percentile ED length-of-stay measures:

| hospital_name_raw | measure_name | volatility_score | qoq_change | yoy_change | priority_score |
| --- | --- | --- | --- | --- | --- |
| Maitland Hospital | 90th percentile time from arrival at ED to leaving | 175.44 | -188.0 | -37.0 | 94.55 |
| Wollongong Hospital | 90th percentile time from arrival at ED to leaving | 145.61 | -88.0 | 124.0 | 96.24 |
| Bathurst Health Service | 90th percentile time from arrival at ED to leaving | 141.51 | -139.0 | 229.0 | 92.54 |
| Shoalhaven District Memorial Hospital | 90th percentile time from arrival at ED to leaving | 137.05 | -115.0 | 14.0 | 70.36 |
| Coffs Harbour Health Campus | 90th percentile time from arrival at ED to leaving | 130.47 | -163.0 | -59.0 | 76.76 |
| Manning Hospital | 90th percentile time from arrival at ED to leaving | 118.4 | -156.0 | -105.0 | 47.38 |
| Lismore Base Hospital | 90th percentile time from arrival at ED to leaving | 111.57 | 4.0 | -63.0 | 47.31 |
| Blue Mountains District ANZAC Memorial Hospital | 90th percentile time from arrival at ED to leaving | 110.13 | -130.0 | -15.0 | 87.47 |
| Ryde Hospital | 90th percentile time from arrival at ED to leaving | 109.73 | -152.0 | 33.0 | 52.99 |
| Royal Prince Alfred Hospital | 90th percentile time from arrival at ED to leaving | 107.75 | -109.0 | 62.0 | 35.23 |

Volatility should be interpreted carefully. A high volatility score can reflect genuine instability, a sharp improvement after a bad quarter, or a short-term shock. It should be shown alongside trend lines rather than used alone.

## 15. Priority-Score Interpretation

The priority score is a transparent analyst-defined heuristic. It combines peer-group underperformance gap percentile, persistence, volatility percentile and emergency-presentation demand percentile. It is useful for ranking hospitals for review and designing dashboard attention cues.

It should **not** be treated as an official NSW Health score, a causal diagnosis, or a substitute for operational investigation. It is best used as a triage mechanism for dashboard users.

## 16. Caveats And Limitations

- Public source URLs and source-access dates still need to be added to the final written report.
- Three hospitals remain unmatched to NSW services metadata.
- Two hospitals appear only in 2018 within the final fact table and therefore do not appear in the latest-quarter priority summary.
- Current facility metadata can differ from historical BHI coverage; current ED status should not be over-interpreted for historical records.
- `ed_flag` means reporting ED wait times in the NSW services source; it does not necessarily prove whether a facility has an ED.
- Peer-group averages are calculated from hospital records in the final fact table, not from separate BHI aggregate peer-group rows.
- Manual aliases should be reviewed by the team before final submission.
- Priority scores depend on the selected weights and should be described as a heuristic.

## 17. What This Means For Dashboard Design

The dashboard should lead with prioritisation, then allow drill-down. A useful flow is: statewide priority overview, LHD/peer-group comparison, selected-hospital trend, measure detail, and data-quality/mapping notes.

## 18. Suggested Visuals For Tableau / Power BI

1. Statewide hospital priority ranking table or bar chart using `fact_ed_benchmark_summary.csv`.
2. Hospital trend line by selected measure using `fact_ed_hospital_quarter.csv`.
3. LHD heat map showing average priority score or underperforming measure counts.
4. Peer-group comparison box/strip plot or bar chart using peer-group averages and hospital gaps.
5. Measure-detail matrix showing measure value, peer gap, LHD gap, persistence flag and source notes.
6. Data-quality appendix page listing unmatched hospitals and note-flagged measures.

## 19. Suggested Angles For Task 4 Interpretation

- Identify which hospitals show high priority in the latest quarter and whether the pressure is persistent.
- Compare each high-priority hospital against its peer group before making statewide claims.
- Use LHD views to identify whether pressure is isolated to one hospital or shared across a district.
- Separate demand pressure from performance pressure by comparing demand-context measures with time and percentage performance measures.
- Use volatility as a prompt for investigation, not as standalone evidence of poor performance.

## 20. Appendix-Style Summary Of Important Output Files

- `output/fact_ed_hospital_quarter.csv`: main long fact table for measure-level analysis.
- `output/dim_hospital.csv`: hospital metadata, join status and peer/LHD context.
- `output/dim_time.csv`: quarter dimension.
- `output/fact_ed_benchmark_summary.csv`: hospital-quarter intervention-priority summary.
- `output/selected_measures.csv`: selected/excluded measure evidence.
- `output/report_ready_anomaly_missingness_summary.csv`: concise Task 2A quality table.
- `output/manual_alias_evidence_table.csv`: report-friendly mapping evidence.
- `docs/project_structure_guide.md`: team collaboration and handoff guide.
- `docs/hd_rubric_audit.md`: strict readiness audit.
