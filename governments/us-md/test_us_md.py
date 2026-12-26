"""Facts true only of Maryland, checked on the built database. Run by build/build_all.py, or: python3 -I governments/us-md/test_us_md.py us-md"""
import csv, json, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(W / "build"), str(W / "raters")]
sys.argv[1:] = ["us-md"]
import government as G  # noqa: E402

con = sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
one = lambda q, *a: con.execute(q, a).fetchone()[0]
RAW = W / "data/samples/24_md_votes/raw"

# votes: every bill of the open data is here, and every sheet read adds up to the count it prints
for year in (2023, 2024, 2025, 2026):
    if (RAW / str(year) / "complete.json").exists():
        listed = json.loads((W / f"data/samples/20_md_mga/raw/legislation_{year}.json").read_text(encoding="utf-8-sig"))
        have = {n for n, in con.execute("SELECT DISTINCT number FROM bill WHERE session = ?", (str(year),))}
        assert len(have) == len(listed), (year, len(have), len(listed))
off = one("SELECT COUNT(*) FROM roll_call WHERE yeas <> printed_yeas OR nays <> printed_nays")
assert off <= one("SELECT COUNT(*) FROM roll_call") * 0.001, f"{off} roll calls differ from their printed count"
assert one("SELECT COUNT(*) FROM outcome WHERE outcome = 'became law' AND outcome_raw LIKE '%subject to constitutional referendum%'") == 0

# offices: what the constitution says there are
won = lambda office, cycle: one("SELECT COUNT(*) FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id WHERE o.name = ? AND e.cycle = ? AND e.kind = 'general' AND c.result LIKE 'won%'", office, cycle)
for cycle in ("2022-11", "2026-11"):
    assert (won("Senator", cycle), won("Delegate", cycle), won("Governor", cycle), won("Comptroller", cycle)) == (47, 141, 1, 1), cycle

# judges: no party, no votes, no two pages for one seat holder
assert one("SELECT COUNT(*) FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id WHERE o.body = 'Courts' AND c.party <> ''") == 0
sits = dict(con.execute("SELECT office, COUNT(DISTINCT politician_id) FROM office_term GROUP BY 1"))
assert (sits["Supreme Court Justice"], sits["Appellate Court Judge"]) == (7, 15) and sits["Circuit Court Judge"] > 150, sits

# elected and not in office yet: nobody is listed among the judges who is not on the Manual's lists, and no term of 2026's winners begins before the law says
pages = json.loads((W / "app/static/data/us-md/v3-flows.json").read_text())["ran"]
judge = {p for p, in con.execute("SELECT politician_id FROM office_term WHERE office LIKE '%Judge' OR office LIKE '%Justice'")}
assert not [p[1] for p in pages if p[6] == "Courts" and p[0] not in judge] and {p[6] for p in pages if p[1] == "Eric Luedtke"} == {"Left"}
assert G.NAMES["terms_start"]["2026-11"]["Senator"] == G.NAMES["terms_start"]["2026-11"]["Delegate"] == "2027-01-13"

# the Governor of the years loaded
assert one("SELECT COUNT(DISTINCT politician_id) FROM governor_action") == 1 and one("SELECT COUNT(*) FROM governor_action WHERE politician_id = ''") == 0

# money: one report whose stated total we read by eye, 19 October to 10 November 2026: $41,610.00
total = one("SELECT ROUND(SUM(amount), 2) FROM contribution WHERE committee_id = 'md-cf-1005740' AND date BETWEEN '2026-10-19' AND '2026-11-10'")
assert total == 41610.0, total

# ballot questions: the count of three of them as the State's own result pages print it, every one with its words, and the five committees whose registration names one
read = lambda name: list(csv.DictReader(open(W / "data/ballot/us-md" / name, encoding="utf-8")))
asked = {q["id"]: q for q in read("questions.csv")}
assert [(asked[f"us-md-ballot-{i}"]["yes_votes"], asked[f"us-md-ballot-{i}"]["no_votes"]) for i in ("2024-11-1", "2026-11-1", "2026-11-3")] == [("2199319", "692219"), ("1608115", "500180"), ("1352309", "824320")]
assert len(asked) == 13 and len(read("local.csv")) == 262 and all(q["question_text"] and q["title"] for q in [*asked.values(), *read("local.csv")])
assert sorted(c["side"] for c in read("committees.csv")) == ["no", "no", "no", "not found", "not found", "yes", "yes"]
print("Maryland: all checks passed;", off, "roll calls differ from their printed count")
