# What to fill, for every government

The fixed part of TrackVA (AGENTS.md, "The scaffold is fixed"), in one place. Each government's folder in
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
`catalog.json`) -> page data (built from a snapshot and the rulings). See plan.md, "Reorganisation, 2026-12-20".
