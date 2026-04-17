# Manual Alias Evidence Table

## How To Interpret This Table

This table is a report-friendly companion to `output/hospital_name_mapping_review.csv`. It focuses on mappings that need explicit explanation: accepted manual aliases and unresolved fuzzy candidates. Accepted aliases are used in the BI join. Unresolved candidates are **not** used in the join; they are retained only to show what the nearest candidate was.

## Accepted Manual Aliases

| bhi_name_raw | nsw_name_raw | hospital_name_std | mapping_type | evidence | lhd_check | decision | confidence_level | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Batemans Bay Hospital and Health Service | Bateman's Bay District Hospital | batemans bay | accepted_manual_alias | BHI and NSW LHD values match after standardisation. Names differ by service/campus naming convention rather than a conflicting locality. Difference includes punctuation, hyphenation, suburb qualifier, or naming style. | LHD matched | accepted for BI join | high | Accepted because the source names are plausible variants and LHD validation supports the join. |
| Coffs Harbour Health Campus | Coffs Harbour Base Hospital | coffs harbour health campus | accepted_manual_alias | BHI and NSW LHD values match after standardisation. Names differ by service/campus naming convention rather than a conflicting locality. | LHD matched | accepted for BI join | high | Accepted because the source names are plausible variants and LHD validation supports the join. |
| John Hunter Hospital | John Hunter Hospital (including Royal Newcastle Centre and John Hunter Children's Hospital) | john hunter | accepted_manual_alias | BHI and NSW LHD values match after standardisation. NSW name is a longer facility label or parenthetical expansion of the BHI name. Difference includes punctuation, hyphenation, suburb qualifier, or naming style. | LHD matched | accepted for BI join | high | Accepted because the source names are plausible variants and LHD validation supports the join. |
| Lachlan Health Service - Forbes | Forbes District Hospital | lachlan forbes | accepted_manual_alias | BHI and NSW LHD values match after standardisation. Names differ by service/campus naming convention rather than a conflicting locality. Difference includes punctuation, hyphenation, suburb qualifier, or naming style. | LHD matched | accepted for BI join | high | Accepted because the source names are plausible variants and LHD validation supports the join. |
| Lithgow Hospital | Lithgow Integrated Health Service | lithgow | accepted_manual_alias | BHI and NSW LHD values match after standardisation. Names differ by service/campus naming convention rather than a conflicting locality. | LHD matched | accepted for BI join | high | Accepted because the source names are plausible variants and LHD validation supports the join. |
| Maitland Hospital | The New Maitland Hospital | maitland | accepted_manual_alias | BHI and NSW LHD values match after standardisation. | LHD matched | accepted for BI join | high | Accepted because the source names are plausible variants and LHD validation supports the join. |
| Manning Hospital | Manning Rural Referral Hospital (Taree) | manning | accepted_manual_alias | BHI and NSW LHD values match after standardisation. NSW name is a longer facility label or parenthetical expansion of the BHI name. | LHD matched | accepted for BI join | high | Accepted because the source names are plausible variants and LHD validation supports the join. |
| Shoalhaven District Memorial Hospital | Shoalhaven Hospital | shoalhaven memorial | accepted_manual_alias | BHI and NSW LHD values match after standardisation. | LHD matched | accepted for BI join | high | Accepted because the source names are plausible variants and LHD validation supports the join. |
| St Vincent's Hospital Sydney | St Vincent's Hospital | st vincent s sydney | accepted_manual_alias | BHI and NSW LHD values match after standardisation. Difference includes punctuation, hyphenation, suburb qualifier, or naming style. | LHD matched | accepted for BI join | high | Accepted because the source names are plausible variants and LHD validation supports the join. |
| Sutherland Hospital | Sutherland Hospital & Community Health Service | sutherland | accepted_manual_alias | BHI and NSW LHD values match after standardisation. Names differ by service/campus naming convention rather than a conflicting locality. | LHD matched | accepted for BI join | high | Accepted because the source names are plausible variants and LHD validation supports the join. |
| Sydney Children's Hospital, Randwick | Sydney Children's Hospital | sydney children s randwick | accepted_manual_alias | BHI and NSW LHD values match after standardisation. Difference includes punctuation, hyphenation, suburb qualifier, or naming style. | LHD matched | accepted for BI join | high | Accepted because the source names are plausible variants and LHD validation supports the join. |

## Unresolved Candidates

| bhi_name_raw | nsw_name_raw | hospital_name_std | mapping_type | evidence | lhd_check | decision | confidence_level | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Byron Central Hospital | Byron District Hospital | byron central | unresolved_candidate | Nearest candidate was `Byron District Hospital` with similarity 0.5556; score is below the high-confidence threshold and was not used for joining. | suggested candidate LHD matches BHI LHD | not joined; pending human review | low | Candidate retained for transparency only; final BI outputs do not inherit NSW metadata for this BHI hospital. |
| Hawkesbury District Hospital | Canterbury Hospital | hawkesbury | unresolved_candidate | Nearest candidate was `Canterbury Hospital` with similarity 0.6; score is below the high-confidence threshold and was not used for joining. | suggested candidate LHD does not match BHI LHD | not joined; pending human review | low | Candidate retained for transparency only; final BI outputs do not inherit NSW metadata for this BHI hospital. |
| South East Regional Hospital | Scott Memorial Hospital, Scone | south east regional | unresolved_candidate | Nearest candidate was `Scott Memorial Hospital, Scone` with similarity 0.4615; score is below the high-confidence threshold and was not used for joining. | suggested candidate LHD does not match BHI LHD | not joined; pending human review | low | Candidate retained for transparency only; final BI outputs do not inherit NSW metadata for this BHI hospital. |

## Report Writing Guidance

- Use the accepted-alias rows as appendix evidence for the hospital-name integration step.
- State that LHD consistency was used as supporting evidence, not as the only basis for matching.
- State that unresolved candidates remained unmatched and that NSW service metadata was not applied to them in the final BI outputs.
- Do not claim unresolved candidates are correct matches unless the team verifies them externally.
