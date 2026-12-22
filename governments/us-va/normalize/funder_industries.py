"""Industry tags that may be published: data/money/industry/assignments.csv (plan.md, step 7).

A tag is published when both raters agreed on it (data/money/industry/tag1/agreed.csv), it is not Unclear, and it
carries its evidence: both raters read it from the name alone, or one cited a page. Tags resting on a rater's memory
are held until a source is found (the user, decision page 2026-12-21, tag1/decide/; AGENTS.md).
Then, in order of precedence (later wins):
  1. those tier-1 tags, unless the description raters contradict them (data/money/industry/described.csv, conflict);
  2. the description raters' tags: both named the same industry and one cited a page (funder_descriptions.py apply);
  3. the user's rulings on the decision page of 2026-12-21 (ids ind_<funder_id>).
"""
import csv, json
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
    held = len(out)
    if (D / "described.csv").exists():
        with open(D / "described.csv", newline="", encoding="utf-8") as f:
            desc = {r["funder_id"]: r for r in csv.DictReader(f)}
        out = [r for r in out if not desc.get(r["funder_id"], {}).get("conflict")]
        tags = {r["funder_id"]: r for r in out}
        for k, r in desc.items():
            if r["decided_by"] and r["industry"] != "unclear":
                tags[k] = {"funder_id": k, "industry": r["industry"], "kind": r["kind"], "behind": r["behind"], "decided_by": r["decided_by"],
                           "basis": "data/money/industry/described.csv", "source": r["industry_source"]}
        ans = W / "data/decide/2026-12-21/answers.json"
        for k, v in (json.loads(ans.read_text()).items() if ans.exists() else []):
            if k.startswith("ind_") and v.get("value") and v["value"] != "unclear":
                fid = k[4:]
                tags[fid] = {"funder_id": fid, "industry": v["value"], "kind": tags.get(fid, {}).get("kind", ""), "behind": tags.get(fid, {}).get("behind", ""),
                             "decided_by": "the user", "basis": "data/decide/2026-12-21/answers.json", "source": desc.get(fid, {}).get("r1_source", "")}
            elif k.startswith("ind_") and v.get("value") == "unclear":
                tags.pop(k[4:], None)
        out = list(tags.values())
    with open(D / "assignments.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader(), w.writerows(out)
    print(len(out), "tags published (tier 1 alone would give", held, ")")


assert evidence({"r1_source": "name", "r2_source": "knowledge"}) is None
assert evidence({"r1_source": "name", "r2_source": "https://example.org/x"}) == "https://example.org/x"
assert evidence({"r1_source": "name", "r2_source": "name"}) == "name"

if __name__ == "__main__":
    main()
