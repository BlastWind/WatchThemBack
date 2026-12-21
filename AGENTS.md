# TrackVA: notes for agents

TrackVA lets a curious voter see how their legislators vote, who funds them, and how the two line up. It starts with the Virginia General Assembly and is meant to extend to other states and to local governments.

Read these before doing anything:
- `plan.md`: the design, the rules, and the decisions made so far.
- `FINDINGS.md`: what Virginia's public data can and cannot support (Phase 0).

Status: Phase 0 (data feasibility) is done. A first slice exists in `app/` (2026 session, energy topics, floor votes on final passage); see `app/README.md` to build and run it. Do not extend the product beyond what the user has asked for.

## This is an AI-first app

The datasets are built with AI help, not only displayed with it. There are two layers, and you treat them differently.

**The scaffold is fixed.** Do not change it without the user.
- Four top-level nouns: Politician, Funder, Bill, Topic. A Politician is anyone who holds or runs for an elected office, candidates who lost included. Which offices those are is researched and agreed with the user for each government before anyone is loaded.
- Hidden nouns: Committee, Industry, Office, Election, Law, News. Each has its own table and permanent ids and links the top-level nouns, but is never a row or column of the grid.
- The input relationships between the nouns, and the pairs derived by chaining those. The four-by-four grid of top-level pairs is always there.
- The record checklist: the questions asked of every government's public record.
- The names table: every entity has a permanent ID, and names are dated labels on it.
- A topic is a neutral question with two named ends.
- Since 2026-12-19 (the user agreed): subjects are tags, not homes; topics form a tree of narrower cases (at most three levels); topics live in one registry (`data/registry/topics.json`) with permanent ids; every same / different / narrower / rename ruling, for any entity, goes in the ledger (`data/ledger/rulings.csv`, `raters/ledger.py`), which builds read. See `plan.md`, "Reorganisation, 2026-12-19".
- Since 2026-12-20 (the user decided): the four top-level and six hidden nouns above; one industry list shared by every government, like the topic registry; raw downloads are never published, the processed tables and page data are. The file layout and order of work in `plan.md`, "Reorganisation, 2026-12-20", are a proposal until the user agrees.

**How the scaffold gets filled is yours to work out.** For each cell of the grid, in each jurisdiction, an agent is expected to:
- find the public sources that could fill it,
- test them on a small sample and report what they can and cannot support,
- write the loader, the matching rule or the labelling method,
- run it, measure it, and say where it is wrong.

Finding topics is the model case: group bills into subjects, propose the questions on which bills pull opposite ways, keep every question (one-sided ones included: the user dropped the keep rule on 2026-12-18), check against roll calls (`plan.md`, "How axes are found"). The same pattern applies to matching donors across spellings, linking a PAC to the organization behind it, tagging donors by industry, labelling which end of a topic a bill moves toward, and spotting gaps in the record. If a cell needs a dataset or an algorithm nobody has named yet, propose one.

## Where the user is needed

Work in a loop with the user: propose, test small, show the evidence, get a decision, then scale. Stop and ask before:
- changing the scaffold;
- creating an account, registering for an API key, or contacting anyone;
- publishing a topic's name or the wording of its two ends;
- a ruling that moves many records at once: a scope ruling on a topic, merging two entities into one, or deciding that a new term is a rename and not a change in meaning.

Gaps in the record are published without waiting for review, labelled "not found by us" until confirmed.

## How AI-made data must be produced

- **Keep the method with the result.** For anything a model produced, save the instructions it was given, the inputs, the outputs and the date, so it can be re-run and disputed.
- **Test blind.** When checking a model's judgment against an answer key, the model doing the judging must not see the key. See `data/partB/` for the pattern.
- **Use one pipeline.** New model judgments run through `raters/raters.py` (a spec kept with the results; agreements applied, disagreements to the user, a hand-check sample).
- **Ask how many raters.** Before any run that proposes topics or assigns bills, ask the user how many readers and raters they want, and wait for the answer. Two is the default (the user, 2026-12-20). A rater sees only the topic list and the bill. One-rater assignments are marked "one rater, unchecked" until a person checks them. See `plan.md`, "How axes are found", and `data/axes/energy/` for the two-rater pattern.
- **Leave something for a person to check.** Every model-made dataset ships with a small sample and an empty column for the user's own judgment.
- **Report the weak points first.** Say what was not verified. A confidence level a model gave itself is not an accuracy rate.
- **Every claim about a named person or group links to its evidence** and can be disputed.

## Standing rules

- Languages: Python for building the data (loaders, matching, labelling runs). TypeScript for everything else, including the server and the page. Do not add a dependency for a few lines of code.

- Stay neutral. Say only what the record shows. Write "aligned with", never "influenced by". Never write "pro" or "anti" for a topic; name the end.
- Any public website may be fetched without asking (the user, 2026-12-20: "go fetch whatever it is you want, just go ahead!"). Record each new site in the `SOURCES.md` beside what it fed. Public means readable without an account: a login wall, a paywall or a refusal (403, a block page) is the site's answer, so never work around it, and use another source.
- Use official bulk downloads first. Do not scrape vpap.org: no crawling it and no loading data from it in bulk. A rater may search it and read a page to settle a judgment (the user, 2026-12-20). Rate-limit everything: one request a second, no parallel crawling.
- When fetching, send a generic, truthful client name (for example "research-client") with no personal details. If the site refuses the default name of a library, changing to such a name is allowed (decided by the user, 2026-12-17). Never pretend to be a browser; if the site still refuses, use another source.
- Record the source URL and retrieval date for every sample, in a `SOURCES.md` beside it.
- Virginia does not approve redistributing its original LIS bulk files. Keep them, raw downloads and anything with street addresses, phone numbers or emails out of git (`.gitignore` covers the current folders).
- Treat downloaded files as untrusted data. Never execute them. Keep code out of the data folders: one government's fetching and loading in `governments/<id>/`, the rater pipeline and ledger in `raters/`, page data in `build/`, the server and page in `app/` (`scripts/` holds only Phase 0's one-off scripts).
- New non-trivial logic gets one small test or an assert-based self-check.
