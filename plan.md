# Virginia politician tracker: plan for the build agent

This brief hands over a product brainstorm to a coding agent. You were not in that conversation, so everything you need is here. Facts were gathered on 2026-12-17; anything marked "unverified" was not checked.

## What we are building

One tool that lets a curious Virginia voter do what a statehouse journalist does: see how their legislators vote, who funds them, and how the two line up. Scope is the Virginia General Assembly (100 delegates, 40 senators). Local government such as Fairfax County is out of scope for now because it has no structured vote data.

The user is not a journalist and should not need to be one. The front door is an address, not a data grid.

## What to do first, and where to stop

Do Phase 0 only, then stop and report. Phase 0 answers one question: is the public data good enough to support the design below? Do not start building the product until the user has read your findings.

Phase 0 has two parts.

**Part A: sample ten datasets.** For each row, pull a sample from one recent session and one from about ten years ago, answer the check question, and save the sample.

| # | Dataset | Source | Question to answer |
|---|---|---|---|
| 1 | Campaign contributions | Dept. of Elections bulk CSV | Is the same donor spelled consistently? Are employer and occupation filled in? Can recipients be matched to legislators? |
| 2 | Donor industry tags | Your own tagging (VPAP has no public API) | For the top 200 donors, how many can a model tag with the right industry from name and employer alone? |
| 3 | Committee and subcommittee votes | LIS | Are they recorded per member, or are some voice votes with no names? |
| 4 | Bill history and referrals | LIS | Can structured fields alone tell you which committee or subcommittee a bill died in, and how? |
| 5 | News on funders | General web | For ten mid-sized PACs, how many usable articles exist on each? |
| 6 | Bill text and summaries | LIS API or bulk files | Are the Code sections a bill amends available as a field? How many past sessions are reachable? |
| 7 | Lobbying disclosures | State ethics filings (source unverified) | Do filings name specific bills, or only broad subjects? |
| 8 | Committee rosters | LIS | Are past years' memberships available? Do legislators keep one ID across sessions? |
| 9 | Budget amendments | State Budget Portal | Does the developer API return member, item, amount and stage, or must pages be scraped? |
| 10 | Address to district | Who's My Legislator, or district boundary files | Is there something callable programmatically? |

Rows 1 to 5 carry the most risk. Rows 1 and 2 decide the whole money side. Row 3 decides whether "where bills die" can name who killed a bill. Row 5 decides whether a funder's agenda can be synthesized from news.

**Part B: test AI bill labelling.** Everything derived in the design depends on a model labelling each bill pro or anti a topic. Test it before anything is built on it.

1. Pick three topics from different parts of the political spectrum, each phrased as a proposition with a direction (for example "restrict surveillance pricing", not "surveillance pricing").
2. For one full session, have a model label each relevant bill pro, anti or unrelated, with a two-sentence reason.
3. Score the labels against interest-group scorecards, which are human-made lists of bills with a stated position. Use groups from more than one side, for example the Virginia League of Conservation Voters (valcv.org), the Virginia Education Association, the Family Foundation (reportcard.familyfoundation.org) and the Virginia Chamber of Commerce.
4. Set aside 50 labels for the user to hand-check.
5. Report the agreement rate and the kinds of bills the model gets wrong.

**Deliverable for Phase 0:** a `FINDINGS.md` with one section per dataset (answer, evidence, sample file path) and one for the labelling test, ending with a per-feature verdict: feasible, feasible with caveats, or blocked. Keep samples under `data/samples/`.

## Rules while you work

- Ask the user before creating any account, registering for an API key, or emailing anyone. The LIS API needs a registered key, so the user must do that step.
- Use official bulk downloads and APIs first. Rate-limit any scraping and do not scrape vpap.org; if VPAP data is needed, tell the user so they can ask VPAP. (The vpap.org rule was lifted by the user, 2026-12-25: see the end.)
- Record the source URL and retrieval date for every sample.
- Stay neutral. Topics, example bills and scorecards must be drawn from across the spectrum, and nothing you write should characterize a legislator or funder beyond what the record shows.

## Data sources already identified

**Legislation (LIS, lis.virginia.gov).** Official system with bill text, history, amendments and votes.
- An official API exists; a registered key gives access to 40+ endpoints (available since 2024-10-28). Registration: lis.virginia.gov, "LIS API Key Registration". Docs: a Postman collection titled "New LIS API v1".
- Those docs said use was authorized for 2025 session data only. This may be outdated; confirm the current scope.
- The legacy site (legacylis.virginia.gov) lists FTP CSV files for older sessions.
- Third-party APIs (Open States, LegiScan) may cover history. Unverified.

**Money (Dept. of Elections, elections.virginia.gov).**
- Bulk campaign finance CSV from 1999 to present; filed reports viewable from 2012 at cfreports.elections.virginia.gov. Data refreshes daily.
- No API was found. The department has published a plan to replace this system, so formats may change.
- Virginia has no contribution limits and itemizes only donors above $100.

**VPAP (vpap.org).** The nonprofit that cleans and publishes this money data, with industry coding. No public API or developer docs were found.

**Budget (budget.lis.virginia.gov).**
- Member budget requests are listed per member with item number, title and dollar amounts per fiscal year. Example: budget.lis.virginia.gov/mbramendment/2026/1/S131
- Amendments are separated by stage: member request, committee approved, floor approved, conference report, governor's recommendations. Index: budget.lis.virginia.gov/amendments/2026/1/
- There is a spreadsheet export, and the footer links "For Developers - Web Service API" (untested). Sessions go back to 1996.

**Calendar.** Bills for the 2027 session are already being prefiled and the session starts in January 2027. A live session is the best test bed.

## The design agreed so far

Treat this as the working design. Phase 0 may show parts of it are not feasible; say so if it does.

**Five nouns.** Legislator, Funder (PAC, corporation or individual), Bill, Topic, Committee. (Superseded 2026-12-20: four top-level nouns and hidden nouns; see "Reorganisation, 2026-12-20".)

**Five input relationships.** Everything else is derived by chaining these.

| Input | Meaning | Source |
|---|---|---|
| Legislator-Bill | Votes and sponsorship | Public record |
| Funder-Legislator | Donations | Public record |
| Legislator-Committee | Who sits where | Public record |
| Bill-Committee | Where a bill was referred and where it died | Public record |
| Bill-Topic | Pro or anti, with a reason | Labelled by the tool |

**Derived pairs.** Legislator × Topic is the position scorecard (votes + labels). Funder × Topic is what a funder is after (money + scorecards). Funder × Committee is committee-donor overlap (money + seats + industry tags). Others: Committee × Topic, Funder × Bill, Legislator × Legislator, Funder × Funder, Bill × Bill, Topic × Topic. Because they are all chains over the same inputs, one aggregation engine and one grid component should cover most of them.

**Views.** Three lenses over the same data, with chat as the front door:
- Profile: one entity in depth, with a panel for each other noun.
- Matrix: many entities compared; pick rows and columns.
- Canvas: drag entities into a graph. This is an advanced mode, not the default.
- Chat: talks to the data through an MCP server; every answer is one of the views above, pre-filtered.

**The voter's path.** Enter address → your legislators → this week's contested votes → "explain this vote" (what it did, who wanted it, how yours voted) → the evidence (roll call, filing, article).

**The user's original requirements.**
1. A chat interface backed by an MCP server over AI-prepared legislator data.
2. Automatic clustering of bills into topics that keeps updating year after year, so new topics appear on their own.
3. Scorecards generated from those topics, each indexed on a list of bills.
4. Legislator voting positions, and the funding network from corporations, PACs and individuals to legislators.
5. For each PAC or corporation, a plain-language description of what it is after that goes beyond its name, synthesized from selected news, plus how its funded legislators lean by topic.
6. A tracker in which bills are assigned to topics as pro or anti, each with a short plain-language reason.
7. A money network view where each funder has a summary of its positions and what its opponents say.
8. A legislator view where the user can choose which legislators, scores and funding to visualize.

**Design rules to keep.**
- Say "aligned with", not "influenced by". Donors mostly fund people who already agree with them, so correlation is not influence.
- Every topic is a neutral question with two named ends (see "Topics: questions, ends and the tree"). Each scorecard item records the bill, which vote stage counts, which end it moves toward and a weight.
- Topics get stable IDs with split and merge history, and scorecards are versioned, so re-clustering never silently changes past scores.
- Every claim about a named person or group links to its evidence. Users can dispute a label.

## Added after Phase 0: the record checklist, the gaps view, and other jurisdictions

These three are one idea. Phase 0 asked ten questions of Virginia's public data. Keep those questions as a permanent checklist, answer it per jurisdiction, and it does three jobs: it is the data behind the gaps view, it is the to-do list for adding a jurisdiction, and it decides which features a jurisdiction gets.

**The record checklist.** A fixed list of things the tool needs from a government's public record, each phrased as a question a clerk could answer (for example "Is each member's vote in subcommittee recorded?"). For each jurisdiction, body and span of years, each item has:
- a status: published as data; published but must be scraped; recorded but not reachable by program; not retained; not recorded at all; or not yet checked by us
- the office that holds the record
- what the tool cannot show because of it, with a count where one exists
- the evidence and the date checked
- the ask: one specific change that would close it

`FINDINGS.md` is the first filled-in copy, for Virginia. Start the checklist from its ten rows and split a row where chambers or years differ.

**The gaps view.** Two places.
- In context: wherever a view would be blank, show a gap marker that says why, in one sentence, and links to the checklist item. "No vote found by us: the Senate's published files show no subcommittee votes." A gap must look different from "absent", "abstained" and "unrelated".
- One page per jurisdiction, the **Transparency** tab (the user chose the name, 2026-12-23; built for Virginia from `governments/us-va/transparency.json`): the checklist as a report on the record itself. Lead with what a voter cannot find out, then the office, then the ask.

Rules for it:
- Separate three causes and never blur them: the government does not record it; the government records it but does not publish it usably; we have not reached it. The third is our gap, not theirs, and the page must say so.
- Say what the record shows, not why. "Not recorded", never "hidden".
- Where one body already does what another does not, say so. It is the strongest and fairest form of the ask. Example: the House publishes subcommittee votes by name; the Senate's published files show none.
- Every item links to evidence and can be corrected by the office concerned.
- Do not build anything that contacts officials. The page states the ask; sending it is the reader's choice.

Virginia items already known from Phase 0, as seeds:

| Gap | Cause | Effect |
|---|---|---|
| Senate subcommittee votes | Not found by us | No names on Senate subcommittee action |
| House bills left in committee with no vote | Not recorded | 78 of 441 such bills in 2026 have no named vote anywhere |
| Lobbying filings | Recorded; behind a CAPTCHA, free-text subject, kept five years | Cannot link a funder to a bill |
| Donor identity | No donor ID; employer uninformative for about half of individuals | Same donor under many spellings; industry unknown |
| Committee to legislator | No ID shared between Elections and LIS | Hand-built crosswalk |
| Code sections amended | File missing for 2025 and 2026 | Harder to trace a bill across years |
| Budget amendments after the request stage | No member named | Cannot say whose request survived |
| Candidate contributions before 2012 | Not in the bulk files | Money history starts in 2012 |
| LIS API | Personal use only | Not usable for a public tool; ours to raise with LIS |

**Other jurisdictions.** The tool will be extended to other states and to local governments. Do not build a second jurisdiction, or a framework for one, until Virginia works. Make these choices now so that adding one later is a new loader and a new checklist, not a rewrite:
- Every record carries a jurisdiction and a body. Use Open Civic Data division identifiers for jurisdictions instead of inventing a scheme (unverified: check they cover Virginia localities).
- One common schema for the five input relationships. Each jurisdiction gets a loader that writes into it. Virginia's quirks (action codes, vote ID shapes, file encodings) stay inside the Virginia loader. Everything derived reads only the common schema.
- Keep the source's own text beside every normalized value. Outcomes and vote stages get a short common list ("died in committee", "floor vote") plus the original wording.
- Read the five nouns broadly. A Legislator is any member of a voting body, including a county supervisor. A Bill is any measure voted on, including an ordinance. A Committee is any sub-body. Some bodies have no parties and no committees; nothing may assume either.
- Features switch on per jurisdiction from the checklist. A locality with no structured votes still gets a page: mostly gap markers and asks. That page is the product for that locality.
- People, funders and topics are not owned by a jurisdiction. A donor gives at state and county level; a supervisor becomes a delegate. The names table below handles this.
- Record each source's terms of use in the checklist. Virginia forbids redistributing its bulk files; others will differ.
- Look at existing work before writing loaders: Open States covers state legislatures in one schema, and many local governments publish through Legistar. Both unverified; Phase 0 could not read the Open States docs.

**Topics: questions, ends and the tree.** Decided by the user after the labelling test, where "pro" on a topic named "reproductive health" meant limiting access and read as the opposite.
- A topic is a neutral question with two named ends, for example "Access to abortion and contraception", with ends "expands or protects access" and "limits access". Neither end is the default.
- A bill label stores which end the bill moves toward, or "mixed", or "no direction", plus the two-sentence reason. Never store or show "pro" or "anti".
- The readable line is assembled from the topic's own wording ("HB 1234: limits access to abortion and contraception"), not written per bill.
- Word the ends as the legal change (expands, limits, requires, prohibits, raises, lowers), never as a goal.
- A topic must have one axis. A subject with several ("data centers": how many, who pays for the grid, what review is required) is a parent with one child topic per axis. Local, finer-grained topics sit below those.
- The Part B labels convert directly: for each test topic, "pro" is the end its proposition named and "anti" is the other. The design system's `pro` and `anti` colors become the two ends' colors and need renaming.

How axes are found. The original plan asked for automatic clustering and said no more. Proposed method, tried once on 2026 energy bills (results below the list):
1. Subjects: group bills by text similarity, seeded by the LIS subject index and Code titles where they exist. (The 2026 subject index has only 110 rows, so it cannot be the only seed.)
2. Axes: for each subject, a model reads the bills and proposes the questions on which bills pull in opposite directions, with both ends worded.
3. No keep rule (decided by the user, 2026-12-18): every topic is shown and every member is compared on it, even when all its bills sit at one end and every vote was lopsided. Whether a topic has bills at both ends or contested votes is information for filters on the page, added later if wanted, not a gate on the topic list. (Earlier wording, superseded: keep an axis only if bills sit at both ends or bills at one end drew contested votes.)
4. Use roll calls as a check, not as the source. If bills on one end of an axis draw unrelated voting coalitions, the axis is probably two axes. Do not derive axes from vote splits alone: that would define topics by party.
5. A person approves each topic's name and end wording before it is shown. It is an editorial claim.
6. Each session, assign new bills to existing topics first; cluster what is left over to propose new topics. Splits and merges keep the old IDs in history.

How many readers and raters. Decided by the user: one by default, and the agent asks first. (Superseded 2026-12-20: two by default; see "Reorganisation, 2026-12-20".)
- Before starting any run that proposes topics or assigns bills, the agent asks the user one question: one reader and rater, or more than one? It does not start until it has the answer for that run.
- With one: a single reader proposes the questions for a subject and a single rater assigns each bill. Assignments are shown as "one rater, unchecked" until a person has checked them.
- With more than one: readers and raters work independently and see none of each other's work. Agreed assignments stand as "agreed by N raters"; differences go to the user and show as unsettled until decided. Two runs of the same model agree more than they should, so agreement shows the wording can be applied consistently, not that it is right; a different model as one of the raters makes it mean more.
- Either way, a rater sees only the topic list and the bill's title and summary: no proposals, no scorecards, votes or sponsors.
- Either way, every batch includes control bills from outside the subject, and a person checks a sample. With one rater this sample is the only check there is.

First test, 2026 energy bills (270 bills plus 20 controls; files in `data/axes/energy/`, report in `results_report.txt`):
- Two independent model readers proposed nearly the same questions; they differed only on how finely to split two of them.
- Two independent model raters then gave 285 of 290 bills identical topic and end assignments, with no bill placed at opposite ends, and left all 20 controls unassigned. Both raters are the same model, so this shows the wording can be applied consistently, not that the assignments are right. No person has checked them.
- Only 5 of 27 candidate topics have at least two bills at each end. Most energy bills in a session pull one way; nobody files the opposite bill. The other end stays named but may be empty in a given session. (This led to a keep rule, later dropped: see step 3.)
- Roll calls cannot confirm a topic: any two contested votes in the set already line up strongly (0.73 House, 0.80 Senate). They can flag one. Two topics (costs recovered through rates; transmission line approval) show no alignment between end and vote, on three vote pairs each. Either those are cross-cutting questions or each is more than one question.
- Not tested: grouping all bills into subjects automatically (the subject was picked by keyword), and labelling from bill text where a summary says only that a figure is "amended".
- Known faults in the merged list: one catch-all topic (utility planning and reporting duties), and bill groups left without a topic (solar canopies over parking, agrivoltaics, on-bill upgrade programs, landlord utility billing).

Whole session, 2026 (run 2026-12-17/18, one reader and one rater per subject by the user's choice, nothing checked by a person):
- 2,076 bills beyond energy were sorted into 26 subjects, read and rated. With energy: 460 draft topics in 27 subjects, 1,940 assignments on 1,479 bills.
- Every assignment now says whether the topic is the bill's main purpose or a side provision. Side provisions (82) are listed and never counted in a member's score.
- 79 topics have bills at both ends; 259 have a contested floor vote on a counted bill. No topic is pruned for being one-sided (step 3).
- Method, prompts, outputs and the weak points are in `data/axes/session2026/method/RUN.md`.

**Subjects, decided by the user (2026-12-18):** a subject has many topics and a topic has exactly one subject. Where the same question was drafted under two subjects, one home subject is chosen and the copies are merged; each merge is the user's ruling.

**Directions across subjects (list approved by the user for testing, 2026-12-18; not yet run).** Besides its subject, a topic can carry direction tags that cut across subjects. One tag covers both ends: it names the direction and which side end A is on. A topic may have none or several. The 16 to test:
1. Rules on businesses: adds / removes. 2. Rules on individuals: adds / removes. 3. Rules on government itself: adds / removes.
4. Who decides: state / locality. 5. Who decides: agency discretion / fixed in statute. 6. Public spending: more / less.
7. Taxes: raises or ends a break / cuts or adds a break. 8. Criminal penalty: harsher / lighter. 9. Disclosure: more / less.
10. Eligibility for a benefit or right: more people / fewer. 11. Required / left optional.
12. Who bears a cost: tenant, patient, worker or customer / landlord, insurer, employer or utility (wording to be made plainer).
13. Technology: allowed until shown harmful / restricted until shown safe. 14. Expert authority: follows the expert body / leaves it to the individual or elected body.
15. Growth / preservation. 16. Protects licensed or established players / opens the field.
A direction is kept only if it has topics on both sides in several subjects and votes on one subject's tagged topics predict votes on another's. Ideology names (libertarian, conservative and so on) are never attached to a member; at most they are a lens a reader chooses. "Who is affected" as a separate label was considered and dropped by the user (direction 12 covers it). Other facets discussed, not built: bill outcome and how divided a roll call was (both computed, no labelling), bill size, stage within a subject.

**Names and IDs.** Every Legislator, Funder, Bill, Topic, Committee and district has a permanent ID. Names are labels in one table: ID, kind, name, in use from, in use to, jurisdiction, source. A rename adds a row and changes nothing else. This covers PAC versus sponsoring organization (the Funder is the organization), donor spellings, members who change chamber, renumbered committees and districts, and topic vocabulary that shifts ("data center", "high-load facility"). Deciding whether a new term is a rename or a change in meaning is a recorded, disputable ruling, not an automatic step.

Decided by the user:
- **Topics are shared across jurisdictions.** There is one set of topics. Local governments deal in finer-grained matters, so a topic may have a parent: a local topic ("allow data centers in a named zoning district") sits under a broader one ("permit more data center development"). A local vote counts toward its own topic and rolls up to the parent; a state bill is usually labelled at the broader level. Scope rulings may still differ by jurisdiction and are recorded per jurisdiction.
- **Gaps are published without waiting for review.** Showing what is missing is the point. Each gap still shows its cause, its evidence, the date checked and whether anyone has confirmed it, and stays open to correction. A gap we have not confirmed is published as "not found by us", not as "not recorded".
- **The checklist is a core list plus extras.** Every jurisdiction answers the core list (votes by name, where a measure died, who sits where, donations, address to district). Extras apply only where the thing exists, such as lobbying filings or budget amendments at state level. An extra that does not apply is marked "does not apply", which is not a gap.

## First slice and the front door (decided by the user)

The user changed the front door. Earlier text in this plan says the front door is an address; that is superseded.
- **Lead with topics.** The first screen lists topics. A topic shows its two ends, its bills, and how each chamber voted on them.
- **Then members.** From a topic, drill down to how each member voted on it; from a member, see their votes across topics.
- **"Find my legislator" is a pinpoint, not the entrance.** Entering an address highlights and pins the visitor's delegate and senator wherever members are shown.

**Look of the first slice, per the user:** the current page is a placeholder and the user finds it poor. Do not polish it. Once the data is in, redesign it properly with a design skill, taking inspiration from GitHub's interface.

**Languages, decided by the user:** Python for building the data only. Everything else, the server and the page included, is TypeScript.

First slice: the 2026 regular session and the energy topics only. SQLite database built by Python loaders, which also write the page's data as JSON files; a small TypeScript server serves those files and does the address lookup; the page is TypeScript with no framework yet. Floor votes on final passage only; committee votes, money, news and other sessions come later. Topics and assignments are shown as drafts with how they were made (for example "agreed by two raters, not checked by a person").

## Where things stand and next steps (2026-12-18, second update)

Built, in `app/` (see `app/README.md` to build and run):
- Topics for the whole 2026 session: 460 draft topics in 27 subjects, 1,940 assignments on 1,479 bills, each marked main or secondary. One reader and one rater; nothing checked by a person.
- Second rater (2026-12-19, the user's request): a blind second rater per subject on the one-rater placements. 1,552 of
  1,605 agreed (96.7%); all 86 differences ruled by the user (10 opposite ends and 51 one-rater-only by accepting the
  agent's suggestions; 25 main-or-secondary splits by rule: secondary). Now 1,836 placements on 1,487 bills: 1,741
  agreed by two raters, 78 ruled by the user, 17 energy placements still one rater. Same model for both raters; no
  person has checked a sample (`data/axes/session2026/second_rater/`, `handcheck.csv`). Note: the database holds only
  bills with a placement; bills on no topic, and their votes, are not loaded.
- Votes: 1,527 final passage roll calls and 3,350 committee and subcommittee roll calls.
- Bill outcome for every assigned bill, from its history lines: became law 664, died in committee 396, continued then left in committee 262, incorporated 72, vetoed 28, withdrawn by its patron 21, stricken from the docket 17, died in conference 12, defeated on the floor 7. Agrees with Bills.csv's own Approved, Vetoed and Failed flags on all 1,479. Shown under each bill on the topic page, with the line it came from.
- How divided each roll call was, from members' parties: near-unanimous (the existing 10% rule), party-line (each party at least 90% one way, opposite ways), split across parties. Final passage: 759, 493, 275. Shown beside every tally. The 90% cut-off is the agent's choice, not yet the user's.
- Campaign money: itemised contributions, 2024-01 to 2026-12, for all 148 members; a page per funder. The Department of Elections bulk site refuses the cloud session (403), so the user fetches and builds on their own computer; rebuilt there on 2026-12-18 from a fresh download with the same totals, and the Schedule G self-check passes on all 129 July 2025 reports. The LIS build takes parties from `data/money/member_party.csv`.
- Find-my-legislator by address. The topic page was looked at in a headless browser (no errors); the look is still a placeholder.

Done on 2026-12-18, waiting on the user:
- Directions: 562 tags on 423 topics, one rater by the user's choice (`data/axes/directions/METHOD.md`). Against the votes, D01, D03, D10 and D12 line up across subjects only through party: within each party the correlation is near zero. D02 and D09 point opposite ways in different subjects. The rest have too few votes. Ruling needed: may "votes predict votes" include party? Hand-check: `data/axes/directions/handcheck_60.csv`.
- Directions, second run (2026-12-19; the user: put them on the site, all 16, two raters on the 411 live topics): 432 tags both raters agreed on, 368 topics (`data/axes/directions/two_raters/README.md`). Same vote-test result. On the site: all 16; the user approved the wording of D01, D03, D10, D12, then of the other 12 (`data/axes/directions/wording_approved.csv`).
- Keep rule: dropped by the user. All 460 topics stay and all are compared; one-sided or lopsided topics can be filtered on the page later.
- Questions drafted under two subjects (2026-12-19): the user agreed to merging; two blind raters agreed on 44 merges, which the build applies (460 topics become 416, `data/axes/session2026/review/README.md`). 145 pairs stay apart. 9 disagreements wait for the user in `review/topic_merge_disagreements.csv`.

Next, in order. Items marked (ask) need the user's answer before they start.
1. Act on the two rulings above once given.
2. Funder merges: done (2026-12-19). The search starts from every funder; all 2,266 listed pairs are ruled (the user's own rulings, one rater's suggestions the user accepted, and group rulings on the unsure ones); 1,234 ids merge, leaving 16,648 funders (`data/money/METHOD.md`). Same-name people (2026-12-19): two raters judged the 146 still apart by how distinctive the name is; 72 now joined, 74 stay apart (51 agreed different, 23 split). PAC and parent (user, 2026-12-19): when the names are very similar they are one funder, and the funder keeps a list of what was merged into it (`merged_from` on its page data: each name with its own kind and dollars; `funder_merge` in the database). When the names are very different, they stay separate funders.
3. Use outcome and division in the views: the "contested votes only" view is written up below ("Contested votes only: design"), not built, by the user's choice (2026-12-19). Then the "where bills die" view.
4. Later: bill size, stages inside the subjects that have them, lobbying data, the redesign (GitHub as inspiration).

For the user, at any time:
- Look at the app in a browser and say what is broken.
- Hand-checks: `data/axes/session2026/final/handcheck_60.csv` (the most useful), `data/axes/directions/handcheck_60.csv`, `data/axes/energy/final/handcheck_40.csv`, `data/money/handcheck_funders.csv`, `data/partB/handcheck_50.csv`.
- Approve or reword topic names and ends before anything is published.
- Rule on whether a Yes on "continue to next session" in committee counts as a vote against the bill (it does today).

## Features

| Feature | Status | Notes |
|---|---|---|
| Record gaps view | Planned, important | What the public record does not show, why, which office holds it, and the ask; see the section above |
| Where bills die | Planned | Most bills die in committee or subcommittee; show where and, if recorded, who |
| Contested votes only | Designed, not built | See "Contested votes only: design"; cut-off not yet chosen |
| Committee-donor overlap | Planned, important | Donors from industries regulated by a legislator's committees |
| Budget amendments | Planned | Which member asked for which money, and what survived |
| Zombie bills | Planned | Same bill reintroduced across years; see method below |
| Said versus did | Future, very important | Statements compared with votes |
| Opposition and social media views | Future | |
| Explain this vote, stage flips, match to my views | Undecided | Suggested but not confirmed by the user |
| Surprise-vote feed, bill text ancestry | Dropped for now | |

**Zombie bills method.** Do not compare every pair. First find candidates cheaply: bills amending the same Code sections, plus a nearest-neighbor lookup on text embeddings. Then confirm only those candidates with text alignment or a model. Companion bills and bills carried over to the next session are near-free matches. The open question is the definition of "the same bill", not the compute.

## Open questions for the user

- Decided for now: this is the user's personal project, maintained by the user. Revisit if it becomes a nonprofit or a product, since source terms differ by use.

Decided by the user after Phase 0:
- **LIS: use the bulk data files, not the API.** The files are approved for a public database and need no key. The API's terms say "only personal use is authorized"; ask LIS only if something is needed that the files lack.
- **A production news pipeline is acceptable.** Keep to short quotes, attribute every claim to its outlet and link the article.
- **Do not go through VPAP.** Donor de-duplication and industry tagging are ours to build, and lobbying data comes from the Ethics Council or not at all. The rule against scraping vpap.org stands. (Lifted by the user, 2026-12-25: see the end.)

## Reference

Whiteboard with the diagram, the pairs table and the feature list: https://claude.ai/artifact/5yKPJVcDz5fNuytPaMu8Qs
## Contested votes only: design (written 2026-12-19, not built)

Why: about half of all floor votes are near-unanimous (final passage, 2026: 759 near-unanimous, 493 party-line,
275 cross-party). A list that shows them all buries the votes where members split, and a member's record looks
like agreement with everyone.

What the data already has: every roll call carries `division` (near-unanimous, party-line, cross-party) and the
yea/nay counts; every bill carries its outcome. Nothing new needs to be built in the data.

The view:
- A switch on the topic page and on a member's voting record: "Contested votes only". When on, near-unanimous roll
  calls are hidden.
- Never hide silently: the page says how many were hidden ("41 near-unanimous votes hidden; show them").
- Bills with no contested vote stay listed with their outcome, folded into a single line ("12 bills passed or
  failed without a contested vote"). A bill does not disappear from its topic.
- Committee and subcommittee votes follow the same rule, roll call by roll call.
- The division label stays beside each tally either way, so "party-line" and "cross-party" are visible.

Definition: near-unanimous means the smaller side is under 10% of yeas plus nays. Abstaining and not voting are
left out of the count. This is the rule used throughout so far.

Decisions for the user before it is built:
1. The cut-off: 10% (today's rule), or another number.
2. On or off by default. The earlier plan said on.
3. Whether agreement scores between members (and member-to-topic placement) count only contested votes, or all
   votes with the switch only changing what is listed. Counting near-unanimous votes makes every pair of members
   look alike; leaving them out changes every score, so it is a ruling on how members are compared.
   DECIDED (user, 2026-12-19: "count all"): scores and tallies count every vote, near-unanimous ones included; a
   contested-only switch, if built, changes only what is listed.
4. Whether the party-line cut-off (each party at least 90% one way) is fine as it is (the agent's choice, not yet
   the user's).
   DECIDED (user, 2026-12-19): no cut-off on the page. Each tally shows the exact split by party ("65-32 (Democrats
   62-0, Republicans 3-32)") in place of the near-unanimous / party-line / cross-party word. The division column stays
   in the database for analysis (the direction test) and is not shown.

## Reorganisation, 2026-12-19 (agreed by the user: "I agree with all of these. Go do it.")

Why: topics were drafted one subject at a time, so the same question was written twice and cleaned up after. Each
topic had exactly one subject, so a question that belongs to two subjects (a firearms sales tax) forced a choice.
There was no way to say one topic is a narrower case of another. And every kind of ruling (funder merges, topic
merges, directions, hand-checks) had its own file and code.

What changed. The rule that a topic is a neutral question with two named ends is unchanged.
1. **The ledger** (`data/ledger/rulings.csv`, `raters/ledger.py`): every identity and relationship ruling for every
   kind of entity (funder, topic, person, committee) in one dated, append-only table. Relations: same, different,
   narrower, rename. Each row records who decided (the user, the user accepting one rater, two raters agreeing,
   the agent) and the decision as written. The latest row about a pair wins; earlier rows stay. Builds read only
   the ledger. One generic check catches contradictions for every entity: a "different" pair joined by "same"
   rulings; a topic with two parents, a loop, or a tree deeper than three levels. The review files stay the place
   to rule: decisions written there are added to the ledger at the next build. Migrated 2026-12-19: 2,278 funder
   rows (a changed decision is two rows, the earlier first) and 49 topic merges.
2. **Subjects are tags** (`topic_subject` table): a topic carries every subject it was drafted under, plus those of
   topics folded into it. Subjects are for browsing; they never decide anything. 48 topics now carry two or more.
   The 5 pairs both raters called the same but homed in different subjects merged (the kept topic is the one with
   more bills); with tags, the home no longer matters.
3. **The topic tree** (ledger relation "narrower", `topic_parent` table): a topic can be a narrower case of one
   broader topic, at most three levels. A bill sits on the most specific topic that fits and counts toward the
   broader ones. The broader topic's page lists the narrower topics' bills, with "via", and its matrix counts them.
   Member pages still list bills under the topic they were placed on. First run: two raters on 124 candidate pairs
   (`data/axes/session2026/review/tree/`); `raters/topic_tree.py apply` adds the agreed ones to the ledger.
4. **The registry** (`data/registry/topics.json`, `raters/topic_registry.py`): one list of topics for every
   jurisdiction and session, each with a permanent id, only ever added to. Folded topics stay with status
   "merged" and merged_into. The build reads topic definitions from it (and checks that it agrees with the
   ledger) and the session's bill placements from `data/axes/session2026/final/assignments.csv`. Before a new
   session or state gets new topic ids, `topic_registry.py nearest` lists the nearest existing topics for each
   proposal, and a rater run decides: same (bills go to the existing topic), narrower or broader (joins the tree),
   or new (gets an id).
5. **One rater pipeline** (`raters/raters.py`): a run is a spec (input, what a rater sees, fields and allowed
   values, how many raters, an optional blind test of items the user already decided) kept with its results.
   `prep` gives neutral item ids and one filled prompt per rater; `final` checks every file, writes agreed.csv,
   disagreements.csv (for the user), blind_test.csv, handcheck.csv (30 agreed items with an empty column for the
   user) and summary.json. The earlier one-off scripts (`directions.py`, `funder_pairs.py`, `topic_overlaps.py`)
   stay as the record of their runs; new runs use this tool.

Not done, by design: placing parts of bills (provisions) instead of whole bills waits until the rest proves itself.
Weak points: candidate pairs for the tree were only those already flagged (the overlap review, and pairs in one
subject sharing two or more main bills); nested pairs that share no bill were not looked for. Agreement between two
raters is not an accuracy rate. The hand-check files are what would measure it.

## Reorganisation, 2026-12-20 (the decisions are the user's; the file layout and the order of work were the agent's proposal, agreed by the user the same day)

Why: the five-by-five grid had a whole row (Committee) with nothing in it and a Funder side that stops at "who they
gave to". Raw downloads (640 MB), the database (37 MB) and the page data live only on the user's computer, and the
one public copy of the page data is overwritten at every upload, so a source that closes takes its past with it.
Scripts for fetching, processing, rating and building sit together in `scripts/` and `app/`.

### Decided by the user

1. **Four top-level nouns:** Politician, Funder, Bill, Topic. The grid is four by four (10 distinct pairs). (Superseded 2026-12-22: Bill sits under Topic, so three nouns and a three-by-three grid; see `AGENTS.md`.)
   "Politician" replaces "Legislator": anyone who holds or runs for an elected office, candidates who lost included.
2. **Hidden nouns:** Committee, Industry, Office, Election, Law, News. A hidden noun has its own table, permanent ids and
   rows in the names table. It links top-level nouns and can be filtered and sorted on, but it is never a row or
   column of the grid. Agency and Award are skipped for now.
3. **More people, and the list of offices is researched first.** Everyone who has to be voted in and everyone who can
   take campaign money is tracked. For each government an agent first works out which offices those are, with its
   sources, and the user agrees the list before anyone is loaded. Nobody assumes the list: one state elects a
   comptroller, another does not.
4. **News** is tracked for each person and for each PAC.
5. **Every PAC is found and labelled with AI**, and carries an industry, so PACs can be sorted by industry.
6. **Shared lists.** One topic registry for every government (already so) and one industry list.
7. **Two raters is the default, and the agent still asks before each run.** This replaces "one by default" above. Superseded 2026-12-23 by the user: always two (one for logos), without asking.
8. **What is published.** Raw downloads never. The processed tables and the page data are. The code is open source.
   Each government's terms decide what may be published from its record.
9. **Decisions through a small page.** When the user has rulings to make, the agent serves a page, the answers are
   stored as they are given, and the agent picks them up.
10. **How money is spent** is tracked, meaning campaign spending (confirmed by the user): what each politician's
    committee and each PAC pays out, to whom and for what. Government budget spending stays with Award, skipped for now.

### The pipeline in three stages

| Stage | What it is | Made by | Kept where |
|---|---|---|---|
| 1. Raw | Files exactly as the government serves them | fetch scripts, one set per government | private; never published |
| 2. Standard tables | The facts in one schema for every government, with the holes still open (which names are one funder, what industry, which topic and end) | normalize scripts, one set per government | published as dated snapshots |
| 3. Page data | Standard tables with the holes filled from the rulings | shared build code | published; rebuilt at will |

The holes are filled by rulings: two raters where a model can judge, the user where they differ or where the ruling
moves many records. Rulings are kept apart from stage 2, so a snapshot from 2026 can be rebuilt with 2028's rulings.
Stage 2 does not exist as a separate thing today: `governments/us-va/normalize/build_db.py` reads raw files and rulings in one step.

### Files

```
goal/           what to fill, in plain words: the nouns, the grid, the standard tables, the record checklist
governments/    one folder per government; the only government-specific code
  us-va/
    record.md     sources, terms of use, checklist answers, gaps, retrieval dates
    fetch/        download the raw files
    normalize/    raw files -> standard tables
    raw/          not in git
raters/         prompts and the pipeline (raters.py, ledger.py), shared by every government
rulings/        the ledger, the topic and industry registries, and every run: spec, inputs, outputs, hand-check
build/          shared: standard tables + rulings -> database and page data
app/            the server and the page
catalog.json    every published snapshot: government, date, address, checksum
```

Done on 2026-12-20, behaviour unchanged (full rebuild and every test pass): Virginia's fetch scripts in
`governments/us-va/fetch/`, its loaders (`build_db.py`, `build_money.py`, `money_load.py` and the two Phase 0 helpers
they import) in `governments/us-va/normalize/`, the rater pipeline, ledger and decision questions in `raters/`, the
page-data steps in `build/`; `goal/README.md`, `governments/us-va/record.md` and an empty `catalog.json`. What did
not move, and why:
- `data/` stays where it is for now, rulings included. The ledger's 2,876 rows and every rater run record the paths
  they came from; moving the folders would rewrite that history. New rulings may start in `rulings/` once step 2
  defines the snapshot.
- Raw files stay in `data/samples/` (git-ignored): moving them in git would not move them on the user's computer.
- `scripts/` keeps Phase 0's one-off scripts as the method behind FINDINGS.md.
- `build/` still imports Virginia's `build_db.py` for paths; step 2 ends that.

Step 2, first part (2026-12-20): `build/snapshot.py make us-va 2026-12-20` writes the standard tables (12 tables,
273,281 rows, about 2.7 MB) with a manifest of sources, terms, the git commit and the checksums of the 126 raw files.
Rulings are left out; gifts carry `donor_id`, the donor before any merge. `publish` uploads it as the release
`snapshot-us-va-2026-12-20` and adds it to `catalog.json`; that upload is the user's step. Still to do: the build
reading a snapshot instead of the raw files, so someone without the raw files can rebuild.

Step 5, first part (2026-12-20): `governments/us-va/normalize/build_politicians.py` loads Office (143 seats),
Election (289) and Politician (608 people, 634 candidacies) from the candidate committees for the five agreed
offices, 2024 to 2026; 142 of the 148 members are linked through their own committees. The site has a Politicians
page. Still to do: who won (results are not in the filings; the Department of Elections publishes them), the money of
candidates who are not members, the governor's actions on bills, and a rater pass on 7 groups that may be one person
under two ids (Ghazala Hashmi's member and Lieutenant Governor committees, for one).

Step 5, results (2026-12-20): `governments/us-va/fetch/results_fetch.py` takes the official results of all 32
elections on the Department of Elections results site (2023 primaries to the 2026 November general; no robots.txt).
`build_politicians.py` now keeps one candidacy per committee per election cycle (the first version kept only a
committee's latest cycle and lost most 2025 runs), fills a blank office or district from the member or the
committee's other reports, adds everyone on an official ballot with no committee in our filings (2023 candidates,
mostly), and sets each candidacy's result: 677 politicians, 1,276 candidacies; all 100 House seats of 2025 have a
winner, 99 of them members (Elizabeth Bennett-Parker holds a House and a Senate member id, a merge for the user).
The 2023 primaries carry no winner flag; there the most votes wins, recorded as such. 347 candidacies opened a
committee but appear on no ballot for that seat and year ("not on a ballot found by us"); 347 are for elections not
held yet. Office research fixed: "State House", "Hosue of Delegates" are Delegate, and "0.00", "N/A" name no office.
The robots.txt question (the campaign finance host disallows every crawler) went to the decision page,
data/decide/2026-12-20-robots/. The user, 2026-12-20: "robots.txt is indeed a refusal"; a site naming AI agents is
refused as well; non-members "should show money", to be filtered on the site later. Their asks to pretend to be a
person or another client were declined (AGENTS.md: never pretend to be a browser). Every Department of Elections host
that serves campaign finance disallows automated fetching (apps, cfreports; www disallows *.csv), so where the money
data comes from next went to the user (data/decide/2026-12-20-money-source/, left unanswered). The user then set the
rule now in AGENTS.md: files a government agency publishes for public download may be fetched despite robots.txt,
under our real client name, once per update, one request a second, never pretending to be a person or a browser. The governor's bill actions (2026-12-20): `governor_action` holds 893 acts from the LIS history (671 approvals with
their chapter, 28 vetoes, 106 recommended amendments, 88 recommended substitutes), each tied to the governor in office
that day (all are Abigail Spanberger's, who took office 2026-01-17); bill pages show them. Only the 1,487 bills placed on
a topic are in the bill table, so 456 approved bills outside it carry none.

Non-members' money (2026-12-20; the user: they "should show money", filtering on the site later): `build_money.py`
now loads every candidate committee for the five offices, 488 beyond members' 155: 424,701 gifts ($259.8M), 114,905
payments, 113,312 funder groups, 617 politicians with a money file and a politician page. Funder pages list gifts to
candidates who are not members apart from the members they funded; the money web stays members only. The ids of
individual donors are now kept in a register (data/money/private/, out of git: it holds ZIP codes), seeded from the
members-only ids, so no id moves as gifts are added: all 60,157 gifts in the published snapshot keep their donor id,
and the 1,553 merge rulings still apply. Possible same-funder pairs grew from 2,266 to 17,229 (10,778 of them the same
name at a different ZIP code): the queue for the two-rater merge run. The text filter now also removes street
addresses and "VA 24112" typed into names and purposes (a non-member's committee typed a vendor's address).

Rules that keep it sane:
- A government's folder may only turn its sources into the standard tables. Anything after that is shared code.
  Adding a government is adding one folder.
- Folder names are the short form of the Open Civic Data id (`us-va`, `us`, `us-va-richmond`); `record.md` holds
  the full id.
- A rater prompt is written once per kind of judgment, for every government. A government may add a short note of
  local terms that is given to the rater with the prompt.
- `rulings/` is the only part that cannot be regenerated, so all of it stays in git.

### What is shared, and how

| Thing | Public | Where |
|---|---|---|
| Code, prompts, goal, each government's record | Yes | git |
| Rulings and every rater run | Yes | git |
| Standard tables | Yes | one dated release per snapshot (`us-va/2026-12-19`), never overwritten, listed in `catalog.json` |
| Page data | Yes | the `data` release Cloudflare reads stays as "latest"; each upload also keeps a dated copy |
| Raw downloads | No | a private backup; the snapshot's manifest lists each raw file's checksum, so a person holding the same file can show it matches |

A snapshot is plain compressed tables plus a manifest: source addresses, retrieval dates, raw checksums, the git
commit, and the terms it is published under. It holds no original file, no street address, phone number or email.
Building starts from a snapshot named in `catalog.json`; fetching is only for making a new snapshot.
Start with GitHub Releases (in use, no new account). A permanent archive (Zenodo) and Cloudflare R2 are later
steps that need the user to open accounts.

### The new pieces

**Committee (hidden).** 25 committees, 71 subcommittees and 1,041 seats are already downloaded and unused. Give each
committee an id and names rows, load the seats, and link a bill to every committee it was referred to, not only
those where it got a named vote.

**Politicians, Office and Election (hidden).** An Office is a seat that someone holds for a term: Delegate for the
12th district, Governor. An Election is one contest for one office, with its candidates and result. A politician
runs in elections and holds offices over time. The offices are found first (decision 3). For Virginia the starting
evidence is the Elections files themselves: every committee's report names the office sought, typed by hand, in 194
spellings across 2024 to 2026 ("Member, House Of Delegates", "House of Delegate", "HD"). Besides the General
Assembly they name Governor and Lieutenant Governor, and local offices in large numbers: school board, board of
supervisors, city and town council, sheriff, Commonwealth's attorney, treasurer, commissioner of revenue, clerk of
court, mayor. The research turns those spellings into one list of offices, checks it against the state's own list of
elected offices, and says which have a public record of votes and which only of money. Money for every one of them
comes through the same Elections files as the members'. The governor's signing, amending and vetoing of bills come from the bill history
already on disk (28 vetoes in 2026). Cells that cannot apply (the attorney general has no bill votes) are marked
"does not apply", which is not a gap.

**Spending.** Not a new noun: a payment runs from a campaign committee or PAC to a payee, the mirror of a donation.
Phase 0 found it feasible (`data/findings/money.md`, "Update: expenditures"): every itemised payment in Schedule D has
a payee, date, amount and purpose, and the lines add up to each report's own total to the cent. Three holes for
raters and rules: the purpose is free text, so any category (advertising, staff, consultants, gifts to other
committees) is our labelling; payees have no id and 13% of repeat payees are spelled more than one way; nothing flags
a payee as a committee, though about 31% of dollars go to other committees. Those transfers are the useful part: they
show money passing from one PAC through another to a candidate. Payees share the funders' id pool, so an organisation
that both gives and is paid is one entity. The monthly folders on disk hold only Report.csv and ScheduleA.csv, so
Schedule D has to be fetched (same approved site).

**Industry (hidden) and PAC labels.** Of 15,277 funders today, 803 are political committees and 1,500 are businesses
or organisations; both kinds rest on name words and a flag, checked by nobody. For each, raters decide: what it is,
the organisation behind it, and its industry. Party, caucus and candidate committees get a kind and no industry.
Cause groups (gun rights, abortion rights) get the cause as their industry. The industry list is made the way topics
are: readers propose it from the funders themselves, the user approves the names, then raters tag. Individuals come
last: Phase 0 found the employer field uninformative for about half of them.

**News (hidden).** An article is its outlet, date, address and headline; a mention
links it to a person or a funder and says whether it is about a named bill or policy. No article text is kept, only
short quotes, each attributed and linked. Phase 0 on ten PACs: 60 usable articles, between 0 and 10 each, and news
names the sponsoring organisation, not the PAC, so the PAC labels above come first. Raters judge whether an article
is about this entity and not a namesake.

**The decision page.** One page in the local server that shows any review file the rater pipeline writes
(disagreements, hand-checks), one item at a time with the allowed answers, and saves each answer into that file's
empty column as it is given. The ledger already reads those files at the next build, so nothing else changes.
"Submit" writes a marker file: an agent with the session open is waiting on it, and otherwise the user says "done"
and the agent reads the file. It listens on the user's own computer only and is never deployed.

### Order of work

Each step ends with something the user can check. Nothing here adds a second government.
1. **Move the files** into the layout above with no change in behaviour: the tests pass, the page is unchanged, and
   `.gitignore` still keeps every raw and LIS file out of git.
2. **Split the build at the standard tables** and publish the first Virginia snapshot, with `catalog.json` and a
   private backup of the raw files.
3. **Committee** as a hidden noun, from data on disk.
4. **The decision page**, tried first on the review files that are already waiting.
5. **Offices, then politicians:** research the list of elected offices (ask), then load Office and Election, the
   officials and candidates for the offices agreed, their money, and the governor's actions on bills.
6. **Spending:** fetch Schedule D, load payments, match payees that are committees, propose the categories (ask).
   Done 2026-12-21. The user approved 15 categories, then added a 16th, Loan repayments. Two raters placed all 12,667
   purposes and agreed on 12,244 (99.1% of dollars). The user ruled the 37 splits of $5,000 or more. The 386 smaller
   splits are Unclear, marked "raters disagreed". The user left that question unanswered, so this is the default
   stated on the page. The user marked all 30 hand-checked agreed placements right. Method: data/money/METHOD.md.
7. **Industry and PAC labels:** propose the list (ask), then tag the 803 committees, then the 1,500 organisations.
   2026-12-21: the user approved a 24-entry list (`data/registry/industries.json`). Tier 1 (548 largest funders) gave
   244 evidenced tags (170 memory-only tags held). Then a full two-rater evidence and description pass ran over all
   2,774 PACs and organisations (`data/money/industry/describe/` on Opus; `check/` on Opus 32 / Haiku 43 / Antigravity
   Flash 18 batches; registry leads + Virginia PAC donors + web search). Result (`described.csv`, `assignments.csv`):
   1,970 evidenced industry tags published ($117.2M, 90.8% of PAC/org dollars: 465/548 tier 1, 1,505/2,226 tier 2) and
   804 verified descriptions. 136 larger conflicts (>= $5,000, 96% of conflict dollars) and a 30-item random hand check
   are queued on `data/decide/2026-12-21/` for the user's review. Method and weak points: `data/money/METHOD.md`.
8. **News** for people and PACs (built 2026-12-21, waiting on user review): fetched from Cardinal News, VPM, WRIC and
   Virginia Business (`data/news/us-va/SOURCES.md`; 22,335 candidate mentions in 12,646 articles for 537 of 1,228
   entities). Two blind raters (Sonnet, no web) judged the top 10 candidates per entity (3,350): 3,121 agreed, 229
   split; 2,552 mentions for 440 entities built into `news_article`, `news_mention` and `news.json` (shown on member,
   politician and funder pages). Splits (229), a 30-item hand check, and outlet/coverage rules are on
   `data/decide/2026-12-21/`.
9. **Law and the archive** (built 2026-12-21 except 2026 links and Zenodo toggle): 33,139 Code of Virginia sections and
   135,712 history citations loaded (`law`, `law_change`, `bill_law`; 86% match with LIS's 2024 file; 2026 links not
   published yet, shown as "Not found by us yet"). `LICENSE` (MIT), `LICENSE-DATA.md` (CC BY 4.0) and `.zenodo.json`
   added; Zenodo toggle and LIS API key choice are on `data/decide/2026-12-21/`.

### Still to decide (the agent's recommendation first)

1. **A query service.** Not now: pages stay static files, one folder per government. Revisit when search across
   every donor or the chat needs it (the agent's recommendation, 2026-12-20).

Decided since (the user, 2026-12-20):
- **Each government is analysed on its own.** The reader picks one government: the federal government, Virginia's
  state government, Fairfax County. Virginia's state government is the General Assembly plus the statewide offices.
  The local offices named in Virginia's Elections files belong to their own local governments and wait until that
  government is added. What stays shared is what was already shared: the topic and industry lists, and the ids of
  people and funders, so a donor or a politician seen in two governments is one entity.
- **Governments nest, and the nesting is recorded.** Each government's `record.md` names its parent: Fairfax County
  is in Virginia, Virginia is in the United States. The Open Civic Data id already spells this out
  (`country:us/state:va/county:fairfax`), and the folder name follows it. The analysis stays one government at a
  time; the parent link is for finding one's way between them and for rolling a local topic up to its broader one.
- **Raters may search the web** (the user: "can we provide the raters with web access?"). They had none because the
  earlier prompts said so, to keep a rater to the item in front of it. Search is for facts about what an
  organisation is; a rater still sees no earlier ruling and nothing of the other rater. vpap.org is
  allowed for this (the user, later the same day: "You can search vpap.org as well, that shouldn't be barred"); what
  stays barred is crawling it or loading data from it in bulk. Each decision that rests on a search records the page
  that settled it. A rater judging a bill's topic or end
  still sees only the topic list and the bill.
- **The decision page is built, and runs on the user's computer** (the user: "Can it just be a local website that
  the agent launches and listens to? That way, we can also store some basic templates for how we prepare that
  site"). `app/src/decide.ts` serves it on 127.0.0.1; an agent writes the questions as files, starts it in the
  background, and is told when the user presses "I am done", because the server then exits. Answers land in a file
  beside the run. The templates are in `app/decide/`: the page, a `README.md` on how to ask and the format of a
  question file, and an example. A first version was a page in the user's Claude account; the local one replaced it
  the same day.
- **The naming rule is the user's now** (2026-12-20: "I agree with that naming rule ... make sure that the merged
  identifier still maps back to the PAC"): a funder is shown under its organisation's name unless nearly all the
  money came under PAC spellings. Every PAC folded into a funder stays listed on it with its own name, kind and
  dollars (`merged_from`, `funder_merge`; checked in `governments/us-va/normalize/test_money.py`).
- **Licences.** MIT for the code. CC BY 4.0 for what this project makes (labels, rulings, topic wording). Each
  government's own terms for its facts, recorded in `record.md`. No licence file has been added yet.
- **The naming rule, final form** (the user on the decision page, 2026-12-20: "always the organization. Just make
  sure the children organizations are recorded. Also, if the PAC is in the name and is the parent organization,
  definitely still record it as such."): the organisation's name, whatever share came under the PAC; the PAC's own
  name only when the PAC is itself the organisation. This replaces "nearly all" above.
- **Several governments in the app, one at a time** (the user, 2026-12-20: "the current, money bill, that whole view
  that we have right now is just the view for one government. And you should only be able to see one of them";
  "make sure that we don't fetch a jurisdiction's data unless we need it"). The site opens on a list of governments
  (`app/static/governments.json`); `#/<government>/...` is one government's pages; page data lives in
  `app/static/data/<government>/` and only the open government's folder is downloaded. Links made before this, all
  Virginia's, are sent to `#/us-va/...`.
- **Star, list and download a government, as on GitHub** (the user, 2026-12-20). Stars and lists are kept in the
  reader's browser (there are no accounts, so they do not follow a reader to another device). Starring is
  per-government; filing one in a list stars it, and unstarring takes it out of every list. Download is one
  `.tar.gz` per government from the `data` release (`npm run publish-data` makes `data-<government>.tar.gz`); for
  now it holds the page data, and later the dated standard tables.
- **Answers on the decision page, 2026-12-20** (`data/decide/2026-12-20-virginia/answers.json`):
  - Virginia's state government has five offices whose holders and candidates are Politicians: Governor, Lieutenant
    Governor, Attorney General, Senator, Delegate (evidence: `governments/us-va/normalize/offices_research.py`, `data/offices/us-va/`).
    Local offices belong to the local governments.
  - 2026-12-22, New Money (the user: "leaving out non members is fine, but govennor, AG, etc, should be tracked in the
    new money"): it shows the sitting members and whoever was elected Governor, Lieutenant Governor or Attorney General.
    Candidates who lost go in a different view (the user, later that day); today that is the Politicians page. People who ran for the legislature and hold no seat, and local candidates, are left out of it.
  - 2026-12-22, Who funds whom (the user: "I would like you to try these, new tab please"): New Money was found clunky, so a second trial tab opens on blocks sized by dollars, shows one name at a time on two arcs, and maps politicians by shared donors. The older money tabs stay until the user picks.
  - 2026-12-22, New Money rebuilt to the user's design: no lines or Sankey; donors are bubbles that open from kind to donor; every politician always shown, sorted by default by what the pointed-at donor gave them (or by name); the bubbles it paid glow; "show more" at every level of donors, never for politicians; a motion library for the moves (the user asked for one, so Motion is a dependency).
  - 2026-12-22, New Money (the user): party colour runs red to purple to blue, never grey in the middle; a kind of donor must look different from one donor (inner ring and a plus); clicking a donor or a politician opens the profile at once.
  - 2026-12-22, every donor is counted in its own kind (the user: "I agree with this"): "All other donors" was only a leftover of publishing files for each politician's 25 largest. Every group is now named and sorted by its label; a person is named when among some politician's 25 largest or giving $25,000 or more in all (the agent's choice of line), and the rest are one total inside People.
  - 2026-12-22, New Money, which way the money goes (the user: a glow alone was unclear): amber is money out, teal is money in; every lit bubble says Giving, Gave or Received; no moving dots and no donor counts on bubbles (the user, after trying both). Direct payments only.
  - 2026-12-22, New Money, what a bubble's size means (agreed with the user, "yup this is good"):
    - A donor is sized by its own payments, one step only; a switch picks all giving, to politicians, to groups (PACs and parties) or received. Bubbles are never added up: a gift to a PAC and the PAC's gift to a candidate are both real payments.
    - Not in the size: ballot measures (the user: "let's keep it out"; shown as their own line), a donor paying its own PAC or a member of its own family, and, for a kind of donor, what its donors paid each other. Gifts through ActBlue Virginia are left out too (the agent's call): it passed on $63.5M of $63.6M and campaigns report the original donor, so they would count twice.
    - People who ran and lost since 2024 are shown at the bottom, 20 until the reader asks for all; a switch shows winners only. This replaces "people who lost are not shown" on this page; Who funds whom still shows winners only. Others not in office have no face: their money is "other campaigns".
    - Ghazala Hashmi and Aaron Rouse are one person each across their Senate and Lieutenant Governor campaigns (ledger rulings 3259 and 3260; `data/money/confirmed_committees.csv`).
  - 2026-12-22, four tabs (the user): the old Money web, Who funds whom, Money paths and Funders are deleted; New Money is now the Money web and the opening page; Members and Politicians are one tab, Politicians, which shows who is in office by default and the defeated on request (an "Everyone" choice keeps those who left or only filed; the agent's addition). What only the deleted pages showed moved into the profiles: every payment with its filing, spending totals, spellings, and how the members a donor funded voted. Gone: the routes between two names, the map of shared donors, and the plain table of funders. Entries above that name the old tabs are history.
  - 2026-12-22, Bills merged into Topics (the user): the Bills tab is gone; its search and filters moved to Topics, and a topic opens in place to its bills. A bill keeps its own page, reached from its topic or the search. Layout after GitHub Projects' slice panel (a list on the left filters the items on the right: https://docs.github.com/en/issues/planning-and-tracking-with-projects/customizing-views-in-your-project/customizing-the-table-layout) and the GOV.UK Design System's rule against accordions inside accordions (https://design-system.service.gov.uk/components/accordion/), both retrieved 2026-12-22: subjects are a panel, only topics open. Bills on no topic are listed under "Not on a topic yet".
  - 2026-12-23, Settings (the user): a menu at the top right, kept in the reader's browser. Theme (system, light, dark; system by default); "Broke with party" (over half, 75% or 90% of the party voting the other way; 75% by default, over half before: 3,299 breaks at over half, 1,526 at 75%, 558 at 90%); "Split the chamber" (losing side 10%, 25% or 40%); the government to open on; clear everything saved. A setting changes how strict a view is, never what the record says, and a page that uses a cut-off states it.
  - 2026-12-23, Settings, second round (the user): both shares are numbers the reader types. "Broke with party" 50 to 100%, still 75% by default; "Split the chamber" 1 to 50%, now 40% by default ("at least a 40-60 split"). Each is explained by an info button and has its own Reset. "Open on" and the clear button are gone.
  - 2026-12-23, one page for every politician (the user): the same column and tabs for all; only the record of what they did in office differs. **Offices that do more than vote:** design the panel for the power, not the title (the user asked for a design for each new role in the shared libraries; by power is the agent's refinement, so that a comptroller and an auditor share one). Each government's `governments/<id>/offices.json` holds a role card for each such office: its powers and their law, the panels they use, and what the page says about work we do not hold. The panels are in `app/src/v3office.ts` and name no government. Built: signs or vetoes bills; breaks ties. A new panel is proposed with 10 real records and agreed with the user first. No party or leaning score for an office that does not vote. The Attorney General's cases and opinions are not collected yet; his page says so. The full rule is in the Playbook.
  - 2026-12-23, a funder's own page (`funder/<id>`; the user, instead of a funder tab): all its payments, what was researched, how those it funded voted, its news. The money web's panel keeps the totals and the largest payments. Fixed with it: research on 62 of 274 funders and news on 45 were never shown, because they are not among any politician's 25 largest donors.
  - 2026-12-23, Politicians can be sorted by the share of their money that came from people, from businesses and groups, or from committees (the user), in a dropdown with the older orders; the card shows that share. Equal shares go by dollars raised; nobody without money is ranked.
  - 2026-12-23 (the user): stars and lists of governments removed, with what they saved; this supersedes "Star, list and download a government" (2026-12-20) except the download. The text under the money web is removed and its colour key moved to the top. How that page counts, once explained there, is in the entries on New Money above.
  - 2026-12-23 (the user): the money web has no visible heading, description or resting text. What is pointed at or chosen is described in a box over the bubbles, not above the politicians.
  - 2026-12-23 (the user): the money web zooms, pans and resets, and the edges between its panels can be dragged (or moved with the arrow keys; double-click resets one). Sizes last until the page is reloaded. Dragging pans at any zoom, a wheel over the web zooms it, and only the panels scroll. The amount is always shown under each politician, on every screen and in both orders; where the faces do not fit, their panel scrolls.
  - 2026-12-23 (the user): votes and money are dated separately. The top bar names only the government; votes say their session and money says its months, beside the totals. The money web can show one year (`v3-year-<year>.json`; who is named and who is "smaller donors" stays as in the whole period; a name's profile always covers the whole period). A politician's Money tab has a column for each quarter (`v3-quarters.json`). Whoever won their seat before the money data starts has a note saying that campaign is not included, most senators among them. Loading 2022 and 2023 money, and 2024 and 2025 bills, waits for the user.
  - 2026-12-23 (the user): the site is called WatchThemBack (the database file and the saved-settings key keep the old name). Addresses have no `#`: `/us-va/politicians`; the host answers any address without a file with `index.html` (`app/wrangler.jsonc`), and old `#/` links lead to the new ones. Politicians is one list in parts, as on the money web (Statewide, then each chamber by party), with no office filter. The top bar names the government beside the search box. The money web's hover box is centred over the bubbles.
  - 2026-12-23 (the user): the top search finds every politician, those who lost or left included, with office holders first; a statewide office's name finds its holder. Someone who ran statewide is shown everywhere under the ballot's name (Jay C. Jones), not the filing's (Jerrauld Charles Corey Jones).
  - 2026-12-23, address search deleted (the user): the search, the two services it called, the Cloudflare Worker and the saved legislators. This supersedes every earlier mention of finding one's legislators by address, "address to district" in the core checklist included.
  - 2026-12-23, HB 19: the final vote rule took "Recede from Senate substitute defeated by Senate" (18-22) for the vote on the bill (22-18). Votes to recede are no longer final passage.
  - 2026-12-23 (the user: "figure out building out everything that we have the data for in VA ... I pre-approve everything"): votes of the 2023, 2024, 2025 and 2026 sessions and their special sessions are loaded, bills on no topic and resolutions included (resolutions that only honour someone are left out), and money from March 2012. A bill of an earlier session carries its year: `HB 19 (2025)`, at `/us-va/bill/2025-HB19`. Two raters placed bills of every session on the existing topics; no topic was added (`data/axes/all_sessions/`). New views: a committee and who gave to its members; ballot questions with the money on each side; a member's budget requests; a donor's politicians topic by topic; a Governor's orders and clemency; an Attorney General's opinions and cases. This supersedes "waits for the user" above.
  - 2026-12-24, the money web (the user): each politician's name and amount are always both shown, with faces the same size in either order. The dates are a first and a last month, picked from lists, in place of a button for each year; the page adds up `v3-year-<year>.json` for whole years and `v3-month-<month>.json` for the rest (`filesFor` and `addPeriods` in `app/src/v3flow.ts`; the build checks that both add up to the whole period). What is pointed at is described in one fixed row above the bubbles, no longer over them; a politician's no longer explains the bubbles' marks. The sizes read "Money to politicians", "Money to groups", "Money received". Chosen by the user from three working designs: no plus or minus on a bubble, the amount alone in a small label on its lower edge (amber ring: gave, teal: received), and the zoom buttons in the bottom corner. A click on what is chosen lets go of it; there is no Clear button. A click on a politician or donor opens a short panel (the user, after trying it without one): "Full record" first, then for a politician the largest donors, the five directions where they sit furthest from their own party's median in their chamber (at least 10 votes each), and news; for a donor whom it gave most to, its largest donors, and news. The panel follows the dates picked. A donor too small for a file has a record page made from what the money web knows. On a phone the described row is at the top too.
  - 2026-12-24, wording and marks, on every page (the user): no "·" between facts; they are set apart by space (`facts` in `app/src/v3lib.ts`) or ordinary punctuation. A member's seat is a tag with the party's letter on its colour and the seat in words. "Adds rules on businesses" and its like are called directions, never topics. The votes calendar always fits its box and shows a day's count when pointed at. A budget request shows each fiscal year's amount on its own line.
  - 2026-12-24, **More** (the user): the top bar has a fifth item, More, that opens on hover, click or touch and leads to Directions, Committees, Ballot questions and Laws. They stay hidden nouns: a page each, never a row or column of the grid. Industries were left out, since the money web already shows them. A member's direction now opens to the bills and votes behind it, and a bill and a topic's two ends name their directions. A direction's page opens on the list of its bills, each marked with the side it leans toward (the user). A bill has a direction only through its topic, and the page says so. Laws lists the sections a bill we hold changed; laws of 2026 are missing until the Code cites them.
  - 2026-12-24, the Politicians page (the user: "select the year, but only by the year", then sort by most raised): one ranked list in place of cards in groups. A range of years, from one year to another, sets every figure in it (the user, later that day: a range, not only one year or all of them); seat and party are choices above it. Who is listed is who holds office now, whichever years are chosen. Removed the same day (the user): the tab, the list, its code and its two data files. Each politician keeps their own page, reached by search and the money web.
  - 2026-12-24, the Issues page (the user): Topics is now called Issues wherever a reader sees it. The left side picks a subject and the right side shows every bill in it, not only those on an issue. Routine bills and those on no issue yet come below the issues. A filter shows one of the three alone. Opening an issue lists its bills under each end, with that end's directions.
  - 2026-12-24, what filled it: two raters (Haiku) gave subjects to the 1,748 bills on no issue, a third settled the splits, and town charters and budget bills went by rule (`data/axes/bill_subjects/METHOD.md`). The 165 issues added on 2026-12-23 had never been tagged with directions; two raters did (`data/axes/directions/broad_topics/METHOD.md`).
  - 2026-12-24, **political axes** (the user): the new name for directions, wherever a reader sees them. They moved from More to the Issues page, as "By political axis" beside "By subject". All axes shows where the parties stand; one axis lines its issues up on the same two ends, grouped by subject (an issue of several subjects under each), or lists the bills one by one. Where each member stands on an axis is its own page, as for an issue. Old addresses still work.
  - 2026-12-24, **measures** (the user): bills, resolutions, resolutions that only honor someone, ballot questions and executive orders are one kind of thing, called a measure, all filed by subject and issue and listed together on the Issues page, with a filter for the kind. "Became law / Did not" became "Adopted / Not adopted": resolutions that were agreed to had been counted as not. A constitutional amendment's resolution links to the question it put to the voters. Honoring resolutions are kept out of the bill table (`v3-measures.json` only), so members' vote and patron counts did not change. Not built: state agency regulations.
  - 2026-12-24, **the unplaced measures decided** (the user: "just decide"): the 80 orders and ballot questions the raters left open, and 28 more that had to agree with them, are in `data/axes/measures/decided.csv`. Ten issues and the subject "Honors and recognitions" were added. "Adopted" became "Passed", with vetoed or struck down counted apart.
  - 2026-12-24, the Transparency page redesigned (the user asked for a design session and was away; the agent drew three and picked): it opens with what a voter cannot find out, as sentences at headline size. "What we have built" is one grid, a row for each view and a column for each year. Counts of bills in it are filled in by the build.
  - 2026-12-24, the Transparency page redesigned again (the user, from mock-ups): one page, no tabs. The site's five pages on top; the data below, each kind once, with the pages that use it. Labels we add are apart from the public record. Regulations by state agencies are left out until someone has looked for them.
  - 2026-12-24, years on the Transparency page (the user): a year range picker, 2000 to now by default. The bars, the counts ("15 of 27") and the answers follow the years picked. A record the state has online but we have not loaded for those years says "Not yet", not "Missing".
  - 2026-12-24, the state's test filings are left out of the money ($128.5 million of gifts to made-up candidates; `data/money/METHOD.md`), and five more people held as two records were joined (`data/people/METHOD.md`). Fifteen donor pairs that differ only by an abbreviation were merged under the rule of 2026-12-22. A candidate with two committees for one race is listed once.
  - 2026-12-22, one politician with several records (asked for and agreed by the user, for every government): `data/people/METHOD.md`. The names must fit and something else must tie them, or a page settles it.
  - 2026-12-22, files and a database (the user asked; the agent's advice, not yet decided): page data is packed (`build/pack.py`), about 1,100 files a government. The record stays as files built from the pipeline. A database is for what readers write: comments would go in one of their own (Cloudflare D1, beside the site), keyed by the permanent ids and never mixed into the record. It would also be needed if readers could filter every payment freely, or if the data had to change between builds.
  - Two raters for each of the next runs: spending categories, industry list and PAC labels, re-checking the 240
    funder merges made from names alone, and shown names for the 828 individual donors.
  - Sites approved: law.lis.virginia.gov and eight news sites (Virginia Mercury, Cardinal News, VPM, Richmond
    Times-Dispatch, Virginian-Pilot, Washington Post, AP, WTOP). Later the same day the user approved any public
    website (AGENTS.md).
  - The file layout above is agreed: move the files. Data is published as dated release files in this one
    repository, listed in `catalog.json`. No private backup of the raw downloads for now: a closed source then
    means its raw files are kept only on the user's computer.
  - The first decision page, a Claude artifact, is to be deleted.
- **Funder merges get a second pass with two raters, and two raters pick the name a merged funder is shown under.**
  The other names stay on the funder. Run of 2026-12-20: `data/money/merge_second_pass/`, written up in
  `data/money/METHOD.md`.

### Weak points

- "Derived, not original" is this project's reading of Virginia's terms, not something LIS has confirmed.
- The Elections files on disk name committees for Governor (13), Lieutenant Governor (23) and Attorney General (6),
  counted from the office each report names, 2024 to 2026. Not checked: that the LIS vote file
  holds the lieutenant governor's tie-breaking votes; whether a funder's `detail` holds anything address-like.
- The standard tables are not designed yet. Step 2 is where their columns are fixed, and a mistake there is
  frozen into every snapshot.
- News coverage is uneven: in Phase 0 two of ten PACs had almost none, and two of the six approved outlets could
  not be reached.
- Industry tags and PAC labels are model judgments about named groups. Two raters agreeing shows the list can be
  applied consistently, not that a tag is right; the hand-check sample is what measures it.
- Not in this plan, though the data for it exists today: Funder × Topic, how a funder's money lines up with topics.

## Money network and evidence search, 2026-12-21

The user approved funder-to-funder payments (2026-12-21) and asked for the network, the search procedure and the rater
pipeline to be built together. Opus writes code; Haiku searches and rates; one writer and one blind checker ("Option A",
the user, 2026-12-21). The site page is the agent's design, for the user to review.

### The network
- **Payments** come only from the state's files: every committee's receipts (Schedule A), latest version of each report,
  for all committee types, not only candidates. What a payer reports spending (Schedule D) is a cross-check, never added.
- **Nodes** are committees and the organisations and named people who fund them. A committee that also gives is one node.
  Donors have no id in the state's files, so a donor is tied to a registered committee only by an exact, unique
  normalised name or a ruling in the ledger. Uncertain pairs go to the user, largest dollars first.
- **"Run by" and "affiliated with"** are researched links with a source. They are drawn dashed and never added to money.
- **The trail ends** where the state's record does. A donor is labelled "donors not disclosed" only with a source;
  otherwise it says "we matched no Virginia filing of its own donors" (a name may resemble a committee we have not tied).
- **90% of the dollars labelled** (the user asked, 2026-12-24): 95.4% of what politicians got from organisations and committees now has an industry; people are left as people. In order, a later
  step only fills what the ones before left open: two raters with a page; the state's register of party and candidate committees; the type of business the state's filings give for the donor
  (`data/money/industry/declared_2026-12-24/`, 94% agreement with labels we already had). For another government, look for that box in its filings first: it is cheaper than raters.
- **"Funded by"** (the user, 2026-12-22) groups a committee's receipts by what each direct donor is: its industry,
  individuals, party and candidate groups, other registered committees, not labelled yet. It is arithmetic on filings,
  one step back only, and the parts add up to all the money in. It says nothing about who controls a committee. Where we
  found no donor filing it says "donors not found by us", never $0.
- **Labels are at face value** (the user, 2026-12-22): what a group openly is, by its own site, its registration or plain
  press description. A company's, union's or association's own PAC keeps the parent's industry, since that link is open.
  This replaces the rule used until then, that a non-candidate front PAC takes the industry of whoever pays for it; the
  older prompts keep that wording. Run: `data/money/industry/face_2026-12-22/`.
- Money mixes inside a committee. A path shows each step's own amount and share. Never state or compute that one
  donor's dollars reached a later recipient.

Page data, `app/static/data/us-va/network/` (the contract between `build_network.py` and the page):
- `graph.json`: `{period:{from,to}, source, floor, nodes:[{id,name,kind,ctype,code,funder_id,politician_id,member_id,in,out,ends}], edges:[[from,to,total,gifts]]}`.
  `kind`: committee, organisation or person. `from`/`to` are indexes into nodes. Edges below `floor` dollars are left out
  and the page says so. `ends`: '' for a committee that files here, else 'no-filing' or 'not-disclosed'.
- `node/<id>.json`: `{id,name,kind,ctype,code,spellings,in:{total,individuals_small,rows:[{id,name,kind,ends,total,gifts,first,last,share,report}]},out:{...same},reported_out,funded_by:[{id,name,total}],links:[{type,id,name,text,source}],ends_source}`.
  `funded_by.json`: `{funder_id:[{id,name,total,parts:[same as funded_by]}]}`, a funder's registered committees, for its own page.
  `report` is a link to a filing on cfreports.elections.virginia.gov; `reported_out` is what the committee itself says it spent.

### The search procedure (any funder, any government)
Research fills blanks; it is not open-ended. Facts are kept at the level where they can be reused: the government (once),
the entity (once for every government), a fight (once per government), and the entity in a government.
1. From our data, no search: who it funds, when, votes, vetoes, every PAC and party it gives to; for a donation near a
   vote, the margin and the fundraising-ban law.
2. Open the group's own site before searching for who it is.
3. Starting searches, one blank each, by parent or project name rather than the registered name: what it wants from this
   government; lawsuits, investigations, settlements; who is behind it when the site does not say.
4. At most three follow-ups, only for an empty blank, a contradiction or a newly found name.
5. The checker picks the industry blind, tries to disprove the main claim and names what is missing (one search).
Stop on a blank with one original record or two independent sources, or after two differently worded searches fail
("not found by us"). Every search is logged with its blank and whether it filled it, so searches that never pay are cut.
- Searching is plain code (Hound), its results saved as inputs; a rater reads saved results and pages, and may ask for
  follow-ups, which code runs. This keeps the evidence and saves tokens.
- A search preview is a lead. A claim is published only with a page we opened and an exact quote that code finds in it.
- Say "stake", never "motive". Criminal or misconduct allegations about a named person or group are held for the user.
- Forum posts are leads, or are labelled as a forum discussion; they are never "what people think".
- News is the evidence that fills the blanks, for funders; sitting members get their own news searches.

## Reorganisation, 2026-12-25: shared by default

The user, 2026-12-25: views and logic are written once, at the shared level; only domain-specific reading and very specific views go in a government's folder; and AGENTS.md alone must be enough to build the
report of a different government. Done the same day. AGENTS.md is the procedure now; this section says what moved, because the method files under `data/` keep the names scripts had when they ran.

| Was | Is |
| --- | --- |
| `governments/us-va/normalize/build_db.py` | `normalize/load_votes.py` (the reading) and `build/build_issues.py` (rulings onto the bills) |
| `.../build_money.py`, `money_load.py` | `build/build_money.py`, `build/names.py` (name rules), `normalize/load_money.py` (the reading) |
| `.../build_politicians.py`, `build_law.py` | `normalize/load_elections.py`, `load_law.py` |
| `.../build_network.py`, `build_news.py`, `test_money.py`, `test_network.py` | the same names in `build/` |
| `.../join_people.py`, `join_names.py`, `spending_categories.py`, `declared_business.py` | the same names in `raters/` |
| `governments/us-va/fetch/pictures.py`, `news_fetch.py` | the same names in `raters/` |
| `raters/unplaced.py` | `raters/file_bills.py`, for any government and any run |
| `.../face_labels.py` (Virginia's dated runs, still there) | `raters/industries.py` for every new run |
| `raters/place_bills.py`, `new_topics.py`, `cut_2024.py`; `.../apply_decided.py`, `ask_open.py`, `build_partB.py`, `build_axes_energy.py`, `funder_descriptions.py` | `scripts/`: dated runs |
| `app/trackva.db` | `app/<government>.db` |

Checked: every published file of Virginia is the same as before but for the order inside lists that have none, two added fields, and one dollar of rounding. A made-up city builds from nothing with votes and
money, with either alone, and with neither (`build/test_new_government.py`).

## The vpap.org rule is lifted (the user, 2026-12-25)

The user: 'remove the "vpap.org" restriction'. It is now a site like any other, under the general fetching rules in AGENTS.md. The same day its robots.txt
answered our program with a 403, which those rules treat as final, so nothing from it is loaded.

## Maryland and Fairfax County: what the user decided (2026-12-25)

Asked on the decision page, `data/decide/2026-12-25-md-and-fairfax/`. Ten of 13 answered; the three left open take the default the page stated.

- **Maryland.** Money from the state's public search service: yes, one request a second, from November 2018. Offices: Senator, Delegate, Governor, Lieutenant Governor, Attorney General, Comptroller. The conclusion is agreed.
  By default: votes of 2023 to 2026; no judges.
- **Fairfax County.** Its id is `us-va-fairfax-county`. Votes and money from January 2020. The Commonwealth's Attorney, Sheriff and Clerk are in; so is the School Board, with its vote gap shown. Yes votes may be worked out from
  the minutes (who was present, less everyone named as an exception), and a vote whose printed count disagrees is dropped. The conclusion is agreed.
  By default: no soil and water directors. Their district is a separate body: its own voters-and-state-appointed board governs it (Code of Virginia, § 10.1-529).
- **Later the same day the user replaced two of those defaults:** "I want maryland judges, soil and water directors". Maryland's report holds its Circuit Court judges and the Supreme and Appellate Court judges voters keep or remove; Fairfax
  County's holds the three elected soil and water directors, said to be a separate body.
- **Request rate (the user, 2026-12-25):** five requests a second to any one site is the default from now on, in place of one. A slower rate asked for in robots.txt still wins, and a refusal is still final.

## Donor questions of Maryland and Fairfax County (the user, 2026-12-26)

Answered on two decision pages (`data/decide/2026-12-25-fairfax-donors/`, `2026-12-25-maryland-donors/`), then: "Please used the suggested answers for rest." For a pair of names both raters settled the same way, that is the user accepting the raters.
Where they split, had no page, or no answer was suggested, the page's own default holds: apart, unlabelled, unpublished. Nothing that may accuse somebody is published.

- **Every government:** the same words in another order are one donor, unless the two are separate registered committees or one paid the other. A new kind of donor, "Public campaign funds": money a government itself gives to campaigns.
- **Fairfax County:** outside groups stay on the Money web both when they gave to its politicians and when they were paid by them. Kyle McDaniel's two records are one person. An industry a campaign stated in its filing stays, marked as by rule.
  Near-same names of 123 pairs of people stay apart. News that both raters say names somebody is shown as "names them". The 151 family names are used.
- **Maryland:** food and drink for fundraisers is Events. Angela McIntosh's records are one person. Industry labels stop at 52.1% of the dollars, and the pages say so.
- **Local 2068 (the user, 2026-12-26):** it is the firefighters' union itself, separate from its PAC and related to it. This replaces the "same" given on the page for "Local 2068" and "FirePAC Local 2068, Inc.", which could not hold beside the
  answer on "Fire Pac Local 2068". The PAC's two spellings are one donor.
- **Choosing a government (the user, 2026-12-26):** the front page says "[Virginia]'s Report, Go", the name being a menu; that menu and the one in a report's top bar list governments under their state, the state's own first (`byState` in `app/src/v3home.ts`).
