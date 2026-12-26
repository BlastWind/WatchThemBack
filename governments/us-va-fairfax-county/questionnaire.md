# Fairfax County, Virginia: does this government have the records we need?

Answers to `playbook/QUESTIONNAIRE.md`. Every item was checked on 2026-12-25 unless it says otherwise. The traps and the tests are in `record.md`.

## The government

| Field | Answer |
| --- | --- |
| Name and Open Civic Data id | Fairfax County, `ocd-division/country:us/state:va/county:fairfax`. Not the City of Fairfax, `.../place:fairfax`. Our short form is the same for both (see `record.md`) |
| Parent government | Virginia, `us-va` |
| Voting bodies, and number of seats in each | [Board of Supervisors](https://www.fairfaxcounty.gov/boardofsupervisors/members-and-districts): 10, nine from districts and a chairman elected by the whole county. [School Board](https://www.fairfaxcounty.gov/elections/results): 12, nine from districts and three at large (November 2023 ballot). A separate body also elected by the county's voters: the [Northern Virginia Soil and Water Conservation District](https://www.fairfaxcounty.gov/soil-water-conservation/), five directors, [three of them elected](https://law.lis.virginia.gov/vacode/10.1-515/) (added by the user, 2026-12-25) |
| Session or years covered | Board meetings and money of January 2020 to December 2026 (agreed by the user, 2026-12-25) |

## Step 1: What does this government have?

| If this government has… | Yes or no, and which |
| --- | --- |
| More than one voting body | Yes: the Board and the School Board, and the soil and water directors, who are a separate body |
| More than one kind of bill | Yes: ordinances, resolutions, zoning cases, plan amendments, budgets, contracts and other actions, all decided by motion |
| Parties | Yes for supervisors, chairman and the three constitutional officers, though no party is printed on the ballot ([§ 24.2-613](https://law.lis.virginia.gov/vacode/24.2-613/)). School Board and soil and water directors: none on the ballot either; we show none |
| Committees | Yes: [15](https://www.fairfaxcounty.gov/boardofsupervisors/committees), 13 of them the whole Board |
| An executive who signs or vetoes | No. The [chairman has one vote and no veto](https://www.fairfaxcounty.gov/boardofsupervisors/about-board-meetings); the county executive is [appointed](https://law.lis.virginia.gov/vacode/15.2-804/) |
| Elected offices that do more than vote | Yes: Commonwealth's Attorney, Sheriff, Clerk of the Circuit Court. No elected treasurer or commissioner of the revenue: the director of finance has [both](https://law.lis.virginia.gov/vacode/15.2-829/) [duties](https://law.lis.virginia.gov/vacode/15.2-828/) |
| Ballot questions | Yes: county [bond questions](https://www.fairfaxcounty.gov/bond/), two in November 2026 |
| Campaign filings held by another government | Yes: the Virginia Department of Elections |
| Registered lobbyists | Not found by us for the county |
| Budget requests made by members | Yes, but found only for one member (N4) |

## Step 2: Which data can we get?

### Years

| ID | Status | Answer |
| --- | --- | --- |
| Y1 | Published | Measures and votes: 1990 to 8 December 2026 ([index](https://www.fairfaxcounty.gov/boardofsupervisors/board-meeting-summaries)). Results: [1990 to November 2026](https://www.fairfaxcounty.gov/elections/results). Gifts and payments: [1999 to December 2026](https://apps.elections.virginia.gov/SBE_CSV/CF/), in today's layout since March 2012 |
| Y2 | Published | Supervisors, chairman, Sheriff, Commonwealth's Attorney: [four years](https://law.lis.virginia.gov/vacode/24.2-217/), elected November 2023, terms [end 31 December 2027](https://www.fairfaxcounty.gov/boardofsupervisors/members-and-districts). Clerk: eight years, elected November 2023. Braddock supervisor: [special election, 9 December 2025](https://www.fairfaxcounty.gov/elections/results) |
| Y3 | Published as data | Each gift has its own date (`TransactionDate`) |
| Y4 | Published | [Twice a year](https://law.lis.virginia.gov/vacode/24.2-947.6/) without an election for the office, more often with one. July to December 2026 is due 15 January 2027 |
| Y5 | Partial | The layout of the filings changed in March 2012. Lee district became Franconia. Districts are redrawn after each census ([§ 15.2-856](https://law.lis.virginia.gov/vacode/15.2-856/)); we did not find the day the last lines took effect |
| Y6 | Proposal | **Votes January 2020 to December 2026; money January 2020 to December 2026.** Everyone now on the Board was elected in November 2023 or December 2025, so their winning campaigns began after November 2019. Nobody's winning campaign would be missing, except money raised before 2020 and carried over |

### People

| ID | Status | Answer |
| --- | --- | --- |
| P1 | Published, needs scraping | [Members and districts](https://www.fairfaxcounty.gov/boardofsupervisors/members-and-districts); [Sheriff](https://www.fairfaxcounty.gov/sheriff/), [Commonwealth's Attorney](https://www.fairfaxcounty.gov/commonwealthattorney/), [Clerk](https://www.fairfaxcounty.gov/circuit/). The county has no single list |
| P2 | Published, needs scraping | [PDFs, 1990 to 2026](https://www.fairfaxcounty.gov/elections/results). Six opened: 2003, 2019, June and November 2023, December 2025, November 2026. The state's data service has the three shared offices from 2023 |
| P3 | Published as data | The `Party` column of the [filings](https://apps.elections.virginia.gov/SBE_CSV/CF/), and which party's primary they ran in. Checked for 2023 |
| P5 | Published | A photo page for each member is linked from the members page; not collected |
| P6 | Partial | The state gives each committee a code, not each person |
| P7 | Partial | Members' pages give the year they joined; the exact day is not given |
| P8 | Settled | Who elects the soil and water directors: the district's [boundaries are those of the county](https://www.fairfaxcounty.gov/soil-water-conservation/about-soil-water-conservation-district), and the law gives [three elected directors](https://law.lis.virginia.gov/vacode/10.1-515/) to a district of one county. [Four years](https://law.lis.virginia.gov/vacode/10.1-530/), last elected November 2023. We did not open a City of Fairfax ballot |

### Bills and votes

| ID | Status | Answer |
| --- | --- | --- |
| B1 | Published, needs scraping | Numbered items in each [summary](https://www.fairfaxcounty.gov/boardofsupervisors/board-meeting-summaries), 5 to 92 in a meeting. Most have no number of their own beyond that meeting |
| B2 | Published, needs scraping | Each motion says carried, failed or deferred |
| B3 | Partial | The summary names who moved and seconded. Staff bring most items and applicants bring zoning cases, so the mover is not always the author |
| B4 | Published, needs scraping | Printed for every vote except unanimous ones |
| B5 | Published, needs scraping | By name, for all ten meetings opened, 2000 to 2026: who was present, and every nay, abstention, recusal and absence |
| B6 | Published, needs scraping | The board package has the text of each item ([example](https://www.fairfaxcounty.gov/boardofsupervisors/dec-08-2026-meeting)); the summary says what the motion did. The package was not opened |
| B7 | Partial | The summary names the chapter and section of the County Code it amends. The Code itself refuses programs (403) |
| B8 | Partial | A hearing's authorization and its decision are separate items in separate meetings; nothing links them |
| B9 | Does not apply | No veto, no signature |
| B10 | Partial | Soil and water directors' votes. [Minutes](https://www.fairfaxcounty.gov/soil-water-conservation/board-minutes) of November 2024 to November 2026 are listed. Four read (November 2024, June and December 2025, June 2026): motions "passed by voice vote", with the mover, the seconder and who was there, no count and no names. About 10 motions a meeting |

### Offices that do more than vote

| ID | Status | Answer |
| --- | --- | --- |
| R1 | Published | [Commonwealth's Attorney](https://law.lis.virginia.gov/vacode/15.2-1627/), [Sheriff](https://law.lis.virginia.gov/vacode/15.2-1609/), [Clerk](https://law.lis.virginia.gov/vacode/24.2-217/) |
| R2 | Not found by us | The [Commonwealth's Attorney](https://www.fairfaxcounty.gov/commonwealthattorney/) has a dashboard of case totals and press releases, not opened. We did not look for a list for the other two |
| R3 | Not found by us | As R2 |
| R4 | Not found by us | Not looked for |

### Committees

| ID | Status | Answer |
| --- | --- | --- |
| C1 | Partial | [Today's members](https://www.fairfaxcounty.gov/boardofsupervisors/committees). No dates and no past lists found |
| C2 | Not found by us | Items are not referred to committees in the summaries we opened |
| C3 | Partial | [Audit Committee, 12 May 2026](https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/Assets/Documents/PDF/AC-Meeting-Minutes-May-2026-Final.pdf): "passed on a 4-2 vote, with Supervisors Bierman and Jimenez voting against"; the ayes follow from the attendance list. Other summaries opened (Audit February 2026, Land Use July 2026, Legislative) name no one: "with the support of the Committee". Summaries found for 2014 on, none earlier; not every meeting has one |
| C4 | Does not apply | No subcommittees found |

### Ballot questions

| ID | Status | Answer |
| --- | --- | --- |
| Q1 | Published, needs scraping | [Bond questions](https://www.fairfaxcounty.gov/bond/), with explanations |
| Q2 | Published, needs scraping | In the results PDFs (November 2026 opened: parks bonds, 335,560 yes and 143,096 no) |
| Q3 | Not found by us | The state's files of 2020 to 2026 have no referendum committee with a Fairfax bond question in its name |

### Money

| ID | Status | Answer |
| --- | --- | --- |
| M1 | Published as data | `Report.csv`: committee code and name, candidate, office and district in free words |
| M2 | Published as data | `ScheduleA.csv`: name, employer, occupation, date, amount |
| M3 | Published as data | The same files hold PACs and parties |
| M4 | Published as data | `CommitteeType` in `Report.csv`; no separate register opened |
| M5 | Published as data | `ScheduleD.csv`: payee, date, amount, what for |
| M6 | Published as data | `ReportUID`, `AmendmentCount` |
| M7 | Partial | Employer and occupation; no donor id |
| M8 | Published as data | [Itemised above $100 in total](https://law.lis.virginia.gov/vacode/24.2-947.4/); smaller gifts are one total, in `ScheduleG.csv` |
| M9 | Published as data | In kind: `ScheduleB.csv`. Loans: totals in G and H; the loan file itself was not opened |

### Around the record

| ID | Status | Answer |
| --- | --- | --- |
| N1 | Partial | Seven outlets let us read and search them: [Annandale Today](https://annandaletoday.com/robots.txt), [Cardinal News](https://cardinalnews.org/robots.txt), [Connection Newspapers](https://www.connectionnewspapers.com/robots.txt), [Falls Church News-Press](https://www.fcnp.com/robots.txt), [Potomac Local News](https://www.potomaclocal.com/robots.txt), [The Zebra](https://thezebra.org/robots.txt) and [Washingtonian](https://washingtonian.com/robots.txt). [FFXnow](https://www.ffxnow.com/robots.txt), [Fairfax Times](https://www.fairfaxtimes.com/robots.txt), [WTOP](https://wtop.com/robots.txt) and others refuse AI agents by name (`data/news/us-va-fairfax-county/SOURCES.md`) |
| N2 | Not tested | Groups' own sites, looked up when donors are labelled |
| N3 | Not found by us | One search, no county lobbyist register |
| N4 | Partial | One member's [consideration items for 2023](https://www.fairfaxcounty.gov/springfield/sites/springfield/files/assets/documents/pdf/allconsiderationitemsandalternative%20budget.pdf), seen in a search and not opened. No list for all members found |
| N5 | Published | `record.md`, "Sources" |

## Step 3: Which views can we show?

| View | Result here |
| --- | --- |
| Who is in office | Full |
| Who ran and lost; elections on a profile | Full |
| Votes cast, day by day | Full for the Board. No for the School Board |
| How often they broke with their party | Partly: one Republican sits with nine Democrats, so his party never has a side to break with |
| Which way they lean, by topic | Full; most votes are unanimous, so it will separate few members |
| Bills they introduced | Partly: who moved the motion |
| Money raised, largest donors, spending, by quarter | Full |
| What they did in office | No: powers only |
| News about them | Partly: seven outlets |
| List of bills with outcome; final vote by member; what the bill does | Full |
| Bill timeline | Partly: the meeting it was decided in |
| Committee vote, member by member | Partly: the few votes the minutes count |
| Which law it changes | Partly: the section's number, no text |
| What the executive did | Does not apply |
| Topic pages | Full |
| Wall of politicians; donor bubbles; donor profiles; sorted by industry; money in one year | Full |
| How the politicians a donor funded voted | Full for supervisors |
| Money for and against a ballot question | Partly: the question and result |
| Donors to each committee's members | Partly: nearly every committee is the whole Board |
| Page for each ballot question | Full |
| Who lobbied on a bill | No |
| What each member asked for in the budget | No |

## Step 4: What have we built?

Stages 3 to 10, 2026-12-25.

| Loaded | Years | Count | Checked against |
| --- | --- | --- | --- |
| News | 2020 to December 2026 | 745 items shown. Off the site: 52 that may accuse somebody and 78 the raters split on, 1 of them marked as possibly accusing | Two raters; 36 splits shown as "names them" by the user's rule (2026-12-26); read through once for namesakes and accusations |
| Pictures | December 2026 | 14 of 87 people, 21 donors | Each looked at once |
| Board meetings | 14 January 2020 to 8 December 2026 | 154 | The index and the 2026 schedule page. The 2020 and 2021 schedule pages are gone, so for those years the index is the only list |
| Votes by name | the same | 3,224 votes, on 3,844 measures; 566 honors | The printed count of each vote. 13 of 4,220 disagree and are left out |
| Issues, our own work | the same | 1,825 measures on an issue, 1,759 routine, 260 on neither | Two raters, or two of three; the agent decided 107 by rule or from the text. Nobody has checked them: `data/axes/us-va-fairfax-county/METHOD.md` |
| Elections | November 2019 to March 2026 | 24 seats, 111 people | The results PDFs, and the state's file for the three shared offices in 2023 |
| Gifts | January 2020 to December 2026 | 16,832, $7,100,580, to 114 committees of 102 people | The total each report states: 1,191 reports, no difference |
| Payments | the same | 15,702, $8,413,089 | The same 1,191 reports, no difference |
| Donors' industries, our own work | the same | 82.3% of the dollars from organisations and committees | Two raters and an opened page, or a rule: `data/money/us-va-fairfax-county/METHOD.md` |
| What spending was for, our own work | the same | 92.9% of the dollars | Two raters; 95 of 100 known answers right |

Not loaded: School Board votes, soil and water directors' votes, committees, ballot questions, the text in the board packages, budget requests, the June 2019 primary.

## Conclusion: what is missing

| Missing dataset | Status | Office that holds it | What a voter cannot find out | Views lost or cut down | The one change that would fix it |
| --- | --- | --- | --- | --- | --- |
| School Board votes (B1 to B6) | Recorded, not reachable | Fairfax County Public Schools, on BoardDocs | How any School Board member votes | Every vote view for 12 members | Let programs read BoardDocs, or publish the minutes as files |
| Soil and water directors' votes (B10) | Partial | Northern Virginia Soil and Water Conservation District | How a director voted | Votes for 3 people | We load the minutes; a count or names for each vote |
| What the Commonwealth's Attorney, Sheriff and Clerk did (R2, R3) | Not found by us | Each office | What these three did with their powers | In office | We look further; then a dated list from each office |
| Committee votes (C3) | Partial | The Board's committees | Who backed what before it reached the Board | Committee vote | Minutes with votes by name for every committee |
| Lobbying (N3) | Not found by us | None known | Who pressed the Board on a zoning case or ordinance | Who lobbied | A county register |
| Who brought each measure (B3) | Partial | Clerk to the Board | Whether a supervisor, staff or an applicant started it | Bills they introduced | Name the source on each item |
| One id for a donor or a person (M7, P6) | Partial | Virginia Department of Elections | Whether two spellings are one donor | Donor pages, joined by us | An id in the filings |
| The County Code (B7) | Recorded, not reachable | Municode, for the county | What the law says now | Laws | Publish the Code as a file |
| A measure's steps (B8) | Partial | Clerk to the Board | When it was first raised, and each delay | Timeline | One number for a measure across meetings |
| Past committee members (C1) | Partial | Clerk to the Board | Who sat on a committee in an earlier year | Committees | Dated lists |
| Money on bond questions (Q3) | Not found by us | Virginia Department of Elections | Who paid for either side | Ballot question money | We search the referendum committees |
| Budget requests by member (N4) | Partial | Each supervisor | What each asked for | Budget requests | One list for the whole Board |
| Local news (N1) | Partial | The outlets | Most coverage of the county | News | Outlets' own choice |
| Dates of taking office (P7) | Partial | Clerk to the Board | The exact day a member began | Elections | Give the date on the members page |

Votes and results are published only as PDFs (B1, B2, B4 to B6, P1, P2, Q1, Q2). We can read them, so no view is lost, but it takes one request for each meeting and each election.

1. **What matters most:** how the School Board votes, on a budget of about $4 billion (the figure is from a search preview of the schools' handbook and has not been opened).
2. **Whose gaps:** the School Board's votes, the County Code, the missing ids and the missing authorship are the government's. The three officers' work, the soil and water directors' votes, lobbying, bond money and budget requests are ours until we look further.
3. **Another body:** the state publishes all the campaign money. Nobody else was found that publishes School Board votes.
4. **What more work could close:** the other committees' pages, about 640 links in the meetings archive.

## Verdict

**Verdict for this government:** votes and money, with gaps.

**Views we can still show in full:** office holders, elections, supervisors' votes, measures and topics, all money views, ballot questions.

**Views we can show in part, and what is cut:** broke with party, introduced by, timeline, laws, committees and their votes, news, ballot money.

**Views we cannot show, and which data is missing:** School Board votes (B5), work in office (R2), lobbying (N3), budget requests (N4).

## Checks before it counts as done

- Every status has a link and the date above. Exceptions, said in the row: P5, B6's package, R2 to R4, N2, N4.
- Every "published as data" was sampled, and `SOURCES.md` in `data/samples/30_*` to `33_*` lists the files. Columns of `Report.csv`: ReportId, CommitteeCode, CommitteeName, CommitteeType, CandidateName, Party, FilingDate, StartDate, EndDate, FilingType, IsAmendment, AmendmentCount, ElectionCycle, OfficeSought, District, SubmittedDate, ReportUID and 22 more. `ScheduleA.csv`: ReportId, names, NameOfEmployer, OccupationOrTypeOfBusiness, address, IsIndividual, TransactionDate, Amount, TotalToDate, ReportUID. `ScheduleD.csv`: the same names and address, TransactionDate, Amount, ItemOrService.
- **Second agent's blind answers, 2026-12-25.** P1, B5 and M1 agree. Two differences, settled by the source:
  - C3: the first agent had "not found by us"; the second found a committee vote by name. Opened again: the second is right.
  - M2: the second agent stopped at robots.txt and saw no gift row. The user's rule of 2026-12-20 (`plan.md`) allows an agency's public download files, and the first agent tested them.
- Nothing is marked "not recorded".
- The conclusion lists every gap.
