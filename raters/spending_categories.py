"""What campaign payments were for: one shared list of categories (data/money/spending/categories.csv; plan.md, step 6).

  python3 -I raters/spending_categories.py <government> <step>; the folder is spending/ in the government's money folder

  purposes  rebuild data/money/spending/purposes.csv from the payment table (one row per purpose as typed, case
            and outer spaces ignored), and sort/items.csv, the rater input: those no other government's list has sorted. This is the code run inline on 2026-12-21, saved here.
  more      write data/money/spending/more/items.csv: the MORE purposes with the most dollars among those with no category yet
            (money from 2012 to 2023, loaded 2026-12-23), and known.csv, 150 sorted ones as a blind test. Then raters.py.
  apply     write data/money/spending/assignments.csv: the category of every purpose and who decided it, from the
            two raters (data/money/spending/sort/) and the user's answers (sort/decide/answers.json).

build_money.py reads assignments.csv by purpose key, so new purposes in a later refresh show as "not yet sorted".
"""
import collections, csv, json, random, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(W / "build")]
import government as G, names as L  # noqa: E402

D = G.data("money") / "spending"
LOANS = set(G.CONFIG.get("loan_repayments", []))  # purposes a person read and found to be a committee paying back its own loan


def key(purpose):
    return "" if purpose == "(no purpose given)" else purpose.strip().lower()


def read(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(p, cols, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader(), w.writerows(rows)


def purposes():
    con = sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
    rows = con.execute("SELECT lower(trim(purpose_raw)) k, ROUND(SUM(amount), 2) s, COUNT(*) n FROM payment GROUP BY k ORDER BY s DESC, k").fetchall()
    spell = collections.defaultdict(collections.Counter)
    for p, in con.execute("SELECT trim(purpose_raw) FROM payment"):
        spell[p.lower()][p] += 1
    total, cum, out = sum(r[1] for r in rows), 0, []
    for i, (k, s, n) in enumerate(rows, 1):
        cum += s
        out.append({"purpose_id": f"p{i:05d}", "purpose": spell[k].most_common(1)[0][0] if k else "(no purpose given)",
                    "dollars": s, "payments": n, "top95": int(cum - s < 0.95 * total)})
    if not out:
        return print("no payments loaded: nothing to sort")
    write(D / "purposes.csv", list(out[0]), out)
    known = elsewhere()
    left = [r for r in out if key(r["purpose"]) not in known]
    write(D / "sort/items.csv", list(out[0]), left)
    print(len(out), "purposes;", len(left), "for the raters (sort/items.csv): the rest is sorted already where another government's campaigns wrote the same words")


def elsewhere():
    """{purpose as typed: its row} sorted for another government. The same words mean the same; a loan repaid is that committee's own, so it is not carried over."""
    out = {}
    for g in G.HELD:
        f = G.data("money", g) / "spending/assignments.csv"
        for r in read(f) if g != G.ID and f.exists() else []:
            if r["category"] != "loans" and not r["decided_by"].startswith("nobody"):
                out.setdefault(r["key"], r | {"basis": str(f.relative_to(W))})
    return out


MORE = 6000  # with those already sorted, about 98 of every 100 dollars; the rest stay "Not yet sorted"


def more():
    sorted_, con = {L.purpose_key(r["purpose"]) for r in read(D / "assignments.csv")}, sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
    sums, spell = collections.defaultdict(lambda: [0.0, 0]), collections.defaultdict(collections.Counter)
    for p, x in con.execute("SELECT trim(purpose_raw), amount FROM payment"):
        k = L.purpose_key(p)
        if k and k not in sorted_:
            sums[k][0] += x
            sums[k][1] += 1
            spell[k][p] += 1
    top = sorted(sums, key=lambda k: (-sums[k][0], k))[:MORE]
    write(D / "more/items.csv", ["purpose_id", "purpose", "dollars", "payments"],
          [{"purpose_id": f"q{i:05d}", "purpose": spell[k].most_common(1)[0][0], "dollars": round(sums[k][0], 2), "payments": sums[k][1]} for i, k in enumerate(top, 1)])
    size = {r["purpose_id"]: r for r in read(D / "purposes.csv")}
    known = random.Random(20261223).sample([r for r in read(D / "assignments.csv") if r["decided_by"] in ("the user", "two raters agreeing") and r["category"] != "loans"], 150)
    write(D / "more/known.csv", ["purpose_id", "purpose", "dollars", "payments", "category"], [{**size[r["purpose_id"]], "category": r["category"]} for r in known])
    print(len(top), "purposes to sort, of", len(sums), "with no category:", round(sum(sums[k][0] for k in top)), "of", round(sum(x for x, _ in sums.values())), "dollars")


def apply():
    cats = {r["category_id"] for r in read(W / "data/money/spending/categories.csv")}
    answers, asked = {}, set()
    if (D / "sort/decide/answers.json").exists():  # the user's page on the first sorting
        answers = json.load(open(D / "sort/decide/answers.json"))
        asked = {i["id"] for i in json.load(open(D / "sort/decide/queues/1-splits.json"))["items"]}
    agreed = {r["purpose_id"]: r["category"] for r in read(D / "sort/agreed.csv")}
    split = {r["purpose_id"] for r in read(D / "sort/disagreements.csv")}
    assert "loans" in cats
    rest = answers.get("rule_rest", {}).get("value")
    out, known = [], elsewhere()
    for r in read(D / "purposes.csv"):
        pid = r["purpose_id"]
        if pid in LOANS:
            cat, who, basis = "loans", "the user", "new category Loan repayments (decision page, 2026-12-21); the four purposes picked by Claude"
        elif pid in agreed:
            cat, who, basis = agreed[pid], "two raters agreeing", str((D / "sort/agreed.csv").relative_to(W))
        elif pid in answers:
            assert pid in asked and answers[pid]["value"] in cats, pid
            cat, who, basis = answers[pid]["value"], "the user", "the raters split; decision page, 2026-12-21"
        elif pid not in split and key(r["purpose"]) in known:
            cat, who, basis = (known[key(r["purpose"])][c] for c in ("category", "decided_by", "basis"))
        elif not asked:
            assert pid in split, pid
            cat, who, basis = "unclear", "nobody yet: the raters split", str((D / "sort/disagreements.csv").relative_to(W))
        else:
            assert pid in split and rest in (None, "unclear"), pid
            cat, who, basis = "unclear", "the user" if rest else "Claude, the default stated on the decision page (the user left that question unanswered)", "raters disagreed"
        out.append({"key": key(r["purpose"]), "purpose_id": pid, "purpose": r["purpose"], "category": cat, "decided_by": who, "basis": basis})
    text = {r["purpose_id"]: r["purpose"] for r in read(D / "more/items.csv")} if (D / "more/items.csv").exists() else {}
    ruled = {r["purpose_id"]: r for r in read(D / "more/decided.csv")} if (D / "more/decided.csv").exists() else {}
    for name in ("agreed", "disagreements"):  # the purposes `more` picked: a split between the two raters is "unclear" until the user rules
        for r in read(D / f"more/{name}.csv") if (D / f"more/{name}.csv").exists() else []:
            same = name == "agreed"
            out.append({"key": key(text[r["purpose_id"]]), "purpose_id": r["purpose_id"], "purpose": text[r["purpose_id"]], "category": r["category"] if same else ruled.get(r["purpose_id"], {"value": "unclear"})["value"],
                        "decided_by": "two raters agreeing" if same else ruled[r["purpose_id"]]["decided_by"] if r["purpose_id"] in ruled else "the user took the agent's suggestion to keep the small splits unclear" if asked else "nobody yet: the raters split", "basis": str((D / f"more/{name}.csv").relative_to(W))})
    assert len({r["key"] for r in out}) == len(out) and {r["category"] for r in out} <= cats
    write(D / "assignments.csv", list(out[0]), out)
    print(collections.Counter(r["decided_by"] for r in out))


if __name__ == "__main__":
    G.run_step({"purposes": purposes, "more": more, "apply": apply})
