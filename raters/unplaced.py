"""The bills on no issue, judged again after new issues were added for them (data/axes/unplaced/METHOD.md).

  prep     every bill the page data shows on no issue and not routine, one item per distinct title and summary, for two raters
  third    third/: those on which at least one named an issue and the two did not agree, for a third rater
  final    open.csv (for Claude to decide, decided.csv) -> placements.csv, routine.csv, handcheck.csv, summary.json
Between them: python3 -I raters/run_claude.py data/axes/unplaced[/third]/spec.json 6 haiku"""
import collections, json, random, re, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "raters"), str(W / "governments/us-va/normalize")]
import bill_tags as T  # noqa: E402
import new_topics as N  # noqa: E402
import place_bills as P  # noqa: E402

U, PAGES = W / "data/axes/unplaced", W / "app/static/data/us-va"
KINDS = {"emergency", "duties", "appointment", "honor", "study", "procedure", "budget", "charter", "one-person", "wording", "statement"}
CLAUDE = "Claude, asked by the user to decide, 2026-12-24"


def prep():
    left = {r[0]: r for r in json.loads((PAGES / "v3-bills.json").read_text()) if not r[6] and r[12] is None}
    page = {k: v for f in (PAGES / "pack/v3-bill").glob("*.json") for k, v in json.loads(f.read_text()).items() if k in left}
    same = collections.defaultdict(list)
    for k, r in left.items():
        words = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page[k].get("summary") or "")).strip()[:600]
        same[r[2], words].append(f"{r[10]}-{k.split('-')[-1]}")
    items = [{"item": f"u{n:04d}", "title": t, "summary": s, "bills": b} for n, ((t, s), b) in enumerate(sorted(same.items()), 1)]
    random.Random(T.SEED).shuffle(items)
    N.batches(U, items, 60, "the bills on no issue, judged again")
    T.write(U / "items.csv", ["item", "bills", "title"], [{**r, "bills": " ".join(r["bills"])} for r in sorted(items, key=lambda r: r["item"])])
    print(len(left), "bills,", sum(not r["summary"] for r in items), "items with no summary")


def rated():
    live, items, said = {t["id"] for t in T.registry()[1]}, {r["item"]: r for r in T.read(U / "items.csv")}, []
    P.OUT = U
    for r in (1, 2):
        got, kind = {}, {}
        for b in range(1, json.loads((U / "spec.json").read_text())["batches"] + 1):
            x, bad = P.check(r, f"{b:03d}", live)
            got.update(x)
            print(f"rater {r} batch {b}:", {k: n for k, n in bad.items() if n})
            kind.update({a["item"]: a["reason"].strip().lower() for a in T.read(U / f"rater_{r}/batch_{b:03d}.csv") if not (a["topic_id"] or "").strip()})
        said.append((got, kind))
    return live, items, said


def third():
    _, items, ((a, _), (b, _)) = rated()
    topics = {t["id"]: t for t in T.registry()[1]}
    words = {r["item"]: r for f in sorted((U / "work").glob("batch_*.jsonl")) for r in map(json.loads, open(f, encoding="utf-8"))}
    split = [i for i in sorted(items) if (a.get(i) or b.get(i)) and not P.both(a.get(i) or {}, b.get(i) or {})]
    T.batches(U / "third", [{**words[i], "choices": [f"{t} | {topics[t]['question']} | A: {topics[t]['end_a']} | B: {topics[t]['end_b']}" for t in sorted({*a.get(i, {}), *b.get(i, {})})]} for i in split],
              60, "a third rater on the bills two did not agree on", {}, (1,))


def final():
    live, items, said = rated()
    (a, ka), (b, kb) = said
    c = {r["item"]: r for f in sorted((U / "third/rater_1").glob("batch_*.csv")) for r in T.read(f)}
    mine = collections.defaultdict(list)  # {item: rows}; a row with a kind and no topic is routine, with neither is left open
    for r in T.read(U / "decided.csv") if (U / "decided.csv").exists() else []:
        assert r["item"] in items and (not r["topic_id"] or r["topic_id"] in live and r["end"] in P.ENDS) and r["kind"] in {*KINDS, ""}, r
        mine[r["item"]].append(r)
    placed, routine, left, tally = [], [], [], collections.Counter()
    for i, it in items.items():
        bills = [dict(zip(("session", "bill_number"), x.split("-"))) for x in it["bills"].split()]
        got = {} if a.get(i) is None or b.get(i) is None else P.both(a[i], b[i])
        got, basis = {t: (*x, T.AGREED) for t, x in got.items()}, T.AGREED
        kind = ka.get(i) if not a.get(i) and not b.get(i) and ka.get(i) in KINDS and ka.get(i) == kb.get(i) else None
        if not got and (x := c.get(i)) and any(x["topic_id"] in (s.get(i) or {}) and s[i][x["topic_id"]][0] == x["end"] for s in (a, b)):
            got, basis = {x["topic_id"]: (x["end"], "main", x["reason"], T.THIRD)}, T.THIRD
        if i in mine:
            got, kind, basis = {r["topic_id"]: (r["end"], "main", r["reason"], CLAUDE) for r in mine[i] if r["topic_id"]}, mine[i][0]["kind"], CLAUDE
        for t, (end, central, why, who) in got.items():
            placed += [{**x, "topic_id": t, "end": end, "centrality": central, "reason": why, "basis": who} for x in bills]
        if got:
            tally["on an issue, " + {CLAUDE: "Claude", T.THIRD: "two of three raters"}.get(basis, "two raters")] += len(bills)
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
    {"prep": prep, "third": third, "final": final}[sys.argv[1]]()
