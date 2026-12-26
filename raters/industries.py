"""What industry each donor openly belongs to, for any government (AGENTS.md, "Label a group by what it openly is"). The same loop each time:

    python3 -I raters/industries.py <government> <step> <name of this run, such as first_2027-01-10>

  registered  registered.csv: committees the register itself lists as a party's or a candidate's, by number or, where the government's load_money.py has registered_names(), by name. By rule, no rater
  items       items.csv: the MOST largest donors with no label (people left out), those never judged first, and work/queries.csv, one or two searches for each
  urls        work/urls.csv: the pages to open. raters/pages.py, then this again, until it says "0 not tried" (four rounds at most)
  evidence    rate/evidence/<donor>.txt from the pages opened, rate/input.csv, method/spec.json. Then raters.py prep, run_claude.py, raters.py final
  final       labels.csv: applied only where both raters agree and a quote is word for word on a page we opened; the rest listed, and splits put on the decision page.
              Read the applied ones: a page can be about another group of the same name. decided.csv (funder_id, industry or blank, source, quote or why, decided_by)
              takes a label off or settles a split, and still needs a quote from a page we opened
  publish     assignments.csv, what the build reads: every run's labels, those the research agreed on, the same words in another order, a donor another government already labelled, the register, and last the business stated in
              the filings (raters/declared_business.py). It says what share of the dollars has an industry: below 90%, go round again under a new run name

Between items and final:
    HOUND="$(uv tool dir)/hound-mcp/bin/python"; RUN=<the run's folder>
    "$HOUND" -I raters/search.py $RUN/work/queries.csv $RUN/searches.jsonl
    "$HOUND" -I raters/pages.py $RUN/work/urls.csv <data/evidence/<government>/pages>
    python3 -I raters/raters.py prep $RUN/method/spec.json . && python3 -I raters/run_claude.py $RUN/method/spec.json 6 haiku && python3 -I raters/raters.py final $RUN/method/spec.json .
Run after build_money.py and build_network.py; after publish run them again. shortcut: Virginia's own assignments.csv is still made by
governments/us-va/normalize/funder_industries.py, which also reads its older runs; move it here when those are judged again."""
import json, re, sqlite3, sys
from collections import Counter
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "raters"), str(W / "build")]
import evidence as E  # noqa: E402
import government as G  # noqa: E402
import ledger as LG  # noqa: E402
from raters import read, write  # noqa: E402
from verify import page_text, quote_found  # noqa: E402

RUN = sys.argv[2] if len(sys.argv) > 2 else ""
I, PAGES = G.data("money") / "industry", G.data("evidence") / "pages"
D = I / RUN
MOST, TWICE = 400, 200_000  # donors judged in a run; dollars above which a donor gets a second search
SPEC = {"kind": "funders", "out": str(D.relative_to(W)), "searches": f"{D.relative_to(W)}/searches.jsonl", "pages": str(PAGES.relative_to(W)), "lead_pages": 3, "pages_per_search": 2, "skip": []}
NOBODY = G.CONFIG.get("names_nobody", "")  # names in the filings that no page can settle
KINDS = ["business", "association", "union", "cause group", "party or candidate group", "government", "other", "unclear"]
COLS = ["funder_id", "industry", "kind", "behind", "decided_by", "basis", "source"]
WORDS = re.compile(r"\b(inc|llc|lp|corp|corporation|incorporated|pac|political action committee|the)\b\.?|[,.]", re.I)
FIRM = re.compile(r"(\s+(co|company|companies|pllc|pc|ltd|pa|plc))+$", re.I)
LONG = {"dist": "distributing", "assn": "association", "assoc": "association", "mgmt": "management", "dev": "development", "med": "medical", "ctr": "center", "natl": "national", "intl": "international", "svcs": "services"}


HERE = {**{a: b for a, b in G.CONFIG.get("place_words", {}).items() if " " not in a and b.lower() == G.NAMES["place"].lower()}, G.NAMES["place"].lower(): ""}
AT_END = re.compile(rf"(.+?)(?:,|\bpac\b|\bpolitical action committee\b)[\s,(]*((?:the )?(?:{'|'.join(map(re.escape, HERE))})\b\.?(?: state)?)[\s)]*(?:\(.*)?", re.I)


def spelled(name):
    """A name as a page would write it: no legal form, common abbreviations written out, and the place first where a register puts it last ("Bankers PAC, Maryland")."""
    if m := AT_END.fullmatch(name):
        name = f"{m[2]} {m[1]}"
    name = re.sub(r",?\s+political( a\w*( c\w*)?)?$", "", re.sub(r"\(.*?\)", " ", name), flags=re.I)  # "Political Action Commi", cut short in the filings
    name = " ".join(G.NAMES["place"] if HERE.get(w.lower().strip(".")) else w for w in name.split())
    plain = FIRM.sub("", " ".join(WORDS.sub(" ", name).split()))
    return " ".join("District" if w.lower() == "dist" and "council" in plain.lower() else LONG[w.lower()].capitalize() if w.lower() in LONG else w for w in plain.split())


_p = G.NAMES["place"]
assert spelled(f"Bankers PAC, {_p}") == f"{_p} Bankers" == spelled(f"Bankers PAC, {_p} (B-PAC)") == spelled(f"{_p} Bankers Political Action Commi") and spelled("Lee, Ann and Sons LLC") == "Lee Ann and Sons"
assert spelled("Virginia Eagle Dist. Co.") == "Virginia Eagle Distributing" and spelled("Laborers Dist. Council Trust 2") == "Laborers District Council Trust 2"


def givers(con):
    """[(donor id, dollars to politicians, a name)] of every donor that is not a person, largest first."""
    return con.execute("""SELECT g.funder_id, sum(g.amount), coalesce((SELECT name FROM network_node n WHERE n.funder_id = g.funder_id AND n.id = g.funder_id), (SELECT name FROM network_node n WHERE n.funder_id = g.funder_id), (SELECT name FROM names WHERE id = f.id AND valid_to IS NULL), f.id)
        FROM contribution g JOIN funder f ON f.id = g.funder_id WHERE f.kind <> 'individual' GROUP BY 1 ORDER BY 2 DESC, 1""").fetchall()


GOAL = 0.9  # of the dollars politicians got from donors that are not people (the user, 2026-12-24)


def covered(gave, labelled):
    """What share of the dollars has an industry, and whether another run is due. gave: givers()."""
    total, have = sum(x for _, x, _ in gave), sum(x for k, x, _ in gave if k in labelled)
    share = have / total if total else 1
    return f"{100 * share:.1f}% of the dollars from organisations and committees has an industry" + ("" if share >= GOAL else f": below {GOAL:.0%}, so run the loop again under a new name")


assert covered([("a", 90, ""), ("b", 10, "")], {"a"}).endswith("industry") and "again" in covered([("a", 89, ""), ("b", 11, "")], {"a"})


def register(con):
    """{donor id: (code, type)} of donors that are committees with a registration number, when every one of theirs is a party's, a candidate's or an inaugural's."""
    held = {}
    for f, code, t in con.execute("SELECT funder_id, code, ctype FROM network_node WHERE kind = 'committee' AND code <> '' AND funder_id <> '' ORDER BY code"):
        held.setdefault(f, []).append((code, t))
    return {f: rows[-1] for f, rows in held.items() if {t for _, t in rows} <= {"party", "candidate", "inaugural"}}


def words(name):
    """The words of a name in any order, those that say nothing left out: a register writes "Friends of Ann Lee" as "Lee, Ann Friends of"."""
    return tuple(sorted(w for w in re.findall(r"[a-z0-9]+", name.lower().replace("'", "")) if w not in ("the", "of", "and", "for", "to", "inc")))


assert words("Lee, Ann Friends of") == words("Friends of Ann Lee")


def registered_by_name(con, reg):
    """[(donor id, dollars, name, code, type)] of donors we hold no registration number for, whose name in any order is that of candidates' or parties' registered committees and of no other
    committee. load_money.registered_names() gives (name, code, type) of every committee of the register; without it, none."""
    import declared_business  # here only: it needs the government's load_money.py
    named = {}
    for name, code, t in getattr(declared_business.load_money, "registered_names", lambda: ())():
        named.setdefault(words(name), []).append((code, t))
    hits = [(k, x, n, named.get(words(n), [])) for k, x, n in givers(con) if k not in reg]
    return [(k, x, n, *found[0]) for k, x, n, found in hits if found and {t for _, t in found} <= {"party", "candidate", "inaugural"}]


def database():
    return sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)


def registered():
    con = database()
    reg = register(con)
    rows = [{"funder_id": k, "name": n, "code": reg[k][0], "type": reg[k][1], "dollars": round(x)} for k, x, n in givers(con) if k in reg]
    rows += [{"funder_id": k, "name": n, "code": code, "type": t, "dollars": round(x)} for k, x, n, code, t in registered_by_name(con, reg)]
    write(D / "registered.csv", ["funder_id", "name", "code", "type", "dollars"], rows)
    print(len(rows), "labelled by the register,", sum(r["dollars"] for r in rows), "dollars")


def items():
    con = database()
    has = {*published(), *register(con)}
    seen = {(r["entity"], r["query"]) for f in I.glob("*/work/queries.csv") if f.parents[1] != D for r in read(f)}
    ask = lambda n, said="": " ".join(dict.fromkeys([n, *([said] if said else []), *([] if G.NAMES["place"].lower() in n.lower() else [G.NAMES["place"]])]))
    import declared_business  # here only: it needs the government's load_money.py
    says = declared_business.stated(con)
    rows, asked = [], []
    todo = [(k, x, name, next((p for p, _ in says.get(k, Counter()).most_common() if p != name.lower()), "")) for k, x, name in givers(con)  # "food service" finds the restaurant; "political donor" finds lists of donors
            if k not in has and not (NOBODY and re.search(NOBODY, name))]
    tried = {k for k, _, name, said in todo if (k, ask(spelled(name), said)) in seen}  # the same search in an earlier run, or in one still being judged: those come last
    for k, x, name, said in sorted(todo, key=lambda t: t[0] in tried)[:MOST]:
        full = spelled(name)
        terms = "|".join(dict.fromkeys(t for t in (" ".join(WORDS.sub(" ", name).split()), full, re.sub(r" (and|&) ", " ", full)) if t))
        rows.append({"id": k, "name": name, "what": f"gave to campaigns in {G.NAMES['place']}" + (f"; the filings call its business: {said}" if said else ""), "terms": terms, "why": "tried before with no clear answer" if k in tried else "never judged"})
        asked += [{"entity": k, "blank": "who", "query": q, "terms": terms} for q in (ask(full, said), f"{full} about")[:2 if x >= TWICE else 1]]
    write(D / "items.csv", ["id", "name", "what", "terms", "why"], rows)
    write(D / "work/queries.csv", E.QUERY_COLS, asked)
    (D / "leads.json").write_text(json.dumps({r["id"]: {"urls": []} for r in rows}, indent=1))
    print(len(rows), "donors:", dict(Counter(r["why"] for r in rows)), "|", len(asked), "searches")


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
        ok = [u for u in pages(run, k) if page_text(u, run.index, PAGES)]  # a page read on another machine is in the index without its text
        mine = [u for u in ok if E.names_it({"title": page_text(u, run.index, PAGES), "snippet": "", "url": u}, "|".join(run.terms(k)))][:5]
        seen = {r["url"]: r for x in run.by_entity[k] for r in x["results"] if r["url"] not in mine}
        text = "\n".join([f"NAME IN THE FILINGS: {i['name']}", f"It {i['what']} (a lead, not a source)." if "business:" in i["what"] else "", "", "### PAGES WE OPENED", *[E.show_page(run, u, run.terms(k), 5000) for u in mine], "",
                          "### SEARCH PREVIEWS ONLY: leads, never a source", *[f"- {r['title']} | {r['url']} | {r['snippet'][:240]}" for r in list(seen.values())[:10]]])
        p = D / f"rate/evidence/{k}.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text + "\n", encoding="utf-8")
        rows.append({"id": k, "name": i["name"], "evidence": str(p), "pages": len(mine)})
    write(D / "rate/input.csv", ["id", "name", "evidence"], rows)
    method = D / "method/rater_prompt.md"
    if not method.exists():
        method.parent.mkdir(parents=True, exist_ok=True)
        method.write_text((W / "raters/prompts/industries.md").read_text().replace("{place}", G.NAMES["place"]))
    of = lambda p: str(p.relative_to(W))
    (D / "method/spec.json").write_text(json.dumps({"name": f"{G.ID}-{RUN}", "input": of(D / "rate/input.csv"), "id": "id", "show": ["name", "evidence"], "prompt": of(method), "raters": 2, "batches": max(1, -(-len(rows) // 8)),
        "fields": {"industry": [*labels(), "unclear"], "kind": KINDS}, "agree_on": ["industry"], "free": ["what", "source", "quote"], "out": of(D / "rate"), "tools": "Read,Write"}, indent=1))
    print(len(rows), "donors;", sum(not r["pages"] for r in rows), "with no page we could open. Next: raters.py on", of(D / "method/spec.json"))


def labels():
    """{id: name} of the shared list's industries in force."""
    return {i["id"]: i["name"] for i in json.loads(E.REGISTRY.read_text())["industries"] if i["status"] != "merged"}


def proof(r, index):
    """(address, quote) of the first rater whose quote is in a page we opened, else None."""
    for n in "12":
        u, q = r[f"r{n}_source"].strip(), r[f"r{n}_quote"]
        text = page_text(u, index, PAGES)
        if text and not E.CONTACT.search(u) and not quote_found(q, text):  # a directory that writes a phone number into its address cannot be linked
            return u, q
    return None


def fate(r, found):
    if r["r1_industry"] != r["r2_industry"]:
        return "split"
    return "unclear" if r["r1_industry"] == "unclear" else "applied" if found else "no page"


assert fate({"r1_industry": "guns", "r2_industry": "guns"}, None) == "no page" and fate({"r1_industry": "guns", "r2_industry": "health"}, ("u", "q")) == "split"
assert fate({"r1_industry": "unclear", "r2_industry": "unclear"}, None) == "unclear" and fate({"r1_industry": "guns", "r2_industry": "guns"}, ("u", "q")) == "applied"


def ruled(rows, answers):
    """The user's answers over the raters', "face_<donor>": an industry, or "unclear", which takes the label away."""
    for r in rows:
        if v := answers.get(f"face_{r['funder_id']}", {}).get("value"):
            r |= {"status": "unclear" if v == "unclear" else "applied", "industry": "" if v == "unclear" else v, "decided_by": "the user"}
    return rows


assert ruled([{"funder_id": "a", "status": "split"}], {"face_a": {"value": "guns"}})[0] == {"funder_id": "a", "status": "applied", "industry": "guns", "decided_by": "the user"}


def final():
    index, asked = E.read_index(PAGES), {r["id"]: r for r in read(D / "items.csv")}
    rows = []
    for r in read(D / "rate/agreed.csv") + read(D / "rate/disagreements.csv"):
        found = proof(r, index)
        s = fate(r, found)
        rows.append({"funder_id": r["id"], "name": asked[r["id"]]["name"], "status": s, "industry": r["r1_industry"] if s == "applied" else "", "kind": r["r1_kind"] if r["r1_kind"] == r["r2_kind"] else "",
                     "what": r["r1_what"], "source": found[0] if found else "", "quote": found[1] if found else "", "r1_industry": r["r1_industry"], "r2_industry": r["r2_industry"], "r2_what": r["r2_what"],
                     "your_judgment": "", "decided_by": "two raters agreeing" if s == "applied" else ""})
    by_hand = {r["funder_id"]: r for r in (read(D / "decided.csv") if (D / "decided.csv").exists() else [])}
    for r in rows:
        if c := by_hand.get(r["funder_id"]):
            assert not c["industry"] or not quote_found(c["quote"], page_text(c["source"], index, PAGES)), f"quote not on the page: {r['name']}"
            r |= {"status": "applied" if c["industry"] else "taken off: " + c["quote"]} | {k: c[k] for k in ("industry", "source", "quote", "decided_by")}
    answers = D / "decide/answers.json"
    ruled(rows, json.loads(answers.read_text()) if answers.exists() else {})
    write(D / "labels.csv", list(rows[0]), rows)
    name = {**labels(), "unclear": "Unclear"}
    ask = [r for r in rows if r["status"] == "split" or r["status"] == "no page"]
    if not answers.exists():  # once answered, the questions stay as they were asked
        q = D / "decide/queues/1-industries.json"
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(json.dumps({"order": 1, "title": "What some donors openly are", "stack": True, "about": "What each group openly is, not who funds it. Two raters split, or had no page to show. Unanswered ones show no industry.", "items": [
            {"id": f"face_{r['funder_id']}", "lines": [{"k": "Group", "v": r["name"]}, {"k": "Rater 1", "v": name[r["r1_industry"]], "num": r["what"]}, {"k": "Rater 2", "v": name[r["r2_industry"]], "num": r["r2_what"]},
                {"k": "Page", "v": r["quote"] or "no page that settles it"} | ({"url": r["source"]} if r["source"] else {})],
             "options": [{"value": x, "label": name[x]} for x in dict.fromkeys([r["r1_industry"], r["r2_industry"], "unclear"])]} for r in ask]}, indent=1, ensure_ascii=False))
    print(dict(Counter(r["status"] for r in rows)), "|", len(ask), "for the user, in", (D / "decide").relative_to(W))


def with_merged(out, root):
    """A label given under one spelling holds for every id the ledger joined to it. root: {id: its group}."""
    of = {}
    for k, r in out.items():
        of.setdefault(root.get(k, k), r)
    return {k: of[g] | {"funder_id": k} for k, g in root.items() if g in of} | out


assert with_merged({"a": {"funder_id": "a", "industry": "guns"}}, {"a": "a", "b": "a", "c": "c"}) == {x: {"funder_id": x, "industry": "guns"} for x in "ab"}


def published():
    """{donor id: its row of assignments.csv}. The first that has a label gives it: this government's runs, newest first; another government's; the register; the filings."""
    out = {}
    for f in sorted(I.glob("*/labels.csv"), key=lambda f: f.parent.name[-10:], reverse=True):
        for r in read(f):
            if r["status"] == "applied":
                out.setdefault(r["funder_id"], {**{c: r.get(c, "") for c in COLS}, "behind": r["what"], "basis": str(f.relative_to(W))})
    f = G.data("evidence") / "funders/published.json"  # the research: its writer and its blind checker named the same industry, and a page says who the group is
    for k, v in (json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}).items():
        page = next((c for c in v["who"] if c["url"].startswith("http")), None)
        if v["industry"] and v["industry"] != "unclear" and page:
            out.setdefault(k, dict(zip(COLS, (k, v["industry"], "", page["text"], "one writer and one blind checker", str(f.relative_to(W)), page["url"]))))
    for g in G.HELD:  # a donor's id is the same in every government, and so is what it openly is
        f = G.data("money", g) / "industry/assignments.csv"
        for r in read(f) if g != G.ID and f.exists() else []:
            if not r["decided_by"].startswith("by rule") and not r["basis"].endswith("industry/assignments.csv") and not E.CONTACT.search(r["source"]):  # a copy of a third government's, or of ours that was taken off since
                out.setdefault(r["funder_id"], r | {"basis": str(f.relative_to(W))})
    for f in I.glob("*/registered.csv"):
        for r in read(f):
            what = {"party": "A party's committee", "inaugural": "An inaugural committee"}.get(r["type"], "A candidate's committee")
            out.setdefault(r["funder_id"], dict(zip(COLS, (r["funder_id"], "party-candidate", "party or candidate group", f"{what}, registered as {r['code']}", "by rule: the register of committees", str(f.relative_to(W)), G.NAMES["money"]["gifts"]))))
    out = with_merged(out, LG.groups(LG.load(LG.path(W)), "funder"))
    names = {k: " ".join(HERE.get(w, w) or G.NAMES["place"] for w in words(n)).lower() for k, _, n in givers(database())}
    return with_merged(out, {k: n for k, n in names.items() if len(n.split()) > 2})  # "Bankers PAC, Maryland" is what "Maryland Bankers PAC" is


def publish():
    out = published()
    left_open = {r["funder_id"] for f in I.glob("*/labels.csv") for r in read(f) if r["status"] == "unclear" and r["decided_by"] == "the user"}
    for f in I.glob("*/declared.csv"):
        for r in read(f):
            if r["funder_id"] not in left_open:
                out.setdefault(r["funder_id"], dict(zip(COLS, (r["funder_id"], r["industry"], "", "", "by rule: the business stated in the filings", str(f.relative_to(W)), G.NAMES["money"]["gifts"]))))
    write(I / "assignments.csv", COLS, list(out.values()))
    print(len(out), "labels:", dict(Counter(r["decided_by"] for r in out.values())))
    print(covered(givers(database()), {k for k, r in out.items() if r["industry"]}))


if __name__ == "__main__":
    own = G.HOME / "normalize/funder_industries.py"
    if sys.argv[1] == "publish" and own.exists():
        raise SystemExit(f"this government's labels are published by {own.relative_to(W)}")
    if sys.argv[1] != "publish" and not re.search(r"\d{4}-\d\d-\d\d$", RUN):
        raise SystemExit("give the run a name that ends with its date, such as first_2027-01-10: the newest run's label is the one in force")
    G.run_step({"registered": registered, "items": items, "urls": urls, "evidence": evidence, "final": final, "publish": publish})
