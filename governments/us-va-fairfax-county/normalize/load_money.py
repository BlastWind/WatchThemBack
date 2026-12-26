"""The state's campaign filings for Fairfax County's offices, as the rows the shared money build reads (goal/README.md, "Money"). It writes no table.

The state's files hold every campaign in Virginia. Ours are found by the ballot, never by an address: a candidate committee whose filing names
one of this county's offices and a person who stood for it. Every other committee is kept only when it gave to one of ours or was paid by one.
Counts, rules and weak points: data/money/us-va-fairfax-county/METHOD.md."""
import functools, re, sys
from collections import defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(W / "build"), str(W / "raters"), str(Path(__file__).parent)]
import government as G  # noqa: E402
import names as L  # noqa: E402
import ballots  # noqa: E402

RAW = W / "data/samples/01_contributions/raw"
SOURCE = "https://apps.elections.virginia.gov/SBE_CSV/CF/"
REPORT = "https://cfreports.elections.virginia.gov/Report/Index/"  # + a report's id: its own page
PERIOD_FROM = RECENT = "2020-01-01"
SINCE = (RECENT,)
BASIS = ("Itemised gifts of money (Schedule A) to the candidate's committees for a Fairfax County office, latest version of each report. Not counted: goods and services given, loans, "
         "gifts too small to be itemised, money for other offices, and anything given before 2020, which leaves out most of what paid for the November 2019 campaigns.")
KIND_BASIS = {"individual": "the state's file marks the donor as an individual", "registered": "name equals a committee registered with the Virginia Department of Elections"}
TYPES = {"candidate campaign committee": "candidate", "political action committee": "PAC", "political party committee": "party", "referendum committee": "referendum",
         "inaugural committee": "inaugural", "out of state political committee": "out-of-state PAC"}
PARTY = {"Democratic": "D", "Republican": "R", "Independent": "I"}
NO_PARTY = (ballots.SCHOOL, ballots.SOIL)  # nobody is nominated by a party for these; what a filing says is not shown
DISTRICTS = {d.lower(): d for d in ("Braddock", "Hunter Mill", "Dranesville", "Franconia", "Mason", "Mount Vernon", "Providence", "Springfield", "Sully")} | {"lee": "Franconia", "mt. vernon": "Mount Vernon", "hml": "Hunter Mill"}
# People on our ballots with a committee for another county office than the one they stood for on a ballot loaded here.
ALSO = {"CC-19-00019": "Ryan L. McElveen", "CC-25-00765": "Ilryong Moon"}


def day(text):
    """The files write a day as 2023-07-01 00:00:00 in some months and 07/01/2023 in others."""
    return G.iso(text.strip().split(" ")[0])


assert day("07/10/2025 00:00:00") == day("2025-07-10 00:00:00.000") == "2025-07-10" and day("") == ""


def rows(name, wanted=None):
    """Every row of one kind of file, with its month; only the wanted reports' when given. The files put every value in quotes and leave quotes
    inside a value as they are, so a csv reader breaks on them: a row is split at '","', and a value may run over lines."""
    for path in sorted(RAW.glob(f"20[2-9]*/{name}.csv")):
        data = path.read_bytes()
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252", "replace")
        lines = text.split("\n")
        head, at, held = lines[0].strip().strip('"').split('","'), None, ""
        at = head.index("ReportId")
        for line in lines[1:]:
            held = f"{held} {line}".rstrip("\r") if held else line.rstrip("\r")
            parts = held[1:-1].split('","') if held.endswith('"') else []
            if len(parts) < len(head):
                continue
            assert len(parts) == len(head) and parts[at].isdigit(), (str(path), parts[at])
            held = ""
            if wanted is None or parts[at] in wanted:
                yield {**dict(zip(head, parts)), "month": path.parent.name.replace("_", "-")}
        assert not held.strip(), f"{path}: the last row is cut off"


def seat(office, district):
    """What a filing's own words say it is for: (office, district), a district '' when it names none, or ('', '')."""
    t = f"{office} {district}".lower()
    of = (ballots.SOIL if "soil and water" in t and "northern virginia" in t else ballots.SCHOOL if "school board" in t else "Clerk of the Circuit Court" if "clerk" in t and "court" in t
          else "Sheriff" if "sheriff" in t else "Commonwealth's Attorney" if re.search(r"commonwealth'?s\s+att", t) else "Chairman" if re.search(r"cha?i?rman", t) and "supervisor" in t
          else ballots.BOARD if "supervisor" in t or re.search(r"\bbos\b", t) else "")
    where = next((DISTRICTS[d] for d in sorted(DISTRICTS, key=len, reverse=True) if re.search(rf"\b{re.escape(d)}\b", t)), "") if of in (ballots.BOARD, ballots.SCHOOL) else ""
    return of, where


assert seat("Member Board of Supervisors", "Election - LEE DISTRICT") == ("Supervisor", "Franconia") and seat("FFX BOS -- Braddock", "01") == ("Supervisor", "Braddock")
assert seat("Charman, Fairfax County Board of Supervisors", "N/A") == ("Chairman", "") and seat("Member House Of Delegates", "House Of Delegates - 38th District") == ("", "")
assert seat("Member School Board At Large", "") == ("School Board Member", "") and seat("Soil And Water Conservation Director Lord Fairfax District", "") == ("", "")


def whose(row, stood):
    """The name on the ballot this committee's candidate stood under, or ''. stood: {(office, district): names}."""
    office, district = seat(row["OfficeSought"], row["District"])
    who = L.person(row["CandidateName"])[0]
    if not office or not who:
        return ""
    if district or office not in (ballots.BOARD, ballots.SCHOOL):  # the seat itself is named: a last name only one candidate for it had is enough
        here = stood.get((office, district), set())
        return next(iter(L.matches(row["CandidateName"], sorted(here))), "") if any(L.person(n)[0] == who for n in here) else ""
    if "at large" not in f"{row['OfficeSought']} {row['District']}".lower():
        return ""  # another county's, as far as the filing says
    return next((n for (o, _), names in stood.items() if o == office for n in sorted(names) if L.name_rule(n, row["CandidateName"])), "")


@functools.cache
def held():
    """(rows of Report.csv for our committees and the ones that dealt with them, {our code: (name on the ballot, office, district)})."""
    stood = defaultdict(set)
    for r in ballots.runs():
        stood[(r["office"], r["district"])].add(r["name"])
    every = [r for r in rows("Report") if r["FilingType"] in ("Report", "Large Contribution Report")]
    ours = {}
    for r in every:
        if r["CommitteeType"] == "Candidate Campaign Committee" and (name := ALSO.get(r["CommitteeCode"]) or whose(r, stood)):
            before = ours.get(r["CommitteeCode"])
            assert not before or before[0] == name, f"{r['CommitteeCode']}: {before[0]} or {name}"
            office, district = seat(r["OfficeSought"], r["District"])
            ours[r["CommitteeCode"]] = (name, office, district or (before[2] if before else ""))
    mine = {r["ReportId"] for r in every if r["CommitteeCode"] in ours}
    dealt = {L.norm_org(L.raw_name(a)) for name in ("ScheduleA", "ScheduleD") for a in rows(name, mine) if a["IsIndividual"] != "True"} - {""}
    near = {r["CommitteeCode"] for r in every if L.norm_org(r["CommitteeName"]) in dealt}
    return [r for r in every if r["CommitteeCode"] in ours or r["CommitteeCode"] in near], ours


def reports(m):
    """One row for each version of each report. Our candidates go by the name on the ballot; other committees say no office of ours."""
    every, ours = held()
    out = []
    for r in every:
        name, office, district = ours.get(r["CommitteeCode"], (r["CandidateName"], "", ""))
        kind = TYPES[r["CommitteeType"].lower()]
        party = "" if office in NO_PARTY else r["Party"]
        out.append({"ReportId": r["ReportId"], "ReportUID": r["ReportUID"], "AmendmentCount": r["AmendmentCount"] or "0", "FilingType": r["FilingType"], "SubmittedDate": day(r["SubmittedDate"]),
                    "StartDate": day(r["StartDate"]), "EndDate": day(r["EndDate"]), "ReportYear": r["ReportYear"], "month": r["month"], "source": REPORT + r["ReportId"],
                    "CommitteeCode": r["CommitteeCode"], "CommitteeName": r["CommitteeName"], "CommitteeType": kind, "CandidateName": name, "Party": party, "party": PARTY.get(party, ""),
                    "OfficeSought": r["OfficeSought"], "District": r["District"], "body": "B" if office in ("Chairman", ballots.BOARD) else "", "office_stated": bool(r["OfficeSought"].strip()),
                    "office": office, "district": district})
    m["committees_of_our_candidates"], m["other_committees_that_gave_to_them_or_were_paid"] = len(ours), len({r["CommitteeCode"] for r in out}) - len(ours)
    return out


def lines(name, kept):
    return [{"ReportId": a["ReportId"], "rep": kept[a["ReportId"]], "FirstName": a["FirstName"], "MiddleName": a["MiddleName"], "LastOrCompanyName": a["LastOrCompanyName"], "Suffix": a["Suffix"],
             "ZipCode": a["ZipCode"], "IsIndividual": a["IsIndividual"] == "True", "date": day(a["TransactionDate"]), "amount": float(a["Amount"] or 0),
             **({"purpose": a["ItemOrService"]} if name == "ScheduleD" else {})} for a in rows(name, kept)]


def gifts(kept, m):
    return lines("ScheduleA", kept)


def stated_business():
    """(report, donor, type of business as filed) of every gift that did not come from a person."""
    every, ours = held()
    for a in rows("ScheduleA", {r["ReportId"] for r in every if r["CommitteeCode"] in ours}):
        if a["IsIndividual"] != "True" and a["OccupationOrTypeOfBusiness"].strip():
            yield a["ReportId"], L.raw_name(a), a["OccupationOrTypeOfBusiness"]


def payments(kept, m):
    out = lines("ScheduleD", kept)
    paid = defaultdict(float)
    for d in out:
        paid[d["ReportId"]] += d["amount"]
    compare("payments", "ScheduleDTotal", paid, kept, m)
    return out


@functools.cache
def totals():
    return {r["ReportId"]: r for r in rows("ScheduleG", {r["ReportId"] for r in held()[0]})}


def compare(what, column, ours, kept, m):
    """Our sum for each regular report against the total the report states itself."""
    regular = {i for i, r in kept.items() if r["FilingType"] == "Report"}
    off = {i: (round(ours.get(i, 0), 2), float(totals()[i][column] or 0)) for i in regular if i in totals() and abs(ours.get(i, 0) - float(totals()[i][column] or 0)) > 0.005}
    m[f"reports_whose_{what}_were_compared"] = len(regular & totals().keys())
    m[f"reports_with_no_stated_total_for_{what}"] = len(regular - totals().keys())
    m[f"reports_whose_{what}_differ_from_the_stated_total"] = len(off)
    m[f"reports_that_differ_{what}"] = {kept[i]["CommitteeCode"] + " " + i: v for i, v in sorted(off.items())[:40]}


def check(lines_by_report, kept, m):
    compare("gifts", "ScheduleATotal", {i: sum(v) for i, v in lines_by_report.items()}, kept, m)
    stated = [totals()[i] for i, r in kept.items() if r["FilingType"] == "Report" and i in totals()]
    for name, column in (("gifts_too_small_to_itemise", "UnItemizedTotal"), ("goods_and_services_given", "ScheduleBTotal"), ("loans_received", "LoansReceivedTotal")):
        m["dollars_not_loaded_" + name] = round(sum(float(r[column] or 0) for r in stated), 2)


if __name__ == "__main__":
    every, ours = held()
    for code, (name, office, district) in sorted(ours.items(), key=lambda x: (x[1][0].split()[-1], x[0])):
        print(code, "|", name, "|", office, district, "|", next(r["CommitteeName"] for r in every if r["CommitteeCode"] == code))
    print(len(ours), "committees of", len({v[0] for v in ours.values()}), "people;", len({r["CommitteeCode"] for r in every}) - len(ours), "others;", len(every), "report versions")
    print("on a ballot, no committee found:", sorted({r["name"] for r in ballots.runs()} - {v[0] for v in ours.values()}))
