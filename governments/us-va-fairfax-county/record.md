# Fairfax County, Virginia: what the record holds

Checked 2026-12-25. Answers item by item: `questionnaire.md`. Samples: `data/samples/30_*` to `34_*`.

## Which Fairfax

| Government | Open Civic Data id |
| --- | --- |
| Fairfax County (this one) | `ocd-division/country:us/state:va/county:fairfax` |
| City of Fairfax, a separate government | `ocd-division/country:us/state:va/place:fairfax` (alias `county:fairfax_city`) |

Shortened by our rule, both become `us-va-fairfax`. The same happens to Richmond County and the City of Richmond. The user chose `us-va-fairfax-county` (2026-12-25).

## Sources

| Source | Holds | Terms and access |
| --- | --- | --- |
| [Board meeting summaries](https://www.fairfaxcounty.gov/boardofsupervisors/board-meeting-summaries) | The Clerk's minutes, one PDF a meeting, 1990 to 14 July 2026 | County copyright, no rule on reuse stated; robots.txt allows |
| [Meeting pages](https://www.fairfaxcounty.gov/boardofsupervisors/2026-board-meetings) | Agenda, board package (full text of each item), summary; the only place for summaries after July 2026 | Same |
| [Election results](https://www.fairfaxcounty.gov/elections/results) | Every county office, 1990 to November 2026, PDFs | Same |
| [State results service](https://enr.elections.virginia.gov/results/public/virginia) | 2023 on, as data. Its statewide file holds the three offices shared with the city, not supervisors or School Board; we did not open the county's own file there | No robots.txt (as recorded in `data/samples/11_results/SOURCES.md`) |
| [State campaign finance files](https://apps.elections.virginia.gov/SBE_CSV/CF/) | Every filed report, gift and payment, 1999 on; this layout since March 2012 | robots.txt disallows all programs; the user allows an agency's public download files (plan.md). Addresses, phones and emails inside |
| [Code of Virginia](https://law.lis.virginia.gov/vacode/) | Who is elected, and their powers | Allowed |

| [Soil and water district](https://www.fairfaxcounty.gov/soil-water-conservation/) | Who the directors are, minutes since November 2024 | As the county's other pages |

Refused, and final: [BoardDocs](https://go.boarddocs.com/vsba/fairfax/Board.nsf/vpublic?open), the School Board's record (403); [fcps.edu](https://www.fcps.edu/robots.txt), whose robots.txt names ClaudeBot, Claude-Web and anthropic-ai (its School Board page was read once before that was seen; nothing from it is kept); [Municode](https://library.municode.com/va/fairfax_county/codes/code_of_ordinances), the County Code (403); [CivicWeb](https://fairfaxcounty.civicweb.net/robots.txt), Board minutes 1924 to 1989 (disallows all).

## How a vote is written, and what can go wrong

The minutes list who was present, then for each motion print a count and name the exceptions: "carried by a vote of eight, Supervisor Herrity voting 'NAY,' Supervisor Sizemore Heizer being absent". Land use and ordinance votes also name every "AYE". "Unanimous" is written when nobody is an exception.

Tested on ten meetings, 2000 to 2026: 366 votes, 215 of them unanimous. In the other 151, seats minus the named exceptions equals the printed count in all but one (8 May 2000: "a vote of eight", one member named as out of the room, ten seats).

- **A failed motion turns the words round.** "FAILED by a recorded vote of seven, Supervisors Frey, McConnell and Mendelsohn voting 'AYE'": the count is the nays, the names are the ayes. The main motion often follows, with the same names voting "NAY".
- **Seats change.** Only nine sat on 18 November 2025: the Braddock seat was vacant until the special election of 9 December 2025. We did not look up the day it fell vacant.
- **Exceptions have many words:** out of the room, absent, not yet having arrived, abstaining, being recused. Only "abstaining" and "recused" are choices.
- **Names:** "Supervisor K. Smith" and "Supervisor L. Smyth" sat together; "Sizemore Heizer" is one surname; "Vice-Chairman Smith" and "Supervisor Smith" are one person in one meeting. A 2021 line has a stray "Supervisor," with no name.
- **One motion, many measures.** "Administrative Items 1 - 3" pass together. Each is its own item, with that one vote.
- **"Without objection, it was so ordered"** is not a vote: no count, no names. Leave it out of the roll calls.
- **Not measures:** proclamations, recognitions, closed session certificates, approving minutes. Proclamations by vote are honors.
- **No number of its own:** most measures have only the item's number in that meeting. Zoning cases have case numbers (`RZ-2025-FR-00011`), several cases to one vote, and written with spaces or dashes in different years.
- **Motions, not measures, are voted on.** A deferral, a substitute motion and the main motion are separate votes on one item.
- **The index misses meetings.** It stops at 14 July 2026; the 2026 schedule page has seven more, 25 August to 8 December. It also lists interjurisdictional committee meetings, which are not Board meetings.
- The PDFs change shape: fonts, spaced-out headings, file names. Text came out of all ten without OCR.

## Money

- Reports close. In the July 2025 folder, itemised gifts plus gifts in kind plus gifts not itemised equal the stated total to the cent in 2,901 of 2,902 reports. Schedule A alone equals the report's own Schedule A total in all 2,902. Schedules G (totals), B and C are needed for the check; the repository holds only Report, A and D.
- **The office is free text.** "Member Board Of Supervisors / Election - Mason District", "HML Supervisor", "FFX BOS -- Braddock", "Charman, Fairfax County Board of Supervisors". Other counties have a Springfield, Lee or Braddock district too, so match on the ballot.
- **District renamed:** Lee became Franconia; one member's filings still say Lee.
- **One person, several committees and offices:** Patrick Herrity has one for supervisor and two for Lieutenant Governor; Rachna Sizemore Heizer has one for School Board and one for supervisor. Money for a state office is not county campaign money.
- Party: Virginia prints none on the ballot for county offices ([§ 24.2-613](https://law.lis.virginia.gov/vacode/24.2-613/)). It comes from the filing and the primary. School Board and soil and water directors: leave it empty.
- Reports are due 15 January for July to December in a year without an election for the office, so most of the second half of 2026 is not filed yet.

## People

- Three offices are elected by the county and the City of Fairfax together. The county's PDF gives only the county's votes; the state's file gives both (Descano, November 2023: 229,735). Use the state's file for these three.
- Primary winners are not marked in the county's PDFs.
- **Soil and water directors** (the user, 2026-12-25). Three of five are elected, by the voters of a district whose boundaries are the county's; the state's Soil and Water Conservation Board appoints the other two, who are not on this site. The district says it is "not a part of Fairfax County Government"; their card says so. Their minutes end each motion "passed by voice vote", with no count, so the rule used for the Board cannot be checked on them.
- The 2019 and 2003 PDFs are grids with candidates' names across the top, split over lines; they need their own reader.

## How the votes were loaded

`normalize/minutes.py` reads the summaries, `normalize/load_votes.py` makes the measures; counts in `data/votes/us-va-fairfax-county/measurements.json`, the votes left out in `dropped.csv`.

- **Yes votes are derived.** Everyone recorded as present who is not named as an exception voted yes. 864 votes name every "AYE", so nothing is derived there. `names.json`, `votes_note`, says this under every vote.
- **13 of 4,220 printed votes are dropped** because the count and the names disagree. At least four are the Clerk's slip: a former member's name, or a name spelled another way.
- **What is a measure.** Each numbered item, and each administrative item. An item with no counted vote (2,765) is not loaded. 281 votes are on no measure: closed session, recess, order of the day, meetings of the Solid Waste Authority.
- **An item put off and decided later is one measure** when a case number, the same heading, or a line of `normalize/decided_later.csv` ties the two (161). Another 26 were decided by a vote under another item, most often the yearly adoption of the budget. Each line of that file names both items and says why; the agent decided them from the Clerk's text, not checked by a person.
- **Seven were put off and not found again**, after a search of every meeting loaded by title as well as by date. Their outcome is "put off, not found again", which counts as neither passed nor not passed. One hint: on 2024-05-07 the Board vacated "a parking reduction for Reston Gateway", so the one put off on 2020-03-10 was probably approved somewhere we did not find.
- **Issues** (stage 8): `data/axes/us-va-fairfax-county/METHOD.md`. The Clerk's summary often says only "adopt the Planning Commission's recommendation"; what that was is in the board package, which is not loaded.
- **Names, industries, spending** (stages 7 and 9): `data/money/us-va-fairfax-county/METHOD.md`. The filings state each donor's business in free text; it is used to search and, where nothing else is found, as the label.
- **Two kinds of outcome.** An ordinance or a rezoning "became law"; anything else is "agreed to".
- **Who brought it** is filled only for Board Matters, which a member brings.

## What the user ruled, 2026-12-26

`data/decide/2026-12-25-fairfax-donors/`, applied in the ledger and `data/name_questions/us-va-fairfax-county/answers.json`.

- **Kyle McDaniel** is one person: Springfield 2019 (lost) and at large 2023 (won). No page we could open ties the two campaigns; the user decided.
- **Local 2068** is the firefighters' union itself, related to its PAC and never the same donor. Family: "IAFF Local 2068 groups". A donor has one family, so these names left the national union's.
- **Outside groups stay** on the Money web, both those that gave and those that were paid. It opens on money to the county's own politicians; `names.json`, `money.wider`, says what the larger totals count.
- **An industry taken from a filing** stays, marked "by rule".
- **Not answered, so not published:** 78 news items the raters split on, 52 that may accuse somebody, one held research claim, and the industries raters split on. One of the 37 splits the user's rule covers was marked by a rater as possibly accusing, which the question did not say; it is held.
- The suggested tie between Northern Virginia Realtors PAC and the state Realtors PAC was not applied: each already has its own family, and the tie would chain them.

## What is missing, worst for a voter first (stage 12)

1. **How any School Board member votes.** The record is on a site that refuses programs. Twelve elected people, the county's schools.
2. **What the Commonwealth's Attorney, Sheriff and Clerk did in office.** Not found by us, and no page is designed for it.
3. **Most of the money behind the November 2019 campaigns,** and gifts too small to itemise ($1.1 million), goods and services ($2.1 million) and loans ($0.5 million).
4. **Who sits on the Board's committees and who voted how there.** Published, not loaded: ours.
5. **Who asked for a measure.** A supervisor is named only on Board Matters, so "bills introduced" is a small part of the agenda.
6. **What a rezoning's conditions say.** The board packages are not loaded, so issues rest on titles and summaries.
7. **Bond questions:** neither the results nor the money are loaded.
8. **Lobbying:** no county register found by us.
9. **Soil and water directors' votes:** minutes say "voice vote" without names.
10. **Most local news:** the outlets that cover the county most refuse AI agents.
11. **The County Code** and what each ordinance changed in it.
12. **17.7% of the dollars from organisations have no industry,** and 17.9% rest only on a filing. The goal is 90%.

Weak: yes votes are our reading of who was present; issues, names and industries were settled by AI raters and checked by nobody.

## News and pictures

The outlets that cover the county most (FFXnow, Fairfax Times, WTOP, InsideNoVa) refuse AI agents by name; the School Board's site (fcps.edu) does too, so
its members have no official portrait here. The Connection Newspapers run on Ellington, not WordPress: a search page and one request for each article.
Supervisors' portraits are on each district's own page, under no fixed name. See `data/news/us-va-fairfax-county/SOURCES.md` and
`data/pictures/us-va-fairfax-county/METHOD.md`.
