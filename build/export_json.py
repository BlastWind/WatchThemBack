"""Write the JSON files the page reads, from app/trackva.db into app/static/data/us-va/ (one folder per government).

Run by governments/us-va/normalize/build_db.py. The TypeScript server only serves these files; which end a vote moved toward is
decided here, as part of the data build.
"""
import json, re, shutil, sqlite3, sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "governments/us-va/normalize"))
import lis  # noqa: E402

APP = Path(__file__).resolve().parent.parent / "app"
DB = APP / "trackva.db"
OUT = APP / "static" / "data" / "us-va"  # shortcut: Virginia is the only government built; the reorg's shared build takes the id as an argument.
BODIES = ("House", "Senate")
SAFE_ID = re.compile(r"[A-Za-z0-9-]+")  # ids become file names


def orient(end, vote, centrality="main"):
    """Which end a vote moved toward: Yes on an end-A bill is A, No on it is B, the reverse for end-B bills.
    None for mixed bills, for bills where the topic is only a side provision, and for X and A (did not vote),
    which are never a position."""
    if end not in ("A", "B") or vote not in ("Y", "N") or centrality != "main":
        return None
    return end if vote == "Y" else "B" if end == "A" else "A"


def bill_vote(motion, vote):
    """A committee vote read as a vote on the bill: Yes on a motion to report is a Yes on the bill, Yes on a
    motion to kill is a No on the bill, and the reverse for No. "" for any other motion, which has no
    direction. X and A (did not vote) stay as they are."""
    if motion not in ("report", "kill"):
        return ""
    return {"Y": "N", "N": "Y"}.get(vote, vote) if motion == "kill" else vote


def contested(yeas, nays):
    """Contested: the smaller of yeas and nays is at least 10% of their sum."""
    return yeas + nays > 0 and min(yeas, nays) * 10 >= yeas + nays


def cell(end, vote, centrality="main"):
    """One matrix cell: A or B (counted), y or n (a vote on a mixed or side-provision bill, not counted),
    - (did not vote)."""
    return orient(end, vote, centrality) or (vote.lower() if vote in ("Y", "N") else "-")


def db():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def plain(x):
    """sqlite rows to dicts, all the way down, so json can write them."""
    if isinstance(x, sqlite3.Row):
        return dict(x)
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    return [plain(v) for v in x] if isinstance(x, list) else x


MEMBER_SQL = ("SELECT m.id, m.body, m.party, m.district, n.name FROM member m "
              "JOIN names n ON n.id = m.id AND n.valid_to IS NULL ")
BILL_SQL = ("SELECT b.id, n.name AS number, b.title_raw AS title, b.lis_url, a.topic_id, a.end, a.reason, a.basis, a.centrality, "
            "o.outcome, o.chamber AS outcome_chamber, o.place AS outcome_place, o.date_raw AS outcome_date, o.outcome_raw "
            "FROM assignment a JOIN bill b ON b.id = a.bill_id JOIN names n ON n.id = b.id AND n.valid_to IS NULL "
            "LEFT JOIN outcome o ON o.bill_id = b.id ")


def last_name(m):
    return re.sub(r",? (Jr\.|Sr\.|II|III|IV)$", "", m["name"]).split()[-1].lower()


def by_number(n):
    return bill_sort({"number": n})


def bill_sort(b):
    """'HB 19' before 'HB 20', and the latest regular session (its bills carry no year) before 'HB 19 (2025)', that before 2024's."""
    prefix, digits, *year = b["number"].split(" ")
    return -int(year[0].strip("()")) if year else -9999, prefix, int(digits)


assert sorted(["HB 2 (2024)", "SB 1", "HB 20", "HB 9 (2025)", "HB 3"], key=lambda n: bill_sort({"number": n})) == ["HB 3", "HB 20", "SB 1", "HB 9 (2025)", "HB 2 (2024)"]


SPLITS = {}  # roll call id -> {party letter: [yeas, nays]}; filled by load_splits


DVOTES = None  # direction_votes(), computed once per export


def load_splits(con):
    """How each party voted on every roll call, from the members' own votes (the exact split, no cut-off)."""
    if not SPLITS:
        for rc, party, y, n in con.execute("SELECT v.roll_call_id, m.party, SUM(v.vote = 'Y'), SUM(v.vote = 'N') "
                                           "FROM member_vote v JOIN member m ON m.id = v.member_id GROUP BY 1, 2"):
            if y or n:
                SPLITS.setdefault(rc, {})[party or "?"] = [y, n]
    return SPLITS


def tally(r):
    return {"yeas": r["yeas"], "nays": r["nays"], "contested": contested(r["yeas"], r["nays"]), "division": r["division"],
            "by_party": SPLITS.get(r["id"], {}),
            "date": r["date_raw"], "history_raw": r["history_raw"], "lis_url": r["lis_url"]}


def committee_tally(r):
    """One committee or subcommittee roll call, for a bill's row on the topic page."""
    out = dict(tally(r), body=r["body"], stage=r["stage"], name=r["committee"], motion=r["motion"])
    del out["lis_url"]  # none stored for committee votes
    if "failed" in r["motion_raw"].lower():
        out["failed"] = True  # the motion did not carry, e.g. "Failed to report"
    return out


def direction_votes(con):
    """{(member_id, direction_id): {bill number: side}}: the side (1 or 2) of each direction a member's final passage
    vote moved toward. Counted as the topic pages count: main placements on end A or B, Yes or No. A bill reaches a
    direction through the tagged topics it was placed on directly; a bill whose tagged topics put it on both sides
    of one direction is left out of that direction."""
    side = {}  # (bill, direction) -> sides end A of the bill's topics stands on, after the bill's own end
    for r in con.execute("SELECT a.bill_id, a.end, d.direction_id, d.end_a_side FROM assignment a "
                         "JOIN topic_direction d ON d.topic_id = a.topic_id WHERE a.centrality = 'main' AND a.end IN ('A','B')"):
        s = r["end_a_side"] if r["end"] == "A" else 3 - r["end_a_side"]
        side.setdefault(r["bill_id"], {}).setdefault(r["direction_id"], set()).add(s)
    out = {}
    for r in con.execute("SELECT r.bill_id, n.name AS number, v.member_id, v.vote FROM roll_call r JOIN member_vote v ON v.roll_call_id = r.id "
                         "JOIN names n ON n.id = r.bill_id AND n.valid_to IS NULL WHERE r.stage = 'final passage' AND v.vote IN ('Y','N')"):
        for d, sides in side.get(r["bill_id"], {}).items():
            if len(sides) == 1:
                s = next(iter(sides))
                out.setdefault((r["member_id"], d), {})[r["number"]] = s if r["vote"] == "Y" else 3 - s
    return out


def api_directions(con, q):
    """Every approved direction: its tagged topics, and each chamber's parties' votes toward either side."""
    dvotes = direction_votes(con)
    party = {m["id"]: (m["body"], m["party"] or "?") for m in con.execute(MEMBER_SQL)}
    out = []
    for d in con.execute("SELECT * FROM direction ORDER BY id"):
        topics = [dict(t) for t in con.execute("SELECT t.id, t.question, t.end_a, t.end_b, x.end_a_side, x.basis FROM topic_direction x "
                                               "JOIN topic t ON t.id = x.topic_id WHERE x.direction_id = ? ORDER BY t.question", (d["id"],))]
        parties = {}
        for (mid, did), bills in dvotes.items():
            if did == d["id"]:
                body, p = party[mid]
                c = parties.setdefault(body, {}).setdefault(p, {"members": 0, "side_1": 0, "side_2": 0})
                c["members"] += 1
                for s in bills.values():
                    c[f"side_{s}"] += 1
        out.append(dict(d, topics=topics, parties=parties))
    return {"directions": out}


def api_meta(con, q):
    out = dict(con.execute("SELECT key, value FROM meta").fetchall())
    held = {r[0] for r in con.execute("SELECT DISTINCT session FROM bill")}
    out["sessions"] = [[s, n] for s, n in [*reversed(lis.SESSIONS.items()), (lis.FILED_BEFORE, "Carried over from 2022")] if s in held]
    out["basis"] = [r[0] for r in con.execute("SELECT DISTINCT basis FROM assignment ORDER BY basis")]
    out["names"] = json.loads((Path(__file__).resolve().parents[1] / "governments/us-va/names.json").read_text(encoding="utf-8"))  # what the shared views call things here
    return out


SWAP = {"A": "B", "B": "A", "mixed": "mixed"}


def descendants(con, topic_id):
    """The narrower topics under one topic, at any depth: [(child id, flipped toward this topic)]."""
    kids = {}
    for r in con.execute("SELECT child_id, parent_id, ends FROM topic_parent"):
        kids.setdefault(r["parent_id"], []).append((r["child_id"], r["ends"] == "flipped"))
    out, todo = [], [(topic_id, False)]
    while todo:
        t, flip = todo.pop()
        for c, f in kids.get(t, []):
            out.append((c, flip ^ f))
            todo.append((c, flip ^ f))
    return out


def topic_bills(con, topic_id):
    """A topic's bills: its own, and those of its narrower topics, with ends turned to this topic's ends and
    "via" naming the narrower topic. A bill on the topic itself keeps that row."""
    rows = [dict(b, via=None) for b in con.execute(BILL_SQL + "WHERE a.topic_id = ?", (topic_id,))]
    seen = {b["id"] for b in rows}
    for c, flip in descendants(con, topic_id):
        q, = con.execute("SELECT question FROM topic WHERE id = ?", (c,)).fetchone()
        for b in con.execute(BILL_SQL + "WHERE a.topic_id = ?", (c,)):
            if b["id"] not in seen:
                seen.add(b["id"])
                rows.append(dict(b, end=SWAP[b["end"]] if flip else b["end"], via={"id": c, "question": q}))
    return rows


def api_topics(con, q):
    hot = {r["bill_id"] for r in con.execute("SELECT bill_id, yeas, nays FROM roll_call WHERE stage = 'final passage'") if contested(r["yeas"], r["nays"])}
    tags = {}
    for r in con.execute("SELECT topic_id, subject_id FROM topic_subject ORDER BY subject_id"):
        tags.setdefault(r["topic_id"], []).append(r["subject_id"])
    parent = dict(con.execute("SELECT child_id, parent_id FROM topic_parent").fetchall())
    topics = {t["id"]: dict(t, subject_ids=tags[t["id"]], parent_id=parent.get(t["id"]),
                            bills={"A": 0, "B": 0, "mixed": 0}, contested={"A": 0, "B": 0, "mixed": 0})
              for t in con.execute("SELECT id, question, end_a, end_b, status FROM topic ORDER BY id")}
    for t in topics.values():  # counts include the narrower topics' bills, as the topic page does
        for b in topic_bills(con, t["id"]):
            t["bills"][b["end"]] += 1
            t["contested"][b["end"]] += b["id"] in hot
    return {"subjects": [dict(s) for s in con.execute("SELECT id, name FROM subject WHERE id IN (SELECT subject_id FROM topic_subject) ORDER BY name")],
            "topics": list(topics.values())}


def api_topic(con, q):
    load_splits(con)
    topic = con.execute("SELECT id, question, end_a, end_b, status FROM topic WHERE id = ?", (q.get("id", ""),)).fetchone()
    if not topic:
        return None
    bills = sorted((dict(b, votes={}, committee=[]) for b in topic_bills(con, topic["id"])), key=bill_sort)
    by_id = {b["id"]: b for b in bills}
    up = con.execute("SELECT p.parent_id AS id, t.question FROM topic_parent p JOIN topic t ON t.id = p.parent_id "
                     "WHERE p.child_id = ?", (topic["id"],)).fetchone()
    down = con.execute("SELECT p.child_id AS id, t.question FROM topic_parent p JOIN topic t ON t.id = p.child_id "
                       "WHERE p.parent_id = ? ORDER BY t.question", (topic["id"],)).fetchall()
    subjects = con.execute("SELECT s.id, s.name FROM topic_subject x JOIN subject s ON s.id = x.subject_id "
                           "WHERE x.topic_id = ? ORDER BY s.name", (topic["id"],)).fetchall()
    cast, in_committee = {}, {}  # (body, member) -> {bill: vote}; in_committee holds votes already read as votes on the bill
    # Stored order: floor votes, then committee votes in the order of the bill's history.
    marks = ",".join("?" * len(by_id)) or "NULL"  # a topic with no bills matches no roll call
    for r in con.execute(f"SELECT r.* FROM roll_call r WHERE r.bill_id IN ({marks}) AND r.stage != 'floor' ORDER BY r.rowid", list(by_id)):
        floor = r["stage"] == "final passage"
        if floor:
            by_id[r["bill_id"]]["votes"][r["body"]] = tally(r)
        else:
            by_id[r["bill_id"]]["committee"].append(committee_tally(r))
        for v in con.execute("SELECT member_id, vote FROM member_vote WHERE roll_call_id = ?", (r["id"],)):
            if floor:
                cast.setdefault((r["body"], v["member_id"]), {})[r["bill_id"]] = v["vote"]
            elif as_bill := bill_vote(r["motion"], v["vote"]):
                votes = in_committee.setdefault((r["body"], v["member_id"]), {})
                if as_bill in ("Y", "N") or r["bill_id"] not in votes:  # the member's last Yes or No on a motion with a direction
                    votes[r["bill_id"]] = as_bill
    members = {m["id"]: dict(m) for m in con.execute(MEMBER_SQL)}
    cells = lambda votes, cols: [cell(b["end"], votes[b["id"]], b["centrality"]) if b["id"] in votes else "" for b in cols]
    chambers = {}
    for body in BODIES:
        cols = [b for b in bills if body in b["votes"]]
        # Decided in committee: no final passage vote in this chamber, and a committee vote there on a motion with a direction.
        ccols = [b for b in bills if body not in b["votes"] and any(c["body"] == body and c["motion"] != "other" for c in b["committee"])]
        rows = [dict(members[mid], cells=cells(cast.get((body, mid), {}), cols), ccells=cells(in_committee.get((body, mid), {}), ccols))
                for mid in sorted({mid for bd, mid in [*cast, *in_committee] if bd == body})]
        chambers[body] = {"bills": [b["id"] for b in cols], "cbills": [b["id"] for b in ccols],
                          "members": sorted((r for r in rows if any(r["cells"] + r["ccells"])), key=last_name)}
    directions = con.execute("SELECT d.id, d.name, d.side_1, d.side_2, x.end_a_side, x.basis FROM topic_direction x "
                             "JOIN direction d ON d.id = x.direction_id WHERE x.topic_id = ? ORDER BY d.id", (topic["id"],)).fetchall()
    return {"topic": dict(topic), "subjects": subjects, "parent": up, "children": down, "directions": directions, "bills": bills,
            "chambers": chambers}


def api_member(con, q):
    load_splits(con)
    member = con.execute(MEMBER_SQL + "WHERE m.id = ?", (q.get("id", ""),)).fetchone()
    if not member:
        return None
    topics = {}
    for r in con.execute(
            "SELECT t.id AS topic_id, t.question, t.end_a, t.end_b, n.name AS number, b.lis_url AS bill_url, a.end, a.centrality, "
            "a.reason, r.id, r.yeas, r.nays, r.division, r.date_raw, r.history_raw, r.lis_url, r.stage, r.committee, r.motion, r.body, v.vote "
            "FROM member_vote v JOIN roll_call r ON r.id = v.roll_call_id JOIN bill b ON b.id = r.bill_id "
            "JOIN names n ON n.id = b.id AND n.valid_to IS NULL JOIN assignment a ON a.bill_id = b.id "
            "JOIN topic t ON t.id = a.topic_id WHERE v.member_id = ? AND r.stage != 'floor' ORDER BY t.id, r.rowid", (member["id"],)):
        t = topics.setdefault(r["topic_id"], {"id": r["topic_id"], "question": r["question"], "end_a": r["end_a"],
                                              "end_b": r["end_b"], "bills": {}})
        # One entry per bill: the member's final passage vote if there is one, and their committee votes on it
        # nested under it. Kept compact (no tally fields: the raw line prints the tally), because the member
        # files are the bulk of the page data.
        row = t["bills"].setdefault(r["number"], {"number": r["number"], "lis_url": r["bill_url"], "end": r["end"],
                                                  "centrality": r["centrality"], "reason": r["reason"]})
        vote = r["vote"] if r["vote"] in ("Y", "N") else "did not vote"
        if r["stage"] == "final passage":
            if "tally" in row and row["tally"]["body"] != r["body"]:  # they changed chamber mid-session and voted on the bill in both
                row["earlier"] = {"vote": row["vote"], "tally": row["tally"]}
            row.update(vote=vote, toward=orient(r["end"], r["vote"], r["centrality"]), tally=dict(tally(r), body=r["body"]))
        else:
            toward = orient(r["end"], bill_vote(r["motion"], r["vote"]), r["centrality"])
            row.setdefault("committee", []).append({
                "stage": r["stage"], "motion": r["motion"], "vote": vote, "date": r["date_raw"], "history_raw": r["history_raw"],
                # The raw line of a full committee's vote names the committee; a subcommittee's does not.
                **({"name": r["committee"]} if r["stage"] == "subcommittee" else {}), **({"toward": toward} if toward else {})})
    for t in topics.values():
        t["bills"] = sorted(t["bills"].values(), key=bill_sort)
    dvotes = DVOTES if DVOTES is not None else direction_votes(con)
    directions = []
    for d in con.execute("SELECT id, name, side_1, side_2 FROM direction ORDER BY id"):
        bills = dvotes.get((member["id"], d["id"]), {})
        if bills:
            directions.append(dict(d, side_1_bills=sorted((b for b, s in bills.items() if s == 1), key=by_number),
                                   side_2_bills=sorted((b for b, s in bills.items() if s == 2), key=by_number)))
    return {"member": dict(member), "topics": list(topics.values()), "directions": directions}


def api_members(con, q):
    return sorted((dict(m) for m in con.execute(MEMBER_SQL)), key=last_name)


def export():
    con = db()
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "topic").mkdir(parents=True)
    (OUT / "member").mkdir()
    write = lambda path, data: (OUT / path).write_text(json.dumps(plain(data), separators=(",", ":")), encoding="utf-8")
    global DVOTES
    DVOTES = direction_votes(con)
    index, members = api_topics(con, {}), api_members(con, {})
    topics = index["topics"]
    write("meta.json", api_meta(con, {}))
    write("topics.json", index)
    write("members.json", members)
    write("directions.json", api_directions(con, {}))
    for kind, rows, make in (("topic", topics, api_topic), ("member", members, api_member)):
        for r in rows:
            assert SAFE_ID.fullmatch(r["id"]), r["id"]
            write(f"{kind}/{r['id']}.json", make(con, {"id": r["id"]}))
    con.close()
    return len(topics), len(members)


if __name__ == "__main__":
    print("wrote %d topic and %d member files" % export())
