"""Build app/trackva.db and the page data in app/static/data/us-va/.

Run: python3 -I governments/us-va/normalize/build_db.py
Reads the LIS 2026 bulk CSVs, the topic files in data/axes/energy/final/ and two months of campaign
finance report headers, as data only. Everything it writes stays inside app/.
"""
import csv, json, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(W / "raters")]  # -I leaves the script's folder off the path
from build_axes_energy import floor_votes  # noqa: E402  (floor and final passage logic lives there)
from build_partB import clean, norm, read_csv  # noqa: E402
import ledger as LG  # noqa: E402  (every merge and topic-tree ruling: data/ledger/rulings.csv)

LIS = W / "data/samples/06_bill_text/2026_csv"
ROSTERS = W / "data/samples/08_rosters/2026_csv"
ROSTER = ROSTERS / "Members.csv"
AXES = W / "data/axes/session2026/final"  # the 2026 bill placements (assignments.csv), every subject
SECOND = W / "data/axes/session2026/second_rater/verdicts.csv"  # optional: a second blind rater's verdict per placement
RULINGS = W / "data/axes/session2026/second_rater/rulings.csv"  # the user's rulings where the two raters differed
SECOND_BASIS = {"agreed": "agreed by two raters, not checked by a person"}  # any other verdict: the raters differ

DIRECTIONS = W / "data/axes/directions/directions.json"  # cross-subject directions, each with two sides
DIRECTION_TAGS = W / "data/axes/directions/two_raters/tags.csv"  # optional: (topic, direction) tags two raters agreed on
WORDING_APPROVED = W / "data/axes/directions/wording_approved.csv"  # directions whose name and sides the user approved
VOTE_TEST = W / "data/axes/directions/two_raters/vote_test.csv"  # optional: whether votes along each direction hang together
REGISTRY = W / "data/registry/topics.json"  # every topic, every jurisdiction and session (raters/topic_registry.py)
OFFICIAL = W / "data/samples/08_rosters/official_districts.csv"  # district and party from the chambers' own member lists
MONEY_PARTY = W / "data/money/member_party.csv"  # optional: party and district found from more months of filings
REPORTS = [W / "data/samples/01_contributions/raw" / m / "Report.csv" for m in ("2025_07", "2025_10")]
DB = W / "app/trackva.db"

JUR = "va"
SESSION_CODE, SESSION_NAME = "20261", "2026 regular session"
SESSION_START = "2026-01-14"  # first day of the session: the earliest date these files attest a name
RETRIEVED = "2026-12-17"
LIS_FILES = "https://lis.blob.core.windows.net/lisfiles/20261/"
BODY = {"H": "House", "S": "Senate"}
TALLY = re.compile(r"\((\d+)-Y (\d+)-N")
# Committee vote ids (data/findings/legislation.md): H14V2610034 is House committee 14, H14003V2610048 its
# subcommittee 003, S2V1869 Senate committee 2 (not zero-padded). Senate subcommittee votes are not in these files.
COMMITTEE_VOTE = re.compile(r"([HS])(\d{1,2})(\d{3})?V\d+")

KEPT = LG.people(W)  # {id folded in: id kept}: one person who held two ids


def member_id(lis_id):
    mid = f"{JUR}-member-{lis_id}"
    return KEPT.get(mid, mid)


SCHEMA = """
CREATE TABLE names (id TEXT, kind TEXT, name TEXT, valid_from TEXT, valid_to TEXT, jurisdiction TEXT, source TEXT);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE member (id TEXT PRIMARY KEY, jurisdiction TEXT, body TEXT, lis_id TEXT UNIQUE, name_raw TEXT,
                     party TEXT, district TEXT, party_source_raw TEXT, seat_source TEXT);
CREATE TABLE bill (id TEXT PRIMARY KEY, jurisdiction TEXT, body TEXT, session TEXT, number TEXT, title_raw TEXT,
                   lis_url TEXT);
-- shortcut: subjects are the top level of the topic tree, kept as a flat table, fold into one tree when a
-- second level is needed.
CREATE TABLE subject (id TEXT PRIMARY KEY, name TEXT);
CREATE TABLE topic (id TEXT PRIMARY KEY, jurisdiction TEXT, body TEXT, question TEXT, end_a TEXT, end_b TEXT,
                    status TEXT);
-- Subjects are tags, not homes (the user, 2026-12-19): a topic carries every subject it was drafted under,
-- including the subjects of topics folded into it. basis: 'drafted under' or 'from <folded topic id>'.
CREATE TABLE topic_subject (topic_id TEXT, subject_id TEXT, basis TEXT, PRIMARY KEY (topic_id, subject_id));
-- The topic tree (ledger rulings "narrower"): child_id is a narrower case of parent_id. ends 'flipped' means the
-- child's end A is toward the parent's end B. A bill on a child counts toward its parents too.
CREATE TABLE topic_parent (child_id TEXT PRIMARY KEY, parent_id TEXT, ends TEXT, basis TEXT);
-- centrality: 'main' if the topic is what the bill is mainly about, 'secondary' for a side provision (shown,
-- never counted in a member's score).
CREATE TABLE assignment (bill_id TEXT, topic_id TEXT, jurisdiction TEXT, body TEXT, end TEXT, reason TEXT,
                         basis TEXT, centrality TEXT);
CREATE TABLE roll_call (id TEXT, bill_id TEXT, jurisdiction TEXT, body TEXT, stage TEXT, history_raw TEXT,
                        date_raw TEXT, yeas INTEGER, nays INTEGER, printed_yeas INTEGER, printed_nays INTEGER,
                        lis_url TEXT, committee TEXT, motion TEXT, motion_raw TEXT, division TEXT,
                        PRIMARY KEY (id, bill_id));
-- stage: 'final passage', 'committee' or 'subcommittee'. committee, motion (report, kill, other) and motion_raw
-- are filled for the last two only. division: near-unanimous, party-line, cross-party or '' (see division()).
-- How each bill ended: outcome is one of OUTCOMES or '' (not found by us); chamber and place say where, if the
-- line names it; outcome_raw is the history line that decided it.
CREATE TABLE outcome (bill_id TEXT PRIMARY KEY, jurisdiction TEXT, outcome TEXT, chamber TEXT, place TEXT,
                      date_raw TEXT, outcome_raw TEXT);
-- A topic folded into another because both asked one question (ledger rulings "same"). Its bills now sit on
-- into_id; ends 'flipped' means its end A was the kept topic's end B, so its bills' ends were swapped.
CREATE TABLE topic_merge (from_id TEXT PRIMARY KEY, into_id TEXT, ends TEXT, from_question TEXT, basis TEXT);
-- Committee (a hidden noun): standing committees and their subcommittees (parent_id), who sits on each, and the
-- bills referred to each committee. LIS gives no roles (chair) and no dates for seats: not found by us.
CREATE TABLE committee (id TEXT PRIMARY KEY, jurisdiction TEXT, body TEXT, parent_id TEXT, code TEXT, name TEXT, source TEXT);
CREATE TABLE committee_seat (committee_id TEXT, member_id TEXT, session TEXT, source TEXT, PRIMARY KEY (committee_id, member_id));
-- One row per referral line in the bill's history ("Referred to Committee on Finance", "Rereferred from A to B").
CREATE TABLE bill_committee (bill_id TEXT, committee_id TEXT, date_raw TEXT, history_raw TEXT);
-- Directions that cut across subjects (data/axes/directions/). Only directions whose name and two sides the user
-- approved for publishing are loaded; wording_basis says who approved them and when.
-- vote_test: one plain sentence from scripts/directions_v2.py test, run on the previous build's votes ('' if not run).
CREATE TABLE direction (id TEXT PRIMARY KEY, name TEXT, side_1 TEXT, side_2 TEXT, guidance TEXT, wording_basis TEXT,
                        vote_test TEXT);
-- end_a_side: 1 if the topic's end A is on the direction's side 1 (and end B on side 2), 2 the other way round.
CREATE TABLE topic_direction (topic_id TEXT, direction_id TEXT, end_a_side INTEGER, reason TEXT, basis TEXT,
                              PRIMARY KEY (topic_id, direction_id));
CREATE TABLE member_vote (roll_call_id TEXT, member_id TEXT, jurisdiction TEXT, body TEXT, vote TEXT,
                          PRIMARY KEY (roll_call_id, member_id));
"""


SWAP = {"A": "B", "B": "A", "mixed": "mixed"}


def merge_topics(topics, assigns, merges):
    """Fold each merged topic into the one kept. merges: [{from_topic, into_topic, ends, basis}]. A chain (a into b,
    b into c) resolves to c, with flips composed. A bill on both topics keeps one row: the shared end if they agree;
    if not, the kept topic's own reading (it was judged against the wording that survives), or 'mixed' if neither
    row was on the kept topic; 'main' if either row is main. Returns (topics, assignments, [(from, into, ends,
    question, basis)])."""
    by_id = {t["id"]: t for t in topics}
    step = {}
    for m in merges:
        assert m["ends"] in ("aligned", "flipped"), m
        assert m["from_topic"] in by_id and m["into_topic"] in by_id, f"merge names an unknown topic: {m}"
        assert m["from_topic"] not in step, f"topic merged twice: {m['from_topic']}"
        step[m["from_topic"]] = (m["into_topic"], m["ends"] == "flipped", m["basis"])
    def final(t):
        flip, seen = False, set()
        while t in step:
            assert t not in seen, f"merge loop at {t}"
            seen.add(t)
            t, f, _ = step[t]
            flip ^= f
        return t, flip
    out, where = [], {}
    for a in assigns:
        t, flip = final(a["topic_id"])
        native = a["topic_id"] == t  # this row was judged against the kept topic itself
        a = dict(a, topic_id=t, end=SWAP[a["end"]] if flip else a["end"], _native=native)
        k = (a["bill_number"], t)
        if k not in where:
            where[k] = len(out)
            out.append(a)
            continue
        b = out[where[k]]
        agreed = b["end"] if b["end"] == a["end"] else b["end"] if b["_native"] else a["end"] if a["_native"] else "mixed"
        out[where[k]] = dict(b, end=agreed, _native=a["_native"] or b["_native"],
                             centrality="main" if "main" in (a["centrality"], b["centrality"]) else "secondary",
                             reason=b["reason"] if b["reason"] == a["reason"] else b["reason"] + " / " + a["reason"],
                             basis=b["basis"] + "; topics merged")
    record = []
    for f, (_, _, basis) in sorted(step.items()):
        t, flip = final(f)
        record.append((f, t, "flipped" if flip else "aligned", by_id[f]["question"], basis))
    for a in out:
        del a["_native"]
    return [t for t in topics if t["id"] not in step], out, record


def person_key(name):
    """(last name, set of given names) for matching one person across two spellings. Initials, titles and
    suffixes are dropped; a quoted nickname counts as a given name."""
    toks = re.findall(r"[a-z][a-z'\-]*", name.lower().replace(".", ""))
    toks = [t for t in toks if t not in {"jr", "sr", "ii", "iii", "iv", "mr", "mrs", "ms", "dr", "hon", "miss"}]
    return (toks[-1], {t for t in toks[:-1] if len(t) > 1}) if toks else ("", set())


def match_parties(members, reports):
    """members: [(lis_id, name)]. Returns {lis_id: (party letter, district, raw text of the matched rows)}.
    A match needs the same last name and one shared given name on a House or Senate candidate committee,
    and every matched row must name the same party. District is taken only from rows for the member's
    own chamber, and only if they all agree. No match, or any disagreement, leaves the field blank."""
    cands = []
    for r in reports:
        office = r["OfficeSought"].lower()
        ch = "H" if "house" in office else "S" if "senate" in office else ""  # these files hold no federal offices
        if ch and r["CandidateName"].strip():
            cands.append((person_key(r["CandidateName"]), ch, r))
    out = {}
    for lis_id, name in members:
        last, given = person_key(name)
        rows = [(ch, r) for (cl, cg), ch, r in cands if cl == last and cg & given]
        parties = {r["Party"].strip() for _, r in rows}
        if len(parties) != 1:
            continue
        letter = {"Democratic": "D", "Republican": "R", "Independent": "I"}.get(parties.pop(), "")
        dists = {str(int(m.group(1))) for ch, r in rows if ch == lis_id[0] for m in [re.search(r"(\d+)", r["District"])] if m}
        raw = sorted({f"{r['CandidateName'].strip()} | {r['Party']} | {r['OfficeSought']} | {r['District']}" for _, r in rows})
        if letter:
            out[lis_id] = (letter, dists.pop() if len(dists) == 1 else "", "; ".join(raw))
    return out


def motion_kind(desc):
    """The motion a committee voted on, from its history line: report (advance the bill), kill (pass by
    indefinitely, table, continue to a later year) or other. It names the motion, not the outcome:
    on "Failed to report (6-Y 8-N)" the motion was to report, and the 6 voted for the bill."""
    d = desc.lower()
    # shortcut: a kill motion that failed is "other" (3 lines in 2026, and one of them, HB539, prints 7-Y 3-N,
    # so which way a Yes went is unclear), orient them when LIS's vote page for one has been read.
    if re.search(r"failed to recommend (laying|passing|striking|continuing)", d):
        return "other"
    if re.search(r"\b(reported from|recommends reporting|failed to (report|recommend reporting))", d):
        return "report"
    # Striking a bill is usually done at its own sponsor's request: a courtesy, not a position on the bill.
    if re.search(r"stricken|striking", d):
        return "other"
    if re.search(r"pass(ed|ing) by indefinitely|tabled in|laying on the table|continu", d):
        return "kill"
    return "other"


# How a bill ended, from its history lines. Each pattern is tried on every line, and the last line that matches
# any of them decides (a bill continued, then left in committee, ended "left in committee"; a vetoed bill whose
# veto was overridden ended "became law"). The patterns come from the line shapes in
# data/samples/04_bill_history/2026_history_shapes.txt and data/findings/legislation.md.
OUTCOME_LINES = [
    (r"approved by governor\s*-\s*chapter", "became law"),
    (r"without (the )?governor'?s signature|notwithstanding the objections", "became law"),
    (r"^assigned chapter \d+|^acts of assembly chapter text( reprinted)? \(chap\d+\)", "became law"),
    (r"vetoed by (the )?governor", "vetoed"),
    (r"^(left in |passed by indefinitely in|failed to report|tabled in|failed to recommend reporting)", "died in committee"),
    (r"^continued (to (next session|20\d\d) in|pursuant to)", "continued to next session"),
    (r"^stricken at (the )?request of (the )?patron", "withdrawn by its patron"),
    (r"^stricken from (the )?docket", "stricken from the docket"),
    (r"^incorporated (into|by)", "incorporated into another bill"),
    (r"failed to pass from conference|conference report rejected|conference report agreed to by each chamber \(failed\)", "died in conference"),
    (r"^(read third time and )?defeated by (house|senate)|^failed to pass in (house|senate)", "defeated on the floor"),
]
OUTCOMES = [o for _, o in OUTCOME_LINES] + ["continued, then left in committee"]


def mdy(d):
    """'2/18/2026' -> (2026, 2, 18); blank or odd -> (0, 0, 0), which sorts first."""
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", d.strip())
    return (int(m.group(3)), int(m.group(1)), int(m.group(2))) if m else (0, 0, 0)


def carried_over_end(outcome, bill_row):
    """History.csv stops at the summer; Bills.csv is newer. A bill continued to the next session that Bills.csv
    marks Failed and Carried_over was later left in committee (data/findings/legislation.md): say so, and keep
    Bills.csv's last action as the raw text. Returns (outcome, extra raw text)."""
    if outcome == "continued to next session" and bill_row["Failed"].strip() == "Y" and bill_row["Carried_over"].strip() == "Y":
        last = max((bill_row["Last_house_action_date"], bill_row["Last_house_action"]),
                   (bill_row["Last_senate_action_date"], bill_row["Last_senate_action"]), key=lambda x: mdy(x[0]))
        return "continued, then left in committee", f"Bills.csv last action: {last[1].strip()} ({last[0].strip()})"
    return outcome, ""


def bill_outcome(lines):
    """lines: [(date, history line)] in History.csv order. Returns (outcome, chamber letter, place, date, raw line):
    the last line matching one of OUTCOME_LINES. place is the committee named after " in " or " by ", if any.
    ("", "", "", "", "") when no line matches: shown as "outcome not found by us", never guessed."""
    got = ("", "", "", "", "")
    for date, raw in lines:
        m = re.match(r"([HS]) (.*)", raw)
        ch, text = (m.group(1), m.group(2)) if m else ("", raw)
        for pattern, outcome in OUTCOME_LINES:
            if re.search(pattern, text.strip().lower()):
                place = re.search(r"\b(?:in|by) ((?:[A-Z][\w,']*\s?(?:and |of |for )?)+)", text)
                where = place.group(1).strip(" ,") if place and outcome not in ("became law", "vetoed") else ""
                if outcome == "died in committee" and text.lower().startswith("left in "):
                    where = re.sub(r"^left in (committee )?", "", text, flags=re.I).strip()
                got = (outcome, ch, re.sub(r"\s*\(.*$", "", where), date, raw)
                break
    return got


def division(cast):
    """How divided one roll call was. cast: [(party letter, vote)]; only Y and N count.
    near-unanimous: not contested (the smaller side is under 10% of Yes plus No, the rule export_json.py uses);
    party-line: contested, and in each of the two parties at least 90% voted one way, the two ways opposite;
    cross-party: any other contested vote. "" when it cannot be said: under two voters in a party, or a Yes or No
    from a member with no party known (independents included: they are not a party for this rule)."""
    yn = [(p, v) for p, v in cast if v in ("Y", "N")]
    y, n = sum(v == "Y" for _, v in yn), sum(v == "N" for _, v in yn)
    if y + n == 0:
        return ""
    if min(y, n) * 10 < y + n:
        return "near-unanimous"
    if any(p not in ("D", "R") for p, _ in yn):
        return ""
    way = {}
    for party in ("D", "R"):
        votes = [v for p, v in yn if p == party]
        if len(votes) < 2:
            return ""
        share = sum(v == "Y" for v in votes) / len(votes)
        way[party] = "Y" if share >= 0.9 else "N" if share <= 0.1 else ""
    return "party-line" if way["D"] and way["R"] and way["D"] != way["R"] else "cross-party"


def committee_names():
    """{(chamber letter, committee number): name} and {(chamber, committee, subcommittee number): name}."""
    coms = {(r["COM_COMNO"][0], int(r["COM_COMNO"][1:])): clean(r["COM_NAME"]) for r in read_csv(ROSTERS / "Committees.csv")}
    subs = {(r["CHAMBER"].strip(), int(r["COMMITTEE_NUMBER"].strip()[1:]), r["SUBCOMMITTEE_NUMBER"].strip()): clean(r["SUBCOMMITTEE_NAME"])
            for r in read_csv(ROSTERS / "SubCommittees.csv")}
    return coms, subs


REFERRED = re.compile(r"(?:Referred|Rereferred|Re-referred) (?:from .+? )?to (?:Committee (?:on|for) )?(.+?)(?: \(|$)", re.I)


def referrals(text):
    """The committee names a history line refers a bill to: 'Referred to Committee on Finance' -> ['Finance'];
    'Rereferred from A to B' -> ['B']; '... A and rereferred to B' -> ['A', 'B']."""
    m = REFERRED.search(text)
    return [n.strip() for n in re.split(r"\s+and rereferred to\s+", m.group(1))] if m else []


assert referrals("Referred to Committee on Finance and Appropriations") == ["Finance and Appropriations"]
assert referrals("Rereferred from Health to Appropriations") == ["Appropriations"]
assert referrals("Referred to Committee for Courts of Justice  and rereferred to Courts of Justice") == ["Courts of Justice", "Courts of Justice"]
assert referrals("Reported from Finance (12-Y 3-N)") == []


def load_committees(con, name, bill_id):
    """Committees, subcommittees and seats from the LIS roster files; bills linked to the committees their history
    lines refer them to. Returns counts for the build's printout."""
    coms, subs = committee_names()
    for (ch, n), cname in coms.items():
        cid = f"{JUR}-committee-{ch}{n:02d}"
        con.execute("INSERT INTO committee VALUES (?,?,?,?,?,?,?)", (cid, JUR, BODY[ch], None, f"{ch}{n:02d}", cname, LIS_FILES + "Committees.csv"))
        name(cid, "committee", cname, LIS_FILES + "Committees.csv")
    for (ch, n, sub), sname in subs.items():
        sid = f"{JUR}-committee-{ch}{n:02d}-{sub}"
        con.execute("INSERT INTO committee VALUES (?,?,?,?,?,?,?)", (sid, JUR, BODY[ch], f"{JUR}-committee-{ch}{n:02d}", f"{ch}{n:02d}-{sub}", sname, LIS_FILES + "SubCommittees.csv"))
        name(sid, "committee", sname, LIS_FILES + "SubCommittees.csv")
    members = {r[0] for r in con.execute("SELECT id FROM member")}
    seats = [(f"{JUR}-committee-{r['CMB_COMNO'].strip()}", member_id(r['CMB_MBRNO'].strip()), "CommitteeMembers.csv") for r in read_csv(ROSTERS / "CommitteeMembers.csv")]
    seats += [(f"{JUR}-committee-{r['COMMITTEE_NUMBER'].strip()}-{r['SUBCOMMITTEE_NUMBER'].strip()}", member_id(r['MEMBER_NUMBER'].strip()), "SubCommitteeMembers.csv")
              for r in read_csv(ROSTERS / "SubCommitteeMembers.csv")]
    known = {r[0] for r in con.execute("SELECT id FROM committee")}
    assert all(c in known for c, _, _ in seats), "a seat names a committee not in the committee files"
    kept = [(c, m, SESSION_NAME, LIS_FILES + f) for c, m, f in seats if m in members]
    con.executemany("INSERT OR IGNORE INTO committee_seat VALUES (?,?,?,?)", kept)
    by_name = {(ch, cname.lower()): f"{JUR}-committee-{ch}{n:02d}" for (ch, n), cname in coms.items()}
    links, unmatched = [], []
    for r in read_csv(LIS / "History.csv"):
        b = norm(r["Bill_id"])
        if b not in bill_id:
            continue
        chamber, _, text = r["History_description"].strip().partition(" ")
        for cname in referrals(text):
            cid = by_name.get((chamber, re.sub(r"\s+", " ", cname).lower()))
            (links if cid else unmatched).append((bill_id[b], cid, r["History_date"], r["History_description"].strip()))
    assert not unmatched, f"referral lines naming no known committee: {unmatched[:5]}"
    con.executemany("INSERT INTO bill_committee VALUES (?,?,?,?)", links)
    return len(coms), len(subs), len(kept), len(seats) - len(kept), len(links)


def committee_calls(numbers):
    """Committee and subcommittee roll calls with named votes for the bills in numbers, in History.csv order:
    (bill, vote id, chamber letter, stage, committee name, date, history line, [(member id, vote)])."""
    named = {}
    with open(LIS / "Vote.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.reader(f):
            if len(r) > 1:  # rows holding only a vote id have no member votes
                named[r[0].strip()] = [(m.strip(), v.strip()) for m, v in zip(r[1::2], r[2::2])]
    coms, subs = committee_names()
    out = []
    for r in read_csv(LIS / "History.csv"):
        b, ref = norm(r["Bill_id"]), r["History_refid"].strip()
        m = COMMITTEE_VOTE.fullmatch(ref)
        if b in numbers and m and ref in named:
            ch, com, sub = m.group(1), int(m.group(2)), m.group(3)
            name = coms.get((ch, com), "")
            if sub:  # an unknown subcommittee leaves the name blank, which the checks in test_app.py catch
                name = f"{name}, subcommittee {subs[ch, com, sub]}" if name and (ch, com, sub) in subs else ""
            out.append((b, ref, ch, "subcommittee" if sub else "committee", name, r["History_date"],
                        clean(r["History_description"]), named[ref]))
    return out


def load_directions(con, live):
    """The approved directions and the tags on live topics that two raters agreed on (scripts/directions_v2.py)."""
    approved = {r["direction_id"]: f"wording approved by the {r['decided_by']} ({r['date']})" for r in read_csv(WORDING_APPROVED)}
    dirs = [d for d in json.load(open(DIRECTIONS))["directions"] if d["id"] in approved]
    says = {r["direction"]: r["says"] for r in read_csv(VOTE_TEST)} if VOTE_TEST.exists() else {}
    con.executemany("INSERT INTO direction VALUES (?,?,?,?,?,?,?)",
                    [(d["id"], d["name"], d["side_1"], d["side_2"], d["guidance"], approved[d["id"]], says.get(d["id"], "")) for d in dirs])
    if not DIRECTION_TAGS.exists():
        return
    rows = [r for r in read_csv(DIRECTION_TAGS) if r["direction_id"] in approved]
    assert all(r["topic_id"] in live for r in rows), "a direction tag on a topic that is not live"
    con.executemany("INSERT INTO topic_direction VALUES (?,?,?,?,?)",
                    [(r["topic_id"], r["direction_id"], int(r["end_a_side"]), r["r1_reason"], r["basis"]) for r in rows])


def placements_after_merges():
    """The source placements carried through the topic merges, before any second-rater verdict or user ruling.
    scripts/second_rater_2026.py compares against this, never against the built database."""
    topics = [dict(t, subject=t["subjects"][0]) for t in json.loads(REGISTRY.read_text())["topics"]]
    with open(AXES / "assignments.csv", encoding="utf-8", newline="") as f:
        assigns = list(csv.DictReader(f))
    rulings = LG.load(LG.path(W))
    merges = [{"from_topic": a, "into_topic": b, "ends": r["detail"], "basis": f"{r['decided_by']}: {r['basis']}"}
              for (a, b), r in LG.current(rulings, "topic").items() if r["relation"] == "same"]
    return merge_topics(topics, assigns, merges)[1]


def build():
    registry = json.loads(REGISTRY.read_text())
    subjects = registry["subjects"]
    topics = [dict(t, subject=t["subjects"][0]) for t in registry["topics"]]
    with open(AXES / "assignments.csv", encoding="utf-8", newline="") as f:
        assigns = list(csv.DictReader(f))
    titles = {norm(r["Bill_id"]): r["Bill_description"] for r in read_csv(LIS / "Bills.csv")}
    with open(ROSTER, encoding="utf-8-sig", newline="") as f:
        roster = [(r["MBR_MBRNO"].strip(), r["MBR_NAME"]) for r in csv.DictReader(f)]
    reports = []
    for p in REPORTS:
        if not p.exists():  # Department of Elections files not fetched: parties come from MONEY_PARTY alone
            print(f"not found, skipped: {p.relative_to(W)}")
            continue
        with open(p, encoding="cp1252", newline="") as f:
            reports += list(csv.DictReader(f))

    rulings = LG.load(LG.path(W))
    merges = [{"from_topic": a, "into_topic": b, "ends": r["detail"], "basis": f"{r['decided_by']}: {r['basis']}"}
              for (a, b), r in LG.current(rulings, "topic").items() if r["relation"] == "same"]
    folded = {m["from_topic"] for m in merges}
    marked = {t["id"] for t in topics if t["status"] == "merged"}
    assert folded == marked, f"registry and ledger disagree on merged topics: {sorted(folded ^ marked)[:10]}"
    n_topics, drafted = len(topics), {t["id"]: t["subjects"] for t in topics}
    topics, assigns, merged_topics = merge_topics(topics, assigns, merges)
    print(f"topics merged by ruling: {len(merged_topics)} ({n_topics} -> {len(topics)})")
    tags = {(t["id"], s): t.get("tag_basis", {}).get(s, "drafted under") for t in topics for s in t["subjects"]}
    for frm, into, *_ in merged_topics:
        for s in drafted[frm]:
            tags.setdefault((into, s), f"from {frm}")
    tree = LG.topic_tree(rulings, {t["id"] for t in topics})
    parents = [(c, p, "flipped" if f else "aligned", LG.current(rulings, "topic").get((c, p), {}).get("decided_by", "")
                ) for c, (p, f) in sorted(tree.items())]
    print(f"topic tree: {len(parents)} narrower topics under {len({p for _, p, *_ in parents})} parents")
    # The user's rulings on placements the two raters differed on; an accepted rater-2 placement is added here,
    # before the bill list is made, so a bill it brings in gets its title and votes like any other.
    ruled = {}
    if RULINGS.exists():
        with open(RULINGS, encoding="utf-8", newline="") as f:
            ruled = {(r["bill_number"], r["topic_id"]): r for r in csv.DictReader(f)}
    for k, r in ruled.items():  # a placement only rater 2 made, accepted by the user
        if r["action"] == "add":
            assigns.append({"bill_number": k[0], "topic_id": k[1], "end": r["end"], "centrality": r["centrality"],
                            "reason": r["note"] or "placed by the second rater", "basis": "one rater"})
    numbers = sorted({norm(a["bill_number"]) for a in assigns})
    missing = [b for b in numbers if b not in titles]
    assert not missing, f"assigned bills not in Bills.csv: {missing}"
    bad = sorted({a["end"] for a in assigns} - {"A", "B", "mixed"})
    assert not bad, f"assignments.csv has ends other than A, B, mixed: {bad}"
    bad = sorted({a["centrality"] for a in assigns} - {"main", "secondary"})
    assert not bad, f"assignments.csv has centrality other than main, secondary: {bad}"
    assert {t["subject"] for t in topics} <= {s["slug"] for s in subjects}, "topic with an unknown subject"
    unknown = sorted({a["topic_id"] for a in assigns} - {t["id"] for t in topics})
    assert not unknown, f"assignments name topics not in topics.json: {unknown}"

    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    name = lambda id_, kind, text, source: con.execute(
        "INSERT INTO names VALUES (?,?,?,?,NULL,?,?)", (id_, kind, text, SESSION_START, JUR, source))

    # A member who changes chamber gets a new LIS id: the ledger says which id the person is kept under. Each vote keeps
    # the chamber it was cast in.
    parties = match_parties([(i, clean(n)) for i, n in roster], reports)
    if MONEY_PARTY.exists():  # fills blanks only; never overrides a match made here
        with open(MONEY_PARTY, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r["party"]:
                    parties.setdefault(r["member_id"].split("-")[-1], (r["party"], r["district"], "data/money/member_party.csv"))
    # District and party: the chamber's official member list first (governments/us-va/fetch/roster_fetch.py); it holds only members
    # serving now, so a member who left falls back to campaign filings, checked against the roster further down.
    official = {}
    if OFFICIAL.exists():
        with open(OFFICIAL, encoding="utf-8", newline="") as f:
            official = {r["lis_id"]: r for r in csv.DictReader(f)}
    for lis_id, raw in roster:
        party, district, source_raw = parties.get(lis_id, ("", "", ""))
        seat = "campaign filings (member not on the chamber's current list)" if district else ""
        if lis_id in official:
            o = official[lis_id]
            party, district = o["party"], o["district"]
            seat = f"official member list, {o['source_url']} (retrieved {o['retrieved']})"
        mid = f"{JUR}-member-{lis_id}"
        if mid in KEPT:
            continue
        con.execute("INSERT INTO member VALUES (?,?,?,?,?,?,?,?,?)",
                    (mid, JUR, BODY[lis_id[0]], lis_id, raw, party, district, source_raw, seat))
        name(mid, "legislator", clean(raw), LIS_FILES + "Members.csv")

    # Topics are shared across jurisdictions (plan.md), so their id carries no jurisdiction; the row records
    # the jurisdiction whose bills these drafts were made from, and no body.
    con.executemany("INSERT INTO subject VALUES (?,?)", [(s["slug"], s["name"]) for s in subjects])
    for t in topics:
        con.execute("INSERT INTO topic VALUES (?,?,?,?,?,?,?)",
                    (t["id"], JUR, "", t["question"], t["end_a"], t["end_b"], t["status"]))
        name(t["id"], "topic", t["question"], "data/registry/topics.json")
    con.executemany("INSERT INTO topic_merge VALUES (?,?,?,?,?)", merged_topics)
    con.executemany("INSERT INTO topic_subject VALUES (?,?,?)", [(t, s, b) for (t, s), b in sorted(tags.items())])
    con.executemany("INSERT INTO topic_parent VALUES (?,?,?,?)", parents)
    load_directions(con, {t["id"] for t in topics if t["status"] != "merged"})

    bill_id = {b: f"{JUR}-{SESSION_CODE}-{b}" for b in numbers}
    for b in numbers:
        prefix, digits = re.match(r"([A-Z]+)(\d+)", b).groups()
        con.execute("INSERT INTO bill VALUES (?,?,?,?,?,?,?)",
                    (bill_id[b], JUR, BODY[b[0]], SESSION_NAME, b, titles[b],
                     f"https://lis.virginia.gov/bill-details/{SESSION_CODE}/{b}"))
        name(bill_id[b], "bill", f"{prefix} {digits}", LIS_FILES + "BILLS.CSV")
    print("committees: %d, subcommittees %d, seats %d (%d naming no member of this session), referrals %d" % load_committees(con, name, bill_id))
    # A second rater's verdict (scripts/second_rater_2026.py) changes only the basis of a one-rater placement:
    # agreed, or the two raters differ (kept as rater 1 made it until the user rules). Its new placements are not added.
    second = {}
    if SECOND.exists():
        with open(SECOND, encoding="utf-8", newline="") as f:
            second = {(r["bill_number"], r["topic_id"]): r["verdict"] for r in csv.DictReader(f)}
    kept = []
    for a in assigns:
        k = (norm(a["bill_number"]), a["topic_id"])
        v = second.get(k)
        if v and a["basis"].startswith("one rater"):
            a = dict(a, basis=SECOND_BASIS.get(v, f"two raters differ ({v.replace('_', ' ')}), awaiting the user"))
        if k in ruled:
            r = ruled[k]
            if r["action"] == "drop":
                continue
            a = dict(a, end=r["end"], centrality=r["centrality"],
                     basis=f"two raters differed; ruled by the {r['decided_by']} ({r['date']})")
        kept.append(a)
    for a in kept:
        b = bill_id[norm(a["bill_number"])]
        con.execute("INSERT INTO assignment VALUES (?,?,?,?,?,?,?,?)",
                    (b, a["topic_id"], JUR, BODY[b.split("-")[-1][0]], a["end"].strip(), a["reason"], a["basis"], a["centrality"]))

    # shortcut: of the floor votes, final passage only (the last "passed" or "defeated by" line in each chamber,
    # as governments/us-va/normalize/build_axes_energy.py finds it), add second reading and other floor votes when a view needs them.
    votes, _ = floor_votes({b: i for i, b in enumerate(numbers)}, LIS)
    calls, seen = {}, set()
    for v in votes:
        if v["final_passage"] != "yes":
            continue
        rc = f"{JUR}-{SESSION_CODE}-vote-{v['vote_id']}"
        calls.setdefault((rc, v["bill_number"]), (v, []))[1].append(v["vote"])
        if (rc, v["member_id"]) not in seen:  # a block vote is one roll call attached to several bills
            seen.add((rc, v["member_id"]))
            con.execute("INSERT INTO member_vote VALUES (?,?,?,?,?)",
                        (rc, member_id(v["member_id"]), JUR, BODY[v["chamber"]], v["vote"]))
    for (rc, b), (v, cast) in calls.items():
        printed = TALLY.search(v["history_line"])
        con.execute("INSERT INTO roll_call VALUES (?,?,?,?,?,?,?,?,?,?,?,?,'','','','')",
                    (rc, bill_id[b], JUR, BODY[v["chamber"]], "final passage", v["history_line"], v["history_date"],
                     cast.count("Y"), cast.count("N"), *(map(int, printed.groups()) if printed else (None, None)),
                     # shortcut: the roll call link assumes History_refid is the id LIS uses in its vote-details
                     # address (route confirmed, id not confirmed), drop to the bill page if a link fails.
                     f"https://lis.virginia.gov/vote-details/{b}/{SESSION_CODE}/{v['vote_id']}"))

    # Committee stage, after the floor votes and in History.csv order: export_json.py reads roll calls in the
    # order they were stored to find a member's last committee vote on a bill.
    # shortcut: no link to LIS for a committee roll call (the vote-details address is unconfirmed even for
    # floor votes), add one when the address has been checked against the site.
    for b, ref, ch, stage, committee, date, desc, cast in committee_calls(set(numbers)):
        rc = f"{JUR}-{SESSION_CODE}-vote-{ref}"
        if con.execute("SELECT 1 FROM roll_call WHERE id = ? AND bill_id = ?", (rc, bill_id[b])).fetchone():
            continue  # History.csv lists the same roll call twice on a few bills
        for member, vote in cast:
            if (rc, member) not in seen:
                seen.add((rc, member))
                con.execute("INSERT INTO member_vote VALUES (?,?,?,?,?)", (rc, member_id(member), JUR, BODY[ch], vote))
        votes_cast = [v for _, v in cast]
        printed = TALLY.search(desc)
        con.execute("INSERT INTO roll_call VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'')",
                    (rc, bill_id[b], JUR, BODY[ch], stage, desc, date, votes_cast.count("Y"), votes_cast.count("N"),
                     *(map(int, printed.groups()) if printed else (None, None)), "", committee, motion_kind(desc),
                     re.sub(r"^[HS] |\s*\(\d+-Y.*$", "", desc)))

    # A member who left keeps the district from their filings only if no one on the official list holds it while
    # having sat beside them: on any shared roll call (a committee's an old district number, like 81 for H0206).
    for mid, body, d in con.execute("SELECT id, body, district FROM member WHERE district != '' AND seat_source LIKE 'campaign%'").fetchall():
        held = [m for m, in con.execute("SELECT id FROM member WHERE body = ? AND district = ? AND id != ? "
                                        "AND seat_source LIKE 'official%'", (body, d, mid))]
        if held and con.execute("SELECT 1 FROM member_vote a JOIN member_vote b USING (roll_call_id) "
                                "WHERE a.member_id = ? AND b.member_id = ? LIMIT 1", (mid, held[0])).fetchone():
            con.execute("UPDATE member SET district = '', seat_source = ? WHERE id = ?",
                        (f"not found by us: filings say {d}, held by {held[0]} who served alongside", mid))

    # How divided each roll call was, from the members' parties. Done after all votes are stored.
    party = dict(con.execute("SELECT id, party FROM member"))
    for (rc,) in con.execute("SELECT DISTINCT id FROM roll_call").fetchall():
        cast = [(party.get(m, ""), v) for m, v in con.execute("SELECT member_id, vote FROM member_vote WHERE roll_call_id = ?", (rc,))]
        con.execute("UPDATE roll_call SET division = ? WHERE id = ?", (division(cast), rc))

    history = {}
    for r in read_csv(LIS / "History.csv"):
        b = norm(r["Bill_id"])
        if b in bill_id:
            history.setdefault(b, []).append((r["History_date"], clean(r["History_description"])))
    bill_rows = {norm(r["Bill_id"]): r for r in read_csv(LIS / "Bills.csv")}
    for b in numbers:
        outcome, ch, place, date, raw = bill_outcome(history.get(b, []))
        outcome, extra = carried_over_end(outcome, bill_rows[b])
        con.execute("INSERT INTO outcome VALUES (?,?,?,?,?,?,?)", (bill_id[b], JUR, outcome, ch, place, date, raw + ("; " + extra if extra else "")))

    con.executemany("INSERT INTO meta VALUES (?,?)", [
        ("session", SESSION_NAME), ("retrieved", RETRIEVED), ("source_name", "Virginia Legislative Information System (LIS)"),
        ("source_url", "https://lis.virginia.gov/")])
    con.commit()

    for table in ("names", "member", "bill", "topic", "assignment", "roll_call", "member_vote", "outcome"):
        print(f"{table}: {con.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]} rows")  # table names are constants
    for body in BODY.values():
        n, = con.execute("SELECT COUNT(DISTINCT a.topic_id) FROM assignment a JOIN roll_call r ON r.bill_id = a.bill_id "
                         "WHERE r.body = ? AND r.stage = 'final passage'", (body,)).fetchone()
        print(f"topics with a final passage vote in the {body}: {n} of {len(topics)}")
    for row in con.execute("SELECT body, stage, motion, COUNT(*) FROM roll_call WHERE stage != 'final passage' "
                           "GROUP BY body, stage, motion ORDER BY body, stage, motion"):
        print("%s %s roll calls, motion %s: %d" % tuple(row))
    for row in con.execute("SELECT outcome, COUNT(*) FROM outcome GROUP BY outcome ORDER BY COUNT(*) DESC"):
        print("outcome %s: %d" % (row[0] or "(not found)", row[1]))
    for row in con.execute("SELECT stage, division, COUNT(*) FROM roll_call GROUP BY stage, division ORDER BY stage, division"):
        print("%s roll calls, %s: %d" % (row[0], row[1] or "(cannot say)", row[2]))
    for body in BODY.values():
        got, with_d, total = con.execute("SELECT SUM(party != ''), SUM(district != ''), COUNT(*) FROM member WHERE body = ?",
                                         (body,)).fetchone()
        print(f"party matched, {body}: {got} of {total} (district: {with_d})")
    con.close()


if __name__ == "__main__":
    build()
    sys.path.insert(0, str(W / "build"))
    import export_json
    print("page data: %d topic and %d member files in %s" % (*export_json.export(), export_json.OUT))
    print("campaign money is a separate step, run after this one: python3 -I governments/us-va/normalize/build_money.py")
