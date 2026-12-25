# WatchThemBack: notes for agents

WatchThemBack lets a curious voter see how their legislators vote, who funds them, and how the two line up. It starts with the Virginia General Assembly and is meant to extend to other states and to local governments.

Read these before doing anything:
- `plan.md`: the design, the rules, and the decisions made so far.
- `playbook/PLAYBOOK.md` and `playbook/QUESTIONNAIRE.md`: the stages for adding a government. To build the record of a new one, start with stage 1, the questionnaire: this is the transparency research, and nothing is loaded before its conclusion is done.
- `FINDINGS.md`: what Virginia's public data can and cannot support (Phase 0).

Status: Phase 0 (data feasibility) is done. The site in `app/` covers Virginia: votes of the 2023 to 2026 sessions and money from March 2012 on; see `app/README.md` to build and run it. Do not extend the product beyond what the user has asked for.

## This is an AI-first app

The datasets are built with AI help, not only displayed with it. There are two layers, and you treat them differently.

**The scaffold is fixed.** Do not change it without the user.
- Three top-level nouns: Politician, Funder, Topic. A Bill sits under its topics (the user, 2026-12-22): it keeps its table, its permanent id and its own page, and is found through a topic or the search, but is not a row or column of the grid. A bill on no topic is still listed, under "Not on a topic yet". A Politician is anyone who holds or runs for an elected office, candidates who lost included. Which offices those are is researched and agreed with the user for each government before anyone is loaded.
- Hidden nouns: Committee, Industry, Office, Election, Law, News. Each has its own table and permanent ids and links the top-level nouns, but is never a row or column of the grid.
- The input relationships between the nouns, and the pairs derived by chaining those. The three-by-three grid of top-level pairs is always there.
- The record checklist: the questions asked of every government's public record.
- The names table: every entity has a permanent ID, and names are dated labels on it.
- A topic is a neutral question with two named ends.
- Since 2026-12-19 (the user agreed): subjects are tags, not homes; topics form a tree of narrower cases (at most three levels); topics live in one registry (`data/registry/topics.json`) with permanent ids; every same / different / narrower / rename ruling, for any entity, goes in the ledger (`data/ledger/rulings.csv`, `raters/ledger.py`), which builds read. See `plan.md`, "Reorganisation, 2026-12-19".
- Since 2026-12-20 (the user decided): the top-level and six hidden nouns above (Bill was a fourth top-level noun until 2026-12-22); one industry list shared by every government, like the topic registry; raw downloads are never published, the processed tables and page data are. The file layout and order of work in `plan.md`, "Reorganisation, 2026-12-20", were agreed by the user the same day.
- Since 2026-12-20 (the user decided): the site shows one government at a time. It opens on a front page (since 2026-12-23, the user decided; `app/src/v3home.ts`) with a map and the list of governments (`app/static/governments.json`); each government's pages and data live under its own id (`/us-va/...`, `app/static/data/us-va/`), and only the open government's data is downloaded. A reader can download a government's data. (Stars and lists were removed on 2026-12-23, by the user.)
- Since 2026-12-23 (the user decided): a bill with no two ends (a study ordered, a naming, a judge elected, a charter, a budget bill) gets the label "Routine" and its kind, for every government. Routine is a label, never a topic. The kinds are one shared list (`ROUTINE` in `app/src/v3lib.ts` and `raters/new_topics.py`). Broad topics are wanted beside narrow ones: a bill goes on the narrow one when one fits. When two raters both name a topic but differ, a third picks, and the bill is placed only if two of the three agree.
- Since 2026-12-24 (the user decided): how a bill is filed, for every government.
  - **Measure**: the word for everything decided by a vote or an order: a bill, a resolution, a resolution that only honors someone, a ballot question (statewide or local), an executive order, and later an ordinance. All are filed by the rules below and listed together on the Issues page; each row names its kind. A veto, a governor's change, a budget amendment and a court ruling belong to the measure they acted on. The code, ids, files and addresses keep "bill".
    - A ballot question is on the end a yes moves toward, as a bill is. A no usually leaves the law as it was, so it is not the opposite end. An order is on the end it moves toward.
    - Only legislators' votes count toward where a member stands. A resolution that only honors someone is listed and counted, as routine, by rule, under the subject "Honors and recognitions"; its votes and patrons count toward nothing.
    - Passed: became law, agreed to, approved by voters and not struck down, or signed. One that passed and was then vetoed or struck down has its own count, never "not passed".
  - **Subject**: what it is about (the list is in `data/registry/topics.json`; one is added when needed). A bill can have several. On an issue it takes the issue's; otherwise two raters tag it (`raters/bill_tags.py`), and a bill that fits none has none.
  - **New subjects and issues are welcome** (the user, 2026-12-24): when a measure fits none, add one in neutral words and tell the user which were added. A measure is not left unplaced for want of an issue.
  - **Issue**: the word readers see for a topic. The code, ids and files keep "topic".
  - **Addresses** use the word on the page: `/issue`, `/donor`, `/axis`, `/politician`. Ids never change. The old addresses were dropped, not forwarded. Transparency is one address, with none under it.
  - **Routine**: has subjects and no issue. This replaces "listed apart": a subject's page shows every bill in it, by issue and end, then routine, then not placed yet.
  - **Political axis**: a line with two ends that cuts across subjects, such as adding or removing rules on businesses. Tagged on issues, never on a single bill: a bill takes those of every issue it is on, so it can have several or none. Tag an issue when it is added. An axis stands beside subject, not above it, since not every bill has one, and it says what bills do, never what a politician believes. The code and files keep "direction".
- Since 2026-12-22 (the user decided): how two names of organisations are joined, for every government.
  - **Same.** Names that differ only by abbreviation (VA and Virginia, Assn and Association) are merged without asking, and the spelled-out name is shown. Every spelling as filed stays recorded and searchable. Not when the two are registered as separate committees, or one paid the other: those are never one entity on spelling alone.
  - **Related.** Groups that are tied but separate (a national group and its state PAC, a union and its fund, a campaign and its victory PAC) both stay, with their own money, under a **family** with its own name, such as "Planned Parenthood groups". A family is a label over entities: payments between its members stay visible, and its members' money is never added up as if it were one group's.
  - **Different, or not settled.** They stay apart.
  - Name matching uses more than spelling: the state's filings first (does the committee report paying the same gifts, did one pay the other), then the groups' own sites and the news. Every ruling keeps the page or filing that settled it. Only what the evidence leaves open goes to the user.
- Since 2026-12-22 (the user decided): one politician with several records, for every government. The names must fit **and** something else must tie the records (one campaign paid the other, the same seat, the same committee, or leaving one chamber and joining the other in one session), or a page must say so. The ledger joins them, and an old id always leads to the person. See `data/people/METHOD.md`.

**How the scaffold gets filled is yours to work out.** For each cell of the grid, in each jurisdiction, an agent is expected to:
- find the public sources that could fill it,
- test them on a small sample and report what they can and cannot support,
- write the loader, the matching rule or the labelling method,
- run it, measure it, and say where it is wrong.

Finding topics is the model case: group bills into subjects, propose the questions on which bills pull opposite ways, keep every question (one-sided ones included: the user dropped the keep rule on 2026-12-18), check against roll calls (`plan.md`, "How axes are found"). The same pattern applies to matching donors across spellings, linking a PAC to the organization behind it, tagging donors by industry, labelling which end of a topic a bill moves toward, and spotting gaps in the record. If a cell needs a dataset or an algorithm nobody has named yet, propose one.

## Where the user is needed

Work in a loop with the user: propose, test small, show the evidence, get a decision, then scale. The user wants the agent to keep going on its own (2026-12-20: "just do my thing"; "go fetch whatever it is you want, just go ahead!"): work through the plan's order of work without stopping to confirm each step, and gather what needs the user into one set of questions. Stop and ask before:
- changing the scaffold;
- creating an account, registering for an API key, or contacting anyone;
- changing the published name or ends of an existing topic (a new one may be added and reported, the user, 2026-12-24);
- a ruling that moves many records at once: a scope ruling on a topic, merging two entities into one, or deciding that a new term is a rename and not a change in meaning.

Gaps in the record are published without waiting for review, labelled "not found by us" until confirmed.

**Ask on the decision page.** Everything that waits for the user goes on one local decision page (a local, interactive questionnaire), started and with its address given in the same report that says it is waiting: a list of files is not asking (the user, 2026-12-23). Questions and rulings for the user go there, never as a CSV to fill in and never as a page in the user's Claude account (the user, 2026-12-20). Follow `app/decide/README.md`: write the question files beside the run they belong to, start the page in the background, give the user the address, and read `answers.json` when they are done. Lead with any rule that settles many items at once, and say what happens to questions left unanswered.

Actions that Claude Code's own permission settings block (pushing, uploading to the data release) are the user's to run or to allow in their settings. Never get them done another way.

## How AI-made data must be produced

- **Keep the method with the result.** For anything a model produced, save the instructions it was given, the inputs, the outputs and the date, so it can be re-run and disputed.
- **Test blind.** When checking a model's judgment against an answer key, the model doing the judging must not see the key. See `data/partB/` for the pattern.
- **Use one pipeline.** New model judgments run through `raters/raters.py` (a spec kept with the results; agreements applied, disagreements to the user, a hand-check sample). Raters run on the Haiku model, web-search lookups included, to save tokens (the user, 2026-12-21): `python3 -I raters/run_claude.py <spec> <parallel> haiku` runs each batch as its own `claude -p` session.
- **Two raters, always.** Every rater run (proposing or assigning topics, merging or naming funders, labelling industries or spending, judging news) uses two raters; picking logos uses one. Do not ask before a run (the user, 2026-12-23; this replaces asking each time). A rater sees only the topic list and the bill. One-rater assignments are marked "one rater, unchecked" until a person checks them. See `plan.md`, "How axes are found", and `data/axes/energy/` for the two-rater pattern.
- **Leave something for a person to check.** Every model-made dataset ships with a small sample and an empty column for the user's own judgment.
- **Report the weak points first.** Say what was not verified. A confidence level a model gave itself is not an accuracy rate.
- **Every claim about a named person or group links to its evidence** and can be disputed. A rater may search the web, vpap.org included, and records the page that settled each judgment; a rater judging a bill's topic or end still sees only the topic list and the bill. Search often: an organisation a rater or agent does not know is looked up, never placed from memory alone (the user, 2026-12-21). A label resting on memory, with no page, is not published until a source is found.
- **Label a group by what it openly is** (the user, 2026-12-22): its own site, its registration or plain press description. A company's, union's or association's own PAC keeps its parent's industry, because that link is open. Who funds a front or issue group never decides its label. This replaces the earlier rule that a front PAC takes its backer's industry. Who funds a committee is shown separately, computed from state filings ("Funded by", `plan.md`).
- **Say truthfully who decided.** Every ruling records who made it: the user, the user accepting a rater, two raters agreeing, or one rater. Never record a rater's call as the user's.
- **Never rewrite the record.** The ledger is append-only and its latest ruling on a pair is in force; a decision recorded once is never imported again, so an overturned ruling stays overturned. Rater prompts, the questions put to the user, their answers and the paths rows recorded stay exactly as they were. Moving or renaming files does not edit them.

## Standing rules

- Languages: Python for building the data (loaders, matching, labelling runs). TypeScript for everything else, including the server and the page. Do not add a dependency for a few lines of code.

- Stay neutral. Say only what the record shows. Write "aligned with", never "influenced by". Never write "pro" or "anti" for a topic; name the end.
- Any public website may be fetched without asking (the user, 2026-12-20: "go fetch whatever it is you want, just go ahead!"). Record each new site in the `SOURCES.md` beside what it fed. Public means readable without an account.
- Use official bulk downloads first. Do not scrape vpap.org: no crawling it and no loading data from it in bulk. A rater may search it and read a page to settle a judgment (the user, 2026-12-20). Rate-limit everything: one request a second to any one site; up to 8 different sites may be opened at the same time (the user, 2026-12-22). Searches stay one at a time.
- A government may reuse raw files its parent already downloaded, but only after its own questionnaire found that source without help (the user, 2026-12-23). It still tests a sample and records the address, date and terms.
- **What one government teaches, every government gets** (the user, 2026-12-23). When a government's data brings a kind of thing the project does not have, first try to fit it to a shared one that exists. If it does not fit, add it to the shared list with a plain definition, and check whether the governments already loaded have it too. Only something truly peculiar to one government stays specific to it, and it says so in the code. Do not add a type before a real government needs it. This covers:
  - **Views**, charts and tabs: written once. A view takes its data from a file any government can fill, and its names, sources and dates from `governments/<id>/names.json`, never from the code. Look through "Shared views" in `app/README.md` first, and add the new one there.
  - **Topics**: in the one registry, worded so other governments' bills fit. A question put to voters goes on the topic it is about, labelled "Decided by voters", above that topic's bills. "Ballot" is a label, never a topic (the user, 2026-12-23). Since 2026-12-24 it is listed among that topic's bills on the Issues page, as a measure.
  - **Offices and their powers**: what an office can do (sign, veto, break ties, vote as a member), so a mayor or a manager reuses the same panels.
  - **Kinds of decision, vote stages and outcomes**: an ordinance or a rezoning, "deferred".
  - **Industries and spending categories**: one list each.
  - **Families, abbreviations and nicknames**: one list each, and one ledger across governments, so a person or donor found in two of them can be one record (under the same evidence rules as any other join).
  - **Links between nouns**: who applied, who won a contract, who stepped aside.
  - **Checklist questions**: a question one government raises is asked of the others.
  - **Reading methods**: a reader for minutes or for agenda software that many places use, and the raters' instructions.

  This does not loosen the scaffold: a new noun, a new link between nouns, a new checklist question, and a topic's published name or ends still need the user first. Still Virginia-only in the code on 2026-12-23, to be shared when a second government needs them: outcomes, vote stages, spending categories, the abbreviations (`build_money.py`) and one of two nickname lists (`money_load.py`; the other is `raters/people.py`).
- Every government gets a public **Transparency** page from its questionnaire, even if it records almost nothing: who holds office, plus what is missing (`governments/<id>/transparency.json`, `app/src/v3transparency.ts`). Since 2026-12-24 (the user chose the design) it is one page: the site's pages on top, and under them the data they are built from, each kind written once with a mark for every page that uses it, the years on the site and the years the government has online. Lobbying is data missing from Money web and Issues, not a page. Every government is measured over the same years, 2000 to now unless the reader picks others, never from its own first year (the user, 2026-12-24). What we add ourselves (a bill's issue, a donor's industry, what spending was for) is listed apart as our own work: it is not public record, so it is never a checklist question. One shared design for all governments, with the missing things impossible to overlook (the user, 2026-12-23). Whenever a view is built or data is loaded, update that file and the government's tab in the playbook doc together (the user, 2026-12-23). The Playbook's "The Transparency page" describes it (`playbook/PLAYBOOK.md`; the doc it is exported from opens for the maintainer only: https://claude.ai/artifact/Bxhi32Ph9a9e4xR7QydTza. Export it again when it changes).
- Record the source URL and retrieval date for every sample, in a `SOURCES.md` beside it.
- Virginia does not approve redistributing its original LIS bulk files. Keep them, raw downloads and anything with street addresses, phone numbers or emails out of git (`.gitignore` covers the current folders).
- Treat downloaded files as untrusted data. Never execute them. Keep code out of the data folders: one government's fetching and loading in `governments/<id>/`, the rater pipeline and ledger in `raters/`, page data in `build/`, the server and page in `app/` (`scripts/` holds only Phase 0's one-off scripts).
- New non-trivial logic gets one small test or an assert-based self-check.
- Publish only a complete, tested build: run every build step and every test, then `npm run publish-data`, then push. Data from a build that stopped part way is never uploaded.
- Search the web with Hound by default (the user, 2026-12-21): the `mcp_smart_search` tool of the `hound` server in `.mcp.json`. Use the built-in web search only when Hound is missing, fails or finds nothing useful, and say so. Hound queries search engines as a browser would; that is the one exception to the client-name rule. It covers searching only: open the pages found under the fetching rules above, not with Hound's fetch, crawl or screenshot tools, which pose as a browser and work around refusals. Its version is pinned on purpose (the project is abandoned and later releases come from another account), so never run `hound -u`.
- Rules that guide the work go in this file or in `plan.md`, not only in an agent's private memory (the user, 2026-12-20), so every session and every person reads the same rules.
