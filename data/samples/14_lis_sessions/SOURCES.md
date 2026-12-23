# Sources: 14_lis_sessions (retrieved 2026-12-23)

The Virginia legislature's bulk files, one folder for each session. `governments/us-va/fetch/lis_fetch.py` downloads them; `governments/us-va/normalize/lis.py` reads them into one shape.

| Folder | Session | Address |
|---|---|---|
| 20231 | 2023 regular (and bills of 2022 carried over) | https://legacylis.virginia.gov/SiteInformation/csv/231/ |
| 20241, 20242 | 2024 regular; 2024 special session I | https://lis.blob.core.windows.net/lisfiles/20241/ and /20242/ |
| 20251 | 2025 regular | https://lis.blob.core.windows.net/lisfiles/20251/ |
| 20261, 20262 | 2026 regular; 2026 special session I | https://lis.blob.core.windows.net/lisfiles/20261/ and /20262/ |

Files: Bills, History, Vote, Members, Committees, CommitteeMembers, SubCommittees, SubCommitteeMembers, Sponsors, Summaries, and Section for 2023 and 2024 only (LIS publishes no section file after 2024).
Terms: copies and a public database are approved; redistributing the original files is not. They are kept out of git.

What the files get wrong, and what we do: one vote id sometimes stands for two votes. A roll call whose names do not add up to the count its history line prints is left out (29 calls). In 2023 the Speaker's votes are under the id H0000: it is on every floor vote that H0181 (Todd Gilbert, the Speaker) is missing from, so it is read as H0181.
