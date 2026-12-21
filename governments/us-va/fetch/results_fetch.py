"""Download the official results of every election on the Department of Elections results site (enr.elections.virginia.gov,
2023 primaries onward): the list of elections, then one JSON file per election with every contest, candidate, vote
count and the winner flag the Department sets.

Usage: python3 -I governments/us-va/fetch/results_fetch.py
One request a second at most, one at a time, redirects refused, one host only. Files already on disk are not fetched
again, except an election whose results were not yet official when fetched. Appends one line per request to
data/samples/11_results/fetch_log.csv. The site has no robots.txt (checked 2026-12-20).
"""
import csv, datetime, json, re, sys, time, urllib.error, urllib.request
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
RAW = W / "data/samples/11_results/raw"
LOG = W / "data/samples/11_results/fetch_log.csv"
API = "https://enr.elections.virginia.gov/results/public/api"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):  # a redirect becomes an HTTPError, never a second request
        return None


OPENER = urllib.request.build_opener(NoRedirect)
last = [0.0]


def get(url, log):
    time.sleep(max(0.0, 1.0 - (time.time() - last[0])))
    last[0] = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": "research-client"})
    try:
        with OPENER.open(req, timeout=60) as r:
            body, status = r.read(), r.status
    except urllib.error.HTTPError as e:
        body, status = b"", e.code
    log.writerow([datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), url, status, len(body)])
    return json.loads(body) if status == 200 else None


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    new = not LOG.exists()
    with open(LOG, "a", newline="") as lf:
        log = csv.writer(lf)
        if new:
            log.writerow(["retrieved_utc", "url", "status", "bytes"])
        listing = get(f"{API}/jurisdictions/virginia", log)
        assert listing and listing["elections"], "no election list"
        ids = [e["publicElectionId"] for e in listing["elections"]]
        assert all(re.fullmatch(r"[A-Za-z0-9_-]+", i) for i in ids), ids  # each id becomes a file name
        (RAW / "elections.json").write_text(json.dumps([{"id": e["publicElectionId"], "date": e["electionDate"]} for e in listing["elections"]], indent=1))
        for i in ids:
            f = RAW / f"{i}.json"
            if f.exists() and json.loads(f.read_text())["election"]["isOfficialResults"]:
                continue
            d = get(f"{API}/elections/virginia/{i}/data", log)
            if d is None:
                print("missing:", i)
                continue
            f.write_text(json.dumps(d))
            print(i, len(d["ballotItems"]), "contests", "official" if d["election"]["isOfficialResults"] else "NOT YET OFFICIAL")


if __name__ == "__main__":
    main(*sys.argv[1:])
