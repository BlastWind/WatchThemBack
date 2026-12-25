"""Exampleton's campaign filings, as the rows the shared money build reads (goal/README.md, "Money"). It writes no table."""
import sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(W / "build"), str(W / "raters")]
import government as G  # noqa: E402

SOURCE = "https://example.org/filings/"
REPORT = SOURCE  # + a report's id: its own page
PERIOD_FROM = RECENT = "2025-01-01"
SINCE = (RECENT,)
BASIS = "Itemised gifts to the candidate's campaign committees, as filed with the City Clerk."
KIND_BASIS = {"individual": "marked as a person in the filing", "registered": "name equals a committee registered with the City Clerk"}


def rows():
    return G.read_csv(G.HOME / "source/gifts.csv")


def reports(m):
    """One row for each version of each report."""
    one = {r["report"]: r for r in rows()}
    return [{"ReportId": i, "ReportUID": i, "AmendmentCount": "0", "FilingType": "Report", "SubmittedDate": r["submitted"], "StartDate": r["first"], "EndDate": r["last"],
             "ReportYear": r["first"][:4], "month": r["submitted"][:7], "source": SOURCE + i, "CommitteeCode": r["committee_code"], "CommitteeName": r["committee"],
             "CommitteeType": r["type"], "CandidateName": r["candidate"], "Party": r["party"], "party": r["party"], "OfficeSought": r["office"], "District": r["district"],
             "body": "C" if r["office"] == "Council Member" else "", "office_stated": bool(r["office"]), "office": r["office"], "district": r["district"]} for i, r in one.items()]


def gifts(kept, m):
    """One row for each gift in the kept reports."""
    return [{"ReportId": r["report"], "rep": kept[r["report"]], "FirstName": r["donor"].rsplit(" ", 1)[0] if r["person"] == "yes" else "", "MiddleName": "", "Suffix": "",
             "LastOrCompanyName": r["donor"].rsplit(" ", 1)[-1] if r["person"] == "yes" else r["donor"], "ZipCode": "", "IsIndividual": r["person"] == "yes",
             "date": r["date"], "amount": float(r["amount"])} for r in rows() if r["report"] in kept]


def payments(kept, m):
    """What committees paid. The city does not publish it."""
    return []


def check(lines_by_report, kept, m):
    """Compare our sums with a total the filings state themselves. The city states none."""
