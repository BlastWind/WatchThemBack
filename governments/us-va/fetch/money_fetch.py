"""Download Report.csv and ScheduleA.csv (or the files named) for a range of months from the Department of Elections
bulk folder.

Usage: python3 -I governments/us-va/fetch/money_fetch.py 2024_01 2026_12 [ScheduleD.csv ...]
One request a second at most, one at a time, redirects refused, one host only. Files already on disk are
not fetched again. 404 months are skipped. Appends one line per request to data/money/fetch_log.csv.
"""
import csv, datetime, sys, time, urllib.error, urllib.request
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
RAW = W / "data/samples/01_contributions/raw"
LOG = W / "data/money/fetch_log.csv"
BASE = "https://apps.elections.virginia.gov/SBE_CSV/CF/"
FILES = ("Report.csv", "ScheduleA.csv")
EXTRA = {"2025_07": ("ScheduleG.csv",)}  # one month of report totals, for the self-check in governments/us-va/normalize/build_money.py


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):  # a redirect becomes an HTTPError, never a second request
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def months(first, last):
    y, m = map(int, first.split("_"))
    while f"{y}_{m:02d}" <= last:
        yield f"{y}_{m:02d}"
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)


assert list(months("2024_11", "2025_02")) == ["2024_11", "2024_12", "2025_01", "2025_02"]


def main(first, last, *files):
    # The user ruled on 2026-12-20 that a robots.txt disallowing us is a refusal; this host's says "Disallow: /".
    sys.exit("apps.elections.virginia.gov disallows automated fetching (robots.txt); see data/decide/2026-12-20-robots/")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    new = not LOG.exists()
    with open(LOG, "a", newline="") as lf:
        log = csv.writer(lf)
        if new:
            log.writerow(["month", "file", "url", "status", "bytes", "retrieved"])
        for mo in months(first, last):
            for name in files or FILES + EXTRA.get(mo, ()):
                dest = RAW / mo / name
                if dest.exists():
                    continue
                url = f"{BASE}{mo}/{name}"
                req = urllib.request.Request(url, headers={"User-Agent": "research-client"})
                time.sleep(1)
                try:
                    with OPENER.open(req, timeout=300) as r:
                        body = r.read()
                        status = r.status
                except urllib.error.HTTPError as e:
                    status, body = e.code, b""
                if status == 200:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    tmp = dest.with_suffix(".part")
                    tmp.write_bytes(body)
                    tmp.rename(dest)
                log.writerow([mo, name, url, status, len(body), datetime.date.today().isoformat()])
                lf.flush()
                print(mo, name, status, len(body), flush=True)


if __name__ == "__main__":
    assert all(f.endswith(".csv") and "/" not in f for f in sys.argv[3:]), "file names only, such as ScheduleD.csv"
    main(*sys.argv[1:])
