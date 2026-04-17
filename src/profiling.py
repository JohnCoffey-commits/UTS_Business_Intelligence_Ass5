import pandas as pd


def profile_table(name: str, df: pd.DataFrame, key_columns: list[str] | None = None) -> pd.DataFrame:
    key_columns = key_columns or []
    rows: list[dict[str, object]] = []
    row_count = len(df)
    duplicate_key_count = int(df.duplicated(key_columns).sum()) if key_columns and all(col in df.columns for col in key_columns) else None

    for column in df.columns:
        series = df[column]
        row = {
            "table_name": name,
            "row_count": row_count,
            "column_count": len(df.columns),
            "column_name": column,
            "dtype": str(series.dtype),
            "distinct_count": int(series.nunique(dropna=True)),
            "null_count": int(series.isna().sum()),
            "null_pct": round(float(series.isna().mean() * 100), 2) if row_count else 0,
            "duplicate_key_count": duplicate_key_count,
            "min": "",
            "max": "",
            "mean": "",
            "std": "",
        }
        if pd.api.types.is_numeric_dtype(series):
            row["min"] = series.min(skipna=True)
            row["max"] = series.max(skipna=True)
            row["mean"] = round(float(series.mean(skipna=True)), 4) if series.notna().any() else ""
            row["std"] = round(float(series.std(skipna=True)), 4) if series.notna().sum() > 1 else ""
        rows.append(row)
    return pd.DataFrame(rows)


def build_data_dictionary(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    descriptions = {
        "hospital_name_std": "Standardised hospital key used for joins and grouping.",
        "quarter_end_date": "Calendar quarter end date.",
        "year": "Calendar year of reporting quarter.",
        "quarter": "Calendar quarter number.",
        "year_quarter": "Readable year-quarter label.",
        "lhd_std": "Standardised Local Health District / network name from BHI.",
        "peer_group": "BHI peer group for hospital benchmarking.",
        "measure_name": "BHI measure name.",
        "metric": "Measure unit such as %, Minutes, or Number.",
        "measure_value": "Numeric measure value after safe casting.",
        "join_status": "Whether the BHI hospital record was joined to NSW Health services metadata.",
        "lhd_match_flag": "Whether BHI and NSW services LHD values agree after standardisation.",
        "ed_flag": "True when NSW services source says the facility reports ED wait times.",
        "qoq_change": "Quarter-on-quarter absolute change for the same hospital and measure.",
        "yoy_change": "Year-on-year absolute change against the same quarter in the prior year.",
        "rolling_4q_avg": "Rolling four-quarter average, calculated with at least three observed quarters.",
        "rank_statewide_qtr": "Statewide quarterly rank. For performance measures, rank 1 means highest pressure/worst performance.",
        "rank_lhd_qtr": "LHD quarterly rank. For performance measures, rank 1 means highest pressure/worst performance within LHD.",
        "gap_to_peer_group_avg": "Signed gap to peer-group average. Positive means worse than peer average for performance measures.",
        "gap_to_lhd_avg": "Signed gap to LHD average. Positive means worse than LHD average for performance measures.",
        "persistent_underperformance_flag": "True when performance is worse than peer-group average in at least three of the last four quarters.",
        "volatility_score": "Rolling standard deviation of quarter-on-quarter change.",
        "priority_score": "Composite intervention-priority score for performance measures.",
    }
    rows: list[dict[str, object]] = []
    for table_name, df in tables.items():
        for column in df.columns:
            rows.append(
                {
                    "table_name": table_name,
                    "column_name": column,
                    "dtype": str(df[column].dtype),
                    "description": descriptions.get(column, "Pipeline-generated field from source data or documented transformation."),
                }
            )
    return pd.DataFrame(rows)


def data_quality_markdown(profiles: pd.DataFrame, fact: pd.DataFrame, dim_hospital: pd.DataFrame, unmatched: pd.DataFrame, selected_measures: pd.DataFrame) -> str:
    selected_count = int(selected_measures["selected_for_primary_fact"].sum())
    fact_duplicates = int(
        fact.duplicated(["hospital_name_std", "quarter_end_date", "measure_key"]).sum()
        if {"hospital_name_std", "quarter_end_date", "measure_key"}.issubset(fact.columns)
        else 0
    )
    missing_values = fact["measure_value"].isna().mean() * 100 if len(fact) else 0
    unmatched_count = len(unmatched)
    lhd_mismatch = int((dim_hospital["join_status"].eq("matched") & ~dim_hospital["lhd_match_flag"]).sum()) if len(dim_hospital) else 0

    lines = [
        "# Data Quality Report",
        "",
        "## Scope",
        "",
        "The final analytical outputs focus on hospital-level emergency department benchmarking for 2018 Q1 to 2024 Q4. "
        "The primary fact table uses BHI `Overall results` measures that are consistently available at hospital-quarter grain.",
        "",
        "## Key Checks",
        "",
        f"- Selected primary measures: {selected_count}",
        f"- Final fact rows: {len(fact):,}",
        f"- Hospitals in hospital dimension: {dim_hospital['hospital_name_std'].nunique() if len(dim_hospital) else 0}",
        f"- Duplicate hospital-quarter-measure rows in fact: {fact_duplicates}",
        f"- Missing numeric measure values in fact: {missing_values:.2f}%",
        f"- Unmatched BHI hospitals requiring review: {unmatched_count}",
        f"- Matched hospitals with LHD mismatch after standardisation: {lhd_mismatch}",
        "",
        "## Benchmark Feature Rules",
        "",
        "- Performance measures are assigned a direction from the BHI measure name and metric. Time measures are lower-is-better; target-compliance percentages are higher-is-better.",
        "- `gap_to_peer_group_avg` and `gap_to_lhd_avg` are positive when the hospital is worse than the relevant benchmark for performance measures.",
        "- `persistent_underperformance_flag` is true when the hospital is worse than its peer-group average in at least three of the last four quarters for the same measure.",
        "- `priority_score` combines peer-group underperformance gap percentile (45%), persistence (30%), volatility percentile (15%), and emergency-presentation demand percentile (10%).",
        "",
        "## Remaining Review Items",
        "",
    ]
    if unmatched_count:
        lines.append("- Some BHI hospital names could not be joined confidently to the NSW Health services CSV. They are retained in the fact table and listed in `output/unmatched_hospitals.csv`.")
    else:
        lines.append("- No unmatched BHI hospitals were detected for the final fact scope.")
    if lhd_mismatch:
        lines.append("- Some matched hospital records have LHD differences between BHI and NSW services metadata. Review `output/dim_hospital.csv` before dashboard publication.")
    else:
        lines.append("- No LHD mismatches were detected among matched hospitals.")

    lines.extend(
        [
            "",
            "## Profile Output",
            "",
            "Column-level profiles, null percentages, distinct counts, duplicate-key checks and numeric summaries are available in `output/data_profile_summary.csv`.",
        ]
    )
    return "\n".join(lines) + "\n"

