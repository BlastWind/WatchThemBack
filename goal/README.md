# What to fill, for every government

The fixed part of WatchThemBack (AGENTS.md, "The scaffold is fixed"), in one place. Each government's folder in
`governments/` says how far its record fills this; the rulings in `data/ledger/` and the raters in `raters/` fill the
holes; `build/` turns the result into page data.

**Top-level nouns:** Politician (anyone who holds or runs for one of the government's elected offices, losers
included), Funder, Topic. The three-by-three grid of pairs between them is always shown, gaps included. A Bill sits under
its topics (2026-12-22): it has its own table, permanent id and page, but is not a row or column of the grid.

**Hidden nouns** (own tables and permanent ids, never a row or column of the grid): Committee, Industry, Office,
Election, Law, News.

**Every entity** has a permanent id; its names are dated labels on that id (the names table). Every same, different,
narrower or rename ruling goes in the ledger. A topic is a neutral question with two named ends, kept in one registry
for every government (`data/registry/topics.json`); so is the industry list.

**The record checklist** is asked of every government's public record: who holds and runs for each office; how each
member voted, on the floor and in committee; what each bill did and where it went; who gave to whom, and what each
committee spent; who lobbies; what the news says about each politician and funder. The answers for Virginia are in
`governments/us-va/record.md`.

**Three stages:** raw files (private) -> standard tables with the holes open (published as dated snapshots, listed in
`catalog.json`) -> page data (built from the tables and the rulings). A government's own code does the first arrow only.

What follows is what that code must hand over. `playbook/example/` does all of it for a made-up city, in about 100 lines.

## Ids

`<prefix>` is `prefix` in the government's `build.json`; `<id>` is the government's own (`us-va`, `us-va-fairfax-county`). An id never changes and is
never reused: names are labels on it.

| Of | Shape |
| --- | --- |
| Member of a voting body | `<prefix>-member-<the source's own id for them>` |
| Politician who sits in none | `names.politician_id(name)`: made from the name, so the same name gives the same id |
| Bill | `<prefix>-<session>-<number>`: carry the session, because numbers start again |
| Roll call | `<prefix>-<session>-vote-<ref>`, the ref unique in that session. If two bodies number their votes alike, put the body's letter in the ref (`H279`) |
| Office, election | `<id>-office-<slug>`, `<id>-election-<slug>-<YYYY-MM>` |
| Registered committee | `<prefix>-cf-<its code>`, made by the shared build |
| Donor | made by the shared build from the name, the same in every government |

## Votes, members, committees: `normalize/load_votes.py`

Fills the `VOTES` tables of `build/tables.py`, whose comments say what each column means. It starts the database: delete the old file, then
`tables.fresh(con, tables.VOTES)`. Fill what the source has and leave the rest empty: an empty table is a view that says nothing is there, never
an error. Never fill `division` (the shared build does). Use these words, which the pages know:

| Column | Allowed |
| --- | --- |
| `bill.kind` | `bill`, `resolution`. A resolution that only honours someone goes in `honor`, not here |
| `bill.key` | the number alone for the newest session (`HB19`), `<year>-HB19` for an earlier one. Letters then digits, or digits with one dash (`ZTA25-02`). A number with no letters gets a short word for its kind (`BILL15-23`) |
| `bill.label` | how the page writes that key: `HB 19`, `HB 19 (2025)` |
| `bill_patron.role` | `chief patron`, `chief co-patron`, `co-patron` |
| `roll_call.stage` | `final passage`, `floor`, `committee`, `subcommittee` |
| `roll_call.motion` | `report`, `kill`, `other`, for the last two stages only |
| `member_vote.vote` | `Y`, `N`, `A` (abstained), `X` (did not vote) |
| `outcome.outcome` | `became law`, `agreed to`, `vetoed`, `defeated on the floor`, `died in committee`, `died in conference`, `died without a final vote`, `continued, then left in committee`, `incorporated into another bill`, `stricken from the calendar`, `stricken from the docket`, `withdrawn by its patron`, `still pending` (its session is open and nothing has decided it), `put off, not found again` (the body voted to defer it, and we found no later decision in the meetings loaded; look for it by title and case number first, as a later heading often says it in other words), or empty: not found by us |
| `bill_history.letter` | a body's `letter` in `names.json`, `G` for the executive, or empty |
| `session.id` | starts with its year, so the newest sorts last |
| `meta` | `session` (what the loaded sessions are called together), `retrieved`, `source_name`, `source_url` |

A new outcome is added to the shared list, with its colour in `TONE` (`app/src/v3lib.ts`), never kept in the loader alone.

**Which stage.** `final passage` is every vote on whether the whole measure passes: the last reading, agreeing to the other body's changes, a conference report, an override. A vote on an amendment, or to delay or
send back, is `floor`, whatever heading the sheet gives it. Stage by what was voted on, never by the result: a bill defeated on its last reading has a final passage vote.

**Who introduced it.** `chief_id` is a member's id; for a mayor or anyone else who is not a member leave it empty and give the name in `chief_name`, which the page shows.

**No parties.** For a nonpartisan office leave `party` empty for its members and candidates, even if a filing names one (keep that in the filing's own `Party`). The pages then show no party split and no party score.

**Members.** Everyone who cast a vote is one, today's members or not. `seat_source` begins with `official` only for those on today's official list, which is how the pages know who sits there now; for the others, say where the
seat was found. Give them the source's own id (one person may have two there, such as a second one while presiding: use one), or `gone-<last name>-<district>` if it has none, and find their party and district before loading: one voter of no known party leaves a vote's party split blank.
A vote sheet that prints a title for a name ("Speaker", "Mr. President") means the person who held it that day. A district that elects several members: `seats` on the body in `names.json`. No districts: leave it empty.

## Offices and elections: `normalize/load_elections.py`

Fills the `OFFICES` tables, after `build_money.py`, which has said whose committee each one is (`committee_politician`). `candidacy.result` is
`election not held yet`, `result not found by us`, `not on a ballot found by us`, `took office` (without an election), or begins with `won` or `lost` (`won the
special election`, `lost the Democratic primary`, `won, then left office` for a winner who gave the seat up before the votes loaded begin, with the page that says so).
Where winners are not in office yet, say in `names.json` when their terms begin: `"terms_start": {"2026-11": {"Governor": "2027-01-20"}}`. Until that day they are shown as elected, apart from those in office.
When the results site cannot be read, `won` needs an official page that says they were elected to the seat they hold; if it says they were appointed, `took office`. Never infer `lost`. Someone with money but no known
result keeps their own page and is not on the Money web.
`election.cycle` is `YYYY-MM`. Copy `terms.csv` into `office_term`.

`governor_action` is filled here too, for an executive who signs or vetoes: one row for each thing done to a bill, with the day, `action` and whoever held the office that day (from `terms.csv`). `action` is `approved` or
`vetoed`; any other words ("recommended amendments") are shown under "Asked for changes". A veto of part of a bill has no word of its own yet: ask the user before loading one. With no row at all, the page says
nothing of what the office signed.

Someone who sat in a voting body and then took an office the whole place elects is one person: use their member id in `politician`, `candidacy` and `office_term`. This loader works without any money loaded.

## Money: `normalize/load_money.py`

Writes no table. `build/build_money.py` and `build/build_network.py` import it and ask for rows, each a dict. `m` is a counter to note anything
dropped or odd; it ends up in `measurements.json`.

| It gives | What |
| --- | --- |
| `reports(m)` | one row for each version of each report. The build keeps the latest version |
| `gifts(kept, m)` | one row for each itemised gift in the `kept` reports ({ReportId: report row}) |
| `payments(kept, m)` | one row for each payment, or `[]` |
| `check(lines_by_report, kept, m)` | compares our sums with a total the filings state themselves; does nothing if they state none |
| `SOURCE`, `REPORT` | the address of the filings; what a report's id is added to for its own page |
| `PERIOD_FROM`, `RECENT`, `SINCE` | the first day loaded; the first day of the years the review files look at; the days from which the build also counts what stayed unmatched (a tuple) |
| `BASIS`, `KIND_BASIS` | one sentence said under the totals; why a donor counts as a person (`individual`) or as a committee (`registered`) |
| `registered_names()` | optional: (name, code, type) of every committee of the register, those not loaded too: lets the industry step know a candidate's or a party's committee by its name |
| `stated_business()`, `filed_for(codes)` | optional: a donor's type of business as filed; {committee: [(first day, last day, final report?, no activity?)]} of each report's latest version, which tells `join_names.py` that a committee was closed |

A **report** row: `ReportId` (digits), `ReportUID` (the same for every version), `AmendmentCount`, `FilingType`, `SubmittedDate`, `StartDate`,
`EndDate`, `ReportYear`, `month`, `source`, `CommitteeCode`, `CommitteeName`, `CommitteeType`, `CandidateName`, `Party` (as filed), `party` (D, R, I or
empty), `OfficeSought`, `District` (as filed), and what the loader made of those two: `office`, `district`, `body` (a letter of `names.json`, or
empty), `office_stated` (whether the filing named an office at all).

`CommitteeType` is one of `candidate`, `PAC`, `party`, `out-of-state PAC`, `referendum`, `inaugural`: the shared list until a government needs another.

`FilingType` is exactly `Report` for a regular report, or `Large Contribution Report` for a notice of a large gift between reports; a gift under any other word is dropped.

A **gift** row: `ReportId`, `rep` (its report row), `FirstName`, `MiddleName`, `LastOrCompanyName`, `Suffix`, `ZipCode`, `IsIndividual` (True or
False), `date` (YYYY-MM-DD), `amount`. A refund is a gift row with a negative amount, on the day it was returned. Leave out goods and services given (in-kind) and loans,
and say so in `BASIS`. A **payment** row is the same with `purpose`, the committee's own words. ZIP codes only tell two people of
one name apart: they stay in the git-ignored register and reach no page.

## Law: `normalize/load_law.py`

Fills the `LAW` tables: the sections of the code, and which bill changed each. Optional.

## The rest

| File | Needed by | Columns |
| --- | --- | --- |
| `data/ballot/<id>/questions.csv`, `committees.csv`, `local.csv` | ballot questions and their money | as in `data/ballot/us-va/` |
| `data/budget/<id>/requests.csv` | what a member asked for in the budget | as in `data/budget/us-va/` |
| `data/offices/<id>/acts/*.csv` | what an executive did beside acting on bills | the kinds `offices.json` lists |
| `data/news/<id>/candidates.csv` | news | `article_id, entity_kind, entity_id, entity_name, outlet, date, url, headline, times_named, quote` |
| `data/pictures/<id>/people.csv`, `logos.csv` | portraits, logos | as in `data/pictures/us-va/` |

"As in" means the columns: read the first line of Virginia's file, not how it was made.
