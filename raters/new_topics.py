"""The bills on no topic, and what voters were asked: which fit a topic we have, and which topics are missing.

  amend-prep   constitutional amendments (resolutions) and ballot questions, to be placed on the topics we have -> data/axes/amendments/work/
  amend-final  placements.csv, ballot.csv (question -> topic, end), disagreements.csv, summary.json
  prep         every bill on no topic, in title order so like bills sit together, for two readers who propose missing topics -> data/axes/new_topics/work/
  final        proposals.csv: every proposal of either reader, with the bills behind it
  broad-prep   every bill and resolution still on no topic, by the committee it was first sent to, for two readers who find broader topics -> data/axes/broad_topics/work/
  broad-final  broad_topics/proposals.csv and answers.csv (what each reader said of each bill)
  place-prep   every unplaced bill against the topics and all drafts, for two raters -> data/axes/broad_placements/work/
  place-final  broad_placements/placements.csv, verdicts.csv (one line a bill) and summary.json: how much the drafts would take in
  coverage     both rounds together: broad_topics/placements.csv and coverage.json
  place-prep-2, place-final-2  the same for the bills round one left open, with two fresh raters -> data/axes/broad_placements_2/
Between them: python3 -I raters/run_claude.py data/axes/<amendments|new_topics>/spec.json 6 haiku

A proposal is not a topic. Its wording goes to the user first (AGENTS.md)."""
import collections, csv, json, random, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "raters"), str(W / "governments/us-va/normalize")]
import place_bills as P  # noqa: E402
from build_partB import clean, norm, read_csv  # noqa: E402

A, N, B = W / "data/axes/amendments", W / "data/axes/new_topics", W / "data/axes/broad_topics"
C, C2 = W / "data/axes/broad_placements", W / "data/axes/broad_placements_2"  # the second round holds the bills the first left open
KNOWN, SIZE, TEXT = 25, 135, 360


def resolutions(session):
    """{number: (title, summary as introduced)} of the joint resolutions that would amend the constitution."""
    first = {}
    for r in read_csv(P.LIS / session / "Summaries.csv"):
        first.setdefault(norm(r["SUM_BILNO"] or ""), clean(r["SUMMARY_TEXT"] or ""))
    return {n: (t, first.get(n, "")) for r in read_csv(P.LIS / session / "Bills.csv") for n, t in [(norm(r["Bill_id"]), clean(r["Bill_description"]))]
            if re.fullmatch(r"[HS]J\d+", n) and re.match("constitutional amendment", t, re.I)}


def topic_files(work):
    work.mkdir(parents=True, exist_ok=True)
    topics = [t for t in json.loads((W / "data/registry/topics.json").read_text())["topics"] if t["status"] != "merged"]
    lines = [f"{t['id']} | {t['question']} | A: {t['end_a']} | B: {t['end_b']}" for t in topics]
    for i, part in enumerate((lines[:len(lines) // 2], lines[len(lines) // 2:]), 1):
        (work / f"topics_{i}.txt").write_text("\n".join(part) + "\n")
    return {"{topics_1}": work / "topics_1.txt", "{topics_2}": work / "topics_2.txt"}


def batches(out, items, size, name, ext="csv", more=()):
    files, text = topic_files(out / "work"), (out / "method/rater_prompt.md").read_text().split("\n---\n", 1)[1]
    n = -(-len(items) // size)
    for b in range(n):
        tag = f"{b + 1:03d}"
        path = out / f"work/batch_{tag}.jsonl"
        path.write_text("".join(json.dumps({k: r[k] for k in ("item", "title", "summary")}, ensure_ascii=False) + "\n" for r in items[b * size:(b + 1) * size]))
        for rater in (1, 2):
            t = text
            for k, v in {**files, "{batch_file}": path, "{out_file}": out / f"rater_{rater}/batch_{tag}.{ext}", **dict(more)}.items():
                t = t.replace(k, str(v))
            (out / f"work/prompt_r{rater}_b{tag}.md").write_text(t)
    (out / "spec.json").write_text(json.dumps({"name": name, "prompt": str((out / "method/rater_prompt.md").relative_to(W)), "raters": 2, "batches": n, "batch_size": size, "tools": "Read,Write",
                                               "ext": ext, "model": "haiku", "seed": P.SEED, "out": str(out.relative_to(W))}, indent=1) + "\n")
    print(len(items), "items,", n, "batches")


def amend_prep():
    same, first = collections.defaultdict(list), {}
    for s in P.SESSIONS:
        for n, (t, summary) in resolutions(s).items():
            k = (t.lower(), summary.lower())
            same[k].append(f"{s}-{n}")
            first.setdefault(k, (t, summary))
    items = [{"title": t, "summary": x, "bills": same[k], "known": ""} for k, (t, x) in first.items()]
    with open(W / "data/ballot/us-va/questions.csv", encoding="utf-8", newline="") as f:
        items += [{"title": r["title"], "summary": f"{r['question_text']} {r['explanation']}", "bills": [r["id"]], "known": ""} for r in csv.DictReader(f)]
    held, b26 = P.placed_2026(), P.bills("20261")
    items += [{"title": b26[n][0], "summary": b26[n][1], "bills": [f"20261-{n}"], "known": n}
              for n in random.Random(P.SEED + 1).sample(sorted(n for n, t in held.items() if len(t) == 1 and n in b26 and b26[n][1]), KNOWN)]
    random.Random(P.SEED).shuffle(items)
    for i, r in enumerate(items, 1):
        r["item"] = f"a{i:03d}"
    batches(A, items, 31, "constitutional amendments and ballot questions on the topics")
    (A / "work/key.json").write_text(json.dumps({r["item"]: {k: r[k] for k in ("bills", "known", "title")} for r in items}))


def amend_final():
    P.OUT = A
    key, topics, held = json.loads((A / "work/key.json").read_text()), {t["id"] for t in json.loads((W / "data/registry/topics.json").read_text())["topics"] if t["status"] != "merged"}, P.placed_2026()
    said, bad = ({}, {}), collections.Counter()
    for b in range(1, json.loads((A / "spec.json").read_text())["batches"] + 1):
        for r in (1, 2):
            got, wrong = P.check(r, f"{b:03d}", topics)
            said[r - 1].update(got)
            bad.update(wrong)
    rows, ballot, split, test, none = [], [], [], collections.Counter(), []
    for item, k in key.items():
        a, b = said[0].get(item, {}), said[1].get(item, {})
        agreed = P.both(a, b)
        if k["known"]:
            (topic, end, _), = held[k["known"]]
            test["bills"] += 1
            test["right topic and end"] += agreed.get(topic, ("",))[0] == end
            continue
        for bill in k["bills"]:
            for t, (e, c, why) in agreed.items():
                if bill.startswith("us-va-ballot"):
                    ballot.append({"question_id": bill, "topic_id": t, "end": e, "centrality": c, "reason": why, "basis": "agreed by two raters, not checked by a person"})
                else:
                    s, n = bill.split("-")
                    rows.append(dict(session=s, bill_number=n, topic_id=t, end=e, centrality=c, reason=why, basis="agreed by two raters, not checked by a person"))
        split += [{"bills": " ".join(k["bills"]), "title": k["title"], "topic_id": t, "rater_1": a.get(t, ("not placed",))[0], "rater_2": b.get(t, ("not placed",))[0], "reason_1": a.get(t, ("",) * 3)[2],
                   "reason_2": b.get(t, ("",) * 3)[2], "your_ruling": ""} for t in sorted({*a, *b} - {*agreed})]
        if not a and not b:
            none.append(k["title"])
    P.write(A / "placements.csv", P.COLS, sorted(rows, key=lambda r: (r["session"], r["bill_number"], r["topic_id"])))
    P.write(A / "ballot.csv", ["question_id", "topic_id", "end", "centrality", "reason", "basis"], sorted(ballot, key=lambda r: (r["question_id"], r["topic_id"])))
    P.write(A / "disagreements.csv", ["bills", "title", "topic_id", "rater_1", "rater_2", "reason_1", "reason_2", "your_ruling"], split)
    s = {"items": len(key), "resolutions placed": len({(r["session"], r["bill_number"]) for r in rows}), "ballot questions placed": len({r["question_id"] for r in ballot}), "disagreements": len(split),
         "lines set aside": dict(bad), "blind test": dict(test), "on no topic, both raters": none}
    (A / "summary.json").write_text(json.dumps(s, indent=1) + "\n")
    print(json.dumps(s, indent=1))


def prep():
    con = sqlite3.connect(f"file:{W / 'app/trackva.db'}?mode=ro", uri=True)
    on, seen = {r[0] for r in con.execute("SELECT DISTINCT bill_id FROM assignment")}, {}
    for s in P.SESSIONS:
        for n, (t, x) in P.bills(s).items():
            if x and f"va-{s}-{n}" not in on and f"va-{int(s) - 10000}-{n}" not in on:
                seen.setdefault((t.lower(), x.lower()), {"title": t, "summary": x[:TEXT], "bills": []})["bills"].append(f"{s}-{n}")
    items = [dict(v, item=f"n{i:04d}") for i, (_, v) in enumerate(sorted(seen.items()), 1)]
    batches(N, items, SIZE, "topics missing from the registry")
    (N / "work/key.json").write_text(json.dumps({r["item"]: {"bills": r["bills"], "title": r["title"]} for r in items}))


def final():
    key, out, bad = json.loads((N / "work/key.json").read_text()), [], 0
    for r in (1, 2):
        for f in sorted((N / f"rater_{r}").glob("batch_*.csv")):
            for row in csv.DictReader(open(f, encoding="utf-8", newline="")):
                items = [i for i in re.findall(r"n\d{4}", row.get("items") or "") if i in key]
                if len(items) < 2 or not row.get("question"):
                    bad += 1
                    continue
                out.append({"proposal": f"p{len(out) + 1:04d}", "reader": r, "batch": f.stem[6:], **{k: (row.get(k) or "").strip() for k in ("subject", "question", "end_a", "end_b", "toward_a", "toward_b")},
                            "bills": sum(len(key[i]["bills"]) for i in items), "items": " ".join(items)})
    P.write(N / "proposals.csv", list(out[0]), out)
    print(len(out), "proposals,", bad, "set aside; by reader", collections.Counter(r["reader"] for r in out))


DRAFTS = [N / "drafts.csv"]  # proposed and not yet ruled on: a reader sees them, so nothing is proposed twice
FEWEST = 5  # a broad draft fewer bills than this reach is not put to the user
BLOCKED = "Your IT Admin has blocked this request"


def drafts():
    """Every topic proposed and not yet ruled on."""
    return [r for f in (N / "drafts.csv", B / "drafts.csv") for r in csv.DictReader(open(f, encoding="utf-8"))]


ROUTINE = ("appointment", "honor", "study", "procedure", "budget", "charter", "one-person", "wording", "statement")


def unplaced(drafted_too=False):
    """Every bill and resolution on no topic: [{title, summary, bills, area}], one per distinct text, by the committee it was first sent to."""
    con = sqlite3.connect(f"file:{W / 'app/trackva.db'}?mode=ro", uri=True)
    texts = {}
    for s in P.SESSIONS:
        for r in read_csv(P.LIS / s / "Summaries.csv"):
            texts.setdefault((s, norm(r["SUM_BILNO"] or "")), clean(r["SUMMARY_TEXT"] or ""))
    sent, drafted = {}, {b for f in DRAFTS for r in csv.DictReader(open(f, encoding="utf-8")) for b in r["bill_ids"].split()}
    for b, name in con.execute("SELECT b.bill_id, c.name FROM bill_committee b JOIN committee c ON c.id = b.committee_id ORDER BY b.rowid"):
        sent.setdefault(b, name)
    seen = {}
    for i, n, s, t in con.execute("SELECT id, number, session, title_raw FROM bill WHERE id NOT IN (SELECT bill_id FROM assignment) ORDER BY id"):
        if drafted_too or i[3:] not in drafted:
            x = texts.get((s, n)) or texts.get(("20231" if s == "20221" else s, n)) or ""
            seen.setdefault((t.lower(), x.lower()), {"title": clean(t), "summary": x[:300], "bills": [], "area": sent.get(i, "")})["bills"].append(i[3:])
    return sorted(seen.values(), key=lambda r: (r["area"].split()[0] if r["area"] else "~", r["area"], r["title"].lower()))


def broad_prep():
    items = [dict(r, item=f"b{i:04d}") for i, r in enumerate(unplaced(), 1)]
    subjects = sorted({x for t in json.loads((W / "data/registry/topics.json").read_text())["topics"] for x in t["subjects"]})
    batches(B, items, 170, "broader topics for the bills on none", "json", {"{subjects}": ", ".join(subjects)}.items())
    with open(B / "work/topics_2.txt", "a", encoding="utf-8") as f:
        f.writelines(f"{r['draft']} | {r['question']} | A: {r['end_a']} | B: {r['end_b']}\n" for d in DRAFTS for r in csv.DictReader(open(d, encoding="utf-8")))
    (B / "work/key.json").write_text(json.dumps({r["item"]: {k: r[k] for k in ("bills", "title", "area")} for r in items}))


def broad_final():
    key, rows, answers, missing = json.loads((B / "work/key.json").read_text()), [], [], 0
    for n in range(1, json.loads((B / "spec.json").read_text())["batches"] + 1):
        want = {json.loads(x)["item"] for x in open(B / f"work/batch_{n:03d}.jsonl", encoding="utf-8")}
        for r in (1, 2):
            path = B / f"rater_{r}/batch_{n:03d}.json"
            if not path.exists():  # a batch the administrator blocked: the other reader's answers stand alone
                print("no answers from reader", r, "for batch", n)
                continue
            d = json.loads(path.read_text())
            said = {i: str(a) for i, a in d["bills"].items() if i in want}
            missing += len(want - set(said))
            for q in d["questions"]:
                items = [i for i, a in said.items() if a == q["key"]]
                rows.append({"proposal": f"{n:03d}-{r}-{q['key']}", "area": collections.Counter(key[i]["area"] for i in items).most_common(1)[0][0] if items else "", **{k: str(q.get(k, "")).strip() for k in ("subject", "question", "end_a", "end_b")},
                             "bills": sum(len(key[i]["bills"]) for i in items), "items": " ".join(items)})
            answers += [{"item": i, "reader": r, "answer": f"{n:03d}-{r}-{a}" if re.fullmatch(r"N\d+", a) else a} for i, a in sorted(said.items())]
    P.write(B / "proposals.csv", list(rows[0]), rows)
    P.write(B / "answers.csv", ["item", "reader", "answer"], answers)
    print(len(rows), "proposals; not answered:", missing, collections.Counter("new" if "-N" in a["answer"] else a["answer"] if a["answer"] in (*ROUTINE, "none") else "existing topic" for a in answers))


def place_prep():
    """Every unplaced bill but those of a batch the administrator blocked, for two raters who see the drafts among the topics."""
    done, held = json.loads((B / "work/key.json").read_text()), set()
    for log in sorted((B / "work").glob("log_*.txt")):
        if BLOCKED in log.read_text():
            held |= {b for x in open(B / f"work/batch_{log.stem[-3:]}.jsonl", encoding="utf-8") for b in done[json.loads(x)["item"]]["bills"]}
    pool = unplaced(True)
    items = [dict(r, item=f"p{i:04d}") for i, r in enumerate((r for r in pool if not held & set(r["bills"])), 1)]
    batches(C, items, 170, "every unplaced bill against the topics and the drafts")
    with open(C / "work/topics_2.txt", "a", encoding="utf-8") as f:
        f.writelines(f"{r['draft']} | {r['question']} | A: {r['end_a']} | B: {r['end_b']}\n" for r in drafts())
    (C / "work/key.json").write_text(json.dumps({r["item"]: {k: r[k] for k in ("bills", "title", "area")} for r in items}))
    P.write(C / "held_out.csv", ["bill"], [{"bill": b} for b in sorted(held)])
    print(sum(len(r["bills"]) for r in items), "bills;", len(held), "held out")


def place_prep_2():
    key = json.loads((C / "work/key.json").read_text())
    text = {r["item"]: r["summary"] for f in sorted((C / "work").glob("batch_*.jsonl")) for r in map(json.loads, open(f, encoding="utf-8"))}
    items = [{"item": r["item"], "summary": text[r["item"]], **key[r["item"]]} for r in read_csv(C / "verdicts.csv") if r["verdict"] != "placed" and not r["verdict"].startswith("routine: ")]
    batches(C2, items, 125, "second round: the bills the first left open")
    with open(C2 / "work/topics_2.txt", "a", encoding="utf-8") as f:
        f.writelines(f"{r['draft']} | {r['question']} | A: {r['end_a']} | B: {r['end_b']}\n" for r in drafts())
    (C2 / "work/key.json").write_text(json.dumps({r["item"]: key[r["item"]] for r in items}))


def place_final(C=C):
    P.OUT, key = C, json.loads((C / "work/key.json").read_text())
    live = {t["id"] for t in json.loads((W / "data/registry/topics.json").read_text())["topics"] if t["status"] != "merged"} | {r["draft"] for r in drafts()}
    said, bad, why = ({}, {}), collections.Counter(), ({}, {})
    for n in range(1, json.loads((C / "spec.json").read_text())["batches"] + 1):
        for r in (1, 2):
            if not (C / f"rater_{r}/batch_{n:03d}.csv").exists():
                print("no answers from rater", r, "for batch", n)
                continue
            got, wrong = P.check(r, f"{n:03d}", live)
            said[r - 1].update(got)
            bad.update(wrong)
            why[r - 1].update({x["item"]: (x.get("reason") or "").strip() for x in read_csv(C / f"rater_{r}/batch_{n:03d}.csv") if not (x.get("topic_id") or "").strip()})
    rows, state = [], []
    for i, k in key.items():
        a, b = said[0].get(i), said[1].get(i)
        if a is None or b is None:
            verdict = "not answered by both"
        elif agreed := P.both(a, b):
            verdict = "placed"
            rows += [{"item": i, "bills": " ".join(k["bills"]), "topic_id": t, "end": e, "centrality": c, "reason": why_} for t, (e, c, why_) in agreed.items()]
        elif a and b:
            verdict = "same topic, other end" if set(a) & set(b) else "different topics"
        elif a or b:
            verdict = "one rater only"
        else:
            x, y = why[0].get(i, ""), why[1].get(i, "")
            verdict = "routine: " + x if x == y and x in ROUTINE else "routine, kind disputed" if x in ROUTINE and y in ROUTINE else "none"
        state.append({"item": i, "bills": " ".join(k["bills"]), "count": len(k["bills"]), "title": k["title"], "verdict": verdict, "rater_1": " ".join(a or {}) or why[0].get(i, ""), "rater_2": " ".join(b or {}) or why[1].get(i, "")})
    P.write(C / "placements.csv", list(rows[0]), rows)
    P.write(C / "verdicts.csv", list(state[0]), state)
    total = collections.Counter()
    for r in state:
        total[r["verdict"]] += r["count"]
    (C / "summary.json").write_text(json.dumps({"bills": sum(total.values()), "verdicts": dict(total.most_common()), "bad_lines": dict(bad)}, indent=1) + "\n")
    print((C / "summary.json").read_text())


def coverage():
    """Both rounds as one: broad_topics/placements.csv, and coverage.json, which counts a bill as placed only on a topic we have or one worth asking about."""
    first, second = [read_csv(c / "verdicts.csv") for c in (C, C2)]
    later = {r["item"] for r in second}
    state = [r for r in first if r["item"] not in later] + second
    rows = read_csv(C / "placements.csv") + read_csv(C2 / "placements.csv")  # round two holds only bills round one did not place
    size, group = collections.Counter(), {r["draft"]: r.get("group", "narrow") for r in drafts()}
    for r in rows:
        size[r["topic_id"]] += len(r["bills"].split())
    kept = {t for t, n in size.items() if n >= FEWEST or group.get(t, "") != "broad"}
    on = collections.defaultdict(set)
    for r in rows:
        if r["topic_id"] in kept:
            on[r["item"]].add(group.get(r["topic_id"], "have"))
    count = lambda test: sum(int(r["count"]) for r in state if test(r))
    routine = lambda r: r["verdict"].startswith("routine")
    out = {"unplaced_bills": count(lambda r: True) + len(read_csv(C / "held_out.csv")), "held_out": len(read_csv(C / "held_out.csv")), "judged": count(lambda r: True),
           "placed": count(lambda r: on[r["item"]]), "placed_only_on_housekeeping": count(lambda r: on[r["item"]] == {"machinery"}),
           "routine": count(routine), "both_raters_say_a_topic_fits_but_not_which": count(lambda r: not on[r["item"]] and r["verdict"] in ("different topics", "same topic, other end", "placed")),
           "one_rater_only": count(lambda r: r["verdict"] == "one rater only"), "neither": count(lambda r: r["verdict"] == "none")}
    assert out["judged"] == sum(out[k] for k in ("placed", "routine", "both_raters_say_a_topic_fits_but_not_which", "one_rater_only", "neither"))
    (B / "coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    P.write(B / "placements.csv", list(rows[0]), [r for r in rows if r["topic_id"] in kept])
    print(json.dumps(out, indent=1), "dropped for too few bills:", sorted(d for d, g in group.items() if g == "broad" and d not in kept))


if __name__ == "__main__":
    {"place-prep": place_prep, "place-final": place_final, "place-prep-2": place_prep_2, "coverage": coverage, "place-final-2": lambda: place_final(C2), "broad-prep": broad_prep, "broad-final": broad_final, "amend-prep": amend_prep, "amend-final": amend_final, "prep": prep, "final": final}[sys.argv[1]]()
