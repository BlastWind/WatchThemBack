# Maryland: what the public record holds

Checked 2026-12-25 and 12-26. The answers, item by item, are in `questionnaire.md`; samples and addresses in `data/samples/20_md_mga/` to `23_md_offices/`.

## Sources

| Source | What it gives | How | Terms |
| --- | --- | --- | --- |
| [General Assembly open data](https://mgaleg.maryland.gov/mgawebsite/Legislation/OpenData) | Every bill of a session: number, title, sponsors, synopsis, committees, dates, status, statutes changed. JSON and CSV | One file a session, listed from 2017, present from 2013 | No robots.txt; no terms found |
| General Assembly bill pages | Full history, and links to each floor and committee vote sheet | One page a bill, 2013 on; older pages in another layout, from 1996 | same |
| General Assembly vote sheets | Names behind each floor vote (from 1996) and committee vote (from 2010) | PDF from 2018 or 2019, HTML before for the floor; PDF for committees | same |
| [MD CRIS](https://campaignfinance.maryland.gov/) | Contributions, payments, committees, reports, from 14 November 2018 | Yearly bulk CSV for filing years 2021 to 2026; CSV export up to 50,000 rows a search; API of 100 rows a page | No robots.txt; no terms found. Rows hold home addresses: private |
| [State Board of Elections](https://elections.maryland.gov/elections/archive/index.html) | Results, candidates, ballot questions | CSV with a winner mark (2026 checked); pages for older years, listed from 1986 | robots.txt closes `/elections/results_data/` only for our purposes |
| [Ballot questions](https://elections.maryland.gov/elections/2026/ballot_questions.html) and their result files | 13 statewide questions of 2018 to 2026 and 262 of counties and Baltimore City, with words and counts | Pages, PDFs and CSV; the letters of 2022 and 2024 are scans, their words typed by hand | same as above |
| Registration forms of ballot issue committees, in MD CRIS | Which question a committee was formed for, and its side | One PDF a committee | same as MD CRIS |
| Nine news sites (`names.json`, "outlets") | Articles since 2023 that name a politician or a large donor | WordPress search; `data/news/us-md/SOURCES.md` | Each one's robots.txt lets us read it |
| [Governor's official actions](https://governor.maryland.gov/official-actions) | 121 executive orders, 26 veto and signature letters | Pages linking PDFs; this Governor only | Allowed |
| [State Ethics Commission](https://lobby-ethics.maryland.gov/public_access) | Lobbyists, employers, spending, subject matters | CSV export; reports are kept four years | No limits stated |
| [Maryland Manual](https://msa.maryland.gov/msa/mdmanual/43const/html/02art2.html) | The law behind each office (articles II to VI opened); every judge who sits, with a page each; first days of the statewide officers | Pages | none found |

## Refused, or could not be read

- campaignfinancemd.us, the finance site before December 2025, answers 403.
- legiscan.com answers a program with a Cloudflare challenge: not used, and not needed.
- www.mdcourts.gov, the Judiciary's site, answers a program with a CAPTCHA: nothing on what judges decided, and no list of judges from there.
- News sites whose robots.txt names Claude or Anthropic crawlers: Maryland Matters, Baltimore Sun, Capital Gazette, WYPR, WBAL-TV, WTOP, WMDT, Fox Baltimore, The Daily Record, Washington Post, AFRO, Baltimore Times, Bay Journal, The BayNet, Conduit Street, Frederick News-Post, Greater Greater Washington, Jmore, MoCo Show, Ocean City Today, The Sentinel, Streetcar Suburbs. These are gaps.
- News sites that answered 403: cnsmaryland.org, Talbot Spy, Chestertown Spy, Herald-Mail, Delmarva Now, Coastal TV. Baltimore Brew answered 502. Eye on Annapolis (100 seconds a page) and WBAL radio (300) ask for a pace too slow to search.
- Let us read, but have no search a program can use: The Baltimore Banner, WMAR, Star Democrat, Cecil Daily, SoMdNews, Carroll County Times.

## Traps for the loaders

People and terms
- **A new legislature is about to sit.** All seats and statewide offices were elected on 3 November 2026. Members' terms begin on the second Wednesday of January (13 January 2027), the Governor's on the third (20 January). Until then the site's member list is the old one, and the winners who hold no seat yet are shown as elected, with that day (`terms_start` in `names.json`).
- The member list ignores `?ys=`: it always shows today's members. A member's page and a committee's page do follow the session.
- Vote sheets print last names only, with an initial for namesakes ("Jones, A.", "Washington, M."), and "Speaker" or "Mr. President" for whoever presides. The Speaker changed in December 2025. The member's own page has a slug (`jones`, `barnes`, `moon01`), which is the source's id; sponsors link to it.
- **Whoever moved from the House to the Senate has two short names** (`love01`, `love02`), so two member records: eight people since 2023, joined in the ledger on 2026-12-25 (`data/people/us-md/`). The House printed Carl Jackson's name once more, as absent, after the Senate had it.
- **Eric Luedtke won District 14 again in November 2022 and never sat in the years loaded**: in the House from 12 January 2011 to 11 January 2023, then the Governor's Chief Legislative Officer from 18 January ([Maryland Manual](https://msa.maryland.gov/msa/mdmanual/08conoff/gov/staff/former/html/msa15447.html)). Shown as "won, then left office".
- Four sitting judges were delegates (Finifter, Dumais, Vitale, Malone), all before the votes loaded: none has a second record here.
- Nine members left in January 2023, before or just after the session began. Their pages for it state no district and no party; both come from the 2022 result.
- District numbers and shapes changed for the 2022 election. A House district is whole (3 seats) or split into A, B, C (1 or 2 seats): `seats` is 3.

Bills and votes
- Bill addresses need four digits (`hb0003`): `hb3` or `hb1` gives a page that says the bill does not exist, with status 200.
- About 62% of bills are cross-filed: the same bill in both houses. Each has its own votes, so both stay; raters should not judge the pair twice.
- **The open data's status is only the last line.** A veto that was overridden no longer says who vetoed or when, and a vetoed bill whose veto was postponed says neither. Vetoes must come from the history on the bill page.
- Special session of December 2025: its open data file is empty, but its override votes exist, linked from the 2025 bills (`/2025S1/votes/House/0030.pdf`). The August 2026 session's floor votes are numbered on from the regular session, under `/2026RS/votes/`, while its committee votes are under `/2026S1/`.
- Committee vote sheets of 2010 to 2020, and some of 2022, are scans with no text (sampled). All 12 sampled of 2023 to 2026 have text.
- Senate District 17 is vacant (25 December 2026).
- Senate vote numbers have gaps (1,377 is missing, 1,412 is there). Take addresses from bill pages; never count upward until a 404.
- The Senate's legislative date can be weeks behind the calendar date (10 April 2026 is legislative day 24 March). Use the calendar date.
- `Not Voting`, `Excused from Voting` and `Excused (Absent)` are three lists; all are `X` in our tables.
- The committee chair "generally does not vote". A blank for the chair is not an absence.
- A third-reading sheet marked `(Amend)`, or a second vote on the same bill, can be concurrence in the other house's changes. Quorum calls are numbered as votes too.
- A constitutional amendment is not finished when the Governor's chapter is given: voters decide.

- A sheet marked `- COPY -` or `Indicates Vote Change` is laid out a line lower than the others.
- Someone who left during a session has a page for it with no district and no party. A last name alone on a later sheet is then the other person of that name (Lewis, 2026).
- When another member presides, the sheet prints "Speaker" and the Speaker's own name beside it. The one not named is the one who presided (House votes 1483 and 1484 of 2026).

Judges
- Circuit judges run against each other in a county. Judges of the two higher courts have no opponent: voters say yes or no. We write "won the retention vote" with both counts.
- Nobody publishes who sits as a file. The Maryland Manual has a list for each court; six people still on the Circuit Court lists had moved, by their own pages, and are left out.
- A judge may stand in both parties' primaries. The files print the primary, not the judge's party: no party is kept.
- Names differ between the ballot and the Manual (a judge who married, a nickname). A judge is matched to an election only within one court and county, and after they took the seat.
- An appointed judge who has not faced voters yet has `took office`.
- A judge's term runs from the election (Article IV, section 3), and no list gives a first day for a new one. Winners of 2026 who are not in the Manual yet are shown as elected, "not on the official list yet".

Money
- **A returned contribution is a positive amount** with `isReturn` true (API), `Return State` Yes and `Monetary (Return)` (CSV export). Turn it negative.
- Regular money received = `Monetary` + `Transfer` - returns. In-kind and loans are apart. `Transfer` is money from another committee and is a gift.
- An amended report is one report with several versions. Contributions carry the version that added or changed them, so one report's rows span versions 1 and 2; keeping only the highest version would lose most of them. In the sample the API returned each row once.
- The yearly bulk file has no transaction id and no version. The CSV export of a search has the id. Use the export.
- A filing year is not a calendar year: the 2026 file holds gifts of 2022. Some dates are plainly wrong (a payment dated 1900).
- `committeeType` filters the API; `committeeTypeCode` is ignored without an error. A page of more than 100 rows is refused.
- **The committee list's total covers one cycle, 2023 to 2026, with in-kind, interest, rebates and other income in it.** Compare with that, not with gifts alone.
- **The export and the search have no donor name on about 5,300 lines to candidates**, nearly all of 2018 to 2020, mostly transfers between committees and goods in kind. The payer's own report often has the payment.
- A search that ends on a day leaves out rows of that day that carry a time of day (44 of 844,175).
- An export holds NUL bytes now and then: take them out before reading it as CSV.
- A slate has no type of its own in our tables: it is loaded as a PAC.
- 3.18 million of 4.21 million contributions are to PACs, mostly small payroll gifts. Do not load them all by name.
- 7,412 committees include county and city offices; keep the four state offices and those that gave to or were paid by them. A slate gathers several candidates' money, and moves it between them.
- The committee file holds candidates' birth dates, home addresses and emails.
- The API records a contributor's type (person, business, PAC, federal committee, labor union, candidate committee), but no employer or occupation.

Elections
- The result files carry two names for the Governor's ticket: "Wes Moore and Aruna Miller" is two people.
- Older district columns (31A, 33) appear in the 2026 file with zero votes.
- Files of 2018 and earlier are named differently from those of 2022 and 2026. Only their judges are loaded.
- Eight people won a primary in 2022 or 2026 and are not among November's candidates: shown as `not on a ballot found by us`, since "won the primary" reads as a seat won.
- A ballot name can change between primary and general ("Joseline Pena-Melnyk", "Joseline A. Peña-Melnyk"): joined only within one office and district.

Ballot questions
- A committee's question and side are on its registration form, not in the committee list. Of the State's 89 ballot issue committees only the 7 with money to or from the campaigns here are loaded, and 5 of those name a question we hold. **So the money beside a question is not all of it**: at least two more committees opposed question 1 of 2024 (Freedom From Violence Maryland, Reproductive Trojan Horse).
- Only a question's own committee is matched. AFSCME's form (2008) is not online; ReCharge At-Large was formed for a question of 2016, before the years loaded.

Names of donors
- The State prints a committee's name with the last word first ("Bankers PAC, Maryland", "Doe, Jane Friends of"), and campaigns write it the other way. The same words in another order are one donor (the user, 2026-12-26), unless one paid the other or both are registered, checked through every spelling in the group. That keeps some that look the same apart, such as the Maryland Hospital Association and the Maryland Association for Justice, whose registered PACs report paying them.
- Money of $874,649 from the "Comptroller of Maryland" is the State's public campaign financing, to one campaign for Governor in 2022. It has its own kind, "Public campaign funds" (the user, 2026-12-26).

## Labels we added (2026-12-25)

53.7% of the dollars politicians got from organisations and committees has an industry, short of our goal of 90% (`data/money/us-md/METHOD.md`, "Judged"); labelling stopped there (the user, 2026-12-26). Trap: the State's register often writes a group's name with the place last ("Bankers PAC, Maryland") or cuts it short, so a search for the name as filed finds the right page and does not recognise it. Research on the 40 largest donors: `data/evidence/us-md/METHOD.md`.
