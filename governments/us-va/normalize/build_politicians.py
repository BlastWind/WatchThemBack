"""Politicians of Virginia's state government: everyone who ran for one of the five offices the user agreed
(2026-12-20: Governor, Lieutenant Governor, Attorney General, Senator, Delegate), losers included, from the candidate
committees in the Department of Elections filings. Adds to app/trackva.db (run after build_money.py):

  office      one row per seat: us-va-office-governor, ..., us-va-office-senate-12, us-va-office-house-80
  election    one contest: an office and a cycle (month/year); a month other than November is a special election
  politician  one person. A sitting member keeps the member id (through the committees build_money.py matched);
              anyone else gets va-politician-<hash of the name>, grouped only on an identical name key
  candidacy   a politician running in an election through one committee. result: not found by us yet

Who won is not in these filings. Two committees whose names differ only slightly are not joined here: that is a
ruling for raters (they are counted as possible_same_politician in the printout).

Run: python3 -I governments/us-va/normalize/build_politicians.py
"""
import collections, hashlib, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
sys.path[:0] = [str(Path(__file__).resolve().parent)]  # -I leaves the script's folder off the path
import money_load as L  # noqa: E402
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
                        name_raw TEXT, result TEXT, source TEXT, PRIMARY KEY (committee_code));
"""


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


TITLE = re.compile(r"^(?:(?:mr|mrs|ms|miss|dr|hon|honorable|the|lt\.? gov(?:ernor)?|del(?:egate)?|sen(?:ator)?|rev)\.?\s+)+", re.I)


def shown(name):
    """The name without the titles typed before it: 'Lt Gov Winsome Earle-Sears' -> 'Winsome Earle-Sears'."""
    return TITLE.sub("", name).strip() or name


assert shown("Lt Gov Winsome Earle-Sears") == "Winsome Earle-Sears" and shown("Mr. Paul Richard Davis") == "Paul Richard Davis"
assert shown("Mr Merle Travis Rutledge Jr") == "Merle Travis Rutledge Jr" and shown("Delia Smith") == "Delia Smith"


def name_key(name):
    last, given = L.person_key(name)
    return last + "|" + " ".join(sorted(given))


def build():
    reports = []
    for f in sorted(RAW.glob("202[456]_[0-9][0-9]/Report.csv")):
        for r in L.read_cols(f, COLS):
            if r and r["CommitteeType"].strip().lower().startswith("candidate") and office(r["OfficeSought"]) in ("Senator", "Delegate", *STATEWIDE):
                reports.append(r)
    latest = {}  # committee -> its latest report: the office, district and cycle it last filed under
    for r in L.latest(reports).values():
        k = (int(r["ReportId"]),)
        if r["CommitteeCode"] not in latest or k > (int(latest[r["CommitteeCode"]]["ReportId"]),):
            latest[r["CommitteeCode"]] = r
    con = sqlite3.connect(DB)
    member_of = dict(con.execute("SELECT code, member_id FROM campaign_committee"))
    lis_name = dict(con.execute("SELECT id, name FROM names WHERE kind = 'legislator'"))  # a member is shown under the LIS name
    con.executescript(SCHEMA)
    offices, elections, people, rows, skipped = {}, {}, {}, [], collections.Counter()
    for code, r in sorted(latest.items()):
        oname = office(r["OfficeSought"])
        oid, district = office_id(oname, r["District"])
        cyc, kind = cycle(r["ElectionCycle"])
        if not oid or not cyc:
            skipped["no district" if not oid else "no cycle"] += 1
            continue
        offices[oid] = (oid, JUR, oname, "Senate" if oname == "Senator" else "House" if oname == "Delegate" else "statewide", district,
                        "data/offices/us-va/ (governments/us-va/normalize/offices_research.py)")
        eid = f"us-va-election-{oid.removeprefix('us-va-office-')}-{cyc}"
        elections[eid] = (eid, oid, cyc, kind)
        name = re.sub(r"\s+", " ", r["CandidateName"]).strip()
        pid = member_of.get(code) or f"{JUR}-politician-" + hashlib.sha1(name_key(name).encode()).hexdigest()[:10]
        people.setdefault(pid, (pid, JUR, lis_name.get(pid, shown(name)), pid if code in member_of else "", "member's own committee, matched by build_money.py" if code in member_of else "identical name key across committees"))
        rows.append((pid, eid, code, r["CommitteeName"].strip(), L.PARTY.get(r["Party"].strip(), r["Party"].strip()), name, "not found by us",
                     f"https://cfreports.elections.virginia.gov/Report/Index/{r['ReportId']}"))
    con.executemany("INSERT INTO office VALUES (?,?,?,?,?,?)", offices.values())
    con.executemany("INSERT INTO election VALUES (?,?,?,?)", elections.values())
    con.executemany("INSERT INTO politician VALUES (?,?,?,?,?)", people.values())
    con.executemany("INSERT INTO candidacy VALUES (?,?,?,?,?,?,?,?)", rows)
    con.commit()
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
