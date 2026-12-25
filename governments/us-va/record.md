# Virginia's state government (us-va)

Open Civic Data id: `ocd-jurisdiction/country:us/state:va/government`. Parent: the United States (`us`).
Counties, cities and towns in Virginia are governments of their own (`us-va-<place>`) and are not loaded yet.

## Offices (agreed by the user, 2026-12-20)

Governor, Lieutenant Governor, Attorney General, Senator (40 districts), Delegate (100 districts). Evidence:
`normalize/offices_research.py` over every candidate committee in the Elections filings, 2024 to 2026
(`data/offices/us-va/`). Holders and every candidate, losers included, are Politicians. Loaded. Who held a statewide office from when to when: `terms.csv`.

## Sources

| What | Where | Fetched by | Terms |
|---|---|---|---|
| Bills, history, votes, members, committees, seats, patrons | LIS bulk files of every session from 2023 on (data/samples/14_lis_sessions/SOURCES.md) | `fetch/lis_fetch.py`, `fetch/roster_fetch.py` | Copies and a public database approved; redistributing the original files is not (kept out of git) |
| District, party, photo of members serving now | https://house.vga.virginia.gov/members, the Senate's member list | `fetch/roster_fetch.py` | public pages |
| Pictures of other politicians; logos of organisations | the statewide offices' own pages, Wikipedia and Wikimedia Commons (free licences only), organisations' own home pages | `raters/pictures.py` | public pages; `data/pictures/us-va/METHOD.md` |
| Contributions (Schedule A), payments (Schedule D), reports | Department of Elections bulk folder, https://apps.elections.virginia.gov/SBE_CSV/CF/ | `fetch/money_fetch.py` (the host's robots.txt disallows every agent; allowed as files the Department publishes for download, AGENTS.md, 2026-12-20) | public; files hold street addresses, phones and emails, which are never read into the tables |
| Election results: every candidate, votes, winner (2023 onward) | Department of Elections results site, https://enr.elections.virginia.gov/results/public/virginia | `fetch/results_fetch.py` | public; no robots.txt (see data/samples/11_results/SOURCES.md) |
| The law naming the elected offices | https://law.lis.virginia.gov (approved 2026-12-20) | not fetched yet | public |
| Member budget requests, 2012 onward | https://budget.lis.virginia.gov | `fetch/budget_fetch.py` | public pages; data/samples/15_budget_requests/SOURCES.md |
| Executive orders, clemency reports, Attorney General opinions and consumer cases | the offices' own sites and archived copies | `fetch/acts_fetch.py` | public pages; data/samples/16_office_acts/SOURCES.md |
| Statewide ballot questions, and the side each referendum committee is on | Department of Elections, committee registrations, news | by two raters (data/ballot/us-va/METHOD.md) | public pages |
| News | the outlets named in `build.json`, `news_sites` | `raters/news_fetch.py` | Virginia Mercury and VPM bar AI crawlers by name in robots.txt, which the user ruled a refusal (2026-12-20): not fetched |

Each sample's own `SOURCES.md` under `data/samples/` gives the exact files and retrieval dates.

## The checklist for Virginia (FINDINGS.md has the evidence)

- The full questionnaire, answered 2026-12-23: the "Virginia" tab of https://claude.ai/artifact/Bxhi32Ph9a9e4xR7QydTza
- Floor and committee votes: named roll calls. Senate subcommittee votes: not found by us. LIS shows none for 2025 or 2026,
  but Senate Rule 20(d) says "All votes on bills shall be recorded", so "not recorded" is not proven (checked 2026-12-23,
  https://apps.senate.virginia.gov/Portal/Resources/SenateRules.pdf).
- Bills: history, referrals, outcome, summaries; full text is not loaded.
- Committees: names and seats in each session since 2023; no roles (chair) and no dates.
- Money: itemised gifts and payments from 2012 on; no donor id, so donors are matched by rule and by raters.
- Lobbying: blocked (the filing database is behind a CAPTCHA). Not found by us.
- Budget amendments: every member request from 2012 on is loaded. Which were approved is not shown by the site.
- Ballot questions: 14 statewide since 2012. A committee's registration form says which side it is on; the bulk money files do not.
- Election results before 2023: not found by us. The state's older results site refuses AI readers in its robots.txt.

## Stages

`fetch/` downloads raw files into `data/samples/` (not in git). `normalize/load_votes.py`, `load_money.py`, `load_elections.py` and `load_law.py` read them
into the standard tables; `build/build_all.py us-va` runs them and everything after. `build.json` says where Virginia's older folders are, which rulings
are in force, and what only Virginia needs. `normalize/budget_requests.py` and `office_acts.py` turn the budget site's pages and the offices' own lists into
`data/budget/us-va/` and `data/offices/us-va/acts/`, when those are fetched again. The labelling inputs (`funder_list.py`, `registry_match.py`, `face_labels.py`,
`funder_industries.py`, `evidence_inputs.py`) belong to Virginia's dated runs; a new government uses `raters/industries.py`.
`test_us_va.py` checks what is true of Virginia only.
