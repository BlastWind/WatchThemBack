"""Put the checked evidence on the site: python3 -I build/build_evidence.py [government, default us-va].

Reads data/evidence/<government>/{funders,members}/published.json (raters/verify.py writes them: only claims whose quote
code found in a page we opened and the checker accepted) -> app/static/data/<government>/evidence.json.
"""
import json, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]


def page(funders, members):
    """The page has no section for who pays a group, so `money` claims join `who` ("Who is behind it")."""
    return {"funders": {k: {b: v for b, v in f.items() if b != "money"} | {"who": f.get("who", []) + f.get("money", [])} for k, f in funders.items()},
            "members": members}


assert page({"f": {"who": [1], "money": [2], "did": [3]}}, {}) == {"funders": {"f": {"who": [1, 2], "did": [3]}}, "members": {}}


def main():
    gov = sys.argv[1] if len(sys.argv) > 1 else "us-va"
    read = lambda kind: json.loads((W / "data/evidence" / gov / kind / "published.json").read_text(encoding="utf-8"))
    d = page(read("funders"), read("members"))
    items = [c for f in d["funders"].values() for v in f.values() if isinstance(v, list) for c in v] + [a for v in d["members"].values() for a in v]
    assert all(c["url"].startswith(("https://", "http://")) for c in items), "a claim without a web address"
    (W / "app/static/data" / gov / "evidence.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(f"evidence: {len(d['funders'])} funders, {len(d['members'])} members, {len(items)} items")


if __name__ == "__main__":
    main()
