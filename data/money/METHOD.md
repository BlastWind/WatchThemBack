# Campaign money: the rules as run, what was measured, what was not verified

> **Updated 2026-12-23: the money of 2012 to 2023 is loaded too** (`PERIOD_FROM` is 2012-01-01). The figures below describe the first
> build, of 2024 to 2026, and are kept as they were measured; today's are in `measurements.json`. What changed in the method:
> committees are matched to members in three passes, newest filings first (2024 on, then 2022, then 2012), because seat numbers changed
> and names repeat; a member's older committees of another name are listed with their evidence in `confirmed_committees.csv`
> (58 of its 64 rows were decided by an agent on 2026-12-23: payments between the campaigns, the same seat, or a page). Donor merges ruled on
> earlier apply to all years; donors active only before 2024 were not reviewed for spelling twins, only listed in `possible_same_funder.csv`
> from $25,000. The 6,000 largest new spending purposes were sorted by two Haiku raters (`spending/more/`): they agreed on 5,750, and of 150
> already sorted purposes mixed in unmarked they agreed on 141, 131 of them (93%) as before. Smaller purposes stay "Not yet sorted".

Run on 2026-12-17 by `governments/us-va/normalize/build_money.py` with the rules in `governments/us-va/normalize/money_load.py`. Inputs are in `SOURCES.md`.
Numbers below are from `measurements.json`, which the build rewrites each time. No model judged any record here: every
step is a fixed rule. Every match and every funder group carries the status "matched by rule, not checked by a person".

## Weak points first

- **Totals are itemised cash contributions only.** Schedule A lists gifts from donors over the state's itemisation
  floor (over $100 in aggregate, per `data/findings/money.md`). Small unitemised gifts and in-kind gifts (Schedule B)
  are not loaded, so "total raised" on a member's page is lower than the committee's own total receipts. The page data
  says so in its `basis` field.
- **Four House members have no money page**: Barry D. Knight, Marty Martinez, JJ Singh, Anne Ferrell Tata. Each has an
  evident committee that the never-guess rule refuses (office blank or "0.00" with no office in the committee name; a
  legal first name that is not a listed nickname). They are in `unmatched_members.csv` with the candidate rows and an
  empty column for a decision. There is no way yet to feed a decision back into the build.
- **Nickname matches could not be checked against a district.** LIS gives no district for a member, so "district
  agrees" was not testable. The 13 nickname matches are listed below for a person to check.
- **The period starts 2024-01-01.** Senators were last elected in November 2023, so most of their election-year money
  is outside the period. House and Senate totals are not comparable.
- **Same name is not the same funder, and one funder has many names.** The rule merges only identical normalised names.
  It under-merges heavily for the largest funders (Dominion's PAC appears as at least seven groups, "Virginia House
  Democratic Caucus" and "House Democratic Caucus" are two groups holding $13.0M and $9.6M). `possible_same_funder.csv`
  lists 519 such pairs for a decision; none was merged.
- **A PAC and its sponsor are one group when only the suffix differs** ("Virginia Health Care Association" and
  "Virginia Health Care Association PAC"), as the plan's Funder noun asks, and the group is then tagged by its
  spellings: one PAC spelling makes the whole group a political committee.
- **Kind tags rest on the file's individual flag and on words in the name.** The flag is sometimes wrong ("Clean
  Virginia" and "Friends of Don Scott" each appear once flagged as an individual). 1,916 groups are "business or
  organisation" only because nothing said otherwise; unions, trade associations, tribes and PACs with unusual names are
  all in there. Nobody checked the tags against an answer key.
- **Individuals: same name and same ZIP code can still be two people** (a parent and child without Jr/Sr), and one
  person who moved or gives from home and office is two funders. Not measured.
- **Funder ids for individuals can shift** if an older filing is amended (the id holds a counter over ZIP codes
  ordered by first gift date, so that no ZIP code is stored). They are not yet safe to publish as permanent.
- **Large-contribution reports**: 93 of the 1,999 lines dropped as repeats had no line with the same date, amount and
  donor in a regular report. They may be respelled repeats or real gifts lost.
- The table is named `campaign_committee`, not `committee`, to keep it apart from the plan's Committee noun
  (a legislative committee).

## Step 2. Committees to members

A committee is matched to a member when all of these hold:
1. It is a "Candidate Campaign Committee" in some month's `Report.csv`.
2. Its office text names a chamber: "senat" or the word "SD" for the Senate; "deleg", "delg", "house", "HoD" or "HD" for
   the House. Only when the office is blank, "0.00", "N/A" or "NA" is the committee's own name read instead
   ("... for Delegate", "... for State Senate").
3. The candidate's last name equals the member's, and they share a given name (initials, titles and Jr/Sr dropped; a
   quoted nickname counts), or the pair is in the nickname table: Bill/William, Mike/Michael, Chris/Christopher,
   Jackie/Jacqueline, Timmy/Timothy (given by the user); Will/William, Dan/Daniel, Danny/Daniel, Phil/Philip,
   Charlie/Charles, Cliff/Clifton, Lily/Lillian (added after seeing each pair on a House or Senate committee).
4. All of the member's matched committees together name at most one party (blank ignored).
5. Two different matched committees for the member's own chamber share a district number. One committee may carry
   several numbers (old and new after redistricting); two committees with none in common may be two people.

Any failure leaves the member unmatched. A committee that fits two member ids goes to the id of the committee's own
chamber (Elizabeth B. Bennett-Parker is H0334 and S0135). A member's committee for the other chamber is kept as theirs.
District reported: the most common number on own-chamber rows of the latest report year, blank on a tie; every number
seen is in `districts_seen`.

Result: 144 of 148 members, 151 committees. House 102 of 106, Senate 42 of 42. Of the 42 members who had no party
when this work began, 38 now have one in `member_party.csv` (the other four are the unmatched members). 136 matches
by given name, 2 of them with the office read from the committee name (Leftwich for Delegate, Wren Williams for
Delegate), 13 by nickname:

| Member | Committee | Candidate name in reports | Pair |
|---|---|---|---|
| H0335 Mike A. Cherry | CC-20-00372 | Delegate Michael A. Cherry | Mike/Michael |
| H0357 Will Davis | CC-22-00255 | William Pearson Davis | Will/William |
| H0393 Lily V. Franklin | CC-22-00737 | Lillian Franklin | Lily/Lillian |
| H0349 Jackie H. Glass | CC-21-01119 | Jacqueline Hope Glass | Jackie/Jacqueline |
| H0285 C.E. Cliff Hayes, Jr. | CC-16-00336 | Mr. Clifton Eugene Hayes Jr. | Cliff/Clifton |
| H0317 Dan I. Helmer | CC-18-00353 | Mr Daniel Isaac Helmer | Dan/Daniel |
| H0366 Phil M. Hernandez | CC-22-00017 | Philip Hernandez | Phil/Philip |
| H0321 Chris S. Runion | CC-19-00355 | Mr. Christopher S. Runion | Chris/Christopher |
| H0402 Charlie Schmidt | CC-25-00900 | Charles Schmidt | Charlie/Charles |
| H0329 Bill Wiley | CC-20-00299 | William D. Wiley | Bill/William |
| S0096 Bill DeSteph | CC-15-00187 | Mr William Robert DeSteph Jr | Bill/William |
| S0119 J.D. "Danny" Diggs | CC-22-00138 | Mr. Joseph Daniel Diggs | Danny/Daniel |
| S0121 Timmy French | CC-23-00380 | Timothy Frank French | Timmy/Timothy |

Not covered: a member's committee for a statewide or local office is never matched. 14 `Report.csv` rows (of 61,852)
could not be parsed (unescaped quotes) and were skipped.

## Step 3. Contributions

- All 36 months are read together. Per `ReportUID`, the version with the highest `AmendmentCount` is kept (then the
  highest `ReportId`); only Schedule A lines with that `ReportId` are loaded. Matched committees: 4,353 report
  versions, 3,868 kept. No `ReportId` and no `ScheduleAId` appears in two monthly folders (checked over all 36).
- A "Large Contribution Report" line is dropped when its date falls inside the period of a kept regular report of the
  same committee, and kept when no regular report covers the date yet. 2,131 such lines: 1,999 dropped (1,906 of them
  found again in a regular report with the same date, amount and donor), 132 kept.
- Lines from a committee whose name equals one of the same member's matched committees are dropped (money moved
  between a member's own committees): 7 lines, $1,896,857.55.
- Lines dated before 2024-01-01, after the last submission date, or undated are dropped: 9,078 (mostly the second half
  of 2023, reported in January 2024). Earlier dates reach these files only through late amendments, so they would be
  partial.
- Self-check: for the 131 kept reports of matched committees that are in 2025_07's `ScheduleG.csv`, the sum of loaded
  Schedule A lines equals the report's own `ScheduleATotal` on all 131. (`Report.csv` itself carries no total.) The
  line count equals `ScheduleACount` on 90 of the 131; what that field counts was not established. Only this one month
  was checked, because Schedule G was not downloaded for the others.
- Loaded: **60,270 contributions, $95,049,139.09**, dated 2024-01-01 to 2026-12-17. No negative amounts.
  Every row keeps its `ReportId` and a link to the report on cfreports.elections.virginia.gov (the link pattern
  `/Report/Index/<ReportId>` was not fetched to confirm).

## Step 4. Same-funder grouping

- Organisations (lines not flagged individual): lower case; "&" reads "and"; apostrophes removed (also the "?" the
  source prints for some apostrophes); punctuation to spaces; "Political Action Committee" reads "PAC"; a leading
  "The" dropped; trailing Inc, Incorporated, LLC, LLP, LP, Ltd, PLC, PLLC, PC, Corp, Corporation, Co, Company, PAC
  dropped. Identical results are one funder.
- Individuals: first name without a trailing middle initial, last name, Jr/Sr/II/III/IV kept; the middle name is
  ignored. Same normalised name and same 5-digit ZIP code are one funder. The ZIP code is used in memory only. An
  individual with no ZIP code (3 groups) is grouped only within one receiving committee.
- Nothing is merged on similarity. (Until 2026-12-18; the wider search that replaced this is described at the end.)
  `possible_same_funder.csv` lists, for the top 300 funders by dollars, every other funder sharing the first word whose normalised name is at least 0.85 similar (Python difflib ratio) or begins with /
  is begun by it, the same individual name under another ZIP code, and the same name flagged individual in one place
  and not in another: 519 pairs, with an empty decision column.
- Individuals whose gifts total under $100 (1,213 groups, 2,022 gifts, $55,461) are folded into one unnamed aggregate
  funder, `funder-individuals-under-100`; their names are not stored.

Measured: 19,565 distinct raw spellings became 16,981 groups (13% fewer). For organisations, 4,880 raw names became
3,160 groups (35% fewer). 1,541 groups hold more than one spelling.

Inspection by the agent that wrote the rule (not blind, not a person): 50 random groups with more than one spelling
(`inspection_sample_50.csv`, seed in the build; the sample was read twice, before and after the last rule changes).
**No certain false merge found; one doubtful.** The 26 individuals differ only by case, a middle name or initial, or a
title, with one exception: "Tracy Marie Baynard" and "Tracy N. Baynard" share a ZIP code but not a middle name, and may
be two people. The 24 organisations differ only by case, punctuation, a suffix or "&"/"and". One of them joins a
company with its PAC ("Boeing" with "The Boeing Company PAC"), which the rule intends but a reader may not expect.
What else the sample showed: in the first reading four PACs were tagged "business or organisation" (VAMICPAC, Win VA,
Virginia Dental Association VADPAC, Verizon Good Government Club); the name rule was widened for names ending in
"PAC" and for "Good Government" afterwards, and names such as "Win VA" and "Clean VA" are still tagged that way. Two
groups in the sample ("Virginia Manufactured & Modular Housing PAC" and "... Housing Assn PAC") are one funder the
rule did not join. Whether two individuals with one name and one ZIP code are one person cannot be seen from the
names alone and was not checked.

`handcheck_funders.csv` holds 40 random funder groups (any number of spellings) with an empty column for the user's
judgment.

## Step 5. Kind of funder

In order: (1) `IsIndividual` true on the group's lines: individual. (2) A spelling's normalised name equals the
normalised name of a committee in any month's `Report.csv`: political committee, with the detail from that
committee's type (candidate, PAC, party; out-of-state and referendum committees count as PAC). (3) Words in the name:
a party name with "party", "committee" or "caucus", or "caucus" alone: party; "for Delegate / Senate / Governor /
Congress / Virginia ...", "Friends of", "to elect": candidate; "PAC", a word ending in PAC, "political action",
"victory fund", "leadership fund", "good government": PAC. (4) Otherwise business or organisation. No industry tags.

| Kind | Funders | Dollars |
|---|---|---|
| Individual (named) | 12,608 | about $15.1M, plus $55,461 in the under-$100 aggregate |
| Business or organisation | 1,916 | about $21.4M |
| Political committee: PAC | 953 | |
| Political committee: candidate | 224 | |
| Political committee: party | 67 | all political committees: about $58.5M |

(Dollar figures by kind are rounded from a database query; exact shares per member are in the page data.)

## Step 6. Outputs

- `app/trackva.db`: tables `funder`, `campaign_committee`, `contribution`, and rows of kind 'funder' in `names` (one
  per spelling, dated from its first gift, source = the monthly file and report id of that gift). The build drops and
  recreates only these. `governments/us-va/normalize/build_db.py` deletes the whole database and `app/static/data/`, so run this after it.
- `app/static/data/money/<member id>.json` (144 files) and `app/static/data/funder/<funder id>.json` (1,388 files,
  every funder in some member's top 25). Written from the database, and `governments/us-va/normalize/test_money.py` checks they agree.
- Review files in this folder, listed in `SOURCES.md`.

## Rebuild

    python3 -I governments/us-va/fetch/money_fetch.py 2024_01 2026_12   # only fetches files not on disk
    python3 -I governments/us-va/normalize/build_db.py
    python3 -I governments/us-va/normalize/build_money.py
    python3 -I governments/us-va/normalize/test_money.py

## Merging funders the user ruled the same (added 2026-12-18)

- Ruling: on 2026-12-18 the user said the undecided pairs in `possible_same_funder.csv` are all the same funder.
  Before applying it, the agent read all 507 and held back 27 that looked different or unclear (for example beer
  and wine wholesalers, Land Title and Maritime associations, two people with different surnames, a Jr.). They
  are in `held_back_pairs_2026-12-18.csv` with the reason and an empty column; they stay undecided until the user
  answers. That reading was one model's judgment, not checked. The other 480 are marked "same (user, 2026-12-18)".
- `governments/us-va/normalize/build_money.py` reads the rulings (`rulings`, `merge_plan`). "Same" pairs are joined in groups (if A is
  B and B is C, all three are one funder). The id kept is the one with the most dollars; its kind is kept. Every
  other id in the group is recorded in the `funder_merge` table (from, into, ruling), and its spellings become
  names of the kept funder. A pair ruled "different" that would end up inside one group stops the build.
- Checked before running (the raw files are on the user's machine): the 480 rulings join 416 ids into 148
  funders, and no "different" pair lands in one group. The effect on totals is measured when the user reruns the
  build (`funders_merged_by_user_ruling`, `funder_groups_after_merges` in `measurements.json`).
- The 27 held-back pairs were decided on 2026-12-18 by the agent with a general web search, at the user's request
  (the user asked for Google; the search tool available was a general web search). Result: 4 same (VEA Fund,
  strong; Emily's List Mid Atlantic, Sentara Health Plus, Mid-Atlantic Trades Association, weak), 23 different.
  Each row of `held_back_pairs_2026-12-18.csv` has the decision, a confidence (strong / medium / weak, the agent's
  own word, not an accuracy rate), the evidence link and an empty column for the user's check. Parent-company
  links (Amazon, McGuireWoods, SEIU and 32BJ) are not merges; they belong to the PAC-to-organization link, not built.
  With these, the rulings join 420 ids into 149 funders.

2026-12-18, the 27 pairs listed after the merge rebuild: the user ruled them in `possible_same_funder.csv`. Three
are different: William Murray vs William F. Murdy, William Murray vs William Ray, and Ben Davenport vs Ben
Davenport Jr ("Jr is different from senior"). The other 24 are the same. That includes the five pairs of individuals
with the same name under different ZIP codes (Leonard Bennett, David Frederick, three William Murray pairs). The user
ruled these the same for this batch only. It is not a standing rule that a different ZIP code means the same person.
Checked before the rebuild: the rulings merge 444 IDs into 162 funders, and no pair ruled different ends up in one
group. Not yet compared: "VA Beer Wholesalers PAC" and "Virginia Beer Wholesalers Association PAC". The search only
pairs names with the same first word, so "VA" and "Virginia" never meet.

2026-12-18, one wider pass (the user chose it over small rounds after each rebuild). Until now the duplicate search
started only from the 300 funders with the most dollars, so a merge that moved funders up the ranking brought new
pairs at every rebuild, and pairs of two smaller funders were never compared. `near_matches` now:
- starts from every named funder (the under-$100 aggregate excepted), each pair listed once, the funder with more
  dollars as A, sorted by A's dollars and then B's, so the review can stop where the amounts stop mattering;
- spells out common abbreviations before comparing (`ABBREV` in `governments/us-va/normalize/build_money.py`: VA = Virginia, Assoc / Assn =
  Association, Intl = International and a few more). This is for finding pairs only; it never groups anything. The
  spelling ratio is the higher of the names with and without abbreviations spelled out;
- compares people word by word: the same number of words, and each word equal or close (difflib ratio at least 0.8
  with the same first letter). So Sarah O'Neill meets Sarah ONeil, but William Murray does not meet William Ray or
  William F. Murdy, and Ben Davenport does not meet Ben Davenport Jr (the user: "Jr is different from senior").
  Same name under another ZIP code is still listed.
- carries a decision over even if a pair is now listed the other way round (`keep_answers(..., unordered=True)`).

Checked before the user's rebuild, by rerunning the finder on the names in the 551 pairs already ruled: it finds all
508 pairs ruled the same. Of the 43 ruled different it no longer lists 7, all pairs of people that the word-by-word
rule now leaves out (Murray/Ray, Murray/Murdy, Davenport/Jr, Gilliam/Gilliam Jr, Gilliam/Williams, Clemente/Leyen
twice). Rulings already made stay in the file and keep applying. A filter that also required the words after a
shared start to look alike was tried and dropped: at every setting it lost more pairs ruled the same than pairs
ruled different. Timed on 17,500 made-up names: 13 seconds. The number of pairs on the real data is not known until
the user's rebuild.

2026-12-18, first read of the 1,714 pairs listed by the wider search: one model rater per batch, eight batches,
by the user's choice ("one model rater"). Prompt: `pair_rater/method/rater_prompt.md`; inputs, the key and each
rater's helper script: `pair_rater/work/`; outputs: `pair_rater/rater/`; built by `scripts/funder_pairs.py`.
Same-name people under different ZIP codes were judged by how common the name is, by the user's rule ("If it is a
unique looking name then no [not separate]. If it's David Frederick, yes they are separate, probably"). How common
a name is was judged from the model's general knowledge, with no name-frequency data.
Blind test: 122 pairs the user had already ruled were mixed in unmarked. The rater agreed on 113 (73 of 80 ruled
same, 40 of 42 ruled different). Of the 9 disagreements, 6 were "unsure" and 2 followed the user's new name rule
over an older ruling (David Frederick, now "common name"). 1 was a confident disagreement: Virginia Beverage
Association and its own PAC, rated same, where the earlier ruling (made by the agent's web search, not by the
user) said different.
Suggestions for the 1,714 (`pair_rater/pair_suggestions.csv`, unsure and low confidence first): same 1,105,
different 388, unsure 221. Every suggestion is "one rater, unchecked"; nothing is written to
`possible_same_funder.csv` until the user rules.

2026-12-18/19, the user's rulings on the wider search. The user accepted the rater's 1,493 same/different
suggestions, then took the agent's suggested ruling for each group of the 221 unsure pairs (the groups and each
pair's number are in `pair_rater/unsure_221.csv`; group letters are in each decision). The groups:
- A, one family of names each: Virginia Beverage Association and its PAC; the Everytown funds; the VADPAC exempt
  function accounts; the Community Associations Institute PACs. All same.
- B, Apartment Association vs Apartment Management Association: different.
- C, Education vs "Educators" Association: same.
- D, Manufacturers vs Manufactured Association: different.
- E, renamed or near-named groups (Mortgage Bankers/Lenders, Petroleum, Pharmacists/Pharmacy, Forest, State Farm):
  same.
- F, a company and its branch, subsidiary or location: same.
- G, Aristotle "FBO" processor lines: different. The donor is the client named after FBO.
- H, people: spelling pairs, same. The 149 same-name people with in-between names: different, kept apart as the
  safe default.
- Agent's call on two pairs in no group: Plumbers and Steamfitters Local 10 vs the name without a local: different.
  Virginia Beach Fire & EMS L2923 vs L2924: same, read as a typo.
Twelve earlier "different" rulings were then changed to "same", because other rulings joined them and the build
stops on such a contradiction:
- the six family pairs in group A;
- AGC of Virginia vs AGC (group F); State Farm PAC vs State Farm Agents PAC, and Mortgage Lenders vs Bankers
  (group E);
- three same-name people (Christie Craig, William B. Hopkins Jr, Thomas Shepley). Confident "same" rulings on
  their other entries already joined them.
Each changed decision keeps the old one in brackets. Result, checked before the rebuild: 1,684 same and 581
different rulings; 1,234 ids merge into 642 funders; no contradiction; nothing left undecided.

## Same-name people, second pass (2026-12-19)

The user asked for two raters on the same-name people kept apart by default ("The main thing being checking for
uniqueness of name"). 146 pairs were still apart (the other 3 of the 149 had been joined by other rulings). Two
blind raters (`raters/raters.py`, `same_name_raters/method/`) saw only the two names and dollar totals, no ZIP
codes or ids, and judged how distinctive the name is (the user's rule of 2026-12-18). Both said same on 72, both
different on 51, and they split on 23. The 72 are now "same" in `possible_same_funder.csv` and the ledger; the 51
and the 23 splits stay apart (when in doubt, different). Weak points: a name's rarity was judged by a model from the
name alone, without addresses or employers; two raters of the same model; a raters' note shows two calls leaned on
identical dollar totals. `same_name_raters/handcheck.csv` holds 30 agreed pairs for a person to check.

## Committees and organisations, second pass (2026-12-20)

The user: "there may be worth a different two-rater pass over the funder name merge, because right now there are
some ones that are obviously the same." Files: `merge_second_pass/`; code: `raters/funder_second_pass.py`.

Why they were missed: the first search lists a pair only when the two spellings are at least 0.85 alike. "Virginia
House Democratic Caucus" and "House Democratic Caucus" score 0.84, so the pair was never put to anyone. Nobody had
ruled these different; nobody had been asked.

The new search (`find`): committees and organisations only (2,303; individuals had their own pass). Each name is cut
down to its distinctive words by dropping "Virginia", "VA", "PAC", "political action committee", legal endings and
similar. Two funders are listed when any of their spellings have the same distinctive words, or one's are all inside
the other's (a single word counts only as the other's first word, five letters or more). 437 pairs, plus 33 already
ruled and left out. This only lists pairs; it groups nothing.

The raters: two, blind, through `raters/raters.py` (`method/spec.json`, `method/rater_prompt.md`). They saw the two
names, each one's kind and dollars and why the pair was listed. Rater 1 ran on the session's model and rater 2 on a
different model. 75 organisation pairs the user had ruled personally were mixed in unmarked.

Results (`summary.json`):
- Blind test: both raters gave the user's answer on 74 of 75. On the other (Delta Dental of Virginia / Delta Dental)
  one said same, as the user had, and one said unsure.
- 437 pairs: both said same on 263, both different on 108, both unsure on 37, and they split on 29. Every split is
  "unsure" against a decision; no pair was called same by one and different by the other.
- Into the ledger (`apply`): 240 same and 108 different, as "two raters agreed". At the next build 207 funder ids
  fold into others, leaving 15,070 funders. The two House Democratic Caucus entries ($13.0M and $9.6M) and the three
  Dominion PAC entries ($9.3M, $1.7M, $1.2M) are among them.
- Held back, 23 pairs in four families (Sierra Club, Amazon, Verizon, Reynolds): both raters said same, but joining
  them would put two funders the user ruled different into one group. `held_back.csv`, with an empty column.

For the user, 89 pairs in all: `disagreements.csv` (29), the 37 rows of `agreed.csv` marked unsure, `held_back.csv`
(23). `handcheck.csv` holds 30 agreed pairs with an empty column.

Weak points:
- The raters had no web access. Some "same" calls rest on what a model remembers about a company (Elevance and
  Anthem; Coca-Cola Consolidated and CCBCC), not on the names.
- 54 of the 240 merges join a committee with an organisation (SEIU COPE with Service Employees International Union;
  Virginia Automobile & Truck Dealers PAC with Va Auto Dealers Assoc.). The user's rule of 2026-12-19 joins a PAC and
  its parent only when the names are very similar; where a rater stretched "very similar" was not measured.
- The list of words dropped is the agent's. A pair whose shared word is on that list ("Virginia Fund") is never
  listed, and neither is a pair that shares no distinctive word (a company under an old name).
- Agreement between two raters is not an accuracy rate. The blind test covers pairs the first search found, which
  are easier than these.
- Not rebuilt: the database and the pages still show the old groups until `governments/us-va/normalize/build_money.py` is run.

### The name a funder is shown under

The user: "the name that you pick out to be the one to represent all of them, which I think you should use the
two-rater system again to decide on ... but you should remember what are the other ways that they're named."
Until now the shown name was the most used spelling. `names` lists every funder that will have two or more
spellings once the ledger's merges apply: 1,560, of which 732 are committees and organisations ($69.6M) and 828 are
individuals ($4.7M). `governments/us-va/normalize/build_money.py` (`shown_name`) now shows the spelling in `data/money/shown_names.csv` when
there is one for the funder or for a funder merged into it, and otherwise the most used spelling as before. Every
other spelling stays on the funder: the names table, and `spellings` and `merged_from` on its page.

Run of 2026-12-20, committees and organisations (`merge_second_pass/names/`; two blind raters, rater 1 on the
session's model and rater 2 on a different one; each saw up to eight spellings with gift counts and dollars):
- 732 funders: both raters picked the same spelling for 644, now in `shown_names.csv`. For 503 of those it is the
  spelling with the most dollars; for 141 it is another one ("VA Operators for Skill" becomes "Virginia Operators for
  Skill"; "The PAC for America?s Future" becomes the spelling with the apostrophe intact).
- 88 splits wait for the user in `names/disagreements.csv`. Until ruled, those funders keep the most used spelling.
  Many are a full stop or comma apart ("Jushi Inc." / "Jushi Inc").
- The 828 individuals with two or more spellings (`names/people.csv`) were not put to raters.

Weak points:
- What makes a good shown name is the agent's wording in `names/method/rater_prompt.md`, not the user's. Two of its
  rules change what a reader sees. "The organisation's name unless nearly all the money came under PAC spellings"
  shows 'Virginia Trial Lawyers PAC' as 'Virginia Trial Lawyers Association'. "The fuller name over an abbreviation"
  prefers 'Virginia' to 'VA' even where 'VA' carried more dollars.
- "Nearly all" was not given a number. The raters used 80% in one batch and 85% in the others, so rows between
  those lines split or agree by chance.
- No blind test: there were no earlier rulings on shown names to test against. `names/handcheck.csv` has 30 agreed
  picks with an empty column.
- A pick is stored against the funder's id and applies only while that spelling is still one of the funder's own, so
  a later merge cannot attach a name to the wrong funder; it then falls back to the most used spelling.
- The shown-name rulings are in `shown_names.csv`, not in the ledger, which has no relation for them.
- Not rebuilt: nothing on the site changes until `governments/us-va/normalize/build_money.py` is run.

### The unsettled pairs again, with web search (2026-12-20)

The user: "can we provide the raters with web access? Why don't they have them?" The first round's prompt forbade
it. The 66 pairs it left open (29 splits, 37 both unsure) went to two fresh blind raters who could search
(`merge_second_pass/web_round/`): search only, never vpap.org, and the page that settled a row recorded in
`evidence_url`. Rater 1 on the session's model, rater 2 on a different one.
- Both said same on 20 and different on 1; both stayed unsure on 25; they split on 20 (every split is unsure against
  a decision).
- 15 went to the ledger (14 same, 1 different; 2,806 rows, checks pass). Among them: Dominion Employee PAC with the
  Dominion PACs, Republic Services with AWIN Management, Associated Distributors with Breakthru Beverage Virginia.
- 6 agreed pairs were kept for the user (`web_round/held_for_user.csv`): five are one candidate's committees, four of
  them for different offices (Ghazala Hashmi, Margaret Franklin, Suhas Subramanyam), which the first round's raters
  had called different and for which the user has given no rule; one joins the Virginia Hospital Association PAC
  with the association's for-profit affiliate under a very different name.

Weak points: the sources are whatever a search returned (company sites, FEC and state filings, but also
aggregators such as transparencyusa.org and virginia-company.com); nobody opened them to check. "Same" for two
companies at one address (Emerson Companies and Emerson Ventures) rests on a shared address, not a stated link.

### What waits for the user, and where

The decision page on the user's computer (`app/decide/README.md`; the questions are written by
`raters/decide.py` and kept as asked in `merge_second_pass/decide/queues/`, the answers in `decide/answers.json`). 146 questions:
1 rule (what share of the money counts as "nearly all" for showing a PAC's name), 51 pairs (20 splits, 25 both
unsure, 6 held), 6 earlier "different" rulings that the 23 held-back pairs would overturn, and 88 name splits.
Answers are saved as they are clicked. Writing them from `answers.json` into the ledger and `shown_names.csv` is
not written yet. (The counts in this paragraph are from before the round with vpap.org, below.)

### The open pairs once more, with vpap.org allowed (2026-12-20)

The user: "You can search vpap.org as well, that shouldn't be barred." The 45 pairs still open went to two fresh
blind raters (`merge_second_pass/web_round_vpap/`). vpap.org answered page requests with 403, so neither rater read
a page there: both worked from search results, some of which quote vpap.org. The site was not worked around.
- Both said same on 5 and different on 1; both unsure on 23; 16 splits.
- 4 went to the ledger (2,810 rows, checks pass). The two Dominion Electric PAC pairs were kept for the user
  (`held_for_user.csv`): one rater noted the name may be Old Dominion Electric Cooperative's.
- Left for the user on the decision page: 47 pairs (16 splits, 23 both unsure, 8 held across the two web rounds),
  6 earlier rulings, 88 name splits and 1 rule: 142 questions.
- `names/groups.csv` is the list the name raters saw and is not regenerated: their picks refer to it by position.

### The user's answers, and one rater's last word on the rest (2026-12-20)

The user answered 8 questions on the decision page (all "same": the Comstock pairs, Realtors PAC, the two Dominion
Electric PAC pairs, SEIU's Committee on Political Education twice, Ghazala Hashmi's two committees) and gave the
naming rule in a note: "always the organization. Just make sure the children organizations are recorded. Also, if
the PAC is in the name and is the parent organization, definitely still record it as such." The 8 went to the ledger
as the user's (`raters/decide.py apply`). Then: "For the rest, I would like you to use one more rater that is web
search enabled to make a single conclusion."

One rater with web search (`merge_second_pass/final_rater/`), not blind: it saw what the earlier raters said and the
pages they cited, the user's 8 rulings as examples, and had to decide every row.
- 45 funder questions: 39 pairs (16 same, 23 different) and the 6 earlier "different" rulings that held-back pairs
  crossed. It overturned 4 (Reynolds American, Amazon twice, Verizon: one parent company) and kept 2 (the national
  Sierra Club is not its Virginia chapter). With those settled, 15 of the 23 held-back pairs were applied; 8 stay
  apart.
- 153 names: the 88 splits and 65 funders where both raters had picked a PAC spelling under the old rule. Shown
  names now: 732 (579 agreed by two raters, 153 from the one rater). "Virginia Trial Lawyers PAC" is shown as
  "Virginia Trial Lawyers Association". Every other spelling, and every PAC folded in, stays on the funder.
- Ledger: 2,876 rows; checks pass. Rows from this rater say "one rater with web search (the user's choice)".

Fixed on the way: `ledger.who` read "(two raters agreed, ...)" as the user, so the 367 rater rulings added earlier
the same day were labelled "user". Those rows (added on this branch, not yet merged) were corrected to "two raters
agreed", and a check was added.

Weak points:
- One rater, not blind, unchecked by a person. Some "same" calls rest on names alone (Juno Fund / Juno PAC, the
  Sportsmen's Alliance PACs, the bare "Comstock" rows). It reports checking about 11 of the 19 pages it cited; the
  rest are earlier raters' links it did not reopen.
- The overturned rulings had been the user's (accepting one rater, 2026-12-18) or the agent's web search.
- Names: some picks are an abbreviation or odd capitals because no better spelling was offered ("VPTA", "vhca",
  "VOTEVETS"); one Forestry PAC may sit in a wrong merge (the rater's note on item i0124 of `final_rater/names`).
- `final_rater/pairs/handcheck.csv` and `final_rater/names/handcheck.csv` hold 30 rows each with an empty column.
- Not rebuilt: the site shows none of this until `governments/us-va/normalize/build_money.py` runs.

## Spending: what the members' campaign committees paid out (2026-12-20)

Schedule D (payments made) for 2024_01 to 2026_12, fetched from the Department of Elections bulk folder
(`python3 -I governments/us-va/fetch/money_fetch.py 2024_01 2026_12 ScheduleD.csv`: 36 files, 88 MB, one request a second; logged
in `fetch_log.csv`). `governments/us-va/normalize/build_money.py` keeps the lines of the same reports as the gifts: the latest version of
each report of a member's matched candidate committee. Table `payment`; each member's `money/<id>.json` has `spent`.
- 68,454 payments, $105,094,291.57; 130 source rows malformed and counted, not loaded.
- Only names, dates, amounts and the stated purpose are read; the payee's address, city and ZIP are never read
  (`money_load.SCHED_D_COLS`, checked in `governments/us-va/normalize/test_money.py`).
- `payee_committee`: the payee's name, normalised as donor names are, equals a registered committee's name. 3,795
  payments, $20.5M. This undercounts: "Republican Commonwealth Leadership PAC" does not match its registered name.
  Matching payees to committees, and the payees to the funder ids, is still to do.
- The purpose is the committee's own text ("Office Supplies", "Payroll", "Consulting"). No category is ours: the
  categories are proposed from the data and approved by the user before any labelling.
- Not checked: whether each report's lines add up to its own Schedule D total (Phase 0 found they did on a sample;
  the summary file needed for the check is not on disk). PAC spending is not loaded yet.

## Every candidate, and stable ids (2026-12-20)

Gifts and payments are loaded for every candidate committee whose reports name one of the five offices the user agreed
(Governor, Lieutenant Governor, Attorney General, Senator, Delegate; a blank office falls back on the committee's name),
not only members' committees. A non-member's committee is filed under a politician id made from the candidate's name on
its latest report (`build_politicians.politician_id`); `committee_politician` lists every committee and whose it is.
An individual donor's id is written once to `data/money/private/individual_ids.csv` (out of git) and reused; a new
(name, ZIP) takes the next counter for its name. The register was seeded with the ids of the members-only build, and a
check against the published snapshot found all 60,157 gifts with the same donor id.

## Spending categories (2026-12-21)

Every payment's purpose, in the committee's own words, is placed in one category. The data is in data/money/spending/,
and the code is governments/us-va/normalize/spending_categories.py.

**Weak points first.**
- Two raters agreeing is not accuracy. The only measured error rate is the user's hand check: 30 random agreed
  placements, all marked right. That is too few to rule out an error rate of a few percent.
- Nothing in the list fits merchandise (T-shirts, pins), gifts and flowers, or check orders. The raters placed these
  mostly in Mail, Office or Events.
- Rows that name several purchases were placed by what the rater judged the largest cost.
- The question about loans said "5 purposes, about $31,000, both in Unclear". That was wrong. Four are loan
  repayments (about $6,000), and both raters had them in Unclear. The fifth is a $25,025 loan *to* another
  committee, which both raters had in Giving. The user's new category Loan repayments holds the four repayments.
  The loan to a committee stays in Giving.
- The script that built purposes.csv first ran inline. It was saved afterwards; its rebuild of the file is
  byte-identical to the one committed.

**Method.**
1. Purposes are grouped case- and space-insensitively (purposes.csv: 12,667 purposes).
2. Stage 1: two raters, each alone, proposed categories from the 486 purposes that cover 95% of the dollars
   (propose/). The user approved the list on the decision page (propose/decide/).
3. Stage 2: two raters placed every purpose in 26 batches through raters/raters.py (sort/). Each saw only the
   purpose, its dollars and its number of payments.
4. Splits of $5,000 or more went to the user (sort/decide/).
5. assignments.csv records, for each purpose, its category, who decided and the basis:
   - two raters agreeing: 12,240;
   - the user: 41;
   - the default stated on the page: 386.
6. build_money.py joins it on the purpose text, and payment.category holds the result. A purpose added by a later
   refresh has no category until it is sorted, and test_money.py fails until it is.

## Industry tags, tier 1 (2026-12-21)

Weak points first:
- Two raters tagged the 548 PACs and organisations that gave 95% of such dollars (`industry/tag1/`). The session's 200 web searches ran out during batches 1-4, so most tags rest on the name or on a rater's memory (`tag1/method/addendum_2026-12-21.md`).
- Only 244 tags are published (`industry/assignments.csv`, `governments/us-va/normalize/funder_industries.py`): both raters agreed, it is not Unclear, and either both read it from the name alone (190) or one cited a page (54). 170 agreed tags resting on memory ($54.3M) are held until a source is found (AGENTS.md; the user left the question unanswered, so the default stated on the decision page applied). 97 funders are Unclear to both raters ($10.3M) and 37 are split ($2.3M).
- The hand check of 30 agreed tags (`tag1/decide/queues/2-handcheck.json`) is not yet answered, so there is no measured error rate.
- Name-alone tags trust the name: "X Employee PAC" is taken to be X's.

Where shown: funder pages and the largest-funders list name the industry; the database has `industry` (the shared list) and `funder_industry` (each tag, who decided, its source). Next (the user, 2026-12-21: "go"): an evidence pass on the 304 untagged funders, official records first (a PAC's own Virginia reports, FEC committee records, IRS exempt-organisation lists), web search only for the rest. The other 2,226 funders (5% of dollars) wait.

## Industry tags and descriptions, all 2,774 funders (2026-12-21)

Weak points first:
- **Not yet checked by a person.** Neither the tier-1 hand check (`tag1/decide/queues/2-handcheck.json`) nor the new 30-item random hand check (`data/decide/2026-12-21/queues/5-industry-handcheck.json`, fixed seed 20261221, 10 with published descriptions) has been answered yet, so there is no measured error rate.
- **Rater 2 used three different models across the 93 batches** (`industry/check/method/models.md`): Opus (32 batches, 85.9% industry agreement, 37.7% `supported = yes`), Haiku (43 batches, 82.6% agreement, 24.7% `yes`, 14 blank `supported` values left unedited in raw files), and Antigravity `flash` (18 batches, 84.4% agreement, 23.9% `yes`, 0 blanks, with pre-fetched `source`/`source2` text and `search_web`). Because `funder_descriptions.py` publishes a description only on `supported = yes`, stricter/lower `yes` rates on Haiku and Flash mean fewer published descriptions, not unverified ones.
- **2 unresolved search redirect links** remain in `check/rater_1/` (`i1904` and `i2537`, `vertexaisearch.cloud.google.com/grounding-api-redirect/...`); the other 224 redirect URLs from `search_web` resolved to direct public URLs.
- **475 conflicts ($10.61M) and 331 both-unclear funders** remain untagged until the user rules on the decision page. Only the 136 conflicts of $5,000 or more (plus all 6 tier-1 disagreements, $10.19M = 96.0% of conflict dollars) are queued on the decision page (`2-industry-splits.json`); smaller conflicts and unanswered items stay Unclear per rule `industry_rest`.
- **`raters.py final` does not pass on `check/`** because Haiku left 14 `supported` cells blank; raw rater files are kept untouched per the never-rewrite rule, and `funder_descriptions.py` reads the 93 raw batch files directly.
- **Registry leads are leads only** (`registry_match.py` matched 419 of 2,774 funders to FEC/IRS master files; common names can hit the wrong entity, so raters were instructed to verify).

Method and counts:
1. `funder_list.py` built `data/money/industry/funders.csv`: all 2,774 PACs and businesses/organisations that gave ($129.13M; candidate and party committees excluded), enriched with FEC/IRS registry leads (`registry/matches.csv`) and Virginia committee donor summaries for 181 state-filing PACs.
2. **Rater 1 (writer)** (`industry/describe/`, 93 batches of 30, Opus): blind to earlier tier-1 tags; found a public page for each funder, wrote a <=35-word neutral description, and assigned `kind`, `industry`, and `behind`. Privacy rule kept out street addresses, phones, emails, and private people's names.
3. **Rater 2 (checker)** (`industry/check/`, 93 batches of 30, Opus/Haiku/Flash): saw only `name`, `flag`, rater 1's description and cited URLs (never rater 1's `kind`, `industry`, or `behind`); checked whether the cited page supports the description and independently chose `kind` and `industry` (searching the web when no page settled it).
4. `funder_descriptions.py apply` -> `data/money/industry/described.csv`:
   - **1,968** funders with two-rater-agreed, evidenced industry tags (published);
   - **475** conflicts (442 rater 1 vs rater 2, 27 same industry with no cited URL from either rater, 6 both agree with each other but contradict tier 1);
   - **331** unclear to both raters;
   - **804** descriptions published (`supported = yes` with an `http` source URL); 948 marked `no` or `partly`.
5. `funder_industries.py` -> `data/money/industry/assignments.csv`: **1,970 tags published** ($117.23M, 90.8% of PAC/org dollars: 465 of 548 tier-1 funders covering $112.75M of $123.02M, and 1,505 of 2,226 tier-2 funders covering $4.48M of $6.11M; 1,968 from `described.csv` plus 2 evidenced tier-1 tags not contradicted by the description pass).
6. `funder_descriptions.py decide` wrote `data/decide/2026-12-21/queues/2-industry-splits.json` (136 items, ids `ind_<funder_id>`) and `5-industry-handcheck.json` (30 items, ids `hci_<funder_id>`). User answers in `data/decide/2026-12-21/answers.json` override the raters at the next run of `funder_industries.py`.

## Labels for the larger unlabelled groups in New Money (2026-12-22)

274 businesses and organisations that gave $25,000 or more and had no industry: 150 labelled by two agreeing Haiku raters with a page, 7 splits ruled by the user, 1 still split, 112 unclear, 4 taken off by
Claude on reading the page. "Unlabelled" fell from $38M to $27M. Method, commands and weak points: `data/money/industry/unlabelled_2026-12-22/method/README.md`.

## One kind for energy, utilities and environment (2026-12-22)

The user merged "Energy and utilities" and "Environment and energy policy" into **"Energy, utilities, environment"** (`energy-utilities-environment`).
The old ids stay in `data/registry/industries.json` as `merged`, with a ruling each in the ledger. Raters' files and the user's earlier answers keep the old ids;
`funder_industries.py` (`folded`) moves them when it writes `assignments.csv`. The kind holds both companies and the advocacy groups that take positions on
them, so its split between parties describes neither alone: Dominion Energy is about 70% of its giving and Clean Virginia Fund about 15%.

## The state's own test filings, left out since 2026-12-24

The bulk files hold tests of the filing system among the real reports. Three were for Governor or a House seat, so their "gifts" counted: $128.5 million, $76.6 million of it one line from "HisName Is MyNameToo" to "Mr Tester Mc Tester". `is_test()` in `money_load.py` leaves out every committee whose name has the state's own mark for a test (`XXXXX_..._XXXXX` or `XXX_..._XXX`), and six more by code, each read by hand: Campaign Finance Training Committee, Test For Schedule Generation- Hamburger Menu, TEST Commitee, John Jacobs Election Celebration-test, Test PAC - Ignore and TEST Vendor Filer for LER. A name that only contains "test" is never enough: Testerman for Sheriff is a real campaign.

## Fifteen more abbreviation merges (2026-12-24)

`possible_same_funder.csv` still listed 16 pairs whose names differ only by an abbreviation ("VA House Democratic Caucus", "VA Senate Democratic Caucus", "Virginia Health Care Assn. PAC") and that nobody had ruled on. The rule the user agreed to on 2026-12-22 merges such pairs, so 15 were merged in the ledger. "Common Good VA" and "Common Good Virginia" stay apart: they are two registered committees (PAC-14-00112 and PAC-19-00762). No pair paid one another in the payments the site shows. No person has checked these.

## Four donor pairs settled (2026-12-24)

The user asked Claude to decide the four questions in `data/decide/2026-12-24/`. Three are one group: RGA Right Direction PAC, the Virginia Senate Democratic Caucus and ATU COPE, each filed under two names from a shared address. GOPAC and GOPAC Election Fund stay two donors in one family, "GOPAC groups", because the Election Fund is a separate FEC committee. The reasons and pages are in the ledger.
