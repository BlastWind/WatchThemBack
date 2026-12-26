"""Joining the names of organisations (AGENTS.md, 2026-12-22): same, related or different.

    python3 -I raters/join_names.py <government> evidence   what the filings say -> join_names/{pairs,rule_merges}.csv
    python3 -I raters/join_names.py <government> rules      only the merges the user's rules settle, to the ledger (settle does it too)
    python3 -I raters/join_names.py <government> queries    the pairs that need a web page -> work/queries.csv (raters/search.py)
    python3 -I raters/join_names.py <government> urls       the pages to open -> work/urls.csv (raters/pages.py)
    python3 -I raters/join_names.py <government> items      what the raters read -> items.csv, blind.csv (raters/raters.py prep)
    python3 -I raters/join_names.py <government> settle     rulings to the ledger, the rest to the decision page
    python3 -I raters/join_names.py <government> closed     committees that were closed or idle when the gifts were made -> closed.csv, and the open questions say so
    python3 -I raters/join_names.py <government> apply      the user's answers on the decision page -> the ledger and the families
Reads the filings and the government's database; writes no table. The method and its weak points: data/money/join_names/METHOD.md.
"""
import csv, datetime, json, os, sqlite3, sys
from collections import Counter, defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "raters"), str(W / "build")]
import build_network as N, build_money as B, government as G, names as L, ledger as LG, evidence as E, funder_second_pass as F  # noqa: E402
from pages import read_index  # noqa: E402
from search import no_contacts, read_log  # noqa: E402

OUT, CF = G.data("money") / "join_names", f"{G.PREFIX}-cf-"  # a committee's id: CF + its code
RULE = "the user's rule of 2026-12-22: names alike once abbreviations are spelled out are one entity"
ORDER = "the user's rule of 2026-12-26: the same words in another order are one donor"
LOWEST, MOST = 5000, 250
OWN = G.CONFIG.get("names_asked_from")  # set where the filings are a parent's: ask only about donors who gave this government's politicians this much
TWO_DONORS = "two donor names: "
F.GENERIC.update(w for x in L.PLACE.items() for y in x for w in y.split())


def one_by_rule(a, b):
    """'' if the abbreviation rule makes a and b one entity, else what stops it. Each: {forms: names with every abbreviation
    spelled out, individual, codes: registered committees it is, paid: ids it paid}, id. The same words in another order are the same name, but for a person's."""
    if a["individual"] or b["individual"]:
        return "a person"
    if not a["forms"] & b["forms"]:
        a, b = ({**x, "forms": {L.any_order(f) for f in x["forms"]}} for x in (a, b))
        if not a["forms"] & b["forms"]:
            return "the names differ"
        if a["person"] or b["person"]:
            return "the same words in another order, and they read as a person's name"
    if a["codes"] and b["codes"] and a["codes"] != b["codes"]:
        return "registered as separate committees"
    if b["id"] in a["paid"] or a["id"] in b["paid"]:
        return "one paid the other"
    if b["codes"] and b["id"].startswith(CF) and {f for f in a["forms"] if " ".join(w for w in f.split() if w != "pac") not in b["forms"]} - b["forms"]:
        return "also filed under a name that is not the committee's"  # the group behind a PAC shares its id with the PAC's short name
    return ""


def entity(i, forms, codes=(), paid=(), individual=False, person=False):
    return {"id": i, "forms": {f for f in forms if f and "removed" not in f.split()},  # a name we redacted (an address) is no name
             "codes": set(codes), "paid": set(paid), "individual": individual, "person": person}  # person: filed as an organisation, reads as a person's name


full = lambda name: L.spelled_out(N.exact(name))
_a, _b = entity("a", [full("State Beer Assn PAC")]), entity("b", [full("State Beer Association PAC")], ["C1"])
assert one_by_rule(_a, _b) == "" and one_by_rule(entity("a", [full("State Beer Assn")]), _b) == "the names differ"  # the PAC is not the group behind it
assert one_by_rule(_a | {"codes": {"C2"}}, _b) == "registered as separate committees" and one_by_rule(_a | {"individual": True}, _b) == "a person"
assert one_by_rule(entity("a", [full("State Beer Assn PAC"), full("State Beer Assn")]), _b | {"id": CF + "C1"}).startswith("also filed")
assert one_by_rule(entity("a", ["removed"]), entity("b", ["removed"])) == "the names differ"
_c, _d = entity("a", [full("Friends of Jane Doe")]), entity("b", [full("Doe, Jane Friends of")], ["C1"])
assert one_by_rule(_c, _d) == "" and one_by_rule(_c | {"codes": {"C2"}}, _d) == "registered as separate committees" and one_by_rule(_c | {"paid": {"b"}}, _d) == "one paid the other"
assert one_by_rule(entity("a", ["henry james"], person=True), entity("b", ["james henry"], person=True)).endswith("a person's name") and one_by_rule(entity("a", ["henry james"], person=True), entity("b", ["henry james"], person=True)) == ""
assert one_by_rule(_a | {"paid": {"b"}}, _b) == one_by_rule(_a, _b | {"paid": {"a"}}) == "one paid the other"


def evidence():
    m, con = Counter(), sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
    reports, last_day, gifts, paid = N.load(m)
    names, latest = defaultdict(set), {}
    for r in reports:
        names[N.exact(r["CommitteeName"])].add(r["CommitteeCode"])
        latest[r["CommitteeCode"]] = max(latest.get(r["CommitteeCode"], r), r, key=lambda x: int(x["ReportId"]))
    names.pop("", None)
    name_of = {c: " ".join(L.CONTACT.sub("[removed]", r["CommitteeName"]).split()) for c, r in latest.items()}
    N.funder_ids(gifts, con, m, False)
    held, extra = N.settled(latest)[0], OUT / "extra_pairs.csv"
    N.tie_all(gifts, names, {d: c.removeprefix(CF) for (d, c), rel in held.items() if rel == "same"}, m)
    for d in paid:
        d["to"] = N.tie(d["raw"], d["key"][0] == "i", d["rep"]["CommitteeCode"], names)
    asked = [r for r in N.possible(gifts, paid, names, name_of, held, m) if N.FLAGGED not in r["why_listed"]]

    donors, into = defaultdict(list), defaultdict(list)
    for a in gifts:
        if a["fid"] != N.SMALL and a["key"][0] == "o":
            donors[a["donor"]].append(a)
        into[a["rep"]["CommitteeCode"]].append(a)
    pays = defaultdict(list)  # what each committee says it paid, by the payee's name as a donor's name is grouped
    for d in paid:
        if d["key"][0] == "o":
            pays[(d["rep"]["CommitteeCode"], d["key"][1])].append(d)
    first = defaultdict(set)  # a given name: the first word of the names of at least ten people who gave
    for a in gifts:
        if a["key"][0] == "i" and len(w := a["key"][1].split()) > 1:
            first[w[0]].add(w[-1])
    given = {n for n, lasts in first.items() if len(lasts) >= 10} - {w for p in (*L.PLACE, *L.PLACE.values()) for w in p.split()}
    ent = {d: entity(d, {full(a["raw"]) for a in rows if not a["code"]} or {full(a["raw"]) for a in rows}, {a["code"] for a in rows if a["code"]}, {CF + a["rep"]["CommitteeCode"] for a in rows},
                     person=any(L.reads_as_person(full(a["raw"]), given) for a in rows))
           for d, rows in donors.items()}
    group = {a["donor"]: a["fid"] for a in gifts if a["donor"]}

    group_gave = Counter()  # (group, committee): payments by any name already in the donor's group
    for a in gifts:
        if a["donor"] and not a["code"]:
            group_gave[(a["fid"], a["rep"]["CommitteeCode"])] += a["amount"]
    fits = Counter(r["donor_id"] for r in asked if r["why_listed"] in (N.SPELLED, N.ORDERED))
    is_of = {r["donor_id"]: r["committee_code"] for r in asked if r["why_listed"] in (N.SPELLED, N.ORDERED)}  # names that are a committee's own

    gave = dict(con.execute("SELECT donor_id, SUM(amount) FROM contribution GROUP BY 1"))  # to this government's politicians
    ours = lambda *ids: OWN is None or any(gave.get(i, 0) >= OWN for i in ids)

    # ---- the rule, donor with donor and donor with committee
    merges, stopped = [], []
    def rule(kind, a, b, name_a, name_b, dollars):
        if OWN is not None and not {a["id"], b["id"]} & set(gave):
            return
        why = one_by_rule(a, b)
        if not why and any(group_gave[(group.get(x), is_of.get(y) or y.removeprefix(CF))] for x, y in ((a["id"], b["id"]), (b["id"], a["id"]))):
            why = "a name in the same group paid the committee the other name belongs to"
        (stopped if why else merges).append({"rule": "" if a["forms"] & b["forms"] else "order", "kind": kind, "id_a": a["id"], "id_b": b["id"], "name_a": name_a, "name_b": name_b, "dollars": dollars, "stopped_by": why})
    most = lambda rows: L.by_count(Counter(a["raw"] for a in rows))[0][0]
    ruled = {frozenset(p) for p, r in LG.current(LG.load(LG.path(W)), "funder").items() if r["relation"] == "different"}
    same_form = defaultdict(set)
    for d, e in ent.items():
        for f in sorted(e["forms"]):
            same_form[f].add(d)
            same_form["any order", L.any_order(f)].add(d)
    seen = set()
    for ids in same_form.values():
        big = sorted(ids, key=lambda d: (-N.money(donors[d]), d))
        for d in big[1:]:
            if group[d] == group[big[0]] or frozenset((d, big[0])) in ruled or (d, big[0]) in seen:
                continue
            seen.add((d, big[0]))
            rule("funder", ent[d], ent[big[0]], most(donors[d]), most(donors[big[0]]), N.money(donors[d]))
    for r in asked:
        if r["why_listed"] in (N.SPELLED, N.ORDERED) and fits[r["donor_id"]] == 1:
            c = r["committee_code"]
            back = {r["donor_id"]} if any(p for f in {a["key"][1] for a in donors[r["donor_id"]]} for p in pays[(c, f)]) else set()
            rule("committee", ent[r["donor_id"]], entity(CF + c, [L.spelled_out(n) for n, cs in names.items() if c in cs], [c], back), r["donor_name"], r["committee_name"], r["dollars"])
    same = [(x["id_a"], x["id_b"]) for e in ("funder", "committee") for x in LG.current(N.rulings(), e).values() if x["relation"] == "same"]
    merges, more = unchained(merges, stopped, same + [(d, CF + c) for d, e in ent.items() for c in e["codes"]])
    stopped += more
    settled = {(x["id_a"], x["id_b"]) for x in merges}
    B.write_csv(OUT / "rule_merges.csv", ["kind", "id_a", "name_a", "id_b", "name_b", "dollars", "rule", "stopped_by"], merges + stopped)

    # ---- the other pairs, with what the filings say about each
    usd, rows = lambda x: f"${x:,.0f}", []
    for r in asked:
        d, c = r["donor_id"], r["committee_code"]
        if not ours(d) or OWN is None and r["dollars"] < LOWEST or len(rows) == MOST or (d, CF + c) in settled:
            continue
        mine = [a for a in donors[d] if not a["code"]]  # the spellings already tied to a committee are not in question
        to_it, back = [a for a in mine if a["rep"]["CommitteeCode"] == c], [p for f in {a["key"][1] for a in mine} for p in pays[(c, f)]]
        given = Counter()
        for a in into[c]:
            given["(people, together)" if a["key"][0] == "i" else a["raw"]] += a["amount"]
        other = sorted({f"{name_of[x]} ({x})" for a in mine for x in names.get(N.exact(a["raw"]), ()) if x != c})
        rep = latest[c]
        first = max((a for a in mine if a["rep"]["CommitteeCode"] != c), key=lambda a: a["amount"])
        said = [f"The committee's own reports list {r['gifts_the_committee_also_reports_paying']} of these {r['gifts']} gifts as payments it made ({usd(r['dollars_it_also_reports_paying'])} of {usd(r['dollars'])}).",
                f"This donor name gave the committee itself {usd(N.money(to_it))} in {len(to_it)} gifts." if to_it else "This donor name gave nothing to the committee itself.",
                f"The committee reports paying this name {usd(N.money(back))}." if back else "",
                "The donor name is itself that of another registered committee: " + "; ".join(other) + "." if other else "",
                f"The committee is a {rep['CommitteeType']} committee" + (f" of the candidate {' '.join(rep['CandidateName'].split())}" if rep["CandidateName"].strip() else "") + ".",
                "Its largest givers: " + "; ".join(f"{n} {usd(x)}" for n, x in given.most_common(4)) + "." if given else "It lists no givers in the years loaded.",
                "The donor name's other spellings: " + "; ".join(n for n, _ in L.by_count(Counter(a["raw"] for a in mine))[1:5]) + "." if len({a["raw"] for a in mine}) > 1 else "",
                f"The donor name's gifts run {min(a['date'] for a in mine)} to {max(a['date'] for a in mine)}."]
        rows.append({"pair": f"{d}_{c}", **{k: r[k] for k in ("donor_id", "donor_name", "committee_code", "committee_name", "gifts", "dollars", "why_listed")},
                     "confirmed": r["gifts_the_committee_also_reports_paying"], "gave_to_it": N.money(to_it), "paid_back": N.money(back), "group_gave": round(group_gave[(group.get(d), c)], 2), "filings": " ".join(x for x in said if x),
                     "filing_url": B.S.REPORT + (max(to_it, key=lambda a: a["amount"]) if to_it else first)["ReportId"], "committee_url": B.S.REPORT + rep["ReportId"], "other_id": "", "apart": 0})
    rows += two_donors(gave, donors, paid, group, name_of, settled, read(extra) if extra.exists() else []) if OWN is not None else []
    B.write_csv(OUT / "pairs.csv", list(rows[0]) if rows else ["pair", "donor_id", "donor_name", "committee_code", "committee_name", "gifts", "why_listed", "confirmed", "filings"], rows)
    print(f"rule: {len(merges)} merges, {len(stopped)} stopped; {len(rows)} other pairs")


def two_donors(gave, donors, paid, group, name_of, settled, extra):
    """Pairs of donors' names that may be one group, in the form of the other pairs; the second name's id stands in other_id. Listed when the spellings are close
    (build_money.py's own list) or one name's distinctive words are all in the other's; extra_pairs.csv, in the same columns, adds pairs seen by eye."""
    who, usd = {}, lambda x: f"${x:,.0f}"
    for d in gave:
        if d in donors:
            raws = L.by_count(Counter(a["raw"] for a in donors[d]))
            who[d] = {"name": raws[0][0], "raws": [n for n, _ in raws], "cores": {F.core(n) for n, _ in raws} - {()}, "codes": {a["code"] for a in donors[d] if a["code"]}}
    kin = LG.families(N.rulings())
    done = {frozenset(p) for p in [*LG.current(N.rulings(), "funder"), *settled]}
    near = {(r["funder_a_id"], r["funder_b_id"]): r["why_listed"] for r in read(B.OUT / "possible_same_funder.csv") + extra}
    pays, out = defaultdict(list), []
    for p in paid:
        pays[(p["rep"]["CommitteeCode"], p["to"])].append(p)
    big = sorted(who, key=lambda d: (-gave[d], d))
    for n, a in enumerate(big):
        for b in big[n + 1:]:
            why = near.get((a, b)) or near.get((b, a)) or next((w for x in who[a]["cores"] for y in who[b]["cores"] if (w := F.worth_a_look(x, y))), "")
            if not why or gave[a] < OWN or group.get(a) == group.get(b) or frozenset((a, b)) in done or kin.get(a) and kin.get(a) == kin.get(b):
                continue
            said, ids = [], lambda i: {CF + c for c in who[i]["codes"]}
            for x, y in ((a, b), (b, a)):
                rows, w = donors[x], who[x]
                to = L.by_count(Counter(a_["rep"]["CommitteeName"].strip() for a_ in rows))[:4]
                said.append(f"\"{w['name']}\": {len(rows)} gifts, {usd(N.money(rows))}, {min(a_['date'] for a_ in rows)} to {max(a_['date'] for a_ in rows)}, most often to {'; '.join(t for t, _ in to)}."
                            + (f" Also written {'; '.join(w['raws'][1:5])}." if w["raws"][1:] else "")
                            + (f" It is the registered committee {'; '.join(f'{name_of[c]} ({c})' for c in sorted(w['codes']))}." if w["codes"] else " No committee is registered under this name."))
                for c in sorted(w["codes"] - who[y]["codes"]):
                    by = defaultdict(list)
                    for a_ in donors[y]:
                        by[a_["rep"]["CommitteeCode"]].append(a_)
                    said.append(f"The reports of {name_of[c]} list {sum(len(N.pair_up(xs, pays[(c, t)])) for t, xs in by.items())} of the {len(donors[y])} gifts under \"{who[y]['name']}\" as payments it made.")
            both = {a_["rep"]["CommitteeCode"] for a_ in donors[a]} & {a_["rep"]["CommitteeCode"] for a_ in donors[b]}
            said.append(f"{len(both)} committees list gifts under both names.")
            paid_it = sum(N.money([a_ for a_ in donors[x] if CF + a_["rep"]["CommitteeCode"] in ids(y)]) for x, y in ((a, b), (b, a)))
            first = lambda i: B.S.REPORT + max(donors[i], key=lambda a_: a_["amount"])["ReportId"]
            out.append({"pair": f"{a}_{b}", "donor_id": a, "donor_name": who[a]["name"], "committee_code": "", "committee_name": who[b]["name"], "gifts": len(donors[b]), "dollars": round(gave[b], 2),
                        "why_listed": TWO_DONORS + why, "confirmed": 0, "gave_to_it": paid_it, "paid_back": 0, "group_gave": 0, "filings": " ".join(said), "filing_url": first(a), "committee_url": first(b),
                        "other_id": b, "apart": int(bool(who[a]["codes"] and who[b]["codes"] and who[a]["codes"] != who[b]["codes"]))})
    return out


def second(r):
    """The id of a pair's second name: a registered committee, or another donor."""
    assert r.get("other_id") or r["committee_code"], f"no id for {r['committee_name']}"
    return r.get("other_id") or CF + r["committee_code"]


LOG, PAGES = OUT / "searches.jsonl", G.data("evidence") / "pages"  # the pages every evidence run shares
SKIP = E.SKIP + tuple(G.CONFIG.get("skip_pages", ()))  # the government's own filing sites: the filings are already read


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def needs_page(r):
    """The filings do not settle it: fewer than half the gifts are in the committee's own reports, it is not simply a group
    and its PAC, and no candidate's name says whose committee it is. Two donors' names: unless one is a slip in typing the other."""
    if r.get("other_id"):
        return "similar spelling" not in r["why_listed"]
    return int(r["confirmed"]) < int(r["gifts"]) / 2 and r["why_listed"] != "same name apart from the word PAC" and "of the candidate" not in r["filings"]


def queries():
    rows = [{"entity": r["pair"], "blank": "who", "query": f"{r['donor_name']} {r['committee_name']} {G.NAMES['place']}"[:200].replace("Political Action Committee", "PAC"),
             "terms": f"{r['donor_name']}|{r['committee_name']}"} for r in read(OUT / "pairs.csv") if needs_page(r)]
    (OUT / "work").mkdir(exist_ok=True)
    B.write_csv(OUT / "work/queries.csv", E.QUERY_COLS, rows)
    print(len(rows), "queries")


def picked(index):
    """{pair: its two best pages}: those that name either side first, a refused page passed over."""
    out = {}
    for x in read_log(LOG):
        out[x["entity"]] = E.pick([r["url"] for r in sorted(x["results"], key=lambda r: not r["named"])], index, SKIP, 2, set())
    return out


def urls():
    index = read_index(PAGES)
    left = sorted({u for us in picked(index).values() for u in us if u not in index})
    B.write_csv(OUT / "work/urls.csv", ["url"], [[u] for u in left])
    print(len(left), "not tried")


def items():
    """What a rater sees of a pair: the two names, what the filings say, and passages from pages, each with its address."""
    index, logs = read_index(PAGES), {x["entity"]: x for x in read_log(LOG)}
    pages, known = picked(index), json.loads(checked.read_text()) if (checked := G.data("evidence") / "funders/published.json").exists() else {}
    rows = []
    for r in read(OUT / "pairs.csv"):
        web = []
        web += [f"[{c['url']}] {c['text']} (checked earlier)" for b in ("who", "money") for c in known.get(r["donor_id"], {}).get(b, [])]
        for u in pages.get(r["pair"], []):
            if index.get(u, {}).get("status") == "ok":
                text = (PAGES / "text" / index[u]["file"]).read_text(encoding="utf-8")
                web.append(f"[{u}] " + " ".join(E.passages(text, [r["donor_name"], r["committee_name"]], 2000).split()))
        web += [f"[search preview only: {x['url']}] {x['title']}. {x['snippet']}"[:400] for x in logs.get(r["pair"], {}).get("results", []) if x["named"]][:4]
        rows.append({**{k: r[k] for k in ("pair", "donor_name", "committee_name", "why_listed", "filings", "filing_url", "committee_url")},
                     "pages": no_contacts("\n".join(web)) or "(none)"})
    if not rows:
        return print("no pair to judge")
    B.write_csv(OUT / "items.csv", list(rows[0]), rows)
    print(len(rows), "items;", sum(r["pages"] != "(none)" for r in rows), "with a page or a preview")


# ---- what becomes of a pair ------------------------------------------------------------------------------------

DECIDE, FIRST = G.data("name_questions"), G.data("earlier_name_answers") / "answers.json"  # its decision page; answers given before that page, if any
TODAY = datetime.date.today().isoformat()
RATERS = f"two raters agreed (Haiku, blind to each other), {TODAY}"


def shut(first, last, reports):
    """Why the committee cannot have made gifts dated first to last, or ''. reports: [(start, end, final, no activity)], the latest
    version of each. It rules out "same" only: a closed committee may still be an earlier one of the same people."""
    if not first or not reports:
        return ""
    end = max(r[1] for r in reports)
    final = [r[1] for r in reports if r[2]]
    if final and max(final) == end and first > end:
        return f"This committee closed: its final report ends {end}, before the first of these gifts ({first})."
    over = [r for r in reports if r[0] <= last and r[1] >= first]
    if over and all(r[3] for r in over):
        return f"This committee reported no activity in every report we have for the time of these gifts ({first} to {last}); the latest ends {end}."
    return ""


_q = [("2024-01-01", "2024-03-31", False, False), ("2024-04-01", "2024-05-25", True, True)]
assert "closed" in shut("2024-06-13", "2026-08-20", _q) and not shut("2024-05-01", "2026-08-20", _q[:1]) and not shut("2024-03-01", "2024-06-30", _q)
assert "no activity" in shut("2024-05-01", "2024-05-02", _q) and not shut("", "", _q) and not shut("2024-06-13", "2024-07-01", [])
assert not shut("2024-06-13", "2024-07-01", _q + [("2024-06-01", "2024-09-30", False, False)])  # it filed again after a "final" report


def closed():
    """Every pair the check rules out as "same" -> closed.csv; settle never merges them, and the questions not yet answered show why."""
    pairs = read(OUT / "pairs.csv")
    if not hasattr(B.S, "filed_for"):
        return print("load_money.py has no filed_for: no pair is ruled out by a closed committee")
    pairs = [r for r in pairs if r["committee_code"]]
    reports = B.S.filed_for({r["committee_code"] for r in pairs})
    con, rows = sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True), []
    for r in pairs:
        first, last = con.execute("SELECT min(first_date), max(last_date) FROM network_flow WHERE from_id = ?", (r["donor_id"],)).fetchone()
        why = shut(first, last, reports.get(r["committee_code"], []))
        if why:
            rows.append([r["pair"], r["donor_id"], r["donor_name"], r["committee_code"], r["committee_name"], r["confirmed"], why, r["committee_url"]])
    with open(OUT / "closed.csv", "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([["pair", "donor_id", "donor_name", "committee_code", "committee_name", "confirmed", "why", "source"], *rows])
    why, path = {f"join_{x[1]}_{CF}{x[3]}": (x[6], x[7]) for x in rows}, DECIDE / "queues/1-names.json"
    answered = json.loads((DECIDE / "answers.json").read_text()) if (DECIDE / "answers.json").exists() else {}
    q, n = json.loads(path.read_text()), 0
    for i in q["items"]:
        if i["id"] in why and i["id"] not in answered and not any(x["k"] == "Rules out \u201csame\u201d" for x in i["lines"]):
            i["lines"].insert(-1, {"k": "Rules out \u201csame\u201d", "v": why[i["id"]][0], "url": why[i["id"]][1]})
            i["options"], n = [o for o in i["options"] if o["value"] != "same"], n + 1
    path.with_suffix(".tmp").write_text(json.dumps(q, indent=1, ensure_ascii=False))
    os.replace(path.with_suffix(".tmp"), path)
    print(len(rows), "of", len(pairs), "pairs cannot be the same;", n, "open questions marked")
    [print("  ", x[2], "|", x[4], "| gifts it reports itself:", x[5], "|", x[6]) for x in rows]


def fate(call, cited, user, r):
    """(what to do, relation, who decided). call: what both raters said, or '' if they split. user: the answer given when only same and
    different were offered. r: the filings' counts. A merge needs the filings; a family or a "different" needs only a cited agreement."""
    gifts, sure = int(r["gifts"]), int(r["gifts"] if r.get("other_id") else r["confirmed"])  # two donors' names: no register to check against, the raters' agreement is all there is
    clean = not any(float(r[k]) for k in ("gave_to_it", "paid_back", "group_gave"))  # one paid the other: never one entity unasked
    other, person = "that of another registered committee" in r["filings"], " of the candidate " in r["filings"]
    if user == "different":
        return "ledger", "different", "user"
    if r.get("apart") == "1" and call == "same":
        return "ask", call, ""  # registered as separate committees
    if other and "same" in (user, call) or person and call == "related" and not other and clean:
        return "ask", call, ""  # two registrations are never one; one candidate's name written two ways is no second committee
    if r.get("shut") and "same" in (user, call):
        return "ask", call, ""  # closed or idle when the gifts were made
    if user == "same":
        return ("ledger", "same", "user") if call == "same" and sure and clean else ("ask", call, "")
    if not cited or call in ("", "unclear") or call == "same" and not (clean and sure >= gifts / 2):
        return "ask", call, ""
    return "ledger", call, RATERS


_r = lambda gifts, sure, gave=0, back=0, said="": {"gifts": str(gifts), "confirmed": str(sure), "gave_to_it": str(gave), "paid_back": str(back), "group_gave": "0", "filings": said}
assert fate("same", True, "", _r(10, 9)) == ("ledger", "same", RATERS) and fate("same", True, "", _r(10, 2))[0] == "ask" == fate("same", True, "", _r(10, 9, 500))[0]
assert fate("same", True, "same", _r(10, 1)) == ("ledger", "same", "user") and fate("related", True, "same", _r(10, 9))[:2] == ("ask", "related")
assert fate("same", True, "same", _r(10, 9, 0, 500))[0] == "ask" == fate("same", True, "same", _r(10, 9, 500))[0]  # a payment either way: asked again
assert fate("related", True, "", _r(10, 1, said="a candidate committee of the candidate A B."))[0] == "ask" == fate("same", True, "", _r(3, 3, said="is itself that of another registered committee: X"))[0]
assert fate("related", False, "", _r(10, 0))[0] == "ask" == fate("", True, "", _r(1, 1))[0] and fate("same", True, "different", _r(9, 9))[1:] == ("different", "user")


assert fate("same", True, "same", _r(10, 9) | {"shut": "closed"})[0] == "ask"
assert fate("same", True, "", _r(10, 0) | {"other_id": "f"})[0] == "ledger" and fate("same", True, "", _r(10, 0) | {"other_id": "f", "apart": "1"})[0] == "ask"


def bridged(plan, group, code, apart, linked):
    """A tie that would chain two families is asked about: the user said "different" of another spelling of the donor, or the
    donor already has a PAC of its very name and this is another committee."""
    if code and plan[:2] == ("ledger", "related") and ((group, code) in apart or linked.get(group, {code}) - {code} and code not in linked[group]):
        return "ask", "related", ""
    return plan


_t = ("ledger", "related", RATERS)
assert bridged(_t, "g", "C1", {("g", "C1")}, {})[0] == "ask" == bridged(_t, "g", "C1", set(), {"g": {"C2"}})[0]
assert bridged(_t, "g", "C1", set(), {"g": {"C1", "C2"}}) == _t == bridged(_t, "h", "C1", {("g", "C1")}, {})


def components(ties):
    """{id: the smallest id it hangs together with}, from pairs of ids."""
    up = {}
    def find(x):
        while up.get(x, x) != x:
            x = up[x]
        return x
    for a, b in ties:
        a, b = sorted((find(a), find(b)))
        up[b] = a
    return {x: find(x) for pair in ties for x in pair}


assert components([("b", "c"), ("a", "b"), ("x", "y")]) == {"b": "a", "c": "a", "a": "a", "x": "x", "y": "x"}


PAID = ("one paid the other", "registered as separate committees", "a name in the same group paid the committee the other name belongs to")


def unchained(merges, stopped, same):
    """(merges kept, merges stopped): two names stopped for a payment or for two registrations are not joined through a third spelling either. same: pairs already one."""
    one = components(same)
    apart = [p for x in stopped if x["stopped_by"] in PAID and one.get((p := (x["id_a"], x["id_b"]))[0], p[0]) != one.get(p[1], p[1])]
    kept, out = [], []
    for x in merges:
        now = components(same + [(k["id_a"], k["id_b"]) for k in kept] + [(x["id_a"], x["id_b"])])
        joins = any(now.get(a, a) == now.get(b, b) for a, b in apart)
        (out if joins else kept).append(x | {"stopped_by": "it would join, through another spelling, two names that paid each other or are separately registered"} if joins else x)
    return kept, out


_m = [{"id_a": "a", "id_b": "b"}, {"id_a": "b", "id_b": "c"}]
assert [len(x) for x in unchained(_m, [{"id_a": "a", "id_b": "c", "stopped_by": PAID[0]}], [])] == [1, 1] and [len(x) for x in unchained(_m, [], [])] == [2, 0]


def record(rows):
    """Append the rulings the ledger never held (a recorded decision is not imported twice, AGENTS.md)."""
    old = {(r["entity"], r["relation"], r["id_a"], r["id_b"], r["source"]) for r in LG.load(LG.path(W))}
    rows = [r | {"id_a": N.in_ledger(r["id_a"]), "id_b": N.in_ledger(r["id_b"])} for r in rows]
    return LG.append(LG.path(W), [{"date": TODAY, **r} for r in rows if (r["entity"], r["relation"], r["id_a"], r["id_b"], r["source"]) not in old])


def rater_rows():
    """{pair: {call, cited, names, why, source}} from the finished rater run."""
    items_, out = {r["pair"]: r for r in read(OUT / "items.csv")}, {}
    for f in ("agreed.csv", "disagreements.csv"):
        for r in read(OUT / f):
            i, cites = items_[r["pair"]], [r["r1_source"].strip(), r["r2_source"].strip()]
            ok = lambda u: u in (i["filing_url"], i["committee_url"]) or f"[{u}]" in i["pages"]
            out[r["pair"]] = {"call": r.get("call", ""), "cited": all(u and ok(u) for u in cites), "source": cites[0],
                              "names": [n.strip() for n in (r["r1_family_name"], r["r2_family_name"]) if n.strip()],
                              "why": f"{r['r1_call']}: {r['r1_reason']} / {r['r2_call']}: {r['r2_reason']}"}
    return out


def by_rule():
    """The merges a rule of the user's settles, as rulings."""
    return [{"entity": r["kind"], "relation": "same", "id_a": r["id_a"], "id_b": r["id_b"], "decided_by": "follows from the user's rule",
             "basis": f"{ORDER if r.get('rule') else RULE}: {r['name_a']} = {r['name_b']}", "source": f"{OUT.relative_to(W)}/rule_merges.csv"} for r in read(OUT / "rule_merges.csv") if not r["stopped_by"]]


def rules():
    rows = by_rule()
    for e in ("funder", "committee"):  # fails, before anything is written, on a "different" pair that "same" rulings join
        LG.groups([*N.rulings(), *({"n": "", "detail": "", **x} for x in rows)], e)
    print(record(rows), "new rulings by rule")


def settle():
    pairs, said = {r["pair"]: r for r in read(OUT / "pairs.csv")}, rater_rows()
    answers = {k: v.get("value") for k, v in (json.loads(FIRST.read_text()) if FIRST.exists() else {}).items()}
    rows = by_rule()
    con = sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)  # people the site showed that are committees: the old id points to the new one
    was = set(con.execute("SELECT DISTINCT c.funder_id, c.raw_donor_name FROM contribution c JOIN funder f ON f.id = c.funder_id WHERE f.kind = 'individual' AND c.raw_donor_name != ''"))
    for i, n in sorted(was):
        if L.reads_as_committee(n):
            rows.append({"entity": "funder", "relation": "same", "id_a": i, "id_b": "funder-" + L.name_hash("o", L.norm_org(n)), "decided_by": "follows from the user's rule",
                         "basis": f"same (the user's rule of 2026-12-22, decision page: a name flagged as an individual that reads as a committee is a committee): {n}",
                         "source": "data/decide/2026-12-22/answers.json rule_committee_flagged_individual"})
    ask, kin, same_as, kind = [], [], Counter(), lambda i: "committee" if i.startswith(CF) else "funder"
    for p in pairs:  # one the abbreviation rule gave up after the raters had run
        said.setdefault(p, {"call": "", "cited": False, "source": "", "names": [], "why": "Not put to the raters: the rule stopped this merge because a name in the donor's group paid the committee."})
    shut_out = {x["pair"]: x["why"] for x in read(OUT / "closed.csv")} if (OUT / "closed.csv").exists() else {}
    plans = {}
    for p, r in pairs.items():
        s, r["shut"] = said[p], shut_out.get(p, "")
        plans[p] = fate(s["call"], s["cited"], answers.get(f"committee_{r['donor_id']}_{second(r)}", ""), r)
        same_as[r["donor_id"]] += bool(r["committee_code"]) and plans[p][:2] == ("ledger", "same")
    now = [(x["id_a"], x["id_b"]) for x in LG.current(N.rulings() + [{"n": "", **x} for x in rows], "funder").values() if x["relation"] == "same"]
    one = components(now)
    who_is = lambda r: one.get(r["donor_id"], r["donor_id"])
    apart = {(who_is(pairs[p]), pairs[p]["committee_code"]) for p, x in plans.items() if x[1:] == ("different", "user")}
    linked = defaultdict(set)  # {donor group: committees of its very name}
    for p, x in plans.items():
        if x[:2] == ("ledger", "related") and pairs[p]["why_listed"] == "same name apart from the word PAC":
            linked[who_is(pairs[p])].add(pairs[p]["committee_code"])
    plans = {p: bridged(x, who_is(pairs[p]), pairs[p]["committee_code"], apart, linked) for p, x in plans.items()}
    for p, (do, rel, who) in plans.items():
        r, s = pairs[p], said[p]
        if do == "ledger" and rel == "same" and same_as[r["donor_id"]] > 1:
            do = "ask"  # one name cannot be two committees
        if do == "ask":
            ask.append((r, s))
        elif rel == "related":
            kin.append((r, s, who))
        else:
            rows.append({"entity": kind(second(r)), "relation": rel, "id_a": r["donor_id"], "id_b": second(r), "decided_by": who,
                         "basis": f"{rel} ({who}{', decision page, ' + TODAY if who == 'user' else ''}): {r['donor_name']} / {r['committee_name']}. {s['why']}"[:600],
                         "source": s["source"] or r["filing_url"]})
    now, member, held = [(x["id_a"], x["id_b"]) for x in in_force(rows) if x["relation"] == "same"], LG.families(N.rulings()), []
    for k in kin:  # a tie that would chain two families in force is asked about
        try:
            place([(x["donor_id"], second(x), "new") for x, _, _ in [*held, k]], now, member)
            held.append(k)
        except AssertionError:
            ask.append(k[:2])
    made = families_from(held, rows)
    trial = [{"n": "", "detail": "", **x} for x in [*N.rulings(), *rows, *made]]
    for e in ("funder", "committee"):  # fails, before the ledger is written, on a "different" pair that "same" rulings join
        LG.groups(trial, e)
    LG.families(trial)
    n = record(rows + made)
    print(f"{n} new rulings: {dict(Counter((x['entity'], x['relation'], x['decided_by']) for x in rows + made))}")
    questions(ask, answers)


def in_force(rows):
    """The rulings on donors and committees in force once these new ones are added."""
    return [r for e in ("funder", "committee") for r in LG.current(N.rulings() + [{"n": "", **r} for r in rows], e).values()]


def families_from(kin, rows):
    """One family per set of groups that hang together, through the ties and through every "same" in force. Writes the registry."""
    now = [(r["id_a"], r["id_b"]) for r in in_force(rows) if r["relation"] == "same"]
    ties = [(r["donor_id"], second(r)) for r, _, _ in kin]
    root, names, member = components(now + ties), defaultdict(Counter), LG.families(N.rulings())
    for r, s, _ in kin:
        names[root[r["donor_id"]]].update(s["names"])
    path = N.FAMILIES
    reg = json.loads(path.read_text()) if path.exists() else {"about": "Families of organisations that are tied but separate (AGENTS.md, 2026-12-22), shared by every government. A family is "
                                                             "a label with a permanent id, never an entity: its members' money is never added up as one group's. Membership: data/ledger/rulings.csv, relation related.", "families": []}
    known, out = {f["id"] for f in reg["families"]}, []
    new = place([(a, b, "fam-" + L.name_hash("family", root[a])) for a, b in ties], now, member)  # a group already in a family brings the other into it
    for r, s, who in kin:
        fam, k = new[r["donor_id"]], root[r["donor_id"]]
        if fam not in known:
            known.add(fam)
            best = min(names[k], key=lambda n: (-names[k][n], len(n), n))
            reg["families"].append({"id": fam, "name": best, "status": "in use, name not yet seen by the user", "decided_by": "a rater's wording", "source": str((OUT / "agreed.csv").relative_to(W))})
        out += [{"entity": "committee" if i.startswith(CF) else "funder", "relation": "related", "id_a": i, "id_b": fam, "decided_by": who,
                 "basis": f"related ({who}): {r['donor_name']} / {r['committee_name']}. {s['why']}"[:600], "source": s["source"]}
                for i in (r["donor_id"], second(r)) if member.get(i) != fam]
    path.write_text(json.dumps(reg, indent=1, ensure_ascii=False) + "\n")
    return list({(x["id_a"], x["id_b"]): x for x in out}.values())


def place(ties, same, member):
    """{id: family}, for new ties [(a, b, family to make if there is none)]. A group that hangs together with a member of a family joins
    that one. same: pairs in force; member: {id: family} in force. Fails if a tie would chain two families."""
    root = components(list(same) + [(a, b) for a, b, _ in ties] + [(i, f) for i, f in member.items()])
    fams = defaultdict(set)
    for f in member.values():
        fams[root[f]].add(f)
    for a, _, _ in ties:
        assert len(fams[root[a]]) < 2, f"{a} would chain two families: {fams[root[a]]}"
    out = {}
    for a, b, made in ties:
        fam = next(iter(fams[root[a]]), None) or made
        fams[root[a]].add(fam)
        out |= {a: fam, b: fam}
    return out


assert place([("a", "c", "f1"), ("d", "c", "f2")], [("a", "a2")], {}) == {"a": "f1", "c": "f1", "d": "f1"}
assert place([("a", "c", "new")], [("a", "a2")], {"a2": "old"}) == {"a": "old", "c": "old"}


def apply():
    answers = json.loads((DECIDE / "answers.json").read_text())
    q = {i["id"]: i for i in json.loads((DECIDE / "queues/1-names.json").read_text())["items"]}
    held, src = N.rulings(), f"{(DECIDE / 'answers.json').relative_to(W)} "
    rows, ties, about, names = [], [], {}, {}
    for k, v in answers.items():
        if not k.startswith("join_") or not v.get("value"):
            continue
        a, b = k.removeprefix("join_").split("_", 1)
        line = {x["k"]: x["v"] for x in q[k]["lines"]}
        # say truthfully who decided: a click, the agent's suggestion taken, or the user's rule
        who = "user took the agent's suggestion" if v["note"].startswith("took the agent") else "follows from the user's rule" if v["note"].startswith("follows from") else "Claude, asked by the user to decide" if v["note"].startswith("decided by Claude") else "user, accepting two raters" if v["note"].startswith("suggested answer") else "user"
        basis = f"{v['value']} ({who}, decision page, {TODAY}): {q[k]['lines'][0]['v']} / {q[k]['lines'][1]['v']}. {v['note']}"[:600]
        kind = "committee" if b.startswith(CF) else "funder"
        if v["value"] == "related":
            ties.append((a, b, "fam-" + L.name_hash("family", a)))
            names[ties[-1][2]] = next(o["sub"] for o in q[k]["options"] if o["value"] == "related").split("\u201c")[1].rstrip("\u201d")
            about |= {a: (who, basis, k), b: (who, basis, k)}
        else:
            rows.append({"entity": kind, "relation": v["value"], "id_a": a, "id_b": b, "decided_by": who, "basis": basis, "source": src + k})
    same = [(x["id_a"], x["id_b"]) for e in ("funder", "committee") for x in LG.current(held + [{"n": "", **x} for x in rows], e).values() if x["relation"] == "same"]
    member, reg = LG.families(held), json.loads(N.FAMILIES.read_text())
    known, new = {f["id"]: f for f in reg["families"]}, place(ties, same, member)
    for i, fam in new.items():
        if fam not in known:
            known[fam] = {"id": fam, "name": names[fam], "status": "in use, name not yet seen by the user", "decided_by": "a rater's wording", "source": src + about[i][2]}
            reg["families"].append(known[fam])
        if member.get(i) != fam:
            rows.append({"entity": "committee" if i.startswith(CF) else "funder", "relation": "related", "id_a": i, "id_b": fam, "decided_by": about[i][0], "basis": about[i][1], "source": src + about[i][2]})
    if answers.get("rule_family_names", {}).get("value") == "use":
        seen = next(x["v"] for x in q["rule_family_names"]["lines"] if x["k"] == "Names").split("; ")
        for f in reg["families"]:
            if f["name"] in seen:
                f["status"], f["decided_by"] = "approved", "user accepted a rater's wording"
    trial = held + [{"n": "", "detail": "", **x} for x in rows]
    for e in ("funder", "committee"):
        LG.groups(trial, e)  # fails, before anything is written, on a "different" pair that "same" rulings join
    LG.families(trial)
    n = record(rows)
    N.FAMILIES.write_text(json.dumps(reg, indent=1, ensure_ascii=False) + "\n")
    print(n, "new rulings:", dict(Counter((x["relation"], x["decided_by"]) for x in rows)), "|", len(reg["families"]), "families")


def questions(ask, answers):
    usd = lambda x: f"${float(x):,.0f}"
    reg = json.loads(N.FAMILIES.read_text())["families"]
    own = [r for r, _ in ask if r["why_listed"] == "same name apart from the word PAC" and "pac" not in L._words(r["donor_name"])]
    rules = [{"id": "rule_family_names", "lines": [
                  {"k": "Rule", "v": f"Use these {len(reg)} family names? Each covers groups that are tied but stay separate. The wording came from a rater.", "num": f"{len(reg)} names"},
                  {"k": "Names", "v": "; ".join(sorted(f["name"] for f in reg))},
                  {"k": "Unanswered", "v": "They are used, marked as not yet seen by you."}],
              "options": [{"value": "use", "label": "Use them"}, {"value": "change", "label": "Some need changing", "sub": "say which in the note"}]}]
    if own:
        rules.append({"id": "rule_group_and_its_pac", "lines": [
            {"k": "Rule", "v": "A company, union or association and its own registered PAC are related: two groups in one family, each with its own money. Apply this to the pairs named here?", "num": f"{len(own)} pairs below, {usd(sum(float(r['dollars']) for r in own))}"},
            {"k": "Pairs", "v": "; ".join(f"{r['donor_name']} ({usd(r['dollars'])})" for r in sorted(own, key=lambda r: -float(r["dollars"])))},
            {"k": "Unanswered", "v": "Each pair is asked below and stays apart until answered."}],
            "options": [{"value": "related", "label": "Yes, related"}, {"value": "separate", "label": "No, ask one by one"}]})
    out = []
    for r, s in sorted(ask, key=lambda x: -float(x[0]["dollars"])):
        before = answers.get(f"committee_{r['donor_id']}_{second(r)}", "")
        family = s["names"][0] if s["names"] else f"{r['donor_name']} groups"
        out.append({"id": f"join_{r['donor_id']}_{second(r)}", "lines": [
            {"k": "Donor", "v": r["donor_name"], "num": f"{usd(r['dollars'])} in {r['gifts']} gifts"}, {"k": "Other name" if r.get("other_id") else "Committee", "v": r["committee_name"], "num": r["committee_code"], "url": r["committee_url"]},
            *([{"k": "You said", "v": f"{before}, when only same and different were offered. The evidence below does not bear that out, so it was not applied."}] if before else []),
            {"k": "The filings", "v": r["filings"], "url": r["filing_url"]},
            {"k": "The raters", "v": s["why"], **({"url": s["source"]} if s["cited"] else {})},
            {"k": "Suggested", "v": s["call"] or ("related: one name in the donor's group paid the committee" if s["why"].startswith("Not put") else "none: the raters split")}],
            "options": [{"value": "same", "label": "Same", "sub": "one group, merged"}, {"value": "related", "label": "Related", "sub": f"both stay, under \u201c{family}\u201d"},
                        {"value": "different", "label": "Different", "sub": "no tie"}]})
    (DECIDE / "queues").mkdir(parents=True, exist_ok=True)
    (DECIDE / "queues/1-names.json").write_text(json.dumps({"order": 1, "title": "Same, related or different?", "stack": False,
        "about": "Names the filings and two raters could not settle, or where they disagree with an answer you gave. Rules first, then pairs, largest dollars first. "
                 "Unanswered pairs stay two separate entries with no family.", "items": rules + out}, indent=1, ensure_ascii=False))
    print(len(out), "pairs asked,", len(own), "of them a group and its PAC")


if __name__ == "__main__" and len(sys.argv) > 1:  # with no command, only the checks above run
    G.run_step({f.__name__: f for f in (evidence, rules, queries, urls, items, closed, settle, apply)})
