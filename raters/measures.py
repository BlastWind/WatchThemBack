"""Executive orders and ballot questions on the issues and subjects, by the rules bills follow (AGENTS.md, "how a bill is filed").

  prep     data/axes/measures/: every executive order, and every ballot question on no issue, for two raters: place/ (issues and ends) and subjects/
  third    third/: the ones on which both named an issue and did not agree, for a third rater
  final    placements.csv, routine.csv, subjects.csv, open.csv, handcheck.csv, summary.json
Between them: python3 -I raters/run_claude.py data/axes/measures/<place|subjects|third>/spec.json 6 haiku
With "local" after it, each does the same in measures/local/ for the local ballot questions (data/ballot/<government>/local.csv).

prep reads the orders' own words, which are not in the repository: python3 -I raters/measures.py prep <folder that holds data/samples/16_office_acts>"""
import collections, csv, json, random, re, runpy, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "raters"), str(W / "build")]
import bill_tags as T  # noqa: E402
import file_bills as F  # noqa: E402
import government as G  # noqa: E402

LOCAL = "local" in sys.argv[2:]
METHOD = G.data("axes") / "measures"
M = METHOD / "local" if LOCAL else METHOD
KINDS = F.KINDS - {"statement"}


def order_id(r):
    """us-va-order-northam-eo-84-2022-01-10: a governor's numbers start again, and an amended order keeps its number, so the day is part of it."""
    return f"{G.ID}-order-{r['governor'].split()[-1].lower()}-{'eo' if r['kind'] == 'executive order' else 'ed'}-{r['number']}-{r['date']}"


def items():
    rows = G.read_held(G.data("offices") / "acts/orders.csv")
    ids = [order_id(r) for r in rows]
    assert len(set(ids)) == len(ids), [i for i, n in collections.Counter(ids).items() if n > 1]
    return rows, ids


def unplaced_questions():
    on = {r["question_id"] for r in G.read_all(G.rulings("ballot"))}
    return [r for r in G.read_held(G.data("ballot") / "questions.csv") if r["id"] not in on]


def opening(text):
    """What an order says it does: its first words after the heading."""
    t = re.sub(r"\s+", " ", text)
    start = re.search(r"By virtue of the authority", t)
    return t[start.start() if start else 0:][:900]


def orders():
    asked = [{"item": r["id"], "title": "Question put to the voters: " + r["title"], "summary": f"{r['question_text']} {r['explanation']}"[:900]} for r in unplaced_questions()]
    rows, ids = items()
    if not rows:
        return asked
    home = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else W
    acts = runpy.run_path(str(home / f"governments/{G.ID}/normalize/office_acts.py"), run_name="acts")
    kept = lambda u: re.sub(r"(web\.archive\.org/web/\d+)/", r"\1id_/", u)
    out = [{"item": i, "title": f"{r['kind'].capitalize()}: {r['title']}", "summary": opening(acts["pdf_text"](kept(r["url"])) or acts["pdf_text"](r["url"]))} for r, i in zip(rows, ids)]
    print("orders whose words were not read:", sum(not r["summary"] for r in out))
    return out + asked


def local():
    return [{"item": r["id"], "title": f"Question put to the voters of {r['place']}: {r['title']}", "summary": r["question_text"][:900]} for r in G.read_held(G.data("ballot") / "local.csv")]


def prep():
    out = local() if LOCAL else orders()
    if LOCAL:
        for run in ("place", "subjects", "third"):  # the same words to the raters
            if not (METHOD / run / "method/rater_prompt.md").exists():
                continue  # the shared prompt serves
            (M / run / "method").mkdir(parents=True, exist_ok=True)
            (M / run / "method/rater_prompt.md").write_text((METHOD / run / "method/rater_prompt.md").read_text())
    random.Random(T.SEED).shuffle(out)
    T.batches(M / "place", out, 43, "executive orders and ballot questions on the issues", F.topic_files(M / "place/work"), prompt="place")
    subjects = M / "subjects/work/subjects.txt"
    subjects.parent.mkdir(parents=True, exist_ok=True)
    subjects.write_text("".join(f"{s['slug']} | {s['name']}\n" for s in T.registry()[0]))
    T.batches(M / "subjects", out, 86, "subjects of executive orders and ballot questions", {"{subjects}": subjects}, prompt="subjects")


def rated():
    """What each of the two raters said: ({item: {topic: (end, centrality, reason)}}, {item: the kind of routine}) for each."""
    live, said = {t["id"] for t in T.registry()[1]}, []
    for r in (1, 2):
        got, kind = {}, {}
        for b in range(1, json.loads((M / "place/spec.json").read_text())["batches"] + 1):
            x, bad = F.check(M / "place", r, f"{b:03d}", live)
            got.update(x)
            print(f"rater {r} batch {b}:", dict(bad))
            kind.update({a["item"]: a["reason"].strip().lower() for a in T.read(M / f"place/rater_{r}/batch_{b:03d}.csv") if not (a["topic_id"] or "").strip()})
        said.append((got, kind))
    return said


def text():
    return {r["item"]: r for f in sorted((M / "place/work").glob("batch_*.jsonl")) for r in map(json.loads, open(f, encoding="utf-8"))}


def third():
    (a, _), (b, _) = rated()
    live = {t["id"]: t for t in T.registry()[1]}
    split = [i for i in sorted({*a} & {*b}) if a[i] and b[i] and not F.both(a[i], b[i])]
    items = [{**text()[i], "choices": [f"{t} | {live[t]['question']} | A: {live[t]['end_a']} | B: {live[t]['end_b']}" for t in sorted({*a[i], *b[i]})]} for i in split]
    T.batches(M / "third", items, 60, "a third rater on the orders two split on", {}, (1,), prompt="third")


def final():
    (a, ka), (b, kb) = rated()
    words, placed, routine, left, tally = text(), [], [], [], collections.Counter()
    c = {r["item"]: r for f in sorted((M / "third/rater_1").glob("batch_*.csv")) for r in T.read(f)}
    for i in sorted(words):
        x, y = a.get(i), b.get(i)
        got = {} if x is None or y is None else F.both(x, y)
        third = c.get(i)
        if not got and third and any(third["topic_id"] in s and s[third["topic_id"]][0] == third["end"] for s in (x, y)):
            got, basis = {third["topic_id"]: (third["end"], "main", third["reason"])}, T.THIRD
        else:
            basis = T.AGREED
        placed += [{"id": i, "topic_id": t, "end": e, "centrality": m, "reason": why, "basis": basis, "title": words[i]["title"]} for t, (e, m, why) in got.items()]
        same = ka.get(i) if ka.get(i) in KINDS and ka.get(i) == kb.get(i) else None
        if got:
            tally["on an issue"] += 1
        elif same:
            routine.append({"id": i, "kind": same, "basis": T.AGREED, "title": words[i]["title"]})
            tally["routine: " + same] += 1
        else:
            left.append({"id": i, "title": words[i]["title"], "rater_1": " ".join(x or []) or ka.get(i, ""), "rater_2": " ".join(y or []) or kb.get(i, ""), "rater_3": (third or {}).get("topic_id", "")})
            tally["not on an issue yet"] += 1
    allowed = {s["slug"] for s in T.registry()[0]}
    s1, s2 = (T.answers(M / "subjects", r, "item", "subject_id", allowed) for r in (1, 2))
    on, subjects = {r["id"] for r in placed}, []
    for i in sorted(set(words) - on):
        got = set(s1.get(i, {})) & set(s2.get(i, {}))
        subjects += [{"id": i, "subject_id": s, "basis": T.AGREED} for s in sorted(got)]
        tally["with a subject" if got else "with no subject"] += 1
    T.write(M / "placements.csv", ["id", "topic_id", "end", "centrality", "reason", "basis"], placed)
    T.write(M / "routine.csv", ["id", "kind", "basis"], routine)
    T.write(M / "subjects.csv", ["id", "subject_id", "basis"], subjects)
    T.write(M / "open.csv", ["id", "title", "rater_1", "rater_2", "rater_3"], left)
    T.write(M / "handcheck.csv", ["id", "title", "topic_id", "end", "reason", "basis", "your_judgment (right / wrong)"], random.Random(T.SEED).sample(placed, min(40, len(placed))))
    (M / "summary.json").write_text(json.dumps({"judged": len(words), **dict(sorted(tally.items()))}, indent=1) + "\n")
    print((M / "summary.json").read_text())


if __name__ == "__main__":
    {"prep": prep, "third": third, "final": final}[sys.argv[1]]()
