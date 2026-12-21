"""Download the 2026 LIS bulk CSVs the data build reads (git-ignored; LIS does not approve redistributing them).

Usage: python3 -I governments/us-va/fetch/lis_fetch.py
One request a second, one at a time, redirects refused, one host only, generic client name. Files already on
disk are not fetched again. Sources are listed in data/samples/06_bill_text/SOURCES.md and 08_rosters/SOURCES.md.
"""
import sys, time, urllib.request
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
BASE = "https://lis.blob.core.windows.net/lisfiles/20261/"
FILES = {  # remote name -> local path
    "BILLS.CSV": "data/samples/06_bill_text/2026_csv/Bills.csv",
    "HISTORY.CSV": "data/samples/06_bill_text/2026_csv/History.csv",
    "VOTE.CSV": "data/samples/06_bill_text/2026_csv/Vote.csv",
    "Summaries.csv": "data/samples/06_bill_text/2026_csv/Summaries.csv",
    "Members.csv": "data/samples/08_rosters/2026_csv/Members.csv",
    "Committees.csv": "data/samples/08_rosters/2026_csv/Committees.csv",
    "CommitteeMembers.csv": "data/samples/08_rosters/2026_csv/CommitteeMembers.csv",
    "SubCommitteeMembers.csv": "data/samples/08_rosters/2026_csv/SubCommitteeMembers.csv",
    "SubCommittees.csv": "data/samples/08_rosters/2026_csv/SubCommittees.csv",
    "Sponsors.csv": "data/samples/08_rosters/2026_csv/Sponsors.csv",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def main():
    opener = urllib.request.build_opener(NoRedirect)
    for remote, local in FILES.items():
        out = W / local
        if out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(BASE + remote, headers={"User-Agent": "research-client"})
        with opener.open(req, timeout=120) as r:
            body = r.read()
        out.write_bytes(body)
        print(remote, len(body), "bytes,", r.headers.get("Last-Modified"))
        time.sleep(1)


if __name__ == "__main__":
    sys.exit(main())
