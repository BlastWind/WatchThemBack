"""Direction tags on the 2026 draft topics (plan.md, "Directions across subjects").

  prep   write the rater's input: work/batch_NN.json, each a slice of the topic list (question, ends, scope only)
  final  check the raters' outputs, write tags.csv and handcheck_60.csv
  test   score each direction against the votes (needs the app database, app/us-va.db), write vote_test.csv

Usage: python3 -I scripts/directions.py <step> <repo root>
"""
import csv, json, random, sys
from pathlib import Path

BATCHES = 8


def topics(root):
    final = json.load(open(root / "data/axes/session2026/final/topics.json"))["topics"]
    scope = {}
    for p in (root / "data/axes/session2026/subjects").glob("*/topic_list.json"):
        for t in json.load(open(p))["topics"]:
            scope[t["id"]] = t.get("scope", "")
    return [dict(id=t["id"], subject=t["subject"], question=t["question"], end_a=t["end_a"], end_b=t["end_b"],
                 scope=scope.get(t["id"], "")) for t in final]


def prep(root, out):
    ts = topics(root)
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    size = -(-len(ts) // BATCHES)
    for i in range(BATCHES):
        part = ts[i * size:(i + 1) * size]
        # the energy topics have short ids (T01); give the rater the subject so ids stay readable
        json.dump({"topics": part}, open(work / f"batch_{i + 1:02d}.json", "w"), indent=1)
        print(f"batch_{i + 1:02d}: {len(part)} topics, {part[0]['id']} .. {part[-1]['id']}")


def read_csv(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(p, fields, rows):
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def final(root, out):
    ts = {t["id"]: t for t in topics(root)}
    dirs = {d["id"]: d for d in json.load(open(out / "directions.json"))["directions"]}
    rows, seen = [], set()
    for i in range(BATCHES):
        batch = [t["id"] for t in json.load(open(out / f"work/batch_{i + 1:02d}.json"))["topics"]]
        got = read_csv(out / f"rater/batch_{i + 1:02d}.csv")
        assert set(r["topic_id"] for r in got) == set(batch), f"batch {i + 1}: topics missing or extra"
        for r in got:
            if r["direction_id"] == "none":
                assert r["end_a_side"] == "", r
                assert sum(1 for x in got if x["topic_id"] == r["topic_id"]) == 1, f"none plus tags: {r['topic_id']}"
                continue
            assert r["direction_id"] in dirs and r["end_a_side"] in ("1", "2"), r
            key = (r["topic_id"], r["direction_id"])
            assert key not in seen, key
            seen.add(key)
            rows.append(dict(topic_id=r["topic_id"], direction_id=r["direction_id"], end_a_side=r["end_a_side"],
                             reason=r["reason"].strip(), basis="one rater, unchecked"))
    rows.sort(key=lambda r: (r["topic_id"], r["direction_id"]))
    write_csv(out / "tags.csv", ["topic_id", "direction_id", "end_a_side", "reason", "basis"], rows)
    # hand-check sample: 60 tags at random, plus the words a person needs to judge them
    rng = random.Random(20261218)
    sample = rng.sample(rows, min(60, len(rows)))
    hc = []
    for r in sorted(sample, key=lambda r: (r["direction_id"], r["topic_id"])):
        t, d = ts[r["topic_id"]], dirs[r["direction_id"]]
        a, b = (d["side_1"], d["side_2"]) if r["end_a_side"] == "1" else (d["side_2"], d["side_1"])
        hc.append({"topic_id": t["id"], "question": t["question"], "end_a": t["end_a"], "end_b": t["end_b"],
                   "direction": d["name"], "end_a_is": a, "end_b_is": b, "reason": r["reason"],
                   "your_judgment (right / wrong side / does not apply)": "", "your_note": ""})
    write_csv(out / "handcheck_60.csv", list(hc[0]), hc)
    untagged = len(ts) - len({r["topic_id"] for r in rows})
    print(f"{len(rows)} tags on {len(ts) - untagged} topics; {untagged} topics with none")
    for d in dirs:
        rs = [r for r in rows if r["direction_id"] == d]
        subj = {ts[r["topic_id"]]["subject"] for r in rs}
        print(f"  {d} {dirs[d]['name']:38} {len(rs):3} tags, {len(subj):2} subjects")


def pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sx = sum((x - mx) ** 2 for x in xs) ** 0.5
    sy = sum((y - my) ** 2 for y in ys) ** 0.5
    return sxy / (sx * sy) if sx and sy else None


def median(xs):
    xs = sorted(xs)
    return (xs[len(xs) // 2] + xs[(len(xs) - 1) // 2]) / 2 if xs else None


MIN_VOTES = 3     # a member's score in one subject needs at least this many counted votes
MIN_MEMBERS = 8   # a subject pair is compared only on at least this many members (per party: half of it)


def side_scores(votes, side_of, subject_of):
    """votes: [(member, body, bill, topic, end, vote)] on contested final passage, main assignments only.
    side_of: {(topic, direction): side of end A, "1" or "2"}. Returns {(direction, body, member, subject):
    share of the member's votes that moved toward side 1}."""
    tally = {}
    for m, body, bill, topic, end, vote in votes:
        if end not in ("A", "B") or vote not in ("Y", "N"):
            continue
        toward_a = (vote == "Y") == (end == "A")
        for (t, d), a_side in side_of.items():
            if t != topic:
                continue
            side1 = toward_a == (a_side == "1")
            k = (d, body, m, subject_of[topic])
            n1, n = tally.get(k, (0, 0))
            tally[k] = (n1 + side1, n + 1)
    return {k: n1 / n for k, (n1, n) in tally.items() if n >= MIN_VOTES}


def cross_subject(scores, party, direction, body, members=None):
    """Correlations of members' side-1 shares between every pair of subjects, for one direction and chamber.
    members: restrict to these (one party). Returns [r]."""
    by_subject = {}
    for (d, b, m, s), x in scores.items():
        if d == direction and b == body and (members is None or m in members):
            by_subject.setdefault(s, {})[m] = x
    out = []
    subjects = sorted(by_subject)
    need = MIN_MEMBERS if members is None else MIN_MEMBERS // 2
    for i, s in enumerate(subjects):
        for t in subjects[i + 1:]:
            common = sorted(set(by_subject[s]) & set(by_subject[t]))
            if len(common) >= need:
                r = pearson([by_subject[s][m] for m in common], [by_subject[t][m] for m in common])
                if r is not None:
                    out.append(r)
    return out


def test(root, out):
    import sqlite3
    db = sqlite3.connect(f"file:{root / 'app/us-va.db'}?mode=ro", uri=True)
    tags = read_csv(out / "tags.csv")
    side_of = {(r["topic_id"], r["direction_id"]): r["end_a_side"] for r in tags}
    subject_of = dict(db.execute("SELECT id, subject_id FROM topic"))
    party = dict(db.execute("SELECT id, party FROM member"))
    dirs = json.load(open(out / "directions.json"))["directions"]
    # bills on each side, per subject: counted (main) assignments only
    sides = {}
    for topic, end in db.execute("SELECT topic_id, end FROM assignment WHERE centrality = 'main' AND end IN ('A','B')"):
        for (t, d), a_side in side_of.items():
            if t == topic:
                side = a_side if end == "A" else {"1": "2", "2": "1"}[a_side]
                sides.setdefault(d, {}).setdefault(side, set()).add(subject_of[topic])
    votes = db.execute(
        "SELECT v.member_id, r.body, r.bill_id, a.topic_id, a.end, v.vote FROM member_vote v "
        "JOIN roll_call r ON r.id = v.roll_call_id JOIN assignment a ON a.bill_id = r.bill_id "
        "WHERE r.stage = 'final passage' AND a.centrality = 'main' AND MIN(r.yeas, r.nays) * 10 >= r.yeas + r.nays").fetchall()
    scores = side_scores(votes, side_of, subject_of)
    rows = []
    for d in dirs:
        row = {"direction": d["id"], "name": d["name"], "topics": sum(1 for (_, x) in side_of if x == d["id"]),
               "subjects_side_1": len(sides.get(d["id"], {}).get("1", ())), "subjects_side_2": len(sides.get(d["id"], {}).get("2", ()))}
        for body in ("House", "Senate"):
            for label, members in (("all", None), ("D", {m for m, p in party.items() if p == "D"}), ("R", {m for m, p in party.items() if p == "R"})):
                rs = cross_subject(scores, party, d["id"], body, members)
                med = median(rs)
                row[f"{body}_{label}_pairs"] = len(rs)
                row[f"{body}_{label}_median_r"] = "" if med is None else f"{med:.2f}"
        rows.append(row)
    write_csv(out / "vote_test.csv", list(rows[0]), rows)
    for r in rows:
        print(r["direction"], f"{r['name'][:30]:30}", "sides", r["subjects_side_1"], r["subjects_side_2"],
              "| House r all/D/R", r["House_all_median_r"], r["House_D_median_r"], r["House_R_median_r"],
              f"({r['House_all_pairs']})", "| Senate", r["Senate_all_median_r"], r["Senate_D_median_r"], r["Senate_R_median_r"],
              f"({r['Senate_all_pairs']})")


def _selfcheck():
    assert abs(pearson([1, 2, 3], [2, 4, 6]) - 1) < 1e-9 and pearson([1, 1], [1, 2]) is None
    assert median([3, 1, 2]) == 2 and median([1, 2, 3, 4]) == 2.5
    # A Yes on an end-A bill whose end A is on side 2 moves toward side 2; a No moves toward side 1.
    v = [("m", "House", f"b{i}", "t", "A", "Y") for i in range(3)] + [("m", "House", f"c{i}", "t", "A", "N") for i in range(1)]
    assert side_scores(v, {("t", "D01"): "2"}, {"t": "s"}) == {("D01", "House", "m", "s"): 0.25}
    assert side_scores(v[:2], {("t", "D01"): "1"}, {"t": "s"}) == {}  # under MIN_VOTES


if __name__ == "__main__":
    _selfcheck()
    root = Path(sys.argv[2]).resolve()
    {"prep": prep, "final": final, "test": test}[sys.argv[1]](root, root / "data/axes/directions")
