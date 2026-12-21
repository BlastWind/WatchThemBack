"""Whole-session topic run, 2026 regular session: the steps that need no model.

  prep      blind/bills.csv (one row per distinct summary), keys/duplicates.csv, work/sort/batch_NN.csv
  subjects  after sorting: subjects/<slug>/bills.csv (the subject's bills plus control bills from elsewhere)
  lists     after the readers: check subjects/<slug>/topics.json, write topic_list.json (all a rater may see)
  final     after the raters: final/topics.json and final/assignments.csv, energy included (what the app loads)
Run: python3 -I scripts/build_axes_session.py <prep|subjects> <worktree root>
Energy bills are left out: they were done first, in data/axes/energy/.
"""
import csv, json, random, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), *(str(Path(__file__).resolve().parents[1] / d) for d in ('raters', 'governments/us-va/normalize'))]  # moved there 2026-12-20
from build_axes_energy import CROSS_REF  # noqa: E402
from build_partB import load_session, norm  # noqa: E402

SEED = "20261218-axes-session2026"
BATCH = 150
N_CONTROLS = 8
FIELDS = ["row_id", "bill_number", "title", "summary"]


def write(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def prep(root, out):
    pool = load_session(root / "data/samples", 2026)
    energy = {norm(r["bill_number"]) for r in read(root / "data/axes/energy/blind/energy_bills.csv")}
    bills = sorted(b for b in pool if re.fullmatch(r"[HS]B\d+", b) and b not in energy)
    random.Random(SEED).shuffle(bills)
    first, rows, dups = {}, [], []
    for b in bills:
        title, summary = pool[b]
        summary = CROSS_REF.sub("", summary).strip()
        if summary.lower() in first:  # a companion with the same summary: assigned once, copied in the final step
            dups.append({"bill_number": b, "same_summary_as": first[summary.lower()]})
            continue
        first[summary.lower()] = b
        rows.append({"row_id": f"B{len(rows) + 1:04d}", "bill_number": b, "title": title, "summary": summary})
    assert len({r["bill_number"] for r in rows} | {d["bill_number"] for d in dups}) == len(bills)
    write(out / "blind/bills.csv", FIELDS, rows)
    write(out / "keys/duplicates.csv", ["bill_number", "same_summary_as"], dups)
    for i in range(0, len(rows), BATCH):
        write(out / f"work/sort/batch_{i // BATCH + 1:02d}.csv", FIELDS, rows[i:i + BATCH])
    chars = sorted(len(r["summary"]) for r in rows)
    print(len(bills), "bills;", len(rows), "distinct summaries;", len(dups), "copies;", -(-len(rows) // BATCH), "batches;",
          "summary chars median", chars[len(chars) // 2], "p95", chars[int(len(chars) * .95)], "total", sum(chars))


def subjects(root, out):
    slugs = [s["slug"] for s in json.load(open(out / "subjects.json"))["subjects"]]
    bills = {r["row_id"]: r for r in read(out / "blind/bills.csv")}
    placed = {}
    for f in sorted((out / "sort").glob("batch_*.csv")):
        for r in read(f):
            assert r["row_id"] in bills and r["row_id"] not in placed, r["row_id"]
            subs = [s for s in (r["subject"].strip(), r.get("second_subject", "").strip()) if s]
            assert subs and all(s in slugs for s in subs), r
            placed[r["row_id"]] = subs
    assert len(placed) == len(bills), f"{len(bills) - len(placed)} bills not sorted"
    for slug in slugs:
        mine = [i for i, subs in placed.items() if slug in subs]
        if slug == "other" or not mine:
            continue
        rng = random.Random(f"{SEED}-{slug}")
        controls = rng.sample(sorted(i for i in bills if i not in mine), N_CONTROLS)
        rows = [bills[i] for i in mine + controls]
        rng.shuffle(rows)
        write(out / f"subjects/{slug}/bills.csv", FIELDS, rows)
        write(out / f"keys/controls/{slug}.csv", ["row_id"], [{"row_id": i} for i in controls])
        print(slug, len(mine), "bills +", N_CONTROLS, "controls")


def subject_dirs(out):
    return sorted(p for p in (out / "subjects").iterdir() if (p / "bills.csv").exists())


def lists(root, out):
    for d in subject_dirs(out):
        if not (d / "topics.json").exists():
            print(d.name, "NO topics.json yet")
            continue
        topics = json.load(open(d / "topics.json"))["topics"]
        ids = [t["id"] for t in topics]
        assert len(set(ids)) == len(ids) and all(re.fullmatch(re.escape(d.name) + r"-\d\d", i) for i in ids), d.name
        for t in topics:
            assert all(t.get(k, "").strip() for k in ("question", "end_a", "end_b")), t["id"]
            # "anti-discrimination law", "quid pro quo" and "pro rata" name things in the law; neither labels an end of a topic
            assert not re.search(r"\b(pro\b(?! quo| rata)|anti\b(?!-discrimination))", " ".join(t[k] for k in ("question", "end_a", "end_b")), re.I), t["id"]
        keep = ("id", "question", "end_a", "end_b", "scope")  # the reader's example rows are not shown to the rater
        json.dump({"topics": [{k: t.get(k, "") for k in keep} for t in topics]}, open(d / "topic_list.json", "w"), indent=1)
        print(d.name, len(topics), "topics")


def final(root, out):
    ONE = "one rater, not checked by a person"
    names = {s["slug"]: s["name"] for s in json.load(open(out / "subjects.json"))["subjects"]}
    number = {r["row_id"]: r["bill_number"] for r in read(out / "blind/bills.csv")}
    copies = {}
    for r in read(out / "keys/duplicates.csv"):
        copies.setdefault(r["same_summary_as"], []).append(r["bill_number"])
    topics, rows, on_controls = [], [], 0
    for d in subject_dirs(out):
        mine = json.load(open(d / "topic_list.json"))["topics"]
        ids = {t["id"] for t in mine}
        topics += [{"id": t["id"], "subject": d.name, "question": t["question"], "end_a": t["end_a"], "end_b": t["end_b"],
                    "status": "draft"} for t in mine]
        controls = {r["row_id"] for r in read(out / f"keys/controls/{d.name}.csv")}
        rated = read(d / "rater.csv")
        assert {r["row_id"] for r in rated} == {r["row_id"] for r in read(d / "bills.csv")}, f"{d.name}: bills missing from rater.csv"
        seen = set()
        for r in rated:
            if not r["topic_id"].strip():
                continue
            key = (r["row_id"], r["topic_id"])
            assert r["topic_id"] in ids and r["end"] in ("A", "B", "mixed") and r["centrality"] in ("main", "secondary") and key not in seen, (d.name, r)
            seen.add(key)
            if r["row_id"] in controls:  # a bill from another subject, mixed in as a check: counted, never kept
                on_controls += 1
                continue
            for b in [number[r["row_id"]]] + copies.get(number[r["row_id"]], []):
                rows.append({"bill_number": b, "topic_id": r["topic_id"], "end": r["end"], "centrality": r["centrality"],
                             "reason": r["reason"], "basis": ONE})
    energy = root / "data/axes/energy"
    topics += [dict(t, subject="energy-utilities") for t in json.load(open(energy / "final/topics.json"))["topics"]]
    central = {(r["bill_number"], r["topic_id"]): r["centrality"] for r in read(energy / "centrality/rater.csv")}
    for r in read(energy / "final/assignments.csv"):  # a bill on one energy topic is main by definition
        rows.append(dict(r, centrality=central.get((r["bill_number"], r["topic_id"]), "main")))
    used = {r["topic_id"] for r in rows}
    empty = [t["id"] for t in topics if t["id"] not in used]
    topics = [t for t in topics if t["id"] in used]  # a topic no bill was assigned to is not shown
    subjects_used = sorted({t["subject"] for t in topics})
    (out / "final").mkdir(exist_ok=True)
    json.dump({"subjects": [{"slug": s, "name": names[s]} for s in subjects_used], "topics": topics},
              open(out / "final/topics.json", "w"), indent=1)
    write(out / "final/assignments.csv", ["bill_number", "topic_id", "end", "centrality", "reason", "basis"],
          sorted(rows, key=lambda r: (r["topic_id"], r["bill_number"])))
    n_controls = N_CONTROLS * len(subject_dirs(out))
    print(len(topics), "topics in", len(subjects_used), "subjects;", len(rows), "assignments on", len({r["bill_number"] for r in rows}),
          "bills;", sum(r["centrality"] == "secondary" for r in rows), "secondary;", sum(r["basis"] == ONE for r in rows), "by one rater")
    print("assignments made on control bills (dropped):", on_controls, "across", n_controls, "control slots")
    print("topics with no bill assigned (dropped):", len(empty), empty)


if __name__ == "__main__":
    root = Path(sys.argv[2]).resolve()
    {"prep": prep, "subjects": subjects, "lists": lists, "final": final}[sys.argv[1]](root, root / "data/axes/session2026")
