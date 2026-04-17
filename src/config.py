from pathlib import Path


PROJECT_ROOT = Path(".")


def _relative_dir(name: str) -> Path:
    preferred = PROJECT_ROOT / name
    if preferred.exists():
        return preferred
    for child in PROJECT_ROOT.iterdir():
        if child.is_dir() and child.name.lower() == name.lower():
            return PROJECT_ROOT / child.name
    return preferred


DATASET_DIR = _relative_dir("dataset")
STAGING_DIR = PROJECT_ROOT / "staging"
OUTPUT_DIR = PROJECT_ROOT / "output"
LOG_DIR = PROJECT_ROOT / "logs"
DOCS_DIR = PROJECT_ROOT / "docs"

BHI_WORKBOOK = DATASET_DIR / "BHI_DATA_HQ_ED_Jan2010Dec2025.xlsx"
NSW_SERVICES_CSV = DATASET_DIR / "20260416 NSW Health services.csv"

EXPECTED_BHI_SHEETS = [
    "Metadata",
    "Fields",
    "Overall results",
    "Results by triage",
    "Results by separation",
    "Results by specified times",
]

RESULT_SHEETS = [
    "Overall results",
    "Results by triage",
    "Results by separation",
    "Results by specified times",
]

ANALYSIS_START_YEAR = 2018
ANALYSIS_START_QUARTER = 1
ANALYSIS_END_YEAR = 2024
ANALYSIS_END_QUARTER = 4

SUPPRESSION_MARKERS = {
    "",
    "-",
    "--",
    "—",
    "–",
    "n/a",
    "na",
    "null",
    "none",
    "np",
    "suppressed",
    "not available",
}

RESULT_HEADER_FIELDS = {
    "reporting_category",
    "subcategory",
    "reporting_period",
    "reporting_level",
    "entity_id",
    "entity_longname",
    "entity_shortname",
    "lhd_shortname",
    "peer_group_shortname",
    "measure_name",
    "metric",
    "measure_value",
}

MANUAL_NAME_ALIASES = {
    "Batemans Bay Hospital and Health Service": "Bateman's Bay District Hospital",
    "Coffs Harbour Health Campus": "Coffs Harbour Base Hospital",
    "John Hunter Hospital": "John Hunter Hospital (including Royal Newcastle Centre and John Hunter Children's Hospital)",
    "Lachlan Health Service - Forbes": "Forbes District Hospital",
    "Lithgow Hospital": "Lithgow Integrated Health Service",
    "Maitland Hospital": "The New Maitland Hospital",
    "Manning Hospital": "Manning Rural Referral Hospital (Taree)",
    "Shoalhaven District Memorial Hospital": "Shoalhaven Hospital",
    "St Vincent's Hospital Sydney": "St Vincent's Hospital",
    "Sutherland Hospital": "Sutherland Hospital & Community Health Service",
    "Sydney Children's Hospital, Randwick": "Sydney Children's Hospital",
}
