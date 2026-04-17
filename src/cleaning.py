import re
from calendar import monthrange
from difflib import SequenceMatcher

import numpy as np
import pandas as pd

from config import SUPPRESSION_MARKERS


QUARTER_LOOKUP = {
    "jan-mar": 1,
    "apr-jun": 2,
    "jul-sep": 3,
    "oct-dec": 4,
}

QUARTER_END_MONTH = {1: 3, 2: 6, 3: 9, 4: 12}


def snake_case(value: str) -> str:
    text = str(value).strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    text = re.sub(r"_+", "_", text)
    return text.strip("_")


def standardise_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [snake_case(column) for column in out.columns]
    return out


def normalise_text(value: object) -> str | float:
    if pd.isna(value):
        return np.nan
    text = str(value).replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text if text else np.nan


def normalise_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for column in out.select_dtypes(include=["object"]).columns:
        out[column] = out[column].map(normalise_text)
    return out


def standardise_hospital_name(value: object) -> str:
    if pd.isna(value):
        return ""
    text = str(value).lower().replace("&", " and ")
    text = re.sub(r"\b(rural referral|district|base|public|community health services|health service|health services)\b", " ", text)
    text = re.sub(r"\b(hospital|hospitals|multipurpose|multi purpose|multi-purpose|mps)\b", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = re.sub(r"\b(the|and)\b", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def standardise_lhd(value: object) -> str:
    if pd.isna(value):
        return ""
    text = str(value).lower().replace("&", " and ")
    text = re.sub(r"\blocal health district\b", " ", text)
    text = re.sub(r"\bspecialty network\b", " network ", text)
    text = re.sub(r"\bhealth network\b", " network ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_reporting_period(value: object) -> tuple[int | None, int | None, str | None, str | None]:
    if pd.isna(value):
        return None, None, None, None
    text = str(value).strip().lower().replace("–", "-").replace("—", "-")
    match = re.match(r"([a-z]{3})-([a-z]{3})\s+(\d{4})", text)
    if not match:
        return None, None, None, None

    period_key = f"{match.group(1)}-{match.group(2)}"
    quarter = QUARTER_LOOKUP.get(period_key)
    year = int(match.group(3))
    if quarter is None:
        return year, None, None, None

    end_month = QUARTER_END_MONTH[quarter]
    end_day = monthrange(year, end_month)[1]
    end_date = f"{year:04d}-{end_month:02d}-{end_day:02d}"
    return year, quarter, f"{year} Q{quarter}", end_date


def add_period_fields(df: pd.DataFrame, period_column: str = "reporting_period") -> pd.DataFrame:
    out = df.copy()
    parsed = out[period_column].map(parse_reporting_period)
    out["year"] = parsed.map(lambda item: item[0]).astype("Int64")
    out["quarter"] = parsed.map(lambda item: item[1]).astype("Int64")
    out["year_quarter"] = parsed.map(lambda item: item[2])
    out["quarter_end_date"] = pd.to_datetime(parsed.map(lambda item: item[3]), errors="coerce")
    return out


def safe_numeric(series: pd.Series) -> pd.Series:
    cleaned = series.astype("string").str.strip()
    cleaned = cleaned.mask(cleaned.str.lower().isin(SUPPRESSION_MARKERS))
    cleaned = cleaned.str.replace(",", "", regex=False)
    return pd.to_numeric(cleaned, errors="coerce")


def measure_direction(measure_name: object, metric: object) -> str:
    name = str(measure_name).lower()
    metric_text = str(metric).lower()
    if metric_text == "number":
        return "context"
    if "percentage" in name and ("within" in name or "on time" in name or "starting treatment" in name):
        return "higher_is_better"
    if "time" in name or metric_text == "minutes":
        return "lower_is_better"
    return "unknown"


def measure_role(measure_name: object, metric: object) -> str:
    direction = measure_direction(measure_name, metric)
    if direction in {"higher_is_better", "lower_is_better"}:
        return "performance"
    if str(metric).lower() == "number":
        return "demand_context"
    return "other"


def best_name_match(source_key: str, choices: dict[str, str]) -> tuple[str | None, float]:
    best_key: str | None = None
    best_score = 0.0
    for candidate_key in choices:
        score = SequenceMatcher(None, source_key, candidate_key).ratio()
        if score > best_score:
            best_score = score
            best_key = candidate_key
    return best_key, best_score

