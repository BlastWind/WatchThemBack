"""Rulings Claude made because the user asked it to decide (2026-12-23), put where the build reads them.

data/decisions/2026-12-23-us-va/decided_by_claude.csv: id (as on the decision page), value, reason, note
(for a topic: secondary; for a ballot committee: a field to correct, as name=value). From it:
  topic_*   data/axes/decided/placements.csv and ballot.csv, and off.csv (bills taken off a topic)
  ballot_*  data/ballot/us-va/decided.csv
  spend_*   data/money/spending/more/decided.csv
person_* rulings go in the ledger instead. An answer the user gives on the page wins: such a row is skipped.

Usage: python3 -I governments/us-va/normalize/apply_decided.py
"""
import csv, json
from pathlib import Path

W = Path(__file__).resolve().parents[3]
D = W / "data/decisions/2026-12-23-us-va"
WHO = "Claude, asked by the user to decide"


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(p, cols, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    answers = json.loads((D / "answers.json").read_text())
    mine = [r for r in read(D / "decided_by_claude.csv") if r["id"] not in answers or answers[r["id"]]["note"].startswith(WHO)]
    splits = {f"topic_{i}": r for i, r in enumerate(read(W / "data/axes/all_sessions/disagreements.csv"), 1)}
    splits |= {f"topic_am_{i}": r for i, r in enumerate(read(W / "data/axes/amendments/disagreements.csv"), 1)}
    bills, asked = [], []
    off = [{"session": b.split("-")[0], "bill_number": b.split("-")[1], "topic_id": splits[r["id"]]["topic_id"], "reason": r["reason"]}
           for r in mine if r["id"].startswith("topic_") and r["value"] == "off" for b in splits[r["id"]]["bills"].split() if not b.startswith("us-va-ballot")]
    for r in mine:
        if r["id"].startswith("topic_") and r["value"] != "off":
            row = {"topic_id": splits[r["id"]]["topic_id"], "end": r["value"], "centrality": r["note"] or "main", "reason": r["reason"], "basis": WHO + " after two raters disagreed"}
            for b in splits[r["id"]]["bills"].split():
                if b.startswith("us-va-ballot"):
                    asked.append({"question_id": b, **row})
                else:
                    bills.append({"session": b.split("-")[0], "bill_number": b.split("-")[1], **row})
    cols = ["topic_id", "end", "centrality", "reason", "basis"]
    write(W / "data/axes/decided/placements.csv", ["session", "bill_number", *cols], bills)
    write(W / "data/axes/decided/off.csv", ["session", "bill_number", "topic_id", "reason"], off)
    write(W / "data/axes/decided/ballot.csv", ["question_id", *cols], asked)
    for kind, name, out in (("ballot_", "code", "data/ballot/us-va/decided.csv"), ("spend_", "purpose_id", "data/money/spending/more/decided.csv")):
        write(W / out, [name, "value", "reason", "decided_by", "corrects"], [{name: r["id"].removeprefix(kind), "value": r["value"], "reason": r["reason"], "decided_by": WHO, "corrects": r["note"]} for r in mine if r["id"].startswith(kind)])
    print(len(mine), "rulings:", len(bills), "bill placements,", len(asked), "ballot question placements")


if __name__ == "__main__":
    main()
