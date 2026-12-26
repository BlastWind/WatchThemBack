"""Maryland's campaign finance site, MD CRIS: every contribution, payment, report and committee, by the site's own search and its CSV button.

  python3 -I governments/us-md/fetch/cris.py

Paced by pace.py, resumable: a file that is there is not asked for again. A CSV holds at most 50,000 rows, so a kind of committee is
split by days until each part holds fewer, and a part is kept only when it has exactly the rows the search counts. Finished when
data/samples/25_md_cris/raw/complete.json is there. It stops at the first refusal. The rows hold home addresses: raw/ never leaves this computer."""
import concurrent.futures as cf, csv, datetime as dt, gzip, io, json, sys, time
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path.append(str(Path(__file__).parent))
import pace  # noqa: E402
RAW = W / "data/samples/25_md_cris/raw"
API = "https://api-campaignfinance.maryland.gov/api/PublicGrid/"
MOST = 45000
KINDS = {"TCON": ("GetContributionList", "ContributionPublicGrid", "contributionSearchFilter"), "TEXP": ("GetExpenditureList", "ExpenditurePublicGrid", "expenditureSearchFilter")}
TYPES = ("CC", "PFC", "SLATE", "PCC", "LCC", "PO", "SPAC", "IEC", "ECC", "BIC", "NFC", "IC", "PAC")  # PACs last: three quarters of all rows
DAY = dt.date
ERAS = [(DAY(1900, 1, 1), DAY(2018, 11, 13))] + [(DAY(y, 11, 14) if y == 2018 else DAY(y, 1, 1), DAY(y, 12, 31)) for y in range(2018, 2027)] + [(DAY(2027, 1, 1), DAY(2100, 1, 1))]
FILED = [("1900-01-01", "2018-12-31")] + [(f"{y}-{a}", f"{y}-{b}") for y in range(2019, 2027) for a, b in (("01-01", "03-31"), ("04-01", "06-30"), ("07-01", "09-30"), ("10-01", "12-31"))] + [("2027-01-01", "2100-01-01")]
CRIS = pace.Site(watch=False)  # a CSV takes from 1 to 60 seconds by its size, so the time of a reply says nothing


POOL = cf.ThreadPoolExecutor(pace.MOST)


def post(path, body):
    return CRIS.ask(API + path, json.dumps(body).encode(), {"Content-Type": "application/json"}, 600)


def listed(path, size=1, page=1, **where):
    d = json.loads(post(path, {"pageNumber": page, "pageSize": size, **where}))
    return d.get("data") or d


def export(kind, where):
    _, grid, key = KINDS[kind]
    body = post("DownloadPublicGridData", {"publicGridName": grid, key: {"pageNumber": 1, "pageSize": 10, "sortBy": "TransactionDate", "sortType": "desc", "transactionTypeCode": kind, **where}, "fileName": "x", "type": "CSV"})
    text = body.decode("utf-8-sig").replace("\0", "")  # a few names hold a stray zero byte, which the csv reader refuses
    return text, sum(1 for _ in csv.reader(io.StringIO(text))) - 2  # its first line is a title, its second the names of the columns


def parts(kind, where, first, last):
    """[(first day, last day, rows)] whose rows each fit in one CSV, the days halved until they do."""
    days = {**where, "fromDate": first.isoformat(), "toDate": last.isoformat()}
    count = listed(KINDS[kind][0], transactionTypeCode=kind, **days)["totalItems"]
    if count <= MOST:
        return [(first, last, count)]
    if first == last:
        raise SystemExit(f"{count} rows on one day: {kind} {where} {first}")
    half = first + (last - first) // 2
    return parts(kind, where, first, half) + parts(kind, where, half + dt.timedelta(1), last)


def save(kind, where, first, last, count):  # the days as text, 2026-01-31
    path = RAW / f"{kind}_{where['committeeType']}_{first}_{last}.csv.gz"
    if path.exists():
        return
    text, rows = export(kind, {**where, "fromDate": first, "toDate": last}) if count else ("", 0)
    if rows != count:
        raise SystemExit(f"{path.name}: the search counts {count}, the CSV has {rows}")
    path.with_suffix(".part").write_bytes(gzip.compress(text.encode()))
    path.with_suffix(".part").rename(path)
    print(time.strftime("%H:%M"), path.name, rows, flush=True)


def between(kind, where, plan, have):
    """A few rows carry a time of day, and a search that ends on their day leaves them out, so those of the last day of a part were in none.
    Where that day and the next hold more together than apart, both are asked for again, and one more file keeps what is not held yet."""
    count, new, head = lambda a, b: listed(KINDS[kind][0], transactionTypeCode=kind, **where, fromDate=str(a), toDate=str(b))["totalItems"], {}, []
    for last in (DAY.fromisoformat(p[1]) for p in plan if p[2]):
        then = last + dt.timedelta(1)
        if count(last, then) > count(last, last) + count(then, then):
            rows = list(csv.reader(io.StringIO(export(kind, {**where, "fromDate": str(last), "toDate": str(then)})[0])))
            head, new = rows[:2], {**new, **{r[0]: r for r in rows[2:] if r[0] not in have}}
    out = io.StringIO()
    csv.writer(out).writerows([*head, *new.values()])
    (RAW / f"{kind}_{where['committeeType']}_between.csv.gz").write_bytes(gzip.compress(out.getvalue().encode()))
    return set(new)


def pages(name, path, **sort):
    """Every page of a list, 100 rows each. The site gives no row past the 10,000th, and says nothing: ask for less at a time."""
    at = lambda n: RAW / f"{name}_{n:03d}.json.gz"

    def one(n):
        if not at(n).exists():
            at(n).write_bytes(gzip.compress(json.dumps(listed(path, 100, n, **sort)).encode()))
    one(1)
    total = json.loads(gzip.decompress(at(1).read_bytes()))["totalItems"]
    if total > 10000:
        raise SystemExit(f"{name}: {total} rows, the site stops at 10,000")
    list(POOL.map(one, range(2, -(-total // 100) + 1)))
    print(time.strftime("%H:%M"), name, total, CRIS.speed(), flush=True)


if __name__ == "__main__":
    pages("committees", "GetCommitteeList", sortBy="CommitteeName", sortType="asc")
    for first, last in FILED:
        pages(f"reports_{first}", "GetFilingReportList", sortBy="FiledDate", sortType="asc", filedDateFromDate=first, filedDateToDate=last)
    done = {}
    for kind, types in (("TCON", TYPES), ("TEXP", TYPES)):
        for t in types:
            want = listed(KINDS[kind][0], transactionTypeCode=kind, committeeType=t)["totalItems"]
            plan = RAW / f"plan_{kind}_{t}.json"  # kept, so a second run cuts the days where the first did
            if not plan.exists():
                plan.write_text(json.dumps([[str(a), str(b), n] for few in POOL.map(lambda era: parts(kind, {"committeeType": t}, *era), ERAS) for a, b, n in few]))
            list(POOL.map(lambda p: save(kind, {"committeeType": t}, *p), json.loads(plan.read_text())))
            have = {r[0] for p in RAW.glob(f"{kind}_{t}_*.csv.gz") for r in list(csv.reader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))[2:]}
            if len(have) < want and not (RAW / f"{kind}_{t}_between.csv.gz").exists():
                have |= between(kind, {"committeeType": t}, json.loads(plan.read_text()), have)
            done[f"{kind} {t}"] = {"search": want, "ids": len(have)}
            print(time.strftime("%H:%M"), kind, t, "the search counts", want, "different transactions held", len(have), CRIS.speed(), flush=True)
    # The registration form of each ballot committee this report loads: the only place that names its question and its side.
    ours = {r["code"] for r in csv.DictReader(open(W / "data/ballot/us-md/committees.csv", encoding="utf-8"))}
    for c in (c for p in RAW.glob("committees_*.json.gz") for c in json.loads(gzip.decompress(p.read_bytes()))["items"]):
        form = RAW / f"registration_{c['filingEntityId']}.pdf"
        if str(c["filingEntityId"]) in ours and c["registrationDocumentGuid"] and not form.exists():
            form.write_bytes(CRIS.ask(API.replace("PublicGrid", "PublicFilerDetails") + f"PublicDownloadFile/?documentGuid={c['registrationDocumentGuid']}") or b"")
    done["finished"] = time.strftime("%Y-%m-%d %H:%M")
    (RAW / "complete.json").write_text(json.dumps(done, indent=1))
    print("COMPLETE", flush=True)
