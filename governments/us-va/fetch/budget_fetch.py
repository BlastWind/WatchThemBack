"""Download the budget amendments members asked for ("Member Request"), 2012 to 2026, newest session first.

Usage: python3 -I governments/us-va/fetch/budget_fetch.py
For each session: the list of stages and the members' codes; for each budget bill: the list of requests (title, totals) and the
PDF with every request's full text (fund split, explanation). One request a second, redirects refused, one host, generic client
name. Files already on disk are not fetched again. Every request is logged. Sources: data/samples/15_budget_requests/SOURCES.md.
"""
import csv, datetime, re, sys, time, urllib.error, urllib.request
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
OUT = W / "data/samples/15_budget_requests"
SITE, FIRST_YEAR, NEWEST = "https://budget.lis.virginia.gov", 2012, "/amendments/2026/1/"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def log(url, status, size):
    path = OUT / "fetch_log.csv"
    new = not path.exists()
    with path.open("a", newline="") as f:
        csv.writer(f).writerows([["url", "retrieved", "status", "bytes"]] * new + [[url, datetime.datetime.now().isoformat(timespec="seconds"), status, size]])


def fetch(path, name):
    """The bytes of one address, from disk when it is there; b'' when the site refuses it or answers with something else."""
    out = OUT / "raw" / name
    if out.exists():
        return out.read_bytes()
    out.parent.mkdir(parents=True, exist_ok=True)
    time.sleep(1.0)
    try:
        with OPENER.open(urllib.request.Request(SITE + path, headers={"User-Agent": "research-client"}), timeout=180) as r:
            status, body = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, body = e.code, b""
    except OSError as e:
        status, body = type(e).__name__, b""
    # the site answers 200 for a page it does not have
    if status == 200 and (b"find the page you are looking for" in body or (name.endswith(".pdf") and not body.startswith(b"%PDF"))):
        status, body = "200, not the page", b""
    log(SITE + path, status, len(body))
    print(status, len(body), path, flush=True)
    if body:
        part = out.with_suffix(".part")  # a download cut short never looks finished
        part.write_bytes(body)
        part.rename(out)
    return body


def main():
    sessions = re.findall(r"value='(\d{4})\|(\d)' href='/amendments/", fetch(NEWEST, "2026-1/stages.html").decode("utf-8", "replace"))
    for year, n in sessions:
        if int(year) < FIRST_YEAR:
            continue
        at, folder = f"{year}/{n}", f"{year}-{n}"
        stages = fetch(f"/amendments/{at}/", f"{folder}/stages.html").decode("utf-8", "replace")
        lists = re.findall(rf"href='(/amendments/{at}/(\w+)/\w+/MR/)' class='node'>(?:(?!/amendments/).)*?(/get/amendmentpdf/\d+/)(?:(?!/amendments/).)*?Patron Order", stages, re.S)
        named = set(re.findall(rf"/amendments/{at}/(\w+)/\w+/MR/", stages))
        if missing := named - {b for _, b, _ in lists}:
            print("no patron-order PDF named:", folder, sorted(missing), flush=True)
        if named:
            fetch(f"/mbramendments/{at}/", f"{folder}/members.html")
        for path in sorted(set(re.findall(rf"/amendments/{at}/\w+/\w+/MR/", stages))):
            fetch(path, f"{folder}/{path.split('/')[4]}.html")
        for _, bill, pdf in lists:
            fetch(pdf, f"{folder}/{bill}.pdf")
    single = OUT / "single_pages.txt"  # requests the PDFs lack, listed by governments/us-va/normalize/budget_requests.py
    for path in single.read_text().split() if single.exists() else []:
        _, _, year, n, bill, _, _, item, number, _ = path.split("/")
        fetch(path, f"{year}-{n}/single/{bill}_{item}_{number}.html")


if __name__ == "__main__":
    sys.exit(main())
