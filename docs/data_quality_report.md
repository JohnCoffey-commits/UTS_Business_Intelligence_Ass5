# Data Quality Report

## Scope

The final analytical outputs focus on hospital-level emergency department benchmarking for 2018 Q1 to 2024 Q4. The primary fact table uses BHI `Overall results` measures that are consistently available at hospital-quarter grain.

## Key Checks

- Selected primary measures: 10
- Final fact rows: 21,610
- Hospitals in hospital dimension: 79
- Duplicate hospital-quarter-measure rows in fact: 0
- Missing numeric measure values in fact: 0.76%
- Unmatched BHI hospitals requiring review: 3
- Matched hospitals with LHD mismatch after standardisation: 0

## Benchmark Feature Rules

- Performance measures are assigned a direction from the BHI measure name and metric. Time measures are lower-is-better; target-compliance percentages are higher-is-better.
- `gap_to_peer_group_avg` and `gap_to_lhd_avg` are positive when the hospital is worse than the relevant benchmark for performance measures.
- `persistent_underperformance_flag` is true when the hospital is worse than its peer-group average in at least three of the last four quarters for the same measure.
- `priority_score` combines peer-group underperformance gap percentile (45%), persistence (30%), volatility percentile (15%), and emergency-presentation demand percentile (10%).

## Remaining Review Items

- Some BHI hospital names could not be joined confidently to the NSW Health services CSV. They are retained in the fact table and listed in `output/unmatched_hospitals.csv`.
- No LHD mismatches were detected among matched hospitals.

## Profile Output

Column-level profiles, null percentages, distinct counts, duplicate-key checks and numeric summaries are available in `output/data_profile_summary.csv`.
