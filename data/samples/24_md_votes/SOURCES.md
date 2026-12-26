# Maryland General Assembly: every bill page, vote sheet and member page, 2023 to 2026

Fetched 2026-12-25 by `governments/us-md/fetch/legislature.py`, as `research-client`. One request a second until 12:46, then up to five a second (the user, 2026-12-25); reached 4.9 to 5.0 a second; slowdowns logged: 0.
mgaleg.maryland.gov has no robots.txt (404) and no terms of use that we found. Nothing was refused. `raw/` is git-ignored.

| Session | Finished | Bill pages | Vote sheets | Sheets missing | Member pages | sha256 of the folder (first 16) |
| --- | --- | --- | --- | --- | --- | --- |
| 2026 | 2026-12-25 13:10 | 2677 | 5103 | 0 | 190 | `9262a516a7b604bb` |
| 2025 | 2026-12-25 13:35 | 2617 | 4710 | 0 | 191 | `0581c847ce3b8e24` |
| 2024 | 2026-12-25 14:04 | 2728 | 5597 | 0 | 188 | `c4eff09a197754f3` |
| 2023 | 2026-12-25 14:28 | 2284 | 4623 | 0 | 192 | `3a5f59e0c42885c3` |

The special sessions of December 2025 and August 2026 are in the years they belong to (2025, 2026). Counts are of links found on the bill pages, not a total the State states.

| In raw/ | Address |
| --- | --- |
| `<year>/bill/` | https://mgaleg.maryland.gov/mgawebsite/Legislation/Details/<bill>?ys=<session>, for every bill of the open data (`20_md_mga`) |
| `sheet/` | The PDFs those pages link, and the text read from each, such as https://mgaleg.maryland.gov/2026RS/votes/house/0076.pdf (40,066 files, `7d408bb5ad1577d2`) |
| `<year>/member/` | https://mgaleg.maryland.gov/mgawebsite/Members/Details/<member>?ys=<session> |
| `problems.json` | Written by the loader: sheets, names and committees it left out |

`portraits.csv`: the address of the General Assembly's own portrait of each of the 208 people who have sat since 2023, https://mgaleg.maryland.gov/2027RS/images/, 2026-12-25, by `fetch/portraits.py`. No robots.txt and no terms of use found. The pictures are in `data/photos/us-md/`, out of git.
