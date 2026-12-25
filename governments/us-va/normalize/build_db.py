"""Build app/trackva.db and the page data in app/static/data/us-va/.

Run: python3 -I governments/us-va/normalize/build_db.py
Reads the legislature's bulk files for every session we hold (lis.py), the topic placements in data/axes/ and campaign
finance report headers, as data only. Everything it writes stays inside app/.
"""
import csv, json, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(W / "raters")]  # -I leaves the script's folder off the path
from build_partB import clean, norm, read_csv  # noqa: E402
import lis  # noqa: E402  (every session's bulk files, read into one shape)
import ledger as LG  # noqa: E402  (every merge and topic-tree ruling: data/ledger/rulings.csv)

AXES = W / "data/axes/session2026/final"  # the 2026 bill placements (assignments.csv), every subject
SECOND = W / "data/axes/session2026/second_rater/verdicts.csv"  # optional: a second blind rater's verdict per placement
RULINGS = W / "data/axes/session2026/second_rater/rulings.csv"  # the user's rulings where the two raters differed
PLACEMENTS = [W / "data/axes/decided/placements.csv", W / "data/axes/cut_2024/placements.csv", W / "data/axes/all_sessions/placements.csv", W / "data/axes/amendments/placements.csv", W / "data/axes/broad_topics/final_placements.csv", W / "data/axes/held_out/final_placements.csv", W / "data/axes/unplaced/placements.csv"]  # the first file that names a bill and topic wins, so a decision comes before what raters said; every other bill's topics (raters/place_bills.py), and the constitutional amendments' (raters/new_topics.py)
DECIDED_OFF = [W / "data/axes/decided/off.csv", W / "data/axes/cut_2024/off.csv"]  # bills a decision, or a second look on the full summary, took off a topic
NOT_ROUTINE = W / "data/axes/cut_2024/not_routine.csv"  # called routine on a cut summary, on a topic since
SECOND_BASIS = {"agreed": "agreed by two raters, not checked by a person"}  # any other verdict: the raters differ

DIRECTIONS = W / "data/axes/directions/directions.json"  # cross-subject directions, each with two sides
DIRECTION_TAGS = [W / "data/axes/directions/two_raters/tags.csv", W / "data/axes/directions/broad_topics/tags.csv", W / "data/axes/measures/axis_tags.csv", W / "data/axes/unplaced/axis_tags.csv"]  # (topic, direction) tags two raters agreed on: the topics of 2026-12-19, and those added on 2026-12-23
BILL_SUBJECTS = W / "data/axes/bill_subjects/subjects.csv"  # the subjects of a bill on no topic (raters/bill_tags.py)
WORDING_APPROVED = W / "data/axes/directions/wording_approved.csv"  # directions whose name and sides the user approved
VOTE_TEST = W / "data/axes/directions/two_raters/vote_test.csv"  # optional: whether votes along each direction hang together
ROUTINE = [W / "data/axes/broad_topics/routine.csv", W / "data/axes/held_out/routine.csv", W / "data/axes/unplaced/routine.csv"]  # bills with no two ends, and what kind each is (raters/new_topics.py)
REGISTRY = W / "data/registry/topics.json"  # every topic, every jurisdiction and session (raters/topic_registry.py)
OFFICIAL = W / "data/samples/08_rosters/official_districts.csv"  # district and party from the chambers' own member lists
MONEY_PARTY = W / "data/money/member_party.csv"  # optional: party and district found from more months of filings
REPORTS = sorted((W / "data/samples/01_contributions/raw").glob("20[0-9][0-9]_[0-9][0-9]/Report.csv"))
DB = W / "app/trackva.db"

JUR = "va"
RETRIEVED = "2026-12-23"
FIRST_DAY = lis.START["20231"]  # the earliest date these files attest a name
SESSION_NAME = "2023 to 2026 sessions"
BODY = {"H": "House", "S": "Senate"}
TALLY = re.compile(r"\((\d+)-Y (\d+)-N")

KEPT = LG.people(W)  # {id folded in: id kept}: one person who held two ids


def member_id(lis_id):
    mid = f"{JUR}-member-{lis_id}"
    return KEPT.get(mid, mid)


SCHEMA = """
CREATE TABLE names (id TEXT, kind TEXT, name TEXT, valid_from TEXT, valid_to TEXT, jurisdiction TEXT, source TEXT);
CREATE INDEX names_id ON names (id);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE member (id TEXT PRIMARY KEY, jurisdiction TEXT, body TEXT, lis_id TEXT UNIQUE, name_raw TEXT,
                     party TEXT, district TEXT, party_source_raw TEXT, seat_source TEXT);
-- key: the bill in an address and a file name ('HB19' in the latest regular session, '2025-HB19' in any other). session: the session it was
-- introduced in. kind: 'bill' or 'resolution'; resolutions that only honour someone are not loaded.
CREATE TABLE bill (id TEXT PRIMARY KEY, jurisdiction TEXT, body TEXT, session TEXT, number TEXT, title_raw TEXT,
                   lis_url TEXT, key TEXT UNIQUE, kind TEXT);
-- Everyone who put their name to a bill: role is 'chief patron', 'chief co-patron' or 'co-patron'.
CREATE TABLE bill_patron (bill_id TEXT, member_id TEXT, role TEXT, PRIMARY KEY (bill_id, member_id, role));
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
-- Routine business: a bill two raters agreed has no two ends. A label, never a topic. kind is '' when they did not agree on it.
CREATE TABLE bill_routine (bill_id TEXT PRIMARY KEY, kind TEXT, basis TEXT);
-- The subjects of a bill on no topic, routine or not placed yet. A bill on a topic has its topics' subjects.
CREATE TABLE bill_subject (bill_id TEXT, subject_id TEXT, basis TEXT, PRIMARY KEY (bill_id, subject_id));
CREATE TABLE roll_call (id TEXT, bill_id TEXT, jurisdiction TEXT, body TEXT, stage TEXT, history_raw TEXT,
                        date_raw TEXT, yeas INTEGER, nays INTEGER, printed_yeas INTEGER, printed_nays INTEGER,
                        lis_url TEXT, committee TEXT, motion TEXT, motion_raw TEXT, division TEXT,
                        PRIMARY KEY (id, bill_id));
-- stage: 'final passage', 'floor' (any other vote of a chamber on the bill), 'committee' or 'subcommittee'. committee and motion
-- (report, kill, other) are filled for the last two only; motion_raw, what was voted on, for all but final passage. division: near-unanimous, party-line, cross-party or '' (see division()).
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
CREATE TABLE committee_seat (committee_id TEXT, member_id TEXT, session TEXT, source TEXT, PRIMARY KEY (committee_id, member_id, session));
-- One row per referral line in the bill's history ("Referred to Committee on Finance", "Rereferred from A to B").
CREATE INDEX seats_by_session ON committee_seat (session);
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
    (r"^enacted, chapter \d+|^assigned chapter \d+|^acts of assembly chapter text( reprinted)? \(chap\d+\)", "became law"),
    (r"vetoed by (the )?governor", "vetoed"),
    (r"^(left in |passed by indefinitely in|failed to report|tabled in|failed to recommend reporting)", "died in committee"),
    (r"^continued (to (next session|20\d\d) in|pursuant to)", "continued to next session"),
    (r"^stricken at (the )?request of (the )?patron", "withdrawn by its patron"),
    (r"^stricken from (the )?docket", "stricken from the docket"),
    (r"^stricken from (the )?(house|senate) calendar", "stricken from the calendar"),
    (r"^no further action taken", "died without a final vote"),
    (r"^incorporated (into|by)", "incorporated into another bill"),
    (r"failed to pass from conference|conference report rejected|conference report agreed to by each chamber \(failed\)", "died in conference"),
    (r"^(read third time and )?(defeated|rejected) by (house|senate)|^failed to pass in (house|senate)", "defeated on the floor"),
]
OUTCOMES = [o for _, o in OUTCOME_LINES] + ["continued, then left in committee", "agreed to"]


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
        m = re.match(r"([HSG]) (.*)", raw)
        ch, text = (m.group(1).replace("G", ""), m.group(2)) if m else ("", raw)
        for pattern, outcome in OUTCOME_LINES:
            if re.search(pattern, text.strip().lower()):
                place = re.search(r"\b(?:in|by) ((?:[A-Z][\w,']*\s?(?:and |of |for )?)+)", text)
                where = place.group(1).strip(" ,") if place and outcome not in ("became law", "vetoed") else ""
                if outcome == "died in committee" and text.lower().startswith("left in "):
                    where = re.sub(r"^left in (committee )?", "", text, flags=re.I).strip()
                got = (outcome, ch, re.sub(r"\s*\(.*$", "", where), date, raw)
                break
    return got


def resolution_outcome(lines):
    """A resolution is never signed: it is agreed to when its final text is printed 'as passed' by the chamber or chambers it needed. Any
    other end is read as a bill's."""
    done = [(d, x) for d, x in lines if re.search(r"bill text as passed", x, re.I)]
    return ("agreed to", done[-1][1][0], "", *done[-1]) if done else bill_outcome(lines)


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


def committee_names(session):
    """{(chamber letter, committee number): name} and {(chamber, committee, subcommittee number): name}, in one session."""
    coms = {(r["COM_COMNO"][0], int(r["COM_COMNO"][1:])): clean(r["COM_NAME"]) for r in lis.rows(session, "Committees.csv")}
    subs = {(r["CHAMBER"].strip(), int(r["COMMITTEE_NUMBER"].strip()[1:]), r["SUBCOMMITTEE_NUMBER"].strip()): clean(r["SUBCOMMITTEE_NAME"])
            for r in lis.rows(session, "SubCommittees.csv")}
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


def load_committees(con, name, bills):
    """Committees, subcommittees and the seats of every session from the LIS roster files; bills linked to the committees their history
    lines refer them to. A committee is its chamber and number, which LIS keeps from session to session: it goes by its latest name,
    and an earlier one is a dated label. Returns counts for the build's printout."""
    names, source = {}, {}
    for s in lis.FILES:
        coms, subs = committee_names(s)
        for (ch, n, *sub), cname in [*coms.items(), *subs.items()]:
            cid = f"{JUR}-committee-{ch}{n:02d}" + (f"-{sub[0]}" if sub else "")
            names.setdefault(cid, []).append((cname, s))
            source[cid] = lis.SOURCE[s] + ("SubCommittees.csv" if sub else "Committees.csv")
    for cid, said in names.items():
        now, code = said[-1][0], cid.split("-", 2)[2]
        con.execute("INSERT INTO committee VALUES (?,?,?,?,?,?,?)", (cid, JUR, BODY[code[0]], f"{JUR}-committee-{code[:3]}" if len(code) > 3 else None, code, now, source[cid]))
        spans = [(n, s) for i, (n, s) in enumerate(said) if not i or n != said[i - 1][0]]
        for (n, s), nxt in zip(spans, [*spans[1:], None]):
            name(cid, "committee", n, source[cid], lis.START[s], lis.START[nxt[1]] if nxt else None)
    members = {r[0] for r in con.execute("SELECT id FROM member")}
    seats = [(f"{JUR}-committee-{r['CMB_COMNO'].strip()}", member_id(r["CMB_MBRNO"].strip()), s, lis.SOURCE[s] + "CommitteeMembers.csv") for s in lis.FILES for r in lis.rows(s, "CommitteeMembers.csv")]
    seats += [(f"{JUR}-committee-{r['COMMITTEE_NUMBER'].strip()}-{r['SUBCOMMITTEE_NUMBER'].strip()}", member_id(r["MEMBER_NUMBER"].strip()), s, lis.SOURCE[s] + "SubCommitteeMembers.csv")
              for s in lis.FILES for r in lis.rows(s, "SubCommitteeMembers.csv")]
    listed = {(cid, s) for cid, said in names.items() for _, s in said}
    kept = [x for x in seats if x[1] in members and (x[0], x[2]) in listed]  # the 2023 to 2025 files still list seats on subcommittees that had ended
    assert len(kept) > 0.95 * len(seats), (len(kept), len(seats))
    con.executemany("INSERT OR IGNORE INTO committee_seat VALUES (?,?,?,?)", kept)
    by_name = {(cid.split("-")[2][0], n.lower()): cid for cid, said in names.items() for n, _ in said if len(cid.split("-")) == 3}
    links, unmatched = [], []
    for bid, b in bills.items():
        for date, line, *_ in b["lines"]:
            chamber, _, text = line.partition(" · vote")[0].partition(" ")
            for cname in referrals(text):
                plain = re.sub(r"\s+", " ", cname).lower().removeprefix("the ")  # "Privileges and Rereferred to Elections to Education and Health" is LIS's own slip
                cid = by_name.get((chamber, plain)) or by_name.get((chamber, plain.rsplit(" to ", 1)[-1]))
                (links if cid else unmatched).append((bid, cid, date, line))
    con.executemany("INSERT INTO bill_committee VALUES (?,?,?,?)", links)
    print("referral lines naming no known committee:", len(unmatched), sorted({r[3] for r in unmatched})[:6])
    assert len(unmatched) < 0.005 * len(links), unmatched[:5]
    return sum(len(c.split("-")) == 3 for c in names), sum(len(c.split("-")) > 3 for c in names), len(kept), len(seats) - len(kept), len(links)


def load_directions(con, live):
    """The approved directions and the tags on live topics that two raters agreed on (scripts/directions_v2.py)."""
    approved = {r["direction_id"]: f"wording approved by the {r['decided_by']} ({r['date']})" for r in read_csv(WORDING_APPROVED)}
    dirs = [d for d in json.load(open(DIRECTIONS))["directions"] if d["id"] in approved]
    says = {r["direction"]: r["says"] for r in read_csv(VOTE_TEST)} if VOTE_TEST.exists() else {}
    con.executemany("INSERT INTO direction VALUES (?,?,?,?,?,?,?)",
                    [(d["id"], d["name"], d["side_1"], d["side_2"], d["guidance"], approved[d["id"]], says.get(d["id"], "")) for d in dirs])
    rows = [r for p in DIRECTION_TAGS for r in read_csv(p) if r["direction_id"] in approved]
    assert all(r["topic_id"] in live for r in rows), "a direction tag on a topic that is not live"
    con.executemany("INSERT INTO topic_direction VALUES (?,?,?,?,?)",
                    [(r["topic_id"], r["direction_id"], int(r["end_a_side"]), r["r1_reason"], r["basis"]) for r in rows])


def load_bill_subjects(con):
    """Subjects of the bills on no topic. One placed on a topic since then takes its topic's subjects, and its row here is not used."""
    ids = dict(con.execute("SELECT key, id FROM bill WHERE id NOT IN (SELECT bill_id FROM assignment)"))
    con.executemany("INSERT INTO bill_subject VALUES (?,?,?)", [(ids[r["bill"]], r["subject_id"], r["basis"]) for r in read_csv(BILL_SUBJECTS) if r["bill"] in ids])
    con.execute("""INSERT INTO bill_subject SELECT bill_id, 'honors', 'by rule: every one that names, honors or marks a day' FROM bill_routine
        WHERE kind = 'honor' AND bill_id NOT IN (SELECT bill_id FROM assignment)""")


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
    bills, roster = lis.bills(), lis.members()
    now = lambda n: f"{JUR}-{lis.NOW}-{norm(n)}"  # the placements made for the 2026 session name a bill by its number
    assigns = [dict(a, bill_number=now(a["bill_number"])) for a in assigns]
    carried = {(b["file"], b["number"]): i for i, b in bills.items()}  # a carried-over bill was read once in each file that has it

    def held_as(a):
        i = f"{JUR}-{a['session']}-{a['bill_number']}"
        return i if i in bills else carried.get((a["session"], a["bill_number"])) or next(j for f in (lis.SAME_TERM.get(a["session"], ""), lis.FILED_BEFORE) for j in [f"{JUR}-{f}-{a['bill_number']}"] if j in bills)
    extra = {}
    off = {(held_as(r), r["topic_id"]) for p in DECIDED_OFF for r in read_csv(p)}
    for a in (r for p in PLACEMENTS for r in read_csv(p) if (held_as(r), r["topic_id"]) not in off):
        extra.setdefault((held_as(a), a["topic_id"]), dict(a, bill_number=held_as(a)))
    assigns += extra.values()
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
            ruled = {(now(r["bill_number"]), r["topic_id"]): r for r in csv.DictReader(f)}
    for k, r in ruled.items():  # a placement only rater 2 made, accepted by the user
        if r["action"] == "add":
            assigns.append({"bill_number": k[0], "topic_id": k[1], "end": r["end"], "centrality": r["centrality"],
                            "reason": r["note"] or "placed by the second rater", "basis": "one rater"})
    missing = sorted({a["bill_number"] for a in assigns} - {*bills})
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
    name = lambda id_, kind, text, source, since=FIRST_DAY, until=None: con.execute(
        "INSERT INTO names VALUES (?,?,?,?,?,?,?)", (id_, kind, text, since, until, JUR, source))

    # A member who changes chamber gets a new LIS id: the ledger says which id the person is kept under. Each vote keeps
    # the chamber it was cast in.
    people = [(i, n) for i, (n, _) in roster.items()]
    parties = {**match_parties(people, reports), **match_parties(people, [r for r in reports if r["ReportYear"] >= "2024"])}  # today's districts begin in January 2024: the filings since then say which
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
    for lis_id, (raw, before) in roster.items():
        party, district, source_raw = parties.get(lis_id, ("", "", ""))
        seat = "campaign filings (member not on the chamber's current list)" if district else "not found by us: no filing names one district"
        if lis_id in official:
            o = official[lis_id]
            party, district = o["party"], o["district"]
            seat = f"official member list, {o['source_url']} (retrieved {o['retrieved']})"
        mid = f"{JUR}-member-{lis_id}"
        if mid in KEPT:
            continue
        con.execute("INSERT INTO member VALUES (?,?,?,?,?,?,?,?,?)",
                    (mid, JUR, BODY[lis_id[0]], lis_id, raw, party, district, source_raw, seat))
        name(mid, "legislator", raw, "https://lis.virginia.gov/ (Members.csv)")
        for old, s in before.items():
            name(mid, "legislator", old, lis.SOURCE[s] + "Members.csv", lis.START[s], lis.START[lis.NOW])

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

    for bid, b in bills.items():
        shown = lis.label(b["session"], b["number"])
        con.execute("INSERT INTO bill VALUES (?,?,?,?,?,?,?,?,?)", (bid, JUR, BODY[b["number"][0]], b["session"], b["number"], b["title"], lis.bill_url(b["session"], b["number"]),
                                                                    lis.key(shown), "bill" if b["number"][1] == "B" else "resolution"))
        name(bid, "bill", shown, lis.SOURCE[b["file"]] + "Bills.csv")
        con.executemany("INSERT OR IGNORE INTO bill_patron VALUES (?,?,?)", [(bid, member_id(m), role) for m, _, role in lis.patrons(b)])
    unknown = con.execute("SELECT DISTINCT member_id FROM bill_patron WHERE member_id NOT IN (SELECT id FROM member)").fetchall()
    assert not unknown, f"patrons who are no member we know: {unknown}"
    print("committees: %d, subcommittees %d, seats %d (%d left out: on a subcommittee that had ended), referrals %d" % load_committees(con, name, bills))
    # A second rater's verdict (scripts/second_rater_2026.py) changes only the basis of a one-rater placement:
    # agreed, or the two raters differ (kept as rater 1 made it until the user rules). Its new placements are not added.
    second = {}
    if SECOND.exists():
        with open(SECOND, encoding="utf-8", newline="") as f:
            second = {(now(r["bill_number"]), r["topic_id"]): r["verdict"] for r in csv.DictReader(f)}
    kept = []
    for a in assigns:
        k = (a["bill_number"], a["topic_id"])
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
    for a in {(a["bill_number"], a["topic_id"]): a for a in reversed(kept)}.values():  # a bill is on a topic once, though two runs placed it there; the first wins
        b = a["bill_number"]
        con.execute("INSERT INTO assignment VALUES (?,?,?,?,?,?,?,?)",
                    (b, a["topic_id"], JUR, BODY[b.split("-")[-1][0]], a["end"].strip(), a["reason"], a["basis"], a["centrality"]))
    moved = {held_as(r) for r in read_csv(NOT_ROUTINE)}
    con.executemany("INSERT INTO bill_routine VALUES (?,?,?)", [(held_as(r), r["kind"], r["basis"]) for p in ROUTINE for r in read_csv(p) if held_as(r) not in moved])
    both = con.execute("SELECT bill_id FROM bill_routine WHERE bill_id IN (SELECT bill_id FROM assignment)").fetchall()
    assert not both, f"on a topic and called routine: {both[:5]}"
    load_bill_subjects(con)

    # Floor votes first, then committee votes, each in history order: export_json.py reads roll calls in the order they were stored
    # to find a member's last committee vote on a bill.
    # shortcut: no link to LIS for a committee roll call since 2025 (its address is unconfirmed), add one when it has been checked.
    named, wrong = {s: committee_names(s) for s in lis.FILES}, []
    held = {bid: lis.calls(b, wrong) for bid, b in bills.items()}
    seen, voters = set(), {r[0] for r in con.execute("SELECT id FROM member")}
    for floor in (True, False):
        for bid, b in bills.items():
            for file, ref, ch, stage, date, line, cast in held[bid]:
                if floor != (stage in ("final passage", "floor")):
                    continue
                rc, com = f"{JUR}-{file}-vote-{ref}", lis.committee_of(file, ref)
                if con.execute("SELECT 1 FROM roll_call WHERE id = ? AND bill_id = ?", (rc, bid)).fetchone():
                    continue  # History.csv lists the same roll call twice on a few bills
                if rc not in seen:  # a block vote is one roll call attached to several bills
                    seen.add(rc)
                    assert {member_id(m) for m, _ in cast} <= voters, (rc, {m for m, _ in cast if member_id(m) not in voters})
                    con.executemany("INSERT INTO member_vote VALUES (?,?,?,?,?)", [(rc, member_id(m), JUR, BODY[ch], v) for m, v in dict(cast).items()])
                votes_cast, printed, where = [v for _, v in cast], TALLY.search(line), ""
                if com:
                    coms, subs = named[file]
                    where = coms.get(com[:2], "") if not com[2] else f"{coms[com[:2]]}, subcommittee {subs[com]}" if com[:2] in coms and com in subs else ""
                con.execute("INSERT INTO roll_call VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'')",
                            (rc, bid, JUR, BODY[ch], stage, line, date, votes_cast.count("Y"), votes_cast.count("N"), *(map(int, printed.groups()) if printed else (None, None)),
                             lis.vote_url(b["session"], b["number"], ref, file) if floor or file < "20250" else "", where, motion_kind(line) if com else "",
                             "" if stage == "final passage" else re.sub(r"^[HS] |\s*\(\d+-Y.*$", "", line)))
    print(f"roll calls left out because the count is not the one the history line prints: {len(wrong)}")

    # A member who left keeps the district from their filings only if no one on the official list holds it while
    # having sat beside them: on any shared roll call (a committee's an old district number, like 81 for H0206).
    for mid, body, d in con.execute("SELECT id, body, district FROM member WHERE district != '' AND seat_source LIKE 'campaign%'").fetchall():
        held = [m for m, in con.execute("SELECT id FROM member WHERE body = ? AND district = ? AND id != ? "
                                        "AND seat_source LIKE 'official%'", (body, d, mid))]
        if held and con.execute("SELECT 1 FROM member_vote a JOIN member_vote b USING (roll_call_id) "
                                "WHERE a.member_id = ? AND b.member_id = ? LIMIT 1", (mid, held[0])).fetchone():
            con.execute("UPDATE member SET district = '', seat_source = ? WHERE id = ?",
                        (f"not found by us: filings say {d}, held by {held[0]} who served alongside", mid))

    # Everyone sat in the old districts until January 2024, and filings of 2023 may name the new one sought: for those whose
    # last vote was before that, a filing does not say which seat was held.
    con.execute("""UPDATE member SET district = '', seat_source = 'not found by us: left before the districts of 2024, and filings may name either seat' WHERE seat_source LIKE 'campaign%'
                   AND EXISTS (SELECT 1 FROM member_vote v WHERE v.member_id = member.id)
                   AND NOT EXISTS (SELECT 1 FROM member_vote v JOIN roll_call r ON r.id = v.roll_call_id WHERE v.member_id = member.id AND CAST(substr(r.date_raw, -4) AS INTEGER) >= 2024)""")

    # How divided each roll call was, from the members' parties. Done after all votes are stored.
    party = dict(con.execute("SELECT id, party FROM member"))
    for (rc,) in con.execute("SELECT DISTINCT id FROM roll_call").fetchall():
        cast = [(party.get(m, ""), v) for m, v in con.execute("SELECT member_id, vote FROM member_vote WHERE roll_call_id = ?", (rc,))]
        con.execute("UPDATE roll_call SET division = ? WHERE id = ?", (division(cast), rc))

    for bid, b in bills.items():
        lines = [(d, line) for d, line, *_ in b["lines"]]
        outcome, ch, place, date, raw = bill_outcome(lines) if b["number"][1] == "B" else resolution_outcome(lines)
        outcome, extra = carried_over_end(outcome, b["row"])
        con.execute("INSERT INTO outcome VALUES (?,?,?,?,?,?,?)", (bid, JUR, outcome, ch, place, date, raw + ("; " + extra if extra else "")))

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
