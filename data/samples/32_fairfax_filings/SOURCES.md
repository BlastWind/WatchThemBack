# Sources - 32_fairfax_filings

Eight files of the Virginia Department of Elections' bulk campaign finance data, fetched 2026-12-25, client name "research-client", one at a time.
Address: https://apps.elections.virginia.gov/SBE_CSV/CF/<YYYY_MM>/<file>.csv ; the file name here is <YYYY_MM>_<file>.csv.

Terms: the host's robots.txt says `User-agent: *` / `Disallow: /`. Fetched under the user's rule that files a government agency publishes for
public download may be fetched despite robots.txt, once per update, under our real client name (plan.md). The files hold donors' street
addresses and filers' phones and emails: raw/ stays out of git.

Report, ScheduleA and ScheduleD for 2024_01 to 2026_12 were already in ../01_contributions/raw/ and were read there, not fetched again.

| File in raw/ | SHA-256 |
| --- | --- |
| 2023_10_Report.csv | `a105077d4a8aec0416eefc0ce5b702e9f0933bc783d572f54577d5786d349aae` |
| 2023_10_ScheduleA.csv | `e48ac8fbf4828040cb05edf0cced8cbbcb15a2b3048dc692208cbba508b719ff` |
| 2023_10_ScheduleH.csv | `902999d19559a863418e32b91f78add3152d86927974d6d2227603f99f230557` |
| 2025_07_ScheduleB.csv | `b8f79de98420efa71ddd230006f86e893bf5ff1e7123b85437ff3c2df47992f8` |
| 2025_07_ScheduleC.csv | `0cdb28baad7dd3f749a28871c3c1b5740f03a244c6f1e7f97d40801f1d419503` |
| 2025_07_ScheduleG.csv | `478dc3ce5743279b86bbfad3b8b21851bba0a31ad6e866d4a8a97764b77dbfb8` |
| 2025_07_ScheduleH.csv | `ad4b0d26063322465e1b51518aa172fc9ab85491cfdc047b2c5a10276df870db` |
| 2026_01_ScheduleH.csv | `6c069ae3d7fbf2f7808317b144594989bf11a3c887536420b1118e25624ab21b` |

## The loaded files

Report, ScheduleA and ScheduleD of 2020_01 to 2023_12, and ScheduleG of 2020_01 to 2026_12, were fetched 2026-12-25 by `governments/us-va-fairfax-county/fetch/money.py` into `../01_contributions/raw/<YYYY_MM>/`, one file at a time, at one request a second or slower, client name "research-client". No slowdown, no refusal, no 404. Each request is in `data/money/us-va-fairfax-county/fetch_log.csv`, with its size. The 2024 to 2026 files were already there.
