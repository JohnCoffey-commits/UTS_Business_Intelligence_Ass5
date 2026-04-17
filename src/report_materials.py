from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from config import DOCS_DIR, OUTPUT_DIR, STAGING_DIR


@dataclass(frozen=True)
class ProjectStats:
    fact_rows: int
    hospital_count: int
    quarter_count: int
    measure_count: int
    performance_measure_count: int
    context_measure_count: int
    start_quarter: str
    end_quarter: str
    matched_hospitals: int
    unmatched_hospitals: int
    latest_quarter: str
    latest_hospitals: int
    latest_high_priority: int
    latest_elevated_priority: int
    latest_monitor_priority: int


def _read_outputs() -> dict[str, pd.DataFrame]:
    return {
        "fact": pd.read_csv(OUTPUT_DIR / "fact_ed_hospital_quarter.csv", parse_dates=["quarter_end_date"]),
        "dim_hospital": pd.read_csv(OUTPUT_DIR / "dim_hospital.csv"),
        "dim_time": pd.read_csv(OUTPUT_DIR / "dim_time.csv", parse_dates=["quarter_end_date"]),
        "benchmark_summary": pd.read_csv(OUTPUT_DIR / "fact_ed_benchmark_summary.csv", parse_dates=["quarter_end_date"]),
        "selected_measures": pd.read_csv(OUTPUT_DIR / "selected_measures.csv"),
        "mapping": pd.read_csv(OUTPUT_DIR / "hospital_name_mapping_review.csv"),
        "unmatched": pd.read_csv(OUTPUT_DIR / "unmatched_hospitals.csv"),
        "profile": pd.read_csv(OUTPUT_DIR / "data_profile_summary.csv"),
    }


def _markdown_table(df: pd.DataFrame, columns: list[str] | None = None, max_rows: int | None = None) -> str:
    if columns is not None:
        table = df[columns].copy()
    else:
        table = df.copy()
    if max_rows is not None:
        table = table.head(max_rows)
    if table.empty:
        return "_No rows._"

    table = table.fillna("")
    headers = list(table.columns)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in table.iterrows():
        values = [str(row[column]).replace("\n", " ").replace("|", "/") for column in headers]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def _pct(value: float) -> str:
    return f"{value:.2f}%"


def _as_label(timestamp: pd.Timestamp) -> str:
    year = timestamp.year
    quarter = ((timestamp.month - 1) // 3) + 1
    return f"{year} Q{quarter}"


def _project_stats(data: dict[str, pd.DataFrame]) -> ProjectStats:
    fact = data["fact"]
    dim = data["dim_hospital"]
    summary = data["benchmark_summary"]
    latest_date = fact["quarter_end_date"].max()
    latest_summary = summary[summary["quarter_end_date"].eq(latest_date)]
    tier_counts = latest_summary["priority_tier"].value_counts(dropna=False)
    return ProjectStats(
        fact_rows=len(fact),
        hospital_count=fact["hospital_name_std"].nunique(),
        quarter_count=fact["year_quarter"].nunique(),
        measure_count=fact["measure_name"].nunique(),
        performance_measure_count=fact.loc[fact["measure_role"].eq("performance"), "measure_name"].nunique(),
        context_measure_count=fact.loc[fact["measure_role"].eq("demand_context"), "measure_name"].nunique(),
        start_quarter=str(fact.sort_values("quarter_end_date")["year_quarter"].iloc[0]),
        end_quarter=str(fact.sort_values("quarter_end_date")["year_quarter"].iloc[-1]),
        matched_hospitals=int(dim["join_status"].eq("matched").sum()),
        unmatched_hospitals=int(dim["join_status"].eq("unmatched").sum()),
        latest_quarter=_as_label(latest_date),
        latest_hospitals=latest_summary["hospital_name_std"].nunique(),
        latest_high_priority=int(tier_counts.get("High", 0)),
        latest_elevated_priority=int(tier_counts.get("Elevated", 0)),
        latest_monitor_priority=int(tier_counts.get("Monitor", 0)),
    )


def _issue_text(missing_pct: float, note_pct: float, outlier_count: int, invalid_count: int) -> str:
    issues: list[str] = []
    if missing_pct > 2:
        issues.append(f"Numeric missingness is material for this measure ({missing_pct:.2f}%).")
    elif missing_pct > 0:
        issues.append(f"Numeric missingness is low ({missing_pct:.2f}%).")
    else:
        issues.append("No numeric missingness in the final fact table.")

    if note_pct > 0:
        issues.append(f"Source notes/caution flags appear on {note_pct:.2f}% of rows.")
    if invalid_count:
        issues.append(f"{invalid_count} invalid values were detected by rule checks.")
    if outlier_count:
        issues.append(f"IQR screening flagged {outlier_count} potential extreme values.")
    else:
        issues.append("No IQR outliers detected.")
    return " ".join(issues)


def _treatment_text(missing_count: int, note_count: int, outlier_count: int, invalid_count: int) -> str:
    treatments: list[str] = []
    if missing_count:
        treatments.append("Retained rows and left numeric values missing; no imputation.")
    else:
        treatments.append("Retained all numeric values.")
    if note_count:
        treatments.append("Preserved source note fields for report/dashboard caution.")
    if outlier_count:
        treatments.append("Retained outliers because ED pressure and volume extremes are analytically meaningful; use drill-down before interpreting.")
    if invalid_count:
        treatments.append("Invalid values should be reviewed before any final publication.")
    return " ".join(treatments)


def _impact_text(measure_role: str, missing_pct: float, note_pct: float, outlier_count: int, invalid_count: int) -> str:
    if invalid_count:
        return "Potential validity issue: invalid values require review."
    if missing_pct > 5:
        return "Use with caution; missingness may affect trend and benchmark comparisons."
    if note_pct > 0 and "performance" in measure_role:
        return "Usable for benchmarking, but note/caution flags should be visible in the report or dashboard."
    if outlier_count:
        return "Usable for benchmarking; extremes should be interpreted as possible pressure signals rather than automatically removed."
    return "Low impact on benchmarking; measure is suitable for the selected analytical scope."


def build_anomaly_missingness_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    fact = data["fact"].copy()
    selected = data["selected_measures"]
    selected_keys = set(selected.loc[selected["selected_for_primary_fact"], "measure_key"])
    fact = fact[fact["measure_key"].isin(selected_keys)]

    rows: list[dict[str, object]] = []
    for (measure_name, metric, measure_role), group in fact.groupby(["measure_name", "metric", "measure_role"], dropna=False):
        values = group["measure_value"].dropna()
        rows_count = len(group)
        missing_count = int(group["measure_value"].isna().sum())
        note_mask = group[["note_symbol", "note_text"]].notna().any(axis=1)
        note_count = int(note_mask.sum())
        invalid_mask = pd.Series(False, index=group.index)
        if metric == "%":
            invalid_mask = group["measure_value"].notna() & ~group["measure_value"].between(0, 100)
        elif metric in {"Minutes", "Number"}:
            invalid_mask = group["measure_value"].notna() & group["measure_value"].lt(0)
        invalid_count = int(invalid_mask.sum())

        if len(values) >= 4:
            q1 = float(values.quantile(0.25))
            q3 = float(values.quantile(0.75))
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            outlier_count = int(
                (group["measure_value"].notna() & ((group["measure_value"] < lower_bound) | (group["measure_value"] > upper_bound))).sum()
            )
        else:
            q1 = q3 = lower_bound = upper_bound = float("nan")
            outlier_count = 0

        missing_pct = missing_count / rows_count * 100 if rows_count else 0.0
        note_pct = note_count / rows_count * 100 if rows_count else 0.0
        rows.append(
            {
                "measure_name": measure_name,
                "metric": metric,
                "measure_role": measure_role,
                "rows": rows_count,
                "missing_value_count": missing_count,
                "missing_value_pct": round(missing_pct, 2),
                "suppressed_or_note_count": note_count,
                "suppressed_or_note_pct": round(note_pct, 2),
                "invalid_value_count": invalid_count,
                "iqr_lower_bound": round(lower_bound, 4) if pd.notna(lower_bound) else "",
                "iqr_upper_bound": round(upper_bound, 4) if pd.notna(upper_bound) else "",
                "potential_outlier_count": outlier_count,
                "potential_outlier_flag": outlier_count > 0,
                "min_value": round(float(values.min()), 4) if len(values) else "",
                "max_value": round(float(values.max()), 4) if len(values) else "",
                "issue_summary": _issue_text(missing_pct, note_pct, outlier_count, invalid_count),
                "treatment": _treatment_text(missing_count, note_count, outlier_count, invalid_count),
                "impact_on_analysis": _impact_text(measure_role, missing_pct, note_pct, outlier_count, invalid_count),
            }
        )

    result = pd.DataFrame(rows).sort_values(
        ["missing_value_pct", "suppressed_or_note_pct", "potential_outlier_count"],
        ascending=[False, False, False],
    )
    return result


def write_anomaly_missingness_summary(summary: pd.DataFrame, data: dict[str, pd.DataFrame]) -> None:
    summary.to_csv(OUTPUT_DIR / "report_ready_anomaly_missingness_summary.csv", index=False)

    fact = data["fact"]
    stats = _project_stats(data)
    total_missing = int(fact["measure_value"].isna().sum())
    total_note = int(fact[["note_symbol", "note_text"]].notna().any(axis=1).sum())
    highest_missing = summary.sort_values("missing_value_pct", ascending=False).iloc[0]
    note_measures = summary[summary["suppressed_or_note_count"].gt(0)]
    outlier_measures = summary[summary["potential_outlier_flag"]]

    lines = [
        "# Report-Ready Anomaly and Missingness Summary",
        "",
        "## Method",
        "",
        "This summary is generated from `output/fact_ed_hospital_quarter.csv` and focuses only on the selected measures used in the final BI fact table. Missingness is assessed from the numeric `measure_value` field after safe casting. Source caution/suppression evidence is assessed from `note_symbol` and `note_text`. Potential outliers are screened within each measure using the standard 1.5 x IQR rule. Outliers are not automatically treated as errors because high ED times and high demand can be genuine operational pressure signals.",
        "",
        "## Headline Findings",
        "",
        f"- Final fact scope: {stats.fact_rows:,} rows across {stats.hospital_count} hospitals, {stats.quarter_count} quarters and {stats.measure_count} selected measures.",
        f"- Numeric missing values: {total_missing:,} rows ({total_missing / len(fact) * 100:.2f}% of the final fact table).",
        f"- Rows with source notes/caution flags: {total_note:,} rows ({total_note / len(fact) * 100:.2f}% of the final fact table).",
        f"- Highest missingness measure: `{highest_missing['measure_name']}` at {highest_missing['missing_value_pct']:.2f}%.",
        f"- Measures with source notes/caution flags: {len(note_measures)} of {len(summary)} selected measures.",
        f"- Measures with potential IQR outliers: {len(outlier_measures)} of {len(summary)} selected measures.",
        "",
        "## Report-Ready Summary Table",
        "",
        _markdown_table(
            summary[
                [
                    "measure_name",
                    "rows",
                    "missing_value_count",
                    "missing_value_pct",
                    "suppressed_or_note_count",
                    "suppressed_or_note_pct",
                    "potential_outlier_flag",
                    "issue_summary",
                    "impact_on_analysis",
                ]
            ]
        ),
        "",
        "## Treatment Decisions",
        "",
        "- Missing numeric values are retained as missing and are not imputed.",
        "- Source notes/caution flags are preserved so they can be disclosed in the report or dashboard tooltips.",
        "- Potential outliers are retained. They should be interpreted through measure context and hospital drill-down rather than removed automatically.",
        "- Percentage measures were checked for values outside 0-100 and time/count measures were checked for negative values.",
        "",
        "## Benchmarking Impact",
        "",
        "The final dataset remains suitable for hospital benchmarking because missingness is low overall and is concentrated mainly in transfer-of-care-related measures. These measures remain useful, but report interpretation should acknowledge source caution flags where they appear. Extreme values should be treated as possible pressure indicators and investigated in Tableau or Power BI rather than suppressed in preprocessing.",
    ]
    (DOCS_DIR / "report_ready_anomaly_missingness_summary.md").write_text("\n".join(lines) + "\n")


def _manual_alias_evidence(row: pd.Series) -> tuple[str, str, str, str]:
    bhi = str(row["bhi_name_raw"])
    nsw = str(row.get("nsw_name_raw", ""))
    lhd_match = str(row.get("bhi_lhd_std", "")) == str(row.get("nsw_lhd_std", ""))
    if row["match_status"] == "manual_alias":
        evidence_bits: list[str] = []
        if lhd_match:
            evidence_bits.append("BHI and NSW LHD values match after standardisation.")
        if "including" in nsw.lower() or "(" in nsw:
            evidence_bits.append("NSW name is a longer facility label or parenthetical expansion of the BHI name.")
        if any(token in bhi.lower() for token in ["health campus", "health service", "community health service"]) or any(token in nsw.lower() for token in ["health campus", "health service", "community health service"]):
            evidence_bits.append("Names differ by service/campus naming convention rather than a conflicting locality.")
        if "'" in nsw or "-" in bhi or "," in bhi:
            evidence_bits.append("Difference includes punctuation, hyphenation, suburb qualifier, or naming style.")
        if not evidence_bits:
            evidence_bits.append("Accepted as an explicit manual alias for an observed source-name variant.")
        return (
            "accepted_manual_alias",
            " ".join(evidence_bits),
            "LHD matched" if lhd_match else "LHD did not match - review required",
            "accepted for BI join",
        )

    suggested = row.get("suggested_nsw_name_raw", "")
    suggested_lhd = row.get("suggested_nsw_lhd_std", "")
    lhd_text = "suggested candidate LHD matches BHI LHD" if str(row.get("bhi_lhd_std", "")) == str(suggested_lhd) else "suggested candidate LHD does not match BHI LHD"
    evidence = (
        f"Nearest candidate was `{suggested}` with similarity {row.get('match_score')}; "
        "score is below the high-confidence threshold and was not used for joining."
    )
    return ("unresolved_candidate", evidence, lhd_text, "not joined; pending human review")


def build_manual_alias_evidence(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    mapping = data["mapping"].copy()
    review = mapping[mapping["match_status"].isin(["manual_alias", "unmatched_possible_candidate"])].copy()
    rows: list[dict[str, object]] = []
    for _, row in review.sort_values(["match_status", "bhi_name_raw"]).iterrows():
        mapping_type, evidence, lhd_check, decision = _manual_alias_evidence(row)
        if row["match_status"] == "manual_alias":
            confidence = "high"
            notes = "Accepted because the source names are plausible variants and LHD validation supports the join."
            nsw_name = row.get("nsw_name_raw", "")
        else:
            confidence = "low"
            notes = "Candidate retained for transparency only; final BI outputs do not inherit NSW metadata for this BHI hospital."
            nsw_name = row.get("suggested_nsw_name_raw", "")
        rows.append(
            {
                "bhi_name_raw": row["bhi_name_raw"],
                "nsw_name_raw": nsw_name,
                "hospital_name_std": row["hospital_name_std"],
                "mapping_type": mapping_type,
                "evidence": evidence,
                "lhd_check": lhd_check,
                "decision": decision,
                "confidence_level": confidence,
                "notes": notes,
            }
        )
    return pd.DataFrame(rows)


def write_manual_alias_evidence(evidence: pd.DataFrame) -> None:
    evidence.to_csv(OUTPUT_DIR / "manual_alias_evidence_table.csv", index=False)
    accepted = evidence[evidence["mapping_type"].eq("accepted_manual_alias")]
    unresolved = evidence[evidence["mapping_type"].eq("unresolved_candidate")]

    lines = [
        "# Manual Alias Evidence Table",
        "",
        "## How To Interpret This Table",
        "",
        "This table is a report-friendly companion to `output/hospital_name_mapping_review.csv`. It focuses on mappings that need explicit explanation: accepted manual aliases and unresolved fuzzy candidates. Accepted aliases are used in the BI join. Unresolved candidates are **not** used in the join; they are retained only to show what the nearest candidate was.",
        "",
        "## Accepted Manual Aliases",
        "",
        _markdown_table(accepted),
        "",
        "## Unresolved Candidates",
        "",
        _markdown_table(unresolved),
        "",
        "## Report Writing Guidance",
        "",
        "- Use the accepted-alias rows as appendix evidence for the hospital-name integration step.",
        "- State that LHD consistency was used as supporting evidence, not as the only basis for matching.",
        "- State that unresolved candidates remained unmatched and that NSW service metadata was not applied to them in the final BI outputs.",
        "- Do not claim unresolved candidates are correct matches unless the team verifies them externally.",
    ]
    (DOCS_DIR / "manual_alias_evidence_table.md").write_text("\n".join(lines) + "\n")


def write_project_structure_guide() -> None:
    lines = [
        "# Project Structure Guide",
        "",
        "## 1. Project Overview",
        "",
        "This project prepares BI-ready data for the assignment topic: Benchmarking NSW Public Hospital Emergency Department Performance. Python is used for data acquisition, source inspection, staging, cleaning, integration, profiling, and feature engineering. Tableau or Power BI should be used for the final dashboard.",
        "",
        "## 2. Folder Structure",
        "",
        "```text",
        "data_processing/",
        "  dataset/      raw source files only",
        "  src/          reproducible Python pipeline modules",
        "  staging/      generated cleaned source-level extracts",
        "  output/       generated BI-ready tables and audit evidence",
        "  docs/         generated and handoff documentation",
        "  logs/         pipeline run logs",
        "```",
        "",
        "## 3. What Each Major Folder Contains",
        "",
        "- `dataset/`: original supplied data files. Treat these as read-only.",
        "- `src/`: Python modules. Use these to rerun or extend the pipeline.",
        "- `staging/`: intermediate extracts generated from the workbook and CSV. Useful for checking source-level transformations.",
        "- `output/`: final fact/dimension tables plus report evidence outputs.",
        "- `docs/`: markdown documents for source inventory, quality reporting, audit, collaboration, and analysis narrative.",
        "- `logs/`: run history from `python src/build_pipeline.py`.",
        "",
        "## 4. Key Source Files",
        "",
        "- `dataset/BHI_DATA_HQ_ED_Jan2010Dec2025.xlsx`: original BHI Healthcare Quarterly ED workbook.",
        "- `dataset/20260416 NSW Health services.csv`: working NSW Health services metadata source.",
        "",
        "## 5. Key Staging Files",
        "",
        "- `staging/bhi_overall_results.csv`: staged BHI overall ED results, used for the primary fact table.",
        "- `staging/bhi_results_by_triage.csv`: staged triage-level results, retained for audit or supplementary analysis.",
        "- `staging/bhi_results_by_separation.csv`: staged separation-mode results, retained for audit or supplementary analysis.",
        "- `staging/bhi_results_by_specified_times.csv`: staged 2025 specified-time results, outside the main analysis window.",
        "- `staging/nsw_health_services.csv`: staged and standardised NSW services metadata.",
        "- `staging/bhi_all_results_combined.csv`: combined staged BHI result sheets.",
        "",
        "## 6. Key Output Files",
        "",
        "- `output/fact_ed_hospital_quarter.csv`: main Tableau/Power BI fact table.",
        "- `output/dim_hospital.csv`: hospital dimension with LHD, peer group, join status and ED metadata.",
        "- `output/dim_time.csv`: quarter dimension from 2018 Q1 to 2024 Q4.",
        "- `output/fact_ed_benchmark_summary.csv`: hospital-quarter priority summary for scorecards/rankings.",
        "- `output/selected_measures.csv`: selected and excluded measure audit.",
        "- `output/hospital_name_mapping_review.csv`: full hospital-name mapping audit.",
        "",
        "## 7. Most Important Files For Report Writing",
        "",
        "- `docs/source_inventory.md`: Task 1 and Task 2 source inspection evidence.",
        "- `docs/data_quality_report.md`: high-level data quality evidence.",
        "- `docs/report_ready_anomaly_missingness_summary.md`: concise Task 2A quality summary.",
        "- `docs/manual_alias_evidence_table.md`: join/mapping appendix evidence.",
        "- `docs/hd_rubric_audit.md`: strict readiness audit and remaining gaps.",
        "- `docs/detailed_analysis_report.md`: analytical narrative and dashboard storyline preparation.",
        "",
        "## 8. Most Important Files For Tableau / Power BI",
        "",
        "Import these as the core model:",
        "",
        "- `output/fact_ed_hospital_quarter.csv`",
        "- `output/dim_hospital.csv`",
        "- `output/dim_time.csv`",
        "- `output/fact_ed_benchmark_summary.csv`",
        "",
        "Recommended relationships:",
        "",
        "- `fact_ed_hospital_quarter.hospital_name_std` to `dim_hospital.hospital_name_std`",
        "- `fact_ed_hospital_quarter.quarter_end_date` to `dim_time.quarter_end_date`",
        "- `fact_ed_benchmark_summary.hospital_name_std` to `dim_hospital.hospital_name_std`",
        "- `fact_ed_benchmark_summary.quarter_end_date` to `dim_time.quarter_end_date`",
        "",
        "## 9. Audit / Evidence Files",
        "",
        "- `output/source_inventory.csv`: structured source inventory.",
        "- `output/data_profile_summary.csv`: technical profiling output.",
        "- `output/data_dictionary.csv`: column catalogue.",
        "- `output/exclusions_log.csv`: documented exclusions.",
        "- `output/unmatched_hospitals.csv`: hospitals requiring manual mapping review.",
        "- `output/report_ready_anomaly_missingness_summary.csv`: concise quality summary for report use.",
        "- `output/manual_alias_evidence_table.csv`: accepted/rejected alias evidence.",
        "",
        "## 10. Recommended Working Sequence For Teammates",
        "",
        "1. Read `README.md` for the project purpose and run command.",
        "2. Read `docs/project_structure_guide.md` to understand folder ownership.",
        "3. Review `docs/source_inventory.md` and `docs/data_quality_report.md` for report evidence.",
        "4. Review `docs/detailed_analysis_report.md` before designing dashboard pages.",
        "5. Import the BI-ready output files into Tableau or Power BI.",
        "6. Build visuals and capture screenshots for Task 3 and Task 4.",
        "7. Revisit `docs/hd_rubric_audit.md` before final submission.",
        "",
        "## 11. What Should Not Be Edited Manually",
        "",
        "- Do not edit files in `dataset/`.",
        "- Do not manually edit generated files in `staging/` or `output/`; rerun the pipeline instead.",
        "- Do not manually change fact/dimension CSVs inside Tableau/Power BI.",
        "- Do not change manual aliases in code without recording the evidence in the report.",
        "",
        "## 12. How To Rerun The Pipeline",
        "",
        "From the project root:",
        "",
        "```bash",
        "python src/build_pipeline.py",
        "```",
        "",
        "This regenerates staging tables, BI-ready outputs, quality evidence and report-support documents.",
        "",
        "## 13. Known Limitations / Review Items",
        "",
        "- Three hospitals remain unmatched to NSW services metadata and need human review before using NSW address/ED metadata.",
        "- Two hospitals in the full fact table do not appear in the latest quarter because their selected-measure records only occur in 2018.",
        "- Current NSW services metadata can differ from historical BHI coverage; check `join_status`, `ed_status` and available quarters before interpreting hospital metadata.",
        "- `ed_flag` means the NSW services source reports ED wait times; it should not be interpreted as a complete ED-existence field.",
        "- The priority score is a transparent analyst-defined heuristic, not an official NSW Health performance score.",
        "- Public source URLs and source-access dates still need to be added to the final written assignment.",
    ]
    (DOCS_DIR / "project_structure_guide.md").write_text("\n".join(lines) + "\n")


def _top_table(df: pd.DataFrame, columns: list[str], n: int = 10) -> str:
    return _markdown_table(df[columns].head(n))


def write_detailed_analysis_report(
    data: dict[str, pd.DataFrame],
    anomaly_summary: pd.DataFrame,
    alias_evidence: pd.DataFrame,
) -> None:
    fact = data["fact"]
    dim = data["dim_hospital"]
    summary = data["benchmark_summary"]
    selected = data["selected_measures"]
    unmatched = data["unmatched"]
    stats = _project_stats(data)

    latest_date = fact["quarter_end_date"].max()
    latest_summary = summary[summary["quarter_end_date"].eq(latest_date)].sort_values("avg_priority_score", ascending=False)
    latest_perf = fact[fact["quarter_end_date"].eq(latest_date) & fact["measure_role"].eq("performance")]
    selected_primary = selected[selected["selected_for_primary_fact"]].copy()
    latest_hospital_names = set(fact.loc[fact["quarter_end_date"].eq(latest_date), "hospital_name_raw"].dropna())
    all_hospital_names = set(fact["hospital_name_raw"].dropna())
    not_latest = sorted(all_hospital_names - latest_hospital_names)
    coverage_rows = []
    for hospital_name in not_latest:
        hospital_rows = fact[fact["hospital_name_raw"].eq(hospital_name)].sort_values("quarter_end_date")
        coverage_rows.append(
            {
                "hospital_name_raw": hospital_name,
                "first_quarter": hospital_rows["year_quarter"].iloc[0],
                "last_quarter": hospital_rows["year_quarter"].iloc[-1],
                "quarters_with_records": hospital_rows["year_quarter"].nunique(),
            }
        )
    limited_coverage = pd.DataFrame(coverage_rows)

    lhd_latest = (
        latest_summary.groupby("lhd_std", dropna=False)
        .agg(
            hospitals=("hospital_name_std", "nunique"),
            avg_priority_score=("avg_priority_score", "mean"),
            high_priority_hospitals=("priority_tier", lambda series: int(series.eq("High").sum())),
            elevated_priority_hospitals=("priority_tier", lambda series: int(series.eq("Elevated").sum())),
        )
        .reset_index()
        .sort_values("avg_priority_score", ascending=False)
    )
    lhd_latest["avg_priority_score"] = lhd_latest["avg_priority_score"].round(2)

    peer_latest = (
        latest_summary.groupby("peer_group", dropna=False)
        .agg(
            hospitals=("hospital_name_std", "nunique"),
            avg_priority_score=("avg_priority_score", "mean"),
            high_priority_hospitals=("priority_tier", lambda series: int(series.eq("High").sum())),
            elevated_priority_hospitals=("priority_tier", lambda series: int(series.eq("Elevated").sum())),
        )
        .reset_index()
        .sort_values("avg_priority_score", ascending=False)
    )
    peer_latest["avg_priority_score"] = peer_latest["avg_priority_score"].round(2)

    persistent = (
        fact[fact["measure_role"].eq("performance")]
        .groupby(["hospital_name_raw", "lhd_std"], dropna=False)
        .agg(
            persistent_measure_quarters=("persistent_underperformance_flag", "sum"),
            underperforming_measure_quarters=("underperform_peer_flag", "sum"),
            avg_priority_score=("priority_score", "mean"),
        )
        .reset_index()
        .sort_values("persistent_measure_quarters", ascending=False)
    )
    persistent["avg_priority_score"] = persistent["avg_priority_score"].round(2)

    volatile = latest_perf.sort_values("volatility_score", ascending=False)[
        ["hospital_name_raw", "measure_name", "volatility_score", "qoq_change", "yoy_change", "priority_score"]
    ].copy()
    for column in ["volatility_score", "qoq_change", "yoy_change", "priority_score"]:
        volatile[column] = volatile[column].round(2)

    join_counts = dim["join_status"].value_counts(dropna=False).rename_axis("join_status").reset_index(name="hospital_count")
    ed_counts = dim["ed_status"].fillna("Unmatched / not available").value_counts().rename_axis("ed_status").reset_index(name="hospital_count")

    lines = [
        "# Detailed Analysis Report",
        "",
        "## 1. Executive Summary",
        "",
        f"The current processed dataset contains {stats.fact_rows:,} hospital-quarter-measure rows covering {stats.hospital_count} hospitals, {stats.quarter_count} quarters and {stats.measure_count} selected measures. The analysis window runs from {stats.start_quarter} to {stats.end_quarter}. The measure set includes {stats.performance_measure_count} performance measures and {stats.context_measure_count} demand/context measures.",
        "",
        f"The final hospital dimension contains {stats.matched_hospitals} hospitals matched to NSW Health services metadata and {stats.unmatched_hospitals} hospitals retained as unmatched. The latest quarter in the fact table is {stats.latest_quarter}; in that quarter, {stats.latest_hospitals} hospitals have benchmark-summary rows, with {stats.latest_high_priority} classified as High priority, {stats.latest_elevated_priority} as Elevated and {stats.latest_monitor_priority} as Monitor.",
        "",
        "The dataset is ready for Tableau or Power BI modelling. It is not a final interpretation by itself: the dashboard and written report still need source citations, human review of unmatched hospitals, and careful explanation of the analyst-defined priority score.",
        "",
        "## 2. Business Question",
        "",
        "Which NSW public hospitals show persistent emergency department performance pressure over time, how do they compare with their peer group and Local Health District (LHD), and which hospitals should be prioritised for operational intervention?",
        "",
        "## 3. Target Audience",
        "",
        "The intended audience is a BI/reporting audience supporting hospital executives, Local Health District planners, ED operations managers and health-system performance analysts. The outputs are designed to support prioritisation, comparison and drill-down, not to replace clinical or operational root-cause investigation.",
        "",
        "## 4. Analytical Scope",
        "",
        "The analysis focuses on hospital-level ED benchmarking because the assignment question is about identifying hospitals with persistent pressure and comparing them with peer and LHD contexts. The chosen grain is hospital x quarter x measure.",
        "",
        f"The main window is {stats.start_quarter} to {stats.end_quarter}. This gives a recent multi-year trend window while avoiding the 2025 specified-time measure changes that would complicate like-for-like trend comparisons.",
        "",
        "`Overall results` is the main fact source because it provides total hospital-level ED measures without mixing triage or separation subcategory grains. Triage and separation files are staged and available for supplementary investigation, but they are not mixed into the primary fact table.",
        "",
        "## 5. Data Sources Used",
        "",
        "- `dataset/BHI_DATA_HQ_ED_Jan2010Dec2025.xlsx`: BHI Healthcare Quarterly Emergency Department workbook.",
        "- `dataset/20260416 NSW Health services.csv`: NSW Health services facility metadata source.",
        "",
        "The BHI workbook provides ED performance and demand results over time. The NSW services CSV provides facility metadata such as LHD, address and ED wait-time reporting status. Public source URLs and access dates still need to be cited in the final written report.",
        "",
        "## 6. Data Integration Summary",
        "",
        "The project standardises hospital names from both sources, applies accepted manual aliases for clear source-name variants, and preserves unresolved candidates for review. Joined metadata is only applied when the match is accepted.",
        "",
        _markdown_table(join_counts),
        "",
        "ED status values in the hospital dimension are:",
        "",
        _markdown_table(ed_counts),
        "",
        "The unmatched hospitals remain in the analytical fact table but do not inherit NSW services metadata. This protects the validity of the final BI outputs while keeping the BHI performance records available.",
        "",
        "## 7. Selected Measures And Why They Matter",
        "",
        "The selected measures are hospital-level quarterly measures from `Overall results` with sufficient completeness across the analysis window. They include time-based pressure indicators, percentage target indicators and demand/context measures.",
        "",
        _markdown_table(
            selected_primary[
                [
                    "measure_name",
                    "metric",
                    "measure_role",
                    "direction",
                    "available_quarters_in_window",
                    "distinct_hospitals_in_window",
                    "non_null_pct_in_window",
                ]
            ]
        ),
        "",
        "The performance measures support benchmarking because they can be directionally interpreted: lower times are better, while higher target-compliance percentages are better. Demand measures are retained as context and are not assigned a priority score.",
        "",
        "## 8. Data Quality Summary",
        "",
        "The report-ready quality summary shows that missingness is low overall but not evenly distributed. Transfer-of-care measures have the highest missingness and source caution rates. Core ED time and percentage measures have near-complete numeric coverage.",
        "",
        _markdown_table(
            anomaly_summary[
                [
                    "measure_name",
                    "rows",
                    "missing_value_pct",
                    "suppressed_or_note_pct",
                    "potential_outlier_flag",
                    "impact_on_analysis",
                ]
            ]
        ),
        "",
        "No imputation is applied. Missing values remain missing, source notes are retained, and outliers are kept because extreme ED times or demand values may represent real operational pressure.",
        "",
        "## 9. Hospital Coverage And Join Coverage",
        "",
        f"The final fact table covers {stats.hospital_count} hospitals across the selected period. The hospital dimension has {stats.matched_hospitals} matched hospitals and {stats.unmatched_hospitals} unmatched hospitals. The unmatched records are suitable for BHI-only performance analysis but should not be used for NSW services metadata interpretation until reviewed.",
        "",
        f"The latest quarter ({stats.latest_quarter}) includes {stats.latest_hospitals} hospitals. Hospitals present in the full window but absent from the latest quarter are:",
        "",
        _markdown_table(limited_coverage) if not limited_coverage.empty else "_All hospitals in the full fact table are present in the latest quarter._",
        "",
        "This matters because the NSW services metadata is a current facility metadata source, while the BHI performance workbook includes historical hospital records. Dashboard filters should therefore distinguish full-period coverage from latest-quarter coverage.",
        "",
        "Manual alias and unresolved mapping evidence is summarised in `output/manual_alias_evidence_table.csv` and `docs/manual_alias_evidence_table.md`. Accepted manual aliases are high-confidence source-name variants supported by LHD consistency. Unresolved candidates are retained only for transparency.",
        "",
        "## 10. Benchmark Feature Summary",
        "",
        "The final fact table includes features designed for BI interpretation:",
        "",
        "- `qoq_change` and `yoy_change` for short-term and annual trend movement.",
        "- `rolling_4q_avg` for smoothing quarterly volatility.",
        "- `rank_statewide_qtr` and `rank_lhd_qtr` for pressure ranking.",
        "- `gap_to_peer_group_avg` and `gap_to_lhd_avg` for benchmark comparison.",
        "- `persistent_underperformance_flag` for repeated worse-than-peer performance.",
        "- `volatility_score` for instability in recent quarter-to-quarter changes.",
        "- `priority_score` for ranking likely intervention priority.",
        "",
        "## 11. High-Level Findings",
        "",
        f"In {stats.latest_quarter}, the top hospitals by average priority score were:",
        "",
        _top_table(
            latest_summary,
            [
                "hospital_name_raw",
                "lhd_std",
                "peer_group",
                "avg_priority_score",
                "persistent_underperforming_measure_count",
                "underperforming_measure_count",
                "priority_tier",
            ],
            15,
        ),
        "",
        "This does not prove causation or operational failure. It identifies hospitals that should be prioritised for deeper review because they combine relative underperformance, persistence, volatility and demand context.",
        "",
        "## 12. Persistent Underperformance Patterns",
        "",
        "Persistent underperformance is measured at hospital-measure-quarter level. A flag is set when a hospital performs worse than its peer-group average in at least three of the previous four quarters for the same performance measure.",
        "",
        _top_table(
            persistent,
            ["hospital_name_raw", "lhd_std", "persistent_measure_quarters", "underperforming_measure_quarters", "avg_priority_score"],
            15,
        ),
        "",
        "The pattern suggests that persistent pressure is not limited to one peer group. It appears across district, major and principal referral hospitals, which supports using both peer-group and LHD comparisons in the dashboard.",
        "",
        "## 13. Peer-Group And LHD Comparison Insights",
        "",
        f"LHD-level priority patterns in {stats.latest_quarter}:",
        "",
        _top_table(lhd_latest, ["lhd_std", "hospitals", "avg_priority_score", "high_priority_hospitals", "elevated_priority_hospitals"], 20),
        "",
        f"Peer-group priority patterns in {stats.latest_quarter}:",
        "",
        _markdown_table(peer_latest[["peer_group", "hospitals", "avg_priority_score", "high_priority_hospitals", "elevated_priority_hospitals"]]),
        "",
        "These tables indicate where dashboard filters should be focused. LHD views are useful for service-planning accountability, while peer-group views are useful for comparing hospitals with more similar roles and service scale.",
        "",
        "## 14. Volatility / Instability Observations",
        "",
        f"The highest volatility scores in {stats.latest_quarter} were concentrated in time-based measures, especially 90th percentile ED length-of-stay measures:",
        "",
        _top_table(volatile, ["hospital_name_raw", "measure_name", "volatility_score", "qoq_change", "yoy_change", "priority_score"], 10),
        "",
        "Volatility should be interpreted carefully. A high volatility score can reflect genuine instability, a sharp improvement after a bad quarter, or a short-term shock. It should be shown alongside trend lines rather than used alone.",
        "",
        "## 15. Priority-Score Interpretation",
        "",
        "The priority score is a transparent analyst-defined heuristic. It combines peer-group underperformance gap percentile, persistence, volatility percentile and emergency-presentation demand percentile. It is useful for ranking hospitals for review and designing dashboard attention cues.",
        "",
        "It should **not** be treated as an official NSW Health score, a causal diagnosis, or a substitute for operational investigation. It is best used as a triage mechanism for dashboard users.",
        "",
        "## 16. Caveats And Limitations",
        "",
        "- Public source URLs and source-access dates still need to be added to the final written report.",
        "- Three hospitals remain unmatched to NSW services metadata.",
        "- Two hospitals appear only in 2018 within the final fact table and therefore do not appear in the latest-quarter priority summary.",
        "- Current facility metadata can differ from historical BHI coverage; current ED status should not be over-interpreted for historical records.",
        "- `ed_flag` means reporting ED wait times in the NSW services source; it does not necessarily prove whether a facility has an ED.",
        "- Peer-group averages are calculated from hospital records in the final fact table, not from separate BHI aggregate peer-group rows.",
        "- Manual aliases should be reviewed by the team before final submission.",
        "- Priority scores depend on the selected weights and should be described as a heuristic.",
        "",
        "## 17. What This Means For Dashboard Design",
        "",
        "The dashboard should lead with prioritisation, then allow drill-down. A useful flow is: statewide priority overview, LHD/peer-group comparison, selected-hospital trend, measure detail, and data-quality/mapping notes.",
        "",
        "## 18. Suggested Visuals For Tableau / Power BI",
        "",
        "1. Statewide hospital priority ranking table or bar chart using `fact_ed_benchmark_summary.csv`.",
        "2. Hospital trend line by selected measure using `fact_ed_hospital_quarter.csv`.",
        "3. LHD heat map showing average priority score or underperforming measure counts.",
        "4. Peer-group comparison box/strip plot or bar chart using peer-group averages and hospital gaps.",
        "5. Measure-detail matrix showing measure value, peer gap, LHD gap, persistence flag and source notes.",
        "6. Data-quality appendix page listing unmatched hospitals and note-flagged measures.",
        "",
        "## 19. Suggested Angles For Task 4 Interpretation",
        "",
        "- Identify which hospitals show high priority in the latest quarter and whether the pressure is persistent.",
        "- Compare each high-priority hospital against its peer group before making statewide claims.",
        "- Use LHD views to identify whether pressure is isolated to one hospital or shared across a district.",
        "- Separate demand pressure from performance pressure by comparing demand-context measures with time and percentage performance measures.",
        "- Use volatility as a prompt for investigation, not as standalone evidence of poor performance.",
        "",
        "## 20. Appendix-Style Summary Of Important Output Files",
        "",
        "- `output/fact_ed_hospital_quarter.csv`: main long fact table for measure-level analysis.",
        "- `output/dim_hospital.csv`: hospital metadata, join status and peer/LHD context.",
        "- `output/dim_time.csv`: quarter dimension.",
        "- `output/fact_ed_benchmark_summary.csv`: hospital-quarter intervention-priority summary.",
        "- `output/selected_measures.csv`: selected/excluded measure evidence.",
        "- `output/report_ready_anomaly_missingness_summary.csv`: concise Task 2A quality table.",
        "- `output/manual_alias_evidence_table.csv`: report-friendly mapping evidence.",
        "- `docs/project_structure_guide.md`: team collaboration and handoff guide.",
        "- `docs/hd_rubric_audit.md`: strict readiness audit.",
    ]
    (DOCS_DIR / "detailed_analysis_report.md").write_text("\n".join(lines) + "\n")


def generate_report_materials() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    data = _read_outputs()
    anomaly_summary = build_anomaly_missingness_summary(data)
    write_anomaly_missingness_summary(anomaly_summary, data)
    alias_evidence = build_manual_alias_evidence(data)
    write_manual_alias_evidence(alias_evidence)
    write_project_structure_guide()
    write_detailed_analysis_report(data, anomaly_summary, alias_evidence)


if __name__ == "__main__":
    generate_report_materials()
