"""Maryland, 2026-12-25: what the raters' separate runs left uneven. One-off, kept so the result can be disputed (data/axes/us-md/METHOD.md).

  moved   recheck/moved.csv, recheck/off.csv: bills the second look put on one of the 11 new issues leave the issue the first run gave them
  prep    twins/: pairs filed in both chambers in one session, same title and nearly the same text, that two raters put on different issues,
          or only one of the two on an issue; a third rater picks among the issues named for either
  final   twins/placements.csv, twins/off.csv, twins/not_routine.csv, twins/open.csv. Each bill keeps the end its own raters gave, if they named that issue
Usage: python3 -I scripts/cross_filed_md.py us-md <step> <the database the runs were made from>
Pairs on opposite ends of one issue are listed (twins/opposite.csv), never sent: "from 8 to 4" and "from 4 to 8" look alike."""
import collections, csv, difflib, json, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "raters"), str(W / "build")]
import bill_tags as T  # noqa: E402

A = W / "data/axes/us-md"
NEAR = .8
COLS = ["session", "bill_number", "topic_id", "end", "centrality", "reason", "basis"]
key = lambda r: (r["session"], r["bill_number"])
main = lambda rows: [r for r in rows if r["centrality"] == "main"]


def moved():
    new = {t["registry_id"] for t in json.loads((A / "new_topics/proposed.json").read_text())["topics"]}
    rows = [r for r in T.read(A / "recheck/placements.csv") if r["topic_id"] in new and r["centrality"] == "main"]
    now = {key(r) for r in rows}
    T.write(A / "recheck/moved.csv", COLS, rows)
    T.write(A / "recheck/off.csv", ["session", "bill_number", "topic_id", "note"],
            [{**r, "note": "the second look put it on a new issue"} for r in main(T.read(A / "unplaced/placements.csv")) if key(r) in now])
    print(len(now), "bills moved to a new issue")


def held():
    """{bill: its placements in force}, {bill: kind of routine}."""
    off = {(*key(r), r["topic_id"]) for r in T.read(A / "recheck/off.csv")}
    on, kind = collections.defaultdict(list), {}
    for f in ("recheck/moved.csv", "unplaced/placements.csv", "unplaced_2/placements.csv"):
        for r in T.read(A / f):
            if f.startswith("recheck") or (*key(r), r["topic_id"]) not in off:
                on[key(r)].append(r)
    for f in ("unplaced/routine.csv", "unplaced_2/routine.csv"):
        kind.update({key(r): r["kind"] for r in T.read(A / f)})
    return on, kind


def pairs():
    plain, same = lambda x: " ".join(re.sub("[–—]", "-", x).split()), collections.defaultdict(list)
    for s, n, t, x in sqlite3.connect(sys.argv[2]).execute("SELECT session, number, title_raw, summary FROM bill ORDER BY id"):
        same[plain(t), s].append(((s, n), plain(x)))
    for (title, _), bills in sorted(same.items()):
        if len(bills) == 2 and difflib.SequenceMatcher(None, bills[0][1], bills[1][1], autojunk=False).ratio() > NEAR:
            yield title, bills


def prep():
    (on, kind), items, opposite = held(), [], []
    live, clean = {t["id"]: t for t in T.registry()[1]}, T.blind()
    for title, ((a, x), (b, y)) in pairs():
        ma, mb = ({r["topic_id"]: r["end"] for r in main(on.get(k, []))} for k in (a, b))
        both = set(ma) & set(mb)
        if any({ma[t], mb[t]} == {"A", "B"} for t in both):
            opposite.append({"title": title, "bill_1": "-".join(a), "bill_2": "-".join(b), "issue": " ".join(both), "text_1": x, "text_2": y})
        if both or not ma and not mb or any(on.get(k) and not m for k, m in ((a, ma), (b, mb))):
            continue
        items.append({"item": f"t{len(items) + 1:04d}", "bills": "-".join(a) + " " + "-".join(b), "title": title, "summary": clean(max(x, y, key=len))[:600],
                      "choices": [f"{t} | {live[t]['question']} | A: {live[t]['end_a']} | B: {live[t]['end_b']}" for t in sorted({*ma, *mb})]})
    T.write(A / "twins/items.csv", ["item", "bills", "title"], items)
    T.write(A / "twins/opposite.csv", ["title", "bill_1", "bill_2", "issue", "text_1", "text_2"], opposite)
    T.batches(A / "twins", [{k: r[k] for k in ("item", "title", "summary", "choices")} for r in items], 60, "a third rater on cross-filed pairs filed apart", {}, (1,), prompt="third")
    print(len(opposite), "pairs on opposite ends")


def final():
    (on, kind), placed, off, not_routine, left = held(), [], [], [], []
    said = {r["item"]: r for f in sorted((A / "twins/rater_1").glob("batch_*.csv")) for r in T.read(f)}
    for it in T.read(A / "twins/items.csv"):
        x, two = said.get(it["item"]), [tuple(b.split("-", 1)) for b in it["bills"].split()]
        if not x or not any(r["topic_id"] == x["topic_id"] for k in two for r in main(on.get(k, []))):
            left.append(it)
            continue
        for k in two:
            old = main(on.get(k, []))
            if any(r["topic_id"] == x["topic_id"] for r in old):
                continue
            placed.append({"session": k[0], "bill_number": k[1], **{c: x[c] for c in ("topic_id", "end", "reason")}, "centrality": "main", "basis": T.THIRD + ", judged with the same bill in the other chamber"})
            off += [{**r, "note": "filed with the same bill in the other chamber"} for r in old]
            not_routine += [{"session": k[0], "bill_number": k[1]}] if k in kind else []
    T.write(A / "twins/placements.csv", COLS, placed)
    T.write(A / "twins/off.csv", ["session", "bill_number", "topic_id", "note"], off)
    T.write(A / "twins/not_routine.csv", ["session", "bill_number"], not_routine)
    T.write(A / "twins/open.csv", ["item", "bills", "title"], left)
    print(len(placed), "bills placed with their pair;", len(off), "placements replaced;", len(left), "pairs left as they were")


if __name__ == "__main__":
    {"moved": moved, "prep": prep, "final": final}[sys.argv[1]]()  # the shared code has taken the government out of the arguments
