import logging
from pathlib import Path

import pandas as pd

from config import BHI_WORKBOOK, DOCS_DIR, LOG_DIR, NSW_SERVICES_CSV, OUTPUT_DIR, STAGING_DIR
from docs import exclusions_log, readme_text
from inventory import build_source_inventory
from profiling import build_data_dictionary, data_quality_markdown, profile_table
from report_materials import generate_report_materials
from staging import stage_bhi_workbook, stage_nsw_services
from transform import (
    build_benchmark_summary,
    build_dim_hospital,
    build_dim_time,
    build_hospital_mapping,
    build_measure_selection,
    build_primary_fact,
    combine_result_sheets,
)
from xlsx_reader import XlsxReader


def ensure_directories() -> None:
    for directory in [STAGING_DIR, OUTPUT_DIR, LOG_DIR, DOCS_DIR]:
        directory.mkdir(parents=True, exist_ok=True)


def configure_logging() -> None:
    logging.basicConfig(
        filename=LOG_DIR / "pipeline.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        force=True,
    )
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    logging.getLogger("").addHandler(console)


def validate_sources() -> None:
    missing = [path for path in [BHI_WORKBOOK, NSW_SERVICES_CSV] if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing required source file(s): {', '.join(str(path) for path in missing)}")


def export_fact(fact: pd.DataFrame) -> pd.DataFrame:
    output_columns = [
        "hospital_name_std",
        "hospital_name_raw",
        "nsw_name_raw",
        "quarter_end_date",
        "year",
        "quarter",
        "year_quarter",
        "lhd_std",
        "lhd_shortname",
        "peer_group",
        "measure_key",
        "measure_name",
        "metric",
        "measure_role",
        "direction",
        "measure_value",
        "measure_value_raw",
        "note_symbol",
        "note_text",
        "additional_notes",
        "join_status",
        "match_status",
        "lhd_match_flag",
        "ed_flag",
        "ed_status",
        "qoq_change",
        "yoy_change",
        "rolling_4q_avg",
        "rank_statewide_qtr",
        "rank_lhd_qtr",
        "peer_group_avg_qtr",
        "lhd_avg_qtr",
        "gap_to_peer_group_avg",
        "gap_to_lhd_avg",
        "underperform_peer_flag",
        "underperform_count_4q",
        "persistent_underperformance_flag",
        "volatility_score",
        "priority_score",
        "emergency_presentations_context",
    ]
    available_columns = [column for column in output_columns if column in fact.columns]
    out = fact[available_columns].sort_values(["hospital_name_raw", "quarter_end_date", "measure_name"])
    out.to_csv(OUTPUT_DIR / "fact_ed_hospital_quarter.csv", index=False)
    return out


def main() -> None:
    ensure_directories()
    configure_logging()
    validate_sources()
    logging.info("Starting NSW ED benchmarking data pipeline")

    reader = XlsxReader(BHI_WORKBOOK)
    inventory, inventory_md, header_rows = build_source_inventory(reader, NSW_SERVICES_CSV)
    inventory.to_csv(OUTPUT_DIR / "source_inventory.csv", index=False)
    (DOCS_DIR / "source_inventory.md").write_text(inventory_md)

    staged_bhi = stage_bhi_workbook(reader, header_rows)
    nsw_services = stage_nsw_services(NSW_SERVICES_CSV)
    all_results = combine_result_sheets(staged_bhi)
    all_results.to_csv(STAGING_DIR / "bhi_all_results_combined.csv", index=False)

    selected_measures = build_measure_selection(all_results)
    selected_measures.to_csv(OUTPUT_DIR / "selected_measures.csv", index=False)

    scoped_hospitals = all_results[
        all_results["reporting_level"].eq("Hospital")
        & all_results["source_sheet"].eq("Overall results")
    ][["hospital_name_raw", "hospital_name_std", "lhd_std"]].drop_duplicates()
    mapping = build_hospital_mapping(scoped_hospitals, nsw_services)
    mapping.to_csv(OUTPUT_DIR / "hospital_name_mapping_review.csv", index=False)
    unmatched = mapping[mapping["match_status"].astype(str).str.startswith("unmatched")].copy()
    unmatched.to_csv(OUTPUT_DIR / "unmatched_hospitals.csv", index=False)

    fact = build_primary_fact(all_results, selected_measures, mapping, nsw_services)
    fact_export = export_fact(fact)

    dim_hospital = build_dim_hospital(fact)
    dim_hospital.to_csv(OUTPUT_DIR / "dim_hospital.csv", index=False)

    dim_time = build_dim_time()
    dim_time.to_csv(OUTPUT_DIR / "dim_time.csv", index=False)

    benchmark_summary = build_benchmark_summary(fact)
    benchmark_summary.to_csv(OUTPUT_DIR / "fact_ed_benchmark_summary.csv", index=False)

    exclusions = exclusions_log(all_results, selected_measures, fact, mapping)
    exclusions.to_csv(OUTPUT_DIR / "exclusions_log.csv", index=False)

    profile_frames = [
        profile_table("fact_ed_hospital_quarter", fact_export, ["hospital_name_std", "quarter_end_date", "measure_key"]),
        profile_table("dim_hospital", dim_hospital, ["hospital_name_std"]),
        profile_table("dim_time", dim_time, ["quarter_end_date"]),
        profile_table("selected_measures", selected_measures, ["measure_key"]),
        profile_table("hospital_name_mapping_review", mapping, ["bhi_name_raw"]),
    ]
    profile_summary = pd.concat(profile_frames, ignore_index=True)
    profile_summary.to_csv(OUTPUT_DIR / "data_profile_summary.csv", index=False)

    dictionary = build_data_dictionary(
        {
            "fact_ed_hospital_quarter": fact_export,
            "dim_hospital": dim_hospital,
            "dim_time": dim_time,
            "fact_ed_benchmark_summary": benchmark_summary,
        }
    )
    dictionary.to_csv(OUTPUT_DIR / "data_dictionary.csv", index=False)

    quality_md = data_quality_markdown(profile_summary, fact_export, dim_hospital, unmatched, selected_measures)
    (DOCS_DIR / "data_quality_report.md").write_text(quality_md)
    Path("README.md").write_text(readme_text())
    generate_report_materials()

    logging.info("Pipeline completed successfully")
    logging.info("Final fact rows: %s", len(fact_export))
    logging.info("Hospital dimension rows: %s", len(dim_hospital))
    logging.info("Unmatched hospitals: %s", len(unmatched))


if __name__ == "__main__":
    main()
