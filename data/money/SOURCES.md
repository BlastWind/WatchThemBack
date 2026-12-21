# Sources for data/money/

Retrieved 2026-12-17 (the date on the machine's clock when `governments/us-va/fetch/money_fetch.py` ran, logged per file in
`fetch_log.csv`; the task brief named 2026-12-18). Host contacted: apps.elections.virginia.gov only. One request at a
time, at least one second apart, redirects refused, client name "research-client". The first six requests, sent with
the client name "python-urllib (research)", were answered 403 and are in the log; nothing was saved from them.

| What | URL |
|---|---|
| Report headers, one file a month | `https://apps.elections.virginia.gov/SBE_CSV/CF/<YYYY_MM>/Report.csv` |
| Itemised cash contributions, one file a month | `https://apps.elections.virginia.gov/SBE_CSV/CF/<YYYY_MM>/ScheduleA.csv` |

Months: 2024_01 to 2026_12, all 36 present (no 404). 72 files, 424,570,649 bytes (405 MB) in total: 68 fetched in this
run (327,681,890 bytes) and 4 already on disk from the Phase 0 sample (2025_07 and 2025_10, 96,888,759 bytes, same URLs,
retrieved 2026-12-17). The whole set is under the 3 GB limit, so no month was left out.

Bytes per month, Report.csv + ScheduleA.csv:

| Month | Bytes | Month | Bytes | Month | Bytes |
|---|---|---|---|---|---|
| 2024_01 | 23,341,909 | 2025_01 | 24,198,634 | 2026_01 | 43,861,016 |
| 2024_02 | 402,721 | 2025_02 | 439,301 | 2026_02 | 504,407 |
| 2024_03 | 400,890 | 2025_03 | 758,640 | 2026_03 | 699,367 |
| 2024_04 | 8,475,920 | 2025_04 | 10,364,243 | 2026_04 | 9,656,412 |
| 2024_05 | 4,084,317 | 2025_05 | 18,349,963 | 2026_05 | 1,937,076 |
| 2024_06 | 2,218,516 | 2025_06 | 28,353,847 | 2026_06 | 4,544,496 |
| 2024_07 | 7,948,741 | 2025_07 | 13,935,668 | 2026_07 | 6,023,580 |
| 2024_08 | 468,490 | 2025_08 | 476,222 | 2026_08 | 542,758 |
| 2024_09 | 10,703,629 | 2025_09 | 53,962,696 | 2026_09 | 7,267,236 |
| 2024_10 | 8,298,877 | 2025_10 | 82,953,091 | 2026_10 | 19,906,256 |
| 2024_11 | 530,199 | 2025_11 | 1,928,424 | 2026_11 | 735,505 |
| 2024_12 | 1,213,493 | 2025_12 | 24,165,629 | 2026_12 | 918,480 |

Also read, already on disk and not fetched again: `.../CF/2025_07/ScheduleG.csv` (each report's own Schedule A total,
used for one self-check).

The downloads are in `data/samples/01_contributions/raw/<YYYY_MM>/`, which git ignores: they hold donors' street
addresses and filers' phone numbers and emails. Nothing in this folder or in the app's outputs carries an address, a
ZIP code, a phone number or an email. The files are rewritten daily by the Department, so a later download will differ.

The member list comes from `app/trackva.db` (table `member`, built by `governments/us-va/normalize/build_db.py` from the LIS 2026 roster).

Files here, all written by `governments/us-va/normalize/build_money.py` except `fetch_log.csv` (`governments/us-va/fetch/money_fetch.py`) and the two `.md`
files: `committee_member.csv`, `member_party.csv`, `unmatched_members.csv`, `possible_same_funder.csv`,
`handcheck_funders.csv`, `inspection_sample_50.csv`, `measurements.json`.

2026-12-18: from a new cloud session, every request to apps.elections.virginia.gov (the same files, the same client
name "research-client", one a second) was answered 403 by the site's CDN (Akamai), including the folder root.
The same requests succeeded on 2026-12-17. Per the standing rule the agent stopped; nothing was saved and the
refused requests were not added to fetch_log.csv.

2026-12-18 rerun: the user ran `governments/us-va/fetch/money_fetch.py 2024_01 2026_12` on their own computer (the site refused the
cloud session, see above); all 68 requests answered 200 and are in `fetch_log.csv`. The build changed slightly from
the 2026-12-17 run, as expected from a source refreshed daily: 54 more contributions ($33,240 more), 44 more report
versions, 5,336 more Schedule A rows read, 11 fewer funder groups. Lines dropped as dated outside the period rose by
1,462, which was not looked into. The 17 "different funder" rulings were kept, and the same 524 pairs are listed.
The Schedule G self-check was skipped because `2025_07/ScheduleG.csv` was not on that machine; `money_fetch.py` now
fetches it.

2026-12-18 rebuild on a second computer (the first was lost): the user fetched all 73 files again (every request
answered 200, `fetch_log.csv`) and rebuilt. Every count and dollar total came out the same as the merge rebuild
(62,259 contributions, $96,668,975.64, 17,462 funder groups), so the build reproduces from a fresh download. The
Schedule G self-check ran for the first time: on all 129 kept July 2025 reports, the sum of the Schedule A lines we
kept equals the report's own Schedule A total. The line counts match on 92 of the 129; the other 37 match in dollars
but not in number of lines, which was not looked into.

2026-12-19 rebuild with every pair ruled (user's computer): 1,234 ids merged by ruling, 16,648 funder groups
(17,438 before). Contributions and dollars unchanged (62,259; $96,668,975.64). The Schedule G check still passes
on all 129 reports. The search listed one new pair (Virginia Pharmacists Association vs Virginia Spirits
Association), which the agent marked different.

## robots.txt and the refresh of 2026-12-20

apps.elections.virginia.gov's robots.txt says `Disallow: /` to every agent; this was first noticed on 2026-12-20. The user
ruled (AGENTS.md) that files a government agency publishes for public download may be fetched under our real client
name ("research-client"), once per update, one request a second, never pretending to be a person or a browser. Under
that rule, on 2026-12-20: 2026_12/Report.csv and ScheduleA.csv fetched again (the Department had updated the folder
that day; the copies of 2026-12-18 are kept outside the build, in raw/superseded/), and 2025_07/ScheduleG.csv fetched
for the report-total check (129 of 129 reports match). Every request is in fetch_log.csv.
