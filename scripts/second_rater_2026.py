"""Second rater for the 2026 whole-session bill placements (user, 2026-12-19: "Run second rater").

The first rater (data/axes/session2026/method/RUN.md) placed every bill of one subject on that subject's topics.
The second rater does the same task, blind to the first: same bills (subjects/<slug>/bills.csv, controls included),
same instructions, but today's topic list, after the merges: every live topic tagged with the subject (its own
subjects and those of topics folded into it), with the scope note the topic was drafted with.

A placement is (bill, topic). Comparing the two raters, after rater 1's topics are carried through the merges:
  agreed            both placed the bill on the topic, same end and same centrality
  centrality        both placed it, same end, one says main and the other secondary
  end               both placed it, different ends
  only_rater_1      rater 1 placed it, rater 2 did not
  only_rater_2      rater 2 placed it, rater 1 did not (a new placement: not used unless the user accepts it)
  related           an only_rater_1 / only_rater_2 pair on topics one of which is narrower than the other, same bill
This is a set-valued judgment (a bill may sit on several topics), which raters/raters.py's one-answer-per-item
items do not fit; the run keeps that pipeline's parts: a spec with the results, blind raters, agreements applied,
disagreements to the user, a hand-check sample.

Usage: python3 -I scripts/second_rater_2026.py prep|final|check <repo root>
  prep   second_rater/subjects/<slug>/topic_list.json and work/prompt_<slug>.md (run build_axes_session.py prep and
         subjects first: they regenerate the git-ignored bills.csv files)
  final  checks second_rater/subjects/<slug>/rater.csv, writes comparison.csv (every placement and its verdict),
         disagreements.csv (empty column for the user), handcheck.csv, summary.json and verdicts.csv (what the
         build reads: bill, topic, verdict)
"""
import csv, json, random, sqlite3, sys
from collections import Counter
from pathlib import Path

SEED = 20261219
HANDCHECK = 40


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, cols, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def paths(root):
    s = root / "data/axes/session2026"
    return s, s / "second_rater"


def slugs(s):
    return sorted(p.name for p in (s / "subjects").iterdir() if (p / "bills.csv").exists())


def prep(root):
    s, out = paths(root)
    con = sqlite3.connect(root / "app/us-va.db")
    tagged = {}
    for t, sub in con.execute("SELECT topic_id, subject_id FROM topic_subject"):
        tagged.setdefault(sub, []).append(t)
    reg = {t["id"]: t for t in json.load(open(root / "data/registry/topics.json"))["topics"]}
    scope = {t["id"]: t.get("scope", "") for d in slugs(s) for t in json.load(open(s / f"subjects/{d}/topic_list.json"))["topics"]}
    text = (out / "method/rater_prompt.md").read_text().split("\n---\n", 1)[1]
    for d in slugs(s):
        ids = sorted(tagged.get(d, []))
        assert all(reg[i]["status"] != "merged" for i in ids)
        topics = [{"id": i, "question": reg[i]["question"], "end_a": reg[i]["end_a"], "end_b": reg[i]["end_b"],
                   "scope": scope.get(i, "")} for i in ids]
        (out / f"subjects/{d}").mkdir(parents=True, exist_ok=True)
        json.dump({"topics": topics}, open(out / f"subjects/{d}/topic_list.json", "w"), indent=1)
        (out / f"work/prompt_{d}.md").parent.mkdir(parents=True, exist_ok=True)
        (out / f"work/prompt_{d}.md").write_text(text.replace("{root}", str(root)).replace("{slug}", d))
        print(d, len(topics), "topics,", len(read(s / f"subjects/{d}/bills.csv")), "bills")


def compare(r1, r2, parent):
    """r1, r2: {(bill, topic): (end, centrality)}; parent: {child: parent}. Returns [(bill, topic, verdict)]."""
    out = []
    for k in sorted(set(r1) | set(r2)):
        if k in r1 and k in r2:
            (e1, c1), (e2, c2) = r1[k], r2[k]
            out.append((*k, "agreed" if (e1, c1) == (e2, c2) else "centrality" if e1 == e2 else "end"))
        else:
            out.append((*k, "only_rater_1" if k in r1 else "only_rater_2"))
    def up(t):
        seen = [t]
        while t in parent:
            t = parent[t]
            seen.append(t)
        return seen
    first = list(out)  # judged on the verdicts before any relabelling, so both halves of a pair are found
    for i, (b, t, v) in enumerate(first):
        if v.startswith("only"):
            other = {t2 for b2, t2, v2 in first if b2 == b and v2.startswith("only") and v2 != v}
            if any(t in up(o) or o in up(t) for o in other):
                out[i] = (b, t, "related")
    return out


def final(root):
    s, out = paths(root)
    con = sqlite3.connect(root / "app/us-va.db")
    number = {r["row_id"]: r["bill_number"] for r in read(s / "blind/bills.csv")}
    copies = {}
    for r in read(s / "keys/duplicates.csv"):
        copies.setdefault(r["same_summary_as"], []).append(r["bill_number"])
    parent = dict(con.execute("SELECT child_id, parent_id FROM topic_parent"))
    r2, reasons2, on_controls = {}, {}, 0
    for d in slugs(s):
        ids = {t["id"] for t in json.load(open(out / f"subjects/{d}/topic_list.json"))["topics"]}
        controls = {r["row_id"] for r in read(s / f"keys/controls/{d}.csv")}
        rated = read(out / f"subjects/{d}/rater.csv")
        assert {r["row_id"] for r in rated} == {r["row_id"] for r in read(s / f"subjects/{d}/bills.csv")}, f"{d}: bills missing"
        seen = set()
        for r in rated:
            if not r["topic_id"].strip():
                assert r["end"] == "none", (d, r)
                continue
            key = (r["row_id"], r["topic_id"])
            assert r["topic_id"] in ids and r["end"] in ("A", "B", "mixed") and r["centrality"] in ("main", "secondary") and key not in seen, (d, r)
            seen.add(key)
            if r["row_id"] in controls:
                on_controls += 1
                continue
            for b in [number[r["row_id"]]] + copies.get(number[r["row_id"]], []):
                k = (b, r["topic_id"])
                # a bill rated under two subjects onto the same topic: keep main over secondary; an end conflict is mixed
                if k in r2 and r2[k][0] != r["end"]:
                    r2[k] = ("mixed", r2[k][1])
                r2[k] = (r2.get(k, (r["end"],))[0], "main" if "main" in (r["centrality"], r2.get(k, ("", ""))[1]) else "secondary")
                reasons2[k] = r["reason"]
    # Rater 1 as it rated, carried through the merges: the database holds the user's rulings and is not used here.
    sys.path.insert(0, str(root / "app"))
    import build_issues  # noqa: E402
    src = build_issues.placements_after_merges()
    in_scope = {number[i] for i in number} | {c for cs in copies.values() for c in cs}  # the bills rater 2 was shown
    one = {(a["bill_number"], a["topic_id"]): (a["end"], a["centrality"]) for a in src
           if a["basis"].startswith("one rater") and a["bill_number"] in in_scope}
    reasons1 = {(a["bill_number"], a["topic_id"]): a["reason"] for a in src}
    energy = {(a["bill_number"], a["topic_id"]) for a in src if a["bill_number"] not in in_scope}
    r2 = {k: v for k, v in r2.items() if k not in energy}
    verdicts = compare(one, r2, parent)
    q = dict(con.execute("SELECT id, question FROM topic"))
    ends = {i: (a, b) for i, a, b in con.execute("SELECT id, end_a, end_b FROM topic")}
    comp = []
    for b, t, v in verdicts:
        e1, c1 = one.get((b, t), ("", ""))
        e2, c2 = r2.get((b, t), ("", ""))
        comp.append(dict(bill_number=b, topic_id=t, question=q[t], end_a=ends[t][0], end_b=ends[t][1], verdict=v,
                         r1_end=e1, r1_centrality=c1, r1_reason=reasons1.get((b, t), "") if (b, t) in one else "",
                         r2_end=e2, r2_centrality=c2, r2_reason=reasons2.get((b, t), ""),
                         lis_url=f"https://lis.virginia.gov/bill-details/20261/{b}"))
    cols = list(comp[0])
    write(out / "comparison.csv", cols, comp)
    ruled = {(r["bill_number"], r["topic_id"]): r for r in read(out / "rulings.csv")} if (out / "rulings.csv").exists() else {}
    dis = [dict(r, your_ruling=" ".join(ruled[k][f] for f in ("action", "end", "centrality")) + f" ({ruled[k]['decided_by']})"
                if (k := (r["bill_number"], r["topic_id"])) in ruled else "") for r in comp if r["verdict"] != "agreed"]
    write(out / "disagreements.csv", cols + ["your_ruling"], dis)
    agreed = [r for r in comp if r["verdict"] == "agreed"]
    write(out / "handcheck.csv", cols + ["your_judgment (right / wrong end / wrong topic / should be mixed / wrong centrality)"],
          random.Random(SEED).sample(agreed, min(HANDCHECK, len(agreed))))
    write(out / "verdicts.csv", ["bill_number", "topic_id", "verdict"], comp)
    count = Counter(r["verdict"] for r in comp)
    summary = {"rater_1_placements": len(one), "rater_2_placements": len(r2), "verdicts": dict(sorted(count.items())),
               "rater_1_placements_agreed_share": round(count["agreed"] / len(one), 3),
               "rater_2_placements_on_control_bills_dropped": on_controls,
               "bills_in_scope": len(in_scope)}
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def check():
    r1 = {("HB1", "t1"): ("A", "main"), ("HB2", "t1"): ("A", "main"), ("HB3", "t1"): ("A", "main"),
          ("HB4", "t1"): ("A", "main"), ("HB5", "child"): ("B", "main")}
    r2 = {("HB1", "t1"): ("A", "main"), ("HB2", "t1"): ("A", "secondary"), ("HB3", "t1"): ("B", "main"),
          ("HB6", "t1"): ("A", "main"), ("HB5", "t1"): ("B", "main")}
    got = {(b, t): v for b, t, v in compare(r1, r2, {"child": "t1"})}
    assert got == {("HB1", "t1"): "agreed", ("HB2", "t1"): "centrality", ("HB3", "t1"): "end", ("HB4", "t1"): "only_rater_1",
                   ("HB6", "t1"): "only_rater_2", ("HB5", "child"): "related", ("HB5", "t1"): "related"}, got
    print("second rater self-check passes")


if __name__ == "__main__":
    {"prep": prep, "final": final, "check": lambda r: check()}[sys.argv[1]](Path(sys.argv[2]).resolve())
