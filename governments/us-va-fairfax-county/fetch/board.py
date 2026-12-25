"""The Board of Supervisors' meeting summaries, January 2020 on: python3 -I governments/us-va-fairfax-county/fetch/board.py

One PDF a meeting into data/samples/30_fairfax_board_summaries/raw/<date>.pdf, and the list of them, with addresses and checksums, in
meetings.csv beside it. The Clerk's index misses meetings, so each year's schedule (kept for 2022 on) is read too, and a meeting it lists
without a summary is written down with an empty address. A file already there is not asked for again.
"""
import csv, hashlib, html, re, sys, urllib.parse
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # -I leaves it off
import web  # noqa: E402

W = Path(__file__).resolve().parents[3]
HOME = W / "data/samples/30_fairfax_board_summaries"
SITE = "https://www.fairfaxcounty.gov"
FIRST, SCHEDULES = date(2020, 1, 1), range(2022, 2027)
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def fetch(url):
    """The bytes at an address of the county's site."""
    url = urllib.parse.urljoin(SITE, html.unescape(url))
    assert url.startswith(SITE + "/"), url
    return web.get(urllib.parse.quote(url, safe=":/%()?=&"))


def links(page):
    for url, text in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', page, re.S):
        yield url, " ".join(re.sub(r"<[^>]+>", " ", html.unescape(text)).split())


def day(text, year):
    m = re.match(r"([A-Za-z]{3})[a-z]*\.?[ -](\d{1,2})\b", text)
    return date(year, MONTHS.index(m[1].lower()) + 1, int(m[2])) if m and m[1].lower() in MONTHS else None


def indexed(page):
    """{date: address}. The index names a day and never its year: years run from the newest down, days from the first up."""
    out, year, before = {}, 2026, None
    for url, text in links(page):
        at = day(text, year) if ".pdf" in url.lower() else None
        if at and before and at < before:
            year -= 1
            at = day(text, year)
        if at:
            before = at
            said = re.search(r"/(20\d\d)/", url)
            assert not said or int(said[1]) == at.year, (at, url)
            out[at] = url
        if year < FIRST.year:
            break
    return {d: u for d, u in out.items() if d >= FIRST}


def main():
    raw = HOME / "raw"
    index = raw / "summaries_index.html"
    found = indexed(index.read_text(errors="replace"))
    print(len(found), "in the index")
    rows = {d: [d, u, SITE + "/boardofsupervisors/board-meeting-summaries"] for d, u in found.items()}
    for year in SCHEDULES:
        for url, _ in links(fetch(f"/boardofsupervisors/{year}-board-meetings").decode(errors="replace")):
            m = re.search(r"/boardofsupervisors/([a-z]+-\d\d)-(\d{4})(?:-meeting|-fy\d\d-budget)$", url, re.I)
            at = m and day(m[1], int(m[2]))
            if at and at not in rows:
                pdf = [u for u, t in links(fetch(url).decode(errors="replace")) if ".pdf" in u.lower() and "summary" in (t + u).lower()]
                rows[at] = [at, pdf[0] if pdf else "", urllib.parse.urljoin(SITE, url)]
                print("not in the index:", at, pdf, flush=True)
    for at, row in sorted(rows.items()):
        to = raw / f"{at}.pdf"
        row[1] = urllib.parse.urljoin(SITE, html.unescape(row[1])) if row[1] else ""
        if row[1] and not to.exists():
            data = fetch(row[1])
            if data[:4] == b"%PDF":
                to.write_bytes(data)
            print(at, len(data), flush=True)
        row.append(hashlib.sha256(to.read_bytes()).hexdigest() if to.exists() else "")
    with open(HOME / "meetings.csv", "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([["date", "summary", "found_on", "sha256"], *(rows[d] for d in sorted(rows))])
    print("complete:", len(rows), "meetings,", sum(1 for r in rows.values() if not r[3]), "without a summary;", web.speed())


if __name__ == "__main__":
    main()
