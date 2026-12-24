"""Politicians of Virginia's state government: everyone who ran for one of the five offices the user agreed
(2026-12-20: Governor, Lieutenant Governor, Attorney General, Senator, Delegate), losers included, from the candidate
committees in the Department of Elections filings. Adds to app/trackva.db (run after build_money.py):

  office      one row per seat: us-va-office-governor, ..., us-va-office-senate-12, us-va-office-house-80
  election    one contest: an office and a cycle (month/year); a month other than November is a special election
  politician  one person. A sitting member keeps the member id (through the committees build_money.py matched);
              anyone else gets va-politician-<hash of the name>, grouped only on an identical name key
  candidacy   a politician running in an election through one committee (a committee that filed under two
              election cycles is two candidacies), with its result (below)
  governor_action  the governor's acts on each bill, from the LIS bill history: approved (with the chapter), vetoed,
              recommended amendments or a substitute; politician_id is the governor in office that day
  result      every candidate in every contest for the five offices on the Department of Elections results site
              (2023 primaries onward; governments/us-va/fetch/results_fetch.py): votes and the Department's winner flag

A candidacy's result comes from the last contest for the same seat, in the cycle's year up to its month, whose
candidate list holds the same person: same last name and a shared given name or first initial, or else the only
candidate with that last name. A report that names no office takes the chamber of the member whose committee it is,
else the one its committee's name gives ('... for Delegate'); one with no district takes the district another report
of the same committee in the same cycle gave, else the member's seat. Two names are one person only when the
ledger says so (join_people.py proposes; possible_same_politician in the printout counts what may be left).

Run: python3 -I governments/us-va/normalize/build_politicians.py
"""
import collections, csv, hashlib, json, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
sys.path[:0] = [str(Path(__file__).resolve().parent), str(W / "raters")]  # -I leaves the script's folder off the path
import ledger as LG  # noqa: E402
import lis  # noqa: E402
import money_load as L  # noqa: E402
import people as PE  # noqa: E402
from offices_research import office  # noqa: E402

DB = W / "app/trackva.db"
RAW = W / "data/samples/01_contributions/raw"
JUR = "va"
STATEWIDE = {"Governor": "governor", "Lieutenant Governor": "lieutenant-governor", "Attorney General": "attorney-general"}
COLS = ("ReportId", "ReportUID", "AmendmentCount", "CommitteeCode", "CommitteeName", "CommitteeType", "CandidateName",
        "Party", "OfficeSought", "District", "ElectionCycle")  # no address, phone or email column is read
SCHEMA = """
DROP TABLE IF EXISTS office; DROP TABLE IF EXISTS election; DROP TABLE IF EXISTS politician; DROP TABLE IF EXISTS candidacy;
CREATE TABLE office (id TEXT PRIMARY KEY, jurisdiction TEXT, name TEXT, body TEXT, district TEXT, source TEXT);
CREATE TABLE election (id TEXT PRIMARY KEY, office_id TEXT, cycle TEXT, kind TEXT);
CREATE TABLE politician (id TEXT PRIMARY KEY, jurisdiction TEXT, name TEXT, member_id TEXT, basis TEXT);
CREATE TABLE candidacy (politician_id TEXT, election_id TEXT, committee_code TEXT, committee_name TEXT, party TEXT,
                        name_raw TEXT, result TEXT, source TEXT, votes INTEGER, result_source TEXT, PRIMARY KEY (politician_id, election_id, committee_code));
DROP TABLE IF EXISTS governor_action;
CREATE TABLE governor_action (bill_id TEXT, date TEXT, action TEXT, chapter TEXT, line TEXT, politician_id TEXT);
DROP TABLE IF EXISTS result;
CREATE TABLE result (contest TEXT, date TEXT, stage TEXT, primary_party TEXT, office_id TEXT, candidate TEXT, party TEXT,
                     votes INTEGER, contest_votes INTEGER, winner INTEGER, official INTEGER, source TEXT, winner_basis TEXT);
"""
RESULTS = W / "data/samples/11_results/raw"
TERMS = W / "governments/us-va/terms.csv"  # who held a statewide office from when to when, each with its page
RESULTS_URL = "https://enr.elections.virginia.gov/results/public/virginia/elections/"
SUFFIX = {"jr", "sr", "ii", "iii", "iv"}


def office_id(name, district):
    """The seat a committee runs for, or None when a district is needed and not given."""
    if name in STATEWIDE:
        return f"us-va-office-{STATEWIDE[name]}", ""
    n = L.district_no(district)
    return (f"us-va-office-{'senate' if name == 'Senator' else 'house'}-{n}", n) if n else (None, "")


def cycle(text):
    """'11/2025' -> ('2025-11', 'general'); '1/2024' -> ('2024-01', 'special')."""
    m = re.fullmatch(r"(\d{1,2})/(\d{4})", text.strip())
    return (f"{m.group(2)}-{int(m.group(1)):02d}", "general" if m.group(1) == "11" else "special") if m else ("", "")


assert office_id("Senator", "State Senate - 33rd District") == ("us-va-office-senate-33", "33") and office_id("Delegate", "") == (None, "")
assert office_id("Governor", "") == ("us-va-office-governor", "") and cycle("1/2024") == ("2024-01", "special") and cycle("11/2025")[1] == "general"


TITLE = re.compile(r"^(?:(?:mr|mrs|ms|miss|dr|hon|honorable|the|attorney|col(?:onel)?|(?:lt\.? )?gov(?:ernor)?|del(?:egate)?|sen(?:ator)?|rev)\.?\s+)+", re.I)


def shown(name):
    """The name without the titles typed before it: 'Lt Gov Winsome Earle-Sears' -> 'Winsome Earle-Sears'. Two slips of the state's files are
    mended: a nickname whose quotes moved ('Thomas Tag" Greason"'), and a name typed all in one case."""
    name = re.sub(r'^([^"]*?)(\S+)" ([^"]*)"$', r'\1"\2" \3', TITLE.sub("", name).strip() or name)
    name = re.sub(r"(?<=[a-zA-Z]) \d+$", "", name)
    if name in (name.upper(), name.lower()):
        name = " ".join(w.upper() if re.fullmatch(r"(?i)[ivx]+|jd", w) else w.title() for w in name.split())
    return name


assert shown("Lt Gov Winsome Earle-Sears") == "Winsome Earle-Sears" and shown("Mr. Paul Richard Davis") == "Paul Richard Davis"
assert shown('Thomas Tag" Greason"') == 'Thomas "Tag" Greason' and shown("COL. JAMES LEWIS LESLIE") == "James Lewis Leslie" and shown("robert houck III") == "robert houck III"
assert shown("LEONARD MYERS II") == "Leonard Myers II" and shown('Richard C. "Rip" Sullivan, Jr.') == 'Richard C. "Rip" Sullivan, Jr.'
assert shown("Mr Merle Travis Rutledge Jr") == "Merle Travis Rutledge Jr" and shown("Delia Smith") == "Delia Smith"


def contest_office(name):
    """The seat a results contest is for: 'Member, Senate of Virginia (12th District)' -> us-va-office-senate-12."""
    if name in STATEWIDE:
        return f"us-va-office-{STATEWIDE[name]}"
    m = re.fullmatch(r"Member, (Senate of Virginia|House of Delegates) \((\d+)(?:st|nd|rd|th) District\)", name)
    return m and f"us-va-office-{'senate' if m.group(1).startswith('Senate') else 'house'}-{int(m.group(2))}"


def stage(election_id):
    """'2025-June-Democratic-Primary' -> ('primary', 'Democratic'); '2023DEMPRI' -> ('primary', 'Democratic')."""
    if re.search(r"(?i)primary|PRI$", election_id):
        return "primary", "Democratic" if re.search(r"(?i)dem", election_id) else "Republican"
    return ("general", "") if re.search(r"(?i)gen", election_id) else ("special", "")


def person(name):
    """(last name, given names) with titles, initials' dots and Jr/II dropped: 'John J. Reid, II' -> ('reid', ['john', 'j'])."""
    toks = [t for t in re.findall(r"[a-z][a-z'\-]*", shown(name).lower().replace(".", "")) if t not in SUFFIX]
    return (toks[-1], toks[:-1]) if toks else ("", [])


def same_person(a, b):
    (la, ga), (lb, gb) = person(a), person(b)
    if la != lb or not ga or not gb:
        return False
    fa, fb = ga[0], gb[0]  # first given names equal, one the other's initial, or a shared full given name
    return fa == fb or (min(len(fa), len(fb)) == 1 and fa[0] == fb[0]) or bool({g for g in ga if len(g) > 1} & {g for g in gb if len(g) > 1})


assert contest_office("Member, House of Delegates (80th District)") == "us-va-office-house-80" and contest_office("Mayor") is None
assert stage("2023REPPRI") == ("primary", "Republican") and stage("2023-Nov-Gen")[0] == "general" and stage("2026-January-6-Special")[0] == "special"
assert same_person("Abigail D. Spanberger", "Abigail Spanberger") and same_person("John J. Reid, II", "John Joseph Reid II")
assert not same_person("Mark Levine", "Mary Levine") and same_person("Lt Gov Winsome Earle-Sears", "Winsome Earle-Sears")


def load_results(con):
    """Every contest for the five offices from the fetched election files into the result table; returns the rows."""
    rows = []
    for f in sorted(RESULTS.glob("*.json")):
        if f.name == "elections.json":
            continue
        d = json.loads(f.read_text())
        st, party = stage(f.stem)
        for b in d["ballotItems"]:
            oid = contest_office(b["name"][0]["text"])
            if not oid:
                continue
            for o in b["summaryResults"]["ballotOptions"]:
                if o["isWriteIn"]:
                    continue
                rows.append((b["name"][0]["text"], d["election"]["electionDate"][:10], st, party, oid, o["name"][0]["text"],
                             ((o.get("party") or {}).get("name") or [{}])[0].get("text", ""), o["voteCount"], b["voteTotal"],
                             None if o["isWinner"] is None else int(o["isWinner"]), int(bool(d["election"]["isOfficialResults"])), RESULTS_URL + f.stem))
    rows = [r + ("the Department's winner flag",) for r in rows]
    # An official contest whose file flags no winner at all (the 2023 primaries): the most votes, if no tie, wins.
    contests = collections.defaultdict(list)
    for i, r in enumerate(rows):
        contests[(r[0], r[1], r[3], r[11])].append(i)
    for idx in contests.values():
        cs = [rows[i] for i in idx]
        if all(c[9] is None for c in cs) and all(c[10] for c in cs):
            top = max(c[7] for c in cs)
            for i in idx:
                won = int(rows[i][7] == top) if sum(c[7] == top for c in cs) == 1 else None
                rows[i] = rows[i][:9] + (won,) + rows[i][10:12] + ("most votes; the Department's file flags no winner",)
    con.executemany("INSERT INTO result VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    return rows


def matches(name, others):
    """The names in others that are this person: same_person, or else the only one with the same last name."""
    hit = [o for o in others if same_person(name, o)]
    return hit or [o for o in others if person(o)[0] == person(name)[0]][:1] if sum(person(o)[0] == person(name)[0] for o in others) == 1 else hit


assert matches("Josh E. Thomas", ["Joshua Thomas", "Greg Gorham"]) == ["Joshua Thomas"] and matches("Ann Lee", ["Bob Lee", "Cy Lee"]) == []


def outcome(cand, office_id, cyc, results, last_date):
    """(result, votes, source) for one candidacy; see the module notes."""
    if cyc > last_date[:7]:
        return "election not held yet", None, ""
    if cyc < min(r[1] for r in results)[:7]:  # the state's results site begins in 2023, and its older one refuses AI readers
        return "result not found by us", None, ""
    here = [r for r in results if r[4] == office_id and r[1][:4] == cyc[:4] and r[1][:7] <= cyc]
    hit = [r for r in here if matches(cand, [x[5] for x in here if x[0] == r[0] and x[1] == r[1]]) == [r[5]]]
    if not hit:
        return "not on a ballot found by us", None, ""
    r = max(hit, key=lambda r: r[1])
    text = ("winner not declared in" if r[9] is None else "won" if r[9] else "lost") + (f" the {r[3]} primary" if r[2] == "primary" else " the special election" if r[2] == "special" else "")
    return text + ("" if r[10] else " (results not yet official)"), r[7], r[11]


GOV_ACT = ((r"Approved by Governor\s*-\s*Chapter\s*(\d+)", "approved"), (r"^Vetoed by Governor$", "vetoed"),
           (r"^Governor's Recommendation$", "recommended amendments"), (r"Governor's substitute printed", "recommended a substitute"))


def governor_act(line):
    """('approved', '12') for 'Approved by Governor-Chapter 12 (effective 7/1/26)'; None for any other history line."""
    for pat, act in GOV_ACT:
        m = re.search(pat, line.strip())
        if m:
            return act, (m.group(1) if m.groups() else "")
    return None


def inauguration(year):
    """A governor elected in November of year takes office the Saturday after the second Wednesday of the next January."""
    import datetime
    d = datetime.date(year + 1, 1, 1)
    wed = d + datetime.timedelta(days=(2 - d.weekday()) % 7 + 7)
    return (wed + datetime.timedelta(days=3)).isoformat()


assert governor_act("Approved by Governor - Chapter 7 (effective - see bill)") == ("approved", "7") and governor_act("Vetoed by Governor") == ("vetoed", "")
assert governor_act("Governor's Action Deadline 11:59 p.m., April 13, 2026") is None and inauguration(2025) == "2026-01-17" and inauguration(2021) == "2022-01-15"


def terms(con, as_listed=False, named=False):
    """[(office, first day, politician id)], oldest first (or in the file's order): every holder of a statewide office in terms.csv. named: with the name terms.csv gives."""
    won = {(o, inauguration(int(c[:4]))): p for o, p, c in con.execute("""SELECT o.name, c.politician_id, e.cycle FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id
           WHERE o.body = 'statewide' AND c.result = 'won'""")}
    out = []
    for r in csv.DictReader(open(TERMS, encoding="utf-8", newline="")):
        fitting = {p for p, n in con.execute("SELECT DISTINCT p.id, p.name FROM politician p JOIN candidacy c ON c.politician_id = p.id JOIN election e ON e.id = c.election_id WHERE e.office_id = ?",
                                           ("us-va-office-" + STATEWIDE[r["office"]],)) if PE.fits(r["name"], n)}
        who = {won[r["office"], r["from"]]} if (r["office"], r["from"]) in won else fitting  # results decide where we have them: a ballot may say Jay and a filing Jerrauld
        assert len(who) == 1, ("a holder in terms.csv must be one politician we know", r["name"], who)
        out.append((r["office"], r["from"], who.pop(), *([r["name"]] if named else [])))
    assert {(o, d, p) for (o, d), p in won.items()} <= {t[:3] for t in out}, "terms.csv lacks a winner of our results, or gives another first day"
    return out if as_listed else sorted(out, key=lambda t: t[1])


def governor_actions(con):
    """The governor's acts on every bill we hold into governor_action, each tied to the governor then in office."""
    held = [t for t in terms(con) if t[0] == "Governor"]
    rows = []
    for bid, b in lis.bills().items():
        for day, line, *_ in b["lines"]:
            if act := governor_act(re.sub(r"^[HSG] ", "", line)):
                y, m, d = lis.iso_year(day)
                date = f"{y}-{m:02d}-{d:02d}"
                holder = [p for _, start, p in held if start <= date]
                assert holder, ("no governor we know took office before", date)
                rows.append((bid, date, act[0], act[1], line, holder[-1]))
    con.executemany("INSERT INTO governor_action VALUES (?,?,?,?,?,?)", rows)
    return collections.Counter(r[2] for r in rows)


def name_key(name):
    last, given = L.person_key(name)
    return last + "|" + " ".join(sorted(given))


KEPT = LG.people(W)  # {id folded in: id kept}: one person who held two ids


def name_id(name):
    """A hash of the name key, so the same name gives the same id."""
    return f"{JUR}-politician-" + hashlib.sha1(name_key(name).encode()).hexdigest()[:10]


def politician_id(name):
    """The id of whoever ran under this name: a member's id when the ledger says it is a member."""
    return KEPT.get(name_id(name), name_id(name))


def five(office_sought, committee_name):
    """Which of the five offices a report is for, or None: a blank or placeholder office falls back on the committee's
    own name ('... for Delegate'). Used by build_money.py, which has no member to fall back on for a non-member."""
    o = office(office_sought)
    if o == "not named":
        o = {"H": "Delegate", "S": "Senator"}.get(L.chamber(office_sought, committee_name))
    return o if o in ("Senator", "Delegate", *STATEWIDE) else None


def build():
    reports = []
    for f in sorted(p / "Report.csv" for p in RAW.iterdir() if L.MONTHS.match(p.name)):
        for r in L.read_cols(f, COLS):
            if r and not L.is_test(r) and r["CommitteeType"].strip().lower().startswith("candidate") and office(r["OfficeSought"]) in ("Senator", "Delegate", "not named", *STATEWIDE):
                reports.append(r)
    latest = {}  # (committee, cycle) -> its latest report in that cycle: a committee that ran twice is two candidacies
    for r in L.latest(reports).values():
        k = (r["CommitteeCode"], r["ElectionCycle"].strip())
        if k not in latest or int(r["ReportId"]) > int(latest[k]["ReportId"]):
            latest[k] = r
    con = sqlite3.connect(DB)
    member_of = dict(con.execute("SELECT code, member_id FROM campaign_committee"))
    # build_money.py gave each non-member committee its politician id (its money is filed under it): the same id here
    committee_pol = dict(con.execute("SELECT code, politician_id FROM committee_politician WHERE member_id = ''"))
    seat = {m: (b, d) for m, b, d in con.execute("SELECT id, body, district FROM member")}
    any_district = {}  # (committee, cycle) -> a district any of its reports in that cycle gave
    for r in reports:
        if L.district_no(r["District"]):
            any_district.setdefault((r["CommitteeCode"], r["ElectionCycle"].strip()), r["District"])
    lis_name = dict(con.execute("SELECT id, name FROM names WHERE kind = 'legislator' AND valid_to IS NULL"))  # a member is shown under the LIS name
    con.executescript(SCHEMA)
    offices, elections, people, rows, skipped = {}, {}, {}, [], collections.Counter()
    for (code, _), r in sorted(latest.items()):
        oname = office(r["OfficeSought"])
        if oname == "not named":  # a blank or placeholder office: the member the committee belongs to, else its own name
            ch = seat.get(member_of.get(code), ("",))[0][:1] or L.chamber(r["OfficeSought"], r["CommitteeName"])
            oname = {"H": "Delegate", "S": "Senator"}.get(ch)
            if not oname:
                skipped["no office named"] += 1
                continue
        oid, district = office_id(oname, r["District"] or any_district.get((code, r["ElectionCycle"].strip()), "")
                                  or (seat.get(member_of.get(code), ("", ""))[1] if code in member_of else ""))
        cyc, kind = cycle(r["ElectionCycle"])
        if not oid or not cyc:
            skipped["no district" if not oid else "no cycle"] += 1
            continue
        offices[oid] = (oid, JUR, oname, "Senate" if oname == "Senator" else "House" if oname == "Delegate" else "statewide", district,
                        "data/offices/us-va/ (governments/us-va/normalize/offices_research.py)")
        eid = f"us-va-election-{oid.removeprefix('us-va-office-')}-{cyc}"
        elections[eid] = (eid, oid, cyc, kind)
        name = re.sub(r"\s+", " ", r["CandidateName"]).strip()
        pid = member_of.get(code) or committee_pol.get(code) or politician_id(name)
        people.setdefault(pid, (pid, JUR, lis_name.get(pid, shown(name)), pid if code in member_of else "", "member's own committee, matched by build_money.py" if code in member_of else "identical name key across committees"))
        rows.append((pid, eid, code, r["CommitteeName"].strip(), L.PARTY.get(r["Party"].strip(), r["Party"].strip()), name, "not found by us",
                     f"https://cfreports.elections.virginia.gov/Report/Index/{r['ReportId']}"))
    con.executemany("INSERT INTO office VALUES (?,?,?,?,?,?)", offices.values())
    con.executemany("INSERT INTO election VALUES (?,?,?,?)", elections.values())
    con.executemany("INSERT INTO politician VALUES (?,?,?,?,?)", people.values())
    for code, pid, name in con.execute("SELECT code, politician_id, name FROM committee_politician WHERE member_id = ''"):
        people.setdefault(pid, (pid, JUR, shown(name), "", "identical name key across committees"))  # money but no candidacy kept
    results = load_results(con)
    ballot = {}  # (politician, election) -> the ballot's spelling, when one person filed under another
    last_date = max(r[1] for r in results)
    # Everyone on an official ballot is a politician, a committee found or not (2023 candidates often filed nothing
    # in the files since): a ballot name no candidacy for the same seat and year matches becomes one.
    filed = collections.defaultdict(list)
    for r in rows:
        filed[(elections[r[1]][1], elections[r[1]][2][:4])].append(r[5])
    for r in sorted(results, key=lambda r: (r[1], r[0], r[5])):
        if matches(r[5], filed[(r[4], r[1][:4])]):
            continue
        cyc = f"{r[1][:4]}-11" if r[2] != "special" else r[1][:7]
        eid = f"us-va-election-{r[4].removeprefix('us-va-office-')}-{cyc}"
        elections.setdefault(eid, (eid, r[4], cyc, "general" if r[2] != "special" else "special"))
        oname = r[0] if r[0] in STATEWIDE else "Senator" if "Senate" in r[0] else "Delegate"
        district = "" if r[0] in STATEWIDE else r[4].rsplit("-", 1)[1]
        offices.setdefault(r[4], (r[4], JUR, oname, "Senate" if oname == "Senator" else "House" if oname == "Delegate" else "statewide", district,
                                  "the official results (governments/us-va/fetch/results_fetch.py)"))
        name = shown(r[5])
        member = [m for m, n in lis_name.items() if same_person(r[5], n)]  # a member on the ballot keeps the member id
        pid = politician_id(name)
        if pid in lis_name or len(member) == 1:
            pid = pid if pid in lis_name else member[0]
            people.setdefault(pid, (pid, JUR, lis_name[pid], pid, "a member, matched to the ballot by name"))
        else:
            people.setdefault(pid, (pid, JUR, name, "", "on an official ballot; no campaign committee found in the filings since 2012"))
            if name_id(name) == pid:  # a person joined from several records shows the name of the one kept
                people[pid] = (*people[pid][:2], name, *people[pid][3:])
        if any(x[:2] == (pid, eid) for x in rows):
            ballot[pid, eid] = r[5]
            continue
        rows.append((pid, eid, "", "", r[6] or r[3], r[5], "", r[11]))
        filed[(r[4], r[1][:4])].append(r[5])
    con.execute("DELETE FROM office"); con.execute("DELETE FROM election"); con.execute("DELETE FROM politician")
    con.executemany("INSERT INTO office VALUES (?,?,?,?,?,?)", offices.values())
    con.executemany("INSERT INTO election VALUES (?,?,?,?)", elections.values())
    con.executemany("INSERT INTO politician VALUES (?,?,?,?,?)", people.values())
    cycles = {e[0]: (e[1], e[2]) for e in elections.values()}
    ends = [outcome(ballot.get(r[:2], r[5]), *cycles[r[1]], results, last_date) for r in rows]
    rows = [(*r[:6], end[0], r[7], *end[1:]) for r, end in zip(rows, ends)]
    con.executemany("INSERT INTO candidacy VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
    for r, (held, since, pid) in zip(csv.DictReader(open(TERMS, encoding="utf-8", newline="")), terms(con, True)):  # someone in office before our results begin was elected all the same
        con.execute("UPDATE candidacy SET result = 'took office', result_source = ? WHERE politician_id = ? AND result = 'result not found by us' AND election_id = ?",
                    (r["source_url"], pid, f"us-va-election-{STATEWIDE[held]}-{int(since[:4]) - 1}-11"))
    con.commit()
    tally = collections.Counter(r[6] for r in rows)
    acts = governor_actions(con)
    con.commit()
    print("governor's actions:", dict(acts))
    # Check: the winners of the 2025 House general are this session's delegates, so nearly all must be members.
    won = con.execute("""SELECT COUNT(*), SUM(p.member_id != '') FROM candidacy c JOIN politician p ON p.id = c.politician_id
                         JOIN election e ON e.id = c.election_id WHERE e.cycle = '2025-11' AND e.office_id LIKE '%house%' AND c.result = 'won'""").fetchone()
    assert won == (100, 100), won  # 2025: all 100 seats; every winner a member
    print(f"results: {len(results)} candidate lines; candidacies {dict(tally.most_common())}; 2025 House winners {won[0]}, members {won[1]}")
    # Possibly one person under two ids: same last name and first given name, different ids. For raters, not merged.
    by = collections.defaultdict(set)
    for pid, _, name, _, _ in people.values():
        last, given = L.person_key(name)
        by[(last, min(given) if given else "")].add(pid)
    maybe = sum(1 for ids in by.values() if len(ids) > 1)
    members = con.execute("SELECT COUNT(*) FROM member").fetchone()[0]
    seated = con.execute("SELECT COUNT(DISTINCT member_id) FROM politician WHERE member_id != ''").fetchone()[0]
    print(f"offices {len(offices)}, elections {len(elections)}, politicians {len(people)} ({seated} of {members} members), "
          f"candidacies {len(rows)}; skipped {dict(skipped)}; possible_same_politician groups {maybe}")
    con.close()


if __name__ == "__main__":
    build()
