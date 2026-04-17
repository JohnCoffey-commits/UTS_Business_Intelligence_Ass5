from pathlib import Path

import pandas as pd

from cleaning import snake_case
from config import EXPECTED_BHI_SHEETS, RESULT_HEADER_FIELDS
from xlsx_reader import XlsxReader


def detect_header_row(sample_rows: list[list[str]]) -> int | None:
    for idx, row in enumerate(sample_rows):
        normalised = {snake_case(value) for value in row if str(value).strip()}
        if len(RESULT_HEADER_FIELDS.intersection(normalised)) >= 8:
            return idx
        if {"name", "description"}.issubset(normalised) or {"field", "name", "description"}.issubset(normalised):
            return idx
    return None


def classify_sheet(sheet_name: str, header_values: list[str]) -> str:
    header_set = {snake_case(value) for value in header_values if str(value).strip()}
    if len(RESULT_HEADER_FIELDS.intersection(header_set)) >= 8:
        return "tabular_result"
    if sheet_name.lower() in {"metadata", "fields"}:
        return "metadata"
    return "unknown"


def likely_grain(sheet_type: str, sheet_name: str) -> str:
    if sheet_type == "tabular_result":
        return "reporting_period x reporting_level x entity x reporting_category/subcategory x measure"
    if sheet_name.lower() == "fields":
        return "field definition"
    if sheet_name.lower() == "metadata":
        return "metadata item"
    return "not determined"


def key_fields(sheet_type: str, sheet_name: str) -> str:
    if sheet_type == "tabular_result":
        return "reporting_period, reporting_level, entity_id, reporting_category, subcategory, measure_name"
    if sheet_name.lower() == "fields":
        return "name"
    if sheet_name.lower() == "metadata":
        return "name"
    return ""


def build_source_inventory(reader: XlsxReader, services_csv: Path) -> tuple[pd.DataFrame, str, dict[str, int]]:
    workbook_rows: list[dict[str, object]] = []
    header_rows: dict[str, int] = {}
    sheet_infos = reader.list_sheets()

    for sheet in sheet_infos:
        sample = reader.sample_rows(sheet.name, limit=20)
        header_idx = detect_header_row(sample)
        header_values = sample[header_idx] if header_idx is not None else []
        sheet_type = classify_sheet(sheet.name, header_values)
        header_rows[sheet.name] = header_idx if header_idx is not None else 0
        workbook_rows.append(
            {
                "source_file": str(reader.path),
                "source_type": "xlsx_worksheet",
                "sheet_name": sheet.name,
                "sheet_expected": sheet.name in EXPECTED_BHI_SHEETS,
                "detected_sheet_type": sheet_type,
                "dimension": sheet.dimension,
                "row_count_including_preamble": sheet.max_row,
                "column_count": sheet.max_column,
                "merged_range_count": sheet.merge_count,
                "detected_header_row": None if header_idx is None else header_idx + 1,
                "likely_data_rows": None if sheet.max_row is None or header_idx is None else max(sheet.max_row - header_idx - 1, 0),
                "likely_grain": likely_grain(sheet_type, sheet.name),
                "key_fields": key_fields(sheet_type, sheet.name),
                "header_fields": ", ".join(str(value) for value in header_values if str(value).strip()),
            }
        )

    services = pd.read_csv(services_csv)
    services_row = {
        "source_file": str(services_csv),
        "source_type": "csv",
        "sheet_name": "",
        "sheet_expected": True,
        "detected_sheet_type": "tabular_metadata",
        "dimension": "",
        "row_count_including_preamble": len(services),
        "column_count": len(services.columns),
        "merged_range_count": 0,
        "detected_header_row": 1,
        "likely_data_rows": len(services),
        "likely_grain": "health service / facility",
        "key_fields": "Name, LHD, ED",
        "header_fields": ", ".join(services.columns),
    }

    inventory = pd.DataFrame(workbook_rows + [services_row])
    markdown = inventory_to_markdown(inventory, services)
    return inventory, markdown, header_rows


def inventory_to_markdown(inventory: pd.DataFrame, services: pd.DataFrame) -> str:
    workbook = inventory[inventory["source_type"] == "xlsx_worksheet"]
    csv_row = inventory[inventory["source_type"] == "csv"].iloc[0]

    lines = [
        "# Source Inventory",
        "",
        "## Parsing Strategy",
        "",
        "The BHI workbook is read directly from the `.xlsx` OpenXML container. No worksheet is manually exported to CSV. "
        "The result worksheets use row 1 as the true table header. `Metadata` and `Fields` include title/preamble rows, "
        "so the pipeline detects the first row containing the real metadata field names and stages only the structured columns.",
        "",
        "The NSW Health services CSV is treated as the working facility metadata source and is not modified in place.",
        "",
        "## BHI Workbook Worksheets",
        "",
        "| Sheet | Type | Header row | Rows incl. preamble | Columns | Merged ranges | Likely grain | Key fields |",
        "|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for _, row in workbook.iterrows():
        lines.append(
            f"| {row['sheet_name']} | {row['detected_sheet_type']} | {row['detected_header_row']} | "
            f"{row['row_count_including_preamble']} | {row['column_count']} | {row['merged_range_count']} | "
            f"{row['likely_grain']} | {row['key_fields']} |"
        )

    lines.extend(
        [
            "",
            "## NSW Health Services CSV",
            "",
            f"- Rows: {csv_row['likely_data_rows']}",
            f"- Columns: {csv_row['column_count']}",
            f"- Columns detected: {csv_row['header_fields']}",
            f"- Distinct LHD values: {services['LHD'].nunique(dropna=True) if 'LHD' in services.columns else 'not detected'}",
            f"- ED status values: {', '.join(sorted(services['ED'].dropna().unique())) if 'ED' in services.columns else 'not detected'}",
            "",
            "## Assumptions Recorded",
            "",
            "- The BHI result sheets are already long-format tables at reporting-period/entity/measure grain.",
            "- `Overall results` is the primary source for hospital-level quarterly ED benchmarking because it provides total ED measures without triage or separation subcategory fragmentation.",
            "- Triage, separation and specified-time worksheets are staged and audited. They are not used in the primary fact table unless they pass the measure-selection rules.",
        ]
    )
    return "\n".join(lines) + "\n"

