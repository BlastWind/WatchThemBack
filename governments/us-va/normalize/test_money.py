"""Checks for the money side. Run after a build: python3 -I governments/us-va/normalize/test_money.py"""
import csv, json, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(W / "raters")]  # -I leaves the script's folder off the path
import money_load as L, build_money as B  # noqa: E402

# Merging funders the user ruled the same: the group keeps the id with the most dollars; contradictions fail.
plan = B.merge_plan([("a", "b", "same (user)"), ("b", "c", "same (user)"), ("x", "gone", "same (user)")], [],
                    {"a": 5.0, "b": 50.0, "c": 1.0, "x": 9.0})
assert plan == {"a": ("b", "same (user)"), "c": ("b", "same (user)")}, plan  # "gone" is not in this build: skipped
assert B.merge_plan([("a", "b", "same")], [], {"a": 3.0, "b": 3.0}) == {"b": ("a", "same")}  # tie: smaller id kept
try:
    B.merge_plan([("a", "b", "same"), ("b", "c", "same")], [("a", "c", "different")], {"a": 1.0, "b": 1.0, "c": 1.0})
    raise SystemExit("a 'different' ruling inside a merged group must fail")
except AssertionError:
    pass

# The duplicate finder: every funder is a starting point; abbreviations spelled out; people's names word by word.
def _f(i, kind, norm, total):
    return {"id": i, "key": (kind, norm, i), "norm": norm, "name": norm, "kind": kind, "total": total}
_fs = {f["id"]: f for f in [_f("o1", "o", "virginia beer wholesalers association", 9.0),
                             _f("o2", "o", "va beer wholesalers assoc", 500.0),
                             _f("o3", "o", "tiny shop", 1.0), _f("o4", "o", "tiny shops", 2.0),
                             _f("i1", "i", "william murray", 9.0), _f("i2", "i", "william ray", 9.0),
                             _f("i3", "i", "william murdy", 9.0), _f("i4", "i", "sarah oneill", 9.0),
                             _f("i5", "i", "sarah oneil", 1.0), _f("i6", "i", "ben davenport jr", 1.0),
                             _f("i7", "i", "ben davenport", 2.0)]}
_got = {(r[0], r[4]): r[8] for r in B.near_matches(_fs)}
assert _got == {("o2", "o1"): "same name once abbreviations are spelled out",  # A is the one with more dollars
                ("o4", "o3"): "similar spelling (0.95)",  # small funders are searched too
                ("i4", "i5"): "similar spelling (each word close)"}, _got
import tempfile
with tempfile.TemporaryDirectory() as _d:
    _p = Path(_d) / "pairs.csv"
    _p.write_text("funder_a_id,funder_b_id,answer\nb,a,same (user)\n")
    assert B.keep_answers(_p, ["funder_a_id", "funder_b_id", "answer"], [["a", "b", ""]], ["funder_a_id", "funder_b_id"],
                          unordered=True) == [["a", "b", "same (user)"]]  # an answer follows a pair listed the other way round
from collections import Counter  # noqa: E402
assert B.by_count(Counter({"b": 2, "a": 2, "c": 5})) == [("c", 5), ("a", 2), ("b", 2)]  # ties never follow file order
# the shown name: the raters' pick for the funder or one merged into it, only while it is still a spelling of it
assert B.shown_name(Counter({"Dominion PAC": 9, "Dominion Energy PAC": 2}), ["f1", "f2"], {"f2": "Dominion Energy PAC"}) == "Dominion Energy PAC"
assert B.shown_name(Counter({"VA Beer Assn": 9, "VIRGINIA BEER ASSOCIATION": 3, "Virginia Beer Association": 2}), ["f1"], {}) == "Virginia Beer Association"
assert B.shown_name(Counter({"VA Beer Assn": 9, "Virginia Beer Association PAC": 2, "Virginia Wine Association": 5}), ["f1"], {}) == "VA Beer Assn"  # the PAC and another name are no spelling of it
assert B.shown_name(Counter({"Dominion PAC": 9}), ["f1"], {"f1": "Gone Name", "f9": "Dominion PAC"}) == "Dominion PAC"

# Name normalisation.
org = L.norm_org
assert org("The Dominion Energy, Inc. PAC") == org("DOMINION ENERGY INC") == "dominion energy"
assert org("Smith & Jones LLC") == org("Smith and Jones, L.L.C.".replace("L.L.C.", "LLC")) == "smith and jones"
assert org("Virginia Sierra Club Political Action Committee") == org("Virginia Sierra Club PAC")
assert org("Cozen O?Connor") == org("Cozen O'Connor") == "cozen oconnor"
assert org("PAC") == "pac" and org("Inc") == "inc"  # a name is never emptied
assert org("Dominion Energy") != org("Dominion Energy Virginia")  # no fuzzy merging
per = L.norm_person
assert per("John A.", "Smith") == per("JOHN", "smith") == "john smith"
assert per("John", "Smith", "Jr.") == per("John", "Smith Jr") == "john smith jr" != per("John", "Smith")
line = lambda first, last, z, ind="True": dict(FirstName=first, MiddleName="", LastOrCompanyName=last, Suffix="",
                                               ZipCode=z, IsIndividual=ind)
assert L.funder_key(line("Ann", "Lee", "23220-1234"), "CC-1") == L.funder_key(line("ann", "LEE", "23220"), "CC-2")
assert L.funder_key(line("Ann", "Lee", "23220"), "CC-1") != L.funder_key(line("Ann", "Lee", "23221"), "CC-1")  # ZIP differs
assert L.funder_key(line("", "HELMER FOR VIRGINIA", "23220"), "CC-1") == L.funder_key(line("", "Helmer for Virginia", "", "False"), "CC-1")  # a committee flagged as a person
assert L.funder_key(line("WAYNE", "KOPAC", "23220"), "CC-1")[0] == L.funder_key(line("FELISA", "MACASPAC", "23220"), "CC-1")[0] == "i"
assert L.funder_key(line("Ann", "Lee", ""), "CC-1") != L.funder_key(line("Ann", "Lee", ""), "CC-2")  # no ZIP: no cross-committee merge
assert L.funder_key(line("", "Acme Inc", "23220", "False"), "CC-1") == L.funder_key(line("", "ACME", "90210", "False"), "CC-2")

# Kind of funder.
reg = {"clean virginia fund": "PAC"}
assert L.kind_of(True, ["Friends of X"], reg)[0] == "individual"  # the file's flag decides first
assert L.kind_of(False, ["Clean Virginia Fund"], reg)[:2] == ("political committee", "PAC")
assert L.kind_of(False, ["Fairfax County Democratic Committee"], {})[:2] == ("political committee", "party")
assert L.kind_of(False, ["Jane Doe for Delegate"], {})[:2] == ("political committee", "candidate")
assert L.kind_of(False, ["VADPAC"], {})[:2] == ("political committee", "PAC")
assert L.kind_of(False, ["Pacific Coast Supply"], {})[0] == "business or organisation"

# Amendments: the highest AmendmentCount per ReportUID wins.
v = lambda uid, n, rid: dict(ReportUID=uid, AmendmentCount=str(n), ReportId=str(rid))
assert {k: r["ReportId"] for k, r in L.latest([v("u", 0, 9), v("u", 2, 5), v("u", 1, 7), v("w", 0, 1)]).items()} == {"u": "5", "w": "1"}

# Large-contribution reports: a line inside a regular report's period is dropped, one after it is kept.
rep = lambda kind, s="2025-01-01", e="2025-03-31": dict(FilingType=kind, CommitteeCode="CC-1", StartDate=s, EndDate=e)
ln = lambda kind, date: dict(rep=rep(kind), date=date, amount=5000.0, key=("o", "acme", ""))
kept = B.drop_large_report_repeats([ln("Report", "2025-02-01"), ln("Large Contribution Report", "2025-02-01"),
                                    ln("Large Contribution Report", "2025-04-02")], __import__("collections").Counter())
assert [(a["rep"]["FilingType"], a["date"]) for a in kept] == [("Report", "2025-02-01"), ("Large Contribution Report", "2025-04-02")]

# Committee matching never guesses.
row = lambda name, party="Democratic", office="Member, House Of Delegates", d="House Of Delegates - 9th District", code="CC-1", cname="X": dict(
    CommitteeCode=code, CommitteeName=cname, CommitteeType="Candidate Campaign Committee", CandidateName=name, Party=party,
    OfficeSought=office, District=d, ReportYear="2025")
match = lambda rows, member=("H0001", "Bill Q. Doe"): L.match_committees([member], rows)
got, miss = match([row("Mr. William Doe")])
assert not miss and (got[0]["party"], got[0]["district"]) == ("D", "9") and "bill=william" in got[0]["evidence"]
assert match([row("John Doe")])[0] == []  # same last name only
assert match([row("Robert Doe")])[0] == []  # Bill is not Robert
assert match([row("Bill Doe", office="Sheriff")])[0] == []  # not a House or Senate office
assert match([row("Bill Doe", office="", cname="Friends of Bill Doe")])[0] == []  # blank office, no office in the name
assert match([row("Bill Doe", office="0.00", cname="Doe for Delegate")])[0][0]["evidence"].endswith("office read from committee name")
assert match([row("Bill Doe"), row("Bill Doe", party="Republican", code="CC-2")])[0] == []  # two parties
assert match([row("Bill Doe"), row("Bill Doe", d="12", code="CC-2")])[0] == []  # two committees, no shared district
assert len(match([row("Bill Doe"), row("Bill Doe", d="12")])[0]) == 1  # one committee, two district numbers: one filer
assert L.match_committees([("H0001", "JJ Doe")], [row("Jas Doe", office="")], {"CC-1": "H0001"})[0][0]["evidence"].startswith("confirmed by the user")
both = L.match_committees([("H0001", "Ann Doe"), ("S0001", "Ann Doe")],
                          [row("Ann Doe"), row("Ann Doe", office="Senate", d="3", code="CC-2")])[0]
assert {(x["lis_id"], x["committee_code"]) for x in both} == {("H0001", "CC-1"), ("S0001", "CC-2")}
assert L.chamber("HD") == "H" and L.chamber("SD") == "S" and L.chamber("Member School Board") == ""

# A rebuild must not wipe a person's answers in a review file.
import tempfile  # noqa: E402
with tempfile.TemporaryDirectory() as d:
    f = B.Path(d) / "r.csv"
    B.write_csv(f, ["a", "b", "ans"], [["1", "2", "different"], ["3", "4", ""], ["9", "9", "same"]])
    assert B.keep_answers(f, ["a", "b", "ans"], [["1", "2", ""], ["3", "4", ""], ["5", "6", ""]], ["a", "b"]) == \
        [["1", "2", "different"], ["3", "4", ""], ["5", "6", ""], ["9", "9", "same"]]

# After a build: the page data equals the database.
assert B.DB.exists(), "run governments/us-va/normalize/build_db.py and governments/us-va/normalize/build_money.py first"
con = sqlite3.connect(f"file:{B.DB}?mode=ro", uri=True)
money = sorted((B.PAGE / "money").glob("*.json"))
assert money, "run governments/us-va/normalize/build_money.py first"
members = {i for i, in con.execute("SELECT id FROM member")}
kinds = dict(con.execute("SELECT id, kind FROM funder"))
grand = 0
for p in money:
    d = json.loads(p.read_text())
    # one file per politician whose committees are loaded; a member's file is under the member id
    assert B.SAFE_ID.fullmatch(p.stem) and d["politician_id"] == p.stem and (d["member_id"] in ("", p.stem)) and (p.stem in members) == bool(d["member_id"])
    total, n = con.execute("SELECT ROUND(COALESCE(SUM(amount), 0), 2), COUNT(*) FROM contribution WHERE politician_id = ?", (p.stem,)).fetchone()
    assert abs(d["total_raised"] - total) < 0.005 and d["contributions"] == n, p
    assert abs(sum(k["total"] for k in d["by_kind"].values()) - total) < 0.02, p
    assert not total or abs(sum(k["share"] for k in d["by_kind"].values()) - 1) < 0.001, p
    assert len(d["top_funders"]) <= 25 and all(f["id"] != B.SMALL for f in d["top_funders"])
    for f in d["top_funders"]:
        t, = con.execute("SELECT ROUND(SUM(amount), 2) FROM contribution WHERE politician_id = ? AND funder_id = ?", (p.stem, f["id"])).fetchone()
        assert abs(f["total"] - t) < 0.005 and kinds[f["id"]] == f["kind"]
        assert (B.PAGE / "funder" / f"{f['id']}.json").exists(), f["id"]
    grand += d["total_raised"]
db_total, = con.execute("SELECT SUM(amount) FROM contribution").fetchone()
assert abs(grand - db_total) < 1, (grand, db_total)
for p in (B.PAGE / "funder").glob("*.json"):
    d = json.loads(p.read_text())
    t, = con.execute("SELECT ROUND(SUM(amount), 2) FROM contribution WHERE funder_id = ?", (p.stem,)).fetchone()
    assert B.SAFE_ID.fullmatch(p.stem) and abs(d["total_given"] - t) < 0.005, p
    assert sorted(d["spellings"]) == sorted(n for n, in con.execute("SELECT name FROM names WHERE id = ? AND kind = 'funder'", (p.stem,)))
    # merged_from: the funder itself plus every id merged into it, and their dollars add up to the funder's
    parts = {x["id"] for x in d["merged_from"]}
    assert parts == {p.stem} | {i for i, in con.execute("SELECT from_id FROM funder_merge WHERE into_id = ?", (p.stem,))}, p
    assert abs(sum(x["total"] for x in d["merged_from"]) - t) < 0.01 * len(parts), p

# The tables agree with each other.
assert con.execute("SELECT COUNT(*) FROM contribution WHERE funder_id NOT IN (SELECT id FROM funder)").fetchone()[0] == 0
assert con.execute("SELECT COUNT(*) FROM contribution WHERE committee_id NOT IN (SELECT 'va-cf-' || code FROM committee_politician)").fetchone()[0] == 0
assert con.execute("SELECT COUNT(*) FROM contribution c JOIN committee_politician k ON c.committee_id = 'va-cf-' || k.code WHERE c.politician_id != k.politician_id OR c.member_id != k.member_id").fetchone()[0] == 0
# Individuals' ids come from the register and never move: every one in the tables is in it, once.
if B.REGISTER.exists():
    reg = [r["id"] for r in csv.DictReader(open(B.REGISTER, encoding="utf-8"))]
    assert len(reg) == len(set(reg))
    assert not {i for i, in con.execute("SELECT DISTINCT donor_id FROM contribution WHERE donor_id LIKE 'funder-%-%'")} - set(reg)
assert con.execute("SELECT COUNT(*) FROM campaign_committee WHERE member_id NOT IN (SELECT id FROM member)").fetchone()[0] == 0
assert con.execute("SELECT COUNT(*) FROM contribution WHERE report_id = '' OR date < ?", (B.PERIOD_FROM,)).fetchone()[0] == 0
assert con.execute("SELECT COUNT(*) FROM funder WHERE id NOT IN (SELECT id FROM names WHERE kind = 'funder')").fetchone()[0] == 0
# Individuals under $100 in total are in the aggregate only: no named individual funder is below the floor.
assert con.execute("SELECT COUNT(*) FROM (SELECT f.id FROM funder f JOIN contribution c ON c.funder_id = f.id WHERE f.kind = 'individual' "
                   "AND f.id != ? GROUP BY f.id HAVING SUM(c.amount) < ?)", (B.SMALL, B.FLOOR)).fetchone()[0] == 0
assert con.execute("SELECT COUNT(*) FROM contribution WHERE funder_id = ? AND raw_donor_name != ''", (B.SMALL,)).fetchone()[0] == 0

# No address, phone or email in anything written, and neutral wording.
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I)
PHONE = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
STREET = re.compile(r"\b\d{1,5} [A-Z][a-z]+ (Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Boulevard|Blvd|Court|Ct|Way)\b\.?,? ")
BANNED = re.compile(r"\b(bought|influenced|influence)\b", re.I)
files = [*money, *(B.PAGE / "funder").glob("*.json"), *(p for p in B.OUT.iterdir() if p.suffix in (".csv", ".json"))]
for p in files:
    text = p.read_text()
    for rx in (EMAIL, PHONE, STREET, BANNED):
        hit = rx.search(text)
        assert not hit, (p.name, hit.group(0))
    assert not re.search(r"ZipCode|AddressLine|SubmitterPhone|SubmitterEmail", text), p
for name, in con.execute("SELECT name FROM names WHERE kind = 'funder' UNION SELECT raw_donor_name FROM contribution"):
    assert not EMAIL.search(name) and not PHONE.search(name), name
cols = [c[1] for t in ("funder", "campaign_committee", "contribution", "payment") for c in con.execute(f"PRAGMA table_info({t})")]
assert not [c for c in cols if re.search("zip|address|phone|email|city", c, re.I)], cols
for p in (W / "governments/us-va/normalize/money_load.py", W / "governments/us-va/normalize/build_money.py"):
    assert not BANNED.search(p.read_text()), p
# Spending: each member file's spent total is the database's, no address column was read (SCHED_D_COLS), and a
# payee flagged as a committee is never an individual.
assert not set(L.SCHED_D_COLS) & {"AddressLine1", "AddressLine2", "City", "StateCode", "ZipCode"}
for f in money:
    d = json.loads(f.read_text())
    got = con.execute("SELECT ROUND(COALESCE(SUM(amount), 0), 2), COUNT(*) FROM payment WHERE politician_id = ?", (d["politician_id"],)).fetchone()
    assert [d["spent"]["total"], d["spent"]["payments"]] == list(got), f.name
    cs = d["spent"]["by_category"]  # the categories add up to the whole
    assert sum(c["payments"] for c in cs) == got[1] and abs(sum(c["total"] for c in cs) - got[0]) < 0.01 * max(1, len(cs)), f.name
assert con.execute("SELECT COUNT(*) FROM payment WHERE payee_is_individual = 1 AND payee_committee != ''").fetchone()[0] == 0
# Nearly every dollar has a category; the rest is shown as "Not yet sorted". After a refresh, new purposes go through the two raters first.
_left, _all = con.execute("SELECT SUM(CASE category WHEN '' THEN amount ELSE 0 END), SUM(amount) FROM payment").fetchone()
assert _left < 0.03 * _all, (_left, _all, "too many unsorted purposes: see spending_categories.py more")
print("money checks passed:", len(money), "politician files,", len(list((B.PAGE / "funder").glob("*.json"))), "funder files")

# The id register: an existing individual keeps the id even when a new donor of the same name gave earlier.
with tempfile.TemporaryDirectory() as tmp:
    reg = Path(tmp) / "ids.csv"
    one = {("i", "jane doe", "22301"): [{"date": "2025-03-01"}]}
    first = B.assign_ids(one, one, reg)
    both = {**one, ("i", "jane doe", "23220"): [{"date": "2024-01-01"}]}
    second = B.assign_ids(both, None, reg)
    assert second[("i", "jane doe", "22301")] == first[("i", "jane doe", "22301")] and first[("i", "jane doe", "22301")].endswith("-1")
    assert second[("i", "jane doe", "23220")].endswith("-2")
print("id register check passed")
