"""Join the two description raters (plan.md, step 7): python3 -I funder_descriptions.py items | apply | decide

items:  from rater 1's output (data/money/industry/describe/rater_1/), the input of rater 2 (check/items.csv): each
        funder's name, flag, description and cited pages, never rater 1's kind, industry or "behind".
apply:  data/money/industry/described.csv, one row per funder, saying what may be published and why:
  - industry: published when both raters named the same one and at least one cited a page ("two raters agreeing");
  - description: published when rater 2 found that rater 1's page supports it (supported = yes);
  - conflict: the two raters differ, or they agree with each other but not with the tier-1 tag already published.
  Conflicts and unsupported descriptions go to the user, largest first.
decide: write 2-industry-splits.json and 5-industry-handcheck.json into data/decide/2026-12-21/queues/.
"""
import csv, json, random, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
D = W / "data/money/industry"
DECIDE = W / "data/decide/2026-12-21/queues"
SPLIT_FLOOR = 5000.0
HANDCHECK_N = 30
HANDCHECK_SEED = 20261221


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


def https(s):
    s = (s or "").strip()
    return s if s.startswith("https://") else ""


def split_options(inds, r, prior):
    """All registry industries (including unclear), with the raters' and tier-1 calls first for fast review."""
    by_id = {e["id"]: e["name"] for e in inds}
    tags = {}
    for who, ind in (("rater 1", r["r1_industry"]), ("rater 2", r["r2_industry"]), ("tier 1", prior or "")):
        if ind in by_id:
            tags.setdefault(ind, []).append(who)
    order = list(tags.keys()) + (["unclear"] if "unclear" not in tags else []) + [e["id"] for e in inds if e["id"] not in tags and e["id"] != "unclear"]
    return [{"value": i, "label": by_id[i], **({"sub": " · ".join(tags[i])} if i in tags else {})} for i in order]


assert [o["value"] for o in split_options([{"id": "health", "name": "Health"}, {"id": "guns", "name": "Guns"}, {"id": "unclear", "name": "Unclear"}],
                                          {"r1_industry": "guns", "r2_industry": "health"}, None)] == ["guns", "health", "unclear"]


def decide_queues():
    inds = json.loads((W / "data/registry/industries.json").read_text(encoding="utf-8"))["industries"]
    name_of = {e["id"]: e["name"] for e in inds}
    prior = {r["funder_id"]: r["industry"] for r in read(D / "tag1/agreed.csv") if r["industry"] != "unclear"}
    rows = read(D / "described.csv")

    conflicts = [r for r in rows if r["conflict"] and (float(r["dollars"]) >= SPLIT_FLOOR or r["conflict"].startswith("agree with"))]
    conflicts.sort(key=lambda r: -float(r["dollars"]))
    all_conflicts = [r for r in rows if r["conflict"]]
    split_items = []
    for r in conflicts:
        p = prior.get(r["funder_id"], "")
        lines = [{"k": "Funder", "v": r["name"], "num": f"${float(r['dollars']):,.0f} · tier {r['tier']}"}]
        if r["r1_description"]:
            lines.append({"k": "Rater 1 wrote", "v": r["r1_description"], **({"url": https(r["r1_source"])} if https(r["r1_source"]) else {})})
        lines.append({"k": "Rater 1", "v": name_of.get(r["r1_industry"], r["r1_industry"]),
                      **({"url": https(r["r1_source"])} if https(r["r1_source"]) else {})})
        r2v = name_of.get(r["r2_industry"], r["r2_industry"]) + (f" (supported: {r['supported']})" if r["supported"] else "")
        if r["r2_note"]:
            r2v += f" — {r['r2_note']}"
        lines.append({"k": "Rater 2", "v": r2v, **({"url": https(r["r2_checked"])} if https(r["r2_checked"]) else {})})
        if p and p != r["r1_industry"]:
            lines.append({"k": "Tier 1 tag", "v": name_of.get(p, p)})
        split_items.append({"id": f"ind_{r['funder_id']}", "lines": lines, "options": split_options(inds, r, p)})

    pub = [r for r in rows if r["decided_by"] and r["industry"] != "unclear"]
    rng = random.Random(HANDCHECK_SEED)
    sample = rng.sample(pub, min(HANDCHECK_N, len(pub)))
    sample.sort(key=lambda r: -float(r["dollars"]))
    with_desc = sum(1 for r in sample if r["description"])
    hc_items = []
    for r in sample:
        lines = [{"k": "Funder", "v": r["name"], "num": f"${float(r['dollars']):,.0f} · tier {r['tier']}"},
                 {"k": "Industry", "v": f"{name_of.get(r['industry'], r['industry'])}" + (f" ({r['kind']})" if r["kind"] else ""),
                  **({"url": https(r["industry_source"])} if https(r["industry_source"]) else {})}]
        if r["behind"]:
            lines.append({"k": "Behind it", "v": r["behind"]})
        if r["description"]:
            lines.append({"k": "Description", "v": r["description"],
                          **({"url": https(r["description_source"])} if https(r["description_source"]) else {})})
        else:
            lines.append({"k": "Description", "v": f"not published (rater 2: {r['supported'] or 'blank'})"})
        hc_items.append({"id": f"hci_{r['funder_id']}", "lines": lines,
                         "options": [{"value": "right", "label": "Right"}, {"value": "wrong", "label": "Wrong"}]})

    DECIDE.mkdir(parents=True, exist_ok=True)
    splits_q = {"order": 2,
                "title": f"Industry: the {len(split_items)} larger conflicts (of {len(all_conflicts)})",
                "about": f"data/money/industry/described.csv. Every conflict of ${int(SPLIT_FLOOR):,} or more (plus all tier-1 disagreements), "
                         f"largest dollars first (${sum(float(r['dollars']) for r in conflicts):,.0f} of ${sum(float(r['dollars']) for r in all_conflicts):,.0f} in conflicts). "
                         "The raters' choices are listed first. Anything left unanswered (and the smaller conflicts) shows as Unclear per rule 1.",
                "stack": False, "items": split_items}
    hc_q = {"order": 5,
            "title": f"Industry hand check: {len(hc_items)} published tags and descriptions",
            "about": f"A uniform random sample (fixed seed {HANDCHECK_SEED}) of the {len(pub)} funders published by the description raters "
                     f"({with_desc} of these {len(hc_items)} also carry a published description). Mark each right or wrong; the share marked wrong is the only measured error rate.",
            "stack": True, "items": hc_items}
    (DECIDE / "2-industry-splits.json").write_text(json.dumps(splits_q, indent=1) + "\n", encoding="utf-8")
    (DECIDE / "5-industry-handcheck.json").write_text(json.dumps(hc_q, indent=1) + "\n", encoding="utf-8")
    print(f"wrote 2-industry-splits.json ({len(split_items)} items) and 5-industry-handcheck.json ({len(hc_items)} items, {with_desc} with description)")


if __name__ == "__main__":
    {"items": items, "apply": apply, "decide": decide_queues}[sys.argv[1]]()
