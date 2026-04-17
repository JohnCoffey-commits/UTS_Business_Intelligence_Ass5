# HD Rubric Audit

## Executive Summary

Verdict: **HD-capable after targeted revisions**.

The project is technically strong and reproducible. It has a modular ETL pipeline, direct `.xlsx` ingestion, staged extracts, a long BI-ready fact table, dimensions, source inventory, measure selection, mapping review, exclusion log, and quality profiling. It is a good foundation for Tableau or Power BI.

It is **not HD-ready as a full assignment submission yet** because the evidence layer is incomplete. The current project explains how the data is processed, but it does not yet provide enough Task 1 source justification, public dataset links, dashboard design rationale, interpretation framing, or report-ready anomaly evidence. Those gaps are mostly documentation and analytical-narrative gaps, not pipeline failures.

A material data-quality issue was found and fixed during this audit: low-confidence hospital-name candidates were previously carried into the final fact/dimension as if they were NSW metadata values. The pipeline now keeps those candidates only in the mapping review and leaves unresolved NSW metadata blank in the BI outputs.

## Area Ratings

| Area | Rating | Rationale |
|---|---|---|
| 1. Source handling | Good but needs revision | Raw files are preserved and workbook parsing is robust, but public source URLs and source-selection justification are missing from the project docs. |
| 2. Reproducibility | HD-ready | One-command pipeline, relative paths, deterministic outputs, modular source code, generated logs, and minimal dependencies. |
| 3. Data profiling quality | Good but needs revision | Row counts, column counts, data types, null percentages, distinct counts, duplicate checks, and numeric stats exist, but anomaly/outlier evidence is generic and not yet report-ready. |
| 4. Cleaning / transformation quality | HD-ready | Snake_case schema, text normalisation, quarter parsing, safe numeric casting, missing/suppression handling, measure direction, and staging are clear and reproducible. |
| 5. Join and mapping quality | Good but needs revision | Mapping is auditable and now avoids metadata leakage for unresolved matches, but manual aliases need stronger provenance and human confirmation before submission. |
| 6. Benchmark feature quality | Good but needs revision | QoQ, YoY, rolling average, ranks, peer/LHD gaps, persistence, volatility, and priority score are useful; priority-score weights remain analyst-defined and need academic justification/sensitivity discussion. |
| 7. Documentation quality | Good but needs revision | README, source inventory, and data-quality report exist, but they are too operational and not enough assignment/report oriented. |
| 8. Tableau / Power BI handoff quality | HD-ready | Fact/dimension tables are clean, long-format, importable, and decision-oriented. `fact_ed_benchmark_summary.csv` helps dashboard ranking. |
| 9. Assignment-rubric alignment | Good but needs revision | Strong for Task 2B and BI handoff; weaker for Task 1 source justification, Task 3 dashboard story, and Task 4 interpretation readiness. |
| 10. Overall HD readiness | Good but needs revision | The project is HD-capable, but the written report would be exposed if these evidence gaps are not addressed. |

## Rubric-by-Rubric Evaluation

### Task 1 - Data Acquisition and Loading

Rating: **Good but needs revision**.

What works:

- Raw source files are preserved in `dataset/`.
- The BHI workbook is read directly from `.xlsx`; no manual CSV conversion is used.
- The project builds a genuinely integrated analytical dataset by joining BHI hospital-level ED performance data to NSW Health services metadata.
- The source inventory identifies sheets, header rows, row counts, column counts, likely grain, and key fields.

Gaps:

- The README and source inventory do not include public dataset links.
- The project does not yet explain why these two datasets were selected compared with alternatives.
- The real-world decision value is implicit in feature names but not explicitly argued for the report.
- The NSW services CSV source provenance is not described beyond the filename.

Required fix:

- Add a short source-justification section to the report or README with public links, source owner, publication/access date, why each dataset is relevant, and how the join creates additional decision value.

### Task 2A - Data Exploration / Discovery / Cleaning / Profiling

Rating: **Good but needs revision**.

What works:

- `output/source_inventory.csv` records workbook and CSV structure.
- `output/data_profile_summary.csv` contains row count, column count, data type, distinct count, null count, null percentage, duplicate-key count, and numeric summaries.
- `output/data_dictionary.csv` provides a usable field catalogue.
- `docs/data_quality_report.md` summarises key checks.

Gaps:

- The profile output is more technical than report-ready.
- Outlier/anomaly checks are not explained with examples, thresholds, or a table of notable records.
- The data dictionary uses generic descriptions for many source-derived columns.
- Missing value treatment is documented at a high level but not broken down by measure, note symbol, or hospital.

Required fix:

- Add a report-ready quality summary table: missingness by selected measure, top note/suppression reasons, extreme priority-score hospitals, and any high/outlier values worth mentioning.

### Task 2B - Data Transformation / Wrangling / Mapping

Rating: **HD-ready with minor documentation caveats**.

What works:

- The pipeline stages raw-like but cleaned extracts for every expected BHI sheet and the NSW services CSV.
- Columns are normalised to `snake_case`.
- Reporting periods are converted to `year`, `quarter`, `year_quarter`, and `quarter_end_date`.
- Numeric conversion is safe and preserves raw values.
- Hospital and LHD keys are standardised.
- Join status, LHD consistency, ED metadata, unmatched records, selected measures, and exclusions are exported.
- The fact table is already long/tidy, so no dashboard-side reshaping is required for the main analysis.

Gaps:

- Manual hospital aliases are useful but need a short explanation of why each alias is accepted.
- `ed_flag` means "reports ED wait times", not "has an ED". This is documented in the dictionary but the field name can still be misread in a dashboard.

Required fix:

- In the report, explicitly state that `ed_flag = True` means the NSW services source says the facility reports ED wait times. It should not be interpreted as a complete ED-existence flag.

### Task 3 - Data Presentation Readiness

Rating: **Good but needs revision**.

What works:

- The final model supports Tableau/Power BI: `fact_ed_hospital_quarter.csv`, `dim_hospital.csv`, and `dim_time.csv`.
- Benchmark fields support common visuals: trend lines, ranking tables, heat maps, peer/LHD comparisons, and intervention-priority summaries.
- `fact_ed_benchmark_summary.csv` gives a hospital-quarter view for dashboard scorecards.

Gaps:

- The project docs do not explicitly recommend at least four visualisation types.
- There is no dashboard wireframe or page/story structure.
- The final handoff does not state which relationships to create in Tableau/Power BI.

Required fix:

- Add a dashboard handoff note with recommended visuals: statewide priority ranking, hospital trend line, LHD/peer-group comparison heat map, measure detail table, and selected-hospital drill-through.

### Task 4 - Interpretation Readiness

Rating: **Good but needs revision**.

What works:

- The engineered fields support trends, persistence, volatility, peer gaps, LHD gaps, and priority ranking.
- The priority score makes the dataset decision-oriented rather than purely descriptive.

Gaps:

- No current document translates the metrics into target-audience interpretation.
- There are no example insight statements or candidate hospitals to discuss.
- There is no explicit "what should managers do with this?" framing.

Required fix:

- Add a short interpretation guide for hospital executives / LHD planners: how to read priority score, what persistent underperformance means, how to compare peer group versus LHD, and what caveats apply.

## Specific Audit Questions

### Are the selected measures defensible and clearly documented?

Partly. The selected measures are defensible because they are hospital-level, quarterly, consistently available across 2018 Q1 to 2024 Q4, and come from `Overall results`. The `selected_measures.csv` file documents inclusion/exclusion reasons.

Weakness: the 80% non-null threshold and exclusion of subcategory sheets are conservative but need explicit justification in the report.

### Is `Overall results` alone sufficient for the main fact table?

Yes for a primary benchmarking fact table. It avoids mixing total ED performance with triage/separation-specific grains and gives a clean hospital-quarter-measure structure.

Not sufficient for every possible dashboard question. If the dashboard needs diagnosis by triage category or separation type, the staged triage/separation tables should be used as supplementary pages or appendices, not mixed into the primary fact without a grain-aware design.

### Are the unmatched hospitals handled acceptably?

After this audit fix, yes as a data-processing handoff. Unmatched hospitals remain in the final fact table, `join_status` identifies them, NSW metadata is blank, and suggested candidates are retained only in `hospital_name_mapping_review.csv`.

Human review is still required before submission if the report wants to use NSW address/ED metadata for Byron Central Hospital, Hawkesbury District Hospital, or South East Regional Hospital.

### Is the hospital-name mapping process auditable enough?

Mostly. The output includes raw BHI name, matched NSW name, standardised keys, match status, score, LHD keys, suggested candidate, and notes.

Weakness: manual aliases are coded in `src/config.py` but the assignment report should explain the evidence used to accept each alias. Without that explanation, a marker may treat manual matching as under-justified.

### Are the profiling outputs report-ready, or only technically useful?

They are useful but not fully report-ready. They support Task 2A evidence, but the student still needs a concise report table or screenshot that summarises the most important quality findings. The current profiling table is broad and technical.

### Does the final fact table make Tableau / Power BI dashboarding easy and defensible?

Yes. It is long-format, contains time fields, hospital keys, LHD, peer group, measure metadata, numeric values, join flags, and benchmark features. The `dim_hospital` and `dim_time` tables support a clean star-style model.

### Is the benchmark-direction logic clear enough for report writing?

Mostly. Time measures are lower-is-better and target-compliance percentages are higher-is-better. This is documented in README and the data quality report.

Weakness: the logic is inferred from measure names. It is acceptable for this measure set, but the report should state that measure direction was rule-based and reviewed against selected measure names.

### Is the `priority_score` transparent and justifiable enough?

Transparent, but not yet academically justified enough. The formula is documented, but the weighting scheme is analyst-defined. For HD, the report should explain why underperformance gap and persistence receive the largest weights and should note that the score is a prioritisation heuristic, not an official NSW Health metric.

### Are there hidden assumptions that should be surfaced?

Yes:

- 2018 Q1 to 2024 Q4 is chosen to avoid the 2025 measure-structure change and to give a recent seven-year trend window.
- `Overall results` is chosen as the main fact to avoid mixed grains.
- `ed_flag` means reporting ED wait times, not necessarily ED existence.
- Manual aliases are trusted only for obvious name variants.
- Low-confidence fuzzy candidates are not joined.
- Peer-group averages are calculated from available hospital records in the final fact, not from separate BHI peer-group aggregate rows.
- Priority score is an analyst-defined heuristic.

### Could a marker question the validity of the analysis?

Yes, mainly on these points:

- Missing public source links and source-selection justification.
- Manual hospital aliases without written evidence.
- Priority-score weights without rationale or sensitivity discussion.
- Lack of report-ready anomaly/outlier evidence.
- Possible confusion between "not reporting wait times" and "no ED" if `ed_flag` is interpreted casually.

## Strengths

- Reproducible one-command pipeline.
- Raw files are not overwritten.
- Workbook is parsed directly and expected sheets are staged.
- Source inventory captures headers, worksheet types, row counts, dimensions, and likely grain.
- Tidy hospital-quarter-measure fact table is suitable for BI tools.
- Join status, mapping review, exclusions, and unmatched records are visible.
- Benchmark features support managerial prioritisation.
- Final outputs align with Tableau/Power BI modelling conventions.

## Weaknesses

- Source provenance and public links are not yet documented.
- Profiling is technically complete but not yet strongly report-oriented.
- Manual matching needs explicit evidence.
- Dashboard/story guidance is missing.
- Interpretation guidance is too thin for Task 4.
- Priority score is transparent but needs stronger academic rationale.

## Ranked Issue List

### Critical

1. **Unmatched hospital candidates leaked into final metadata - fixed**
   - What was wrong: Unmatched records carried nearest-candidate NSW names into final outputs, causing incorrect ED status/address/LHD metadata for unresolved hospitals.
   - Why it matters: This could invalidate dashboards and make a marker question join integrity.
   - Fix implemented: Low-confidence candidates now remain only in mapping-review suggestion fields; final fact/dimension NSW metadata is blank for unmatched hospitals.

### Important

2. **Task 1 source justification is incomplete**
   - What is weak: No public source links, access dates, source-owner explanation, or dataset-selection rationale.
   - Why it matters: Task 1 explicitly assesses data acquisition and source justification.
   - Exact fix: Add a source section to the report/README with original BHI and NSW Health service source links, source owner, download/access date, dataset purpose, and why the join adds value.

3. **Manual hospital aliases need written provenance**
   - What is weak: Aliases are auditable in output but not justified one-by-one.
   - Why it matters: Hospital-name matching is a high-risk integration step.
   - Exact fix: Add `manual_alias_reason` or a short appendix explaining each accepted manual alias using source names, LHD consistency, and obvious facility-name variants.

4. **Profiling evidence is not fully report-ready**
   - What is weak: Current profile is a technical wide table, not a concise analytical quality summary.
   - Why it matters: Task 2A expects clear exploration, profiling, anomalies, and quality issues.
   - Exact fix: Add a table of selected-measure missingness, top note symbols, high/low outliers by measure, and a short interpretation of what these quality issues mean.

5. **Priority score needs stronger justification**
   - What is weak: Formula is transparent but weights are analyst-defined.
   - Why it matters: A marker may ask why this score is valid.
   - Exact fix: Document it as a heuristic, justify the weights, and include a caveat that it is not an official performance metric.

6. **Dashboard handoff lacks visualisation plan**
   - What is weak: Outputs support BI, but docs do not describe four visualisation types or a dashboard story.
   - Why it matters: Task 3 requires presentation readiness, not just CSV exports.
   - Exact fix: Add a Tableau/Power BI guide with model relationships and recommended visuals.

7. **Task 4 interpretation framing is incomplete**
   - What is weak: No target-audience guidance or example insight statements.
   - Why it matters: Task 4 assesses trends, patterns, anomalies, and decisions.
   - Exact fix: Add interpretation notes for hospital executives/LHD planners and example questions the dashboard should answer.

### Nice To Improve

8. **Field name `ed_flag` can be misread**
   - What is weak: It means "reports wait times", not simply "has emergency department".
   - Why it matters: Dashboard users may misinterpret it.
   - Exact fix: Either rename to `ed_wait_times_reporting_flag` in a future revision or use clear labels in Tableau/Power BI.

9. **Data dictionary has generic descriptions for many columns**
   - What is weak: Some fields say "Pipeline-generated field from source data or documented transformation."
   - Why it matters: HD documentation should reduce ambiguity.
   - Exact fix: Add descriptions for all final fact and dimension columns.

10. **No screenshot checklist exists**
    - What is weak: The project does not tell the student which outputs to capture for the written report.
    - Why it matters: Screenshots/tables can strengthen Task 1 and Task 2 evidence.
    - Exact fix: Capture screenshots of source inventory, selected measures, data-quality report, mapping review, model relationships, and final dashboard pages.

## Evidence Recommended For The Written Report

Use these outputs as report evidence:

- Task 1: `docs/source_inventory.md`, `output/source_inventory.csv`, a source-justification table with public links and access dates.
- Task 2A: `output/data_profile_summary.csv`, `output/data_dictionary.csv`, `docs/data_quality_report.md`, plus a new concise quality-summary table.
- Task 2B: `output/hospital_name_mapping_review.csv`, `output/exclusions_log.csv`, staging table examples, and selected-measure logic.
- Task 3: `output/fact_ed_hospital_quarter.csv`, `output/dim_hospital.csv`, `output/dim_time.csv`, `output/fact_ed_benchmark_summary.csv`, and Tableau/Power BI model screenshots.
- Task 4: dashboard screenshots showing priority ranking, hospital trend, peer-group comparison, LHD comparison, and measure-level detail.

Recommended screenshots later:

- Project folder structure.
- Source inventory table.
- Selected measures table.
- Hospital mapping review, especially unmatched hospitals.
- Data quality summary.
- Tableau/Power BI relationship model.
- Dashboard overview page.
- Hospital drill-through/trend page.
- Priority ranking or intervention shortlist page.

## Fixes Implemented During This Audit

1. Fixed low-confidence hospital candidate leakage:
   - `nsw_name_raw`, address, ED status, and related NSW metadata are now blank for unmatched hospitals in final BI outputs.
   - Suggested low-confidence candidates are retained in `hospital_name_mapping_review.csv` under `suggested_nsw_name_raw`, `suggested_nsw_hospital_name_std`, and `suggested_nsw_lhd_std`.

2. Re-ran the pipeline after the fix:
   - `fact_ed_hospital_quarter.csv` still has 21,610 rows.
   - `dim_hospital.csv` still has 79 hospitals.
   - Unmatched hospitals remain 3.
   - Duplicate hospital-quarter-measure fact keys remain 0.

3. Added this formal audit report:
   - `docs/hd_rubric_audit.md`.

## Final Verdict

**HD-capable after targeted revisions.**

The ETL pipeline and BI handoff outputs are strong enough to support an HD-level submission, but the project documentation and report evidence are not yet enough on their own. Before moving to final submission, add source links and justification, a concise profiling/anomaly summary, manual-alias evidence, dashboard design rationale, and interpretation guidance. After those targeted revisions, the project should be a defensible foundation for Tableau or Power BI.

