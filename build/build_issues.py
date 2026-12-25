"""Which issue every bill is on, and what kind of vote each roll call was, for any government: python3 -I build/build_issues.py [government]

Run after the government's load_votes.py. Reads the rulings files its build.json lists, the shared registry (data/registry/topics.json) and the
ledger, and makes no judgment of its own. Fills tables.RULINGS and roll_call.division, then writes the pages' first files (export_json.py).
A bill nothing has been ruled on is on no issue: a government with no rulings yet still builds."""
import json, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "build"), str(W / "raters")]  # -I leaves the script's folder off the path
import government as G  # noqa: E402
import ledger as LG  # noqa: E402  (every merge and topic-tree ruling: data/ledger/rulings.csv)
import tables  # noqa: E402

REGISTRY = W / "data/registry/topics.json"  # every topic, every government and session (raters/topic_registry.py)
DIRECTIONS = W / "data/axes/directions/directions.json"  # the political axes, one list for every government, each with two sides
WORDING_APPROVED = W / "data/axes/directions/wording_approved.csv"  # those whose name and sides the user approved
SECOND_BASIS = {"agreed": "agreed by two raters, not checked by a person"}  # any other verdict: the raters differ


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


def load_directions(con, live):
    """The approved directions and the tags on live topics that two raters agreed on."""
    approved = {r["direction_id"]: f"wording approved by the {r['decided_by']} ({r['date']})" for r in G.read_csv(WORDING_APPROVED)}
    dirs = [d for d in json.loads(DIRECTIONS.read_text())["directions"] if d["id"] in approved]
    says = {r["direction"]: r["says"] for r in G.read_all(G.rulings("vote_test"))}
    con.executemany("INSERT INTO direction VALUES (?,?,?,?,?,?,?)",
                    [(d["id"], d["name"], d["side_1"], d["side_2"], d["guidance"], approved[d["id"]], says.get(d["id"], "")) for d in dirs])
    rows = [r for r in G.read_all(G.shared_rulings("direction_tags")) if r["direction_id"] in approved]
    assert all(r["topic_id"] in live for r in rows), "a direction tag on a topic that is not live"
    con.executemany("INSERT INTO topic_direction VALUES (?,?,?,?,?)",
                    [(r["topic_id"], r["direction_id"], int(r["end_a_side"]), r["r1_reason"], r["basis"]) for r in rows])


def load_bill_subjects(con):
    """Subjects of the bills on no topic. One placed on a topic since then takes its topic's subjects, and its row here is not used."""
    ids = dict(con.execute("SELECT key, id FROM bill WHERE id NOT IN (SELECT bill_id FROM assignment)"))
    con.executemany("INSERT INTO bill_subject VALUES (?,?,?)", [(ids[r["bill"]], r["subject_id"], r["basis"]) for r in G.read_all(G.rulings("bill_subjects")) if r["bill"] in ids])
    con.execute("""INSERT OR IGNORE INTO bill_subject SELECT bill_id, 'honors', 'by rule: every one that names, honors or marks a day' FROM bill_routine
        WHERE kind = 'honor' AND bill_id NOT IN (SELECT bill_id FROM assignment)""")


def topics_and_merges():
    """(the registry's topics, the ledger's "same" rulings on them as merge_topics() takes them, the whole ledger)."""
    topics, rulings = json.loads(REGISTRY.read_text())["topics"], LG.load(LG.path(W))
    return topics, [{"from_topic": a, "into_topic": b, "ends": r["detail"], "basis": f"{r['decided_by']}: {r['basis']}"}
                    for (a, b), r in LG.current(rulings, "topic").items() if r["relation"] == "same"], rulings


def placements_after_merges():
    """The first placements carried through the topic merges, before any second-rater verdict or user ruling.
    scripts/second_rater_2026.py compares against this, never against the built database."""
    topics, merges, _ = topics_and_merges()
    return merge_topics(topics, G.read_all(G.rulings("first_placements")), merges)[1]


def build():
    con = sqlite3.connect(G.DB)
    alias = {(s, n): i for s, n, i in con.execute("SELECT session, number, bill_id FROM bill_alias")}
    body_of = dict(con.execute("SELECT id, body FROM bill"))

    def held_as(r):
        """The bill a ruling is about. The first runs named a bill by its number alone: build.json says which session they meant."""
        k = r.get("session") or G.CONFIG.get("session_when_none", ""), r["bill_number"]
        assert k in alias, ("a ruling on a bill we do not hold", k)
        return alias[k]

    topics, merges, rulings = topics_and_merges()
    subjects = json.loads(REGISTRY.read_text())["subjects"]
    assigns = [dict(a, bill_number=held_as(a)) for a in G.read_all(G.rulings("first_placements"))]
    extra = {}  # the first file that names a bill and topic wins, so a decision is listed before what raters said
    off = {(held_as(r), r["topic_id"]) for r in G.read_all(G.rulings("off"))}
    for a in G.read_all(G.rulings("placements")):
        if (held_as(a), a["topic_id"]) not in off:
            extra.setdefault((held_as(a), a["topic_id"]), dict(a, bill_number=held_as(a)))
    assigns += extra.values()

    folded, marked = {m["from_topic"] for m in merges}, {t["id"] for t in topics if t["status"] == "merged"}
    assert folded == marked, f"registry and ledger disagree on merged topics: {sorted(folded ^ marked)[:10]}"
    n_topics, drafted = len(topics), {t["id"]: t["subjects"] for t in topics}
    topics, assigns, merged_topics = merge_topics(topics, assigns, merges)
    print(f"topics merged by ruling: {len(merged_topics)} ({n_topics} -> {len(topics)})")
    tags = {(t["id"], s): t.get("tag_basis", {}).get(s, "drafted under") for t in topics for s in t["subjects"]}
    for frm, into, *_ in merged_topics:
        for s in drafted[frm]:
            tags.setdefault((into, s), f"from {frm}")
    parents = [(c, p, "flipped" if f else "aligned", LG.current(rulings, "topic").get((c, p), {}).get("decided_by", ""))
               for c, (p, f) in sorted(LG.topic_tree(rulings, {t["id"] for t in topics}).items())]
    print(f"topic tree: {len(parents)} narrower topics under {len({p for _, p, *_ in parents})} parents")

    # The user's rulings on placements the two raters differed on; one only rater 2 made, accepted by the user, is added here.
    ruled = {(held_as(r), r["topic_id"]): r for r in G.read_all(G.rulings("ruled"))}
    assigns += [{"bill_number": k[0], "topic_id": k[1], "end": r["end"], "centrality": r["centrality"],
                 "reason": r["note"] or "placed by the second rater", "basis": "one rater"} for k, r in ruled.items() if r["action"] == "add"]
    bad = sorted({a["end"] for a in assigns} - {"A", "B", "mixed"})
    assert not bad, f"placements with ends other than A, B, mixed: {bad}"
    bad = sorted({a["centrality"] for a in assigns} - {"main", "secondary"})
    assert not bad, f"placements with centrality other than main, secondary: {bad}"
    assert {s for t in topics for s in t["subjects"]} <= {s["slug"] for s in subjects}, "topic with an unknown subject"
    unknown = sorted({a["topic_id"] for a in assigns} - {t["id"] for t in topics})
    assert not unknown, f"placements name topics not in the registry: {unknown}"

    tables.fresh(con, tables.RULINGS)
    con.execute("DELETE FROM names WHERE kind = 'topic'")
    since, = con.execute("SELECT MIN(starts) FROM session WHERE held").fetchone()
    con.executemany("INSERT INTO subject VALUES (?,?)", [(s["slug"], s["name"]) for s in subjects])
    # Topics are shared across governments (plan.md), so their id carries none; the row records whose bills are on it here.
    con.executemany("INSERT INTO topic VALUES (?,?,?,?,?,?,?)", [(t["id"], G.PREFIX, "", t["question"], t["end_a"], t["end_b"], t["status"]) for t in topics])
    con.executemany("INSERT INTO names VALUES (?,?,?,?,?,?,?)", [(t["id"], "topic", t["question"], since, None, G.PREFIX, "data/registry/topics.json") for t in topics])
    con.executemany("INSERT INTO topic_merge VALUES (?,?,?,?,?)", merged_topics)
    con.executemany("INSERT INTO topic_subject VALUES (?,?,?)", [(t, s, b) for (t, s), b in sorted(tags.items())])
    con.executemany("INSERT INTO topic_parent VALUES (?,?,?,?)", parents)
    load_directions(con, {t["id"] for t in topics if t["status"] != "merged"})

    # A second rater's verdict changes only the basis of a one-rater placement: agreed, or the two raters differ (kept as
    # rater 1 made it until the user rules). Its new placements are not added.
    second = {(held_as(r), r["topic_id"]): r["verdict"] for r in G.read_all(G.rulings("second_rater"))}
    kept = {}
    for a in assigns:
        k = (a["bill_number"], a["topic_id"])
        v = second.get(k)
        if v and a["basis"].startswith("one rater"):
            a = dict(a, basis=SECOND_BASIS.get(v, f"two raters differ ({v.replace('_', ' ')}), awaiting the user"))
        if r := ruled.get(k):
            if r["action"] == "drop":
                continue
            a = dict(a, end=r["end"], centrality=r["centrality"], basis=f"two raters differed; ruled by the {r['decided_by']} ({r['date']})")
        kept.setdefault(k, a)  # a bill is on a topic once, though two runs placed it there; the first wins
    con.executemany("INSERT INTO assignment VALUES (?,?,?,?,?,?,?,?)", [
        (b, t, G.PREFIX, body_of[b], a["end"].strip(), a["reason"], a["basis"], a["centrality"]) for (b, t), a in kept.items()])
    moved = {held_as(r) for r in G.read_all(G.rulings("not_routine"))}
    con.executemany("INSERT INTO bill_routine VALUES (?,?,?)", [(held_as(r), r["kind"], r["basis"]) for r in G.read_all(G.rulings("routine")) if held_as(r) not in moved])
    both = con.execute("SELECT bill_id FROM bill_routine WHERE bill_id IN (SELECT bill_id FROM assignment)").fetchall()
    assert not both, f"on a topic and called routine: {both[:5]}"
    load_bill_subjects(con)

    # How divided each roll call was, from the members' parties.
    cast = {}
    for rc, party, vote in con.execute("SELECT v.roll_call_id, m.party, v.vote FROM member_vote v LEFT JOIN member m ON m.id = v.member_id"):
        cast.setdefault(rc, []).append((party or "", vote))
    con.executemany("UPDATE roll_call SET division = ? WHERE id = ?", [(division(cast.get(rc, [])), rc) for rc, in con.execute("SELECT DISTINCT id FROM roll_call").fetchall()])
    tables.fill_in(con)
    con.commit()
    report(con, len(topics))
    con.close()


def report(con, n_topics):
    for table in ("names", "member", "bill", "topic", "assignment", "roll_call", "member_vote", "outcome"):
        print(f"{table}: {con.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]} rows")  # table names are constants
    for body in G.BODIES:
        n, = con.execute("SELECT COUNT(DISTINCT a.topic_id) FROM assignment a JOIN roll_call r ON r.bill_id = a.bill_id "
                         "WHERE r.body = ? AND r.stage = 'final passage'", (body,)).fetchone()
        got, with_d, total = con.execute("SELECT SUM(party != ''), SUM(district != ''), COUNT(*) FROM member WHERE body = ?", (body,)).fetchone()
        print(f"{body}: a final passage vote on {n} of {n_topics} topics; party known for {got} of {total} members, district for {with_d}")
    for row in con.execute("SELECT body, stage, motion, COUNT(*) FROM roll_call WHERE stage != 'final passage' GROUP BY 1, 2, 3 ORDER BY 1, 2, 3"):
        print("%s %s roll calls, motion %s: %d" % tuple(row))
    for row in con.execute("SELECT outcome, COUNT(*) FROM outcome GROUP BY outcome ORDER BY COUNT(*) DESC"):
        print("outcome %s: %d" % (row[0] or "(not found)", row[1]))
    for row in con.execute("SELECT stage, division, COUNT(*) FROM roll_call GROUP BY stage, division ORDER BY stage, division"):
        print("%s roll calls, %s: %d" % (row[0], row[1] or "(cannot say)", row[2]))


if __name__ == "__main__":
    build()
    import export_json
    print("page data: %d topic and %d member files in %s" % (*export_json.export(), export_json.OUT))
