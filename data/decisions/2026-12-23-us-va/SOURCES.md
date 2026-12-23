# Sources for the decisions Claude made at the user's request, 2026-12-23

- People: the web pages in `decided_by_claude.csv` (rows `person_`), each opened on 2026-12-23 without an account. State campaign filings: cfreports.elections.virginia.gov. State election history: historical.elections.virginia.gov.
- Topics: the state's own bill summaries (LIS `Summaries.csv`, as recorded for the bill pages) and the two raters' reasons (`data/axes/*/disagreements.csv`).
- Spending: who was paid for each description, from the campaign filings already loaded (table `payment`).
- Ballot committees: the registrations and pages already in `data/ballot/us-va/`. No new search was made for the four left unsettled.

## How the topic rulings were checked

24 of the disputed bills had since been placed by two later raters (`data/axes/broad_topics/final_placements.csv`), which was noticed after the first pass. Those raters and Claude differed on 12 placements among them, and on two bills Claude had taken off a topic. Each was read again on 2026-12-23. Claude gave way on six questions (HB876, SB563, HB2338, HB1966, HB2044, and SB1394 with HB2537), and kept its ruling where the state's summary supports it (HB1979, HB2284, HB1853, HB1583, HB1492, SB1028, HB1620, SB350). No person has checked these.
