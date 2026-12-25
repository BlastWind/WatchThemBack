"""Maryland State Board of Elections: who ran for the General Assembly and the statewide offices in 2022 and 2026, primaries and generals, with votes
and winners; the judges on the general ballots since 2012, and the lists of candidates, which name each one's campaign committee. python3 -I governments/us-md/fetch/elections.py
A file that is there is not asked for again. The candidate lists hold addresses and emails: raw/ never leaves this computer."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import pace  # noqa: E402

RAW = Path(__file__).resolve().parents[3] / "data/samples/22_md_elections/raw"
AT = "https://elections.maryland.gov/elections/"
FILES = [f"{y}/election_data/{f}{y[-2:]}_LegislativeBreakDown{p}.csv" for y in ("archive/2022", "2026") for f, p in (("GG", ""), ("GP", "Democratic"), ("GP", "Republican"))]
# Judges stand at every general election and serve 10 or 15 years, so whoever sits now was voted on in one of these.
FILES += ["archive/2024/election_data/PG24_LegislativeBreakDown.csv", *(f"archive/{y}/election_data/State_Congressional_Districts_{y}_General.csv" for y in (2020, 2018, 2016, 2014, 2012))]
FILES += sys.argv[1:]

SITE = pace.Site()
for f in FILES:
    to = RAW / f.rsplit("/", 1)[1]
    if not to.exists() and (body := SITE.ask(AT + f)) is not None:
        to.write_bytes(body)
        print("got", f, len(body))
