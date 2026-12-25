"""Which local ballot question each campaign group worked on: the groups of data/ballot/<government>/committees.csv against the questions of local.csv.

  prep    data/ballot/<government>/local_match/: every group that filed since our first local question, for two raters
  final   matches.csv (code, question_id, basis), open.csv, handcheck.csv, summary.json
Between them: python3 -I raters/run_claude.py data/ballot/<government>/local_match/spec.json 2 haiku

A match stands when both raters gave it. decided.csv (code, question_id, reason, basis), where there is one, replaces the raters' answer for a group."""
import csv, json, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "raters"), str(W / "build")]
import bill_tags as T  # noqa: E402
import government as G  # noqa: E402

B = G.data("ballot")
M = B / "local_match"
PROMPT = """# Which ballot question did each campaign group work on?

Run by raters/local_groups.py. Two raters, neither sees the other.

---
You match campaign groups to the local ballot questions they worked on. Use only the two files named here; no web, no memory of the events.

1. Read the groups: {batch_file} (one JSON object a line: code, name, what the group worked on as found earlier, a quote, the first and last month it filed).
2. Read the questions: {questions_file} (id | election date | place | title | text).

A group matches a question when the place is the same, the subject is the same, and the group was filing in the months before the vote or just after it.
A group that worked on several questions gets one row for each. When the place or the subject differs, or two questions fit and nothing tells which, do not guess: answer `none`.

Write {out_file} as CSV with the header `code,question_id,reason`. Every group appears at least once. question_id is copied exactly from the questions file, or `none`. reason: under 15 words, in double quotes.
"""


def groups():
    first = min(q["date"] for q in T.read(B / "local.csv"))[:7]
    ruled = {r["code"]: r["corrects"].split("=", 1)[1] for r in T.read(B / "decided.csv") if r["corrects"].startswith("local_question=")}
    return [{"code": r["code"], "name": r["name"], "worked_on": ruled.get(r["code"], r["local_question"]), "quote": r["quote"], "filed": [r["first_month"], r["last_month"]]}
            for r in T.read(B / "committees.csv") if r["local_question"] and r["last_month"] >= first[:4] + "-08"]


def prep():
    (M / "method").mkdir(parents=True, exist_ok=True)
    (M / "work").mkdir(exist_ok=True)
    (M / "method/rater_prompt.md").write_text(PROMPT)
    qs = M / "work/questions.txt"
    qs.write_text("".join(f"{q['id']} | {q['date']} | {q['place']} | {q['title']} | {q['question_text']}\n" for q in T.read(B / "local.csv")))
    T.batches(M, groups(), 50, "campaign groups to local ballot questions", {"{questions_file}": qs})


def final():
    asked, known = {g["code"]: g for g in groups()}, {q["id"]: q for q in T.read(B / "local.csv")}
    said = []
    for r in (1, 2):
        got = {}
        for f in sorted((M / f"rater_{r}").glob("batch_*.csv")):
            for x in T.read(f):
                assert x["code"] in asked and (x["question_id"] == "none" or x["question_id"] in known), x
                got.setdefault(x["code"], set()).add(x["question_id"])
        print("rater", r, "left out:", sorted(set(asked) - set(got)))
        said.append(got)
    decided = {}
    for x in T.read(M / "decided.csv") if (M / "decided.csv").exists() else []:
        assert x["code"] in asked and (x["question_id"] in known or x["question_id"] == "none"), x
        decided.setdefault(x["code"], []).append((x["question_id"], x["basis"]))
    rows, left = [], []
    for c, g in asked.items():
        a, b = (s.get(c, set()) for s in said)
        both = decided.get(c) or ([(q, T.AGREED) for q in sorted(a)] if a == b and a else [])
        rows += [{"code": c, "question_id": q, "basis": basis} for q, basis in both if q != "none"]
        if not both:
            left.append({"code": c, "name": g["name"], "worked_on": g["worked_on"], "rater_1": ";".join(sorted(a)), "rater_2": ";".join(sorted(b))})
    T.write(M / "matches.csv", ["code", "question_id", "basis"], rows)
    T.write(M / "open.csv", ["code", "name", "worked_on", "rater_1", "rater_2"], left)
    T.write(M / "handcheck.csv", ["code", "name", "question_id", "place", "title", "right? (yes or no)"],
            [{**r, "name": asked[r["code"]]["name"], "place": known[r["question_id"]]["place"], "title": known[r["question_id"]]["title"]} for r in rows])
    out = {"groups asked": len(asked), "matched": len({r["code"] for r in rows}), "matches": len(rows), "questions with a group": len({r["question_id"] for r in rows}), "split": len(left)}
    (M / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out))


if __name__ == "__main__":
    {"prep": prep, "final": final}[sys.argv[1]]()
