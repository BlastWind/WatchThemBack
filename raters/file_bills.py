"""Filing a government's bills on the issues, from the first run to the last (AGENTS.md, "how a bill is filed"). The same steps for every government:

  propose   issues/: every bill on no issue and not routine, for two readers who name the issues the registry lacks
  proposed  issues/proposals.csv, for the agent to merge, reword and add to data/registry/topics.json (raters/topic_registry.py), telling the user which
  place     every bill still on no issue and not routine, one item per distinct title and summary, for two raters: an issue and an end, or a kind of routine
  third     third/: those on which at least one named an issue and the two did not agree, for a third rater
  final     placements.csv, routine.csv, handcheck.csv, summary.json; open.csv is what is left (rule on it in decided.csv and run final again)
Usage: python3 -I raters/file_bills.py <government> <step> [folder of this run, "unplaced" if not given]
Between them: python3 -I raters/run_claude.py <the spec.json it names> 6 haiku
It reads the page data of the last build and writes data/axes/<government>/<folder>/. Then list placements.csv and routine.csv in the government's
build.json, newest decision first, and build again. The prompts are raters/prompts/, copied into each run with its results; Virginia's first runs,
which settled this method, are scripts/place_bills.py, scripts/new_topics.py and scripts/cut_2024.py."""
import collections, csv, json, random, re, sys
from collections import Counter
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "raters"), str(W / "build")]
import bill_tags as T  # noqa: E402
import government as G  # noqa: E402

U, PAGES = G.data("axes") / (sys.argv[2] if len(sys.argv) > 2 else "unplaced"), G.PAGE
ENDS, CENTRAL = {"A", "B", "mixed", "none"}, {"main", "secondary"}
KINDS = {"emergency", "duties", "appointment", "honor", "study", "procedure", "budget", "charter", "one-person", "wording", "statement"}
DECIDED = "ruled by the agent in decided.csv, not checked by a person"


def topic_files(work):
    work.mkdir(parents=True, exist_ok=True)
    lines = [f"{t['id']} | {t['question']} | A: {t['end_a']} | B: {t['end_b']}" for t in T.registry()[1]]
    for i, part in enumerate((lines[:len(lines) // 2], lines[len(lines) // 2:]), 1):
        (work / f"topics_{i}.txt").write_text("\n".join(part) + "\n")
    return {"{topics_1}": work / "topics_1.txt", "{topics_2}": work / "topics_2.txt"}


def unfiled():
    """Every bill the site shows on no issue and not routine: [{title, summary, bills}], one per distinct title and summary."""
    left = {r[0]: r for r in json.loads((PAGES / "v3-bills.json").read_text()) if not r[6] and r[12] is None}
    page = {k: v for f in (PAGES / "pack/v3-bill").glob("*.json") for k, v in json.loads(f.read_text()).items() if k in left}
    same, clean = collections.defaultdict(list), T.blind()
    for k, r in left.items():
        words = clean(re.sub(r"<[^>]+>", " ", page.get(k, {}).get("summary") or ""))[:600]
        same[r[2], words].append(f"{r[10]}-{k.removeprefix(r[10] + '-')}")  # the newest session's keys have no session in them
    assert len({b for x in same.values() for b in x}) == len(left), "two bills share a session and a number"
    return [{"title": t, "summary": s, "bills": " ".join(b)} for (t, s), b in sorted(same.items())]


def propose():
    items = [{**r, "item": f"n{i:05d}"} for i, r in enumerate(unfiled(), 1)]  # in title order, so like bills sit together
    T.write(U / "issues/items.csv", ["item", "bills", "title"], items)
    T.batches(U / "issues", [{k: r[k] for k in ("item", "title", "summary")} for r in items], 135, "issues missing from the registry",
              {**topic_files(U / "issues/work"), "{subjects}": ", ".join(s["slug"] for s in T.registry()[0])}, prompt="propose")


def proposed():
    key, out, bad = {r["item"]: r for r in T.read(U / "issues/items.csv")}, [], 0
    for r in (1, 2):
        for f in sorted((U / f"issues/rater_{r}").glob("batch_*.csv")):
            for row in T.read(f):
                items = [i for i in re.findall(r"n\d{5}", row.get("items") or "") if i in key]
                if len(items) < 2 or not row.get("question"):
                    bad += 1
                    continue
                out.append({"proposal": f"p{len(out) + 1:04d}", "reader": r, "batch": f.stem[6:], **{k: (row.get(k) or "").strip() for k in ("subject", "question", "end_a", "end_b", "toward_a", "toward_b")},
                            "bills": sum(len(key[i]["bills"].split()) for i in items), "items": " ".join(items)})
    T.write(U / "issues/proposals.csv", ["proposal", "reader", "batch", "subject", "question", "end_a", "end_b", "toward_a", "toward_b", "bills", "items"], out)
    print(len(out), "proposals,", bad, "set aside; by reader", dict(Counter(r["reader"] for r in out)))


def place():
    items = [{**r, "item": f"u{i:05d}"} for i, r in enumerate(unfiled(), 1)]
    T.write(U / "items.csv", ["item", "bills", "title"], items)
    random.Random(T.SEED).shuffle(items)
    T.batches(U, [{k: r[k] for k in ("item", "title", "summary")} for r in items], 60, "the bills on no issue", topic_files(U / "work"), prompt="place")
    print(sum(len(r["bills"].split()) for r in items), "bills,", sum(not r["summary"] for r in items), "items with no summary")


def check(out, rater, name, topics):
    """One rater file, checked: {item: {topic: (end, centrality, reason)}}. A line that names no known topic is dropped and counted."""
    want = {json.loads(x)["item"] for x in open(out / f"work/batch_{name}.jsonl", encoding="utf-8")}
    got, bad = {i: {} for i in want}, Counter()
    seen = set()
    for r in csv.DictReader(open(out / f"rater_{rater}/batch_{name}.csv", encoding="utf-8", newline="")):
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


def rated():
    live, items, said = {t["id"] for t in T.registry()[1]}, {r["item"]: r for r in T.read(U / "items.csv")}, []
    for r in (1, 2):
        got, kind = {}, {}
        for b in range(1, json.loads((U / "spec.json").read_text())["batches"] + 1):
            x, bad = check(U, r, f"{b:03d}", live)
            got.update(x)
            print(f"rater {r} batch {b}:", {k: n for k, n in bad.items() if n})
            kind.update({a["item"]: a["reason"].strip().lower() for a in T.read(U / f"rater_{r}/batch_{b:03d}.csv") if not (a["topic_id"] or "").strip()})
        said.append((got, kind))
    return live, items, said


def third():
    _, items, ((a, _), (b, _)) = rated()
    topics = {t["id"]: t for t in T.registry()[1]}
    words = {r["item"]: r for f in sorted((U / "work").glob("batch_*.jsonl")) for r in map(json.loads, open(f, encoding="utf-8"))}
    split = [i for i in sorted(items) if (a.get(i) or b.get(i)) and not both(a.get(i) or {}, b.get(i) or {})]
    T.batches(U / "third", [{**words[i], "choices": [f"{t} | {topics[t]['question']} | A: {topics[t]['end_a']} | B: {topics[t]['end_b']}" for t in sorted({*a.get(i, {}), *b.get(i, {})})]} for i in split],
              60, "a third rater on the bills two did not agree on", {}, (1,), prompt="third")


def final():
    live, items, said = rated()
    (a, ka), (b, kb) = said
    c = {r["item"]: r for f in sorted((U / "third/rater_1").glob("batch_*.csv")) for r in T.read(f)}
    mine = collections.defaultdict(list)  # {item: rows}; a row with a kind and no topic is routine, with neither is left open
    for r in T.read(U / "decided.csv") if (U / "decided.csv").exists() else []:
        assert r["item"] in items and (not r["topic_id"] or r["topic_id"] in live and r["end"] in ENDS) and r["kind"] in {*KINDS, ""}, r
        mine[r["item"]].append(r)
    placed, routine, left, tally = [], [], [], collections.Counter()
    for i, it in items.items():
        bills = [dict(zip(("session", "bill_number"), x.split("-", 1))) for x in it["bills"].split()]
        got = {} if a.get(i) is None or b.get(i) is None else both(a[i], b[i])
        got, basis = {t: (*x, T.AGREED) for t, x in got.items()}, T.AGREED
        kind = ka.get(i) if not a.get(i) and not b.get(i) and ka.get(i) in KINDS and ka.get(i) == kb.get(i) else None
        if not got and (x := c.get(i)) and any(x["topic_id"] in (s.get(i) or {}) and s[i][x["topic_id"]][0] == x["end"] for s in (a, b)):
            got, basis = {x["topic_id"]: (x["end"], "main", x["reason"], T.THIRD)}, T.THIRD
        if i in mine:
            got, kind, basis = {r["topic_id"]: (r["end"], "main", r["reason"], DECIDED) for r in mine[i] if r["topic_id"]}, mine[i][0]["kind"], DECIDED
        for t, (end, central, why, who) in got.items():
            placed += [{**x, "topic_id": t, "end": end, "centrality": central, "reason": why, "basis": who} for x in bills]
        if got:
            tally["on an issue, " + {DECIDED: "Claude", T.THIRD: "two of three raters"}.get(basis, "two raters")] += len(bills)
        elif kind:
            routine += [{**x, "kind": kind, "basis": basis} for x in bills]
            tally["routine"] += len(bills)
        else:
            tally["still open"] += len(bills)
        if not got and not kind:
            left.append({**it, "rater_1": " ".join(f"{t}:{x[0]}" for t, x in (a.get(i) or {}).items()) or ka.get(i, ""), "rater_3": f"{c[i]['topic_id']}:{c[i]['end']}" if i in c else "", "rater_2": " ".join(f"{t}:{x[0]}" for t, x in (b.get(i) or {}).items()) or kb.get(i, "")})
    T.write(U / "placements.csv", ["session", "bill_number", "topic_id", "end", "centrality", "reason", "basis"], placed)
    T.write(U / "routine.csv", ["session", "bill_number", "kind", "basis"], routine)
    T.write(U / "open.csv", ["item", "bills", "title", "rater_1", "rater_2", "rater_3"], left)
    T.write(U / "handcheck.csv", ["session", "bill_number", "topic_id", "end", "reason", "basis", "your_judgment (right / wrong)"], random.Random(T.SEED).sample(placed, min(40, len(placed))))
    (U / "summary.json").write_text(json.dumps({"bills": sum(len(r["bills"].split()) for r in items.values()), **dict(sorted(tally.items()))}, indent=1) + "\n")
    print((U / "summary.json").read_text())


if __name__ == "__main__":
    G.run_step({"propose": propose, "proposed": proposed, "place": place, "third": third, "final": final})
