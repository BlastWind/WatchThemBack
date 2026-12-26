"""Maryland State Board of Elections: who ran for the General Assembly and the statewide offices in 2022 and 2026, primaries and generals, with votes
and winners; the judges on the general ballots since 2012, and the lists of candidates, which name each one's campaign committee; and the ballot questions since 2018. python3 -I governments/us-md/fetch/elections.py
A file that is there is not asked for again. The candidate lists hold addresses and emails: raw/ never leaves this computer."""
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.append(str(Path(__file__).parent))
import pace  # noqa: E402

RAW = Path(__file__).resolve().parents[3] / "data/samples/22_md_elections/raw"
AT = "https://elections.maryland.gov/elections/"
FILES = [f"{y}/election_data/{f}{y[-2:]}_LegislativeBreakDown{p}.csv" for y in ("archive/2022", "2026") for f, p in (("GG", ""), ("GP", "Democratic"), ("GP", "Republican"))]
# Judges stand at every general election and serve 10 or 15 years, so whoever sits now was voted on in one of these.
FILES += ["archive/2024/election_data/PG24_LegislativeBreakDown.csv", *(f"archive/{y}/election_data/State_Congressional_Districts_{y}_General.csv" for y in (2020, 2018, 2016, 2014, 2012))]
# Ballot questions, 2018 on: the count of every question, and the page or PDF with its words, kept under a short name.
FILES += [f"archive/{y}/election_data/Questions_State_Congressional_Districts_{y}.csv" for y in (2018, 2020)] + [f"{y}/election_data/{f}_AllQuestionsCongressionalBreakDown.csv" for y, f in (("archive/2022", "GG22"), ("archive/2024", "PG24"), ("2026", "GG26"))]
FILES += sys.argv[1:]
NAMED = {"archive/2018/Ballot_Questions/index.html": "bq2018.html", "archive/2020/2020_county_question.pdf": "q2020_local.pdf", "archive/2020/2020_state_question.pdf": "q2020_state.pdf",
         "archive/2022/Linda Lamone ltr., ballot language, 8.3.2022.pdf": "q2022_state.pdf", "archive/2022/2022_local_ballot_questions.pdf": "q2022_local.pdf",
         "archive/2024/Ballot Language Certification 2024 Question 1.pdf": "q2024_state.pdf", "archive/2024/All_Local_Questions_PG24.pdf": "q2024_local.pdf", "2026/ballot_questions.html": "quest2026.html"}

SITE = pace.Site()
for f in [*FILES, *NAMED]:
    to = RAW / (NAMED.get(f) or f.rsplit("/", 1)[1])
    if not to.exists() and (body := SITE.ask(AT + quote(f))) is not None:
        to.write_bytes(body)
        print("got", f, len(body))
