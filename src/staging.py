import logging

import pandas as pd

from cleaning import add_period_fields, normalise_text_columns, safe_numeric, standardise_columns, standardise_hospital_name, standardise_lhd
from config import EXPECTED_BHI_SHEETS, RESULT_SHEETS, STAGING_DIR
from xlsx_reader import XlsxReader


def stage_bhi_workbook(reader: XlsxReader, header_rows: dict[str, int]) -> dict[str, pd.DataFrame]:
    staged: dict[str, pd.DataFrame] = {}
    for sheet_name in EXPECTED_BHI_SHEETS:
        try:
            df = reader.read_sheet(sheet_name, header_row_index=header_rows.get(sheet_name, 0))
        except KeyError:
            logging.warning("Expected worksheet missing: %s", sheet_name)
            continue

        df = standardise_columns(df)
        df = normalise_text_columns(df)

        if sheet_name in RESULT_SHEETS:
            df = clean_bhi_result_sheet(df, sheet_name)

        staged_name = f"bhi_{sheet_name.lower().replace(' ', '_')}"
        staged[staged_name] = df
        df.to_csv(STAGING_DIR / f"{staged_name}.csv", index=False)
        logging.info("Staged %s with %s rows", sheet_name, len(df))
    return staged


def clean_bhi_result_sheet(df: pd.DataFrame, sheet_name: str) -> pd.DataFrame:
    out = df.copy()
    out["source_sheet"] = sheet_name
    out = add_period_fields(out, "reporting_period")
    out["measure_value_raw"] = out["measure_value"]
    out["measure_value"] = safe_numeric(out["measure_value_raw"])
    out["measure_value_missing_flag"] = out["measure_value"].isna()
    out["hospital_name_raw"] = out["entity_longname"].where(out["reporting_level"].eq("Hospital"))
    out["hospital_name_std"] = out["hospital_name_raw"].map(standardise_hospital_name)
    out["lhd_std"] = out["lhd_shortname"].map(standardise_lhd)
    out["peer_group"] = out["peer_group_shortname"]
    out["measure_key"] = (
        out["source_sheet"].astype(str)
        + "|"
        + out["reporting_category"].fillna("").astype(str)
        + "|"
        + out["subcategory"].fillna("").astype(str)
        + "|"
        + out["measure_name"].fillna("").astype(str)
        + "|"
        + out["metric"].fillna("").astype(str)
    )
    return out


def stage_nsw_services(csv_path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    out = standardise_columns(df)
    out = normalise_text_columns(out)
    out["nsw_name_raw"] = out["name"]
    out["hospital_name_std"] = out["name"].map(standardise_hospital_name)
    out["lhd_std"] = out["lhd"].map(standardise_lhd)
    out["ed_status"] = out["ed"]
    out["ed_flag"] = out["ed_status"].eq("Reporting wait times")
    out.to_csv(STAGING_DIR / "nsw_health_services.csv", index=False)
    logging.info("Staged NSW services with %s rows", len(out))
    return out

