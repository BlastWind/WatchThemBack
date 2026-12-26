"""What the research raters start from, for any government: the largest donors that are not people, and what the filings show of each.

    python3 -I raters/funder_inputs.py <government> write <how many>

Writes data/evidence/<government>/funders/{items.csv, leads.json, dossiers/<donor>.txt} and method/spec.json; the prompts are copied from raters/prompts/research_*.md.
Then run_evidence.sh and verify.py on the spec (data/evidence/METHOD.md). Run after build_network.py and industries.py publish: the label published for
a donor is given to the first rater as an unchecked note. Bills and votes are not in it yet: shortcut: only Virginia's own evidence_inputs.py knows them; merge the two when that file is moved here."""
import csv, json, re, sqlite3, sys
from collections import defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(W / "raters"), str(W / "build")]
import government as G  # noqa: E402
import industries as I  # noqa: E402

OUT, SHOWN = G.data("evidence") / "funders", 20
LEAVE_OUT = ("party-candidate",)  # a party or a campaign is on its own page already


def dossier(names, given, source, place=""):
    """The state's record of one donor as text, one fact to a line, each line ending with its address. given: [(name, type, dollars, gifts, first day, last day)]
    place: set when only the committees of that place's politicians are given, so a total is never read as all the donor gave."""
    total, n = sum(g[2] for g in given), sum(g[3] for g in given)
    one = lambda n: "1 gift" if n == 1 else f"{n} gifts"
    span = f"{min(g[4] for g in given)[:4]} to {max(g[5] for g in given)[:4]}"
    whose, rest = (f" of politicians in {place}", "; its gifts to anyone else are not counted here") if place else ("", ", every committee type")
    return "\n".join([f"NAME IN THE FILINGS: {names[0]}" + (f" (also: {'; '.join(names[1:])})" if names[1:] else ""), "", "WHOM IT GAVE TO",
                      f"Gave ${total:,.0f} in {one(n)} to {len(given)} committees{whose}, {span}{rest}. | {source}",
                      *[f"To {name} ({kind} committee): ${x:,.0f} in {one(k)}, {a} to {b} | {source}" for name, kind, x, k, a, b in sorted(given, key=lambda g: -g[2])[:SHOWN]],
                      *([f"... and {len(given) - SHOWN} more committees"] if len(given) > SHOWN else [])]) + "\n"


_d = dossier(["A PAC", "A"], [("B", "candidate", 500, 2, "2023-01-02", "2024-01-02"), ("C", "party", 900, 1, "2022-01-02", "2022-01-02")], "http://x")
assert "Gave $1,400 in 3 gifts to 2 committees, 2022 to 2024" in _d and _d.index("To C") < _d.index("To B") and "(also: A)" in _d
assert "1 gift to 1 committees of politicians in Acme, 2023 to 2023; its gifts to anyone else" in dossier(["A"], [("B", "candidate", 5, 1, "2023-01-02", "2023-01-02")], "x", "Acme")


def write():
    most, con = int(sys.argv[2]), sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
    label = {r["funder_id"]: r for r in I.read(I.I / "assignments.csv")}
    donors = [(k, name) for k, _, name in I.givers(con) if label.get(k, {}).get("industry") not in LEAVE_OUT and not name.startswith("Other committees") and not (I.NOBODY and re.search(I.NOBODY, name))][:most]
    ids, given, spelled = defaultdict(list), defaultdict(list), defaultdict(list)
    for i, f in con.execute("SELECT id, funder_id FROM network_node WHERE funder_id != ''"):
        ids[f].append(i)
    source = G.NAMES["money"]["gifts"]
    place = G.NAMES["place"] if G.CONFIG.get("committees_registered_with") else ""  # a parent holds the filings and we loaded only some of its committees
    only = " AND n.politician_id != ''" if place else ""
    rows, leads = [], {}
    (OUT / "dossiers").mkdir(parents=True, exist_ok=True)
    for k, name in donors:
        marks = ",".join("?" * len(ids[k]))
        given = con.execute(f"SELECT n.name, n.ctype, SUM(f.total), SUM(f.gifts), MIN(f.first_date), MAX(f.last_date) FROM network_flow f JOIN network_node n ON n.id = f.to_id WHERE f.from_id IN ({marks}) AND f.total > 0{only} GROUP BY 1, 2", ids[k]).fetchall()
        names = list(dict.fromkeys([name] + [n for n, in con.execute("SELECT raw_donor_name FROM contribution WHERE funder_id = ? GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 12", (k,))]))
        (OUT / f"dossiers/{k}.txt").write_text(dossier(names, given, source, place), encoding="utf-8")
        terms = "|".join(dict.fromkeys(t.lower() for n in names for t in (" ".join(I.WORDS.sub(" ", n).split()), I.spelled(n)) if len(t) > 3))
        rows.append({"id": k, "name": name, "what": f"gave to politicians in {G.NAMES['place']}", "terms": terms})
        l = label.get(k, {})
        leads[k] = {"notes": f"What it openly is: {l['behind']} ({l['source']})" if l.get("behind") else "", "urls": [l["source"]] if l.get("source", "").startswith("http") else []}
    I.write(OUT / "items.csv", ["id", "name", "what", "terms"], rows)
    (OUT / "leads.json").write_text(json.dumps(leads, indent=1, ensure_ascii=False))
    of, method = (lambda p: str(p.relative_to(W))), OUT / "method"
    method.mkdir(exist_ok=True)
    for stage in ("ask", "write", "finish", "check"):
        if not (method / f"{stage}_prompt.md").exists():
            (method / f"{stage}_prompt.md").write_text((W / f"raters/prompts/research_{stage}.md").read_text(encoding="utf-8"), encoding="utf-8")
    (method / "spec.json").write_text(json.dumps({"name": f"evidence-{G.ID}-funders", "kind": "funders", "place": G.NAMES["place"], "out": of(OUT), "method": of(method),
        "searches": of(OUT.parent / "searches.jsonl"), "pages": of(OUT.parent / "pages"), "decide": of(OUT.parent / "decide"), "blanks": ["who", "money", "stake", "did", "dispute", "other_side", "own_case"], "starts": 3, "followups": 1,
        "lead_pages": 4, "pages_per_search": 2, "skip": G.CONFIG.get("skip_pages", []), "batch": {"ask": 25, "write": 3, "finish": 3, "check": 3},
        "raters": "one writer and one blind checker, both Haiku", "checked_by": "one writer and one blind checker (Haiku); every quote found by code in the saved page"}, indent=1))
    print(len(rows), "donors to research;", sum(bool(l["urls"]) for l in leads.values()), "with a page already opened")


if __name__ == "__main__":
    G.run_step({"write": write})
