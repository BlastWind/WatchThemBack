"""Put the checked evidence on the site: python3 -I build/build_evidence.py [government].

Reads data/evidence/<government>/{funders,members}/published.json (raters/verify.py writes them: only claims whose quote
code found in a page we opened and the checker accepted) -> app/static/data/<government>/evidence.json.
"""
import csv, json, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(W / "build"), str(W / "raters")]
import government as G  # noqa: E402
import ledger as LG  # noqa: E402


def page(funders, members):
    """The page has no section for who pays a group, so `money` claims join `who` ("Who is behind it")."""
    return {"funders": {k: {b: v for b, v in f.items() if b != "money"} | {"who": f.get("who", []) + f.get("money", [])} for k, f in funders.items()},
            "members": members}


assert page({"f": {"who": [1], "money": [2], "did": [3]}}, {}) == {"funders": {"f": {"who": [1, 2], "did": [3]}}, "members": {}}


def fold(members, kept):
    """One list for one person whose articles were found under several ids, each article once, newest first."""
    out = {}
    for i, arts in members.items():
        have = out.setdefault(kept.get(i, i), [])
        have += [a for a in arts if a["url"] not in {b["url"] for b in have}]
    return {i: sorted(v, key=lambda a: a["date"], reverse=True) for i, v in out.items()}


_a = lambda u, d: {"url": u, "date": d}
assert fold({"h": [_a("1", "2025"), _a("2", "2024")], "s": [_a("2", "2024"), _a("3", "2026")]}, {"h": "s"}) == {"s": [_a("3", "2026"), _a("1", "2025"), _a("2", "2024")]}


def add(d, rows, texts):
    """Claims read off a page outside a rater run (added.csv), put first. A quote must be on the saved page when we have it."""
    for r in rows:
        assert r["quote"] and (r["url"] not in texts or r["quote"] in texts[r["url"]]), f"quote not on the page: {r['url']}"
        if r["kind"] == "members":
            d["members"].setdefault(r["id"], []).insert(0, {k: r[k] for k in ("date", "outlet", "headline", "url", "about")} | {"summary": r["text"]})
            d["members"][r["id"]].sort(key=lambda a: a["date"], reverse=True)
        else:
            d["funders"][r["id"]].setdefault(r["blank"], []).insert(0, {k: r[k] for k in ("text", "url", "outlet", "date")})
    return d


def main():
    gov = G.ID
    E = G.data("evidence")
    read = lambda kind: json.loads((E / kind / "published.json").read_text(encoding="utf-8")) if (E / kind / "published.json").exists() else {}
    funders = read("funders")
    rows = lambda p: list(csv.DictReader(p.open(encoding="utf-8", newline=""))) if p.exists() else []
    old = {(r["id"], r["text"]) for r in rows(E / "funders/out_of_date.csv")}  # totals the filings no longer show (evidence_inputs.py recheck)
    d = page({k: {b: [c for c in v if (k, c["text"]) not in old] if isinstance(v, list) else v for b, v in f.items()} for k, f in funders.items()}, read("members"))
    saved = {r["url"]: E / "pages/text" / r["file"] for r in rows(E / "pages/index.csv") if r["file"]}
    d = add(d, rows(E / "added.csv"), {u: p.read_text(encoding="utf-8") for u, p in saved.items() if p.exists()})
    d["members"] = fold(d["members"], LG.people(W))
    items = [c for f in d["funders"].values() for v in f.values() if isinstance(v, list) for c in v] + [a for v in d["members"].values() for a in v]
    assert all(c["url"].startswith(("https://", "http://")) for c in items), "a claim without a web address"
    (W / "app/static/data" / gov / "evidence.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(f"evidence: {len(d['funders'])} funders, {len(d['members'])} members, {len(items)} items")


if __name__ == "__main__":
    main()
