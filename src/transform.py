import numpy as np
import pandas as pd

from cleaning import best_name_match, measure_direction, measure_role, standardise_hospital_name
from config import (
    ANALYSIS_END_QUARTER,
    ANALYSIS_END_YEAR,
    ANALYSIS_START_QUARTER,
    ANALYSIS_START_YEAR,
    MANUAL_NAME_ALIASES,
)


def in_analysis_window(df: pd.DataFrame) -> pd.Series:
    start = ANALYSIS_START_YEAR * 10 + ANALYSIS_START_QUARTER
    end = ANALYSIS_END_YEAR * 10 + ANALYSIS_END_QUARTER
    value = df["year"].astype("Int64") * 10 + df["quarter"].astype("Int64")
    return value.between(start, end)


def combine_result_sheets(staged: dict[str, pd.DataFrame]) -> pd.DataFrame:
    frames = [
        df
        for name, df in staged.items()
        if name
        in {
            "bhi_overall_results",
            "bhi_results_by_triage",
            "bhi_results_by_separation",
            "bhi_results_by_specified_times",
        }
    ]
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def build_measure_selection(all_results: pd.DataFrame) -> pd.DataFrame:
    hospital_rows = all_results[all_results["reporting_level"].eq("Hospital")].copy()
    hospital_rows["in_scope_window"] = in_analysis_window(hospital_rows)

    group_cols = ["measure_key", "source_sheet", "reporting_category", "subcategory", "measure_name", "metric"]
    rows: list[dict[str, object]] = []
    for key, group in hospital_rows.groupby(group_cols, dropna=False):
        scoped = group[group["in_scope_window"]]
        available_quarters = scoped.loc[scoped["measure_value"].notna(), "year_quarter"].nunique()
        distinct_hospitals = scoped["hospital_name_std"].nunique()
        non_null_pct = float(scoped["measure_value"].notna().mean()) if len(scoped) else 0.0
        selected = (
            key[1] == "Overall results"
            and (pd.isna(key[3]) or str(key[3]).strip() == "")
            and available_quarters >= 28
            and non_null_pct >= 0.80
        )

        if selected:
            inclusion_reason = "Selected: overall hospital-level quarterly measure, available across all 2018 Q1 to 2024 Q4 quarters with acceptable completeness."
            exclusion_reason = ""
        elif key[1] != "Overall results":
            inclusion_reason = ""
            exclusion_reason = "Excluded from primary fact: subcategory worksheet staged for audit but not used for total hospital benchmarking."
        elif not (pd.isna(key[3]) or str(key[3]).strip() == ""):
            inclusion_reason = ""
            exclusion_reason = "Excluded from primary fact: subcategory-specific result, not total hospital-level overall measure."
        elif available_quarters < 28:
            inclusion_reason = ""
            exclusion_reason = "Excluded from primary fact: not available for every quarter in the selected 2018 Q1 to 2024 Q4 window."
        elif non_null_pct < 0.80:
            inclusion_reason = ""
            exclusion_reason = "Excluded from primary fact: below 80% non-null threshold in the selected window."
        else:
            inclusion_reason = ""
            exclusion_reason = "Excluded by conservative primary-fact selection rule."

        rows.append(
            {
                "measure_key": key[0],
                "source_sheet": key[1],
                "reporting_category": key[2],
                "subcategory": key[3],
                "measure_name": key[4],
                "metric": key[5],
                "measure_role": measure_role(key[4], key[5]),
                "direction": measure_direction(key[4], key[5]),
                "available_quarters_in_window": available_quarters,
                "distinct_hospitals_in_window": distinct_hospitals,
                "non_null_pct_in_window": round(non_null_pct, 4),
                "selected_for_primary_fact": selected,
                "inclusion_reason": inclusion_reason,
                "exclusion_reason": exclusion_reason,
            }
        )

    return pd.DataFrame(rows).sort_values(["selected_for_primary_fact", "source_sheet", "measure_name"], ascending=[False, True, True])


def build_hospital_mapping(bhi_hospitals: pd.DataFrame, nsw_services: pd.DataFrame) -> pd.DataFrame:
    nsw_lookup = nsw_services.drop_duplicates("hospital_name_std").set_index("hospital_name_std")["nsw_name_raw"].to_dict()
    nsw_lhd_lookup = nsw_services.drop_duplicates("hospital_name_std").set_index("hospital_name_std")["lhd_std"].to_dict()
    alias_lookup = {standardise_hospital_name(key): value for key, value in MANUAL_NAME_ALIASES.items()}
    nsw_raw_to_std = nsw_services.drop_duplicates("nsw_name_raw").set_index("nsw_name_raw")["hospital_name_std"].to_dict()

    rows: list[dict[str, object]] = []
    for _, hospital in bhi_hospitals.drop_duplicates("hospital_name_raw").sort_values("hospital_name_raw").iterrows():
        raw_name = hospital["hospital_name_raw"]
        source_key = hospital["hospital_name_std"]
        nsw_name = None
        suggested_nsw_name = None
        match_status = "unmatched"
        notes = ""
        score = np.nan

        if source_key in nsw_lookup:
            nsw_name = nsw_lookup[source_key]
            match_status = "exact_standardised"
            notes = "Standardised names matched exactly."
            score = 1.0
        elif source_key in alias_lookup and alias_lookup[source_key] in nsw_raw_to_std:
            nsw_name = alias_lookup[source_key]
            match_status = "manual_alias"
            notes = "Explicit alias for observed BHI/NSW source-name variant; review retained in mapping output."
            score = 1.0
        else:
            best_key, best_score = best_name_match(source_key, nsw_lookup)
            score = round(best_score, 4)
            if best_key is not None and best_score >= 0.92:
                nsw_name = nsw_lookup[best_key]
                match_status = "auto_fuzzy_high_confidence"
                notes = f"Auto-matched on high string similarity ({best_score:.2f})."
            elif best_key is not None:
                suggested_nsw_name = nsw_lookup[best_key]
                match_status = "unmatched_possible_candidate"
                notes = f"Not joined automatically; nearest candidate similarity {best_score:.2f} requires manual review."

        matched_std = nsw_raw_to_std.get(nsw_name, "") if nsw_name else ""
        suggested_std = nsw_raw_to_std.get(suggested_nsw_name, "") if suggested_nsw_name else ""
        rows.append(
            {
                "bhi_name_raw": raw_name,
                "nsw_name_raw": nsw_name,
                "hospital_name_std": source_key,
                "nsw_hospital_name_std": matched_std,
                "suggested_nsw_name_raw": suggested_nsw_name,
                "suggested_nsw_hospital_name_std": suggested_std,
                "match_status": match_status,
                "match_score": score,
                "bhi_lhd_std": hospital.get("lhd_std", ""),
                "nsw_lhd_std": nsw_lhd_lookup.get(matched_std, ""),
                "suggested_nsw_lhd_std": nsw_lhd_lookup.get(suggested_std, ""),
                "notes": notes,
            }
        )
    return pd.DataFrame(rows)


def build_primary_fact(all_results: pd.DataFrame, selected_measures: pd.DataFrame, mapping: pd.DataFrame, nsw_services: pd.DataFrame) -> pd.DataFrame:
    selected_keys = selected_measures.loc[selected_measures["selected_for_primary_fact"], "measure_key"]
    fact = all_results[
        all_results["reporting_level"].eq("Hospital")
        & all_results["measure_key"].isin(selected_keys)
        & in_analysis_window(all_results)
    ].copy()

    fact = fact.merge(
        selected_measures[
            ["measure_key", "measure_role", "direction", "selected_for_primary_fact"]
        ],
        on="measure_key",
        how="left",
    )
    mapping_for_join = mapping.drop(columns=["hospital_name_std"], errors="ignore")
    fact = fact.merge(mapping_for_join, left_on="hospital_name_raw", right_on="bhi_name_raw", how="left")
    nsw_cols = [
        "nsw_name_raw",
        "address",
        "suburb",
        "postcode",
        "phone",
        "lhd",
        "lhd_std",
        "ed_status",
        "ed_flag",
    ]
    nsw_dim = nsw_services[nsw_cols].rename(columns={"lhd": "nsw_lhd_raw", "lhd_std": "nsw_services_lhd_std"})
    fact = fact.merge(nsw_dim, on="nsw_name_raw", how="left")
    fact["join_status"] = np.where(fact["match_status"].isin(["exact_standardised", "manual_alias", "auto_fuzzy_high_confidence"]), "matched", "unmatched")
    fact["lhd_match_flag"] = np.where(
        fact["join_status"].eq("matched"),
        fact["lhd_std"].fillna("").eq(fact["nsw_services_lhd_std"].fillna("")),
        False,
    )
    fact["ed_flag"] = fact["ed_flag"].map(lambda value: bool(value) if pd.notna(value) else False)
    fact["quarter_end_date"] = pd.to_datetime(fact["quarter_end_date"])
    fact = add_benchmark_features(fact)
    return fact


def _worse_gap(row: pd.Series, average_column: str) -> float:
    value = row["measure_value"]
    average = row[average_column]
    if pd.isna(value) or pd.isna(average):
        return np.nan
    if row["direction"] == "lower_is_better":
        return value - average
    if row["direction"] == "higher_is_better":
        return average - value
    return value - average


def add_benchmark_features(fact: pd.DataFrame) -> pd.DataFrame:
    out = fact.sort_values(["measure_key", "hospital_name_std", "quarter_end_date"]).copy()
    group = out.groupby(["hospital_name_std", "measure_key"], dropna=False)["measure_value"]
    out["qoq_change"] = group.diff(1)
    out["yoy_change"] = group.diff(4)
    out["rolling_4q_avg"] = group.transform(lambda series: series.rolling(4, min_periods=3).mean())

    out["peer_group_avg_qtr"] = out.groupby(["measure_key", "quarter_end_date", "peer_group"], dropna=False)["measure_value"].transform("mean")
    out["lhd_avg_qtr"] = out.groupby(["measure_key", "quarter_end_date", "lhd_std"], dropna=False)["measure_value"].transform("mean")
    out["gap_to_peer_group_avg"] = out.apply(_worse_gap, axis=1, average_column="peer_group_avg_qtr")
    out["gap_to_lhd_avg"] = out.apply(_worse_gap, axis=1, average_column="lhd_avg_qtr")

    performance = out["measure_role"].eq("performance")
    out["underperform_peer_flag"] = performance & out["gap_to_peer_group_avg"].gt(0)

    out["rank_statewide_qtr"] = np.nan
    out["rank_lhd_qtr"] = np.nan
    for direction, ascending in {"lower_is_better": False, "higher_is_better": True, "context": False}.items():
        mask = out["direction"].eq(direction)
        out.loc[mask, "rank_statewide_qtr"] = (
            out[mask].groupby(["measure_key", "quarter_end_date"])["measure_value"].rank(method="dense", ascending=ascending).astype("float64")
        )
        out.loc[mask, "rank_lhd_qtr"] = (
            out[mask].groupby(["measure_key", "quarter_end_date", "lhd_std"])["measure_value"].rank(method="dense", ascending=ascending).astype("float64")
        )

    out["underperform_count_4q"] = (
        out.groupby(["hospital_name_std", "measure_key"], dropna=False)["underperform_peer_flag"]
        .transform(lambda series: series.rolling(4, min_periods=4).sum())
        .astype("float")
    )
    out["persistent_underperformance_flag"] = performance & out["underperform_count_4q"].ge(3)
    out["volatility_score"] = out.groupby(["hospital_name_std", "measure_key"], dropna=False)["qoq_change"].transform(lambda series: series.rolling(4, min_periods=3).std())

    out["gap_percentile"] = out.groupby(["measure_key", "quarter_end_date"])["gap_to_peer_group_avg"].transform(lambda series: series.clip(lower=0).rank(pct=True) * 100)
    out["volatility_percentile"] = out.groupby(["measure_key", "quarter_end_date"])["volatility_score"].transform(lambda series: series.rank(pct=True) * 100)
    out["persistence_component"] = (out["underperform_count_4q"].fillna(0) / 4 * 100).clip(0, 100)

    demand = out[out["measure_name"].eq("Emergency presentations")][["hospital_name_std", "quarter_end_date", "measure_value"]].rename(columns={"measure_value": "emergency_presentations_context"})
    out = out.merge(demand, on=["hospital_name_std", "quarter_end_date"], how="left")
    out["demand_percentile"] = out.groupby("quarter_end_date")["emergency_presentations_context"].transform(lambda series: series.rank(pct=True) * 100)

    out["priority_score"] = np.where(
        performance,
        (
            0.45 * out["gap_percentile"].fillna(0)
            + 0.30 * out["persistence_component"].fillna(0)
            + 0.15 * out["volatility_percentile"].fillna(0)
            + 0.10 * out["demand_percentile"].fillna(0)
        ).round(2),
        np.nan,
    )
    return out


def build_dim_hospital(fact: pd.DataFrame) -> pd.DataFrame:
    def unique_join(series: pd.Series) -> str:
        values = sorted({str(value) for value in series.dropna().unique() if str(value).strip()})
        return "; ".join(values)

    columns = [
        "hospital_name_std",
        "hospital_name_raw",
        "nsw_name_raw",
        "lhd_shortname",
        "lhd_std",
        "peer_group",
        "join_status",
        "match_status",
        "lhd_match_flag",
        "ed_status",
        "ed_flag",
        "address",
        "suburb",
        "postcode",
        "phone",
    ]
    return (
        fact[columns]
        .groupby("hospital_name_std", dropna=False)
        .agg(
            hospital_name_raw=("hospital_name_raw", "first"),
            nsw_name_raw=("nsw_name_raw", "first"),
            lhd_shortname=("lhd_shortname", "first"),
            lhd_std=("lhd_std", "first"),
            peer_group=("peer_group", unique_join),
            join_status=("join_status", "first"),
            match_status=("match_status", "first"),
            lhd_match_flag=("lhd_match_flag", "first"),
            ed_status=("ed_status", "first"),
            ed_flag=("ed_flag", "first"),
            address=("address", "first"),
            suburb=("suburb", "first"),
            postcode=("postcode", "first"),
            phone=("phone", "first"),
        )
        .reset_index()
        .sort_values("hospital_name_raw")
    )


def build_dim_time() -> pd.DataFrame:
    rows = []
    for year in range(ANALYSIS_START_YEAR, ANALYSIS_END_YEAR + 1):
        for quarter in range(1, 5):
            if year == ANALYSIS_START_YEAR and quarter < ANALYSIS_START_QUARTER:
                continue
            if year == ANALYSIS_END_YEAR and quarter > ANALYSIS_END_QUARTER:
                continue
            month = quarter * 3
            end_date = pd.Timestamp(year=year, month=month, day=1) + pd.offsets.MonthEnd(0)
            rows.append(
                {
                    "quarter_end_date": end_date,
                    "year": year,
                    "quarter": quarter,
                    "year_quarter": f"{year} Q{quarter}",
                    "quarter_label": f"Q{quarter} {year}",
                }
            )
    return pd.DataFrame(rows)


def build_benchmark_summary(fact: pd.DataFrame) -> pd.DataFrame:
    perf = fact[fact["measure_role"].eq("performance")].copy()
    summary = (
        perf.groupby(["hospital_name_std", "hospital_name_raw", "quarter_end_date", "year", "quarter", "year_quarter", "lhd_std", "peer_group"], dropna=False)
        .agg(
            avg_priority_score=("priority_score", "mean"),
            max_priority_score=("priority_score", "max"),
            underperforming_measure_count=("underperform_peer_flag", "sum"),
            persistent_underperforming_measure_count=("persistent_underperformance_flag", "sum"),
            performance_measure_count=("measure_key", "nunique"),
        )
        .reset_index()
    )
    summary["avg_priority_score"] = summary["avg_priority_score"].round(2)
    summary["priority_tier"] = pd.cut(
        summary["avg_priority_score"],
        bins=[-0.01, 40, 65, 100],
        labels=["Monitor", "Elevated", "High"],
    ).astype("string")
    return summary
