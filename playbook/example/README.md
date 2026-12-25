# A made-up government: the smallest one that builds

Exampleton is a city that does not exist: one council of five and a mayor, three measures, seven gifts. It is what a new government's folder
has to hold, and nothing more. Copy it to `governments/<id>/`, then replace the readers and the words with your government's. `build/test_new_government.py`
builds it from nothing in a copy of the repository and runs every shared check on it, so what is written here is known to work.

| File | What it is |
| --- | --- |
| `build.json` | the prefix of its ids, and which rulings files are in force, first in force first |
| `names.json` | what the pages call things: its bodies, their members, its offices, its sources |
| `offices.json` | what an office can do besides vote |
| `terms.csv` | who held each office the whole place elects, and since when |
| `transparency.json` | its answers to the questionnaire |
| `governments-entry.json` | its line in `app/static/governments.json`, which puts it on the front page. That file is where it goes: do not copy this one |
| `normalize/load_votes.py` | its measures, members and votes, into the VOTES tables (`build/tables.py`) |
| `normalize/load_money.py` | its filings, as the rows `goal/README.md` asks for. Leave it out if it has none yet |
| `normalize/load_elections.py` | its offices, elections and candidates, into the OFFICES tables. Leave it out if it has none yet |
| `source/` | what stands in for the raw files here. Yours go in `data/samples/<nn>_<name>/raw/`, which git ignores, with a `SOURCES.md` beside it |

Not in it: `normalize/load_law.py` (the LAW tables), `fetch/` (the downloads) and `record.md` (what was found out). `raters/` and `build/` do the rest (AGENTS.md).
