"""The topic tree (plan.md, "Reorganisation, 2026-12-19"): which topics are narrower cases of others.

  candidates  write data/axes/session2026/review/tree/candidates.csv: pairs of live topics worth asking about
              - every cross-subject pair from the overlap review that either rater of 2026-12-19 called overlap or
                same and that was not merged (read through merges);
              - every pair of topics sharing a subject that share at least two bills placed as main.
              Needs the app database (app/<government>.db) for subjects and bills.
  apply       after raters/raters.py final: add the agreed "narrower" rulings to the ledger, as long as the tree
              stays a tree (one parent, no loop, at most three levels). Agreed pairs that would break it, and
              agreed "same", go to the user in tree/for_the_user.csv.

Usage: python3 -I raters/topic_tree.py candidates|apply <repo root>
"""
import csv, datetime, sqlite3, sys
from itertools import combinations
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / 'build')]
import government as G  # noqa: E402
import ledger as LG  # noqa: E402

REVIEW = "data/axes/session2026/review"
SHOW = ["question_1", "end_a_1", "end_b_1", "subjects_1", "bills_1", "question_2", "end_a_2", "end_b_2", "subjects_2",
        "bills_2", "shared_bills"]


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def candidates(root):
    R = root / REVIEW
    cand = {r["pair"]: r for r in read(R / "overlap_candidates.csv")}
    r1 = {r["pair"]: r for r in read(R / "raters/rater_1.csv")}
    r2 = {r["pair"]: r for r in read(R / "raters/rater_2.csv")}
    folds = LG.topic_folds(LG.load(LG.path(root)))
    to = lambda t: folds.get(t, (t, False))[0]
    why = {}
    for p, x in cand.items():
        if {r1[p]["suggestion"], r2[p]["suggestion"]} & {"overlap", "same"}:
            a, b = sorted((to(x["topic_1"]), to(x["topic_2"])))
            if a != b:
                why.setdefault((a, b), f"overlap review {p}")
    con = sqlite3.connect(G.DB)
    topics = {r[0]: r for r in con.execute("SELECT id, question, end_a, end_b FROM topic")}
    subs = {}
    for t, s in con.execute("SELECT topic_id, subject_id FROM topic_subject"):
        subs.setdefault(t, set()).add(s)
    main = {}
    for b, t in con.execute("SELECT bill_id, topic_id FROM assignment WHERE centrality = 'main'"):
        main.setdefault(t, set()).add(b)
    for a, b in combinations(sorted(main), 2):
        if subs[a] & subs[b] and len(main[a] & main[b]) >= 2:
            why.setdefault((a, b), "same subject, two or more shared bills")
    rows = []
    for (a, b), w in sorted(why.items()):
        assert a in topics and b in topics, (a, b)
        row = {"pair": f"{a}|{b}", "topic_1": a, "topic_2": b, "why_listed": w,
               "shared_bills": len(main.get(a, set()) & main.get(b, set()))}
        for n, t in ((1, a), (2, b)):
            _, q, ea, eb = topics[t]
            row.update({f"question_{n}": q, f"end_a_{n}": ea, f"end_b_{n}": eb, f"subjects_{n}": ", ".join(sorted(subs[t])),
                        f"bills_{n}": len(main.get(t, set()))})
        rows.append(row)
    out = root / REVIEW / "tree/candidates.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["pair", "topic_1", "topic_2", "why_listed"] + SHOW, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} candidate pairs -> {out.relative_to(root)}")


def apply(root):
    T = root / REVIEW / "tree"
    rows = LG.load(LG.path(root))
    live = {r[0] for r in sqlite3.connect(G.DB).execute("SELECT id FROM topic")}
    add, hold = [], []
    for r in read(T / "agreed.csv"):
        a, b = r["pair"].split("|")
        rel = r["relation"]
        if rel in ("related, neither inside", "different"):
            continue
        if rel == "same":
            hold.append(dict(r, why="both raters now call them the same question; the overlap review did not agree"))
            continue
        child, parent = (a, b) if rel == "1 inside 2" else (b, a)
        ruling = {"date": datetime.date.today().isoformat(), "entity": "topic", "relation": "narrower", "id_a": child, "id_b": parent,
                  "detail": r["ends"], "decided_by": "two raters agreed",
                  "basis": f"both raters: {child} is a narrower case of {parent}, ends {r['ends']}; the user ruled that agreements apply (2026-12-19)",
                  "source": f"{REVIEW}/tree/agreed.csv"}
        try:
            LG.topic_tree(rows + add + [ruling], live)
            add.append(ruling)
        except AssertionError as e:
            hold.append(dict(r, why=f"would break the tree: {e}"))
    LG.append(LG.path(root), add)
    cols = ["pair", "item", "relation", "ends", "why", "your_ruling"]
    with open(T / "for_the_user.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(hold)
    print(f"ledger: {len(add)} narrower rulings added; {len(hold)} agreed pairs held for the user")


if __name__ == "__main__":
    {"candidates": candidates, "apply": apply}[sys.argv[1]](Path(sys.argv[2]).resolve())
