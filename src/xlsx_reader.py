import re
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd


MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


@dataclass(frozen=True)
class SheetInfo:
    name: str
    path: str
    dimension: str
    max_row: int | None
    max_column: int | None
    merge_count: int


def _column_index(cell_reference: str) -> int:
    letters = "".join(ch for ch in cell_reference if ch.isalpha())
    value = 0
    for letter in letters:
        value = value * 26 + ord(letter.upper()) - 64
    return value - 1


def _dimension_to_shape(dimension: str) -> tuple[int | None, int | None]:
    if not dimension:
        return None, None
    end_ref = dimension.split(":")[-1]
    row_match = re.search(r"(\d+)$", end_ref)
    col_ref = re.sub(r"\d+", "", end_ref)
    max_row = int(row_match.group(1)) if row_match else None
    max_col = _column_index(f"{col_ref}1") + 1 if col_ref else None
    return max_row, max_col


class XlsxReader:
    """Small streaming reader for simple tabular XLSX worksheets.

    The assignment source workbook stores values in normal worksheet XML with
    shared strings. Using the OpenXML container directly keeps the pipeline
    reproducible even when optional Excel engines are not installed locally.
    """

    def __init__(self, path: Path):
        self.path = path

    def _load_shared_strings(self, archive: zipfile.ZipFile) -> list[str]:
        if "xl/sharedStrings.xml" not in archive.namelist():
            return []
        root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
        values: list[str] = []
        for item in root.findall(f"{MAIN_NS}si"):
            values.append("".join(text.text or "" for text in item.iter(f"{MAIN_NS}t")))
        return values

    def _sheet_paths(self, archive: zipfile.ZipFile) -> list[tuple[str, str]]:
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        rel_lookup = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels}

        sheets: list[tuple[str, str]] = []
        for sheet in workbook.find(f"{MAIN_NS}sheets") or []:
            name = sheet.attrib["name"]
            relationship_id = sheet.attrib[f"{REL_NS}id"]
            target = rel_lookup[relationship_id]
            path = "xl/" + target.lstrip("/") if not target.startswith("xl/") else target
            sheets.append((name, path))
        return sheets

    def list_sheets(self) -> list[SheetInfo]:
        infos: list[SheetInfo] = []
        with zipfile.ZipFile(self.path) as archive:
            for name, path in self._sheet_paths(archive):
                root = ET.fromstring(archive.read(path))
                dimension_node = root.find(f"{MAIN_NS}dimension")
                dimension = dimension_node.attrib.get("ref", "") if dimension_node is not None else ""
                max_row, max_col = _dimension_to_shape(dimension)
                merges = root.find(f"{MAIN_NS}mergeCells")
                merge_count = len(list(merges)) if merges is not None else 0
                infos.append(SheetInfo(name, path, dimension, max_row, max_col, merge_count))
        return infos

    def _cell_value(self, cell: ET.Element, shared_strings: list[str]) -> str:
        cell_type = cell.attrib.get("t")
        if cell_type == "inlineStr":
            return "".join(text.text or "" for text in cell.iter(f"{MAIN_NS}t"))

        value_node = cell.find(f"{MAIN_NS}v")
        if value_node is None:
            return ""

        raw_value = value_node.text or ""
        if cell_type == "s":
            return shared_strings[int(raw_value)]
        if cell_type == "b":
            return "TRUE" if raw_value == "1" else "FALSE"
        return raw_value

    def iter_rows(self, sheet_name: str) -> Iterable[list[str]]:
        with zipfile.ZipFile(self.path) as archive:
            shared_strings = self._load_shared_strings(archive)
            sheet_lookup = dict(self._sheet_paths(archive))
            if sheet_name not in sheet_lookup:
                raise KeyError(f"Worksheet not found: {sheet_name}")

            with archive.open(sheet_lookup[sheet_name]) as sheet_file:
                for _, element in ET.iterparse(sheet_file, events=("end",)):
                    if element.tag != f"{MAIN_NS}row":
                        continue

                    row_values: dict[int, str] = {}
                    max_index = -1
                    for cell in element.findall(f"{MAIN_NS}c"):
                        index = _column_index(cell.attrib.get("r", "A1"))
                        row_values[index] = self._cell_value(cell, shared_strings)
                        max_index = max(max_index, index)

                    yield [row_values.get(index, "") for index in range(max_index + 1)]
                    element.clear()

    def sample_rows(self, sheet_name: str, limit: int = 15) -> list[list[str]]:
        rows: list[list[str]] = []
        for row in self.iter_rows(sheet_name):
            rows.append(row)
            if len(rows) >= limit:
                break
        return rows

    def read_sheet(self, sheet_name: str, header_row_index: int = 0) -> pd.DataFrame:
        rows = list(self.iter_rows(sheet_name))
        if not rows:
            return pd.DataFrame()
        if header_row_index >= len(rows):
            raise ValueError(f"Header row {header_row_index + 1} outside worksheet {sheet_name}")

        header = rows[header_row_index]
        keep_positions = [idx for idx, value in enumerate(header) if str(value).strip()]
        columns = [str(header[idx]).strip() for idx in keep_positions]

        records: list[list[str]] = []
        for row in rows[header_row_index + 1 :]:
            if not any(str(value).strip() for value in row):
                continue
            padded = row + [""] * (max(keep_positions, default=-1) + 1 - len(row))
            records.append([padded[idx] for idx in keep_positions])

        return pd.DataFrame(records, columns=columns)

