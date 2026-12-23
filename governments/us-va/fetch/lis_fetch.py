"""Download the LIS bulk CSVs of every session the data build reads (git-ignored; LIS does not approve redistributing them).

Usage: python3 -I governments/us-va/fetch/lis_fetch.py
One request a second, one at a time, redirects refused, two LIS hosts only, generic client name. Files already on
disk are not fetched again. Sources: data/samples/14_lis_sessions/SOURCES.md.
"""
import sys, time, urllib.error, urllib.request
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
OUT = W / "data/samples/14_lis_sessions"
BLOB, LEGACY = "https://lis.blob.core.windows.net/lisfiles/{}/", "https://legacylis.virginia.gov/SiteInformation/csv/{}/"
FILES = {"Bills.csv": "BILLS.CSV", "History.csv": "HISTORY.CSV", "Vote.csv": "VOTE.CSV"}  # local name -> name on the server, where they differ
CORE = ("Bills.csv", "History.csv", "Vote.csv", "Summaries.csv", "Members.csv", "Committees.csv", "Sponsors.csv")
SEATS = ("CommitteeMembers.csv", "SubCommittees.csv", "SubCommitteeMembers.csv")
# session code -> [(address, its files)]. 2023 is only on the older site; so are the seats and law sections of 2024.
SESSIONS = {
    "20231": [(LEGACY.format("231"), (*CORE, *SEATS, "Section.csv"))],
    "20241": [(BLOB.format("20241"), CORE), (LEGACY.format("241"), (*SEATS, "Section.csv"))],
    "20242": [(BLOB.format("20242"), (*CORE, *SEATS))],
    "20251": [(BLOB.format("20251"), (*CORE, *SEATS))],
    "20261": [(BLOB.format("20261"), (*CORE, *SEATS))],
    "20262": [(BLOB.format("20262"), (*CORE, *SEATS))],
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def main():
    opener = urllib.request.build_opener(NoRedirect)
    for session, places in SESSIONS.items():
        for base, names in places:
            for name in names:
                out = OUT / session / name
                if out.exists():
                    continue
                out.parent.mkdir(parents=True, exist_ok=True)
                req = urllib.request.Request(base + FILES.get(name, name), headers={"User-Agent": "research-client"})
                with opener.open(req, timeout=120) as r:
                    body = r.read()
                part = out.with_suffix(".part")  # a download cut short never looks finished
                part.write_bytes(body)
                part.rename(out)
                print(len(body), out.relative_to(W), flush=True)
                time.sleep(1.0)


if __name__ == "__main__":
    sys.exit(main())
