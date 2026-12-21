# Official election results

Retrieved 2026-12-20 by `governments/us-va/fetch/results_fetch.py` (one request a second, client name "research-client").
The raw files stay out of git (`raw/`); `fetch_log.csv` lists every request.

| What | Address | Notes |
|---|---|---|
| The list of elections | https://enr.elections.virginia.gov/results/public/api/jurisdictions/virginia | 32 elections, 2023 primaries to the 2026 November general |
| One election's results | https://enr.elections.virginia.gov/results/public/api/elections/virginia/<election id>/data | Every contest, candidate, vote count, party and the Department's winner flag; the page a reader sees is https://enr.elections.virginia.gov/results/public/virginia/elections/<election id> |

The Department of Elections' results page (https://www.elections.virginia.gov/resultsreports/election-results/) links
this site. The site has no robots.txt (checked 2026-12-20). Two of the 32 elections were not yet marked official when
fetched (2026 April 21 special, 2023 August 29 special); the fetch script fetches those again on its next run.

Not used:
- https://historical.elections.virginia.gov/ (results back to 1789): its robots.txt disallows AI agents by name
  (ClaudeBot, anthropic-ai, GPTBot and others). Two pages and its scripts were read before that was seen; nothing from
  them is kept.
- https://apps.elections.virginia.gov/SBE_CSV/ELECTIONS/ (bulk results and winners CSVs to 2023): its robots.txt
  disallows all crawlers. The same host serves the campaign finance files this project already uses; that question
  is with the user (data/decide/2026-12-20-robots/).
