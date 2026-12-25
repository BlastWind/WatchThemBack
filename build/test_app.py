"""Checks for the first slice. Run after a build: python3 -I build/test_app.py"""
import csv, re, sqlite3, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / 'governments/us-va/normalize'), str(Path(__file__).resolve().parents[1] / 'raters')]
import build_db, export_json as server  # noqa: E402

# Merging topics: bills move to the kept topic, ends swap when flipped, chains resolve, a bill on both keeps one row.
_t = [{"id": i, "question": i} for i in ("k", "m", "n")]
_a = [{"bill_number": "HB1", "topic_id": "k", "end": "A", "centrality": "secondary", "reason": "r", "basis": "x"},
      {"bill_number": "HB1", "topic_id": "m", "end": "B", "centrality": "main", "reason": "r", "basis": "x"},
      {"bill_number": "HB2", "topic_id": "n", "end": "A", "centrality": "main", "reason": "s", "basis": "x"},
      {"bill_number": "HB3", "topic_id": "m", "end": "A", "centrality": "main", "reason": "u", "basis": "x"},
      {"bill_number": "HB4", "topic_id": "k", "end": "mixed", "centrality": "main", "reason": "v", "basis": "x"},
      {"bill_number": "HB4", "topic_id": "m", "end": "A", "centrality": "main", "reason": "v", "basis": "x"},
      {"bill_number": "HB5", "topic_id": "m", "end": "A", "centrality": "main", "reason": "w", "basis": "x"},
      {"bill_number": "HB5", "topic_id": "n", "end": "B", "centrality": "main", "reason": "w", "basis": "x"}]
_m = [{"from_topic": "m", "into_topic": "k", "ends": "flipped", "basis": "b"},
      {"from_topic": "n", "into_topic": "m", "ends": "aligned", "basis": "b"}]
_kt, _ka, _rec = build_db.merge_topics(_t, _a, _m)
assert [x["id"] for x in _kt] == ["k"]
assert {(x["bill_number"], x["topic_id"], x["end"], x["centrality"]) for x in _ka} == {
    ("HB1", "k", "A", "main"), ("HB2", "k", "B", "main"), ("HB3", "k", "B", "main"),  # HB1: B flipped = A, agrees
    ("HB4", "k", "mixed", "main"),  # disagree: the kept topic's own reading wins
    ("HB5", "k", "mixed", "main")}, _ka  # m's A becomes B, n's B becomes A; neither was on k: mixed
assert _rec == [("m", "k", "flipped", "m", "b"), ("n", "k", "flipped", "n", "b")]

# The vote-orientation rule.
assert server.orient("A", "Y") == "A" and server.orient("A", "N") == "B"
assert server.orient("B", "Y") == "B" and server.orient("B", "N") == "A"
assert all(server.orient(end, v) is None for end in "AB" for v in ("X", "A", ""))  # did not vote is never a position
assert server.orient("mixed", "Y") is None and server.orient("mixed", "N") is None
assert server.orient("A", "Y", "secondary") is None and server.cell("A", "Y", "secondary") == "y"  # side provisions never count
assert [server.cell("A", "N"), server.cell("mixed", "Y"), server.cell("B", "A"), server.cell("A", "X")] == ["B", "y", "-", "-"]

# Committee votes: a Yes on a motion to report counts like a Yes on the bill, a Yes on a motion to kill like a No.
bv = server.bill_vote
assert [bv("report", "Y"), bv("report", "N"), bv("kill", "Y"), bv("kill", "N")] == ["Y", "N", "N", "Y"]
assert [bv("kill", "X"), bv("report", "A")] == ["X", "A"] and bv("other", "Y") == "" and bv("", "Y") == ""
assert server.orient("A", bv("kill", "Y")) == "B" and server.orient("B", bv("kill", "Y")) == "A"
assert server.orient("A", bv("other", "Y")) is None and server.cell("A", bv("kill", "X")) == "-"
# The motion is what was voted on, not how it came out: the Yes votes on "Failed to report" were for the bill.
kind = build_db.motion_kind
assert all(kind(d) == "report" for d in (
    "S Reported from Courts of Justice with substitute and rereferred to Finance and Appropriations (9-Y 5-N)",
    "H Subcommittee recommends reporting with amendment(s) (6-Y 2-N)", "S Failed to report (defeated) in Courts of Justice (6-Y 8-N 1-A)",
    "H Subcommittee failed to recommend reporting (4-Y 6-N)"))
assert all(kind(d) == "kill" for d in (
    "S Passed by indefinitely in Finance and Appropriations (10-Y 5-N)", "H Tabled in Public Safety (15-Y 7-N)",
    "H Subcommittee recommends laying on the table (10-Y 0-N)",
    "H Subcommittee recommends passing by indefinitely (5-Y 3-N)", "S Continued to next session in Rules (12-Y 3-N)",
    "H Subcommittee recommends continuing to (10-Y 0-N)"))
assert all(kind(d) == "other" for d in (
    "S Rereferred from Rules to Finance and Appropriations (15-Y 0-N)", "H Referred from Finance and referred to Appropriations (21-Y 0-N)",
    "H Subcommittee recommends incorporating (8-Y 0-N)", "H Removed from the Table by Labor and Commerce (18-Y 2-N)",
    "H Subcommittee failed to recommend laying on the table (7-Y 3-N)", "S Incorporated by Rules (12-Y 0-N)",
    "H Stricken from docket by General Laws (19-Y 0-N)", "S Stricken at request of Patron in Rules (15-Y 0-N)",
    "H Subcommittee recommends striking from the docket (8-Y 0-N)"))
import lis  # noqa: E402
assert lis.floor_chamber("SV77") == "S" and lis.floor_chamber("2619841") == lis.floor_chamber("HV120_H0021") == "H" and not lis.floor_chamber("H14V2610034")
assert lis.committee_of("20261", "H14V2610034")[0] == "H" and not lis.committee_of("20261", "SV77") and not lis.committee_of("20261", "H14")

# The contested rule: the smaller side is at least 10% of the sum.
assert server.contested(90, 10) and server.contested(10, 90) and server.contested(21, 19)
assert not server.contested(91, 9) and not server.contested(40, 0) and not server.contested(0, 0)

# How a bill ended: the last deciding line wins; nothing is guessed.
out = lambda *lines: build_db.bill_outcome([("1/1/2026", x) for x in lines])
assert out("H Left in Committee Public Safety")[:3] == ("died in committee", "H", "Public Safety")
assert out("H Passed by indefinitely in Public Safety (12-Y 9-N)")[:3] == ("died in committee", "H", "Public Safety")
assert out("S Failed to report (defeated) in Courts of Justice (6-Y 8-N 1-A)")[:3] == ("died in committee", "S", "Courts of Justice")
assert out("S Continued to next session in Finance and Appropriations (12-Y 3-N)", "S Left in Committee Finance and Appropriations")[0] == "died in committee"
assert out("S Continued to next session in Rules (12-Y 3-N)")[:3] == ("continued to next session", "S", "Rules")
assert out("H Read third time and passed House (98-Y 0-N)", " Approved by Governor-Chapter 12 (effective 7/1/26)", " Acts of Assembly Chapter text (CHAP0012)")[0] == "became law"
assert out(" Approved by Governor - Chapter 401 (effective 7/1/26)")[0] == "became law"
assert out(" Vetoed by Governor")[:3] == ("vetoed", "", "")
assert out("H Stricken at request of Patron in General Laws (21-Y 0-N)")[0] == "withdrawn by its patron"
assert out("H Incorporated by Finance (HB1)")[0] == "incorporated into another bill"
assert out("H Read first time", "H Fiscal Impact Statement from Department of Planning and Budget (HB5)") == ("", "", "", "", "")
assert out("H Passed in enrolled form (73-Y 25-N 0-A)", "Assigned Chapter 980 (effective 7/1/2026)")[0] == "became law"
assert out(" Acts of Assembly Chapter text (CHAP0980)")[0] == "became law"
assert out("S Different conference report agreed to by each chamber (failed)", "S Fiscal Impact Statement from X (SB1)")[0] == "died in conference"
assert out("H Read third time and defeated by House (33-Y 64-N)")[:2] == ("defeated on the floor", "H")
assert out("H Left in Labor and Commerce")[:3] == ("died in committee", "H", "Labor and Commerce")
assert out("H Continued pursuant to House Rule 22 to 2027")[0] == "continued to next session"
row = dict(Failed="Y", Carried_over="Y", Last_house_action="Left in Committee Rules", Last_house_action_date="11/17/2026",
           Last_senate_action="Reported", Last_senate_action_date="2/9/2026")
assert build_db.carried_over_end("continued to next session", row) == ("continued, then left in committee", "Bills.csv last action: Left in Committee Rules (11/17/2026)")
assert build_db.carried_over_end("died in committee", row)[0] == "died in committee"
assert build_db.mdy("2/9/2026") < build_db.mdy("11/17/2026") and build_db.mdy("") == (0, 0, 0)
assert set(build_db.OUTCOMES) >= {"became law", "vetoed", "died in committee"}

# How divided a roll call was.
dv = build_db.division
assert dv([("D", "Y")] * 50 + [("R", "Y")] * 45 + [("R", "N")] * 3) == "near-unanimous"
assert dv([("D", "Y")] * 51 + [("R", "N")] * 46 + [("R", "Y")] * 2) == "party-line"
assert dv([("D", "Y")] * 30 + [("D", "N")] * 21 + [("R", "N")] * 49) == "cross-party"
assert dv([("D", "Y")] * 51 + [("R", "N")] * 46 + [("", "N")]) == ""  # a voter with no party known
assert dv([("D", "Y")] * 5 + [("R", "N")] * 5 + [("R", "X")] * 3) == "party-line"  # did not vote: ignored
assert dv([]) == "" and dv([("D", "X")]) == ""

# Party matching never guesses.
key = build_db.person_key
assert key("R. Creigh Deeds") == ("deeds", {"creigh"}) and key("Mr. Thomas Cole Wright Jr") == ("wright", {"thomas", "cole"})
row = lambda name, party, office="Member, House Of Delegates", d="House Of Delegates - 9th District": dict(
    CandidateName=name, Party=party, OfficeSought=office, District=d)
match = lambda rows: build_db.match_parties([("H0001", "Jane Q. Doe")], rows)
assert match([row("Ms. Jane Doe", "Democratic")])["H0001"][:2] == ("D", "9")
assert match([row("John Doe", "Democratic")]) == {}  # same last name only
assert match([row("Jane Doe", "Democratic"), row("Jane Doe", "Republican")]) == {}  # disagreement
assert match([row("Jane Doe", "Democratic", "Sheriff")]) == {}  # not a General Assembly office
assert match([row("Jane Doe", "Republican", "Member, Senate Of Virginia", "Senate - 3rd District")])["H0001"][:2] == ("R", "")

# The page: the two banned words (AGENTS.md, "Stay neutral") are nowhere in what a visitor is served.
app = Path(__file__).resolve().parents[1] / "app"
# Checked in our own wording (the page and the topic wording), not in bill titles, which are LIS's text.
BANNED = re.compile(r"\b(pro\b(?! quo| rata)|anti\b(?!-discrimination))", re.I)
PAGE = sorted((app / "src").glob("v3*.ts"))
assert len(PAGE) > 5
for f in PAGE + [app / "static/index.html", app.parent / "governments/us-va/offices.json", app.parent / "governments/us-va/transparency.json"]:
    assert not BANNED.search(f.read_text()), f
import json  # noqa: E402
for t in json.loads((server.OUT / "topics.json").read_text())["topics"]:
    assert not BANNED.search(" ".join((t["question"], t["end_a"], t["end_b"]))), t["id"]
assert not any("innerHTML" in f.read_text() for f in PAGE)

# After a build.
assert build_db.DB.exists(), "run governments/us-va/normalize/build_db.py first"
con = sqlite3.connect(build_db.DB)
one = lambda sql: con.execute(sql).fetchone()[0]
assert one("SELECT COUNT(*) FROM assignment") > 0 and one("SELECT COUNT(*) FROM roll_call") > 0
assert one("SELECT COUNT(*) FROM assignment WHERE bill_id NOT IN (SELECT id FROM bill)") == 0
assert one("SELECT COUNT(*) FROM assignment WHERE topic_id NOT IN (SELECT id FROM topic)") == 0
for table in ("member", "bill", "topic"):  # every entity has exactly one current name
    assert one(f"SELECT COUNT(*) FROM {table} t WHERE (SELECT COUNT(*) FROM names n WHERE n.id = t.id AND n.valid_to IS NULL) != 1") == 0
printed = one("SELECT COUNT(*) FROM roll_call WHERE printed_yeas IS NOT NULL")
wrong = con.execute(
    "SELECT r.id, r.history_raw, SUM(v.vote = 'Y'), SUM(v.vote = 'N') FROM roll_call r JOIN member_vote v ON v.roll_call_id = r.id "
    "WHERE r.printed_yeas IS NOT NULL GROUP BY r.id, r.bill_id "
    "HAVING (r.printed_yeas - SUM(v.vote = 'Y'), r.printed_nays - SUM(v.vote = 'N')) NOT IN (VALUES (0, 0), (1, 0), (0, 1)) OR SUM(v.vote = 'Y') != r.yeas OR SUM(v.vote = 'N') != r.nays").fetchall()
# LIS's own files sometimes disagree: the tally printed in the history line against the named votes in the
# vote file, because two votes share one id. Those calls are left out. A list one name short of the count is kept.
assert printed > 20000 and not wrong, wrong
print(f"roll calls where LIS's printed tally differs from its named votes: {len(wrong)} of {printed}", [w[0] for w in wrong])
# Committee and subcommittee roll calls: each names its committee and its motion; floor votes carry neither.
assert one("SELECT COUNT(*) FROM roll_call WHERE stage NOT IN ('final passage', 'floor', 'committee', 'subcommittee')") == 0
assert one("SELECT COUNT(*) FROM roll_call WHERE stage = 'committee'") > 0 and one("SELECT COUNT(*) FROM roll_call WHERE stage = 'subcommittee'") > 0
assert one("SELECT COUNT(*) FROM roll_call WHERE stage IN ('committee', 'subcommittee') AND "
           "(committee = '' OR motion NOT IN ('report', 'kill', 'other') OR motion_raw = '')") == 0
assert one("SELECT COUNT(*) FROM roll_call WHERE stage IN ('final passage', 'floor') AND (committee != '' OR motion != '')") == 0
assert one("SELECT COUNT(*) FROM roll_call WHERE stage = 'subcommittee' AND (body = 'Senate' OR committee NOT LIKE '%, subcommittee %')") == 0
# Every vote sits in the chamber it was cast in, and in the voter's own chamber unless the ledger joined their ids from both.
import ledger as LG  # noqa: E402
_kept = LG.people(Path(__file__).resolve().parents[1])
_both = {b for a, b in _kept.items() if "-member-" in a}
assert one("SELECT COUNT(*) FROM member_vote v JOIN roll_call r ON r.id = v.roll_call_id WHERE r.body != v.body") == 0
assert {i for i, in con.execute("SELECT DISTINCT v.member_id FROM member_vote v JOIN member m ON m.id = v.member_id WHERE v.body != m.body")} <= _both
# A joined id is nowhere in the tables; the page sends its old address to the id kept.
for _t, _c in (("member", "id"), ("politician", "id"), ("member_vote", "member_id"), ("candidacy", "politician_id"), ("contribution", "politician_id"), ("payment", "politician_id")):
    assert not {i for i, in con.execute(f"SELECT DISTINCT {_c} FROM {_t}")} & set(_kept), (_t, _c)
assert json.loads((Path(__file__).resolve().parents[1] / "app/static/data/us-va/v2.json").read_text())["joined"] == _kept
assert one("SELECT COUNT(*) FROM member_vote WHERE member_id NOT IN (SELECT id FROM member)") == 0
# Seats: members on a chamber's official list hold distinct districts; a member who left never shares a district
# with someone they sat beside (H0206's filings say 81, McQuinn's seat).
for body in ("House", "Senate"):
    n, d = con.execute("SELECT COUNT(*), COUNT(DISTINCT district) FROM member WHERE body = ? AND seat_source LIKE 'official%'", (body,)).fetchone()
    assert n == d and n > 0, (body, n, d)
assert one("""SELECT COUNT(*) FROM member a JOIN member b ON a.body = b.body AND a.district = b.district AND a.id < b.id
              WHERE a.district != '' AND EXISTS (SELECT 1 FROM member_vote x JOIN member_vote y USING (roll_call_id)
                                                 WHERE x.member_id = a.id AND y.member_id = b.id)""") == 0
assert one("SELECT COUNT(*) FROM member WHERE seat_source IS NULL OR (district = '' AND seat_source = '')") == 0
# Every user ruling on a placement the two raters disagreed on is in the database as ruled.
_rul = Path(__file__).resolve().parent.parent / "data/axes/session2026/second_rater/rulings.csv"
if _rul.exists():
    import csv as _csv
    for _r in _csv.DictReader(open(_rul, encoding="utf-8")):
        _got = con.execute("SELECT a.end, a.centrality, a.basis FROM assignment a JOIN bill b ON b.id = a.bill_id "
                           "WHERE b.session = '20261' AND b.number = ? AND a.topic_id = ?", (_r["bill_number"], _r["topic_id"])).fetchone()
        assert (_got is None) == (_r["action"] == "drop"), _r
        assert _got is None or (_got[:2] == (_r["end"], _r["centrality"]) and "ruled by" in _got[2]), (_r, _got)
assert one("SELECT COUNT(*) FROM topic_subject WHERE subject_id NOT IN (SELECT id FROM subject)") == 0
assert one("SELECT COUNT(*) FROM topic WHERE id NOT IN (SELECT topic_id FROM topic_subject)") == 0  # every topic has a subject
assert one("SELECT COUNT(*) FROM topic_parent WHERE child_id NOT IN (SELECT id FROM topic) OR parent_id NOT IN (SELECT id FROM topic)") == 0
assert one("SELECT COUNT(*) FROM assignment WHERE topic_id IN (SELECT from_id FROM topic_merge)") == 0  # no bill on a folded topic
for name in ("T01", next(iter(con.execute("SELECT id FROM topic ORDER BY id DESC")))[0]):
    t = server.api_topic(server.db(), {"id": name})
    seen = [m["id"] for body in server.BODIES for m in t["chambers"][body]["members"]]
    assert {i for i in seen if seen.count(i) > 1} <= _both
    for b in server.BODIES:
        ch = t["chambers"][b]
        assert all(len(m["cells"]) == len(ch["bills"]) and len(m["ccells"]) == len(ch["cbills"]) for m in ch["members"])
        assert not set(ch["bills"]) & set(ch["cbills"])  # a committee column only where there is no floor vote
        assert all(any(m["ccells"][i] for m in ch["members"]) for i in range(len(ch["cbills"])))
    assert all(c["motion"] in ("report", "kill", "other") and c["name"] for bill in t["bills"] for c in bill["committee"])
assert server.api_topic(server.db(), {"id": "nope' OR 1=1"}) is None
# The exported files are what the functions above return.
data = server.OUT
assert json.loads((data / "topic/T01.json").read_text()) == server.plain(server.api_topic(server.db(), {"id": "T01"}))
assert len(list((data / "member").iterdir())) == one("SELECT COUNT(*) FROM member")
print(f"all checks pass ({printed} roll calls with a printed tally compared)")

# The party split shown beside each tally adds up to the tally (it is counted from the same named votes).
for _f in (server.OUT / "topic").glob("*.json"):
    for _b in json.loads(_f.read_text())["bills"]:
        for _t in list(_b.get("votes", {}).values()) + _b.get("committee", []):
            _s = _t["by_party"]
            assert [sum(v[0] for v in _s.values()), sum(v[1] for v in _s.values())] == [_t["yeas"], _t["nays"]], (_f.name, _b["number"])
print("party splits add up on every topic page")

# Directions: only approved wordings, tags on live topics only, and each party's totals are its members' own counts.
_con = server.db()
_approved = {r["direction_id"] for r in csv.DictReader(open(Path(__file__).resolve().parent.parent / "data/axes/directions/wording_approved.csv"))}
assert {r[0] for r in _con.execute("SELECT id FROM direction")} == _approved
assert not _con.execute("SELECT 1 FROM topic_direction x JOIN topic t ON t.id = x.topic_id WHERE t.status = 'merged' "
                        "OR x.direction_id NOT IN (SELECT id FROM direction) OR x.end_a_side NOT IN (1, 2)").fetchall()
_dirs = json.loads((server.OUT / "directions.json").read_text())["directions"]
_sum = {}
for _f in (server.OUT / "member").glob("*.json"):
    _m = json.loads(_f.read_text())
    for _d in _m["directions"]:
        assert not set(_d["side_1_bills"]) & set(_d["side_2_bills"])
        _c = _sum.setdefault((_d["id"], _m["member"]["body"], _m["member"]["party"] or "?"), [0, 0, 0])
        _c[0] += 1; _c[1] += len(_d["side_1_bills"]); _c[2] += len(_d["side_2_bills"])
assert _sum == {(d["id"], b, p): [c["members"], c["side_1"], c["side_2"]] for d in _dirs for b, ps in d["parties"].items() for p, c in ps.items()}
print("direction counts add up")

# Committee (a hidden noun): the 29 committees and 92 subcommittees of the LIS files of 2023 to 2026 (a renamed one is a new one), every subcommittee under a committee,
# every member seated somewhere, and a bill voted on in a committee was referred to that committee (or rereferred).
assert one("SELECT COUNT(*) FROM committee WHERE parent_id IS NULL") == 29 and one("SELECT COUNT(*) FROM committee WHERE parent_id IS NOT NULL") == 92
assert one("SELECT COUNT(*) FROM committee c WHERE parent_id IS NOT NULL AND parent_id NOT IN (SELECT id FROM committee)") == 0
# LIS's seat files list members serving now: those who left have no seat (9 in 2026), plus H0364, seated late.
assert one("SELECT COUNT(*) FROM member WHERE id NOT IN (SELECT member_id FROM committee_seat) AND seat_source LIKE 'official%'") <= 1
_voted = con.execute("""
    SELECT COUNT(DISTINCT r.bill_id || r.committee), COUNT(DISTINCT CASE WHEN bc.bill_id IS NOT NULL THEN r.bill_id || r.committee END)
    FROM roll_call r JOIN committee c ON c.name = r.committee AND c.parent_id IS NULL AND c.body = r.body
    LEFT JOIN bill_committee bc ON bc.bill_id = r.bill_id AND bc.committee_id = c.id WHERE r.stage = 'committee'""").fetchone()
assert _voted[0] > 500 and _voted[1] >= 0.95 * _voted[0], _voted
print(f"committees: {_voted[1]} of {_voted[0]} bill-committee votes have a referral line to that committee")

# Packs (build/pack.py): what the page reads is what the build steps wrote, nothing lost and nothing stale, in few files.
import pack  # noqa: E402
_index, _n = json.loads((server.OUT / "pack/index.json").read_text()), 0
for _f in pack.FOLDERS:
    _to, _got = server.OUT / "pack" / _f.replace("/", "-"), {}
    for _k in range(_index[_f]["n"]):
        _d = json.loads((_to / f"{_k}.json").read_text())
        assert all(pack.slot(i, _index[_f]["n"]) == _k for i in _d)
        _got.update(_d)
    _got.update({i: json.loads((_to / f"own/{i}.json").read_text()) for i in _index[_f]["own"]})
    assert _got == {p.stem: json.loads(p.read_text()) for p in (server.OUT / _f).glob("*.json")}, (_f, "packs are stale: run build/pack.py us-va")
    _n += len(_got)
print(f"packs: {_n} pages in {sum(1 for _ in (server.OUT / 'pack').rglob('*.json'))} files")

# In office: the page shows whoever is on a chamber's own list, one for each seat, and nobody who left.
_ms = json.loads((server.OUT / "v2.json").read_text())["members"]
assert {m["id"] for m in _ms if not m.get("left")} == {i for i, in con.execute("SELECT id FROM member WHERE seat_source LIKE 'official%'")}
_seats = [(m["body"], m["district"]) for m in _ms if not m.get("left")]
assert len(_seats) == len(set(_seats)) >= 130, len(_seats)

# Donors (build/build_v3.py): each is in one place, as a file, in `more`, or inside the one total; no person under the naming line is named.
_g = json.loads((server.OUT / "v3-gifts.json").read_text())
_more = {d[0]: d for d in _g["more"]}
assert len(_more) == len(_g["more"]) > 1000 and not set(_more) & (set(_g["gifts"]) | set(_g["gave"])), "a donor counted twice"
assert all(sum(x for es in d[3:] for _, x in es) >= _g["small"]["under"] - 5 for d in _more.values() if d[2] == "individual")
_won = [i for i, p in enumerate(_g["statewide"]) if any(r[2] == "won" for r in p[4])]
_marks, _ids = lambda xs: ",".join("?" * len(xs)), [_g["statewide"][i][0] for i in _won]
_people = con.execute(f"SELECT COUNT(DISTINCT x.funder_id) FROM contribution x JOIN funder f ON f.id = x.funder_id WHERE f.kind = 'individual' AND x.funder_id != 'funder-individuals-under-100' "
              f"AND (x.member_id IN ({_marks(_g['members'])}) OR x.politician_id IN ({_marks(_ids)}))", (*_g["members"], *_ids)).fetchone()[0]
_named = con.execute("SELECT id FROM funder WHERE kind = 'individual'").fetchall()
_files = {f.stem for f in (server.OUT / "funder").glob("*.json")}
assert _g["small"]["people"] <= _people <= _g["small"]["people"] + len({i for i, in _named} & (_files | set(_more))), (_g["small"]["people"], _people)
print(f"donors: {len(_g['gifts'])} in some top 25, {len(_more)} more, {_g['small']['people']} people as one total")

# Pictures (build_v3.py, pictures()): each file is there, each portrait has its credit, no private person has one.
_pics = json.loads((server.OUT / "v3-pictures.json").read_text())
_private = {i for i, in con.execute("SELECT id FROM funder WHERE kind = 'individual'")}
for _i, (_file, _page, _credit, _licence, _) in _pics.items():
    assert (server.OUT / "pictures" / _file).stat().st_size > 200 and re.fullmatch(r"[\w-]+\.(png|jpg)", _file) and _page.startswith("http"), (_i, _file)
    assert _i not in _private and (_i.startswith("funder-") or _credit or _licence), (_i, "a portrait without its credit")
print(f"pictures: {sum(i.startswith('va-') for i in _pics)} portraits, {sum(i.startswith('funder-') for i in _pics)} logos")

# The money web (build_v3.py, flows()): one place for each donor, own payments only, ballot measures apart, people who lost named as such.
_w = json.loads((server.OUT / "v3-flows.json").read_text())
_new = {d[0]: d for d in _w["donors"]}
assert len(_new) == len(_w["donors"]) and not set(_new) & (set(_g["gifts"]) | set(_more)) and set(_new) <= set(_w["flow"]), "a donor counted twice"
assert all(x >= -1 for f in _w["flow"].values() for x in f if x is not None)
_lost = [p for p in _w["ran"] if p[6] == "Lost"]
assert len(_lost) > 100 and not {p[0] for p in _w["ran"]} & set(_g["members"]) and all(any(r[1] >= "2023" and r[2].startswith("lost") for r in p[4]) for p in _lost)
assert {r for r in con.execute("SELECT DISTINCT politician_id FROM committee_politician WHERE code IN ('CC-24-00253', 'CC-24-00242')")} == {("va-member-S0108",), ("va-member-S0113",)}  # one person each (the user, 2026-12-22)
_by = lambda n: next(f for i, f in _w["flow"].items() if i == n)
_hmf = con.execute("SELECT id FROM network_node WHERE name = 'House Majority Forward'").fetchone()[0]
assert _by(_hmf)[0] == 0 and _by(_hmf)[2] > 39e6  # all of it to a ballot measure
_dom = one("SELECT SUM(f.total) FROM network_flow f JOIN network_node b ON b.id = f.to_id WHERE f.from_id = 'funder-af132f4efa' AND b.name LIKE 'Dominion Energy%'")
assert _dom > 30e6 > _by("funder-af132f4efa")[0], "a company paying its own PAC was counted"
_act = [i for i, in con.execute("SELECT id FROM network_node WHERE code = 'PAC-12-00545'")]
assert not any(i in _w["flow"] for i in _act) or all(_w["flow"][i][3] == 0 for i in _act if i in _w["flow"]), "gifts through the payment processor counted twice"
print(f"money web: {len(_w['flow'])} donors ({len(_new)} who gave nothing to anyone in office or were too small there), {len(_lost)} people who lost")

# Politicians (governments/us-va/normalize/build_politicians.py): the five agreed offices are 143 seats; members are
# linked through their own committees; every candidacy names an election of a known office.
if one("SELECT COUNT(*) FROM sqlite_master WHERE name = 'politician'"):
    assert one("SELECT COUNT(*) FROM office") == 143, one("SELECT COUNT(*) FROM office")
    # results: the 2025 statewide winners as the Department certified them
    assert {r for r in con.execute("""SELECT p.name FROM candidacy c JOIN politician p ON p.id = c.politician_id JOIN election e ON e.id = c.election_id
            WHERE e.cycle = '2025-11' AND e.office_id IN ('us-va-office-governor', 'us-va-office-lieutenant-governor', 'us-va-office-attorney-general') AND c.result = 'won'""")} \
        == {("Abigail Spanberger",), ("Ghazala F. Hashmi",), ("Jerrauld Charles Corey Jones",)}
    assert one("SELECT COUNT(*) FROM result WHERE winner IS NULL AND official = 1") == 0
    # the governor's actions: every approval matches a bill that became law; each act belongs to the governor of its day
    assert one("SELECT COUNT(*) FROM governor_action g WHERE g.action = 'approved' AND g.bill_id NOT IN (SELECT bill_id FROM outcome WHERE outcome = 'became law')") == 0
    assert one("SELECT COUNT(DISTINCT politician_id) FROM governor_action") == 2  # Governor Youngkin until 2026-01-17, Governor Spanberger since
    assert one("SELECT COUNT(*) FROM governor_action g JOIN politician p ON p.id = g.politician_id WHERE (g.date < '2026-01-17') != (p.name LIKE '%Youngkin%')") == 0
    assert one("SELECT COUNT(DISTINCT member_id) FROM politician WHERE member_id != ''") >= 140
    assert one("SELECT COUNT(*) FROM candidacy WHERE election_id NOT IN (SELECT id FROM election)") == 0
    assert one("SELECT COUNT(*) FROM election WHERE office_id NOT IN (SELECT id FROM office)") == 0
    print("politicians:", one("SELECT COUNT(*) FROM politician"), "in", one("SELECT COUNT(*) FROM election"), "elections")

# The views beside the main ones (build/views.py): money for a ballot question is what its committees received, every side is one of the two or left open,
# every topic vote belongs to a member and a live topic, and no address, phone or email is in them.
_b = json.loads((server.OUT / "v3-ballot.json").read_text())
assert len(_b["questions"]) >= 14 and all(c in _b["committees"] for q in _b["questions"] for c in q["committees"])
for _c, _x in _b["committees"].items():
    assert _x["side"] in ("yes", "no", "") and (not _x["side"] or _x["source"].startswith("http")), (_c, _x["side"])
    assert abs(sum(d[2] for d in _x["donors"]) + _x["small"] - _x["raised"]) < 2 + len(_x["donors"]), (_c, _x["raised"])
    assert abs(_x["raised"] - (one(f"SELECT SUM(total) FROM network_flow WHERE to_id = 'va-cf-{_c}'") or 0)) < 1, _c
assert one("SELECT COUNT(*) FROM bill_routine WHERE bill_id IN (SELECT bill_id FROM assignment)") == 0
assert one("SELECT COUNT(*) FROM bill_subject WHERE bill_id IN (SELECT bill_id FROM assignment) OR subject_id NOT IN (SELECT id FROM subject)") == 0 < one("SELECT COUNT(*) FROM bill_subject")
_rows, _coms = json.loads((server.OUT / "v3-bills.json").read_text()), json.loads((server.OUT / "v3-committees.json").read_text())
assert all(not r[11] or (r[11] in _coms and not _coms[r[11]][2]) for r in _rows) and all(len(r[13]) == len(r[6]) and not (r[6] and r[14]) for r in _rows) and sum(bool(r[11]) for r in _rows) == one("SELECT COUNT(DISTINCT bill_id) FROM bill_committee")  # each bill under one full committee
_tv = json.loads((server.OUT / "v3-topic-votes.json").read_text())
_live, _mem = {i for i, in con.execute("SELECT id FROM topic")}, {i for i, in con.execute("SELECT id FROM member")}
assert set(_tv) <= _mem and all(t in _live and a + b > 0 for rs in _tv.values() for t, a, b in rs)
assert sum(bool(q["topics"]) for q in _b["questions"]) >= 9 and all(t[0] in _live and t[1] in ("A", "B", "mixed") for q in _b["questions"] for t in q["topics"])
assert one("SELECT COUNT(DISTINCT a.bill_id) FROM assignment a JOIN bill b ON b.id = a.bill_id WHERE b.kind = 'resolution'") >= 45  # the constitutional amendments (raters/new_topics.py)
assert one("SELECT COUNT(DISTINCT b.id) FROM bill b JOIN roll_call r ON r.bill_id = b.id WHERE b.session = '20261' AND b.number IN ('HJ1', 'HJ2', 'HJ3') AND r.stage = 'final passage' AND r.body = 'House'") == 3
_CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}|\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b", re.I)
for _f in [server.OUT / "v3-ballot.json", server.OUT / "v3-acts.json", *(server.OUT / "v3/budget").glob("*.json")]:
    _hit = _CONTACT.search(re.sub(r"https?://[^\s\"]+", "", _f.read_text()))
    assert not _hit, (_f.name, _hit.group(0))
# Every kind of measure (views.measures): each once, on live topics with an end for each, and none of them a bill.
_m = json.loads((server.OUT / "v3-measures.json").read_text())
_rows, _bills = _m["rows"], {b[0] for b in json.loads((server.OUT / "v3-bills.json").read_text())}
assert len({r[0] for r in _rows}) == len(_rows) and not {r[0] for r in _rows} & _bills and {r[15] for r in _rows} == {"honor", "ballot", "order"}
assert all(len(r[6]) == len(r[13]) and not (r[6] and (r[12] is not None or r[14])) for r in _rows) and all(r[12] == "honor" and not r[6] for r in _rows if r[15] == "honor")
assert {i for ts in _m["axes"].values() for t in ts for i in t[2] + t[3]} <= {r[0] for r in _rows if r[6]}
print(f"other views: {len(_b['questions'])} ballot questions, {len(_b['committees'])} committees on them, {len(_tv)} members with topic votes")

# Years: the list of governments states the months the money covers, and each year's file holds what the database holds.
import datetime  # noqa: E402
_lo, _hi = one("SELECT MIN(date) || ' ' || MAX(date) FROM contribution").split()
_month = lambda d: datetime.date.fromisoformat(d).strftime("%b %Y")
_gov = next(g for g in json.loads((app / "static/governments.json").read_text())["governments"] if g["id"] == "us-va")
assert _gov["money"] == f"{_month(_lo)} – {_month(_hi)}", _gov["money"]
# The front page's examples are pages that exist, with votes, topics and news behind them.
_x, _ex = lambda f: json.loads((server.OUT / f).read_text()), _gov["examples"]
_checks = re.findall(r"\{ record: '([^']+)', .*? found: '([^']+)'", (server.OUT.parents[2] / "src/v3home.ts").read_text(encoding="utf-8"))
_record = _x("v3-transparency.json")
_missing, _held = {i for g in _record["gaps"] for i in g["items"]}, {i["id"] for g in _record["groups"] for i in g["items"] if i["status"] == "file"}
assert len(_checks) == 4 and all(i in (_held - _missing if found == "Found" else _missing) for i, found in _checks), _checks
assert _ex["bill"] in {b[0] for b in _x("v3-bills.json")} and _ex["topic"] in {t["id"] for t in _x("topics.json")["topics"]}
assert _x("v3/bill/" + _ex["bill"] + ".json")["rolls"] and _x("v3/bill/" + _ex["bill"] + ".json")["topics"]
assert _x("v2/member/" + _ex["legislator"] + ".json")
assert _x("news.json").get(_ex["politician"]) and _x("evidence.json")["funders"].get(_ex["funder"]), "an example with no news or no research"
_years, _months = (json.loads((server.OUT / "v3-flows.json").read_text())[k] for k in ("years", "months"))
assert _years == [str(y) for y in range(int(_lo[:4]), int(_hi[:4]) + 1)]
assert _months[0] == _lo[:7] and _months[-1] == _hi[:7] and _months == [f"{y}-{m:02}" for y in _years for m in range(1, 13) if _lo[:7] <= f"{y}-{m:02}" <= _hi[:7]]
for _y in [*_years, *_months]:
    _f = json.loads((server.OUT / f"v3-{'year' if len(_y) == 4 else 'month'}-{_y}.json").read_text())
    _raised = dict(zip(_f["people"], _f["raised"]))
    _due = one("SELECT SUM(amount) FROM contribution WHERE politician_id = 'va-member-S0019' AND date LIKE '" + _y + "%'") or 0
    assert (_due > 0 or len(_y) > 4) and abs(_raised.get("va-member-S0019", 0) - _due) < 1, (_y, _due)
    assert abs(sum(x for to in _f["to"].values() for _, x in to) + sum(x for _, to, _w in _f["small"].values() for _, x in to) - sum(_f["raised"])) < 5000, _y
_q = json.loads((server.OUT / "v3-quarters.json").read_text())
assert abs(sum(map(sum, _q["of"].values())) - one("SELECT SUM(amount) FROM contribution")) < 5000

# One name for a politician on every page, and the top search reads this list: the statewide office holders are in it.
_seats = json.loads((server.OUT / "v3-politicians.json").read_text())
assert all(len({p[0] for p in e[2]}) == len(e[2]) for s in _seats for e in s[3]), "a candidate twice in one race"
_named = {p[0]: p[1] for s in _seats for e in s[3] for p in e[2]}
_wide = {p[0]: p[1] for p in json.loads((server.OUT / "v3-gifts.json").read_text())["statewide"]}
assert not {(n, _named[i]) for i, n in _wide.items() if not i.startswith("va-member-") and _named[i] != n}
assert {"Abigail D. Spanberger", "Jay C. Jones"} <= set(_named.values())
