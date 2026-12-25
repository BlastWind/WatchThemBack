# Sources - 31_fairfax_election_results

A test sample of the county Office of Elections' result reports, fetched 2026-12-25, client name "research-client", one request a second.
Index: https://www.fairfaxcounty.gov/elections/results (1990 to November 2026). Terms and robots.txt: as in ../30_fairfax_board_summaries/SOURCES.md.

| File | Address |
| --- | --- |
| 2003_11.pdf | https://www.fairfaxcounty.gov/elections/sites/elections/files/Assets/result/historical/2003_11_NOVEMBER_GENERAL_RESULTS.pdf (headed "UNOFFICIAL RETURNS") |
| 2019_11.pdf | https://www.fairfaxcounty.gov/elections/sites/elections/files/Assets/result/historical/2019_11_NOVEMBER_GENERAL_RESULTS.pdf |
| 2023_06.pdf | https://www.fairfaxcounty.gov/elections/sites/elections/files/Assets/result/2023June_Overview_Precincts_FinalReport.pdf |
| 2023_11.pdf | https://www.fairfaxcounty.gov/elections/sites/elections/files/Assets/result/november_7_2023_general_and_special_elections_results_11.14.pdf |
| 2025_12.pdf | https://www.fairfaxcounty.gov/elections/sites/elections/files/Assets/Documents/PDF/2025-12-09_SpecialElectionBraddockSupervisor_results-OFFICIAL.pdf |
| 2026_11.pdf | https://www.fairfaxcounty.gov/elections/sites/elections/files/Assets/Documents/PDF/Nov2026_results_official.pdf |

| File in raw/ | SHA-256 |
| --- | --- |
| 2003_11.pdf | `3b605e7f18acf0ede2551c76ea6694abdbc21a56c7ca9ceb1319a8bf7337e238` |
| 2019_11.pdf | `5954d2ac3ecf8aae3ff39ae52a4f466dc1e8c453b4f0fe5f89c717e1afdbf761` |
| 2023_06.pdf | `806e60178900a2634b9823c9022bc23eb1cdd77feb10976de5f7625db1329cd3` |
| 2023_11.pdf | `17349242d7057e101f6e1d239b077ea653ec11118ae1aeabc059127f41abaa41` |
| 2025_12.pdf | `b51ed9f3e27e8fcc3d55bca7c95d00446dffdd76cfd675629dcf3496346279f1` |
| 2026_11.pdf | `10cffb1a32a7b8308ae1aaab382d82f786649073656226756f1bf9a836b4a6aa` |
| results_index.html | `e82a34b8d4286174257153152b5892c6c250d0626e5ba2808d5e16b1129350db` |

## The loaded elections

`results.csv` lists the 30 PDFs of June 2019 to November 2026: date, title, address, SHA-256. Fetched 2026-12-25 by `governments/us-va-fairfax-county/fetch/elections.py`, client name "research-client", at one request a second. No slowdown, no refusal. Five hold a contest for an office covered here.
