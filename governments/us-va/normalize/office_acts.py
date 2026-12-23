"""What the Governor and the Attorney General did in office beyond bills: orders, clemency counts, opinions, cases.

Usage: python3 -I governments/us-va/normalize/office_acts.py   (after governments/us-va/fetch/acts_fetch.py)
Reads data/samples/16_office_acts/raw/, writes data/offices/us-va/acts/*.csv and prints what a person should look at.
Needs pdftotext, and tesseract for scans. Method and weak points: data/offices/us-va/acts/METHOD.md.
Clemency reports name people: only counts leave this file, never a name.
"""
import csv, html, re, runpy, subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path

W = Path(__file__).resolve().parents[3]
OUT = W / "data/offices/us-va/acts"
F = runpy.run_path(str(W / "governments/us-va/fetch/acts_fetch.py"))  # its lists of addresses and where each is kept
path_of, captured, ACTIONS, OAG = F["path_of"], F["captured"], F["ACTIONS"], F["OAG"]

ISO = str  # YYYY-MM-DD, or YYYY-MM where only the month is known
MONTHS = "January February March April May June July August September October November December".split()
KINDS = {"EO": "executive order", "ED": "executive directive"}
# who held the office, by first day
GOVERNORS = [("2018-01-13", "Ralph Northam"), ("2022-01-15", "Glenn Youngkin"), ("2026-01-17", "Abigail Spanberger")]
ATTORNEYS_GENERAL = [("2014-01-11", "Mark Herring"), ("2022-01-15", "Jason Miyares"), ("2026-01-17", "Jay Jones")]

text = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", s))).strip()
page = lambda url: path_of(url).read_text(errors="replace")
holder = lambda terms, day: [name for start, name in terms if start <= day][-1]
absolute = lambda href, base=OAG: re.sub(r"^/", base + "/", html.unescape(href).strip()).replace(" ", "%20")


def scanned(pdf, last):
    """The first or last page of a scan, read by tesseract; kept beside it, since reading takes a second or two."""
    kept = pdf.with_suffix(".ocr.txt")
    if not kept.exists():
        pages = re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout)
        n = pages[1] if last and pages else "1"
        image = subprocess.run(["pdftoppm", "-r", "200", "-gray", "-f", n, "-l", n, str(pdf)], capture_output=True).stdout
        kept.write_bytes(subprocess.run(["tesseract", "stdin", "stdout"], input=image, capture_output=True).stdout)
    return kept.read_text(errors="replace")


def pdf_text(url, last=False):
    """The text of a downloaded PDF (of its first or last page if it is a scan); empty if it was not downloaded."""
    pdf = path_of(url)
    if not pdf.exists():
        return ""
    body = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True).stdout.decode(errors="replace")
    return body if len(body.split()) > 50 else scanned(pdf, last)


def iso(words) -> ISO:
    return datetime.strptime(re.sub(r"\s+", " ", words.replace(",", " ")).strip(), "%B %d %Y").date().isoformat()


def signed(body) -> ISO:
    """The day in "Given under my hand ... this 15th day of January, 2022"; empty if it cannot be read."""
    end = re.split(r"Given\s+under", body)[-1] if re.search(r"Given\s+under", body) else ""  # "th" can sit anywhere: it is raised type
    found = re.search(rf"\b(\d{{1,2}})\s*(?:st|nd|rd|th)?\W+day\s+(?:th\s+)?of\s+({'|'.join(MONTHS)})\W+(?:th\s+)?(20\d\d)", end, re.I)
    return iso("{1} {0} {2}".format(*found.groups())) if found else ""


def first_date(body) -> ISO:
    """The first date near the top of a letter."""
    found = re.search(rf"\b(?:{'|'.join(MONTHS)})\s+\d{{1,2}}\s*,\s*20\d\d", body[:2500])
    return iso(found[0]) if found else ""


def orders_on(listing):
    """(kind, number, title, date, href) for each order a list page shows, once each."""
    rows = re.findall(r'<a\s[^>]*?href="([^"]*)"[^>]*>\s*(E[OD])-?\s*(\d+)(.*?)</a>(.*?)</p>', listing, re.S)
    clean = lambda href, kind, n, title, rest: (kind, int(n), re.sub(r"^[-\s]+", "", text(title)), iso(re.search(r"[A-Z]\w+ \d+, 20\d\d", text(rest))[0]), html.unescape(href))
    return list(dict.fromkeys(clean(*r) for r in rows))


def orders():
    have = F["held"]()
    for governor, stamp in F["ORDER_LISTS"].items():
        for kind, n, title, listed, href in orders_on(page(captured(stamp, ACTIONS))):
            original = F["urllib"].parse.urljoin(ACTIONS, href)
            url = have.get(original, captured(stamp, original))
            day = signed(pdf_text(url, last=True))  # the list's own dates are a day early for the orders of January 2022
            yield {"number": n, "kind": KINDS[kind], "date": day or listed, "title": title, "governor": governor,
                   "url": url.replace("id_/", "/"), "signed": day, "listed": listed, "held": original in have}


def opinions_on(listing):
    """(month, number, asked by, subject, href) for each row of a year's page; months are headings above the rows."""
    month = ""
    for heading, row in re.findall(r'<h3 data-rlta-element="heading">(.*?)</h3>|<tr[^>]*>(.*?)</tr>', listing, re.S):
        month = text(heading)[:3] or month
        cells, link = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S), re.search(r"""href=(["'])(.*?)\1""", row)
        if link and len(cells) == 3:
            yield month, *map(text, cells), link[2]


def opinions():
    for year, listing in F["OPINION_LISTS"].items():
        for month, n, asked_by, subject, href in opinions_on(page(F["OPINION"].format(listing))):
            url = absolute(href)
            in_month = f"{year}-{[m[:3] for m in MONTHS].index(month) + 1:02}"
            day = first_date(pdf_text(F["urllib"].parse.urljoin(OAG, html.unescape(href).strip())))
            day = day if day.startswith(in_month) else in_month
            yield {"number": n, "date": day, "attorney_general": holder(ATTORNEYS_GENERAL, day), "asked_by": asked_by,
                   "subject": subject, "url": url, "listed": in_month}


SECTION = r"(?m)^[^\w\n]*((?:Simple|Medical|Absolute|Conditional|Partial) Pardon|Restoration of (?:Civil )?Rights)s?\b[^\n]{0,60}$"
# what is written once per person: the closing sentence, the line that grants it, or the date a person's rights were restored
ONCE = {"Simple Pardon": r"will\s+not\s+operate", "Medical Pardon": r"In\s+view\s+of", "Restoration of civil rights": r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"}


def clemency_in(report):
    """kind -> how many people, counted section by section."""
    parts = re.split(SECTION, report.replace("\f", "\n"))
    named = [("Restoration of civil rights" if k.startswith("Rest") else k, body) for k, body in zip(parts[1::2], parts[2::2])]
    counts = Counter()
    for kind, body in named:
        counts[kind] += len(re.findall(ONCE.get(kind, r"hereby\s+grant"), body))
    return counts


def clemency():
    for published, url in F["CLEMENCY"].items():
        for kind, count in clemency_in(pdf_text(url + "/PDF")).items():
            yield {"year": published - 1, "governor": holder(GOVERNORS, f"{published - 1}-02-01"), "kind": kind.lower(), "count": count, "url": url}


def cases():
    found = re.findall(r"""<a\s[^>]*?href="([^"]*/files/lawsuits/[^"]*)"[^>]*>(.*?)</a>""", page(F["CASES"]), re.S | re.I)
    named = ((*re.fullmatch(r"(.*?)(?:\s+[-–]\s+([^–]*?))?", text(t)).groups(""), absolute(h)) for h, t in found if text(t))
    return [{"case": c, "document": d, "url": u} for c, d, u in dict.fromkeys(named)]


def write(name, columns, rows):
    with (OUT / name).open("w", newline="") as f:
        w = csv.DictWriter(f, columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    o, a, c, s = [list(f()) for f in (orders, opinions, clemency, cases)]
    write("orders.csv", ["number", "kind", "date", "title", "governor", "url"], o)
    write("opinions.csv", ["number", "date", "attorney_general", "asked_by", "subject", "url"], a)
    write("clemency.csv", ["year", "governor", "kind", "count", "url"], c)
    write("cases.csv", ["case", "document", "url"], s)
    assert {r["governor"] for r in o} == set(F["ORDER_LISTS"]), "a list page gave no orders"
    print("documents not held:", [(r["governor"], r["kind"], r["number"], r["title"][:20]) for r in o if not r["held"]])
    for (g, k), numbers in {(r["governor"], r["kind"]): [x["number"] for x in o if (x["governor"], x["kind"]) == (r["governor"], r["kind"])] for r in o}.items():
        print(g, k, len(numbers), "rows, numbers to", max(numbers), "missing", sorted(set(range(1, max(numbers) + 1)) - set(numbers)))
    print("orders by year", sorted(Counter((r["date"][:4], r["kind"]) for r in o).items()))
    print("signing day not read:", sum(not r["signed"] for r in o), "| differs from the list:")
    [print("  ", r["governor"], r["kind"], r["number"], "list", r["listed"], "document", r["signed"], r["title"][:40]) for r in o if r["signed"] not in ("", r["listed"])]
    print("opinions", sorted(Counter((r["listed"][:4], r["attorney_general"]) for r in a).items()), "| month only:", [r["number"] for r in a if len(r["date"]) == 7])
    [print(r["year"], r["kind"], r["count"]) for r in c]
    print("case documents", len(s), "| cases", len({r["case"] for r in s}))


def check():
    assert signed("Given under my hand, this 15th day of\n January, 2022.") == "2022-01-15" and signed("a scan") == ""
    assert signed("Given under my hand, this 20 day\nth of January, 2022.") == "2022-01-20" and first_date("December 31 , 2025") == "2025-12-31"
    assert orders_on('<p><a href="/x.pdf">EO-28- A &amp; B</a>&nbsp;~<em> May 9, 2023</em></p>' * 2) == [("EO", 28, "A & B", "2023-05-09", "/x.pdf")]
    assert list(opinions_on('<h3 data-rlta-element="heading">\nMay</h3><tr><td><a href="/a.pdf">22-1</a></td><td>X</td><td>Y</td></tr>')) == [("May", "22-1", "X", "Y", "/a.pdf")]
    assert clemency_in("  Simple Pardons\nA. will not operate\nB. will\nnot operate\n  Partial Pardons\nNONE\n") == {"Simple Pardon": 2, "Partial Pardon": 0}
    assert holder(GOVERNORS, "2022-01-14") == "Ralph Northam"


if __name__ == "__main__":
    check()
    main()
