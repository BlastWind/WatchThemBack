# Sources of the evidence pages, Virginia

- Web pages: `pages/index.csv` lists every address asked for, the date and the site's answer. Fetched as "research-client",
  robots.txt read first, one request a second to any one site (`raters/pages.py`). The saved text is not published.
- Web searches: `searches.jsonl`, with the date and the engines that answered (Startpage, Yandex, Yahoo and Google through
  Hound, `raters/search.py`).
- Gifts: the Department of Elections' bulk files, already loaded (`data/samples/01_contributions/SOURCES.md`).
- Bills, votes and vetoes: LIS, from `app/trackva.db`.
- Leads: `data/money/industry/deep_top10/` (an unchecked first pass by another model) and articles in `data/news/us-va/`.
- The deeper-browsing trial, 2026-12-22: the addresses, dates and answers are in `deeper_trial/pages/index.csv` (new pages) and
  `deeper_trial/pages_links/index.csv` (pages opened a second time for their links), under the same rules.
- Joining names, 2026-12-22 (`data/money/join_names/`): 73 searches in its `searches.jsonl`, pages in `pages/index.csv`, same rules.
- Industry labels, 2026-12-24 (`data/money/industry/ninety_2026-12-24/` and `again_2026-12-24/`): each run's searches are in its `searches.jsonl`. Every page opened, new sites
  included, is in `pages/index.csv` with its address, date and status, under the same rules; sites whose robots.txt refused us were not read.
