"""The bills of 2024 whose summary our reader had cut at its first comma, judged again on the full text (data/axes/cut_2024/METHOD.md).

  prep <full.json> <cut.json>   {bill number: full summary as introduced}, [the numbers that were cut] -> batches for two raters
  final    where both agree and it is not what the site has: placements.csv, off.csv (what that replaces), routine.csv; same.csv, unsettled.csv, summary.json
Between them: python3 -I raters/run_claude.py data/axes/cut_2024/spec.json 6 haiku"""
import collections, csv, json, random, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "scripts"), str(W / "raters"), str(W / "governments/us-va/normalize"), str(W / "build")]
import bill_tags as T  # noqa: E402
import new_topics as N  # noqa: E402
import file_bills as U  # noqa: E402

C = W / "data/axes/cut_2024"
FULL = "agreed by two raters on the full summary, not checked by a person"


def prep():
    full, cut = (json.loads(Path(p).read_text()) for p in sys.argv[2:4])
    rows = {r[0]: r for r in json.loads((U.PAGES / "v3-bills.json").read_text()) if r[10] == "20241"}
    items = [{"item": b, "title": rows["2024-" + b][2], "summary": full[b][:600]} for b in cut if "2024-" + b in rows]
    random.Random(T.SEED).shuffle(items)
    N.batches(C, items, 60, "bills of 2024 judged again on the full summary")


def final():
    live, said, kinds = {t["id"] for t in T.registry()[1]}, [], []
    for r in (1, 2):
        got, kind = {}, {}
        for b in range(1, json.loads((C / "spec.json").read_text())["batches"] + 1):
            x, bad = U.check(C, r, f"{b:03d}", live)
            got.update(x)
            print(f"rater {r} batch {b}:", {k: n for k, n in bad.items() if n})
            kind.update({a["item"]: a["reason"].strip().lower() for a in T.read(C / f"rater_{r}/batch_{b:03d}.csv") if not (a["topic_id"] or "").strip()})
        said.append(got), kinds.append(kind)
    now = collections.defaultdict(dict)  # what the site has: the page data of the last build, then the later run
    for f in (U.PAGES / "pack/v3-bill").glob("*.json"):
        for k, v in json.loads(f.read_text()).items():
            if v["session"] == "20241":
                now[k[5:]] = {t["id"]: t["end"] for t in v["topics"]}
    for r in T.read(W / "data/axes/unplaced/placements.csv"):
        if r["session"] == "20241":
            now[r["bill_number"]][r["topic_id"]] = r["end"]
    routine = {k[5:] for k, r in {r[0]: r for r in json.loads((U.PAGES / "v3-bills.json").read_text())}.items() if r[10] == "20241" and r[12] is not None} | {r["bill_number"] for r in T.read(U.U / "routine.csv") if r["session"] == "20241"}
    held = {(r["session"], r["bill_number"]) for p in ("decided/placements.csv", "unplaced/placements.csv", "unplaced/routine.csv") for r in T.read(W / "data/axes" / p) if "decide" in r["basis"]}  # a decision stands
    keep = {r["bill_number"]: r["do"] for r in T.read(C / "keep.csv")} if (C / "keep.csv").exists() else {}  # {bill: "old" | "both"}: Claude read both answers
    placed, off, same, left, tally = [], [], [], [], collections.Counter()
    for i in sorted(set(said[0]) & set(said[1])):
        both, bill = U.both(said[0][i], said[1][i]), {"session": "20241", "bill_number": i}
        main = {t for t, x in both.items() if x[1] == "main"}
        if ("20241", i) in held:
            tally["decided already"] += 1
        elif keep.get(i) == "old":
            tally["left as it was, by Claude"] += 1
        elif any(now[i].get(t) == both[t][0] for t in both):
            same.append(bill), tally.update(["same as on the site"])
        elif main:
            placed += [{**bill, "topic_id": t, "end": both[t][0], "centrality": "main", "reason": both[t][2], "basis": FULL} for t in main]
            off += [{**bill, "topic_id": t, "reason": "judged on a cut summary; two raters on the full one agree on another issue or end"} for t in now[i] if t not in main and keep.get(i) != "both"]
            tally["changed" if now[i] else "was routine, now on an issue" if i in routine else "was open, now on an issue"] += 1
        elif not now[i] and not said[0][i] and not said[1][i] and i in routine:
            same.append(bill), tally.update(["still routine"])
        else:
            left.append({**bill, "on_the_site": " ".join(f"{t}:{e}" for t, e in now[i].items()) or ("routine" if i in routine else "open"),
                         **{f"rater_{n + 1}": " ".join(f"{t}:{x[0]}" for t, x in said[n][i].items()) or kinds[n].get(i, "") for n in (0, 1)}})
            tally["raters do not agree: left as it was"] += 1
    T.write(C / "placements.csv", P.COLS, placed)
    T.write(C / "off.csv", ["session", "bill_number", "topic_id", "reason"], off)
    T.write(C / "not_routine.csv", ["session", "bill_number"], [{"session": "20241", "bill_number": b} for b in sorted({r["bill_number"] for r in placed} & routine)])
    T.write(C / "unsettled.csv", ["session", "bill_number", "on_the_site", "rater_1", "rater_2"], left)
    T.write(C / "handcheck.csv", [*P.COLS, "your_judgment (right / wrong)"], random.Random(T.SEED).sample(placed, min(30, len(placed))))
    (C / "summary.json").write_text(json.dumps({"judged again": sum(tally.values()), **dict(sorted(tally.items()))}, indent=1) + "\n")
    print((C / "summary.json").read_text())


if __name__ == "__main__":
    {"prep": prep, "final": final}[sys.argv[1]]()
