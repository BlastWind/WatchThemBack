# Maryland (`us-md`): does this government have the records we need?

Every address was opened on **2026-12-25** unless a row says otherwise. Samples: `data/samples/20_md_mga` to `23_md_offices`. Traps: `record.md`.
Short names: **MGA** = [General Assembly site](https://mgaleg.maryland.gov/mgawebsite/Legislation/OpenData); **SBE** = [State Board of Elections](https://elections.maryland.gov/elections/archive/index.html); **CRIS** = [campaign finance system](https://campaignfinance.maryland.gov/).

## The government

| Field | Answer |
| --- | --- |
| Name and Open Civic Data id | Maryland, `ocd-division/country:us/state:md` |
| Parent government | United States |
| Voting bodies, and number of seats in each | Senate, 47; House of Delegates, 141 ([Article III, section 2](https://msa.maryland.gov/msa/mdmanual/43const/html/03art3.html)) |
| Session or years covered | Proposed: votes 2023 to 2026, money from 14 November 2018 (Y6). Money agreed by the user, 2026-12-25; votes left unanswered, so the stated default. Judges' elections from 2012, so that everyone who sits has the vote that put them there |

## Step 1: What does this government have?

| If this government has… | Yes or no, and which | Then also look for |
| --- | --- | --- |
| More than one voting body | Yes: Senate and House of Delegates | Every B and C item, once for each body |
| More than one kind of bill | Yes: bills (HB, SB), joint resolutions (HJ, SJ), simple resolutions (two `HS` in 2026), budget and bond bills | Every B item |
| Parties | Yes | P3 |
| Committees | Yes: standing committees in each house with subcommittees, joint and special committees; county delegations are listed beside them | C1 to C4 |
| An executive who signs or vetoes | Yes: the Governor, with a veto of single items in spending bills | B9 |
| Elected offices that do more than vote | Yes: Governor, Lieutenant Governor, Attorney General, Comptroller; and judges, of the Circuit Courts, the Appellate Court and the Supreme Court | R1 to R4 |
| Ballot questions that voters decide directly | Yes: constitutional amendments and referendums; three in 2026 | Q1 to Q3 |
| Campaign filings held by another government | No: the State holds its own, and those of counties | M items |
| Registered lobbyists | Yes | N3 |
| Budget requests made by members | Yes: legislative bond initiatives | N4 |

## Step 2: Which data can we get?

### Years

| ID | Data we want | Status | Source, years |
| --- | --- | --- | --- |
| Y1 | First and last year published | Published as data | Bills: open data 2013 to 2027 (listed from 2017), pages from 1996. Floor votes 1996 to 2026. Committee votes 2010 to 2026; not found for the years tried from 2000 to 2009. Results: archive listed 1986 to 2026. Money: 14 November 2018 to today |
| Y2 | Length of terms, and when today's holders were elected | Published, needs scraping | Four years for all six offices ([Articles II, III, V, VI](https://msa.maryland.gov/msa/mdmanual/43const/html/02art2.html)). Today's holders: November 2022, or appointed since. **All were elected again on 3 November 2026**; new members' terms begin 13 January 2027, the Governor's 20 January. Judges: 15 years for a Circuit Court, 10 for the two higher courts, to the age of 70; a vacancy is filled by appointment until the first general election a year or more later ([Article IV](https://msa.maryland.gov/msa/mdmanual/43const/html/04art4.html), sections 3, 5, 5A, 14) |
| Y3 | Whether each gift has its own date | Published as data | Yes, each contribution has its date (CRIS) |
| Y4 | When reports are due | Published, needs scraping | [Schedule](https://elections.maryland.gov/campaign_finance/reporting_schedule.html). The last report due covered 19 October to 10 November 2026. Money after 10 November is not due until 27 January 2027 |
| Y5 | What changed between those years | Published as data | New legislative districts from the 2022 election. New campaign finance system since December 2025. Vote sheets turned from HTML to PDF between 2017 and 2019. The House's committees were renamed since 2023 (Health; Government, Labor, and Elections) |
| Y6 | Years we propose | Published as data | See below |

**Y6, the proposal.** Money: everything the State publishes, 14 November 2018 to the last report. That is two whole election cycles: the campaigns that elected today's holders in 2022, and those that elected the next ones in 2026. Nobody's winning campaign would be missing. Votes: the term now ending, 2023 to 2026, with both special sessions (December 2025, August 2026). The sessions of 2019 to 2022 are published to the same standard and can follow as a second load; until then a page says that votes start in 2023 and money in 2018.

| Volume | Votes 2023 to 2026 | Money |
| --- | --- | --- |
| Records | 10,306 bills and resolutions (2,284; 2,728; 2,617; 2,671; 6), about 6,400 of them half of a cross-filed pair. About 12,000 floor votes (2,785 or more in 2023; 3,130 or more in 2026), about 9,700 committee votes | 4,213,571 contributions, of which 844,175 to candidate committees and 65,918 to publicly financed ones; 395,277 payments; 48,018 reports |
| Requests | About 32,000, or 9 hours at one a second | About 100 CSV exports of up to 50,000 rows each, and 481 pages of reports |

### People

| ID | Data we want | Status | Source, years |
| --- | --- | --- | --- |
| P1 | Every elected office, its area, who holds it now | Published, needs scraping | [House](https://mgaleg.maryland.gov/mgawebsite/Members/Index/house), [Senate](https://mgaleg.maryland.gov/mgawebsite/Members/Index/senate): name, district, counties, party. Statewide offices: Articles II, V, VI, and [the 2026 result](https://elections.maryland.gov/elections/2026/general_results/index.html) |
| P2 | Everyone who ran, their votes, who won | Published as data | [2026](https://elections.maryland.gov/elections/2026/election_data/index.html): sample file has office, district, candidate, party, winner, write-in, votes by district; its winners are 47 senators and 141 delegates, the right numbers. [2022](https://elections.maryland.gov/elections/archive/2022/election_data/index.html), [2018](https://elections.maryland.gov/elections/archive/2018/election_data/index.html) and older years back to [2000](https://elections.maryland.gov/elections/archive/2000/index.html) are listed. Opened and loaded: 2026, 2024 and 2022, and the statewide files of 2012 to 2020 for judges. Not opened: 2000 to 2010, and legislative results before 2022 |
| P3 | Party | Published as data | Member pages and result files |
| P5 | Official photo | Published, needs scraping | On each member's page, kept by session: loaded for all 208 who sat since 2023 |
| P6 | One id for a person across offices | Partial: published, needs scraping | MGA gives each member a short name that stays across sessions. No id ties it to the elections or money files |
| P7 | Dates each person took and left office | Published, needs scraping | "Tenure" on the member's page, with the day of an appointment. No list of departures found |

### Bills and votes

| ID | Data we want | Status | Source, years |
| --- | --- | --- | --- |
| B1 | List of bills | Published as data | [Open data](https://mgaleg.maryland.gov/2026rs/misc/billsmasterlist/legislation.json), 2013 on. Fields: number, chapter, cross-file, sponsors, synopsis, title, status, committees and dates in each house, reports, readings, emergency, constitutional amendment, subjects, statutes |
| B2 | Outcome, and where it stopped | Published as data | Same file: `Status`, `ChapterNumber`. A veto's story needs the bill page |
| B3 | Who introduced it | Published as data | Same file: primary sponsor and all sponsors, by last name |
| B4 | Final vote count | Published, needs scraping | Printed on each [vote sheet](https://mgaleg.maryland.gov/2026RS/votes/house/0076.pdf) and in the bill's history |
| B5 | How each member voted, by name | Published, needs scraping | One PDF for each floor vote, 1996 on. Tested: House vote 76 of 2026 prints 135 yeas and 6 absent, and names 135 and 6; Senate vote 1109 prints 38 yeas, 6 not voting, 3 absent, and names the same |
| B6 | Summary or full text | Published as data | Synopsis in the open data; full text as PDF on the bill page |
| B7 | Which section of law it changes | Published as data | `Statutes`: article and section, on 2,511 of 2,671 records of 2026 |
| B8 | Every step, with dates | Published, needs scraping | [Bill page](https://mgaleg.maryland.gov/mgawebsite/Legislation/Details/hb0003?ys=2026RS), 2013 on; older layout from 1996 |
| B9 | What the executive did | Published, needs scraping | Bill page: approved, enacted without signature, vetoed, overridden, with dates. [Letters](https://governor.maryland.gov/official-actions/vetoes-and-ews-letters) for this Governor |

### Offices that do more than vote

| ID | Office | Status | Source, years |
| --- | --- | --- | --- |
| R1 | Governor | Published, needs scraping | [Article II](https://msa.maryland.gov/msa/mdmanual/43const/html/02art2.html): signs and vetoes (17), pardons (20), reorganises (24) |
| R1 | Lieutenant Governor | Published, needs scraping | Article II, 1A: "only the duties delegated to him by the Governor". Does not preside over the Senate |
| R1 | Attorney General | Published, needs scraping | [Article V, 3](https://msa.maryland.gov/msa/mdmanual/43const/html/05art5.html): cases, written opinions |
| R1 | Comptroller | Published, needs scraping | [Article VI, 2](https://msa.maryland.gov/msa/mdmanual/43const/html/06art6.html): taxes, accounts, revenue |
| R1 | Judges of the Circuit Courts, the Appellate Court and the Supreme Court | Published, needs scraping | [Article IV](https://msa.maryland.gov/msa/mdmanual/43const/html/04art4.html); who sits: the Maryland Manual's [lists](https://msa.maryland.gov/msa/mdmanual/31cc/html/ccname.html), one page a judge |
| R2 | What judges decided | Not found by us | The [Judiciary's site](https://www.mdcourts.gov/) answers our program with a CAPTCHA. That is a refusal, so nothing was read there |
| R2 | Bills signed and vetoed | Published, needs scraping | Bill pages, as B9 |
| R2 | Executive orders | Published, needs scraping | [121 orders](https://governor.maryland.gov/official-actions/executive-orders), this Governor only |
| R2 | Pardons | Not found by us | One search, and the Governor's list of official actions, which has none |
| R2 | Attorney General's opinions | Not found by us | The [opinions page](https://oag.maryland.gov/resources-info/Pages/attorney-general%e2%80%99s-opinions.aspx) says they are there as PDF, but the page a program receives holds no list |
| R2 | Attorney General's cases | Not found by us | The news address we tried does not exist; no list of cases found |
| R2 | Comptroller's work | Not found by us | [Board of Public Works](https://bpw.maryland.gov/Pages/default.aspx), where the Comptroller is said to vote on contracts beside the Governor and Treasurer, posts agendas for 2026; we did not find its votes, or open the law behind it |
| R3 | Whether the lists are complete | Not found by us | Order numbers run in sequence, but EO 01.01.2026.24 is not on the first page of the list. Not settled |
| R4 | Names and relatives | Not found by us | Not looked for yet |

### Committees

| ID | Data we want | Status | Source, years |
| --- | --- | --- | --- |
| C1 | Committees and who sits on them | Published, needs scraping | Each [committee's page](https://mgaleg.maryland.gov/mgawebsite/Committees/Details?cmte=app&ys=2023RS), by session. No dates for seats. Subcommittee members: today's only, not on the 2023 page opened |
| C2 | Which bills went to each | Published as data | Open data, primary and secondary, for each house |
| C3 | Committee votes by name | Published, needs scraping | One [PDF for each bill and committee](https://mgaleg.maryland.gov/2026RS/votes_comm/hb0003_app.pdf), 2010 on. The sheets sampled of 2010, 2012, 2019 and 2020, and one of three of 2022, are scans with no text and need text recognition; both of 2021 and all 12 of 2023 to 2026 have text. Tested: Appropriations on HB 3 prints 21 yeas and 1 excused, and marks 21 and 1. Not every report was checked for a sheet |
| C4 | Subcommittee votes by name | Not found by us | Bill pages opened show full committees only. No official page says whether subcommittee votes are recorded |

### Ballot questions

| ID | Data we want | Status | Source, years |
| --- | --- | --- | --- |
| Q1 | Text and date | Published, needs scraping | [2026](https://elections.maryland.gov/elections/2026/ballot_questions.html); older years from the archive |
| Q2 | Result | Published as data | 2026 and 2022 have files of questions; [page for question 1](https://elections.maryland.gov/elections/2026/general_results/gen_qresults_2026_1.html) |
| Q3 | Money for and against | Published as data | CRIS lists 89 ballot issue committees of every level since 2018; the registration form of each (a PDF) has the question and the side. 7 have money to or from the campaigns here; 5 of those are matched, and 2 name questions of 2008 and 2016 |

### Money

| ID | Data we want | Status | Source, years |
| --- | --- | --- | --- |
| M1 | Each committee, and whose it is | Published as data | CRIS committee file: candidate, office sought, party. 7,412 committees; 1,089 name one of the state offices (758 House, 243 Senate, 73 Governor or Lieutenant, 8 Attorney General, 7 Comptroller) |
| M2 | Each gift to a candidate | Published as data | CRIS, 14 November 2018 on. Tested: one senator's report of 19 October to 10 November 2026 states $41,610.00 received; our sum is 47,960 + 2,000 in transfers - 8,350 returned = 41,610.00. In-kind matches too, 1,700.00 |
| M3 | Each gift to a PAC or party | Published as data | Same files: 3,176,577 to PACs |
| M4 | Registered PACs and parties | Published as data | 445 PACs, 67 super PACs, 94 from out of state, 62 party committees, 204 slates, 4 caucuses |
| M5 | Each payment | Published as data | CRIS: payee, amount, date, category and purpose from a list, description. 395,277 |
| M6 | Which report replaces which | Published as data | Report list: `Original` or `Amended`, with every version. In our sample the contributions are already the latest state |
| M7 | Who the donor is | Partial: published as data | Type of contributor, name and address. About 4,100 gifts to candidates, nearly all of 2018 to 2020, have no name at all. No employer or occupation in any file we opened, and no id that survives a change of spelling is promised |
| M8 | Smallest gift reported | Not found by us | Gifts of $10 are itemised, and some rows are lump sums with a number of givers. The rule was not looked up |
| M9 | Goods, services, loans | Published as data | In-kind contributions, loans and unpaid bills are marked |
| - | Money before 14 November 2018 | Not found by us | The new system has almost none (4 contributions in the years tried up to 2015, 1,661 in 2016 and 2017). An archive of the old one was searched for once |

### Around the record

| ID | Data we want | Status | Source, years |
| --- | --- | --- | --- |
| N1 | News that programs can read | Partial | Loaded: nine outlets that let us read them and have a search, articles since 2023. Refused by name (22) or with a 403 (6): The Baltimore Sun, Maryland Matters, WYPR, The Daily Record and others. Allowed but with no search a program can use: The Baltimore Banner, WMAR and four others. The full lists are in `record.md` |
| N2 | Pages that say who a group is | Not found by us | Groups' own sites, for the rater stage. No State register was tried |
| N3 | Lobbying filings with client and bill | Partial: published as data | [Ethics Commission](https://lobby-ethics.maryland.gov/public_access): lobbyist, client, spending, subject matter; CSV export. No bill number in the files opened. Years offered: 2022 to 2027 |
| N4 | Budget requests by member | Not found by us | Member pages have a list of bond initiatives, with sponsors and amounts; no list was opened |
| N5 | Terms and limits | Not found by us | robots.txt read for each source (`SOURCES.md`). No terms of reuse were found on any of them |

## Step 3: Which views can we show?

### Politicians

| View | Result here |
| --- | --- |
| Who is in office | Full |
| Who ran and lost | Full |
| Elections on a profile | Full |
| Votes cast, day by day | Full for floor and committee; no subcommittee votes |
| How often they broke with their party | Full |
| Which way they lean, by topic | Full |
| Bills they introduced | Full |
| Money raised, and largest donors | Full from November 2018 |
| How the campaign spent its money | Full from November 2018 |
| What they did in office | Partly: the Governor's bills and orders. Not pardons, nor the Attorney General, Comptroller, Lieutenant Governor or judges |
| News about them | Partly: nine outlets since 2023; most large ones refuse AI readers |
| Money raised in each quarter | Full from November 2018 |

### Bills and topics

| View | Result here |
| --- | --- |
| List of bills, with outcome | Full |
| Bill timeline | Full |
| Final vote, member by member | Full |
| Committee vote, member by member | Full for committees; subcommittees no |
| What the bill does | Full |
| Which law it changes | Full |
| What the executive did | Full |
| Topic page: its bills and two ends | Full |
| Topic page: where each member stands | Full |

### Money web

| View | Result here |
| --- | --- |
| Wall of politicians | Full |
| Donor bubbles, to politicians, to groups, received by groups | Full from November 2018 |
| Donors sorted by industry | Full, but harder: no employer or occupation |
| Donor profile: every payment | Full from November 2018 |
| Donor profile: who is behind it and what it wants | Partly: few news sources; lobbying shows subjects, not bills |
| Donor profile: who funds this group | Full from November 2018 |
| Donor profile: how the politicians it funded voted | Full |
| Money for and against a ballot question | Partly: 5 of the 7 committees loaded are matched; the other 82 of the State's 89 are not loaded |
| Money given in one year | Full |

### Others

| View | Result here |
| --- | --- |
| Donors to the members of each committee | Full |
| What a donor's politicians did, topic by topic | Full |
| Page for each ballot question | Full |
| Who lobbied on a bill | No: the filings opened name no bill |
| What each member asked for in the budget | Not known: bond initiatives not opened |

## Step 4: What have we built?

Loaded on 2026-12-25 and 12-26 (`governments/us-md/normalize/`); checked by `test_us_md.py`.

| Data | What is loaded | Against the source |
| --- | --- | --- |
| Bills and resolutions | 10,306 (2,284 in 2023, 2,728 in 2024, 2,617 in 2025, 2,671 in 2026, 6 in 2026S1) | Every number in the open data |
| Votes | 20,033 roll calls, 10,031 of them in committee; 1,159,188 votes by name | 6 differ from the count the sheet prints |
| Members | 208 who sat since 2023 | 47 senators and 141 delegates won in 2022 and in 2026 |
| Gifts to candidates | 558,430, $166,337,143 | Every row the State's search counts is held; 880 of 939 committees match the stated total of 2023 to 2026 to the dollar |
| Payments by candidates | 160,248, $158,034,207 | Every row the search counts is held; no total to compare with |
| Elections | 2022 and 2026, primaries and generals; judges since 2012 | Winners as above |
| Judges who sit | 161 Circuit, 15 Appellate, 7 Supreme | The Maryland Manual's lists |
| Ballot questions | 13 statewide (2018 to 2026, all approved) and 262 local | The totals of question 1 of 2024 and questions 1 and 3 of 2026 equal the State's own pages |

| View | Built? |
| --- | --- |
| Politicians: who is in office, who ran, votes, money by quarter, donors | Built |
| Bills: list, timeline, every vote by name | Built |
| Committees | Built |
| Money web, donor pages, who funds a group | Built; 53.7% of the dollars from groups has an industry, short of our goal of 90% (the user stopped there, 2026-12-26), and every purpose the raters agreed on a category |
| In office: the Governor's signatures and vetoes | Built. Orders, and the other offices' work: not built |
| Issues, topic pages, axes | Built; bills the raters could not place are listed apart |
| Ballot questions | Built: 13 statewide since 2018 and 262 of counties and Baltimore City, with counts; 5 committees' money |
| Photos | Built: 208 members from the Assembly's site, 35 others from Wikipedia; logos of 175 donors |
| News | Built in part: 1,881 mentions from nine outlets since 2023. 268 that may accuse someone or be of someone else wait for the user, and 406 on which the raters differ are not shown |
| Laws | Not built: the open data names the section each bill changes, and we have not loaded it |
| Transparency | Built |

A bill that became law without the Governor's signature, and a bill the Governor let pass under Article II, section 17(c), is counted as law and as no act of the Governor's.

## Conclusion: what is missing

Worst for a voter first.

| Missing dataset | Status | Office that holds it | What a voter cannot find out | Views lost or cut down | The one change that would fix it |
| --- | --- | --- | --- | --- | --- |
| Money before November 2018 (M2) | Not found by us | State Board of Elections | Who paid for earlier campaigns | Money web before 2018 | Carry the old filings into the new system |
| Employer or occupation of donors (M7) | Partial | State Board of Elections | Which companies' people fund a politician | Industries, donor pages | Add the field to the export |
| Names of some donors of 2018 to 2020 (M7) | Partial | State Board of Elections | Who gave $2.1 million to candidates, mostly other committees | Donor pages | Put the names back in the new system |
| Subcommittee votes (C4) | Not found by us | General Assembly | Who voted on a bill in the small group that hears it first | Committee votes | Publish a sheet for each, as for committees |
| The Attorney General's cases and opinions (R2) | Not found by us | Attorney General | What the State's lawyer did | In office | A list by date |
| The Comptroller's work (R2) | Not found by us | Comptroller; Board of Public Works | How the Comptroller used the office | In office | Agree a panel; publish the Board's votes as a list |
| What judges decided (R2) | Not found by us: the site refuses programs | Maryland Judiciary | How an elected judge used the office | In office | Let programs read the public pages |
| Pardons (R2) | Not found by us | Governor | Who was pardoned, and why | In office | A public list |
| Bills named in lobbying reports (N3) | Partial | State Ethics Commission | Who lobbied on a bill | Bill and donor pages | Ask for the bill number |
| Floor and committee votes as a file (B5, C3) | Published, needs scraping | General Assembly | Nothing, but every vote is a separate PDF | None | Add votes to the open data |
| Votes of a special session in the open data (B1) | Partial | General Assembly | The December 2025 file is empty | None, bill pages have them | Fill the file |
| Committee votes before 2010 (C3) | Not found by us | General Assembly | How older committees voted | None in the years proposed | - |
| Dates of committee seats, subcommittee members of past years (C1) | Partial | General Assembly | Who sat where, when | Committees | Keep dated lists |
| Dates people left office (P7) | Partial | General Assembly | When a member left | Profiles | A dated list |
| One id across votes, elections and money (P6) | Partial | All three offices | Nothing, but every link must be proved | All | A shared id |
| News that programs can read (N1) | Partial | The outlets | What the press reported | News | - |
| Money of 82 ballot issue committees (Q3) | Partial | State Board of Elections | Who paid for and against a ballot question, in full | Ballot questions | Ours: load the committees that never dealt with a candidate |
| Which law each bill changes (B7) | Published as data | General Assembly | Every bill that changed one section | Laws | Ours: load it |
| Smallest gift reported (M8) | Not found by us | State Board of Elections | How much is never itemised | Money | Ours: read the rule |
| Budget requests by member (N4) | Not found by us | General Assembly | What each member asked for | Budget requests | Ours: open the bond lists |
| Who a group is (N2), completeness of orders (R3), names (R4), terms of reuse (N5) | Not found by us | Several | - | Donor pages, in office | Ours: next stages |

1. **What is the most important thing a voter here cannot find out?** Who paid for any campaign before November 2018, and whose employer stands behind a donor since. Votes are close to complete, down to the committee.
2. **Whose gaps?** Every "not found by us" row is ours until an official source says otherwise. The donor's missing employer, votes only as PDF, the empty December 2025 file and lobbying without bill numbers are the government's. The news outlets chose theirs.
3. **Does another body publish what is missing?** The Board of Public Works may hold the Comptroller's votes. Nothing else found.
4. **Which gap could we close with more work?** Opinions (find the list the page loads), bond initiatives and the reporting threshold: an hour or two each. Votes of 2019 to 2022: a second load as large as the first.

## Verdict

**Verdict for this government: full for votes and money, with gaps in the offices that do more than vote.** By the table's rule the word is "Votes and money, with gaps", because core items C4, R2 and N2 are not met.

**Views we can still show in full:** politicians, elections, floor and committee votes, bills, issues, committees, money web and donors. (Laws: published, not loaded.)

**Views we can show in part:** in office (Governor's bills and orders only), news, who is behind a donor, ballot money.

**Views we cannot show:** who lobbied on a bill (no bill number), subcommittee votes.

## Offices: which belong to the State

Taken from the constitution and the 2026 result file.

| Office | Seats | Elected by | Here? |
| --- | --- | --- | --- |
| Senator | 47 | District | Yes |
| Delegate | 141 | District, one to three seats | Yes |
| Governor and Lieutenant Governor | 1 each, one ticket | State | Yes |
| Attorney General | 1 | State | Yes |
| Comptroller | 1 | State | Yes |
| Treasurer | 1 | Both houses, by joint ballot (Article VI, 1) | No: not elected by voters |
| Supreme Court judge | 7 | Appointed; then the voters of the State or a circuit keep or remove, every 10 years (Article IV, 5A) | Yes (the user, 2026-12-25) |
| Appellate Court judge | 15 | The same | Yes (the user, 2026-12-25) |
| Circuit Court judge | 161 found sitting | County or Baltimore City, contested, every 15 years (Article IV, 3 and 5) | Yes (the user, 2026-12-25) |
| State's Attorney, Sheriff, Clerk of the Circuit Court, Register of Wills, Orphans' Court judge | One or three a county | County (Articles IV, V) | No: local, for each county's own report |
| County and school board offices, party central committees | - | County | No |
| U.S. Senator, Representative | - | State or district | No: federal |

## Checks before it counts as done

- [x] Every status has a link that was opened, and a date (2026-12-25), or says what was not opened.
- [ ] Every "published as data" has a sample, with its columns listed. Open for: question files (Q2), and results from 2000 to 2010 (P2).
- [x] A second agent, not shown these answers, answered P1, B5, C3, M1 and M2 on 2026-12-25. B5 agrees. Differences, settled by the source:
  - P1: the same offices; it noticed that Senate District 17 is vacant today (46 senators sit).
  - C3: it found sheets from 2010, not 2013, and that the older ones are scans. Opened again: it is right.
  - M1, M2: it got a 401 from the finance service and stopped. The service answers any GET that way, even for robots.txt, and answers the POST its own public search page sends, with no login or key. The older site, campaignfinancemd.us, answers 403: refused.
- [x] No "not recorded" is claimed, so none needs proof.
- [x] The conclusion lists every gap from the tables.
- [x] The user agreed the offices, the money's years and this conclusion on 2026-12-25; the years of votes were left to the stated default.
