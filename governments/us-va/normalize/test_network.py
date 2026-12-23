"""Checks for the money network. Run after a build: python3 -I governments/us-va/normalize/test_network.py"""
import csv, json, re, sqlite3, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(W / "raters")]  # -I leaves the script's folder off the path
import build_network as N, build_money as B, money_load as L  # noqa: E402

near = lambda a, b, slack=0.01: abs(a - b) <= slack

# One gift in a large-contribution report, the quarterly report and its amendment counts once, for a PAC too; a gift no
# regular report covers yet is kept; two gifts alike in one report are two gifts; the test filer is left out.
def report(rid, uid, kind, start, end, version=0, name="Big PAC", code="PAC-1"):
    return {"ReportId": rid, "ReportUID": uid, "CommitteeCode": code, "CommitteeName": name, "CommitteeType": "Political Action Committee",
            "FilingType": kind, "StartDate": start, "EndDate": end, "AmendmentCount": version, "SubmittedDate": "2025-06-30"}
def line(rid, amount, day, who="Acme Inc"):
    return {"ReportId": rid, "LastOrCompanyName": who, "IsIndividual": "False", "TransactionDate": day, "Amount": amount}
with tempfile.TemporaryDirectory() as tmp:
    month = Path(tmp) / "2025_06"
    month.mkdir()
    def put(name, cols, rows):
        B.write_csv(month / name, cols, [{**{c: "" for c in cols}, **r} for r in rows])
    big = "Large Contribution Report"
    put("Report.csv", L.REPORT_COLS, [report("1", "a", big, "2025-02-01", "2025-02-01"), report("2", "b", "Report", "2025-01-01", "2025-03-31"),
                                     report("3", "b", "Report", "2025-01-01", "2025-03-31", 1), report("4", "c", big, "2025-04-02", "2025-04-02"),
                                     report("5", "d", "Report", "2025-01-01", "2025-03-31", name="XXX_TEST Vendor Filer", code="PAC-2")])
    put("ScheduleA.csv", L.SCHED_A_COLS, [line("1", "5000", "02/01/2025"), line("2", "5000", "02/01/2025"), line("3", "5000", "02/01/2025"),
                                          line("3", "70", "02/03/2025"), line("3", "70", "02/03/2025"), line("4", "900", "04/02/2025"),
                                          line("5", "1", "02/03/2025")])
    put("ScheduleD.csv", L.SCHED_D_COLS, [])
    raw, B.RAW, together = B.RAW, Path(tmp), B.each_month
    B.each_month = lambda folders, name, cols, kept: (B._month((fo / name, cols, frozenset(kept))) for fo in folders)  # in this process: a pool would run this file again
    got = N.load(Counter())[2]
    B.RAW, B.each_month = raw, together
    assert sorted((a["ReportId"], a["amount"]) for a in got) == [("3", 70.0), ("3", 70.0), ("3", 5000.0), ("4", 900.0)], got

# Ties: the user's ruling ties; a company never becomes its PAC by name.
assert N.tie("Dominion Energy", False, "C9", {"dominion energy pac": {"C1"}}) == ""
assert N.tie("Dominion Energy", False, "C9", {}, "C1") == "C1" and N.tie("Dominion Energy", False, "C1", {}, "C1") == ""
assert N.tie("Big PAC", True, "C9", {"big pac": {"C1"}}) == ""  # flagged as an individual: kept as filed
gift = lambda amount, date: {"amount": amount, "date": date}
assert len(N.pair_up([gift(5.0, "2025-01-01")] * 2, [gift(5.0, "2025-01-20")])) == 1  # a payment is used once
assert not N.pair_up([gift(5.0, "2025-01-01")], [gift(5.0, "2025-06-01")])

# Who funds a committee, one step back: a person stays a person, a label comes before the committee's own type.
some = {"p": {"kind": "person", "ctype": "", "code": "", "funder_id": "p"}, "co": {"kind": "organisation", "ctype": "", "code": "", "funder_id": ""},
        "pac": {"kind": "committee", "ctype": "PAC", "code": "C1", "funder_id": "f1"}, "pac2": {"kind": "committee", "ctype": "PAC", "code": "C2", "funder_id": ""},
        "cand": {"kind": "committee", "ctype": "candidate", "code": "C3", "funder_id": ""}, "odd": {"kind": "committee", "ctype": "candidate", "code": "", "funder_id": ""}}
got = N.funded_by([("p", 5), ("co", 90), ("pac", 20), ("pac2", 7), ("cand", 3), ("odd", 1), (N.SMALL, 1)], some, {"f1": ("guns", "Guns"), "p": ("health", "Health")})
assert [(x["id"], x["total"]) for x in got] == [("guns", 20), ("committees", 7), ("individuals", 6), ("party-candidate", 3), ("unlabelled", 91)], got

con = sqlite3.connect(f"file:{B.DB}?mode=ro", uri=True)
nodes = {r[0]: r for r in con.execute("SELECT * FROM network_node")}
flows = {(f, t): r for f, t, *r in con.execute("SELECT * FROM network_flow")}

# Totals per committee equal the kept reports' Schedule A lines, added up here from the raw files.
folders = sorted(p for p in B.RAW.iterdir() if B.MONTHS.match(p.name))
reports = [r for r in B.load_reports(folders)[0] if not N.TEST_FILER.search(r["CommitteeName"])]
last_day = max(r["SubmittedDate"][:10] for r in reports)
kept = {r["ReportId"]: r for r in L.latest(reports).values()}
raw = defaultdict(list)
for fo in folders:
    for a in L.read_cols(fo / "ScheduleA.csv", ("ReportId", "TransactionDate", "Amount")):
        if a and a["ReportId"] in kept:
            mm, dd, yy = a["TransactionDate"][:10].split("/")
            raw[kept[a["ReportId"]]["CommitteeCode"]].append((f"{yy}-{mm}-{dd}", float(a["Amount"]), kept[a["ReportId"]]))
want, count = {}, {}
for code, rows in raw.items():
    periods = {(r["StartDate"][:10], r["EndDate"][:10]) for _, _, r in rows if r["FilingType"] == "Report"}
    once = [x for d, x, r in rows if B.PERIOD_FROM <= d <= last_day and
            (r["FilingType"] == "Report" or not any(s <= d <= e for s, e in periods))]
    want["va-cf-" + code], count["va-cf-" + code] = sum(once), len(once)
into, gifts = Counter(), Counter()
for (f, t), (total, n, *_) in flows.items():
    into[t] += total
    gifts[t] += n
for i, n in nodes.items():
    if n[4]:
        assert near(n[8], want.get(i, 0), 0.05) and near(into[i], n[8], 0.05) and gifts[i] == count.get(i, 0), (i, n[8], want.get(i), into[i])
assert near(sum(into.values()), sum(want.values()), 1)

# The tables hold together: no flow from or to an unknown node, none from a committee to itself, reports named.
assert all((f == N.SMALL or f in nodes) and nodes[t][4] and f != t and r[4] for (f, t), r in flows.items())
assert {r[2] for r in nodes.values()} == {"committee", "organisation", "person"}
assert not any(r[2] == "person" and r[9] < N.NAMED for r in nodes.values())  # nobody under $1,000 in total is named
funders = {i for i, in con.execute("SELECT id FROM funder")}
merged = {i for i, in con.execute("SELECT from_id FROM funder_merge")}
assert all(r[5] in funders or not r[5] for r in nodes.values()) and not merged & set(nodes)  # the site's ids and merges

# graph.json agrees with the node files, and every edge names known nodes.
g = json.loads((N.PAGE / "graph.json").read_text(encoding="utf-8"))
assert set(g) == {"period", "source", "floor", "nodes", "edges"} and (N.PAGE / "graph.json").stat().st_size < 1_500_000
ids = [n["id"] for n in g["nodes"]]
files = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (N.PAGE / "node").iterdir()}
assert len(set(ids)) == len(ids) and set(ids) <= set(files) == {i for (f, t), r in flows.items() if f != N.SMALL and r[0] >= N.PAGED for i in (f, t)}
rows = {way: {i: {r["id"]: r for r in f[way]["rows"]} for i, f in files.items()} for way in ("in", "out")}
for n in g["nodes"]:
    f = files[n["id"]]
    assert set(n) == {"id", "name", "kind", "ctype", "code", "funder_id", "politician_id", "member_id", "in", "out", "ends"}
    assert set(f) == {"id", "name", "kind", "ctype", "code", "spellings", "in", "out", "reported_out", "funded_by", "links", "ends_source"}
    assert near(sum(p["total"] for p in f["funded_by"]), n["in"] if n["code"] else 0, 0.05), ("funded by", n["id"])
    assert n["ends"] == ("" if n["code"] else "no-filing") and near(n["in"], f["in"]["total"]) and near(n["out"], f["out"]["total"])
    for side in (f["in"], f["out"]):
        assert near(sum(r["total"] for r in side["rows"]) + side["individuals_small"], side["total"], 0.05), n["id"]
        for r in side["rows"]:
            assert set(r) == {"id", "name", "kind", "ends", "total", "gifts", "first", "last", "share", "report"}
            assert r["report"].startswith(N.REPORT) and (r["kind"], r["ends"]) == (nodes[r["id"]][2], "" if nodes[r["id"]][4] else "no-filing")
for fid, cs in json.loads((N.PAGE / "funded_by.json").read_text(encoding="utf-8")).items():
    for c in cs:
        assert nodes[c["id"]][5] == fid and near(sum(p["total"] for p in c["parts"]), nodes[c["id"]][8], 0.05), c["id"]
pays = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (N.PAGE / "pay").iterdir()}
assert all(near(sum(x for _, x, _ in rs), flows[f, t][0], 0.05) and len(rs) == flows[f, t][1] for f, to in pays.items() for t, rs in to.items())  # the single payments add up to the total
kin = json.loads((N.PAGE / "families.json").read_text(encoding="utf-8"))
assert set(kin["of"].values()) == set(kin["families"]) and all(set(f) == {"name", "members"} and len(f["members"]) > 1 for f in kin["families"].values())  # a label: no money
assert all(m["name"] == nodes[m["id"]][1] and m["page"] == (m["id"] in files) and kin["of"][m["id"]] == k for k, f in kin["families"].items() for m in f["members"])
seen = set()
for a, b, total, n in g["edges"]:
    assert 0 <= a < len(ids) and 0 <= b < len(ids) and a != b and total >= g["floor"] and (a, b) not in seen
    seen.add((a, b))
    for r in (rows["in"][ids[b]][ids[a]], rows["out"][ids[a]][ids[b]]):
        assert (r["total"], r["gifts"]) == (total, n)
assert len(seen) == sum(r[0] >= g["floor"] for (f, _), r in flows.items() if f != N.SMALL)

# No address, phone or email in anything written.
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}|\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b|ZipCode|AddressLine"
                     r"|\b\d{1,5} [A-Z][a-z]+ (Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Boulevard|Blvd|Court|Ct|Way)\b\.?,? ", re.I)
texts = [(p.name, p.read_text(encoding="utf-8")) for p in [N.PAGE / "graph.json", *(N.PAGE / "node").iterdir(), N.QUEUE, *(p for p in N.OUT.iterdir() if p.suffix == ".csv")]]
texts += [("network_node", "\n".join(r[1] for r in nodes.values()))]
for name, text in texts:
    hit = CONTACT.search(text)
    assert not hit, (name, hit.group(0))

# The questions: every id once, and nothing asked that the names already settle.
q = json.loads(N.QUEUE.read_text(encoding="utf-8"))["items"]
assert len({i["id"] for i in q}) == len(q) and all(re.fullmatch(r"[A-Za-z0-9_-]+", i["id"]) and i["options"] for i in q)
with open(N.OUT / "possible_committee_donors.csv", encoding="utf-8", newline="") as fh:
    pairs = [(r["donor_id"], r["committee_code"]) for r in csv.DictReader(fh)]
assert len(pairs) == len(set(pairs))
print("network checks passed:", len(nodes), "nodes,", len(flows), "flows,", len(ids), "in the graph,", len(seen), "edges")
