"""One-off (2026-12-19): move every ruling made so far into the ledger (raters/ledger.py).

Funders: the decisions in data/money/possible_same_funder.csv. A decision that replaced an earlier one
("..., was different (...)") becomes two rows, the earlier first, so the change stays visible.
Topics: the 44 merges two raters agreed on (review/topic_merges.csv), and the 5 pairs both raters called the same
but homed in different subjects (review/topic_merge_disagreements.csv). The user agreed on 2026-12-19 that, with
subjects as tags, the home no longer matters, so those 5 merge too. The kept topic is the one with more bills.
Its subjects become the union of both subjects.

Run once on an empty ledger: python3 -I scripts/ledger_migrate_2026_12_19.py <repo root>
"""
import csv, sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), *(str(Path(__file__).resolve().parents[1] / d) for d in ('raters', 'governments/us-va/normalize'))]  # moved there 2026-12-20
import ledger  # noqa: E402


def funders(root):
    src = "data/money/possible_same_funder.csv"
    rows = []
    for r in csv.DictReader(open(Path(root) / src, encoding="utf-8")):
        d = r["same_funder_your_decision"].strip()
        assert d, r
        for rel, text in ledger.split(d):
            rows.append({"date": ledger.date_of(text), "entity": "funder", "relation": rel, "id_a": r["funder_a_id"],
                         "id_b": r["funder_b_id"], "decided_by": ledger.who(text), "basis": text, "source": src})
    return rows


def topics(root):
    R = Path(root) / "data/axes/session2026/review"
    rows = []
    for r in csv.DictReader(open(R / "topic_merges.csv", encoding="utf-8")):
        rows.append({"date": "2026-12-19", "entity": "topic", "relation": "same", "id_a": r["from_topic"],
                     "id_b": r["into_topic"], "detail": r["ends"], "decided_by": "two raters agreed",
                     "basis": f"pair {r['pair']}: " + r["basis"], "source": "data/axes/session2026/review/topic_merges.csv"})
    for r in csv.DictReader(open(R / "topic_merge_disagreements.csv", encoding="utf-8")):
        r1, r2 = r["rater_1"].split(), r["rater_2"].split()
        if not (r1[0] == r2[0] == "same" and r1[2] == r2[2]):
            continue  # only one rater said same: left for the topic tree run
        keep_1 = int(r["bills_1"]) >= int(r["bills_2"])
        a, b = (r["topic_2"], r["topic_1"]) if keep_1 else (r["topic_1"], r["topic_2"])
        rows.append({"date": "2026-12-19", "entity": "topic", "relation": "same", "id_a": a, "id_b": b, "detail": r1[2],
                     "decided_by": "user (agreed 2026-12-19 that with subjects as tags the home no longer matters)",
                     "basis": f"pair {r['pair']}: both raters said same ({r['rater_1']} / {r['rater_2']}); kept the topic with more bills",
                     "source": "data/axes/session2026/review/topic_merge_disagreements.csv"})
    return rows


if __name__ == "__main__":
    root = Path(sys.argv[1])
    p = ledger.path(root)
    assert not p.exists(), "the ledger already exists: this migration runs once"
    f, t = funders(root), topics(root)
    ledger.append(p, sorted(f, key=lambda r: r["date"]) + t)  # stable sort: an earlier ruling precedes its replacement
    rows = ledger.load(p)
    print(f"{len(f)} funder rows, {len(t)} topic rows")
