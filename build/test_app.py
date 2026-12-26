"""What must hold for every government: python3 -I build/test_app.py <government>, after a build. What is known of one government only is in its own test."""
import csv, re, sqlite3, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / 'raters')]
import build_issues, government as G, export_json as server  # noqa: E402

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
_kt, _ka, _rec = build_issues.merge_topics(_t, _a, _m)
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
# The contested rule: the smaller side is at least 10% of the sum.
assert server.contested(90, 10) and server.contested(10, 90) and server.contested(21, 19)
assert not server.contested(91, 9) and not server.contested(40, 0) and not server.contested(0, 0)

# How divided a roll call was.
dv = build_issues.division
assert dv([("D", "Y")] * 50 + [("R", "Y")] * 45 + [("R", "N")] * 3) == "near-unanimous"
assert dv([("D", "Y")] * 51 + [("R", "N")] * 46 + [("R", "Y")] * 2) == "party-line"
assert dv([("D", "Y")] * 30 + [("D", "N")] * 21 + [("R", "N")] * 49) == "cross-party"
assert dv([("D", "Y")] * 51 + [("R", "N")] * 46 + [("", "N")]) == ""  # a voter with no party known
assert dv([("D", "Y")] * 5 + [("R", "N")] * 5 + [("R", "X")] * 3) == "party-line"  # did not vote: ignored
assert dv([]) == "" and dv([("D", "X")]) == ""

# The page: the two banned words (AGENTS.md, "Stay neutral") are nowhere in what a visitor is served.
app = Path(__file__).resolve().parents[1] / "app"
# Checked in our own wording (the page and the topic wording), not in bill titles, which are the government's own text.
BANNED = re.compile(r"\b(pro\b(?! quo| rata)|anti\b(?!-discrimination))", re.I)
PAGE = sorted((app / "src").glob("v3*.ts"))
assert len(PAGE) > 5
for f in PAGE + [app / "static/index.html", G.HOME / "offices.json", G.HOME / "transparency.json"]:
    assert not BANNED.search(f.read_text()), f
import json  # noqa: E402
for t in json.loads((server.OUT / "topics.json").read_text())["topics"]:
    assert not BANNED.search(" ".join((t["question"], t["end_a"], t["end_b"]))), t["id"]
assert not any("innerHTML" in f.read_text() for f in PAGE)

# After a build.
assert G.DB.exists(), "run build/build_all.py first"
con = sqlite3.connect(G.DB)
one = lambda sql: con.execute(sql).fetchone()[0]
VOTED = one("SELECT COUNT(*) FROM roll_call") > 0  # a government may publish its money, or its office holders, and no vote
assert one("SELECT COUNT(*) FROM assignment WHERE bill_id NOT IN (SELECT id FROM bill)") == 0
assert one("SELECT COUNT(*) FROM assignment WHERE topic_id NOT IN (SELECT id FROM topic)") == 0
for table in ("member", "bill", "topic"):  # every entity has exactly one current name
    assert one(f"SELECT COUNT(*) FROM {table} t WHERE (SELECT COUNT(*) FROM names n WHERE n.id = t.id AND n.valid_to IS NULL) != 1") == 0
assert one("SELECT COUNT(*) FROM roll_call WHERE stage NOT IN ('final passage', 'floor', 'committee', 'subcommittee')") == 0
assert one("SELECT COUNT(*) FROM roll_call WHERE stage IN ('committee', 'subcommittee') AND "
           "(committee = '' OR motion NOT IN ('report', 'kill', 'other') OR motion_raw = '')") == 0
assert one("SELECT COUNT(*) FROM roll_call WHERE stage IN ('final passage', 'floor') AND (committee != '' OR motion != '')") == 0
# The counts kept with a roll call are its named votes, counted.
assert one("SELECT COUNT(*) FROM (SELECT r.id FROM roll_call r JOIN member_vote v ON v.roll_call_id = r.id GROUP BY r.id, r.bill_id HAVING SUM(v.vote = 'Y') != r.yeas OR SUM(v.vote = 'N') != r.nays)") == 0
# Every vote sits in the chamber it was cast in, and in the voter's own chamber unless the ledger joined their ids from both.
import ledger as LG  # noqa: E402
_kept = LG.people(Path(__file__).resolve().parents[1])
_both = {b for a, b in _kept.items() if "-member-" in a}
assert one("SELECT COUNT(*) FROM member_vote v JOIN roll_call r ON r.id = v.roll_call_id WHERE r.body != v.body") == 0
assert {i for i, in con.execute("SELECT DISTINCT v.member_id FROM member_vote v JOIN member m ON m.id = v.member_id WHERE v.body != m.body")} <= _both
# A joined id is nowhere in the tables; the page sends its old address to the id kept.
for _t, _c in (("member", "id"), ("politician", "id"), ("member_vote", "member_id"), ("candidacy", "politician_id"), ("contribution", "politician_id"), ("payment", "politician_id")):
    assert not {i for i, in con.execute(f"SELECT DISTINCT {_c} FROM {_t}")} & set(_kept), (_t, _c)
assert json.loads((G.PAGE / "v2.json").read_text())["joined"] == _kept
assert one("SELECT COUNT(*) FROM member_vote WHERE member_id NOT IN (SELECT id FROM member)") == 0
# Seats: members on a chamber's official list hold distinct districts, or as many as the body gives each (names.json, "seats"; a blank district is the whole place); a member who left never shares a district
# with someone they sat beside (H0206's filings say 81, McQuinn's seat).
SEATS = {b["name"]: b.get("seats", 1) for b in G.NAMES["bodies"]}
for body in G.BODIES:
    per = con.execute("SELECT district, COUNT(*) FROM member WHERE body = ? AND seat_source LIKE 'official%' GROUP BY 1", (body,)).fetchall()
    assert per and all(n <= SEATS[body] for district, n in per if district), (body, per)
assert not {body for body, in con.execute("""SELECT DISTINCT a.body FROM member a JOIN member b ON a.body = b.body AND a.district = b.district AND a.id < b.id
              WHERE a.district != '' AND EXISTS (SELECT 1 FROM member_vote x JOIN member_vote y USING (roll_call_id)
                                                 WHERE x.member_id = a.id AND y.member_id = b.id AND x.body = a.body)""") if SEATS[body] == 1}
assert one("SELECT COUNT(*) FROM member WHERE seat_source IS NULL OR (district = '' AND seat_source = '')") == 0
assert one("SELECT COUNT(*) FROM topic_subject WHERE subject_id NOT IN (SELECT id FROM subject)") == 0
assert one("SELECT COUNT(*) FROM topic WHERE id NOT IN (SELECT topic_id FROM topic_subject)") == 0  # every topic has a subject
assert one("SELECT COUNT(*) FROM topic_parent WHERE child_id NOT IN (SELECT id FROM topic) OR parent_id NOT IN (SELECT id FROM topic)") == 0
assert one("SELECT COUNT(*) FROM assignment WHERE topic_id IN (SELECT from_id FROM topic_merge)") == 0  # no bill on a folded topic
for name in (_first := one("SELECT MIN(id) FROM topic"), next(iter(con.execute("SELECT id FROM topic ORDER BY id DESC")))[0]):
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
assert json.loads((data / f"topic/{_first}.json").read_text()) == server.plain(server.api_topic(server.db(), {"id": _first}))
assert len(list((data / "member").iterdir())) == one("SELECT COUNT(*) FROM member")
print("tables and issue pages agree")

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

# Packs (build/pack.py): what the page reads is what the build steps wrote, nothing lost and nothing stale, in few files.
import pack  # noqa: E402
_index, _n = json.loads((server.OUT / "pack/index.json").read_text()), 0
for _f in pack.FOLDERS:
    if _f not in _index:
        assert not any((server.OUT / _f).glob('*.json')), (_f, "not packed")
        continue
    _to, _got = server.OUT / "pack" / _f.replace("/", "-"), {}
    for _k in range(_index[_f]["n"]):
        _d = json.loads((_to / f"{_k}.json").read_text())
        assert all(pack.slot(i, _index[_f]["n"]) == _k for i in _d)
        _got.update(_d)
    _got.update({i: json.loads((_to / f"own/{i}.json").read_text()) for i in _index[_f]["own"]})
    assert _got == {p.stem: json.loads(p.read_text()) for p in (server.OUT / _f).glob("*.json")}, (_f, "packs are stale: run build/pack.py")
    _n += len(_got)
print(f"packs: {_n} pages in {sum(1 for _ in (server.OUT / 'pack').rglob('*.json'))} files")

# In office: the page shows whoever is on a chamber's own list, one for each seat, and nobody who left.
_ms = json.loads((server.OUT / "v2.json").read_text())["members"]
assert {m["id"] for m in _ms if not m.get("left")} == {i for i, in con.execute("SELECT id FROM member WHERE seat_source LIKE 'official%'")}
assert _ms

# Donors (build/build_v3.py): each is in one place, as a file, in `more`, or inside the one total; no person under the naming line is named.
_g = json.loads((server.OUT / "v3-gifts.json").read_text())
_more = {d[0]: d for d in _g["more"]}
assert len(_more) == len(_g["more"]) and not set(_more) & (set(_g["gifts"]) | set(_g["gave"])), "a donor counted twice"
assert all(sum(x for es in d[3:] for _, x in es) >= _g["small"]["under"] - 5 for d in _more.values() if d[2] == "individual")
_won = [i for i, p in enumerate(_g["statewide"]) if any(r[2].startswith("won") for r in p[4])]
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
print(f"pictures: {sum(not i.startswith('funder-') for i in _pics)} portraits, {sum(i.startswith('funder-') for i in _pics)} logos")

# The money web (build_v3.py, flows()): one place for each donor, own payments only, ballot measures apart, people who lost named as such.
_w = json.loads((server.OUT / "v3-flows.json").read_text())
_new = {d[0]: d for d in _w["donors"]}
assert len(_new) == len(_w["donors"]) and not set(_new) & (set(_g["gifts"]) | set(_more)) and set(_new) <= set(_w["flow"]), "a donor counted twice"
_back = one("SELECT TOTAL(total) FROM network_flow WHERE total < 0")  # refunded more than the filings we hold say was given: below zero, and never drawn (v3money.ts)
assert all(x >= _back - 1 for f in _w["flow"].values() for x in f if x is not None)
_lost = [p for p in _w["ran"] if p[6] == "Lost"]
assert not {p[0] for p in _w["ran"]} & set(_g["members"]) and all(any(r[1] >= G.NAMES["results_from"] and r[2].startswith("lost") for r in p[4]) for p in _lost)
print(f"money web: {len(_w['flow'])} donors ({len(_new)} who gave nothing to anyone in office or were too small there), {len(_lost)} people who lost")

# The views beside the main ones (build/views.py): money for a ballot question is what its committees received, every side is one of the two or left open,
# every topic vote belongs to a member and a live topic, and no address, phone or email is in them.
_b = json.loads((server.OUT / "v3-ballot.json").read_text())
assert all(c in _b["committees"] for q in _b["questions"] for c in q["committees"])
for _c, _x in _b["committees"].items():
    assert _x["side"] in ("yes", "no", "") and (not _x["side"] or _x["source"].startswith("http")), (_c, _x["side"])
    assert abs(sum(d[2] for d in _x["donors"]) + _x["small"] - _x["raised"]) < 2 + len(_x["donors"]), (_c, _x["raised"])
    assert abs(_x["raised"] - (one(f"SELECT SUM(total) FROM network_flow WHERE to_id = '{G.PREFIX}-cf-{_c}'") or 0)) < 1, _c
assert one("SELECT COUNT(*) FROM bill_routine WHERE bill_id IN (SELECT bill_id FROM assignment)") == 0
assert one("SELECT COUNT(*) FROM bill_subject WHERE bill_id IN (SELECT bill_id FROM assignment) OR subject_id NOT IN (SELECT id FROM subject)") == 0
_rows, _coms = json.loads((server.OUT / "v3-bills.json").read_text()), json.loads((server.OUT / "v3-committees.json").read_text())
assert all(not r[11] or (r[11] in _coms and not _coms[r[11]][2]) for r in _rows) and all(len(r[13]) == len(r[6]) and not (r[6] and r[14]) for r in _rows) and sum(bool(r[11]) for r in _rows) == one("SELECT COUNT(DISTINCT bill_id) FROM bill_committee")  # each bill under one full committee
_tv = json.loads((server.OUT / "v3-topic-votes.json").read_text())
_live, _mem = {i for i, in con.execute("SELECT id FROM topic")}, {i for i, in con.execute("SELECT id FROM member")}
assert set(_tv) <= _mem and all(t in _live and a + b > 0 for rs in _tv.values() for t, a, b in rs)
assert all(t[0] in _live and t[1] in ("A", "B", "mixed") for q in _b["questions"] for t in q["topics"])
_CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}|\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b", re.I)
for _f in [server.OUT / "v3-ballot.json", server.OUT / "v3-acts.json", *(server.OUT / "v3/budget").glob("*.json")]:
    _hit = _CONTACT.search(re.sub(r"https?://[^\s\"]+", "", _f.read_text()))
    assert not _hit, (_f.name, _hit.group(0))
# Every kind of measure (views.measures): each once, on live topics with an end for each, and none of them a bill.
_m = json.loads((server.OUT / "v3-measures.json").read_text())
_rows, _bills = _m["rows"], {b[0] for b in json.loads((server.OUT / "v3-bills.json").read_text())}
assert len({r[0] for r in _rows}) == len(_rows) and not {r[0] for r in _rows} & _bills and {r[15] for r in _rows} <= {"honor", "ballot", "order"}
assert all(len(r[6]) == len(r[13]) and not (r[6] and (r[12] is not None or r[14])) for r in _rows) and all(r[12] == "honor" and not r[6] for r in _rows if r[15] == "honor")
assert {i for ts in _m["axes"].values() for t in ts for i in t[2] + t[3]} <= {r[0] for r in _rows if r[6]}
print(f"other views: {len(_b['questions'])} ballot questions, {len(_b['committees'])} committees on them, {len(_tv)} members with topic votes")

# Years: the list of governments states the months the money covers, and each year's file holds what the database holds.
import datetime  # noqa: E402
_span = one("SELECT MIN(date) || ' ' || MAX(date) FROM contribution")  # None: no filings loaded yet
_lo, _hi = _span.split() if _span else ("", "")
_month = lambda d: datetime.date.fromisoformat(d).strftime("%b %Y")
_gov = next(g for g in json.loads((app / "static/governments.json").read_text())["governments"] if g["id"] == G.ID)
assert not _span or _gov["money"] == f"{_month(_lo)} – {_month(_hi)}", _gov["money"]
_years, _months = (json.loads((server.OUT / "v3-flows.json").read_text())[k] for k in ("years", "months"))
assert _months == sorted({m for m, in con.execute("SELECT substr(date, 1, 7) FROM contribution UNION SELECT month FROM network_flow_month")}) and _years == sorted({m[:4] for m in _months})
_who = _span and one("SELECT politician_id FROM contribution GROUP BY 1 ORDER BY COUNT(DISTINCT substr(date, 1, 4)) DESC, SUM(amount) DESC")  # whoever raised money in the most years
for _y in [*_years, *_months]:
    _f = json.loads((server.OUT / f"v3-{'year' if len(_y) == 4 else 'month'}-{_y}.json").read_text())
    _raised = dict(zip(_f["people"], _f["raised"]))
    _due = one("SELECT SUM(amount) FROM contribution WHERE politician_id = '" + _who + "' AND date LIKE '" + _y + "%'") or 0
    assert abs(_raised.get(_who, 0) - _due) < 1, (_y, _due)
    assert abs(sum(x for to in _f["to"].values() for _, x in to) + sum(x for _, to, _w in _f["small"].values() for _, x in to) - sum(_f["raised"])) < 5000, _y
_q = json.loads((server.OUT / "v3-quarters.json").read_text())
assert abs(sum(map(sum, _q["of"].values())) - (one("SELECT SUM(amount) FROM contribution") or 0)) < 5000

# One name for a politician on every page, and the top search reads this list: the statewide office holders are in it.
_seats = json.loads((server.OUT / "v3-politicians.json").read_text())
assert all(len({p[0] for p in e[2]}) == len(e[2]) for s in _seats for e in s[3]), "a candidate twice in one race"
_named = {p[0]: p[1] for s in _seats for e in s[3] for p in e[2]}
_wide = {p[0]: p[1] for p in json.loads((server.OUT / "v3-gifts.json").read_text())["statewide"]}
assert not {(n, _named[i]) for i, n in _wide.items() if not "-member-" in i and _named[i] != n}
