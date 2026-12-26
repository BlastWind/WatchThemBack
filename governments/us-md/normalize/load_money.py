"""Maryland's campaign filings, as the rows the shared money build reads (goal/README.md, "Money"). It writes no table.

From fetch/cris.py's exports of MD CRIS: the committees of candidates for the offices of this report, judges and their slates included, and every
other committee that gave to one of those or was paid by one. Rules, checks and weak points: data/money/us-md/METHOD.md."""
import csv, functools, gzip, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(W / "build"), str(W / "raters"), str(Path(__file__).parent)]
import government as G, load_elections as E, names as L  # noqa: E402

RAW = W / "data/samples/25_md_cris/raw"
SOURCE = "https://campaignfinance.maryland.gov/"
REPORT = SOURCE + "?report="  # the site has no page of its own for a report: this opens its search
PERIOD_FROM, RECENT = "2018-11-14", "2023-01-01"
SINCE = (RECENT, PERIOD_FROM)
BASIS = "Itemised money given to the candidate's campaign committees since 14 November 2018, tickets and raffles included, less what was returned, as filed with the State Board of Elections. Loans and goods or services given in kind are left out."
KIND_BASIS = {"individual": "filed as a person", "registered": "name equals a committee registered in Maryland"}

OFFICES = {"Governor": "Governor", "Governor/Lieutenant Governor": "Governor", "Lieutenant Governor": "Lieutenant Governor", "Attorney General": "Attorney General", "Comptroller": "Comptroller",
           "State Senator": "Senator", "House of Delegates": "Delegate", "Judge of the Circuit Court": E.CIRCUIT}
NAMED = [(r"\bfor governor\b", "Governor"), (r"\b(lt\.?|lieutenant) governor\b", "Lieutenant Governor"), (r"\battorney general\b", "Attorney General"), (r"\bfor (state )?senat(e|or)\b", "Senator"),
         (r"\b(house of delegates|(for|4) delegate)\b", "Delegate"), (r"\bfor (circuit (court )?)?judge\b(?!.*orphan)|\bcircuit court judge|\bjudge .*circuit court", E.CIRCUIT)]
TYPES = {"CC": "candidate", "PFC": "candidate", "PCC": "party", "LCC": "party", "BIC": "referendum", "NFC": "out-of-state PAC", "IC": "inaugural"}  # the rest, slates included, are PACs in the shared list
PARTY = {"Democrat": "D", "Democratic": "D", "Republican": "R"}
GIVEN = re.compile(r"Monetary|Transfer|Ticket|Raffle|Payroll|Anonymous|\(Return\)$|$")  # not In-Kind, Bank Interest, Other Income, Rebate/Refund
PEOPLE = {"Individual", "Self", "Spouse"}


@functools.cache
def listed(what):
    return [x for p in sorted(RAW.glob(f"{what}_*.json.gz")) for x in json.loads(gzip.decompress(p.read_bytes()))["items"]]


def straight(name):
    """'FERGUSON, WILLIAM C. IV' -> 'William C. Ferguson, IV', as the shared name rules read a name."""
    last, _, rest = (name or "").partition(",")
    rest, suffix = re.subn(r",?\s+(JR|SR|II|III|IV)\.?$", "", rest.strip(), flags=re.I)[0], re.search(r"\b(JR|SR|II|III|IV)\.?$", rest.strip(), re.I)
    return L.shown(" ".join(f"{rest} {last}".split())) + (", " + suffix[1].upper().replace("JR", "Jr").replace("SR", "Sr") if suffix else "")


def wanted_office(c, said):
    """(office, whether the filing named it) of a candidate's committee; ('', ...) for an office that is not in this report. said: the offices its reports name."""
    stated = [c["officeSought"]] if c["officeSought"] else list(said)
    if stated:
        return next((OFFICES[o] for o in stated if o in OFFICES), ""), True
    return next((office for rx, office in NAMED if re.search(rx, c["committeeName"], re.I)), ""), False


@functools.cache
def on_ballot():
    """{office: {name: [district of their latest race there, {years they stood}, whether they won a general election]}}, newest first."""
    out = defaultdict(dict)
    for x in E.ballot():
        who = out[x["office"]].setdefault(x["name"], [x["district"], set(), False])
        who[1].add(x["cycle"][:4])
        who[2] |= x["kind"] == "general" and any(w for _, w in x["won"])
    return out


def on_the_ballot(c, office, tied):
    """[(name, district)] of the people on the ballot for an office whom a committee can be for: the names fit, or the ballot's first and last name are both among the words of
    the committee's and its candidate's names ('Mireku-North, Bernice Friends of', of BERNICE D. NORTH). tied: they must also have stood in a year the committee lists."""
    who, years = straight(c["candidateName"]), set(re.findall(r"\d{4}", c["electionYears"] or ""))
    words = lambda t: re.findall(r"[a-z]+", E.plain(t).lower())
    typed, hits = {*words(c["committeeName"]), *words(who)}, []
    for name, (district, stood, _) in on_ballot().get(office, {}).items():
        last, given = L.person(E.plain(name))
        both = given and len(given[0]) > 1 and {*words(last), *words(given[0])} <= typed
        if (both or who and E.fits(name, who)) and (not tied or stood & years and given and len(given[0]) > 1):  # with no office to go by, an initial is not enough
            hits.append((name, district))
    return hits


@functools.cache
def committees():
    """{filing entity: committee, with candidate (who), office, district and whether it is loaded for its own sake ('ours')}. A committee that names no office, or by now another
    one, is its candidate's when exactly one person of that name stood for an office of this report in a year the committee lists; if it names another
    office, only when they won that race or its earlier reports named it."""
    said, out = defaultdict(Counter), {}
    for r in listed("reports"):
        if r["officeSought"]:
            said[r["filingEntityId"]][r["officeSought"]] += 1
    for c in listed("committees"):
        office, stated, who, district, how = "", False, "", "", ""
        if TYPES.get(c["committeeTypeCode"]) == "candidate":
            office, stated = wanted_office(c, [o for o, _ in said[c["filingEntityId"]].most_common()])
            who, how = straight(c["candidateName"]), "the office its filings name" if stated else "the office in its name"
            tries = ["Governor", "Lieutenant Governor"] if office == "Governor" else [office] if office else list(on_ballot())  # a ticket's committee can be in the running mate's name
            once = {OFFICES.get(o) for o in said[c["filingEntityId"]]}
            found = {(n, o): d for o in tries for n, d in on_the_ballot(c, o, not office) if office or not stated or on_ballot()[o][n][2] or o in once}
            if len({n for n, _ in found}) == 1:
                (who, office), district = next(iter(found.items()))
                how += ", and the ballot" if stated or how else ""
                how = how if wanted_office(c, said[c["filingEntityId"]])[0] else "the ballot: same name and election year"
        judicial = c["committeeTypeCode"] == "SLATE" and re.search(r"\bjudges?\b|judicia", c["committeeName"], re.I) and not re.search(r"orphan", c["committeeName"], re.I)
        out[c["filingEntityId"]] = {**c, "office": office, "stated": stated, "how": how, "who": who, "district": "" if office in E.JUDGES else district, "ours": bool(office and who) or bool(judicial)}
    return out


def rows_of(kind):
    """Every line of the exports of one kind, as dicts."""
    for path in sorted(RAW.glob(f"{kind}_*.csv.gz")):
        with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
            if next(f, None):  # the first line is a title
                yield from csv.DictReader(f)


amount_of = lambda r: float(r["Transaction Amount"].replace("$", "").replace(",", "").replace("(", "-").replace(")", ""))
assert amount_of({"Transaction Amount": "$1,250.50"}) == 1250.5 and amount_of({"Transaction Amount": "($5.00)"}) == -5


@functools.cache
def in_scope():
    """The filing entities loaded: those of this report's candidates, and every other committee that gave to one or was paid by one, by exact name."""
    of, ours = defaultdict(set), {i for i, c in committees().items() if c["ours"]}
    for i, c in committees().items():
        of[L.norm_org(c["committeeName"])].add(i)
    named = set()
    for kind in ("TCON", "TEXP"):
        for r in rows_of(kind):
            if int(r["Filing EntityID"]) in ours and r.get("Contributor Type", r.get("Payee Type")) not in PEOPLE:
                named.add(L.norm_org(r.get("Contributor Name") or r.get("Payee Name") or ""))
    return ours | {i for n in named if n and len(of.get(n, ())) == 1 for i in of[n] if TYPES.get(committees()[i]["committeeTypeCode"]) != "candidate"}


FILING = {"48-Hour Report": "Large Contribution Report", "48 HOUR REPORT": "Large Contribution Report"}  # money told of between two regular reports, which may list it again


@functools.cache
def report_rows():
    """{report id: row} of every report by a committee in scope. The site lists each report once, at its latest version."""
    out = {}
    for r in listed("reports"):
        i, c = r["filingEntityId"], committees()[r["filingEntityId"]]
        if i not in in_scope():
            continue
        office, first, last = c["office"], (r["startDate"] or r["filedDate"])[:10], (r["endDate"] or r["filedDate"])[:10]
        judge, body = office in E.JUDGES, next((b["letter"] for b in G.NAMES["bodies"] if b["member"] == office), "")
        out[str(r["reportId"])] = {
            "ReportId": str(r["reportId"]), "ReportUID": str(r["reportId"]), "AmendmentCount": str(r["reportVersionId"] - 1), "FilingType": FILING.get(r["reportType"], "Report"),
            "SubmittedDate": r["filedDate"][:10], "StartDate": first, "EndDate": last, "ReportYear": str(r["reportingYear"] or first[:4]), "month": r["filedDate"][:7],
            "source": REPORT + str(r["reportId"]), "CommitteeCode": str(i), "CommitteeName": " ".join(c["committeeName"].split()), "CommitteeType": TYPES.get(c["committeeTypeCode"], "PAC"),
            "CandidateName": c["who"] if office else "", "Party": "" if judge else c["partyAffiliation"] or "", "party": "" if judge else PARTY.get(c["partyAffiliation"] or "", ""),
            "OfficeSought": c["officeSought"] or r["officeSought"] or "", "District": "", "office": office, "district": c["district"], "body": body, "office_stated": c["stated"], "name": r["reportName"], "cycle": r["reportingCycle"]}
    return out


@functools.cache
def by_name():
    """{(committee, report name): its reports}: how a line of the exports says which report it is in. A few names are used again for later days."""
    out = defaultdict(list)
    for r in report_rows().values():
        out[r["CommitteeCode"], r["name"]].append(r)
    return out


def reports(m):
    """One row for each report; the site shows only its latest version, whose lines the exports hold."""
    m["committees_of_candidates_and_judges_slates"], m["other_committees_loaded"] = sum(committees()[i]["ours"] for i in in_scope()), sum(not committees()[i]["ours"] for i in in_scope())
    return [dict(r) for r in report_rows().values()]


SUFFIX = re.compile(r"(jr|sr|ii|iii|iv)\.?$", re.I)


def named(name, person):
    """The name fields of a line. People are filed 'Last, Jr., First Middle'; a group's name is one text."""
    one = {"FirstName": "", "MiddleName": "", "LastOrCompanyName": " ".join(name.split()), "Suffix": "", "IsIndividual": person}
    parts = [p.strip() for p in name.split(",")]
    if not person or len(parts) < 2 or not parts[-1]:
        return one
    first, _, middle = parts[-1].partition(" ")
    return {**one, "FirstName": first, "MiddleName": " ".join(middle.split()), "LastOrCompanyName": parts[0], "Suffix": next((p for p in parts[1:-1] if SUFFIX.fullmatch(p)), "")}


assert named("Williston, Jr., John ", True) == {"FirstName": "John", "MiddleName": "", "LastOrCompanyName": "Williston", "Suffix": "Jr.", "IsIndividual": True}
assert named("Ferguson, Bill Friends of", False)["LastOrCompanyName"] == "Ferguson, Bill Friends of"


def lines(kind, kept, m):
    """(line, its report, day, dollars) for every line in the kept reports."""
    label = "Report" if kind == "TCON" else "Report Name"
    for r in rows_of(kind):
        reps = by_name().get((r["Filing EntityID"], r[label].strip()))
        if not reps:
            m[f"{kind}_lines_of_a_loaded_committee_with_no_report"] += int(r["Filing EntityID"]) in in_scope()
            continue
        day = G.iso(r["Transaction Date"])
        rep = next((x for x in reps if x["StartDate"] <= day <= x["EndDate"]), reps[0])
        if rep["ReportId"] in kept:
            yield r, kept[rep["ReportId"]], day, amount_of(r)


def gifts(kept, m):
    """One row for each itemised gift in the kept reports. A returned gift is filed as a positive amount marked Return: it is turned negative here."""
    out = []
    RECEIPTS.clear()
    for r, rep, day, x in lines("TCON", kept, m):
        kind, back = r["Contribution Type"].strip(), r["Return State"] == "Yes"
        if rep["cycle"] == CYCLE:
            RECEIPTS[rep["CommitteeCode"]] += -abs(x) if back else x
        if not kind or not GIVEN.match(kind) or kind.startswith("In-Kind"):
            m[f"left out: {kind or 'no kind given'}"] += 1
            m[f"left out, dollars: {kind or 'no kind given'}"] = round(m[f"left out, dollars: {kind or 'no kind given'}"] + x, 2)
            continue
        m["gifts_returned"] += back
        by, name = r["Contributor Type"], r["Contributor Name"].strip()
        if by == "Self" and rep["CandidateName"]:  # filed under the committee's own name: it is the candidate's own money
            name, by = f"{rep['CandidateName'].split(', ')[0].rsplit(' ', 1)[-1]}, {rep['CandidateName'].split(', ')[0].rsplit(' ', 1)[0]}", "Individual"
        if not name:  # the State's file has no donor on many lines of 2018 to 2020; one label for each receiver, so they never read as one large donor
            m["gifts_with_no_donor_name"], m["gifts_with_no_donor_name, dollars"] = m["gifts_with_no_donor_name"] + 1, round(m["gifts_with_no_donor_name, dollars"] + x, 2)
            name, by = f"{'Other committees' if kind.startswith('Transfer') else 'Donors'} the State's file does not name, giving to committee {rep['CommitteeCode']}", ""
        out.append({"ReportId": rep["ReportId"], "rep": rep, "ZipCode": r["Contributor Zip Code"], **named(name, by in PEOPLE), "date": day, "amount": -abs(x) if back else x})
    return out


def payments(kept, m):
    """One row for each payment, with its category and purpose as filed. Goods given in kind are left out; a payment returned is negative."""
    out = []
    for r, rep, day, x in lines("TEXP", kept, m):
        kind = r["Expenditure Type"].strip()
        if kind.startswith("In-Kind"):
            continue
        out.append({"ReportId": rep["ReportId"], "rep": rep, "ZipCode": "", **named(r["Payee Name"].strip(), r["Payee Type"] in PEOPLE), "date": day, "amount": -abs(x) if "(Return)" in kind else x,
                    "purpose": ": ".join(dict.fromkeys(t for t in (r["Category"].strip(), r["Purpose"].strip()) if t))})
    return out


CYCLE = "2023-2026"  # what the committee list's totals cover, found by comparing: every receipt of the reports of this cycle, in kind and other income included, less returns
RECEIPTS = Counter()  # {committee: all of that}, filled by gifts()


def check(lines_by_report, kept, m):
    """Compare each committee's receipts of the current cycle with the total the site's committee list states for it."""
    codes = {r["CommitteeCode"] for r in kept.values() if r["cycle"] == CYCLE}
    gap = {c: RECEIPTS[c] - (committees()[int(c)]["totalContributions"] or 0) for c in codes}
    m["committees_compared"], m["committees_within_a_dollar_of_the_stated_total"] = len(gap), sum(abs(x) < 1 for x in gap.values())
    m["committees_within_1_percent"] = sum(abs(x) <= max(1, 0.01 * abs(RECEIPTS[c])) for c, x in gap.items())
    m["dollars_ours_that_cycle"], m["dollars_stated_that_cycle"] = round(sum(RECEIPTS[c] for c in codes)), round(sum(committees()[int(c)]["totalContributions"] or 0 for c in codes))
    m["largest_differences"] = {committees()[int(c)]["committeeName"]: round(x) for c, x in sorted(gap.items(), key=lambda g: -abs(g[1]))[:15]}


def registered_names():
    """(name, code, type) of every committee of the State's list, those of local offices too: a slate gathers several candidates, and public financing is a candidate's."""
    kind = {"Candidate": "candidate", "Slate": "candidate", "Public Financing": "candidate", "Party Central": "party", "Legislative Party Caucus": "party", "Inaugural": "inaugural"}
    return [(c["committeeName"], str(code), kind.get(c["committeeType"], "")) for code, c in committees().items()]
