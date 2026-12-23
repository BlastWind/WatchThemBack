"""Place the bills of every loaded session on the topics: two blind raters, agreements applied.

  prep    batches and prompts under data/axes/all_sessions/work/ (git-ignored: they repeat LIS summaries)
  final   checks every rater file, writes placements.csv (what both raters said), disagreements.csv, handcheck.csv,
          blind_test.json and summary.json
Between the two: python3 -I raters/run_claude.py data/axes/all_sessions/spec.json 6 haiku

Items: every House and Senate bill with a summary that has no placement yet, one per distinct summary (a companion with
the same summary gets the same placements), plus KNOWN bills of 2026 whose placement two raters already agreed on, mixed
in unmarked: they are scored, never applied. A bill may sit on several topics, which raters/raters.py's one answer per
item does not fit; its other rules are kept."""
import csv, json, random, re, sys
from collections import Counter, defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "governments/us-va/normalize"), str(W / "raters")]
from build_partB import clean, norm, read_csv  # noqa: E402

OUT, LIS = W / "data/axes/all_sessions", W / "data/samples/14_lis_sessions"
SESSIONS = ("20231", "20241", "20242", "20251", "20261", "20262")
SEED, BATCH, KNOWN = 20261223, 50, 180
ENDS, CENTRAL = {"A", "B", "mixed", "none"}, {"main", "secondary"}
COLS = ["session", "bill_number", "topic_id", "end", "centrality", "reason", "basis"]


def write(path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def bills(session):
    """{bill number: (title, summary as introduced)} for the House and Senate bills of one session."""
    first = {}
    for r in read_csv(LIS / session / "Summaries.csv"):  # a few rows of the older files are cut short: no text
        first.setdefault(norm(r["SUM_BILNO"] or ""), clean(r["SUMMARY_TEXT"] or ""))
    return {n: (clean(r["Bill_description"]), first.get(n, "")) for r in read_csv(LIS / session / "Bills.csv")
            for n in [norm(r["Bill_id"])] if re.fullmatch(r"[HS]B\d+", n)}


def placed_2026():
    """{bill number: {(topic, end)}} as the site shows them, for the blind test and to know which bills have a topic."""
    import build_db
    got = defaultdict(set)
    for a in build_db.placements_after_merges():
        got[norm(a["bill_number"])].add((a["topic_id"], a["end"], a["centrality"]))
    return got


def prep():
    held, rng, first, same = placed_2026(), random.Random(SEED), {}, defaultdict(list)
    for s in SESSIONS:
        for n, (title, summary) in bills(s).items():
            if not summary or (s == "20261" and n in held):
                continue
            k = (title.lower(), summary.lower())
            same[k].append(f"{s}-{n}")
            first.setdefault(k, {"title": title, "summary": summary})
    b26 = bills("20261")
    known = rng.sample(sorted(n for n, t in held.items() if len(t) == 1 and b26[n][1]), KNOWN)
    items = [dict(v, bills=same[k], known="") for k, v in first.items()] + [{"title": b26[n][0], "summary": b26[n][1], "bills": [f"20261-{n}"], "known": n} for n in known]
    rng.shuffle(items)
    for i, r in enumerate(items, 1):
        r["item"] = f"i{i:05d}"
    topics = [t for t in json.loads((W / "data/registry/topics.json").read_text())["topics"] if t["status"] != "merged"]
    lines, work = [f"{t['id']} | {t['question']} | A: {t['end_a']} | B: {t['end_b']}" for t in topics], OUT / "work"
    work.mkdir(parents=True, exist_ok=True)
    half = len(lines) // 2
    for i, part in enumerate((lines[:half], lines[half:]), 1):
        (work / f"topics_{i}.txt").write_text("\n".join(part) + "\n")
    text = (OUT / "method/rater_prompt.md").read_text().split("\n---\n", 1)[1]
    n = -(-len(items) // BATCH)
    for b in range(n):
        part, name = items[b * BATCH:(b + 1) * BATCH], f"{b + 1:03d}"
        (work / f"batch_{name}.jsonl").write_text("".join(json.dumps({k: r[k] for k in ("item", "title", "summary")}, ensure_ascii=False) + "\n" for r in part))
        for rater in (1, 2):
            fill = {"{topics_1}": work / "topics_1.txt", "{topics_2}": work / "topics_2.txt", "{batch_file}": work / f"batch_{name}.jsonl", "{out_file}": OUT / f"rater_{rater}/batch_{name}.csv"}
            t = text
            for k, v in fill.items():
                t = t.replace(k, str(v))
            (work / f"prompt_r{rater}_b{name}.md").write_text(t)
    (work / "key.json").write_text(json.dumps({r["item"]: {"bills": r["bills"], "known": r["known"]} for r in items}))
    (OUT / "spec.json").write_text(json.dumps({"name": "bills of every session on the topics", "prompt": "data/axes/all_sessions/method/rater_prompt.md", "raters": 2, "batches": n, "batch_size": BATCH,
                                               "tools": "Read,Write", "ext": "csv", "model": "haiku", "seed": SEED, "out": "data/axes/all_sessions"}, indent=1) + "\n")
    print(len(items), "items,", sum(len(r["bills"]) for r in items), "bills,", n, "batches")


def check(rater, name, topics):
    """One rater file, checked: {item: {topic: (end, centrality, reason)}}. A line that names no known topic is dropped and counted."""
    want = {json.loads(x)["item"] for x in open(OUT / f"work/batch_{name}.jsonl", encoding="utf-8")}
    got, bad = {i: {} for i in want}, Counter()
    seen = set()
    for r in csv.DictReader(open(OUT / f"rater_{rater}/batch_{name}.csv", encoding="utf-8", newline="")):
        item, topic, end, central = (str(r.get(k) or "").strip() for k in ("item", "topic_id", "end", "centrality"))
        if item not in want:
            bad["unknown item"] += 1
            continue
        seen.add(item)
        if not topic or end == "none":
            continue
        if topic not in topics or end not in ENDS or central not in CENTRAL:
            bad["unusable line"] += 1
            continue
        got[item][topic] = (end, central, (r.get("reason") or "").strip())
    bad["bill not answered"] = len(want - seen)
    return {i: t for i, t in got.items() if i in seen}, bad


def both(a, b):
    """What two raters agree on for one bill: the topics both named with the same end. Main only if both said main."""
    return {t: (a[t][0], "main" if a[t][1] == b[t][1] == "main" else "secondary", a[t][2]) for t in a if t in b and a[t][0] == b[t][0]}


assert both({"t": ("A", "main", "x"), "u": ("B", "main", "y")}, {"t": ("A", "secondary", "z"), "u": ("A", "main", "w")}) == {"t": ("A", "secondary", "x")}


def final():
    key, spec = json.loads((OUT / "work/key.json").read_text()), json.loads((OUT / "spec.json").read_text())
    topics = {t["id"] for t in json.loads((W / "data/registry/topics.json").read_text())["topics"] if t["status"] != "merged"}
    said, bad = ({}, {}), Counter()
    for b in range(1, spec["batches"] + 1):
        for r in (1, 2):
            got, wrong = check(r, f"{b:03d}", topics)
            said[r - 1].update(got)
            bad.update(wrong)
    held, rows, split, test, unanswered = placed_2026(), [], [], Counter(), []
    for item, k in key.items():
        a, b = said[0].get(item), said[1].get(item)
        if a is None or b is None:
            unanswered += k["bills"]
            continue
        agreed = both(a, b)
        if k["known"]:
            (topic, end, _), = held[k["known"]]
            test["bills"] += 1
            test["right topic and end"] += agreed.get(topic, ("",))[0] == end
            test["agreed on another topic"] += any(t != topic for t in agreed)
            test["right topic, opposite end"] += topic in agreed and agreed[topic][0] != end
            test["placements agreed"] += len(agreed)
            continue
        for bill in k["bills"]:
            s, n = bill.split("-")
            rows += [dict(session=s, bill_number=n, topic_id=t, end=e, centrality=c, reason=why, basis="agreed by two raters, not checked by a person") for t, (e, c, why) in agreed.items()]
        for t in sorted({*a, *b} - {*agreed}):
            split.append({"bills": " ".join(k["bills"]), "topic_id": t, "rater_1": a.get(t, ("not placed",))[0], "rater_2": b.get(t, ("not placed",))[0], "reason_1": a.get(t, ("",) * 3)[2], "reason_2": b.get(t, ("",) * 3)[2], "your_ruling": ""})
    rows.sort(key=lambda r: (r["session"], r["bill_number"], r["topic_id"]))
    write(OUT / "placements.csv", COLS, rows)
    write(OUT / "disagreements.csv", ["bills", "topic_id", "rater_1", "rater_2", "reason_1", "reason_2", "your_ruling"], split)
    write(OUT / "handcheck.csv", [*COLS, "your_judgment (right / wrong)"], random.Random(SEED).sample(rows, min(60, len(rows))))
    s = {"items": len(key), "placements agreed": len(rows), "bills placed": len({(r["session"], r["bill_number"]) for r in rows}), "disagreements": len(split), "bills not answered by a rater": len(unanswered),
         "bills placed by session": dict(Counter(s for s, _ in {(r["session"], r["bill_number"]) for r in rows})), "lines set aside": dict(bad), "blind test (2026 bills already agreed by two raters)": dict(test)}
    (OUT / "summary.json").write_text(json.dumps(s, indent=1) + "\n")
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    {"prep": prep, "final": final}[sys.argv[1]]()
