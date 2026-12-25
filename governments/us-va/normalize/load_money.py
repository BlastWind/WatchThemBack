"""Virginia's campaign filings, read from the Department of Elections' monthly bulk files into the rows every government's
money is built from. build/build_money.py and build/build_network.py read this module and know nothing else about the
state; what each function must give is written once, in goal/README.md ("Money").

The bulk files are untrusted data: they are parsed with the csv module and nothing else. Method: data/money/METHOD.md.
"""
import csv, datetime, functools, re, sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
sys.path[:0] = [str(Path(__file__).resolve().parent)]  # -I leaves the script's folder off the path
from offices_research import office  # noqa: E402

RAW = W / "data/samples/01_contributions/raw"
SOURCE = "https://apps.elections.virginia.gov/SBE_CSV/CF/"
REPORT = "https://cfreports.elections.virginia.gov/Report/Index/"  # + a report's id: its own page
PERIOD_FROM = "2012-01-01"  # gifts dated earlier reach us only through late amendments, so they are left out
RECENT = "2024-01-01"  # the first period loaded: the ids and names given then stay as they were
SINCE = (RECENT, "2022-01-01", PERIOD_FROM)  # a seat's number changed in 2022, and names repeat over the years: the newest filings that name a member decide
BASIS = ("Itemised cash contributions (Schedule A) to the candidate's campaign committees, latest version of "
         "each report. Gifts too small to be itemised and in-kind gifts are not included.")
KIND_BASIS = {"individual": "IsIndividual flag in Schedule A", "registered": "name equals a committee registered with the Department of Elections"}

REPORT_COLS = ("ReportId", "CommitteeCode", "CommitteeName", "CommitteeType", "CandidateName", "Party", "ReportYear",
               "StartDate", "EndDate", "FilingType", "AmendmentCount", "OfficeSought", "District", "SubmittedDate",
               "ReportUID")  # the address, phone and email columns are never read into memory
SCHED_A_COLS = ("ReportId", "FirstName", "MiddleName", "LastOrCompanyName", "Suffix", "ZipCode", "IsIndividual",
                "TransactionDate", "Amount", "ScheduleAId")  # ZipCode is used for matching only, never written
SCHED_D_COLS = ("ReportId", "FirstName", "MiddleName", "LastOrCompanyName", "Suffix", "IsIndividual", "TransactionDate",
                "Amount", "ItemOrService", "ScheduleDId")  # payments made; the payee's address is never read
MONTHS = re.compile(r"20(1[2-9]|2\d)_\d\d$")  # the monthly folders of the bulk files: they start in March 2012, and the older ones (1999 to 2011) hold no gifts to candidates


# The state's own tests of its filing system, left among the real reports: 'XXXXX_SMOKETEST_XXXXX' reports $111.8M raised for Governor by a Mr Tester Mc Tester.
TEST_NAME = re.compile(r"X{3,}_.*_X{3,}")
TEST_CODES = {"CC-22-00751", "CC-24-00379", "CC-25-00914", "IC-12-00001", "PAC-16-00033", "PAC-23-00053"}  # tests under another kind of name, each read by hand (data/money/METHOD.md)


def is_test(report):
    return bool(TEST_NAME.fullmatch(report["CommitteeName"].strip())) or report["CommitteeCode"] in TEST_CODES
assert is_test({"CommitteeName": "XXXXX_SMOKETEST_XXXXX", "CommitteeCode": ""}) and is_test({"CommitteeName": "TEST Commitee", "CommitteeCode": "CC-25-00914"})
assert not is_test({"CommitteeName": "Testerman for Sheriff", "CommitteeCode": "CC-15-00496"})


def read_cols(path, cols):
    """Yield one dict per row holding only `cols`. A row with the wrong number of fields (the source has a few
    with unescaped quotes) is yielded as None so the caller can count it."""
    with open(path, encoding="cp1252", errors="replace", newline="") as f:
        rd = csv.reader(f)
        head = next(rd)
        idx = [(c, head.index(c)) for c in cols]
        for row in rd:
            yield {c: row[i] for c, i in idx} if len(row) == len(head) else None


PARTY = {"Democratic": "D", "Republican": "R", "Independent": "I", "Liberarian": "Libertarian"}  # the last is the state's own misspelling


def chamber(office, committee_name=""):
    """'H', 'S' or '' from the free-text office. Only when the office is blank or a placeholder ('0.00', 'N/A')
    is the committee's own name read instead ('... for Delegate', '... for State Senate')."""
    o = office.lower().strip()
    if o in ("", "0.00", "n/a", "na"):
        m = re.search(r"\bfor (delegate|house of delegates|state senate|senate)\b", committee_name.lower())
        return "" if not m else "S" if "senate" in m.group(1) else "H"
    if re.search(r"senat|\bsd\b", o):
        return "S"
    return "H" if re.search(r"deleg|delg|house|\bhod\b|\bhd\b", o) else ""


def district_no(text):
    m = re.search(r"(\d+)", text)
    return str(int(m.group(1)) or "") if m else ""  # a statewide committee may file "0", which is no district
assert district_no("State Senate - 22nd District") == "22" and district_no("0") == district_no("") == ""


def office_of(report):
    """Which of the agreed offices a report is for, or None: a blank or placeholder office falls back on the committee's
    own name ('... for Delegate')."""
    o = office(report["OfficeSought"])
    if o == "not named":
        o = {"H": "Delegate", "S": "Senator"}.get(chamber(report["OfficeSought"], report["CommitteeName"]))
    return o if o in ("Governor", "Lieutenant Governor", "Attorney General", "Senator", "Delegate") else None


COMMITTEE_TYPE = {"candidate campaign committee": "candidate", "political action committee": "PAC", "political party committee": "party",
                  "out of state political committee": "out-of-state PAC", "referendum committee": "referendum", "inaugural committee": "inaugural"}


def folders():
    return sorted(p for p in RAW.iterdir() if MONTHS.match(p.name) and (p / "Report.csv").exists() and (p / "ScheduleA.csv").exists())


def reports(m):
    """Every version of every report that is not the state's own test."""
    out, bad = [], 0
    for fo in folders():
        for r in read_cols(fo / "Report.csv", REPORT_COLS):
            if r is None or not r["ReportId"].isdigit() or not r["AmendmentCount"].isdigit():
                bad += 1
                continue
            r["month"], r["source"] = fo.name.replace("_", "-"), f"{SOURCE}{fo.name}/ScheduleA.csv report {r['ReportId']}"
            r["body"], r["office_stated"] = chamber(r["OfficeSought"], r["CommitteeName"]), chamber(r["OfficeSought"]) != ""
            r["office"], r["district"], r["party"] = office_of(r), district_no(r["District"]), PARTY.get(r["Party"].strip(), "")
            r["CommitteeType"] = COMMITTEE_TYPE.get(r["CommitteeType"].strip().lower(), "other")
            if not is_test(r):
                out.append(r)
    m["months_loaded"], m["report_rows_unparseable"] = len(folders()), bad
    return out


def _month(job):
    """One month's file in a worker process: (rows of the kept reports, {what was counted}, whether the file exists)."""
    path, cols, ids = job
    if not path.exists():
        return [], 0, 0, False
    rows = list(read_cols(path, cols))
    return [r for r in rows if r and r["ReportId"] in ids], len(rows), sum(r is None for r in rows), True


def each_month(name, cols, kept):
    """_month() for every folder, in the folders' order; read by several processes, since most of the build's time is parsing."""
    with ProcessPoolExecutor(8, mp_context=get_context("fork")) as pool:  # the Mac's default would run the calling script again in every worker
        yield from pool.map(_month, [(fo / name, cols, frozenset(kept)) for fo in folders()])


def gifts(kept, m):
    """Schedule A lines of the kept reports. kept: {ReportId: report row}. Returns the list of line dicts."""
    lines = []
    for rows, n, bad, _ in each_month("ScheduleA.csv", SCHED_A_COLS, kept):
        m["schedule_a_rows_unparseable"] += bad
        m["schedule_a_rows_read"] += n - bad
        for a in rows:
            try:
                amount = float(a["Amount"])
            except ValueError:
                m["lines_dropped_amount_not_a_number"] += 1
                continue
            a["amount"], a["date"], a["rep"], a["IsIndividual"] = amount, iso(a["TransactionDate"]), kept[a["ReportId"]], a["IsIndividual"] == "True"
            lines.append(a)
    return lines


def payments(kept, m):
    """Schedule D lines (payments made) of the kept reports. A month without ScheduleD.csv on disk is counted, not
    guessed (governments/us-va/fetch/money_fetch.py 2012_03 2026_12 ScheduleD.csv fetches them)."""
    lines = []
    for rows, _, bad, there in each_month("ScheduleD.csv", SCHED_D_COLS, kept):
        m["payment_months_not_on_disk"] += not there
        m["schedule_d_rows_unparseable"] += bad
        for d in rows:
            try:
                d["amount"] = float(d["Amount"])
            except ValueError:
                m["payments_dropped_amount_not_a_number"] += 1
                continue
            d["date"], d["rep"], d["IsIndividual"], d["purpose"] = iso(d["TransactionDate"]), kept[d["ReportId"]], d["IsIndividual"].strip().lower() == "true", d["ItemOrService"].strip()
            lines.append(d)
    return lines


def stated_business():
    """(report id, donor's name, the type of business stated for it) of every gift not from a person, in every version of a report."""
    files = sorted(RAW.glob("*/ScheduleA.csv"))
    assert files, f"no filings under {RAW}"
    for p in files:
        with open(p, encoding="utf-8", errors="replace", newline="") as fh:
            for r in csv.DictReader(line.replace("\0", "") for line in fh):
                if (r["IsIndividual"] or "").lower() != "true":
                    yield r["ReportId"] or "", r["LastOrCompanyName"], r["OccupationOrTypeOfBusiness"]


def filed_for(codes):
    """{committee: [(first day, last day, it is a final report, it says nothing happened)]}, the latest version of each report."""
    held = {}
    for f in sorted(RAW.glob("*/Report.csv")):
        for r in read_cols(f, ("CommitteeCode", "FilingType", "StartDate", "EndDate", "AmendmentCount", "IsFinalReport", "NoActivity")):
            if r and r["CommitteeCode"] in codes and r["FilingType"] == "Report":
                key, n, of = (r["StartDate"][:10], r["EndDate"][:10]), int(r["AmendmentCount"] or 0), held.setdefault(r["CommitteeCode"], {})
                if n >= of.get(key, (-1,))[0]:
                    of[key] = (n, r["IsFinalReport"] == "True", r["NoActivity"] == "True")
    return {c: [(*k, v[1], v[2]) for k, v in of.items()] for c, of in held.items()}


def check(lines_by_report, kept, m, folder="2025_07"):
    """Self-check on one month: our Schedule A sum per report equals the report's own ScheduleATotal."""
    path = RAW / folder / "ScheduleG.csv"
    if not path.exists():
        m["schedule_g_check"] = "skipped: ScheduleG.csv for 2025_07 not on disk"
        return
    n = ok = 0
    for g in read_cols(path, ("ReportId", "ScheduleACount", "ScheduleATotal")):
        if g is None or g["ReportId"] not in kept:
            continue
        n += 1
        got = lines_by_report.get(g["ReportId"], [])
        ok += abs(sum(got) - float(g["ScheduleATotal"] or 0)) < 0.005
        m["schedule_g_check_reports_same_line_count"] += len(got) == int(g["ScheduleACount"] or 0)
    m["schedule_g_check_reports"] = n
    m["schedule_g_check_reports_equal"] = ok
    assert n == 0 or ok / n >= 0.98, f"Schedule A sums disagree with Schedule G on {n - ok} of {n} reports"


@functools.cache
def iso(mdy):
    """'06/11/2025' -> '2025-06-11'; '' if it is not a date."""
    try:
        return datetime.datetime.strptime(mdy.strip()[:10], "%m/%d/%Y").date().isoformat()
    except ValueError:
        return ""




