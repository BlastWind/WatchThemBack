"""Industry tags that may be published: data/money/industry/assignments.csv (plan.md, step 7).

A tag is published when both raters agreed on it (data/money/industry/tag1/agreed.csv), it is not Unclear, and it
carries its evidence: both raters read it from the name alone, or one cited a page. Tags resting on a rater's memory
are held until a source is found (the user, decision page 2026-12-21, tag1/decide/; AGENTS.md).
Then, in order of precedence (later wins):
  1. those tier-1 tags, unless the description raters contradict them (data/money/industry/described.csv, conflict);
  2. the description raters' tags: both named the same industry and one cited a page (funder_descriptions.py apply);
  3. the user's rulings on the decision page of 2026-12-21 (ids ind_<funder_id>);
  4. the face-value labels (the user, 2026-12-22: what a group openly is, not who funds it; face_labels.py). A group judged
     again and not agreed on, or without a page that shows it, loses the label it had.
  5. donors still without a label that the state's own register lists as a party's or a candidate's committee
     (ninety_2026-12-24/registered.csv, face_labels.py registered): by rule, no rater.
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


def folded(tags, industries):
    """Labels given under a kind the user has since merged, moved to the kind that took it in. The raters' files and the user's answers keep the old id."""
    into = {i["id"]: i["merged_into"] for i in industries if i["status"] == "merged"}
    return [t | {"industry": into.get(t["industry"], t["industry"])} for t in tags]


def face_value(tags, rows, basis=""):
    """The tags with every group judged at face value replaced, or taken away where no label was settled."""
    judged = {r["funder_id"] for r in rows}
    return {k: t for k, t in tags.items() if k not in judged} | {
        r["funder_id"]: {"funder_id": r["funder_id"], "industry": r["industry"], "kind": r["kind"], "behind": r["what"], "decided_by": r.get("decided_by") or "two raters agreeing",
                         "basis": basis, "source": r["source"]} for r in rows if r["status"] == "applied"}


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
        for run in ("face_2026-12-22", "unlabelled_2026-12-22", "ninety_2026-12-24", "again_2026-12-24"):  # each later one judges only what those before left without a label
            if (D / run / "labels.csv").exists():
                with open(D / run / "labels.csv", newline="", encoding="utf-8") as f:
                    tags = face_value(tags, list(csv.DictReader(f)), f"data/money/industry/{run}/labels.csv")
        for r in csv.DictReader(open(D / "ninety_2026-12-24/registered.csv", newline="", encoding="utf-8")):
            what = "A party's committee" if r["type"] == "party" else "An inaugural committee" if r["type"] == "inaugural" else "A candidate's committee"
            tags.setdefault(r["funder_id"], {"funder_id": r["funder_id"], "industry": "party-candidate", "kind": "party or candidate group", "behind": f"{what}, registered with the state as {r['code']}",
                                             "decided_by": "by rule: the state's register of committees", "basis": "data/money/industry/ninety_2026-12-24/registered.csv", "source": "https://cfreports.elections.virginia.gov/"})
        left_open = {k[k.index("_") + 1:] for a in (W / "data/decide").glob("*/answers.json") for k, v in json.loads(a.read_text()).items() if k.startswith(("ind_", "face_")) and isinstance(v, dict) and v.get("value") == "unclear"}
        for r in csv.DictReader(open(D / "declared_2026-12-24/declared.csv", newline="", encoding="utf-8")):  # last: only donors nothing above labelled, and never one the user left unclear
            if r["funder_id"] not in left_open:
                tags.setdefault(r["funder_id"], {"funder_id": r["funder_id"], "industry": r["industry"], "kind": "", "behind": "", "decided_by": "by rule: the business stated in the state's filings",
                                                 "basis": "data/money/industry/declared_2026-12-24/declared.csv", "source": "https://cfreports.elections.virginia.gov/"})
        out = list(tags.values())
    out = folded(out, json.loads((W / "data/registry/industries.json").read_text())["industries"])
    with open(D / "assignments.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader(), w.writerows(out)
    print(len(out), "tags published (tier 1 alone would give", held, ")")


assert evidence({"r1_source": "name", "r2_source": "knowledge"}) is None
assert folded([{"industry": "a"}, {"industry": "c"}], [{"id": "a", "status": "merged", "merged_into": "b"}, {"id": "c", "status": "approved"}]) == [{"industry": "b"}, {"industry": "c"}]
assert evidence({"r1_source": "name", "r2_source": "https://example.org/x"}) == "https://example.org/x"
assert evidence({"r1_source": "name", "r2_source": "name"}) == "name"
_row = {"funder_id": "a", "industry": "guns", "kind": "", "what": "", "source": "u", "status": "applied"}
assert {k: t["industry"] for k, t in face_value({"a": {"industry": "health"}, "b": {"industry": "health"}, "c": {"industry": "health"}}, [_row, _row | {"funder_id": "b", "status": "split"}]).items()} == {"c": "health", "a": "guns"}

if __name__ == "__main__":
    main()
