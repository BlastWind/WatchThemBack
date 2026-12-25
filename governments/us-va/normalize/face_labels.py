"""Face-value industry labels (the user, 2026-12-22; plan.md): what a group openly is, never who funds it.

  python3 -I governments/us-va/normalize/face_labels.py items      -> items.csv, leads.json, searches to run
  sh, between them: raters/search.py, then `urls` and raters/pages.py, up to four rounds (method/README.md)
  python3 -I governments/us-va/normalize/face_labels.py urls       -> work/urls.csv, the pages to open
  python3 -I governments/us-va/normalize/face_labels.py evidence   -> evidence/<id>.txt (git-ignored), rate/input.csv
  (raters/raters.py prep, raters/run_claude.py, raters/raters.py final on method/spec.json)
  python3 -I governments/us-va/normalize/face_labels.py apply      -> labels.csv, the queue of splits

With `unlabelled` after the command, the same for a second run (data/money/industry/unlabelled_2026-12-22): every business or
organisation in New Money with no label that gave LEAST_SHOWN or more (build/build_v3.py first; the user, 2026-12-22: "yup, label them").

With `ninety`, a third run (data/money/industry/ninety_2026-12-24), so that labels cover 90% of the dollars organisations and committees gave to politicians
(the user, 2026-12-24). `registered` first: registered.csv, the donors the state's own register lists as a party's or a candidate's committee, labelled by
rule. `items ninety` then takes the largest NINETY donors still without a label. A name alone ("Friends of ...") is never enough for the rule.

With `again`, the largest donors `ninety` left without a label (data/money/industry/again_2026-12-24), with searches Claude wrote for each (method/queries.txt).

Judged again: labels that may have come from the payer (the rule until 2026-12-22), and the unlabelled organisations that
give the most to committees other than candidates'. A label is applied when two raters who did not see each other or
the old label agree, and one of them quotes a page we opened. Otherwise the group has no label.
funder_industries.py reads labels.csv.
"""
import csv, json, re, sqlite3, sys
from collections import Counter
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(W / "raters"))
import evidence as E  # noqa: E402
from raters import read, write  # noqa: E402
from verify import page_text, quote_found  # noqa: E402

SECOND, THIRD, AGAIN = ("unlabelled" in sys.argv[2:], "ninety" in sys.argv[2:], "again" in sys.argv[2:])
NINETY, TWICE = 400, 200_000  # donors judged; dollars above which a donor gets a second search
D = W / "data/money/industry" / ("again_2026-12-24" if AGAIN else "ninety_2026-12-24" if THIRD else "unlabelled_2026-12-22" if SECOND else "face_2026-12-22")
SPEC = {"kind": "funders", "out": str(D.relative_to(W)), "searches": f"{D.relative_to(W)}/searches.jsonl", "pages": "data/evidence/us-va/pages",
        "lead_pages": 3, "pages_per_search": 2, "skip": ["lis.virginia.gov", "policypalvirginia.com", "fairfaxgop.org"]}
QUEUE = W / ("data/decide/2026-12-24-again/queues/1-unlabelled.json" if AGAIN else "data/decide/2026-12-24-ninety/queues/1-unlabelled.json" if THIRD else "data/decide/2026-12-22-unlabelled/queues/1-unlabelled.json" if SECOND else "data/decide/2026-12-22/queues/5-face-labels.json")
LEAST_SHOWN = 25_000  # dollars given, ballot measures left out
ISSUES = {"multi-issue", "environment-energy-policy", "energy-utilities-environment", "guns", "elections-representation", "public-safety-justice", "party-candidate"}
PAYER = re.compile(r"\b(fund(ed|s)|paid for|bankroll\w*|financ(ed|ing) by|givers|donors are)\b", re.I)
OPEN_PAYER = re.compile(r"\bemployee-funded\b", re.I)  # a company's own PAC, openly
LEAST = 200_000  # dollars an unlabelled donor gave to committees other than candidates'; 82% of such dollars
NOT_A_GROUP = {"funder-4d87e9d334"}  # "Unitemized Receipts": a line of a form
WORDS = re.compile(r"\b(inc|llc|lp|corp|corporation|incorporated|pac|political action committee|the)\b\.?|[,.]", re.I)


def gap(con):
    """{node id: dollars to committees other than candidates'} for organisations with no label that do not file here."""
    lab = {r[0] for r in con.execute("SELECT funder_id FROM funder_industry")}
    return Counter({i: x for i, f, x in con.execute(
        "SELECT a.id, a.funder_id, sum(total) FROM network_flow JOIN network_node a ON a.id = from_id JOIN network_node b ON b.id = to_id "
        "WHERE a.code = '' AND a.kind != 'person' AND b.code != '' AND b.ctype NOT IN ('candidate', 'inaugural') GROUP BY 1, 2") if i not in lab and f not in lab})


CUT = {"funder-ecac4a38b2": "Laborers Mid-Atlantic Regional Organizing Coalition"}  # a name the filing form cut short
LONG = {"dist": "distributing", "assn": "association", "assoc": "association", "mgmt": "management", "dev": "development", "med": "medical", "ctr": "center", "natl": "national", "intl": "international", "svcs": "services"}
FIRM = re.compile(r"(\s+(co|company|companies|pllc|pc|ltd|pa|plc))+$", re.I)


def spelled(name):
    """A name as a page would write it: no legal form, common abbreviations written out."""
    plain = FIRM.sub("", " ".join(WORDS.sub(" ", name).split()))
    return " ".join("District" if w.lower() == "dist" and "council" in plain.lower() else LONG[w.lower()].capitalize() if w.lower() in LONG else w for w in plain.split())


assert spelled("Virginia Eagle Dist. Co.") == "Virginia Eagle Distributing" and spelled("Laborers Dist. Council Trust 2") == "Laborers District Council Trust 2"


def unlabelled():
    load = lambda f: json.loads((W / "app/static/data/us-va" / f).read_text())
    g, w = load("v3-gifts.json"), load("v3-flows.json")
    con = sqlite3.connect(f"file:{W}/app/trackva.db?mode=ro", uri=True)
    kind, names = dict(con.execute("SELECT id, kind FROM funder")), dict(con.execute("SELECT id, name FROM network_node"))
    listed, labelled = {d[0]: d for d in [*w["donors"], *g["more"]]}, {**g["industry"], **w["industry"]}
    tried = {r["funder_id"] for f in ("described.csv", "face_2026-12-22/labels.csv") for r in read(W / "data/money/industry" / f)}
    ruled = {k[4:] for k, v in json.loads((W / "data/decide/2026-12-21/answers.json").read_text()).items() if k.startswith("ind_") and v.get("value")}
    rows, asked = [], []
    for k, (groups, campaigns, *_) in w["flow"].items():
        d = listed.get(k)
        given = groups + campaigns + sum(x for es in (d[3:] if d else (g["gifts"].get(k, []), g["gave"].get(k, []), w["ran_to"].get(k, []))) for _, x in es)
        if k in labelled or k in NOT_A_GROUP or k in ruled or (d[2] if d else kind.get(k)) != "business or organisation" or given < LEAST_SHOWN:
            continue
        name = CUT.get(k) or (d[1] if d else names[k])
        plain, full = " ".join(WORDS.sub(" ", name).split()), spelled(name)
        terms = "|".join(dict.fromkeys(t for t in (plain, full) if t))
        rows.append({"id": k, "name": name, "what": "gave to campaigns in Virginia, 2012 to 2026", "terms": terms, "why": "tried before with no clear answer" if k in tried else "never judged"})
        asked += [{"entity": k, "blank": "who", "query": q, "terms": terms} for q in ((f"what is {full}", f"{full} Virginia company union or association") if k in tried else (f"{full} about", f"{full} Virginia"))]
    write(D / "items.csv", ["id", "name", "what", "terms", "why"], rows)
    write(D / "work/queries.csv", E.QUERY_COLS, asked)
    (D / "leads.json").write_text(json.dumps({r["id"]: {"urls": []} for r in rows}, indent=1))
    print(len(rows), "groups:", dict(Counter(r["why"] for r in rows)), "|", len(asked), "searches")


def given(con):
    """[(donor id, dollars to politicians, a name)] of every donor that is not a person, largest first."""
    return con.execute("""SELECT g.funder_id, sum(g.amount), coalesce((SELECT name FROM network_node n WHERE n.funder_id = g.funder_id AND n.id = g.funder_id), (SELECT name FROM network_node n WHERE n.funder_id = g.funder_id), f.id)
        FROM contribution g JOIN funder f ON f.id = g.funder_id WHERE f.kind <> 'individual' GROUP BY 1 ORDER BY 2 DESC""").fetchall()


def register(con):
    """{donor id: (code, type)} of donors that are committees with a registration number, when every one of theirs is a party's, a candidate's or an inaugural's."""
    held = {}
    for f, code, t in con.execute("SELECT funder_id, code, ctype FROM network_node WHERE kind = 'committee' AND code <> '' AND funder_id <> '' ORDER BY code"):
        held.setdefault(f, []).append((code, t))
    return {f: rows[-1] for f, rows in held.items() if {t for _, t in rows} <= {"party", "candidate", "inaugural"}}


def registered():
    con = sqlite3.connect(f"file:{W}/app/trackva.db?mode=ro", uri=True)
    has, reg = {r["funder_id"] for r in read(W / "data/money/industry/assignments.csv") if not r["decided_by"].startswith("by rule")}, register(con)
    rows = [{"funder_id": k, "name": n, "code": reg[k][0], "type": reg[k][1], "dollars": round(x)} for k, x, n in given(con) if k in reg and k not in has]
    write(D / "registered.csv", ["funder_id", "name", "code", "type", "dollars"], rows)
    print(len(rows), "labelled by the register,", sum(r["dollars"] for r in rows), "dollars")


def ninety():
    con = sqlite3.connect(f"file:{W}/app/trackva.db?mode=ro", uri=True)
    has = {r["funder_id"] for f in ("assignments.csv", "ninety_2026-12-24/registered.csv") for r in read(W / "data/money/industry" / f)}
    tried = {r["funder_id"] for f in ("described.csv", "face_2026-12-22/labels.csv", "unlabelled_2026-12-22/labels.csv") for r in read(W / "data/money/industry" / f)}
    rows, asked = [], []
    for k, x, n in [g for g in given(con) if g[0] not in has and g[0] not in NOT_A_GROUP][:NINETY]:
        name = CUT.get(k) or n
        full = spelled(name)
        terms = "|".join(dict.fromkeys(t for t in (" ".join(WORDS.sub(" ", name).split()), full) if t))
        rows.append({"id": k, "name": name, "what": "gave to campaigns in Virginia, 2012 to 2026", "terms": terms, "why": "tried before with no clear answer" if k in tried else "never judged"})
        asked += [{"entity": k, "blank": "who", "query": q, "terms": terms} for q in (f"what is {full} Virginia political donor", f"{full} about")[:2 if x >= TWICE else 1]]
    write(D / "items.csv", ["id", "name", "what", "terms", "why"], rows)
    write(D / "work/queries.csv", E.QUERY_COLS, asked)
    (D / "leads.json").write_text(json.dumps({r["id"]: {"urls": []} for r in rows}, indent=1))
    print(len(rows), "groups:", dict(Counter(r["why"] for r in rows)), "|", len(asked), "searches")


def again():
    before = {r["funder_id"]: r for r in read(W / "data/money/industry/ninety_2026-12-24/items.csv") for r in [{**r, "funder_id": r["id"]}]}
    other = {k: names for x in (D / "method/aliases.txt").read_text().splitlines() for k, *names in [x.split("|")]}  # the full or right spelling of a name filed short or misspelled
    rows, asked = [], []
    for line in (D / "method/queries.txt").read_text().splitlines():
        k, *queries = line.split("|")
        r = before[f"funder-{k}"]
        r = {**r, "terms": "|".join(dict.fromkeys([*r["terms"].split("|"), *other.get(k, [])] if len(r["terms"]) > 5 else other.get(k, [r["terms"]])))}
        rows.append({**r, "why": "no clear answer in ninety_2026-12-24"})
        asked += [{"entity": r["id"], "blank": "who", "query": q, "terms": r["terms"]} for q in queries]
    write(D / "items.csv", ["id", "name", "what", "terms", "why"], rows)
    write(D / "work/queries.csv", E.QUERY_COLS, asked)
    (D / "leads.json").write_text(json.dumps({r["id"]: {"urls": []} for r in rows}, indent=1))
    print(len(rows), "groups |", len(asked), "searches")


def items():
    if AGAIN:
        return again()
    if THIRD:
        return ninety()
    if SECOND:
        return unlabelled()
    con = sqlite3.connect(f"file:{W}/app/trackva.db?mode=ro", uri=True)
    names = {r["funder_id"]: r["name"] for r in read(W / "data/money/industry/funders.csv")}
    names |= {i: n for i, n in con.execute("SELECT id, name FROM network_node WHERE id LIKE 'funder-%'")}
    tags = {r["funder_id"]: r for r in read(W / "data/money/industry/assignments.csv")}
    pub = json.loads((W / "data/evidence/us-va/funders/published.json").read_text())
    known = {r["id"]: r for r in read(W / "data/evidence/us-va/funders/items.csv")}
    main = E.Run(json.loads((W / "data/evidence/us-va/funders/method/spec.json").read_text()), None)
    why = {}
    for q in json.loads((W / "data/decide/2026-12-22/queues/4-evidence-industry.json").read_text())["items"]:
        why[q["id"].removeprefix("evind_")] = "the two raters split under the old rule"
    for k, t in tags.items():
        if PAYER.search(t["behind"]) and not OPEN_PAYER.search(t["behind"]):
            why.setdefault(k, "the label's note speaks of who pays")
    for k, v in pub.items():
        if v["industry"] and v["industry"] != "unclear" and v["industry"] != tags.get(k, {}).get("industry"):
            why.setdefault(k, "the evidence run named another industry, or the first one")
    for k, e in E.outputs(main.out / "check").items():
        if e.get("kind") == "cause group" and tags.get(k, {}).get("industry", "multi-issue") not in ISSUES:
            why.setdefault(k, "an issue group with a business label")
    for k, x in gap(con).most_common():
        if x >= LEAST and k not in NOT_A_GROUP:
            why.setdefault(k, "unlabelled, among the largest givers to committees")
    rows, leads, asked = [], {}, []
    for k, w in why.items():
        name = names[k]
        plain = " ".join(WORDS.sub(" ", name).split())
        terms = main.terms(k) if k in known else [plain]
        rows.append({"id": k, "name": name, "what": "gave to campaigns in Virginia, 2012 to 2026", "terms": "|".join(dict.fromkeys(terms)), "why": w})
        leads[k] = {"urls": E.picks_for(main, k, main.leads.get(k, {}).get("urls", [])) if k in known else []}
        if k not in known:
            asked += [{"entity": k, "blank": "who", "query": q, "terms": "|".join(terms)} for q in (f"{name} about", f"{plain} Virginia political donor")]
    write(D / "items.csv", ["id", "name", "what", "terms", "why"], rows)
    write(D / "work/queries.csv", E.QUERY_COLS, asked)
    (D / "leads.json").write_text(json.dumps(leads, indent=1))
    print(len(rows), "groups:", dict(Counter(r["why"] for r in rows)), "|", len(asked), "searches")


def pages(run, k):
    return E.picks_for(run, k, run.leads[k]["urls"])


def urls():
    run = E.Run(SPEC, None)
    todo = [{"entity": k, "url": u} for k in run.items for u in pages(run, k) if u not in run.index]
    write(D / "work/urls.csv", ["entity", "url"], todo)
    print(len(todo), "not tried")


def evidence():
    run, rows = E.Run(SPEC, None), []
    for k, i in run.items.items():
        ok = [u for u in pages(run, k) if page_text(u, run.index, W / SPEC["pages"])]  # a page read on another machine is in the index without its text
        mine = [u for u in ok if E.names_it({"title": page_text(u, run.index, W / SPEC["pages"]), "snippet": "", "url": u}, "|".join(run.terms(k)))][:5]
        seen = {r["url"]: r for x in run.by_entity[k] for r in x["results"] if r["url"] not in mine}
        text = "\n".join([f"NAME IN THE STATE'S FILINGS: {i['name']}", "", "### PAGES WE OPENED", *[E.show_page(run, u, run.terms(k), 5000) for u in mine], "",
                          "### SEARCH PREVIEWS ONLY: leads, never a source", *[f"- {r['title']} | {r['url']} | {r['snippet'][:240]}" for r in list(seen.values())[:10]]])
        p = D / f"rate/evidence/{k}.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text + "\n", encoding="utf-8")
        rows.append({"id": k, "name": i["name"], "evidence": str(p), "pages": len(mine)})
    write(D / "rate/input.csv", ["id", "name", "evidence"], rows)
    print(len(rows), "groups;", sum(not r["pages"] for r in rows), "with no page we could open")


def proof(r, index):
    """(address, quote) of the first rater whose quote is in a page we opened, else None."""
    for n in "12":
        u, q = r[f"r{n}_source"].strip(), r[f"r{n}_quote"]
        text = page_text(u, index, W / SPEC["pages"])
        if text and not quote_found(q, text):
            return u, q
    return None


def fate(r, found):
    if r["r1_industry"] != r["r2_industry"]:
        return "split"
    return "unclear" if r["r1_industry"] == "unclear" else "applied" if found else "no page"


def apply():
    index, names = E.read_index(W / SPEC["pages"]), {r["id"]: r for r in read(D / "items.csv")}
    before = {r["funder_id"]: r["industry"] for r in read(W / "data/money/industry/described.csv") if r["decided_by"] and r["industry"] != "unclear"}
    rows = []
    for r in read(D / "rate/agreed.csv") + read(D / "rate/disagreements.csv"):
        found = proof(r, index)
        rows.append({"funder_id": r["id"], "name": names[r["id"]]["name"], "status": (s := fate(r, found)), "industry": r["r1_industry"] if s == "applied" else "",
                     "kind": r["r1_kind"] if r["r1_kind"] == r["r2_kind"] else "", "what": r["r1_what"], "source": found[0] if found else "", "quote": found[1] if found else "",
                     "why_judged": names[r["id"]]["why"], "earlier_label": before.get(r["id"], ""), "r1_industry": r["r1_industry"], "r2_industry": r["r2_industry"], "r2_what": r["r2_what"], "your_judgment": "", "decided_by": "two raters agreeing" if s == "applied" else ""})
    mine = {r["funder_id"]: r for r in read(D / "claude.csv")} if (D / "claude.csv").exists() else {}
    for r in rows:  # claude.csv, no industry: Claude read the page and it is about another group of the same name
        if (c := mine.get(r["funder_id"])) and not c["industry"]:
            r |= {"status": "taken off: " + c["quote"], "industry": "", "decided_by": c["decided_by"]}
    mine = {k: c for k, c in mine.items() if c["industry"]}
    for r in rows:  # splits the user left to Claude: still only with a quote from a page we opened
        if (c := mine.get(r["funder_id"])) and r["status"] != "applied":
            assert not quote_found(c["quote"], page_text(c["source"], index, W / SPEC["pages"])), f"quote not on the page: {c['name']}"
            r |= {"status": "applied"} | {k: c[k] for k in ("industry", "source", "quote", "decided_by")}
    answers = QUEUE.parents[1] / "answers.json"
    ruled = {k: v["value"] for k, v in json.loads(answers.read_text()).items() if v.get("value")} if SECOND and answers.exists() else {}
    for r in rows:  # the user's answers come last
        if v := ruled.get(f"face_{r['funder_id']}"):
            r |= {"status": "unclear" if v == "unclear" else "applied", "industry": "" if v == "unclear" else v, "decided_by": "the user",
                  "what": r["r2_what"] if r["r2_industry"] == v else r["what"]}
    write(D / "labels.csv", list(rows[0]), rows)
    if ruled:  # answered: the questions stay as they were asked
        return print(dict(Counter(r["status"] for r in rows)), "|", len(ruled), "ruled by the user")
    label = {i["id"]: i["name"] for i in json.loads(E.REGISTRY.read_text())["industries"]} | {"unclear": "Unclear"}
    asked = {i["id"] for i in json.loads((W / "data/decide/2026-12-22/queues/5-face-labels.json").read_text())["items"]} if SECOND else set()  # already on the first run's page
    choices = lambda r: [x for x in dict.fromkeys([r["r1_industry"], r["r2_industry"], r["earlier_label"]]) if x and x != "unclear"]
    ask = [r for r in rows if r["status"] != "applied" and not r["status"].startswith("taken off") and f"face_{r['funder_id']}" not in asked and choices(r)]  # with nothing to choose from there is no question: labels.csv lists it
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    QUEUE.write_text(json.dumps({"order": 5, "title": "Face-value labels still open", "stack": True, "about":
        "What each group openly is, not who funds it. Two raters split, could not tell, or had no page to show. "
        + ("" if SECOND else "These replace the section \u201cIndustries the two raters split on\u201d. ") + "Unanswered ones show no industry.", "items": [
            {"id": f"face_{r['funder_id']}", "lines": [
                {"k": "Group", "v": r["name"]}, {"k": "Rater 1", "v": label[r["r1_industry"]], "num": r["what"]}, {"k": "Rater 2", "v": label[r["r2_industry"]], "num": r["r2_what"]},
                *([{"k": "Earlier label", "v": label[r["earlier_label"]], "num": "given under the old rule; taken off the site until you say"}] if r["earlier_label"] else []),
                {"k": "Page", "v": r["quote"] or "no page that settles it"} | ({"url": r["source"]} if r["source"] else {})],
             "options": [{"value": x, "label": label[x]} for x in [*choices(r), "unclear"]]} for r in ask]}, indent=1, ensure_ascii=False))
    print(dict(Counter(r["status"] for r in rows)), "|", len(ask), "to the user")


assert fate({"r1_industry": "guns", "r2_industry": "guns"}, None) == "no page" and fate({"r1_industry": "guns", "r2_industry": "health"}, ("u", "q")) == "split"
assert fate({"r1_industry": "unclear", "r2_industry": "unclear"}, None) == "unclear" and fate({"r1_industry": "guns", "r2_industry": "guns"}, ("u", "q")) == "applied"

if __name__ == "__main__":
    {"registered": registered, "items": items, "urls": urls, "evidence": evidence, "apply": apply}[sys.argv[1]]()
