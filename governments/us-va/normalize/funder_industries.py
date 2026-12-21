"""Industry tags that may be published: data/money/industry/assignments.csv (plan.md, step 7).

A tag is published when both raters agreed on it (data/money/industry/tag1/agreed.csv), it is not Unclear, and it
carries its evidence: both raters read it from the name alone, or one cited a page. Tags resting on a rater's memory
are held until a source is found (the user, decision page 2026-12-21, tag1/decide/; AGENTS.md).
"""
import csv
from pathlib import Path

W = Path(__file__).resolve().parents[3]
D = W / "data/money/industry"


def evidence(r):
    pages = [s for s in (r["r1_source"].strip(), r["r2_source"].strip()) if s.startswith("http")]
    if pages:
        return pages[0]
    if r["r1_source"].strip() == r["r2_source"].strip() == "name":
        return "name"
    return None  # memory only: held


def main():
    with open(D / "tag1/agreed.csv", newline="", encoding="utf-8") as f:
        agreed = list(csv.DictReader(f))
    out = [{"funder_id": r["funder_id"], "industry": r["industry"], "kind": r["kind"], "behind": r["r1_behind"] or r["r2_behind"],
            "decided_by": "two raters agreeing", "basis": "data/money/industry/tag1/agreed.csv", "source": evidence(r)}
           for r in agreed if r["industry"] != "unclear" and evidence(r)]
    with open(D / "assignments.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader(), w.writerows(out)
    print(len(out), "tags published;", sum(r["industry"] != "unclear" for r in agreed) - len(out), "held for a source")


assert evidence({"r1_source": "name", "r2_source": "knowledge"}) is None
assert evidence({"r1_source": "name", "r2_source": "https://example.org/x"}) == "https://example.org/x"
assert evidence({"r1_source": "name", "r2_source": "name"}) == "name"

if __name__ == "__main__":
    main()
