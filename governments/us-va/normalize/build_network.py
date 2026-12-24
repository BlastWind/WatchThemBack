"""The money network: who funds every committee that files with Virginia, not only candidates' committees.

Run after build_money.py and build_politicians.py; it only reads their tables (funder, funder_merge, contribution,
committee_politician, politician):
    python3 -I governments/us-va/normalize/build_network.py
    python3 -I governments/us-va/normalize/build_network.py --keep-ids   also saves new individuals' ids in the register
Reads the same bulk files as build_money.py as data only, with its rules (latest version of each report, repeats in
large-contribution reports, name grouping, funder ids, the ledger's merges). Drops and recreates its own tables
(network_node, network_flow) and app/static/data/us-va/network/ (the contract: plan.md, "Money network and evidence
search, 2026-12-21"); writes data/money/network/ and the user's questions. Rules and weak points:
data/money/network/METHOD.md.
"""
import datetime, functools, json, re, shutil, sqlite3, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(W / "raters")]  # -I leaves the script's folder off the path
import money_load as L, build_money as B, ledger as LG  # noqa: E402

OUT = W / "data/money/network"
PAGE = B.PAGE / "network"
QUEUE = W / "data/decide/2026-12-22/queues/1-committee-donors.json"
NAMED = 1000.0  # a person is named when their gifts across the network reach this; the site's own floor is B.FLOOR ($100)
FLOOR = 25001  # dollars over the whole period (2012 on): a graph.json edge below this is left out, which keeps the file near 1 MB
PAGED = 5001  # dollars: whoever paid or got this much from one name has a page. Exactly $5,000 is the commonest gift
FAMILIES = W / "data/registry/families.json"
ASK = 60  # questions put to the user, largest dollars first
ALSO = {"funder-364e31f250", "funder-6b6aae6e90-1"}  # asked besides: pairs the page's builder came across
REPORT = "https://cfreports.elections.virginia.gov/Report/Index/"
CTYPE = {"candidate campaign committee": "candidate", "political action committee": "PAC",
         "political party committee": "party", "out of state political committee": "out-of-state PAC",
         "referendum committee": "referendum", "inaugural committee": "inaugural"}
CONDUIT = re.compile(r"\b(actblue|winred|anedot)\b", re.I)  # platforms that forward gifts earmarked by the giver
TEST_FILER = re.compile(r"^xxx|^test\b|\btest\b.*\bfiler\b", re.I)  # the Department\'s own test accounts are in the public files
SCHEMA = """
DROP TABLE IF EXISTS network_node; DROP TABLE IF EXISTS network_flow; DROP TABLE IF EXISTS network_flow_year; DROP TABLE IF EXISTS network_flow_month;
-- network_node: every committee that filed (kind committee, code set) and every donor to one. id: 'va-cf-<code>' for a
-- registered committee, else the funder id. funder_id: the funder this node is, or is part of, on the funder pages.
CREATE TABLE network_node (id TEXT PRIMARY KEY, name TEXT, kind TEXT, ctype TEXT, code TEXT, funder_id TEXT,
                           politician_id TEXT, member_id TEXT, total_in REAL, total_out REAL, reported_out REAL);
-- network_flow: one donor's itemised cash gifts (Schedule A) to one committee. report_ids: every report they are in.
-- from_id 'funder-individuals-small': individuals whose gifts across the network are under $1,000, never named.
CREATE TABLE network_flow_month (from_id TEXT, to_id TEXT, month TEXT, total REAL); -- the same gifts, by the month (YYYY-MM) each was given
CREATE TABLE network_flow (from_id TEXT, to_id TEXT, total REAL, gifts INTEGER, first_date TEXT, last_date TEXT,
                           report_ids TEXT, basis TEXT, PRIMARY KEY (from_id, to_id));
"""
SMALL = "funder-individuals-small"
PARTY = ("party-candidate", "Party and candidate groups")  # the industry list's own entry
INDIVIDUALS, OTHER, UNLABELLED = ("individuals", "Individuals"), ("committees", "Other registered committees"), ("unlabelled", "Not labelled yet")
BY_NAME, BY_RULING = "exact name", "ruling in the ledger"


@functools.cache
def exact(name):
    """norm_org, but the word PAC stays: 'Altria PAC' is not 'Altria'. The only name rule that ties a donor to a committee."""
    base, words = L.norm_org(name), L._words(name)
    return base + " pac" if "pac" in words[words[:1] == ["the"]:][len(base.split()):] else base


assert exact("The Altria Group, Inc. PAC") == exact("Altria Group Political Action Committee") == "altria group pac"
assert exact("Altria Group Inc") == "altria group" and exact("PAC") == "pac"


def tie(name, individual, to_code, names, ruled=None):
    """The registered committee a donor name is, or ''. Only an exact name held by one committee, or a ruling. A donor
    named like the committee it gives to is left apart: it is usually the organisation behind it."""
    code = ruled or ("" if individual or len(names.get(exact(name), ())) != 1 else next(iter(names[exact(name)])))
    return "" if code == to_code else code


assert tie("Big PAC", False, "C2", {"big pac": {"C1"}}) == "C1" and tie("Big Inc", False, "C2", {"big pac": {"C1"}}) == ""
assert tie("Big PAC", False, "C1", {"big pac": {"C1"}}) == "" == tie("Big PAC", False, "C3", {"big pac": {"C1", "C2"}})

FILLER = {"virginia", "va", "of", "the", "for", "and", "inc", "llc", "pac", "committee", "fund", "state", "federal", "political", "action"}


def core(name):
    return frozenset(w for w in B.spelled_out(" ".join(L._words(name))).split() if w not in FILLER)


def money(rows):
    return round(sum(a["amount"] for a in rows), 2)


def days(a, b):
    return abs((datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days)


def pair_up(gifts, payments, within=45):
    """Gifts one side lists that the other side lists too: same amount, dates at most `within` days apart, each used
    once. Returns [(gift, payment)]."""
    left = defaultdict(list)
    for d in payments:
        left[d["amount"]].append(d)
    out = []
    for a in sorted(gifts, key=lambda a: a["date"]):
        near = [d for d in left[a["amount"]] if days(a["date"], d["date"]) <= within]
        if near:
            best = min(near, key=lambda d: days(a["date"], d["date"]))
            left[a["amount"]].remove(best)
            out.append((a, best))
    return out


def in_period(rows, last_day):
    return [a for a in rows if B.PERIOD_FROM <= a["date"] <= last_day]


def load(m):
    """Schedule A and D lines of the latest version of every report by every committee, each gift once."""
    folders = sorted(p for p in B.RAW.iterdir() if B.MONTHS.match(p.name) and (p / "ScheduleA.csv").exists())
    reports, m["report_rows_unparseable"] = B.load_reports(folders)
    m["report_versions"], m["test_filer_reports_left_out"] = len(reports), sum(bool(TEST_FILER.search(r["CommitteeName"])) for r in reports)
    reports = [r for r in reports if not TEST_FILER.search(r["CommitteeName"])]
    kept = {r["ReportId"]: r for r in L.latest(reports).values()}
    last_day = max(r["SubmittedDate"][:10] for r in reports)
    sides = []
    for side, read in (("received", B.load_contributions), ("paid", B.load_payments)):
        lines, c = read(folders, kept, m), Counter()
        for a in lines:
            a["key"], a["raw"] = L.funder_key({"ZipCode": "", **a}, a["rep"]["CommitteeCode"]), B.CONTACT.sub("[removed]", L.raw_name(a)) or "(no name given)"
        if side == "received":
            by_report = defaultdict(list)
            for a in lines:
                by_report[a["ReportId"]].append(a["amount"])
            B.check_against_schedule_g(by_report, kept, m)
        once = in_period(B.drop_large_report_repeats(lines, c), last_day)
        m[side] = {"lines_in_kept_reports": len(lines), "dollars_in_kept_reports": money(lines), **c,
                   "lines_loaded": len(once), "dollars_loaded": money(once)}
        sides.append(once)
    m["reports_kept_latest_version"] = len(kept)
    return reports, last_day, *sides


def funder_ids(gifts, con, m, register):
    """Sets a['donor'] (the id of the donor's own name) and a['fid'] (after the ledger's merges, the id the funder pages
    use), or fid SMALL for a person not named. Ids of funders the site already shows never change."""
    groups = defaultdict(list)
    for a in gifts:
        groups[a["key"]].append(a)
    with tempfile.TemporaryDirectory() as tmp:  # shortcut: without --keep-ids a new person's id is good for this build only; keep them before publishing
        reg = B.REGISTER if register else Path(tmp) / "ids.csv"
        assert B.REGISTER.exists(), "run build_money.py first: the register holds the ids already given"
        if not register:
            shutil.copy(B.REGISTER, reg)
        known = {(r[0], r[1]) for r in B.csv.reader(open(reg, encoding="utf-8", newline=""))}
        some = {k: rows for k, rows in groups.items() if k[0] == "o" or k[1:] in known or money(rows) >= NAMED}
        ids = B.assign_ids(some, None, reg)
    m["individuals_given_a_new_id"], m["new_ids_saved_in_register"] = sum(k[0] == "i" and k[1:] not in known for k in some), register
    now = LG.current(LG.load(LG.path(W)), "funder")
    pick = lambda rel: [(a, b, r["basis"]) for (a, b), r in now.items() if r["relation"] == rel]
    shown = {i for i, in con.execute("SELECT id FROM funder")}
    totals = {ids[k]: money(rows) + 1e12 * (ids[k] in shown) for k, rows in some.items()}  # a funder the site shows keeps its id
    plan = {x: keep for x, (keep, _) in B.merge_plan(pick("same"), pick("different"), totals).items()}
    old = dict(con.execute("SELECT from_id, into_id FROM funder_merge"))
    m["merges_from_ledger"] = len(plan)
    m["funder_merges_that_differ_from_build_money"] = sum(plan.get(x) != y for x, y in old.items() if x in totals)
    per = Counter()
    for k, rows in groups.items():
        for a in rows:
            a["donor"] = ids.get(k, "")
            a["fid"] = plan.get(a["donor"], a["donor"])
            per[a["fid"]] += a["amount"]
    for a in gifts:
        if a["key"][0] == "i" and (not a["fid"] or per[a["fid"]] < NAMED):
            a["fid"] = SMALL
    m["people_giving"], m["people_named"] = sum(k[0] == "i" for k in groups), len({a["fid"] for a in gifts if a["key"][0] == "i"} - {SMALL})
    return shown


def tie_all(gifts, names, ruled, m):
    """Sets a['code'] and a['basis']: the registered committee each gift's donor is, or ''."""
    for a in gifts:
        by = ruled.get(a["donor"])
        a["code"] = tie(a["raw"], a["key"][0] == "i", a["rep"]["CommitteeCode"], names, by)
        a["basis"] = "" if not a["code"] else BY_RULING if by else BY_NAME
    # the ledger already joins some spellings of a PAC: a spelling that itself reads as a PAC or a party follows the one
    # committee its group is tied to; the company's own name in the same group does not
    tied = defaultdict(set)
    for a in gifts:
        if a["code"]:
            tied[a["fid"]].add(a["code"])
    follow = {}
    for a in gifts:
        if a["code"] or a["key"][0] == "i" or len(tied[a["fid"]]) != 1:
            continue
        if a["raw"] not in follow:
            follow[a["raw"]] = L.kind_of(False, [a["raw"]], {})[1] in ("PAC", "party")
        code = next(iter(tied[a["fid"]]))
        if follow[a["raw"]] and code != a["rep"]["CommitteeCode"] and not names.get(exact(a["raw"])):
            a["code"], a["basis"] = code, BY_RULING
    m["dollars_from_a_donor_named_like_the_committee_kept_apart"] = money([a for a in gifts if a["key"][0] == "o" and names.get(exact(a["raw"])) == {a["rep"]["CommitteeCode"]}])
    for b in (BY_NAME, BY_RULING):
        rows = [a for a in gifts if a["basis"] == b]
        m[f"tied_by_{b.replace(' ', '_')}"] = {"donor_names": len({a["donor"] for a in rows}), "gifts": len(rows), "dollars": money(rows)}


SPELLED = "same name once abbreviations are spelled out"
FLAGGED = "; the state's file flags the donor as an individual"


def possible(gifts, paid, names, name_of, held, m):
    """Donors that may be a registered committee but are not tied: [{...}], largest dollars first."""
    by_core, by_word, by_norm, by_full = (defaultdict(set) for _ in range(4))
    for n, codes in names.items():
        by_core[core(n)] |= codes
        by_norm[L.norm_org(n)] |= codes
        by_full[B.spelled_out(n)] |= codes
        for w in core(n):
            by_word[w] |= {(core(n), c) for c in codes}
    pays = defaultdict(list)
    for d in paid:
        if d["to"]:
            pays[(d["rep"]["CommitteeCode"], d["to"])].append(d)
    donors = defaultdict(list)
    for a in gifts:
        if not a["code"] and a["fid"] != SMALL:
            donors[a["donor"]].append(a)
    out = []
    for donor, rows in donors.items():
        flagged = rows[0]["key"][0] == "i"
        ex = B.by_count(Counter(exact(a["raw"]) for a in rows))[0][0]
        c, reads = core(ex), L.kind_of(False, [rows[0]["raw"]], {})[0] == "political committee"
        why = {}
        if len(c) >= 2 and not flagged:
            for w in c:
                for k, code in by_word[w]:
                    if len(k) >= 2 and (k < c or c < k) and len(k ^ c) == 1:
                        why[code] = "one name has one word more than the other"
        if len(why) > 2:  # a name one word from many committees ('Virginia Education Association') points to none of them
            why = {}
        for code in by_core[c] if c and (reads or not flagged) else ():
            why[code] = "same words apart from Virginia, PAC, committee and the like"
        for code in by_norm[L.norm_org(ex)] if not flagged else ():
            why[code] = "same name apart from the word PAC"
        for code in by_full[B.spelled_out(ex)]:
            why[code] = SPELLED
        for code in names.get(ex, ()):
            why[code] = "same name" if flagged else "two committees hold this name"
        for code, reason in why.items():
            asked = [a for a in rows if a["rep"]["CommitteeCode"] != code]  # its gifts to the committee itself stay apart in any case
            if (donor, "va-cf-" + code) in held or not asked:
                continue
            by_to = defaultdict(list)
            for a in asked:
                by_to[a["rep"]["CommitteeCode"]].append(a)
            also = [a for to, xs in by_to.items() for a, _ in pair_up(xs, pays[(code, to)])]
            out.append({"donor_id": donor, "donor_name": B.by_count(Counter(a["raw"] for a in asked))[0][0], "gifts": len(asked),
                        "dollars": money(asked), "committee_code": code, "committee_name": name_of[code], "why_listed": reason + (FLAGGED if flagged else ""),
                        "gifts_the_committee_also_reports_paying": len(also), "dollars_it_also_reports_paying": money(also),
                        "same_your_decision": ""})
    out.sort(key=lambda r: (-r["dollars"], r["donor_id"], -r["dollars_it_also_reports_paying"], r["committee_code"]))
    m["possible_pairs"], m["possible_donors"] = len(out), len({r["donor_id"] for r in out})
    m["possible_donor_dollars"] = round(sum({r["donor_id"]: r["dollars"] for r in out}.values()), 2)
    m["possible_pairs_by_reason"] = dict(Counter(r["why_listed"] for r in out))
    return out


def crosscheck(gifts, paid, name_of, last_filed, m):
    """One row per pair of committees where either side reports money from the first to the second."""
    a_side, d_side, to_all, by_payer = (defaultdict(list) for _ in range(4))
    rest = lambda rows, used: [x for x in rows if id(x) not in {id(u) for u in used}]
    for a in gifts:
        to_all[(a["rep"]["CommitteeCode"], a["amount"])].append(a)
        if a["code"]:
            a_side[(a["code"], a["rep"]["CommitteeCode"])].append(a)
    for d in paid:
        by_payer[(d["rep"]["CommitteeCode"], d["amount"])].append(d)
        if d["to"]:
            d_side[(d["rep"]["CommitteeCode"], d["to"])].append(d)
    payers, receivers = {d["rep"]["CommitteeCode"] for d in paid}, {a["rep"]["CommitteeCode"] for a in gifts}
    rows = []
    for p, r in set(a_side) | set(d_side):
        got, gave = a_side[(p, r)], d_side[(p, r)]
        both = pair_up(got, gave)
        lone = rest(gave, [d for _, d in both])
        other = pair_up([a for x in {d["amount"] for d in lone} for a in to_all[(r, x)] if a["code"] != p], lone)
        missed = pair_up(rest(got, [a for a, _ in both]), [d for x in {a["amount"] for a in got} for d in by_payer[(p, x)] if d["to"] != r])
        gap, why, extra = round(money(got) - money(gave), 2), "", ""
        elsewhere = money([a for a, _ in other])
        if abs(gap) < 1:
            why = "agree"
        elif CONDUIT.search(name_of[p]):
            why = "the payer is a platform forwarding other people's gifts, which the receiver would list under those people"
        elif gap > 0:
            why = ("the payer has no payment lines in these files" if p not in payers else
                   "the payer's latest report ends before the last gift" if last_filed[p] < max(a["date"] for a in got) else
                   "the payer lists payments of the same amount and time to another payee name" if money([d for _, d in missed]) >= gap / 2 else
                   "not explained: the receiver lists more")
            extra = B.by_count(Counter("(an individual)" if d["key"][0] == "i" else d["raw"] for _, d in missed))[0][0] if "another payee" in why else ""
        elif elsewhere >= -gap / 2:
            why = "the receiver lists gifts of the same amount and time under another donor name"
            extra = B.by_count(Counter("(an individual)" if a["key"][0] == "i" else a["raw"] for a, _ in other))[0][0]
        elif any(re.search(r"in.?kind", d["ItemOrService"], re.I) for d in lone):
            why = "the payer calls it in-kind, which the receiver would list on Schedule B (not loaded)"
        elif last_filed.get(r, "") < max(d["date"] for d in gave):
            why = "the receiver's latest report ends before the last payment"
        elif r not in receivers:
            why = "the receiver has no gift lines in these files"
        elif not any(re.search(r"contribut|donat|transfer", d["ItemOrService"], re.I) for d in lone):
            why = "the payer does not call it a contribution (a fee, a ticket, a refund, a service)"
        else:
            why = "not explained: the payer lists more"
        rows.append([p, name_of[p], r, name_of[r], money(gave), len(gave), money(got), len(got), gap, len(both), why, extra])
    rows.sort(key=lambda x: (-abs(x[8]), -x[6], x[0], x[2]))
    of = lambda why: [x for x in rows if x[10] == why]
    m["crosscheck"] = {"pairs": len(rows), "pairs_both_sides_report": sum(bool(x[5] and x[7]) for x in rows),
                       "payer_reports": round(sum(x[4] for x in rows), 2), "receiver_reports": round(sum(x[6] for x in rows), 2),
                       "dollars_found_gift_by_gift_on_both_sides": round(sum(money([a for a, _ in pair_up(a_side[k], d_side[k])]) for k in a_side), 2),
                       "by_reason": {w: {"pairs": len(of(w)), "gap": round(sum(x[8] for x in of(w)), 2)} for w in sorted({x[10] for x in rows})}}
    B.write_csv(OUT / "crosscheck.csv", ["payer_code", "payer", "receiver_code", "receiver", "payer_reports_paying", "payments",
                "receiver_reports_receiving", "gifts", "receiver_minus_payer", "gifts_found_on_both_sides", "why",
                "other_name"], rows)


def flagged_people(gifts):
    """Names the state's file flags as individuals that read as a committee: kept as filed, listed for the user."""
    by = defaultdict(list)
    for a in gifts:
        if a["key"][0] == "i":
            by[a["raw"]].append(a)
    return sorted(([n, len(x), money(x), "named" if any(a["fid"] != SMALL for a in x) else "in the small-gift total"] for n, x in by.items()
                   if L.kind_of(False, [n], {})[0] == "political committee"), key=lambda r: (-r[2], r[0]))


def questions(rows, flagged):
    """The decision page's section file (app/decide/README.md): two rules first, then one question per donor and committee."""
    usd = lambda x: f"${x:,.0f}"
    spelled = [r for r in rows if r["why_listed"] == SPELLED]
    ask = rows[:ASK] + [r for r in rows[ASK:] if r["donor_id"] in ALSO]
    pair = lambda r: f"{r['donor_name']} = {r['committee_name']} ({usd(r['dollars'])})"
    rules = [
        {"id": "rule_committee_abbreviations",
         "lines": [{"k": "Rule", "v": "When a donor and a registered committee have the same name once abbreviations are spelled out (VA and Virginia, Assn "
                                      "and Association), and only that committee fits, are they the same?", "num": f"{len(spelled)} pairs, {usd(sum(r['dollars'] for r in spelled))}"},
                   {"k": "Largest", "v": "; ".join(map(pair, spelled[:6]))},
                   {"k": "Unanswered", "v": "They stay separate."}],
         "options": [{"value": "same", "label": "Yes, join them"}, {"value": "separate", "label": "No, ask one by one"}]},
        {"id": "rule_committee_flagged_individual",
         "lines": [{"k": "Rule", "v": "The state's file flags some donors as individuals although the name reads as a committee. Treat such a name as a "
                                      "committee, not a person?", "num": f"{len(flagged)} spellings, {usd(sum(r[2] for r in flagged))}"},
                   {"k": "Largest", "v": "; ".join(f"{r[0]} ({usd(r[2])})" for r in flagged[:8])},
                   {"k": "Unanswered", "v": "They stay people, as filed."}],
         "options": [{"value": "committee", "label": "Yes, treat as a committee"}, {"value": "person", "label": "No, keep as filed"}]}]
    item = lambda r: {
        "id": f"committee_{r['donor_id']}_va-cf-{r['committee_code']}",
        "lines": [{"k": "Donor", "v": r["donor_name"], "num": f"{usd(r['dollars'])} in {r['gifts']} gifts to other committees"},
                  {"k": "Committee", "v": r["committee_name"], "num": r["committee_code"]},
                  {"k": "Why asked", "v": r["why_listed"][0].upper() + r["why_listed"][1:] + "."},
                  {"k": "Check", "v": f"The committee itself reports paying {r['gifts_the_committee_also_reports_paying']} of these {r['gifts']} gifts "
                                      f"({usd(r['dollars_it_also_reports_paying'])}): same recipient, same amount, within 45 days."}],
        "options": [{"value": "same", "label": "Same: the donor is this committee"},
                    {"value": "different", "label": "Different", "sub": "for example the company or group behind it"}]}
    return {"order": 1, "title": "Is this donor that committee?", "stack": False,
            "about": "The state's files give donors no id, so a donor is joined to a registered committee only when the names are "
                     "identical or you say so. Two rules first, then pairs, largest dollars first. Left unanswered, a donor and the "
                     "committee stay two separate entries in the network.",
            "items": rules + [item(r) for r in ask]}


def funded_by(rows, nodes, tag):
    """What a committee's direct givers are, in dollars: one step back, never who paid those givers. rows: [(giver id, dollars)];
    tag: {funder id: (industry id, name)}. The parts add up to all it received; the largest first, the unlabelled last."""
    out = Counter()
    for i, dollars in rows:
        n = nodes.get(i, {"kind": "person"})  # SMALL has no node
        said = tag.get(n.get("funder_id")) or tag.get(i)
        out[INDIVIDUALS if n["kind"] == "person" else said if said else
            PARTY if n["code"] and n["ctype"] in ("candidate", "party", "inaugural") else OTHER if n["code"] else UNLABELLED] += dollars
    return [{"id": k, "name": name, "total": round(x, 2)} for (k, name), x in sorted(out.items(), key=lambda t: (t[0] == UNLABELLED, -t[1], t[0]))]


def write(con, nodes, flows, spell, reported, last_day, m):
    """The two tables, then the page data from the same numbers."""
    flow = {}
    for (f, t), rows in flows.items():
        top = max(rows, key=lambda a: (a["amount"], a["date"], a["ReportId"]))
        flow[(f, t)] = {"total": money(rows), "gifts": len(rows), "first": min(a["date"] for a in rows), "last": max(a["date"] for a in rows),
                        "report": REPORT + top["ReportId"], "reports": " ".join(sorted({a["ReportId"] for a in rows}, key=int)),
                        "basis": " / ".join(sorted({a["basis"] for a in rows} - {""}))}
    con.executescript("BEGIN;" + SCHEMA)
    con.executemany("INSERT INTO network_node VALUES (?,?,?,?,?,?,?,?,?,?,?)", [
        (*(n[k] for k in ("id", "name", "kind", "ctype", "code", "funder_id", "politician_id", "member_id", "in", "out")),
         round(reported.get(i, 0), 2)) for i, n in nodes.items()])
    con.executemany("INSERT INTO network_flow VALUES (?,?,?,?,?,?,?,?)", [
        (f, t, *(x[k] for k in ("total", "gifts", "first", "last", "reports", "basis"))) for (f, t), x in flow.items()])
    con.executemany("INSERT INTO network_flow_month VALUES (?,?,?,?)", [
        (f, t, month, money([a for a in rows if a["date"][:7] == month])) for (f, t), rows in flows.items() for month in sorted({a["date"][:7] for a in rows})])
    con.commit()

    into, out_of = defaultdict(list), defaultdict(list)
    for (f, t), x in flow.items():
        into[t].append((f, x))
        out_of[f].append((t, x))
    big = {k: x for k, x in flow.items() if k[0] != SMALL and x["total"] >= FLOOR}
    order = sorted({i for k in big for i in k}, key=lambda i: (-nodes[i]["in"] - nodes[i]["out"], i))
    at = {i: n for n, i in enumerate(order)}
    paged = sorted({i for (f, t), x in flow.items() if f != SMALL and x["total"] >= PAGED for i in (f, t)})
    shutil.rmtree(PAGE, ignore_errors=True)
    (PAGE / "node").mkdir(parents=True)
    keys = ("id", "name", "kind", "ctype", "code", "funder_id", "politician_id", "member_id", "in", "out", "ends")
    compact = lambda path, d: path.write_text(json.dumps(d, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    compact(PAGE / "graph.json", {"period": {"from": B.PERIOD_FROM, "to": last_day}, "source": B.SOURCE, "floor": FLOOR,
                                  "nodes": [{k: nodes[i][k] for k in keys} for i in order],
                                  "edges": [[at[f], at[t], x["total"], x["gifts"]] for (f, t), x in
                                            sorted(big.items(), key=lambda kv: (-kv[1]["total"], kv[0]))]})

    def side(rows, total):
        small = lambda i, x: i == SMALL or nodes[i]["kind"] == "person" and x["total"] < NAMED  # under $1,000 to this committee
        named = sorted((r for r in rows if not small(*r)), key=lambda r: (-r[1]["total"], r[0]))
        return {"total": total, "individuals_small": round(sum(x["total"] for i, x in rows if small(i, x)), 2),
                "rows": [{**{k: nodes[i][k] for k in ("id", "name", "kind", "ends")}, **{k: x[k] for k in ("total", "gifts", "first", "last")},
                          "share": round(x["total"] / total, 4) if total else 0, "report": x["report"]} for i, x in named]}

    tag = {f: (k, name) for f, k, name in con.execute("SELECT funder_id, industry_id, name FROM funder_industry JOIN industry ON industry.id = industry_id")}
    parts = {i: funded_by([(f, x["total"]) for f, x in into[i]], nodes, tag) for i, n in nodes.items() if n["code"]}
    paid = defaultdict(list)  # for a funder's own page: its registered committees, each with who funds it
    for i, n in nodes.items():
        if n["code"] and n["funder_id"]:
            paid[n["funder_id"]].append({"id": i, "name": n["name"], "total": n["in"], "parts": parts[i]})
    compact(PAGE / "funded_by.json", paid)
    m["funded_by_dollars"] = {name: round(sum(p["total"] for i, ps in parts.items() if nodes[i]["ctype"] not in ("candidate", "inaugural")
                                  for p in ps if p["name"] == name)) for name in sorted({p["name"] for ps in parts.values() for p in ps})}

    for i in paged:
        assert B.SAFE_ID.fullmatch(i), i
        n = nodes[i]
        compact(PAGE / "node" / f"{i}.json", {
            **{k: n[k] for k in ("id", "name", "kind", "ctype", "code")}, "spellings": [s for s, _ in B.by_count(spell.get(i, Counter()))],
            "in": side(into[i], n["in"]), "out": side(out_of[i], n["out"]), "reported_out": round(reported.get(i, 0), 2),
            "funded_by": parts.get(i, []), "links": [], "ends_source": ""})  # links wait for research with a source (the evidence search)
    each = defaultdict(dict)  # every single payment behind a total of more than one, for the list a reader can open; dollars and cents as filed
    for (f, t), rows in flows.items():
        if f != SMALL and len(rows) > 1 and not (nodes[f]["kind"] == "person" and flow[(f, t)]["total"] < NAMED):
            each[f][t] = sorted(([a["date"], round(a["amount"], 2), a["ReportId"]] for a in rows), reverse=True)
    (PAGE / "pay").mkdir()
    for f, to in each.items():
        compact(PAGE / "pay" / f"{f}.json", to)
    m["single_payments_listed"] = sum(len(x) for to in each.values() for x in to.values())
    m["nodes"], m["flows"], m["flow_dollars"] = len(nodes), len(flow), round(sum(x["total"] for x in flow.values()), 2)
    m["graph"] = {"floor": FLOOR, "nodes": len(order), "edges": len(big), "pages": len(paged), "dollars": round(sum(x["total"] for x in big.values()), 2),
                  "bytes": (PAGE / "graph.json").stat().st_size, "nodes_by_kind": dict(Counter(nodes[i]["kind"] for i in order)),
                  "largest_node_file_bytes": max(p.stat().st_size for p in (PAGE / "node").iterdir()),
                  "all_node_files_bytes": sum(p.stat().st_size for p in (PAGE / "node").iterdir())}


def write_families(in_kin, nodes, kept, m):
    """families.json: who belongs together, by name only. No total is ever given for a family."""
    names, of, out = {f["id"]: f["name"] for f in json.loads(FAMILIES.read_text())["families"]} if FAMILIES.exists() else {}, {}, {}
    for f, xs in sorted(in_kin.items()):
        ids = sorted({kept.get(x, x) for x in xs} & set(nodes), key=lambda i: (nodes[i]["name"], i))
        if len(ids) > 1:
            out[f] = {"name": names[f], "members": [{"id": i, "name": nodes[i]["name"], "page": (PAGE / "node" / f"{i}.json").exists()} for i in ids]}
            of |= dict.fromkeys(ids, f)
    (PAGE / "families.json").write_text(json.dumps({"families": out, "of": of}, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    m["families"], m["family_members"] = len(out), len(of)


def build(register=False):
    m = Counter()  # measurements, written to data/money/network/measurements.json
    con = sqlite3.connect(B.DB)
    reports, last_day, gifts, paid = load(m)
    names, latest, last_filed = defaultdict(set), {}, defaultdict(str)
    for r in reports:
        c = r["CommitteeCode"]
        names[exact(r["CommitteeName"])].add(c)
        latest[c] = max(latest.get(c, r), r, key=lambda x: int(x["ReportId"]))
        last_filed[c] = max(last_filed[c], r["EndDate"][:10])
    names.pop("", None)
    name_of = {c: B.CONTACT.sub("[removed]", re.sub(r"\s+", " ", r["CommitteeName"]).strip()) for c, r in latest.items()}
    m["committees"], m["committees_by_type"] = len(latest), dict(Counter(CTYPE[r["CommitteeType"].lower()] for r in latest.values()))

    shown = funder_ids(gifts, con, m, register)
    held = {(r["id_a"], r["id_b"]) if r["id_a"].startswith("funder-") else (r["id_b"], r["id_a"]): r["relation"]
            for r in LG.current(LG.load(LG.path(W)), "committee").values()}
    kin = LG.families(LG.load(LG.path(W)))  # tied groups that stay separate: not asked about again
    in_kin = defaultdict(list)
    for x, f in kin.items():
        in_kin[f].append(x)
    held |= {(d, c): "related" for xs in in_kin.values() for d in xs for c in xs if d.startswith("funder-") and c.startswith("va-cf-")}
    tie_all(gifts, names, {d: c.removeprefix("va-cf-") for (d, c), rel in held.items() if rel == "same"}, m)
    also = defaultdict(set)  # a payee is tied as a donor is: by exact name, or a spelling the rulings tie
    for a in gifts:
        if a["basis"] == BY_RULING:
            also[exact(a["raw"])].add(a["code"])
    payee = {**also, **names}
    for d in paid:
        d["to"] = tie(d["raw"], d["key"][0] == "i", d["rep"]["CommitteeCode"], payee)

    # ---- nodes and flows
    flows = defaultdict(list)
    for a in gifts:
        flows[("va-cf-" + a["code"] if a["code"] else a["fid"], "va-cf-" + a["rep"]["CommitteeCode"])].append(a)
    total_in, total_out, spell, funder_of = Counter(), Counter(), defaultdict(Counter), defaultdict(Counter)
    for (f, t), rows in flows.items():
        total_in[t] += money(rows)
        total_out[f] += money(rows)
        if f != SMALL:
            spell[f] += Counter(a["raw"] for a in rows)
            for a in rows:
                funder_of[f][a["fid"]] += a["amount"]
    reported = defaultdict(float)
    for d in paid:
        reported["va-cf-" + d["rep"]["CommitteeCode"]] += d["amount"]
    who = {c: (p, mem) for c, p, mem in con.execute("SELECT code, politician_id, member_id FROM committee_politician")}
    picked = {}
    if (B.OUT / "shown_names.csv").exists():
        with open(B.OUT / "shown_names.csv", encoding="utf-8", newline="") as fh:
            picked = {r["funder_id"]: r["shown_name"] for r in B.csv.DictReader(fh)}
    parts, as_shown = defaultdict(list), defaultdict(Counter)
    for x, y in con.execute("SELECT from_id, into_id FROM funder_merge"):
        parts[y].append(x)
    for i, n in con.execute("SELECT funder_id, raw_donor_name FROM contribution WHERE raw_donor_name != ''"):
        as_shown[i][n] += 1
    people = {a["fid"] for a in gifts if a["key"][0] == "i"} - {a["fid"] for a in gifts if a["key"][0] == "o"}
    nodes = {}
    for c in latest:
        i = "va-cf-" + c
        fid = B.by_count(Counter({x: v for x, v in funder_of[i].items() if x in shown}))
        nodes[i] = {"id": i, "name": B.in_full(name_of[c], spell.get(i, {})), "kind": "committee", "ctype": CTYPE[latest[c]["CommitteeType"].lower()], "code": c,
                    "funder_id": fid[0][0] if fid else "", "politician_id": who.get(c, ("", ""))[0], "member_id": who.get(c, ("", ""))[1]}
    for i, s in spell.items():
        if i not in nodes:
            kind, ctype, _ = L.kind_of(i in people, list(s), {})
            nodes[i] = {"id": i, "name": B.shown_name(as_shown.get(i) or s, [i, *parts[i]], picked), "ctype": ctype, "code": "",
                        "kind": {"individual": "person", "political committee": "committee"}.get(kind, "organisation"),
                        "funder_id": i if i in shown else "", "politician_id": "", "member_id": ""}
    for i, n in nodes.items():  # no source yet says anyone's donors are undisclosed, so 'not-disclosed' is never written
        n.update({"in": round(total_in[i], 2), "out": round(total_out[i], 2), "ends": "" if n["code"] else "no-filing"})
    write(con, nodes, flows, spell, reported, last_day, m)
    kept = {a["donor"]: a["fid"] for a in gifts if a["donor"]}
    write_families(in_kin, nodes, kept, m)
    con.close()

    OUT.mkdir(parents=True, exist_ok=True)
    maybe = possible(gifts, paid, names, name_of, held, m)
    cols = ["donor_id", "donor_name", "gifts", "dollars", "committee_code", "committee_name", "why_listed",
            "gifts_the_committee_also_reports_paying", "dollars_it_also_reports_paying", "same_your_decision"]
    B.write_csv(OUT / "possible_committee_donors.csv", cols,
                B.keep_answers(OUT / "possible_committee_donors.csv", cols, maybe, ["donor_id", "committee_code"]))
    flagged = flagged_people(gifts)
    B.write_csv(OUT / "flagged_individuals.csv", ["name_as_filed", "gifts", "dollars", "shown"], flagged)
    m["names_flagged_individual_that_read_as_a_committee"] = {"spellings": len(flagged), "dollars": round(sum(r[2] for r in flagged), 2)}
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    if not (QUEUE.parents[1] / "answers.json").exists():  # questions the user has begun to answer stay as asked
        QUEUE.write_text(json.dumps(questions(maybe, flagged), indent=1, ensure_ascii=False))
    crosscheck(gifts, paid, name_of, last_filed, m)
    (OUT / "measurements.json").write_text(json.dumps(m, indent=1, sort_keys=True))
    print(json.dumps(m, indent=1, sort_keys=True))


def main():
    build("--keep-ids" in sys.argv[1:])


if __name__ == "__main__":
    main()
