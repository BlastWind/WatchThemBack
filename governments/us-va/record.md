# Virginia's state government (us-va)

Open Civic Data id: `ocd-jurisdiction/country:us/state:va/government`. Parent: the United States (`us`).
Counties, cities and towns in Virginia are governments of their own (`us-va-<place>`) and are not loaded yet.

## Offices (agreed by the user, 2026-12-20)

Governor, Lieutenant Governor, Attorney General, Senator (40 districts), Delegate (100 districts). Evidence:
`normalize/offices_research.py` over every candidate committee in the Elections filings, 2024 to 2026
(`data/offices/us-va/`). Holders and every candidate, losers included, are Politicians. Not loaded yet.

## Sources

| What | Where | Fetched by | Terms |
|---|---|---|---|
| Bills, history, votes, members, committees, seats, patrons | LIS bulk files, https://lis.blob.core.windows.net/lisfiles/20261/ | `fetch/lis_fetch.py`, `fetch/roster_fetch.py` | Copies and a public database approved; redistributing the original files is not (kept out of git) |
| District, party, photo of members serving now | https://house.vga.virginia.gov/members, the Senate's member list | `fetch/roster_fetch.py` | public pages |
| Pictures of other politicians; logos of organisations | the statewide offices' own pages, Wikipedia and Wikimedia Commons (free licences only), organisations' own home pages | `fetch/pictures.py` | public pages; `data/pictures/us-va/METHOD.md` |
| Contributions (Schedule A), payments (Schedule D), reports | Department of Elections bulk folder, https://apps.elections.virginia.gov/SBE_CSV/CF/ | `fetch/money_fetch.py` (the host's robots.txt disallows every agent; allowed as files the Department publishes for download, AGENTS.md, 2026-12-20) | public; files hold street addresses, phones and emails, which are never read into the tables |
| Election results: every candidate, votes, winner (2023 onward) | Department of Elections results site, https://enr.elections.virginia.gov/results/public/virginia | `fetch/results_fetch.py` | public; no robots.txt (see data/samples/11_results/SOURCES.md) |
| The law naming the elected offices | https://law.lis.virginia.gov (approved 2026-12-20) | not fetched yet | public |
| News | the eight sites approved 2026-12-20 (plan.md) and any public site since | not fetched yet | Virginia Mercury and VPM bar AI crawlers by name in robots.txt, which the user ruled a refusal (2026-12-20): not fetched |

Each sample's own `SOURCES.md` under `data/samples/` gives the exact files and retrieval dates.

## The checklist for Virginia (FINDINGS.md has the evidence)

- The full questionnaire, answered 2026-12-23: the "Virginia" tab of https://claude.ai/artifact/Bxhi32Ph9a9e4xR7QydTza
- Floor and committee votes: named roll calls. Senate subcommittee votes: not found by us. LIS shows none for 2025 or 2026,
  but Senate Rule 20(d) says "All votes on bills shall be recorded", so "not recorded" is not proven (checked 2026-12-23,
  https://apps.senate.virginia.gov/Portal/Resources/SenateRules.pdf).
- Bills: history, referrals, outcome, summaries; full text is not loaded.
- Committees: names and seats; no roles (chair) and no dates, and only members serving now.
- Money: itemised gifts and payments from 2012 on; no donor id, so donors are matched by rule and by raters.
- Lobbying: blocked (the filing database is behind a CAPTCHA). Not found by us.
- Budget amendments: pages readable, no bulk file. Not loaded.

## Stages

`fetch/` downloads raw files into `data/samples/` (not in git). `normalize/` builds the database from them
(`build_db.py`, then `build_money.py`); splitting it at the standard tables is step 2 of the order of work.
