"""Direction tags on today's topics, two blind raters (user, 2026-12-19: "Two raters on 411", all 16 directions).

The first run (scripts/directions.py, data/axes/directions/) had one rater on the 460 draft topics. This one reads
the live topics of the registry (after merges), with the same direction list and the same rater instructions.
A tag is (topic, direction, side of end A). Both raters must give the same tag for it to stand; a tag one rater
gave and the other did not, or gave with the other side, is left out (the user: "splits left untagged") and listed.
This is a set-valued judgment (a topic may get several tags), which raters.py's one-answer items do not fit; the
run keeps its parts: method kept with the results, blind raters, agreements applied, the rest listed, a sample.

Usage: python3 -I scripts/directions_v2.py prep|final|test|check <repo root>
test (needs app/us-va.db) repeats the first run's vote test (scripts/directions.py) on these tags, with each topic
counted under the subject it was drafted under (its first subject), and writes vote_test.csv with one plain sentence
per direction that the site shows.
"""
import csv, json, random, sys
from collections import Counter
from pathlib import Path

RATERS, BATCHES, SEED, SAMPLE = 2, 4, 20261219, 40


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, cols, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def out_dir(root):
    return root / "data/axes/directions/two_raters"


def live_topics(root):
    reg = json.load(open(root / "data/registry/topics.json"))["topics"]
    scope = {}
    for f in (root / "data/axes/session2026/subjects").glob("*/topic_list.json"):
        scope.update({t["id"]: t.get("scope", "") for t in json.load(open(f))["topics"]})
    return [{"id": t["id"], "question": t["question"], "end_a": t["end_a"], "end_b": t["end_b"], "scope": scope.get(t["id"], "")}
            for t in reg if t["status"] != "merged"]


def prep(root):
    out = out_dir(root)
    topics = live_topics(root)
    random.Random(SEED).shuffle(topics)
    size = -(-len(topics) // BATCHES)
    text = (out / "method/rater_prompt.md").read_text().split("\n---\n", 1)[1]
    for b in range(BATCHES):
        nn = f"{b + 1:02d}"
        json.dump({"topics": topics[b * size:(b + 1) * size]}, open(out / f"work/batch_{nn}.json", "w"), indent=1)
        for r in range(1, RATERS + 1):
            (out / f"work/prompt_r{r}_b{nn}.md").write_text(text.replace("{root}", str(root)).replace("{nn}", nn).replace("{r}", str(r)))
    print(len(topics), "topics in", BATCHES, "batches,", RATERS, "raters")


def combine(t1, t2):
    """t1, t2: {(topic, direction): side}. Returns ({key: side} agreed, [(key, side1, side2)] not agreed)."""
    agreed = {k: s for k, s in t1.items() if t2.get(k) == s}
    rest = [(k, t1.get(k, ""), t2.get(k, "")) for k in sorted(set(t1) | set(t2)) if k not in agreed]
    return agreed, rest


def final(root):
    out = out_dir(root)
    dirs = {d["id"]: d for d in json.load(open(root / "data/axes/directions/directions.json"))["directions"]}
    topics = {t["id"]: t for t in live_topics(root)}
    tags, reasons = {}, {}
    for r in range(1, RATERS + 1):
        tags[r] = {}
        for b in range(1, BATCHES + 1):
            batch = {t["id"] for t in json.load(open(out / f"work/batch_{b:02d}.json"))["topics"]}
            rows = read(out / f"rater_{r}/batch_{b:02d}.csv")
            assert {x["topic_id"] for x in rows} == batch, f"rater {r} batch {b}: topics missing or extra"
            for x in rows:
                if x["direction_id"] == "none":
                    assert not [y for y in rows if y["topic_id"] == x["topic_id"] and y["direction_id"] != "none"], x
                    continue
                k = (x["topic_id"], x["direction_id"])
                assert x["direction_id"] in dirs and x["end_a_side"] in ("1", "2") and k not in tags[r], (r, x)
                tags[r][k] = x["end_a_side"]
                reasons[(r, k)] = x["reason"]
    agreed, rest = combine(tags[1], tags[2])
    row = lambda k, s: dict(topic_id=k[0], question=topics[k[0]]["question"], end_a=topics[k[0]]["end_a"], end_b=topics[k[0]]["end_b"],
                            direction_id=k[1], direction=dirs[k[1]]["name"],
                            end_a_is=dirs[k[1]][f"side_{s}"] if s else "", r1_reason=reasons.get((1, k), ""), r2_reason=reasons.get((2, k), ""))
    good = [dict(row(k, s), end_a_side=s, basis="agreed by two raters, not checked by a person") for k, s in sorted(agreed.items())]
    write(out / "tags.csv", ["topic_id", "direction_id", "end_a_side", "basis", "direction", "end_a_is", "question", "end_a", "end_b",
                             "r1_reason", "r2_reason"], good)
    write(out / "not_agreed.csv", ["topic_id", "direction_id", "r1_side", "r2_side", "direction", "question", "end_a", "end_b",
                                   "r1_reason", "r2_reason"], [dict(row(k, ""), r1_side=a, r2_side=b) for k, a, b in rest])
    write(out / "handcheck.csv", list(good[0]) + ["your_judgment (right / wrong side / does not apply)"],
          random.Random(SEED).sample(good, min(SAMPLE, len(good))))
    kinds = Counter("sides differ" if a and b else "rater 1 only" if a else "rater 2 only" for _, a, b in rest)
    summary = {"topics": len(topics), "rater_1_tags": len(tags[1]), "rater_2_tags": len(tags[2]), "agreed": len(agreed),
               "not_agreed": dict(kinds), "topics_with_an_agreed_tag": len({k[0] for k in agreed}),
               "agreed_by_direction": dict(sorted(Counter(k[1] for k in agreed).items()))}
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def says(row):
    """The plain sentence the site shows for one direction's vote test."""
    num = lambda k: float(row[k]) if row[k] != "" else None
    found = {}
    for body in ("House", "Senate"):
        a, d, r = num(f"{body}_all_median_r"), num(f"{body}_D_median_r"), num(f"{body}_R_median_r")
        if a is None or int(row[f"{body}_all_pairs"]) < 3:
            continue
        within = [x for x in (d, r) if x is not None]
        if a >= 0.5 and within and max(within) < 0.3:
            what = ("members who vote toward one side in one subject mostly do so in others, but within each party there is "
                    "little such pattern: the agreement comes from the party split")
        elif a >= 0.5:
            what = "members who vote toward one side in one subject mostly do so in others, also within a party"
        elif a <= -0.3:
            what = "members who vote toward one side in one subject tend to vote toward the other side in another"
        else:
            what = "votes on this direction in one subject say little about votes in another"
        found.setdefault(what, []).append(body)
    if not found:
        return "Too few contested votes across subjects to test whether votes along this direction hang together."
    parts = [("in both chambers" if len(b) == 2 else f"in the {b[0]}") + ", " + w for w, b in found.items()]
    return "Tested on contested final passage votes: " + "; ".join(parts) + "."


def test(root):
    import sqlite3
    sys.path.insert(0, str(root / "scripts"))
    from directions import side_scores, cross_subject, median
    out = out_dir(root)
    db = sqlite3.connect(f"file:{root / 'app/us-va.db'}?mode=ro", uri=True)
    side_of = {(r["topic_id"], r["direction_id"]): r["end_a_side"] for r in read(out / "tags.csv")}
    subject_of = {t["id"]: t["subjects"][0] for t in json.load(open(root / "data/registry/topics.json"))["topics"]}
    party = dict(db.execute("SELECT id, party FROM member"))
    votes = db.execute(
        "SELECT v.member_id, r.body, r.bill_id, a.topic_id, a.end, v.vote FROM member_vote v "
        "JOIN roll_call r ON r.id = v.roll_call_id JOIN assignment a ON a.bill_id = r.bill_id "
        "WHERE r.stage = 'final passage' AND a.centrality = 'main' AND MIN(r.yeas, r.nays) * 10 >= r.yeas + r.nays").fetchall()
    scores = side_scores(votes, side_of, subject_of)
    rows = []
    for d in json.load(open(root / "data/axes/directions/directions.json"))["directions"]:
        row = {"direction": d["id"], "name": d["name"], "topics": sum(1 for (_, x) in side_of if x == d["id"])}
        for body in ("House", "Senate"):
            for label, members in (("all", None), ("D", {m for m, p in party.items() if p == "D"}), ("R", {m for m, p in party.items() if p == "R"})):
                rs = cross_subject(scores, party, d["id"], body, members)
                med = median(rs)
                row[f"{body}_{label}_pairs"] = len(rs)
                row[f"{body}_{label}_median_r"] = "" if med is None else f"{med:.2f}"
        row["says"] = says(row)
        rows.append(row)
    write(out / "vote_test.csv", list(rows[0]), rows)
    for r in rows:
        print(r["direction"], r["topics"], "House", r["House_all_median_r"], r["House_D_median_r"], r["House_R_median_r"], f"({r['House_all_pairs']})",
              "Senate", r["Senate_all_median_r"], r["Senate_D_median_r"], r["Senate_R_median_r"], f"({r['Senate_all_pairs']})")


def check():
    a, rest = combine({("t1", "D01"): "1", ("t1", "D02"): "2", ("t2", "D01"): "1"},
                      {("t1", "D01"): "1", ("t1", "D02"): "1", ("t3", "D09"): "2"})
    assert a == {("t1", "D01"): "1"}
    assert rest == [(("t1", "D02"), "2", "1"), (("t2", "D01"), "1", ""), (("t3", "D09"), "", "2")], rest
    row = {f"{b}_{l}_{k}": v for b in ("House", "Senate") for l, v0 in (("all", "0.95"), ("D", "0.05"), ("R", "0.10"))
           for k, v in (("median_r", v0), ("pairs", "10"))}
    assert says(row).startswith("Tested on contested final passage votes: in both chambers, members") and "party split" in says(row) and says(dict(row, House_all_pairs="0", Senate_all_pairs="0")).startswith("Too few")
    print("directions_v2 self-check passes")


if __name__ == "__main__":
    {"prep": prep, "final": final, "test": test, "check": lambda r: check()}[sys.argv[1]](Path(sys.argv[2]).resolve())
