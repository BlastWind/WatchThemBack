"""The decision page's questions (plan.md, "Reorganisation, 2026-12-20": decisions through a small page).

The page (app/src/decide.ts, app/decide/) runs on the user's computer, shows sections of questions from
<folder>/queues/*.json and saves each answer to <folder>/answers.json. This script writes those section files from
the review files of the funder second pass (format and how to run the page: app/decide/README.md).

  queues <database> <repo root> <out dir>   one JSON file per section
  apply  <repo root> <folder> <date>       the user's pair and conflict answers in <folder>/answers.json -> the ledger

An item id says where its answer goes: pair_<a>_<b> (same / different, a ledger ruling), conflict_<a>_<b> (an
earlier "different" ruling: keep it or change it), name_<funder> (the number of the spelling to show),
rule_<name> (a rule for the raters).
"""
import csv, json, sqlite3, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger as LG  # noqa: E402

P2 = "data/money/merge_second_pass"


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def money(x):
    return f"${float(x):,.0f}"


def pair_id(kind, pair):
    return f"{kind}_" + "_".join(pair.split("|"))


def said(r, n):
    return {"k": f"Rater {n}", "v": f"{r[f'r{n}_decision']}: {r[f'r{n}_reason']}", "url": r.get(f"r{n}_evidence_url", "")}


def pair_queue(root):
    """Pairs still unsettled after the rounds with web search: the raters split, both stayed unsure, or they agreed
    but the pair turns on a rule the user has not given (held_for_user.csv). A pair left open by the first web
    round went to the second, so only the last round's open pairs are asked, plus every round's held ones."""
    items = []
    for folder, last in (("web_round", False), ("web_round_vpap", True)):
        w = Path(root) / P2 / folder
        names = {r["pair"]: r for r in read(w / "pairs.csv")}
        held = {r["item"]: r["why_held"] for r in read(w / "held_for_user.csv")}
        rows = [r for r in read(w / "agreed.csv") if r["item"] in held or (last and r["decision"] == "unsure")]
        rows += read(w / "disagreements.csv") if last else []
        for r in rows:
            p = names[r["pair"]]
            items.append({"id": pair_id("pair", r["pair"]), "_sort": -float(p["total_b"]),
                          "lines": [{"k": "A", "v": p["name_a"], "num": f"{p['kind_a']} · {money(p['total_a'])}"},
                                    {"k": "B", "v": p["name_b"], "num": f"{p['kind_b']} · {money(p['total_b'])}"},
                                    said(r, 1), said(r, 2)] + ([{"k": "Held", "v": held[r["item"]]}] if r["item"] in held else []),
                          "options": [{"value": "same", "label": "Same funder"}, {"value": "different", "label": "Different"}]})
    items.sort(key=lambda i: i.pop("_sort"))
    return {"order": 2, "title": "One funder or two?",
            "about": "Two raters, with web search, split on these, were both unsure, or agreed on a pair that turns on "
                     "a rule you have not given. Dollars are what each gave to Virginia legislators, 2024 to 2026. "
                     "Unanswered pairs stay apart.", "items": items}


def conflict_queue(db, root):
    """Earlier 'different' rulings that the raters' new 'same' calls would override, one question per ruling."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    name = dict(con.execute("SELECT from_id, from_name FROM funder_merge"))
    name.update(con.execute("SELECT id, MIN(name) FROM names WHERE kind = 'funder' GROUP BY id"))
    held = read(Path(root) / P2 / "held_back.csv")
    now = LG.current(LG.load(LG.path(root)), "funder")
    parent = {}
    def find(x):
        while parent.get(x, x) != x:
            x = parent[x]
        return x
    for (a, b), r in now.items():
        if r["relation"] == "same":
            parent[find(a)] = find(b)
    for h in held:
        a, b = h["pair"].split("|")
        parent[find(a)] = find(b)
    items, seen = [], set()
    for (a, b), r in now.items():
        if r["relation"] == "different" and find(a) == find(b):
            if frozenset((name.get(a, a), name.get(b, b))) in seen:  # the same two names ruled twice under other ids
                continue
            seen.add(frozenset((name.get(a, a), name.get(b, b))))
            through = [f"{h['name_a']} = {h['name_b']}" for h in held if find(h["pair"].split("|")[0]) == find(a)]
            items.append({"id": pair_id("conflict", f"{a}|{b}"),
                          "lines": [{"k": "A", "v": name.get(a, a)}, {"k": "B", "v": name.get(b, b)},
                                    {"k": "Ruled", "v": f"different, by {r['decided_by']}, {r['date']}: {r['basis']}"},
                                    {"k": "Raters now join", "v": "; ".join(through[:6]) + (f"; and {len(through) - 6} more" if len(through) > 6 else "")}],
                          "options": [{"value": "different", "label": "Still different"},
                                      {"value": "same", "label": "Same after all"}]})
    return {"order": 3, "title": "Earlier rulings the raters would overturn",
            "about": f"Both raters called {len(held)} pairs the same, but joining them would put two funders that were "
                     "ruled different into one group, so none of them was applied. Say whether each earlier ruling "
                     "still stands. Where it does, the pairs that cross it stay apart.", "items": items}


def name_queue(root):
    """Funders where the two raters picked different spellings to show."""
    n = Path(root) / P2 / "names"
    groups = {r["funder"]: r for r in read(n / "groups.csv")}
    rows = sorted(read(n / "disagreements.csv"), key=lambda r: -float(groups[r["funder"]]["dollars_1"]))
    items = []
    for r in rows:
        g = groups[r["funder"]]
        options = []
        for k in range(1, 9):
            if g.get(f"name_{k}"):
                who = [f"rater {m}" for m in (1, 2) if r[f"r{m}_pick"] == str(k)]
                options.append({"value": str(k), "label": g[f"name_{k}"],
                                "sub": f"{money(g[f'dollars_{k}'])} · {g[f'gifts_{k}']} gifts" + (" · picked by " + " and ".join(who) if who else "")})
        items.append({"id": f"name_{r['funder']}",
                      "lines": [{"k": "Kind", "v": g["kind"]},
                                {"k": "Rater 1", "v": r["r1_reason"]}, {"k": "Rater 2", "v": r["r2_reason"]}],
                      "options": options})
    return {"order": 4, "title": "Which name to show", "stack": True,
            "about": "The raters picked different spellings for these funders. Every other spelling stays on the "
                     "funder. Unanswered ones keep the most used spelling.", "items": items}


def rule_queue():
    return {"order": 1, "title": "One rule first",
            "about": "You agreed that a funder is shown under its organisation's name unless nearly all the money came "
                     "under its PAC's name. The raters read 'nearly all' as 80% in one batch and 85% in the others.",
            "items": [{"id": "rule_pac_share",
                       "lines": [{"k": "Rule", "v": "Show the PAC's name when at least this share of the money came under PAC spellings."},
                                 {"k": "Example", "v": "Virginia Trial Lawyers PAC is shown as Virginia Trial Lawyers Association unless the PAC's share reaches the line."}],
                       "options": [{"value": "80", "label": "80%"}, {"value": "85", "label": "85%"}, {"value": "90", "label": "90%"},
                                   {"value": "always organisation", "label": "Always the organisation"}]}]}


def queues(db, root, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    made = {"rule": rule_queue(), "pairs": pair_queue(root), "conflicts": conflict_queue(db, root), "names": name_queue(root)}
    ids = [i["id"] for q in made.values() for i in q["items"]]
    assert len(ids) == len(set(ids)) and all(set(i) <= set("abcdefghijklmnopqrstuvwxyz0123456789_-") for i in ids), "item ids must be unique and path-safe"
    for k, q in made.items():
        (out / f"{k}.json").write_text(json.dumps(q, ensure_ascii=False))
        print(f"{k}: {len(q['items'])} questions, {(out / f'{k}.json').stat().st_size} bytes")


def apply(root, folder, date):
    """The user's answers on the decision page: pair_ and conflict_ answers go to the ledger as the user's rulings.
    Stops, writing nothing, if they would put two funders ruled different into one group."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from funder_second_pass import hold_back
    answers = json.loads((Path(folder) / "answers.json").read_text())
    new = [(*k.split("_")[1:], a["value"]) for k, a in answers.items()
           if k.split("_")[0] in ("pair", "conflict") and a.get("value") in ("same", "different")]
    now = {k: r["relation"] for k, r in LG.current(LG.load(LG.path(root)), "funder").items()}
    safe, held = hold_back(now, [(a, b, v) for a, b, v in new])
    assert not held, f"the user's answers contradict standing rulings: {held}"
    added = LG.import_review(LG.path(root), "funder", [(a, b, f"{v} (user, decision page, {date})") for a, b, v in safe],
                             str(Path(folder).relative_to(Path(root).resolve()) / "answers.json") if Path(folder).is_absolute() else f"{folder}/answers.json")
    LG.groups(LG.load(LG.path(root)), "funder")
    print(f"ledger: {added} of the user's rulings added")


if __name__ == "__main__":
    {"queues": queues, "apply": apply}[sys.argv[1]](*sys.argv[2:])
