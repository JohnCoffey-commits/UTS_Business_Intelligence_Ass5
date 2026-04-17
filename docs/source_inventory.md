# Source Inventory

## Parsing Strategy

The BHI workbook is read directly from the `.xlsx` OpenXML container. No worksheet is manually exported to CSV. The result worksheets use row 1 as the true table header. `Metadata` and `Fields` include title/preamble rows, so the pipeline detects the first row containing the real metadata field names and stages only the structured columns.

The NSW Health services CSV is treated as the working facility metadata source and is not modified in place.

## BHI Workbook Worksheets

| Sheet | Type | Header row | Rows incl. preamble | Columns | Merged ranges | Likely grain | Key fields |
|---|---:|---:|---:|---:|---:|---|---|
| Metadata | metadata | 8 | 1830 | 6 | 1 | metadata item | name |
| Fields | metadata | 8 | 24 | 7 | 1 | field definition | name |
| Overall results | tabular_result | 1 | 56687 | 16 | 0 | reporting_period x reporting_level x entity x reporting_category/subcategory x measure | reporting_period, reporting_level, entity_id, reporting_category, subcategory, measure_name |
| Results by triage | tabular_result | 1 | 107016 | 16 | 0 | reporting_period x reporting_level x entity x reporting_category/subcategory x measure | reporting_period, reporting_level, entity_id, reporting_category, subcategory, measure_name |
| Results by separation | tabular_result | 1 | 113023 | 16 | 0 | reporting_period x reporting_level x entity x reporting_category/subcategory x measure | reporting_period, reporting_level, entity_id, reporting_category, subcategory, measure_name |
| Results by specified times | tabular_result | 1 | 1432 | 16 | 0 | reporting_period x reporting_level x entity x reporting_category/subcategory x measure | reporting_period, reporting_level, entity_id, reporting_category, subcategory, measure_name |

## NSW Health Services CSV

- Rows: 264
- Columns: 10
- Columns detected: Name, Address, Suburb, Postcode, Phone, Email Address, Fax, LHD, Hospital Website, ED
- Distinct LHD values: 18
- ED status values: No emergency department, Not reporting wait times, Reporting wait times

## Assumptions Recorded

- The BHI result sheets are already long-format tables at reporting-period/entity/measure grain.
- `Overall results` is the primary source for hospital-level quarterly ED benchmarking because it provides total ED measures without triage or separation subcategory fragmentation.
- Triage, separation and specified-time worksheets are staged and audited. They are not used in the primary fact table unless they pass the measure-selection rules.
