"""Download the lists and documents of what the Governor and the Attorney General did in office, beyond bills.

Usage: python3 -I governments/us-va/fetch/acts_fetch.py [--again]
One request at a time, one a second, generic client name. Files already on disk are not fetched again, so a run that
stopped goes on where it was; --again fetches the live list pages anew, for new orders and opinions. Every attempt is
a line of fetch_log.csv. The clemency reports name people: they stay in raw/, which git ignores.
Sources: data/samples/16_office_acts/SOURCES.md.
"""
import csv, datetime, gzip, hashlib, html, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
OUT = W / "data/samples/16_office_acts"
RAW, LOG = OUT / "raw", OUT / "fetch_log.csv"
HOSTS = ("www.governor.virginia.gov", "web.archive.org", "www.oag.state.va.us", "rga.lis.virginia.gov")
ACTIONS, OAG = "https://www.governor.virginia.gov/executive-actions/", "https://www.oag.state.va.us"
OPINION = OAG + "/annual-reports-opinions/official-opinions?view=article&id={}&catid=30"
ARCHIVE = "https://web.archive.org/web/{}id_/{}"  # id_ = the page as it was, without the archive's own links

# governor -> the last capture of the list page before the next governor took over (None = the live page)
ORDER_LISTS = {"Ralph Northam": "20220115040804", "Glenn Youngkin": "20260117044306", "Abigail Spanberger": None}
OPINION_LISTS = {2022: "2247:2022-official-opinions", 2023: "2523:2023-official-opinions", 2024: "2669:2023-official-opinions-2",
                 2025: "2820:2023-official-opinions-3", 2026: "2945:2026-official-opinions"}
CASES = OAG + "/consumer-protection/index.php/laws-cases/lawsuits-settlements"
CLEMENCY = {y: f"https://rga.lis.virginia.gov/Published/{y}/SD2" for y in range(2020, 2027)}  # by year of publication

captured = lambda stamp, url: ARCHIVE.format(stamp, url) if stamp else url
LIVE = {ACTIONS, OPINION.format(OPINION_LISTS[max(OPINION_LISTS)]), CASES}


def path_of(url):
    """Where an address is kept: a readable name, made unique by a hash of the address."""
    name = re.sub(r"[^\w.-]+", "_", urllib.parse.unquote(urllib.parse.urlsplit(url).path.rstrip("/").split("/")[-1]))[:60]
    return RAW / f"{hashlib.sha1(url.encode()).hexdigest()[:8]}_{name}"


def pdf_links(page, base):
    """Every address of a PDF a page links to, once each, in page order."""
    hrefs = re.findall(r"""<a\s[^>]*?href=(?:"([^"]*)"|'([^']*)')""", page, re.I)
    urls = (urllib.parse.urljoin(base, html.unescape(a or b).strip()) for a, b in hrefs)
    return list(dict.fromkeys(u for u in urls if u.lower().split("?")[0].endswith(".pdf")))


class SameHosts(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        ok = urllib.parse.urlsplit(newurl).hostname in HOSTS
        return super().redirect_request(req, fp, code, msg, headers, newurl) if ok else None


OPENER = urllib.request.build_opener(SameHosts)


def attempt(url):
    """(status, body): the body is None unless the answer is what was asked for."""
    assert urllib.parse.urlsplit(url).hostname in HOSTS, url
    asked = urllib.parse.quote(url, safe=":/?&=%(),'+~;@!$*")
    try:
        with OPENER.open(urllib.request.Request(asked, headers={"User-Agent": "research-client"}), timeout=120) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        return e.code, None
    except OSError as e:
        return type(e).__name__, None
    body = gzip.decompress(body) if body.startswith(b"\x1f\x8b") else body  # the archive sends some pages packed, unasked
    wants_pdf = url.lower().endswith("pdf")
    return (200, body) if body.startswith(b"%PDF") or not wants_pdf else ("not a PDF", None)


def fetch(url, again=False):
    """The file of an address, downloaded if it is not here; None if the site did not give it."""
    out = path_of(url)
    if out.exists() and not again:
        return out
    status, body = attempt(url)
    with LOG.open("a", newline="") as f:
        csv.writer(f).writerow([url, datetime.date.today().isoformat(), status, len(body or b""), out.name if body else ""])
    if body:
        part = out.with_suffix(".part")  # a download cut short never looks finished
        part.write_bytes(body)
        part.rename(out)
    else:
        print("not fetched:", status, url, flush=True)
    time.sleep(1.0)
    return out if out.exists() else None


def last_good(original):
    """The archive's last capture of a document that worked, for one whose nearest capture is an error page."""
    ask = "https://web.archive.org/cdx/search/cdx?url=" + urllib.parse.quote(original, safe="") + "&filter=statuscode:200&limit=-1&fl=timestamp"
    status, body = attempt(ask)
    time.sleep(1.0)
    stamp = (body or b"").decode(errors="replace").strip()
    return stamp if re.fullmatch(r"\d{14}", stamp) else None


def held():
    """original address -> the address it was downloaded from, for every document we have."""
    with LOG.open(newline="") as f:
        return {r["url"].split("id_/")[-1]: r["url"] for r in csv.DictReader(f) if r["status"] == "200"}


def fetch_document(stamp, original):
    if original in held() or fetch(captured(stamp, original)) or not stamp:
        return
    good = last_good(original)
    if good:
        fetch(captured(good, original))


def main(again=False):
    RAW.mkdir(parents=True, exist_ok=True)
    if not LOG.exists():
        LOG.write_text("url,date,status,bytes,file\n")
    lists = [(captured(s, ACTIONS), s, r"/pdf/|/executive-actions/") for s in ORDER_LISTS.values()] + \
            [(OPINION.format(i), None, r"/Opinions/") for i in OPINION_LISTS.values()]
    for url, stamp, wanted in lists:
        page = fetch(url, again and url in LIVE)
        base = ACTIONS if stamp else url
        links = pdf_links(page.read_text(errors="replace"), base) if page else []
        [fetch_document(stamp, u) for u in links if re.search(wanted, u)]
    fetch(CASES, again)
    [fetch(u) for page in CLEMENCY.values() for u in (page, page + "/PDF")]


if __name__ == "__main__":
    assert pdf_links("""<a class="x" href='/a%20b.pdf'>1</a><a href="/c.html">2</a><a href="/a%20b.pdf">1</a>""", OAG) == [OAG + "/a%20b.pdf"]
    sys.exit(main("--again" in sys.argv))
