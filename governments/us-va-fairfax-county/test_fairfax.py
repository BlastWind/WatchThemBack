"""Facts true only of Fairfax County: python3 -I governments/us-va-fairfax-county/test_fairfax.py   (needs the raw files and the built database)"""
import re, sqlite3, sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
W = Path(__file__).resolve().parents[2]
sys.argv = [sys.argv[0], "us-va-fairfax-county"]
sys.path[:0] = [str(W / "build"), str(W / "raters"), str(Path(__file__).parent / "normalize")]
import government as G  # noqa: E402
import ballots  # noqa: E402

con = sqlite3.connect(G.DB)
one = lambda q, *a: con.execute(q, a).fetchone()[0]

# every total typed from the 2019 grid is in the county's file, on a line of county totals
printed = Counter(int(x.replace(",", "")) for line in ballots.text_of("2019-11-05").split("\n") if "COUNTY TOTALS" in line for x in re.findall(r"\d[\d,]*", line.split("TOTALS")[1]))
typed = Counter(v for _, _, people in ballots.IN_2019 for _, v in people)
assert typed <= printed, typed - printed

# ten seats: never more than ten names on a vote, and the counts are the names
assert one("SELECT MAX(n) FROM (SELECT COUNT(*) n FROM member_vote GROUP BY roll_call_id)") == 10
assert one("""SELECT COUNT(*) FROM (SELECT r.id, r.yeas, r.nays, SUM(v.vote = 'Y') y, SUM(v.vote = 'N') n FROM roll_call r JOIN member_vote v ON v.roll_call_id = r.id GROUP BY r.id, r.bill_id)
              WHERE yeas != y OR nays != n""") == 0

assert one("SELECT COUNT(*) FROM roll_call WHERE printed_yeas IS NOT yeas OR printed_nays IS NOT nays") == 0  # else a page says the record's list is short

# a member's party is the one on their own filing for the Board, and each stood for the district they sat for
filed = {"Democratic": "D", "Republican": "R"}
for name, party, said in con.execute("SELECT m.name_raw, m.party, c.party FROM member m JOIN candidacy c ON c.politician_id = m.id JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id WHERE o.name IN ('Supervisor', 'Chairman')"):
    assert filed[said] == party, name
assert one("SELECT COUNT(*) FROM member m WHERE NOT EXISTS (SELECT 1 FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id WHERE c.politician_id = m.id AND c.result LIKE 'won%' AND o.name IN ('Supervisor', 'Chairman') AND o.district = m.district)") == 0

# nobody on the ballot without a party is given one; twelve School Board seats, three soil and water seats, each with one holder
assert one("SELECT COUNT(*) FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id WHERE o.name IN ('School Board Member', 'Soil and Water Conservation Director') AND c.party != ''") == 0
held = Counter(o.split(",")[0] for o, in con.execute("SELECT office FROM office_term"))
assert held == {"School Board Member": 12, "Soil and Water Conservation Director": 3, "Chairman": 1, "Commonwealth's Attorney": 1, "Sheriff": 1, "Clerk of the Circuit Court": 1}, held

# money for another office is not counted here, and a renamed district is one district
assert not con.execute("SELECT 1 FROM committee_politician WHERE code IN ('CC-24-00571', 'CC-25-00641')").fetchone()  # Lieutenant Governor
assert not con.execute("SELECT 1 FROM office WHERE district = 'Lee'").fetchone()
# a supervisor's request to hear a rezoning case sooner is not an ordinance
assert not con.execute("SELECT 1 FROM bill WHERE kind = 'bill' AND (title_raw LIKE '%EXPEDIT%' OR title_raw LIKE 'DEFERRAL%' OR title_raw LIKE '%WORK PROGRAM')").fetchone()
print("ok")
