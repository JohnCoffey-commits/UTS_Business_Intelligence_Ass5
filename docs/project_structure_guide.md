# Project Structure Guide

## 1. Project Overview

This project prepares BI-ready data for the assignment topic: Benchmarking NSW Public Hospital Emergency Department Performance. Python is used for data acquisition, source inspection, staging, cleaning, integration, profiling, and feature engineering. Tableau or Power BI should be used for the final dashboard.

## 2. Folder Structure

```text
data_processing/
  dataset/      raw source files only
  src/          reproducible Python pipeline modules
  staging/      generated cleaned source-level extracts
  output/       generated BI-ready tables and audit evidence
  docs/         generated and handoff documentation
  logs/         pipeline run logs
```

## 3. What Each Major Folder Contains

- `dataset/`: original supplied data files. Treat these as read-only.
- `src/`: Python modules. Use these to rerun or extend the pipeline.
- `staging/`: intermediate extracts generated from the workbook and CSV. Useful for checking source-level transformations.
- `output/`: final fact/dimension tables plus report evidence outputs.
- `docs/`: markdown documents for source inventory, quality reporting, audit, collaboration, and analysis narrative.
- `logs/`: run history from `python src/build_pipeline.py`.

## 4. Key Source Files

- `dataset/BHI_DATA_HQ_ED_Jan2010Dec2025.xlsx`: original BHI Healthcare Quarterly ED workbook.
- `dataset/20260416 NSW Health services.csv`: working NSW Health services metadata source.

## 5. Key Staging Files

- `staging/bhi_overall_results.csv`: staged BHI overall ED results, used for the primary fact table.
- `staging/bhi_results_by_triage.csv`: staged triage-level results, retained for audit or supplementary analysis.
- `staging/bhi_results_by_separation.csv`: staged separation-mode results, retained for audit or supplementary analysis.
- `staging/bhi_results_by_specified_times.csv`: staged 2025 specified-time results, outside the main analysis window.
- `staging/nsw_health_services.csv`: staged and standardised NSW services metadata.
- `staging/bhi_all_results_combined.csv`: combined staged BHI result sheets.

## 6. Key Output Files

- `output/fact_ed_hospital_quarter.csv`: main Tableau/Power BI fact table.
- `output/dim_hospital.csv`: hospital dimension with LHD, peer group, join status and ED metadata.
- `output/dim_time.csv`: quarter dimension from 2018 Q1 to 2024 Q4.
- `output/fact_ed_benchmark_summary.csv`: hospital-quarter priority summary for scorecards/rankings.
- `output/selected_measures.csv`: selected and excluded measure audit.
- `output/hospital_name_mapping_review.csv`: full hospital-name mapping audit.

## 7. Most Important Files For Report Writing

- `docs/source_inventory.md`: Task 1 and Task 2 source inspection evidence.
- `docs/data_quality_report.md`: high-level data quality evidence.
- `docs/report_ready_anomaly_missingness_summary.md`: concise Task 2A quality summary.
- `docs/manual_alias_evidence_table.md`: join/mapping appendix evidence.
- `docs/hd_rubric_audit.md`: strict readiness audit and remaining gaps.
- `docs/detailed_analysis_report.md`: analytical narrative and dashboard storyline preparation.

## 8. Most Important Files For Tableau / Power BI

Import these as the core model:

- `output/fact_ed_hospital_quarter.csv`
- `output/dim_hospital.csv`
- `output/dim_time.csv`
- `output/fact_ed_benchmark_summary.csv`

Recommended relationships:

- `fact_ed_hospital_quarter.hospital_name_std` to `dim_hospital.hospital_name_std`
- `fact_ed_hospital_quarter.quarter_end_date` to `dim_time.quarter_end_date`
- `fact_ed_benchmark_summary.hospital_name_std` to `dim_hospital.hospital_name_std`
- `fact_ed_benchmark_summary.quarter_end_date` to `dim_time.quarter_end_date`

## 9. Audit / Evidence Files

- `output/source_inventory.csv`: structured source inventory.
- `output/data_profile_summary.csv`: technical profiling output.
- `output/data_dictionary.csv`: column catalogue.
- `output/exclusions_log.csv`: documented exclusions.
- `output/unmatched_hospitals.csv`: hospitals requiring manual mapping review.
- `output/report_ready_anomaly_missingness_summary.csv`: concise quality summary for report use.
- `output/manual_alias_evidence_table.csv`: accepted/rejected alias evidence.

## 10. Recommended Working Sequence For Teammates

1. Read `README.md` for the project purpose and run command.
2. Read `docs/project_structure_guide.md` to understand folder ownership.
3. Review `docs/source_inventory.md` and `docs/data_quality_report.md` for report evidence.
4. Review `docs/detailed_analysis_report.md` before designing dashboard pages.
5. Import the BI-ready output files into Tableau or Power BI.
6. Build visuals and capture screenshots for Task 3 and Task 4.
7. Revisit `docs/hd_rubric_audit.md` before final submission.

## 11. What Should Not Be Edited Manually

- Do not edit files in `dataset/`.
- Do not manually edit generated files in `staging/` or `output/`; rerun the pipeline instead.
- Do not manually change fact/dimension CSVs inside Tableau/Power BI.
- Do not change manual aliases in code without recording the evidence in the report.

## 12. How To Rerun The Pipeline

From the project root:

```bash
python src/build_pipeline.py
```

This regenerates staging tables, BI-ready outputs, quality evidence and report-support documents.

## 13. Known Limitations / Review Items

- Three hospitals remain unmatched to NSW services metadata and need human review before using NSW address/ED metadata.
- Two hospitals in the full fact table do not appear in the latest quarter because their selected-measure records only occur in 2018.
- Current NSW services metadata can differ from historical BHI coverage; check `join_status`, `ed_status` and available quarters before interpreting hospital metadata.
- `ed_flag` means the NSW services source reports ED wait times; it should not be interpreted as a complete ED-existence field.
- The priority score is a transparent analyst-defined heuristic, not an official NSW Health performance score.
- Public source URLs and source-access dates still need to be added to the final written assignment.
