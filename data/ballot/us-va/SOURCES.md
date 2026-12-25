# Sources: Virginia ballot questions

All retrieved 2026-12-23, without an account, one request a second to any one site.

| What | Where |
|---|---|
| Ballot words and explanations, 2014 to 2026 | https://www.elections.virginia.gov (page per year, in `questions.csv`) |
| 2012 ballot words | https://amendments.rmc.edu/amend46/ and /amend47/; 2012 Acts, chapters 684 and 533, https://law.lis.virginia.gov/uncodifiedacts/2012/ |
| Resolution numbers | Virginia Amendments Project (above); 2012, 2015 and 2016 Acts; LIS bill files for 2023 to 2026 (`data/samples/14_lis_sessions`); https://www.vpm.org/generalassembly/2025-10-31/ga-hj6007-gerrymandering-senate-favola-stanley-vanvalkenburg-obenshain for HJ6007 |
| Results, 2012, 2016, 2018, 2020 | archived state results pages at https://web.archive.org (address per question in `questions.csv`) |
| Results, 2014 | https://en.wikipedia.org/wiki/2014_Virginia_ballot_measures |
| Results, 2024 and 2026 | https://enr.elections.virginia.gov/results/public/virginia/elections/ |
| Court ruling, May 2026 | https://www.whro.org/virginia-government/2026-05-08/supreme-court-of-virginia-strikes-down-redistricting-amendment-keeps-current-maps-in-place |
| Local questions since 2023, words and results (retrieved 2026-12-24) | https://enr.elections.virginia.gov/results/public/api/elections/<county or city>/<election id>/data, read by `governments/us-va/fetch/local_questions_fetch.py`; the page a reader sees is the `url` column of `local.csv` |
| Committees and money | state money files, `data/samples/01_contributions` |
| Registrations | https://cf.elections.virginia.gov/Printable/StatementOfOrganization/ (address per committee in `method/registrations.csv`). The PDFs hold addresses and phone numbers and are not kept here. |
| Older committees' sides | news and group pages, address per committee in `committees.csv` |

Searches: Hound first; most of its engines were blocked, so the built-in web search did much of the work.

Not used: historical.elections.virginia.gov (refuses AI crawlers) and vpap.org (its pages refused us). Search results showed text from both; no figure was taken from it.

## Terms of the statewide officers

A page for each holder in `governments/us-va/terms.csv`; all agree with its dates.

| Holder | Page |
|---|---|
| Glenn Youngkin, start and end | https://www.nga.org/governor/glenn-youngkin/ |
| Winsome Earle-Sears, start and end | https://en.wikipedia.org/wiki/Winsome_Earle-Sears (start also: https://www.wusf.org/2022-01-15/republican-glenn-youngkin-is-sworn-in-as-the-governor-of-virginia) |
| Jason Miyares, start and end | https://en.wikipedia.org/wiki/Jason_Miyares (start also: the WUSF page) |
| Abigail Spanberger, start | https://www.governor.virginia.gov/newsroom/news-releases/2026/january-releases/name-1111196-en.html |
| Ghazala Hashmi, start | https://www.ltgov.virginia.gov/ |
| Jay C. Jones, start | https://www.oag.state.va.us/our-office/about-the-attorney-general |
