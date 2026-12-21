"""Join the two description raters (plan.md, step 7): python3 -I funder_descriptions.py items | apply

items: from rater 1's output (data/money/industry/describe/rater_1/), the input of rater 2 (check/items.csv): each
       funder's name, flag, description and cited pages, never rater 1's kind, industry or "behind".
apply: data/money/industry/described.csv, one row per funder, saying what may be published and why:
  - industry: published when both raters named the same one and at least one cited a page ("two raters agreeing");
  - description: published when rater 2 found that rater 1's page supports it (supported = yes);
  - conflict: the two raters differ, or they agree with each other but not with the tier-1 tag already published.
  Conflicts and unsupported descriptions go to the user, largest first.
"""
import csv, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]
D = W / "data/money/industry"


def read(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(p, rows):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(), w.writerows(rows)


def by_funder(folder):
    key = {r["item"]: r for r in read(D / folder / "work/key.csv")}
    out = {}
    for f in sorted((D / folder / "rater_1").glob("batch_*.csv")):
        for r in read(f):
            out[key[r["item"]]["funder_id"]] = r
    return out


def items():
    fl = {r["funder_id"]: r for r in read(D / "funders.csv")}
    w = by_funder("describe")
    assert len(w) == len(fl), f"rater 1 has {len(w)} of {len(fl)} funders"
    write(D / "check/items.csv", [{"funder_id": k, "name": fl[k]["name"], "flag": fl[k]["flag"], "description": r["description"],
                                   "source": r["source"], "source2": r["source2"]} for k, r in w.items()])
    print(len(w), "items for rater 2")


def page(s):
    return s.strip() if s.strip().startswith("http") else ""


def decide(w, c, prior):
    """One funder: (industry, kind, industry_source, decided_by, description_ok, conflict)."""
    same = w["industry"] == c["industry"] and w["kind"] == c["kind"]
    src = page(w["source"]) or page(c["checked"])
    if w["industry"] == c["industry"] != "unclear" and src:
        if prior and prior != w["industry"]:
            return w["industry"], w["kind"], src, "", c["supported"] == "yes", f"agree with each other ({w['industry']}) but not with tier 1 ({prior})"
        return w["industry"], w["kind"] if same else "", src, "two raters agreeing", c["supported"] == "yes", ""
    if w["industry"] == c["industry"] == "unclear":
        return "unclear", "", "", "", False, ""
    return "", "", "", "", c["supported"] == "yes", f"rater 1 {w['industry']}, rater 2 {c['industry']}"


assert decide({"industry": "health", "kind": "business", "source": "https://a"}, {"industry": "health", "kind": "business", "checked": "", "supported": "yes"}, None)[3] == "two raters agreeing"
assert decide({"industry": "health", "kind": "business", "source": "name"}, {"industry": "health", "kind": "business", "checked": "name", "supported": "no page"}, None)[3] == ""
assert decide({"industry": "health", "kind": "business", "source": "https://a"}, {"industry": "gambling", "kind": "business", "checked": "https://b", "supported": "yes"}, None)[5]


def apply():
    fl = {r["funder_id"]: r for r in read(D / "funders.csv")}
    w, c = by_funder("describe"), by_funder("check")
    prior = {r["funder_id"]: r["industry"] for r in read(D / "tag1/agreed.csv") if r["industry"] != "unclear"}
    out = []
    for k, f in fl.items():
        ind, kind, src, who, desc_ok, conflict = decide(w[k], c[k], prior.get(k))
        out.append({"funder_id": k, "name": f["name"], "dollars": f["dollars"], "tier": f["tier"], "industry": ind, "kind": kind,
                    "behind": w[k]["behind"] if who else "", "industry_source": src, "decided_by": who,
                    "description": w[k]["description"] if desc_ok and page(w[k]["source"]) else "",
                    "description_source": page(w[k]["source"]) if desc_ok else "", "supported": c[k]["supported"],
                    "conflict": conflict, "r1_industry": w[k]["industry"], "r2_industry": c[k]["industry"], "r1_source": w[k]["source"],
                    "r2_checked": c[k]["checked"], "r2_note": c[k]["note"], "r1_description": w[k]["description"]})
    write(D / "described.csv", out)
    n = lambda f: sum(1 for r in out if f(r))
    print(f"{len(out)} funders: industry published {n(lambda r: r['decided_by'])}, conflicts {n(lambda r: r['conflict'])},"
          f" unclear to both {n(lambda r: r['industry'] == 'unclear')}; descriptions published {n(lambda r: r['description'])},"
          f" not supported {n(lambda r: r['supported'] in ('no', 'partly'))}")


if __name__ == "__main__":
    {"items": items, "apply": apply}[sys.argv[1]]()
