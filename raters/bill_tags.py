"""Subjects for the bills on no topic, and directions for the topics added since directions were last tagged.

A tag stands when both raters gave it. Bills whose two raters share no subject go to a third, whose answer stands where it repeats one of theirs.

  subjects-prep     bill_subjects/ in the government's axes folder: every bill on no topic, one item per distinct text
  subjects-third    the split bills, for a third rater -> rater_3/
  subjects-final    subjects.csv (bill, subject, basis), open.csv, handcheck.csv, summary.json
  directions-prep   data/axes/directions/<name of this run>/: every live topic no rater has tagged. The issues are shared, so a tag made for one government serves all
  directions-final  tags.csv, not_agreed.csv, handcheck.csv, summary.json
Usage: python3 -I raters/bill_tags.py <government> <step> [name of this run, for directions]
Between them: python3 -I raters/run_claude.py <folder>/spec.json 6 haiku"""
import collections, csv, json, random, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(W / "build")]
import government as G  # noqa: E402

S, D = G.data("axes") / "bill_subjects", W / "data/axes/directions" / (sys.argv[2] if len(sys.argv) > 2 else "broad_topics")
PAGES, SEED = G.PAGE, 20261224
BY_RULE = {"charter": "local-land-use", "budget": "state-government"}  # one kind, one subject: no rater needed
AGREED, THIRD, RULE = "agreed by two raters, not checked by a person", "two of three raters agreed, not checked by a person", "by rule: every {} bill"


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, cols, rows):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def blinder(titles, surnames):
    """A function that takes out of a summary who moved it and how the vote went, which minutes print and a rater must not see."""
    last = r"(?:" + "|".join(map(re.escape, sorted(surnames, key=len, reverse=True))) + r")\b"
    who = r"(?:(?:Acting[- ])?(?:Vice[- ])?(?:" + "|".join(map(re.escape, sorted(titles, key=len, reverse=True))) + r") (?:[A-Z][\w.'’]*[ -])*?" + last + ")"
    steps = [(who, "a member"), (r"(?<=seconded by )" + last + "|" + last + r"(?= moved\b)", "a member"), (r"a member a member", "a member"), (r"^.{0,60}?a member,? (?:relinquished the Chair to a member,? and )?(?:further |also |then |jointly )?moved,?(?: for)?(?: that)?:? ", "Moved: "),
             (r"\b[Oo]n (?:a )?motion (?:of|by) a member,? ?", ""), (r"(?:and )?(?:jointly )?seconded by a member(?: and a member)?,? ?", ""),
             (r",? ?(?:and )?(?:it )?(?:was )?(?:carried|passed|failed) by (?:an? )?(?:unanimous|recorded|roll call|vote)\b[^,.;•]*(?:,?[”\"]? ?(?:and )?a member[^,.;•]*)*,?[”\"]?,? ?", " "),
             (r"(?:with )?a member (?:being|abstaining|voting|recusing)\b[^,.;•]*[,.]?[”\"]?,? ?", "")]
    def blind(text):
        for a, b in steps:
            text = re.sub(a, b, text or "", flags=re.I if "carried" in a else 0)
        return " ".join(text.split()).lstrip(" ,")
    return blind


assert blinder({"Councilor", "Chairman"}, {"Lee", "Ruiz"})("On motion of Councilor Ann Lee, seconded by Chairman Ruiz, and carried by a vote of six, Councilor Lee being absent, the Council approved the lease.") == "the Council approved the lease."
assert blinder({"Chairman", "Councilor"}, {"Lee", "Ruiz"})("Chairman Ruiz relinquished the Chair to Vice-Chairman Lee and moved that the Council ban Lee Street parking.") == "Moved: the Council ban Lee Street parking."


def blind():
    """The blinder for this government: the words for its members, and their names."""
    names = [n for n, in sqlite3.connect(G.DB).execute("SELECT name_raw FROM member")]
    return blinder({*(b["member"] for b in G.NAMES["bodies"]), "Chairman", "Chairwoman", "Chair", "President", "Speaker"}, {re.sub(r",.*$| (?:Jr\.?|Sr\.?|I{2,3}|IV)$", "", n).split()[-1] for n in names})


def registry():
    r = json.loads((W / "data/registry/topics.json").read_text())
    return r["subjects"], [t for t in r["topics"] if t["status"] != "merged"]


def batches(out, items, size, name, fill, raters=(1, 2), prompt=""):
    """Prompts for run_claude.py, in the form it reads. prompt: one of raters/prompts/, copied into the run the first time so it stays with the results."""
    if prompt and not (out / "method/rater_prompt.md").exists():
        (out / "method").mkdir(parents=True, exist_ok=True)
        (out / "method/rater_prompt.md").write_text((W / f"raters/prompts/{prompt}.md").read_text())
    (out / "work").mkdir(parents=True, exist_ok=True)
    text, n = (out / "method/rater_prompt.md").read_text().split("\n---\n", 1)[1], -(-len(items) // size)
    for b in range(n):
        path = out / f"work/batch_{b + 1:03d}{'_third' if raters == (3,) else ''}.jsonl"
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in items[b * size:(b + 1) * size]))
        for r in raters:
            t = text
            for k, v in {**fill, "{batch_file}": path, "{out_file}": out / f"rater_{r}/batch_{b + 1:03d}.csv"}.items():
                t = t.replace(k, str(v))
            (out / f"work/prompt_r{r}_b{b + 1:03d}.md").write_text(t)
    (out / "spec.json").write_text(json.dumps({"name": name, "prompt": str((out / "method/rater_prompt.md").relative_to(W)), "raters": 2, "batches": n, "batch_size": size, "tools": "Read,Write",
                                               "model": "haiku", "seed": SEED, "out": str(out.relative_to(W))}, indent=1) + "\n")
    print(len(items), "items,", n, "batches, raters", raters)


def answers(out, rater, id_, value, allowed, extra=()):
    """{item: {value: row}} of one rater, {} for an item they gave none. An item left out, or answered with something that does not exist, is not in it: it was not judged."""
    got, bad = collections.defaultdict(dict), set()
    for f in sorted((out / f"rater_{rater}").glob("batch_*.csv")):
        asked = {json.loads(x)[id_] for x in open(out / f"work/{f.stem}{'_third' if rater == 3 else ''}.jsonl", encoding="utf-8")}
        rows = read(f)
        bad |= asked - {r[id_] for r in rows}
        for r in rows:
            assert r[id_] in asked, (str(f), r)
            got[r[id_]]
            if r[value] == "none":
                continue
            if r[value] in allowed and all(r[k] in v for k, v in extra):
                got[r[id_]][r[value]] = r
            else:
                bad.add(r[id_])
    print(f"rater {rater}: {len(got)} answered, {len(bad)} left out or answered with what does not exist:", *sorted(bad)[:12])
    return {i: x for i, x in got.items() if i not in bad}


def settle(a, b, c=None):
    """What stands of one bill's subjects: (subjects, basis); None while the raters share nothing and no third has settled it."""
    if a & b or not a | b:
        return a & b, AGREED
    return (c & (a | b), THIRD) if c and c & (a | b) else (set(), THIRD) if c == set() and not (a and b) else None


assert settle({"x", "y"}, {"y"}) == ({"y"}, AGREED) and settle(set(), set()) == (set(), AGREED)
assert settle({"x"}, {"y"}) is None and settle({"x"}, {"y"}, {"y", "z"}) == ({"y"}, THIRD) and settle({"x"}, {"y"}, {"z"}) is None
assert settle({"x"}, set(), set()) == (set(), THIRD) and settle({"x"}, {"y"}, set()) is None  # none stands only where one of the two said none


def subject_fill():
    p = S / "work/subjects.txt"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(f"{s['slug']} | {s['name']}\n" for s in registry()[0]))
    return {"{subjects}": p}


def subjects_prep():
    text = {}
    for f in (PAGES / "pack/v3-bill").glob("*.json"):
        text.update(json.loads(f.read_text(encoding="utf-8")))
    seen, rules, clean = {}, [], blind()
    index = json.loads((PAGES / "v3-bills.json").read_text())  # [key, .., [topics] at 6, .., the kind of routine bill at 12]; the pack leaves the largest bills out
    for key, kind in sorted((b[0], b[12] or "") for b in index if not b[6]):
        if kind in BY_RULE:
            rules.append({"bill": key, "subject_id": BY_RULE[kind], "basis": RULE.format(kind)})
            continue
        b = text[key]
        t = (b["title"], clean(b["summary"])[:300])
        seen.setdefault(t, []).append(key)
    items = [{"item": f"s{i:04d}", "title": t, "summary": x, "bills": " ".join(seen[t, x])} for i, (t, x) in enumerate(sorted(seen), 1)]
    write(S / "items.csv", ["item", "bills", "title"], items)
    write(S / "by_rule.csv", ["bill", "subject_id", "basis"], rules)
    batches(S, [{k: r[k] for k in ("item", "title", "summary")} for r in items], 110, "subjects of the bills on no topic", subject_fill(), prompt="subjects")
    print(sum(len(v) for v in seen.values()), "bills to judge,", len(rules), "by rule")


def rated():
    allowed = {s["slug"] for s in registry()[0]}
    return [answers(S, r, "item", "subject_id", allowed) if (S / f"rater_{r}").exists() else {} for r in (1, 2, 3)]


def first_two(a, b, i):
    return settle(set(a[i]), set(b[i])) if i in a and i in b else None


def subjects_third():
    a, b, _ = rated()
    text = {r["item"]: r for f in (S / "work").glob("batch_???.jsonl") for r in map(json.loads, open(f, encoding="utf-8"))}
    batches(S, [text[i] for i in sorted(text) if first_two(a, b, i) is None], 110, "subjects of the bills on no topic", subject_fill(), (3,), prompt="subjects")


def subjects_final():
    a, b, c = rated()
    out, left, tally = read(S / "by_rule.csv"), [], collections.Counter()
    for r in read(S / "items.csv"):
        i, bills = r["item"], r["bills"].split()
        x, y, z = (set(r[i]) if i in r else None for r in (a, b, c))
        x, y, z = (x, y, z) if x is not None and y is not None else (y if x is None else x, z, None)  # one of the two did not judge it: the third stands in
        got = settle(x, y, z) if x is not None and y is not None else None
        tally["no agreement" if got is None else f"{len(got[0])} subjects"] += len(bills)
        if got is None:
            left.append(dict(r, rater_1=" ".join(a.get(i, {})), rater_2=" ".join(b.get(i, {})), rater_3=" ".join(c.get(i, {}))))
        else:
            out += [{"bill": x, "subject_id": s, "basis": got[1], "title": r["title"], "reason": next(r[i][s]["reason"] for r in (a, b, c) if s in r.get(i, {}))} for x in bills for s in sorted(got[0])]
    write(S / "subjects.csv", ["bill", "subject_id", "basis", "reason"], sorted(out, key=lambda r: (r["bill"], r["subject_id"])))
    write(S / "open.csv", ["item", "bills", "title", "rater_1", "rater_2", "rater_3"], left)
    judged = [r for r in out if "title" in r]
    write(S / "handcheck.csv", ["bill", "title", "subject_id", "basis", "reason", "your_judgment (right / wrong)"], random.Random(SEED).sample(judged, min(40, len(judged))))
    s = {"bills": sum(tally.values()), "by_rule": len(read(S / "by_rule.csv")), "bills_with": dict(sorted(tally.items())), "by_subject": dict(collections.Counter(r["subject_id"] for r in out).most_common())}
    (S / "summary.json").write_text(json.dumps(s, indent=1) + "\n")
    print(json.dumps(s, indent=1))


def directions_prep():
    seen = {r["topic_id"] for f in D.parent.glob("*/rater_*/*.csv") for r in read(f)}
    topics = sorted((t for t in registry()[1] if t["id"] not in seen), key=lambda t: random.Random(t["id"]).random())
    batches(D, [{"topic_id": t["id"], **{k: t[k] for k in ("question", "end_a", "end_b")}} for t in topics], 42, "directions of the topics no rater had tagged", {"{directions}": W / "data/axes/directions/directions.json"}, prompt="directions")


def directions_final():
    dirs = {d["id"]: d for d in json.loads((W / "data/axes/directions/directions.json").read_text())["directions"]}
    topics = {t["id"]: t for t in registry()[1]}
    a, b = (answers(D, r, "topic_id", "direction_id", dirs, [("end_a_side", ("1", "2"))]) for r in (1, 2))
    good, rest = [], []
    for t in sorted({*a} & {*b}):  # one a rater left out gets no tag
        for d in sorted({*a[t], *b[t]}):
            x, y = a[t].get(d, {}), b[t].get(d, {})
            row = {"topic_id": t, "direction_id": d, "direction": dirs[d]["name"], **{k: topics[t][k] for k in ("question", "end_a", "end_b")}, "r1_reason": x.get("reason", ""), "r2_reason": y.get("reason", ""),
                   "r1_side": x.get("end_a_side", ""), "r2_side": y.get("end_a_side", "")}
            if x and y and row["r1_side"] == row["r2_side"]:
                good.append(dict(row, end_a_side=row["r1_side"], end_a_is=dirs[d]["side_" + row["r1_side"]], basis=AGREED))
            else:
                rest.append(row)
    cols = ["topic_id", "direction_id", "end_a_side", "basis", "direction", "end_a_is", "question", "end_a", "end_b", "r1_reason", "r2_reason"]
    write(D / "tags.csv", cols, good)
    write(D / "not_agreed.csv", ["topic_id", "direction_id", "r1_side", "r2_side", "direction", "question", "end_a", "end_b", "r1_reason", "r2_reason"], rest)
    write(D / "handcheck.csv", cols + ["your_judgment (right / wrong side / does not apply)"], random.Random(SEED).sample(good, min(40, len(good))))
    s = {"topics": len({*a} | {*b}), "judged_by_both": len({*a} & {*b}), "agreed": len(good), "not_agreed": len(rest), "opposite_sides": sum(bool(r["r1_side"] and r["r2_side"]) for r in rest), "topics_with_an_agreed_tag": len({r["topic_id"] for r in good}),
         "by_direction": dict(collections.Counter(r["direction_id"] for r in good).most_common())}
    (D / "summary.json").write_text(json.dumps(s, indent=1) + "\n")
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    G.run_step({"subjects-prep": subjects_prep, "subjects-third": subjects_third, "subjects-final": subjects_final, "directions-prep": directions_prep, "directions-final": directions_final})
