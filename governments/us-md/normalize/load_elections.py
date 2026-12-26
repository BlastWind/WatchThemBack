"""Maryland's elected offices, elections, candidates and results, read into the standard tables (build/tables.py, OFFICES). Run after build_money.py;
it works without money too. Sources: the State Board of Elections' result files (fetch/elections.py) and the Maryland Manual's page of each sitting
judge (fetch/courts.py). Rules and traps: ../record.md, "Elections" and "Judges"."""
import csv, functools, re, sqlite3, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(W / "build"), str(W / "raters")]
import government as G, names as L, tables  # noqa: E402

RAW, COURTS = W / "data/samples/22_md_elections/raw", W / "data/samples/26_md_courts/raw"
SBE, MANUAL = "https://elections.maryland.gov/elections/", "https://msa.maryland.gov/msa/mdmanual/"
CIRCUIT, APPEALS, SUPREME = "Circuit Court Judge", "Appellate Court Judge", "Supreme Court Justice"
JUDGES = {CIRCUIT, APPEALS, SUPREME}
AT_LARGE = "at large"
# (file, month, kind, page with a link to it): the State's six offices are read from 2022 on, judges from every one
FILES = [("GG26_LegislativeBreakDown.csv", "2026-11", "general", "2026/election_data/index.html"), ("GP26_LegislativeBreakDown*.csv", "2026-06", "primary", "2026/election_data/index.html"),
         ("PG24_LegislativeBreakDown.csv", "2024-11", "general", "archive/2024/election_data/index.html"),
         ("GG22_LegislativeBreakDown.csv", "2022-11", "general", "archive/2022/election_data/index.html"), ("GP22_LegislativeBreakDown*.csv", "2022-07", "primary", "archive/2022/election_data/index.html"),
         *((f"State_Congressional_Districts_{y}_General.csv", f"{y}-11", "general", f"archive/{y}/election_data/index.html") for y in (2020, 2018, 2016, 2014, 2012))]
OFFICE = {"Comptroller": "Comptroller", "Attorney General": "Attorney General", "State Senator": "Senator", "House of Delegates": "Delegate"}
PARTY = {"DEM": "D", "REP": "R", "GRN": "Green", "LIB": "Libertarian", "WCP": "Working Class", "UNA": "Unaffiliated"}  # the page prints any other word as it is
# elected in November and gave the seat up before the new term's first session: the State's own page says so
LEFT = {("2022-11", "Delegate", "Eric Luedtke"): MANUAL + "08conoff/gov/staff/former/html/msa15447.html"}  # in the House to 11 January 2023, on the Governor's staff from 18 January
COUNTIES = {}  # the files' own number -> name


def office_of(name, district, county):
    """[(office, district)] a result line is about, by the names the files have used since 2012; [] for an office not agreed for this report."""
    name = " ".join(name.split())
    if name == "Governor / Lt. Governor":
        return [("Governor", ""), ("Lieutenant Governor", "")]
    if name in OFFICE and (name != "Comptroller" or county == "00"):  # Baltimore City elects a comptroller too
        return [(OFFICE[name], re.sub(r"\b0+(?=\d)", "", district.replace("Legislative District", "").strip()))]
    if name in ("Judge Circuit Court", "Judge of the Circuit Court"):
        return [(CIRCUIT, COUNTIES[county])]
    at_large = re.search(r"at L", name, re.I)
    where = AT_LARGE if at_large else f"Appellate Circuit {int(re.sub(r'[^0-9]', '', district) or 0)}"
    if name in ("Judge Court of Appeals", "MD Supreme Court", "Appellate Judge"):  # the Court of Appeals became the Supreme Court of Maryland on 14 December 2022
        return [(SUPREME, where)]
    if re.match(r"Judge Spec(ial)? Appeal|Appeals Judge MD", name):
        return [(APPEALS, where)]
    return []


COUNTIES["04"] = "Baltimore County"
assert office_of("House of Delegates", "Legislative District 01A", "") == [("Delegate", "1A")] and office_of("Judge of the Circuit Court", "03", "04") == [(CIRCUIT, "Baltimore County")]
assert office_of("Judge Spec Appeal at Lg", "", "00") == [(APPEALS, AT_LARGE)] and office_of("MD Supreme Court", "04", "00") == [(SUPREME, "Appellate Circuit 4")]
assert office_of("Judge Orphans' Court", "", "04") == [] == office_of("Clerk Circuit Court", "", "04")


def lines_of(path):
    """The lines of one result file as dicts, with the votes of every district added up under 'votes'."""
    for r in csv.DictReader(open(path, encoding="utf-8-sig", errors="replace", newline="")):
        r = {(k or "").strip(): (v or "").strip() if isinstance(v, str) else "" for k, v in r.items()}
        first = list(r).index("Write-In?" if "Write-In?" in r else "Winner") + 1
        yield {**r, "votes": sum(int(v.replace(",", "")) for v in list(r.values())[first:] if re.fullmatch(r"[\d,]+", v))}


@functools.cache
def ballot():
    """Everyone on a ballot for an office of this report: [{office, district, name, party, cycle, kind, votes, against, won, page, contest}], newest first.
    A judge stands in both parties' primaries, so a judge has no party here, and is one line for both."""
    for path in sorted(RAW.glob("*_LegislativeBreakDown*.csv")):
        for r in lines_of(path):
            COUNTIES.setdefault(r["County"], r["County Name"].replace("Saint", "St."))
    out = {}
    for pattern, cycle, kind, page in FILES:
        paths = sorted(RAW.glob(pattern))
        assert paths, f"{pattern} is not here: run fetch/elections.py"
        for path in paths:
            for r in lines_of(path):
                if r.get("Write-In?") == "Y" or r["Candidate Name"] in ("Other Write-Ins", ""):  # no candidate's own total: write-ins are one line
                    continue
                for i, (office, district) in enumerate(office_of(r["Office Name"], r["Office District"], r["County"])):
                    if office not in JUDGES and cycle < "2022":
                        continue
                    who = r["Candidate Name"].split(" and ")[i] if office in ("Governor", "Lieutenant Governor") else r["Candidate Name"]
                    who = re.sub(r" *\([^)]*(County|City)\)$", "", who)  # 'Jeff Ghrist (Caroline County)', where a district's seats are spread over counties
                    key = (cycle, kind, office, district, L.name_key(who), "" if office in JUDGES else r["Party"])
                    x = out.setdefault(key, {"office": office, "district": district, "name": " ".join(who.split()), "party": "" if office in JUDGES else PARTY.get(r["Party"], ""), "filed_party": "" if office in JUDGES else r["Party"],
                                             "cycle": cycle, "kind": kind, "votes": 0, "against": 0, "won": [], "page": SBE + page})
                    against = r.get("Vote Type (FOR=1,AGAINST=2)") == "2"
                    x["against" if against else "votes"] += r["votes"]
                    if not against:
                        x["won"].append((r["Party"], r["Winner"] == "Y"))
    spelled = defaultdict(list)  # one person who stood for one seat twice, by two spellings, goes by the newer: 'William Joseph Wivell' in 2022, 'William J. Wivell' in 2026
    for x in out.values():
        held = spelled[x["office"], x["district"]]
        x["filed_name"], x["name"] = x["name"], next((n for n, races in held if fits(n, x["name"]) and (n == x["name"] or (x["cycle"], x["kind"]) not in races)), x["name"])
        races = next((r for n, r in held if n == x["name"]), None)
        if races is None:
            held.append((x["name"], races := set()))
        races.add((x["cycle"], x["kind"]))
    return list(out.values())


def fits(a, b):
    """Whether two spellings can be one person's: the same last name, and a given name, a known nickname or a short form ('Chris', 'Christopher') in common."""
    a, b = plain(a), plain(b)
    (la, ga), (lb, gb) = L.person(a), L.person(b)
    return la == lb and bool(L.name_rule(a, b) or L.same_person(a, b) or any(min(len(x), len(y)) > 2 and (x.startswith(y) or y.startswith(x)) for x in ga[:1] for y in gb[:1]))


plain = lambda t: unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()  # filings drop accents: PENA-MELNYK
assert fits("Chris Adams", "Christopher T. Adams") and fits("Joseline A. Peña-Melnyk", "Joseline Pena-Melnyk") and not fits("Kevin Hornberger", "Danielle Hornberger")


def result_of(x):
    """What the ballot decided, in the words candidacy.result allows."""
    won = any(w for _, w in x["won"])
    if x["office"] in (APPEALS, SUPREME):  # no opponent: voters say yes or no to keeping the judge
        return f"{'won' if won else 'lost'} the retention vote, {x['votes']:,} yes to {x['against']:,} no"
    if x["kind"] == "general":
        return "won" if won else "lost"
    if x["office"] in JUDGES:
        return "won the primary" if won else "lost the primary"
    return f"{'won' if won else 'lost'} the {({'D': 'Democratic', 'R': 'Republican'}).get(x['party'], x['filed_party'])} primary"


# ---- the judges who sit now ---------------------------------------------------------------------------------

MONTHS = "January February March April May June July August September October November December".split()
WHEN = r"(?:(" + "|".join(MONTHS) + r")\.? )?(?:(\d{1,2}),? )?(\d{4})"
SINCE = "since " + WHEN
ABBREVIATED = re.compile(r"\b(Jan|Feb|Aug|Sept|Oct|Nov|Dec)\.? (?=\d)")
text_of = lambda path: ABBREVIATED.sub(lambda m: next(x for x in MONTHS if x.startswith(m[1])) + " ", G.clean(re.sub(r"(?s)<(script|style).*?</\1>", "", path.read_text(encoding="utf-8", errors="replace"))))


def since_of(text, court):
    """The day a judge joined a court, as exactly as their page says it: '2014-03-18', '2023-07' or ''. Whoever runs a court is listed by that post,
    with their first years on the court in brackets after it; without brackets they joined it in that post."""
    day = lambda m: m[3] + (f"-{MONTHS.index(m[1]) + 1:02d}" if m[1] else "") + (f"-{int(m[2]):02d}" if m[1] and m[2] else "")
    plain_text = re.sub(r"\([^)]*\)", "", text)
    if m := re.search(r"(?<!Administrative )(?:Associate Judge|Chief Judge|Judge|Chief Justice|Justice), " + court + r"[^;.]*?" + SINCE, plain_text):
        return day(m)
    if m := re.search(r"County Administrative Judge, " + court + r"[^;(]*?since [^(;.]*?\d{4} \((?:[^)]*; )?(?:Associate )?Judge, " + WHEN + " to ", text):
        return day(m)
    m = re.search(r"County Administrative Judge, " + court + r"[^;.]*?" + SINCE, plain_text)
    return day(m) if m else ""


assert since_of("X, Associate Judge, Montgomery County Circuit Court , 6th Judicial Circuit, since February 6, 2026. Born", "Montgomery County Circuit Court") == "2026-02-06"
assert since_of("Y, County Administrative Judge, St. Mary's County Circuit Court, 7th Judicial Circuit, since November 20, 2024. Associate Judge, St. Mary's County Circuit Court, since June 2020", "St. Mary's County Circuit Court") == "2020-06"
assert since_of("Z, County Administrative Judge, Kent County Circuit Court, 1st Judicial Circuit, since March 21, 2019 (Associate Judge, October 18, 2013 to March 21, 2019).", "Kent County Circuit Court") == "2013-10-18"


@functools.cache
def sitting():
    """[{name, office, district, since, page}] for every judge the Manual lists as sitting, and the pages that say someone has left."""
    ballot()  # it learns the counties
    out, left = [], []
    for court, listing in ((SUPREME, "29ap/html/ap.html"), (APPEALS, "30sp/html/sp.html"), (CIRCUIT, "31cc/html/ccname.html")):
        raw = (COURTS / ("msa_mdmanual_" + listing.replace("/", "_"))).read_text(encoding="utf-8", errors="replace")
        seat = "" if court == CIRCUIT else r"</a>,? *(?:<i>)?(?:Chief )?(?:Judge|Justice)\b"  # the page also names clerks and members of committees
        for page, shown in re.findall(r'href="/msa/mdmanual/((?:29ap|30sp|31cc)/html/msa\d+\.html)"[^>]*>([^<]+)' + seat, raw):
            path = COURTS / ("msa_mdmanual_" + page.replace("/", "_"))
            text = text_of(path) if path.exists() else ""
            if "has moved to" in text or not text:
                left.append((shown, page))
                continue
            name = re.split(r", (?:Chief J|Associate J|Circuit Court|Supreme Court of|Appellate Court of|Maryland )", text)[0].strip()
            if court == CIRCUIT:
                at = {text.find(c.upper() + " CIRCUIT COURT"): c for c in COUNTIES.values() if c.upper() + " CIRCUIT COURT" in text}
                assert at, (page, text[:200])
                county = at[min(at)]
                since, where = since_of(text, re.escape(county) + r" Circuit Court"), county
            else:
                official = "Supreme Court of Maryland" if court == SUPREME else "Appellate Court of Maryland"
                since = since_of(text, official)
                m = re.search(official + r", (?:Chief J\w+, )?(?:(At Large)|(\d)(?:st|nd|rd|th) Appellate)", text) or re.search(r"msa/mdmanual/" + page + r'"[^>]*>[^<]*</a>[^<]*<i>[^<]*?(?:(At Large)|(\d)(?:st|nd|rd|th) Appellate)', raw)
                where = AT_LARGE if m and m[1] else f"Appellate Circuit {m[2]}" if m else ""
            row = {"name": name, "office": court, "district": where, "since": since, "page": MANUAL + page, "full": " ".join(re.findall(r"[A-Z][A-Z.'-]+", text[:250])).title()}
            if not any(x["page"] == row["page"] for x in out):
                out.append(row)
    return out, left


def alike(a, b):
    """Two spellings of a judge who holds one seat: the same last name ('Will Davis', 'William W. Davis, Jr.'), or two names in common ('Melanie Shaw Geter', 'Melanie M. Shaw')."""
    words = lambda n: {w for w in re.findall(r"[a-z]{3,}", n.lower())}
    return L.person(a)[0] == L.person(b)[0] or len(words(a) & words(b)) > 1


assert alike("Will Davis", "William W. Davis, Jr.") and alike("Donine Marie Carrington", "Donine M. Carrington-Martin") and not alike("Karen H. Mason", "Karen M. Dean")


def same_seat(a, b):
    """Two spellings of one person where the house, the district and the party are already the same: alike, and the given names start with one letter ('Cathi Forbes', 'Catherine M. Forbes')."""
    return alike(a, b) and plain(a)[:1].lower() == plain(b)[:1].lower()


assert same_seat('S. I. "Sandy" Rosenberg', "Samuel I. Rosenberg") and same_seat("Jennifer White", "Jennifer White Holland") and not same_seat("Ron James", "Mary-Dulany James")
NEW_JUDGE = "2025-11"  # an appointed judge first faces the voters at the general election a year or more after the vacancy (Constitution, Article IV, sections 5 and 5A)


# ---- the tables ---------------------------------------------------------------------------------------------


def build():
    con = sqlite3.connect(G.DB)
    tables.fresh(con, tables.OFFICES)
    members = con.execute("SELECT id, name_raw, body, district, party FROM member").fetchall()
    codes = defaultdict(list)
    for code, pid, mid, name, office in con.execute("SELECT * FROM committee_politician") if tables.holds(con, "committee_politician") else ():
        codes[pid].append((code, name))
    notes, seen = Counter(), {}

    def member_of(x):
        """The member a candidate is: the same name, for a seat in the same district or, for those who moved on, alone with that name and party."""
        hits = [m for m in members if L.name_rule(m[1], x["name"])]
        near = [m for m in hits if m[2] == G.body_of(x["office"]) and m[3] in (x["district"], "")] or [m for m in members if (m[2], m[3], m[4]) == (G.body_of(x["office"]), x["district"], x["party"]) and same_seat(m[1], x["name"])]
        same = near or [m for m in hits if x["office"] not in JUDGES and m[4] == x["party"]]
        return same[0][0] if len({m[0] for m in same}) == 1 else ""

    def add(x, result, votes, source):
        pid = member_of(x) or L.politician_id(x["name"])
        slug = "-".join(re.findall(r"[a-z0-9]+", f"{x['office']} {x['district']}".lower().replace("'", "")))
        oid, eid = f"{G.ID}-office-{slug}", f"{G.ID}-election-{slug}-{x['cycle']}{'-p' if x['kind'] == 'primary' else ''}"
        body = "Courts" if x["office"] in JUDGES else G.body_of(x["office"])
        con.execute("INSERT OR IGNORE INTO office VALUES (?,?,?,?,?,?)", (oid, G.PREFIX, x["office"], body, x["district"], MANUAL + "43const/html/04art4.html" if x["office"] in JUDGES else MANUAL + "43const/html/00const.html"))
        con.execute("INSERT OR IGNORE INTO election VALUES (?,?,?,?)", (eid, oid, x["cycle"], x["kind"]))
        con.execute("INSERT OR IGNORE INTO politician VALUES (?,?,?,?,?)", (pid, G.PREFIX, x["name"], pid if "-member-" in pid else "", "on the official results" if votes is not None else "on the Maryland Manual's list of sitting judges"))
        code, committee = next(iter(codes.get(pid, [])), ("", ""))
        done = con.execute("INSERT OR IGNORE INTO candidacy VALUES (?,?,?,?,?,?,?,?,?,?)", (pid, eid, code, committee, x["party"], x.get("filed_name", x["name"]), result, source, votes, source)).rowcount
        notes["two people under one name and seat"] += not done
        seen.setdefault((x["office"], pid), x)
        return pid

    final = {(x["cycle"][:4], x["office"], L.name_key(x["name"])) for x in ballot() if x["kind"] == "general"}
    for x in ballot():
        if x["kind"] != "general" and (x["cycle"][:4], x["office"], L.name_key(x["name"])) in final:
            continue  # whoever reached November is shown by November's result
        if x["kind"] == "primary" and result_of(x).startswith("won"):  # nominated, but not among November's candidates: 'won the primary' would read as a seat won
            notes["won a primary and not on November's ballot"] += 1
            add({**x, "cycle": x["cycle"][:4] + "-11", "kind": "general"}, "not on a ballot found by us", None, x["page"])
        elif (x["cycle"], x["office"], x["name"]) in LEFT:
            add(x, "won, then left office", x["votes"], LEFT[x["cycle"], x["office"], x["name"]])
        else:
            add(x, result_of(x), x["votes"], x["page"])

    judges, left = sitting()
    known = [(k, x) for k, x in seen.items() if k[0] in JUDGES]
    terms = []
    for j in judges:
        near = [(pid, x) for (office, pid), x in known if office == j["office"] and (office != CIRCUIT or x["district"] == j["district"])]
        same = {pid for pid, x in near if L.same_person(x["name"], j["name"])} or {pid for pid, x in near if x["cycle"] >= j["since"][:7] and (alike(x["name"], j["name"]) or alike(x["name"], j["full"]))}
        if len(same) == 1:
            pid = same.pop()
        else:
            new = j["since"] >= NEW_JUDGE
            notes["judges appointed and not voted on yet" if new else "judges whose election we did not find"] += 1
            pid = add({**j, "party": "", "cycle": j["since"][:7], "kind": "appointment"}, "took office" if new else "result not found by us", None, j["page"])
        terms.append((j["office"], j["since"], pid, j["name"]))
    for office, since, pid, name in sorted(terms, key=lambda t: t[1]):
        con.execute("INSERT INTO office_term VALUES (?,?,?,?)", (office, since, pid, name))
    holders = []
    for t in G.read_csv(G.HOME / "terms.csv"):
        pid = next((pid for (office, pid), x in seen.items() if office == t["office"] and L.same_person(x["name"], t["name"])), None) or L.politician_id(t["name"])
        con.execute("INSERT INTO office_term VALUES (?,?,?,?)", (t["office"], t["from"], pid, t["name"]))
        holders.append((t["office"], t["from"], pid))

    governor = lambda day: next((p for o, since, p in sorted(holders, reverse=True) if o == "Governor" and since <= day), "")
    for bid, day, line in con.execute("SELECT bill_id, date_raw, line FROM bill_history WHERE letter = 'G' OR line LIKE 'Approved by the Governor%' OR line LIKE 'Vetoed%'").fetchall():
        act = "vetoed" if re.search(r"\bVetoed\b", line) else "approved" if re.search(r"Approved by the Governor|Signed by the Governor", line) else ""
        notes[f"Governor's line: {re.sub(r'[0-9]+', 'N', line)[:60]}"] += 1
        if act and not re.search(r"item|line.item|partial", line, re.I):
            chapter = re.search(r"Chapter (\d+)", line)
            con.execute("INSERT INTO governor_action VALUES (?,?,?,?,?,?)", (bid, day, act, chapter[1] if chapter else "", line, governor(day)))
    con.commit()
    print({k: v for k, v in notes.most_common()})
    print("sitting judges", Counter(j["office"] for j in judges), "listed but moved", left, "no first day", [j["name"] for j in judges if not j["since"]])
    print("candidacies", con.execute("SELECT o.name, e.cycle, e.kind, COUNT(*), SUM(c.result LIKE 'won%') FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id GROUP BY 1, 2, 3").fetchall())


if __name__ == "__main__":
    build()
