"""What is known to be true of Virginia: its loaders on real lines of its files, and its tables against facts checked by hand.
Run after a build: python3 -I governments/us-va/test_us_va.py. The checks every government must pass are build/test_*.py."""
import csv, json, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.argv = [sys.argv[0], "us-va"]
sys.path[:0] = [str(Path(__file__).resolve().parent / "normalize"), str(W / "build"), str(W / "raters")]
import government as G, load_money, load_votes, names, names as L  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402

con = sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
# The motion is what was voted on, not how it came out: the Yes votes on "Failed to report" were for the bill.
kind = load_votes.motion_kind
assert all(kind(d) == "report" for d in (
    "S Reported from Courts of Justice with substitute and rereferred to Finance and Appropriations (9-Y 5-N)",
    "H Subcommittee recommends reporting with amendment(s) (6-Y 2-N)", "S Failed to report (defeated) in Courts of Justice (6-Y 8-N 1-A)",
    "H Subcommittee failed to recommend reporting (4-Y 6-N)"))
assert all(kind(d) == "kill" for d in (
    "S Passed by indefinitely in Finance and Appropriations (10-Y 5-N)", "H Tabled in Public Safety (15-Y 7-N)",
    "H Subcommittee recommends laying on the table (10-Y 0-N)",
    "H Subcommittee recommends passing by indefinitely (5-Y 3-N)", "S Continued to next session in Rules (12-Y 3-N)",
    "H Subcommittee recommends continuing to (10-Y 0-N)"))
assert all(kind(d) == "other" for d in (
    "S Rereferred from Rules to Finance and Appropriations (15-Y 0-N)", "H Referred from Finance and referred to Appropriations (21-Y 0-N)",
    "H Subcommittee recommends incorporating (8-Y 0-N)", "H Removed from the Table by Labor and Commerce (18-Y 2-N)",
    "H Subcommittee failed to recommend laying on the table (7-Y 3-N)", "S Incorporated by Rules (12-Y 0-N)",
    "H Stricken from docket by General Laws (19-Y 0-N)", "S Stricken at request of Patron in Rules (15-Y 0-N)",
    "H Subcommittee recommends striking from the docket (8-Y 0-N)"))
import lis  # noqa: E402
assert lis.floor_chamber("SV77") == "S" and lis.floor_chamber("2619841") == lis.floor_chamber("HV120_H0021") == "H" and not lis.floor_chamber("H14V2610034")
assert lis.committee_of("20261", "H14V2610034")[0] == "H" and not lis.committee_of("20261", "SV77") and not lis.committee_of("20261", "H14")

# How a bill ended: the last deciding line wins; nothing is guessed.
out = lambda *lines: load_votes.bill_outcome([("1/1/2026", x) for x in lines])
assert out("H Left in Committee Public Safety")[:3] == ("died in committee", "H", "Public Safety")
assert out("H Passed by indefinitely in Public Safety (12-Y 9-N)")[:3] == ("died in committee", "H", "Public Safety")
assert out("S Failed to report (defeated) in Courts of Justice (6-Y 8-N 1-A)")[:3] == ("died in committee", "S", "Courts of Justice")
assert out("S Continued to next session in Finance and Appropriations (12-Y 3-N)", "S Left in Committee Finance and Appropriations")[0] == "died in committee"
assert out("S Continued to next session in Rules (12-Y 3-N)")[:3] == ("continued to next session", "S", "Rules")
assert out("H Read third time and passed House (98-Y 0-N)", " Approved by Governor-Chapter 12 (effective 7/1/26)", " Acts of Assembly Chapter text (CHAP0012)")[0] == "became law"
assert out(" Approved by Governor - Chapter 401 (effective 7/1/26)")[0] == "became law"
assert out(" Vetoed by Governor")[:3] == ("vetoed", "", "")
assert out("H Stricken at request of Patron in General Laws (21-Y 0-N)")[0] == "withdrawn by its patron"
assert out("H Incorporated by Finance (HB1)")[0] == "incorporated into another bill"
assert out("H Read first time", "H Fiscal Impact Statement from Department of Planning and Budget (HB5)") == ("", "", "", "", "")
assert out("H Passed in enrolled form (73-Y 25-N 0-A)", "Assigned Chapter 980 (effective 7/1/2026)")[0] == "became law"
assert out(" Acts of Assembly Chapter text (CHAP0980)")[0] == "became law"
assert out("S Different conference report agreed to by each chamber (failed)", "S Fiscal Impact Statement from X (SB1)")[0] == "died in conference"
assert out("H Read third time and defeated by House (33-Y 64-N)")[:2] == ("defeated on the floor", "H")
assert out("H Left in Labor and Commerce")[:3] == ("died in committee", "H", "Labor and Commerce")
assert out("H Continued pursuant to House Rule 22 to 2027")[0] == "continued to next session"
row = dict(Failed="Y", Carried_over="Y", Last_house_action="Left in Committee Rules", Last_house_action_date="11/17/2026",
           Last_senate_action="Reported", Last_senate_action_date="2/9/2026")
assert load_votes.carried_over_end("continued to next session", row) == ("continued, then left in committee", "Bills.csv last action: Left in Committee Rules (11/17/2026)")
assert load_votes.carried_over_end("died in committee", row)[0] == "died in committee"
assert G.mdy("2/9/2026") < G.mdy("11/17/2026") and G.mdy("") == (0, 0, 0)
assert set(load_votes.OUTCOMES) >= {"became law", "vetoed", "died in committee"}

# Party matching never guesses.
key = names.person_key
assert key("R. Creigh Deeds") == ("deeds", {"creigh"}) and key("Mr. Thomas Cole Wright Jr") == ("wright", {"thomas", "cole"})
row = lambda name, party, office="Member, House Of Delegates", d="House Of Delegates - 9th District": dict(
    CandidateName=name, Party=party, OfficeSought=office, District=d)
match = lambda rows: load_votes.match_parties([("H0001", "Jane Q. Doe")], rows)
assert match([row("Ms. Jane Doe", "Democratic")])["H0001"][:2] == ("D", "9")
assert match([row("John Doe", "Democratic")]) == {}  # same last name only
assert match([row("Jane Doe", "Democratic"), row("Jane Doe", "Republican")]) == {}  # disagreement
assert match([row("Jane Doe", "Democratic", "Sheriff")]) == {}  # not a General Assembly office
assert match([row("Jane Doe", "Republican", "Member, Senate Of Virginia", "Senate - 3rd District")])["H0001"][:2] == ("R", "")

one = lambda sql: con.execute(sql).fetchone()[0]
read = lambda f: json.loads((G.PAGE / f).read_text(encoding="utf-8"))

printed = one("SELECT COUNT(*) FROM roll_call WHERE printed_yeas IS NOT NULL")
wrong = con.execute(
    "SELECT r.id, r.history_raw, SUM(v.vote = 'Y'), SUM(v.vote = 'N') FROM roll_call r JOIN member_vote v ON v.roll_call_id = r.id "
    "WHERE r.printed_yeas IS NOT NULL GROUP BY r.id, r.bill_id "
    "HAVING (r.printed_yeas - SUM(v.vote = 'Y'), r.printed_nays - SUM(v.vote = 'N')) NOT IN (VALUES (0, 0), (1, 0), (0, 1)) OR SUM(v.vote = 'Y') != r.yeas OR SUM(v.vote = 'N') != r.nays").fetchall()
# LIS's own files sometimes disagree: the tally printed in the history line against the named votes in the
# vote file, because two votes share one id. Those calls are left out. A list one name short of the count is kept.
assert printed > 20000 and not wrong, wrong
print(f"roll calls where LIS's printed tally differs from its named votes: {len(wrong)} of {printed}", [w[0] for w in wrong])
# Committee and subcommittee roll calls: each names its committee and its motion; floor votes carry neither.
assert one("SELECT COUNT(*) FROM roll_call WHERE stage NOT IN ('final passage', 'floor', 'committee', 'subcommittee')") == 0
assert one("SELECT COUNT(*) FROM roll_call WHERE stage = 'committee'") > 0 and one("SELECT COUNT(*) FROM roll_call WHERE stage = 'subcommittee'") > 0
assert one("SELECT COUNT(*) FROM roll_call WHERE stage IN ('committee', 'subcommittee') AND "
           "(committee = '' OR motion NOT IN ('report', 'kill', 'other') OR motion_raw = '')") == 0
assert one("SELECT COUNT(*) FROM roll_call WHERE stage IN ('final passage', 'floor') AND (committee != '' OR motion != '')") == 0
assert one("SELECT COUNT(*) FROM roll_call WHERE stage = 'subcommittee' AND (body = 'Senate' OR committee NOT LIKE '%, subcommittee %')") == 0

# Every user ruling on a placement the two raters disagreed on is in the database as ruled.
_rul = W / "data/axes/session2026/second_rater/rulings.csv"
if _rul.exists():
    import csv as _csv
    for _r in _csv.DictReader(open(_rul, encoding="utf-8")):
        _got = con.execute("SELECT a.end, a.centrality, a.basis FROM assignment a JOIN bill b ON b.id = a.bill_id "
                           "WHERE b.session = '20261' AND b.number = ? AND a.topic_id = ?", (_r["bill_number"], _r["topic_id"])).fetchone()
        assert (_got is None) == (_r["action"] == "drop"), _r
        assert _got is None or (_got[:2] == (_r["end"], _r["centrality"]) and "ruled by" in _got[2]), (_r, _got)

# Committee (a hidden noun): the 29 committees and 92 subcommittees of the LIS files of 2023 to 2026 (a renamed one is a new one), every subcommittee under a committee,
# every member seated somewhere, and a bill voted on in a committee was referred to that committee (or rereferred).
assert one("SELECT COUNT(*) FROM committee WHERE parent_id IS NULL") == 29 and one("SELECT COUNT(*) FROM committee WHERE parent_id IS NOT NULL") == 92
assert one("SELECT COUNT(*) FROM committee c WHERE parent_id IS NOT NULL AND parent_id NOT IN (SELECT id FROM committee)") == 0
# LIS's seat files list members serving now: those who left have no seat (9 in 2026), plus H0364, seated late.
assert one("SELECT COUNT(*) FROM member WHERE id NOT IN (SELECT member_id FROM committee_seat) AND seat_source LIKE 'official%'") <= 1
_voted = con.execute("""
    SELECT COUNT(DISTINCT r.bill_id || r.committee), COUNT(DISTINCT CASE WHEN bc.bill_id IS NOT NULL THEN r.bill_id || r.committee END)
    FROM roll_call r JOIN committee c ON c.name = r.committee AND c.parent_id IS NULL AND c.body = r.body
    LEFT JOIN bill_committee bc ON bc.bill_id = r.bill_id AND bc.committee_id = c.id WHERE r.stage = 'committee'""").fetchone()
assert _voted[0] > 500 and _voted[1] >= 0.95 * _voted[0], _voted
print(f"committees: {_voted[1]} of {_voted[0]} bill-committee votes have a referral line to that committee")

assert {r for r in con.execute("SELECT DISTINCT politician_id FROM committee_politician WHERE code IN ('CC-24-00253', 'CC-24-00242')")} == {("va-member-S0108",), ("va-member-S0113",)}  # one person each (the user, 2026-12-22)
_w = read('v3-flows.json')
_by = lambda n: next(f for i, f in _w["flow"].items() if i == n)
_hmf = con.execute("SELECT id FROM network_node WHERE name = 'House Majority Forward'").fetchone()[0]
assert _by(_hmf)[0] == 0 and _by(_hmf)[2] > 39e6  # all of it to a ballot measure
_dom = one("SELECT SUM(f.total) FROM network_flow f JOIN network_node b ON b.id = f.to_id WHERE f.from_id = 'funder-af132f4efa' AND b.name LIKE 'Dominion Energy%'")
assert _dom > 30e6 > _by("funder-af132f4efa")[0], "a company paying its own PAC was counted"
_act = [i for i, in con.execute("SELECT id FROM network_node WHERE code = 'PAC-12-00545'")]
assert not any(i in _w["flow"] for i in _act) or all(_w["flow"][i][3] == 0 for i in _act if i in _w["flow"]), "gifts through the payment processor counted twice"

# Politicians (governments/us-va/normalize/build_politicians.py): the five agreed offices are 143 seats; members are
# linked through their own committees; every candidacy names an election of a known office.
if one("SELECT COUNT(*) FROM sqlite_master WHERE name = 'politician'"):
    assert one("SELECT COUNT(*) FROM office") == 143, one("SELECT COUNT(*) FROM office")
    # results: the 2025 statewide winners as the Department certified them
    assert {r for r in con.execute("""SELECT p.name FROM candidacy c JOIN politician p ON p.id = c.politician_id JOIN election e ON e.id = c.election_id
            WHERE e.cycle = '2025-11' AND e.office_id IN ('us-va-office-governor', 'us-va-office-lieutenant-governor', 'us-va-office-attorney-general') AND c.result = 'won'""")} \
        == {("Abigail Spanberger",), ("Ghazala F. Hashmi",), ("Jerrauld Charles Corey Jones",)}
    assert one("SELECT COUNT(*) FROM result WHERE winner IS NULL AND official = 1") == 0
    # the governor's actions: every approval matches a bill that became law; each act belongs to the governor of its day
    assert one("SELECT COUNT(*) FROM governor_action g WHERE g.action = 'approved' AND g.bill_id NOT IN (SELECT bill_id FROM outcome WHERE outcome = 'became law')") == 0
    assert one("SELECT COUNT(DISTINCT politician_id) FROM governor_action") == 2  # Governor Youngkin until 2026-01-17, Governor Spanberger since
    assert one("SELECT COUNT(*) FROM governor_action g JOIN politician p ON p.id = g.politician_id WHERE (g.date < '2026-01-17') != (p.name LIKE '%Youngkin%')") == 0
    assert one("SELECT COUNT(DISTINCT member_id) FROM politician WHERE member_id != ''") >= 140
    assert one("SELECT COUNT(*) FROM candidacy WHERE election_id NOT IN (SELECT id FROM election)") == 0
    assert one("SELECT COUNT(*) FROM election WHERE office_id NOT IN (SELECT id FROM office)") == 0
    print("politicians:", one("SELECT COUNT(*) FROM politician"), "in", one("SELECT COUNT(*) FROM election"), "elections")

assert one("SELECT COUNT(DISTINCT a.bill_id) FROM assignment a JOIN bill b ON b.id = a.bill_id WHERE b.kind = 'resolution'") >= 45  # the constitutional amendments (raters/new_topics.py)
assert one("SELECT COUNT(DISTINCT b.id) FROM bill b JOIN roll_call r ON r.bill_id = b.id WHERE b.session = '20261' AND b.number IN ('HJ1', 'HJ2', 'HJ3') AND r.stage = 'final passage' AND r.body = 'House'") == 3

# ---- money
line = lambda first, last, z, ind=True: dict(FirstName=first, MiddleName='', LastOrCompanyName=last, Suffix='', ZipCode=z, IsIndividual=ind)
assert L.shown_name(Counter({"VA Beer Assn": 9, "VIRGINIA BEER ASSOCIATION": 3, "Virginia Beer Association": 2}), ["f1"], {}) == "Virginia Beer Association"
assert L.shown_name(Counter({"VA Beer Assn": 9, "Virginia Beer Association PAC": 2, "Virginia Wine Association": 5}), ["f1"], {}) == "VA Beer Assn"  # the PAC and another name are no spelling of it
assert L.funder_key(line("", "HELMER FOR VIRGINIA", "23220"), "CC-1") == L.funder_key(line("", "Helmer for Virginia", "", False), "CC-1")  # a committee flagged as a person
assert load_money.chamber("HD") == "H" and load_money.chamber("SD") == "S" and load_money.chamber("Member School Board") == ""
assert not set(load_money.SCHED_D_COLS) & {"AddressLine1", "AddressLine2", "City", "StateCode", "ZipCode"}

# Each committee's gifts, added up from the raw files by a reader of its own, are what the network holds.
reports = load_money.reports(Counter())
kept = {r["ReportId"]: r for r in L.latest(reports).values()}
last_day, raw, want = max(r["SubmittedDate"][:10] for r in reports), defaultdict(list), {}
for fo in load_money.folders():
    for a in load_money.read_cols(fo / "ScheduleA.csv", ("ReportId", "TransactionDate", "Amount")):
        if a and a["ReportId"] in kept:
            mm, dd, yy = a["TransactionDate"][:10].split("/")
            raw[kept[a["ReportId"]]["CommitteeCode"]].append((f"{yy}-{mm}-{dd}", float(a["Amount"]), kept[a["ReportId"]]))
for code, rows in raw.items():
    periods = {(r["StartDate"][:10], r["EndDate"][:10]) for _, _, r in rows if r["FilingType"] == "Report"}
    want["va-cf-" + code] = sum(x for d, x, r in rows if load_money.PERIOD_FROM <= d <= last_day and (r["FilingType"] == "Report" or not any(s <= d <= e for s, e in periods)))
for i, x in con.execute("SELECT id, total_in FROM network_node WHERE code != ''"):
    assert abs(x - want.get(i, 0)) <= 0.05, (i, x, want.get(i))
# ---- pages
_months = _w['months']  # no month without a gift since the first
assert _months == [f'{y}-{m:02}' for y in range(int(_months[0][:4]), int(_months[-1][:4]) + 1) for m in range(1, 13) if _months[0] <= f'{y}-{m:02}' <= _months[-1]]
assert len(read("v3-ballot.json")["questions"]) >= 14 and sum(bool(x["topics"]) for x in read("v3-ballot.json")["questions"]) >= 9 and one("SELECT COUNT(*) FROM bill_subject") > 0
assert len([p for p in _w["ran"] if p[6] == "Lost"]) > 100 and len([m for m in read("v2.json")["members"] if not m.get("left")]) >= 130
assert {"Abigail D. Spanberger", "Jay C. Jones"} <= {p[1] for s in read("v3-politicians.json") for e in s[3] for p in e[2]}
_gov = next(g for g in json.loads((W / "app/static/governments.json").read_text())["governments"] if g["id"] == G.ID)
# The front page's examples are pages that exist, with votes, topics and news behind them.
_x, _ex = read, _gov["examples"]
_checks = re.findall(r"\{ record: '([^']+)', .*? found: '([^']+)'", (W / "app/src/v3home.ts").read_text(encoding="utf-8"))
_record = _x("v3-transparency.json")
_missing, _held = {i for g in _record["gaps"] for i in g["items"]}, {i["id"] for g in _record["groups"] for i in g["items"] if i["status"] == "file"}
assert len(_checks) == 4 and all(i in (_held - _missing if found == "Found" else _missing) for i, found in _checks), _checks
assert _ex["bill"] in {b[0] for b in _x("v3-bills.json")} and _ex["topic"] in {t["id"] for t in _x("topics.json")["topics"]}
assert _x("v3/bill/" + _ex["bill"] + ".json")["rolls"] and _x("v3/bill/" + _ex["bill"] + ".json")["topics"]
assert _x("v2/member/" + _ex["legislator"] + ".json")
assert _x("news.json").get(_ex["politician"]) and _x("evidence.json")["funders"].get(_ex["funder"]), "an example with no news or no research"
# ---- the evidence run's inputs
import evidence_inputs as V  # noqa: E402
assert V.short_name("R. Lee Ware") == "Lee Ware" and V.short_name('J.D. "Danny" Diggs') == "Danny Diggs"
titles = {"HB161": "Virginia Lottery; internet gaming authorized", "SB118": "Virginia Lottery; casinos, internet gaming authorized", "HB9": "Oysters; harvest"}
assert V.bills_in("It backs internet gaming (HB 161, SB118). In 2024 it fought HB 9 on taxes.", titles) == {"HB161", "SB118"}
assert V.join_companions({"HB161": {1}, "SB118": {1, 2}, "HB9": {1}}, titles) == [("HB161", "SB118"), ("HB9",)]
gifts = [("Acme PAC", "Political Action Committee", "2025-01-01", 900.0, "1"), ("Friends of X", "Candidate Campaign Committee", "2025-02-01", 100.0, "2")]
lines = V.recipient_lines(gifts, {"acme"})
assert lines[0].startswith("Gave $100 in 1 gifts to 1 committees") and "$900 was paid into its own committee" in lines[1]
print("Virginia's own checks passed")
