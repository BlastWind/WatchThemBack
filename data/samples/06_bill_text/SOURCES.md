# Sources: 06_bill_text (retrieved 2026-12-17)

**Full session of bill summaries for the labelling test: 2024_csv/Summaries.csv** (2024 regular session, all 3,597 measures, no key needed). Titles are in ../04_bill_history/2024_Bills.csv (column Bill_description). Join on bill number after stripping zero padding (Summaries uses HB0001, Bills uses HB1).

| File | Source | Notes |
|---|---|---|
| 2024_csv/Summaries.csv | https://legacylis.virginia.gov/SiteInformation/csv/241/Summaries.csv | Unmodified, 3.3 MB. Columns SUM_BILNO, SUMMARY_DOCID, SUMMARY_TYPE, SUMMARY_TEXT. 4,802 rows: Introduced 3,597, Passed House of Origin 786, Passed Both Chambers 375, Enacted 44. Text contains HTML tags and line breaks inside quoted fields |
| 2024_csv/Section.csv | https://legacylis.virginia.gov/SiteInformation/csv/241/Section.csv | Unmodified. Bill_Number, CodeSection (comma-joined list of Code sections), Subjects. UTF-8 with BOM |
| 2024_csv/CiBillSubjects.csv | https://legacylis.virginia.gov/SiteInformation/csv/241/CiBillSubjects.csv | Bill to subject-index terms |
| 2024_csv/CiParentChildSubjects.csv | https://legacylis.virginia.gov/SiteInformation/csv/241/CiParentChildSubjects.csv | Subject hierarchy |
| 2024_csv/Amendments.csv | https://legacylis.virginia.gov/SiteInformation/csv/241/Amendments.csv | Bill to amendment document ids |
| 2016_fulltext_HB5.html | https://legacylis.virginia.gov/cgi-bin/legp604.exe?161+ful+HB5 | 2016 full text page; Code sections appear only in the bill title sentence |
| 1994_summary_HB1.html | https://legacylis.virginia.gov/cgi-bin/legp604.exe?941+sum+HB1 | Shows HTML bill pages reach back to the 1994 session |
| legacy_csv_download_page.html | https://legacylis.virginia.gov/SiteInformation/ftp.html | The legacy "CSV File Download" page (file list and column definitions) |
| lis_api_postman_collection.json | https://documenter.getpostman.com/api/collections/6722140/2sA3e4B9hg?segregateAuth=true&versionTag=latest | Public docs for "New LIS API" (view page: https://documenter.getpostman.com/view/6722140/2sA3e4B9hg) |
| lis_api_endpoint_outline.txt | Derived from the JSON above by scripts/postman_outline.py | Intro text and endpoint list |

Not fetched (domain outside the allowed list): https://lis.blob.core.windows.net/lisfiles/<session_code>/<file>.csv, where the current LIS site (lis.virginia.gov/data-files) says 2025 and 2026 session CSVs live, for example .../lisfiles/20261/Summaries.csv.
LIS asks that original CSV files not be redistributed; keep these copies private and link to the source.

## 2026 regular session (added 2026-12-17, retrieved 2026-12-17)

**Full 2026 regular session for the labelling step: `2026_csv/Bills.csv` (titles, column Bill_description, 3,646 measures) and `2026_csv/Summaries.csv` (5,776 summary rows covering 3,637 measures).** Join on bill number after stripping zero padding (Summaries `HB0001`, Bills `HB1`). Both folders named `2026_csv/` are git-ignored.

Blob names are case-sensitive; the saved name differs from the blob name where shown. File list and exact names come from the `data-files` page code at https://lis.virginia.gov/data-files and from https://help.lis.virginia.gov/data/index.asp.

| File | Source | Notes |
|---|---|---|
| 2026_csv/Bills.csv | https://lis.blob.core.windows.net/lisfiles/20261/BILLS.CSV | Unmodified. Blob last modified 2026-12-17. Same 41 columns as 2024 |
| 2026_csv/Summaries.csv | https://lis.blob.core.windows.net/lisfiles/20261/Summaries.csv | Unmodified, 4.3 MB. Types: SUMMARY AS INTRODUCED 3,637, AS PASSED HOUSE 528, AS PASSED SENATE 341, AS PASSED 1,156, AS ENACTED WITH GOVERNOR'S RECOMMENDATION 114. Nine measures (HR2001 to HR2009) have no summary |
| 2026_csv/History.csv | https://lis.blob.core.windows.net/lisfiles/20261/HISTORY.CSV | Unmodified. Blob last modified 2026-07-29; last action date in the file is 2026-06-29 |
| 2026_csv/Vote.csv | https://lis.blob.core.windows.net/lisfiles/20261/VOTE.CSV | Unmodified. No header. 11,175 rows, of which 2,046 are a vote id with no member votes |
| 2026_csv/Amendments.csv | https://lis.blob.core.windows.net/lisfiles/20261/Amendments.csv | |
| 2026_csv/FiscalImpactStatements.csv | https://lis.blob.core.windows.net/lisfiles/20261/FiscalImpactStatements.csv | Bill, document id, PDF URL |
| 2026_csv/VoteStatements.csv | https://lis.blob.core.windows.net/lisfiles/20261/VoteStatements.csv | Members' recorded statements about a vote |
| 2026_csv/Docket.csv, 2026_csv/Subdocket.csv | https://lis.blob.core.windows.net/lisfiles/20261/DOCKET.CSV, https://lis.blob.core.windows.net/lisfiles/20261/SUBDOCKET.CSV | Populated in 2026 (empty in 2024) |
| 2026_csv/CiBillSubjects.csv | https://lis.blob.core.windows.net/lisfiles/20261/CIBillSubjects.csv | Only 110 rows covering 45 measures (8,925 rows in 2024) |
| 2026_csv/CiParentChildSubjects.csv | https://lis.blob.core.windows.net/lisfiles/20261/CIParentChildSubjects.csv | |
| (not available) | https://lis.blob.core.windows.net/lisfiles/20261/SECTION.csv | 404. Also 404 as Section.csv, SECTION.CSV, Sections.csv, section.csv, and for 2025 (`20251`). The site's file list still names it |
| 2026_checks_output.txt | Output of scripts/lis_2026_checks.py | Flags, summaries coverage, roster columns, id comparison with 2024, scorecard bill numbers matched to LIS titles |

Other sessions seen on the same host (HEAD request on BILLS.CSV only, not downloaded): `20251` (2025 regular), `20262` (2026 special session), `20271` (2027 prefiles). `20252` returned 404.
Permitted use and update frequency are stated at https://help.lis.virginia.gov/data/index.asp (quoted in data/findings/legislation.md).

## 2025 regular session (added 2026-12-17, retrieved 2026-12-17)

Fetched for the Part B labelling test (one scorecard covers the 2024 and 2025 sessions). Folder `2025_csv/` is git-ignored.

| File | Source | Notes |
|---|---|---|
| 2025_csv/Bills.csv | https://lis.blob.core.windows.net/lisfiles/20251/BILLS.CSV | Unmodified, 1.2 MB, saved as Bills.csv. 3,512 measures; titles in Bill_description |
| 2025_csv/Summaries.csv | https://lis.blob.core.windows.net/lisfiles/20251/Summaries.csv | Unmodified, 3.2 MB. 4,567 rows; SUMMARY AS INTRODUCED 3,512 (one per measure) |

Derived files for the test are under `data/partB/` (see `data/partB/NOTES.md`), built by `governments/us-va/normalize/build_partB.py`.
