"""What each member asked for in the budget: the "Member Request" amendments, 2012 to 2026, as one table.

Usage: python3 -I governments/us-va/normalize/budget_requests.py          (needs the pdftotext program, from poppler)
Reads what governments/us-va/fetch/budget_fetch.py saved. The site's list gives patron, item, number, title and totals; the PDF of the
same requests gives the split by fund and the explanation, read from the request's own page where the PDF does not have it. Requests with
no page yet are written to data/samples/15_budget_requests/single_pages.txt: run the fetcher again, then this.
Writes data/budget/us-va/requests.csv and counts.csv. Method and weak points: data/budget/us-va/METHOD.md.
"""
import collections, csv, html, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lis

W = Path(__file__).resolve().parents[3]
IN, OUT = W / "data/samples/15_budget_requests", W / "data/budget/us-va"
FIELDS = ("session budget_bill chamber item request_number patron_name member_id title explanation year_1 year_2 "
          "dollars_year_1 dollars_year_2 gf_1 ngf_1 gf_2 ngf_2 url").split()
LONGEST = 600
MONEY = r"\(?-?\$-?[\d,]+\)?"
ROW = re.compile(r'class="td-name"[^>]*>(?:<input[^>]*>)?([^<]*)|<td class=\'checkcol\'>.*?href="([^"]*)">[^<]*</a>.*?td-description">(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>', re.S)


def dollars(s):
    """'($1,200)' -> -1200; '' stays ''."""
    n = re.sub(r"\D", "", s)
    return (-int(n) if "(" in s or "-" in s else int(n)) if n else ""


def plain(s):
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", s)).split())


def untagged(title):
    return re.sub(r"\s*\(language only\)$", "", title, flags=re.I)


def letters(name):
    return re.sub(r"[^a-z]", "", name.lower())


def short(s):
    s = re.sub(r"\S+@\S+\.\w+|\(?\b\d{3}\)?[-. ]\d{3}[-.]\d{4}\b", "[removed]", s)
    return s if len(s) <= LONGEST else s[:LONGEST - 1].rsplit(" ", 1)[0] + "…"


def unwrap(s):
    """Without the brackets the site puts round a whole explanation; it sometimes forgets the last one."""
    s = s[1:] if s.startswith("(") else s
    return s[:-1] if s.endswith(")") and s.count(")") > s.count("(") else s


def block(text):
    """(patron, {gf_1, ngf_1, gf_2, ngf_2}, explanation) of one request's text. Money is read only above its 'Language' and 'Explanation'."""
    patron = re.match(r"\s*Chief Patron:\s*(.*?)(?:\s{2,}Item .*)?\s*$", text, re.M)
    top = re.split(r"^\s*(?:Language|Explanation):?\s*$", text, maxsplit=1, flags=re.M)[0]
    rows = re.findall(rf"({MONEY})\s+({MONEY})\s+(N?GF)\b", top)
    why = re.split(r"^\s*Explanation:?\s*$", text, maxsplit=1, flags=re.M)
    said = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "-", why[1]) if len(why) > 1 else ""
    said = " ".join(said.split())
    split = {f"{fund.lower()}_{y}": sum(dollars(r[y - 1]) for r in rows if r[2] == fund) for y in (1, 2) for fund in ("GF", "NGF")} if rows else {}
    return patron[1] if patron else "", split, short(unwrap(said))


def pdf_blocks(path):
    """{request number: [(item, block)]} of one PDF, page headers and footers dropped."""
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace").replace("\f", "\n")
    text = re.sub(r"^\s*(?:\d+\s+Patron Order|Patron Order\s+\d+|.*Amend(?:ments to)? .*Bi?l?l?\.? ?\d+, as Introduced)\s*$", "", text, flags=re.M | re.I)
    out = collections.defaultdict(list)
    for part in re.split(r"^(?=\s*Chief Patron:)", text, flags=re.M)[1:]:
        if m := re.search(r"Item\s+(\S+)\s+#(\w+)\s*$", part.split("\n", 2)[0] + "\n", re.M):
            out[m[2]].append((m[1], block(part)))
    return out


def single(path):
    """(title, block) of one request's own page."""
    body = re.search(r"<span id='content' ?>(.*?)<!--googleoff", path.read_text("utf-8", "replace"), re.S)[1]
    title = untagged(plain(re.search(r"amendment-title'>(.*?)</span>", body, re.S)[1]))
    body = re.sub(r"<span class='visible-xs'>.*?</span>", "", " ".join(body.split()))
    return title, block(html.unescape(re.sub(r"<[^>]*>", " ", re.sub(r"</tr>|<br ?/?>|</?p[^>]*>", "\n", body))))


def totals(split):
    return tuple(split[f"gf_{y}"] + split[f"ngf_{y}"] for y in (1, 2)) if split else ("", "")


def same_money(a, b):
    return [x or 0 for x in a] == [x or 0 for x in b]


def fits(row, text, alone):
    """Whether a text is this request's: same patron, and same money unless its number is on the list once (`alone`)."""
    return letters(text[0]) == letters(row["patron_name"]) and (alone or same_money(totals(text[1]), (row["dollars_year_1"], row["dollars_year_2"])))


def pick(row, found, alone):
    """The PDF's text of one listed request, or None. In 2012 to 2014 the list shortens item 'C-18.10' to 'C-18' and gives several requests
    one number, so there the money has to agree."""
    near = [(i, b) for i, b in found.get(row["request_number"], []) if i == row["item"] or i.startswith(row["item"] + ".")]
    right = [b for i, b in near if fits(row, b, alone and i == row["item"])]
    return right[0] if len(right) == 1 else None


def listed(path):
    """The requests of one bill's list page, without their text."""
    s = path.read_text("utf-8", "replace")
    years = re.findall(r"FY(\d{4})", s)[:2]
    who, out = "", []
    for name, href, title, one, two in ROW.findall(s):
        if not href:
            who = plain(name)
            continue
        _, year, _, bill, _, _, item, number = href.strip("/").split("/")
        out.append(dict(zip(FIELDS, [""] * len(FIELDS))) | {
            "session": year, "budget_bill": bill, "chamber": "House" if bill[0] == "H" else "Senate", "item": item, "request_number": number, "patron_name": who,
            "title": untagged(plain(title)), "year_1": years[0], "year_2": years[1],
            "dollars_year_1": dollars(one), "dollars_year_2": dollars(two), "url": "https://budget.lis.virginia.gov" + href})
    return out


def codes(folder):
    """{(chamber, printed name): [member id]} from the site's own list of members for that session; 2015 and before have none."""
    path, out = folder / "members.html", collections.defaultdict(list)
    for c, n, name in re.findall(r'/mbramendment/\d+/\d/([HS])(\d+)">(?:<input[^>]*>)?([^<]*)', path.read_text("utf-8", "replace")) if path.exists() else []:
        out["House" if c == "H" else "Senate", letters(name)].append(f"{c}{int(n):04d}")
    return out


def by_name(printed, roster):
    """The ids whose surname, and first initial where one is printed ('Campbell, E.H.', 'Scott P'), fit. `roster`: [(id, name)]."""
    m = re.fullmatch(r"(.+?),?\s+([A-Z])\.?(?:[A-Z]\.?)?", printed)
    surname, initial = (m[1], m[2]) if m else (printed, "")
    return {i for i, name in roster if re.sub(r",.*", "", name).lower().endswith(" " + surname.lower()) and name.startswith(initial)}


def member(row, coded, known, roster):
    """The member's LIS id. First the site's own code for the printed name, when our list has that id under that surname; the site leaves
    a few members out, and for those the name, if it fits one member on that session's roster (2023 on). Otherwise blank."""
    ids = coded.get((row["chamber"], letters(row["patron_name"])), [])
    first = letters(re.split(r"[ ,]", row["patron_name"])[0])
    if ids:
        return ids[0] if len(ids) == 1 and ids[0] in known and any(first in letters(n) for n in (known[ids[0]][0], *known[ids[0]][1])) else ""
    fits = by_name(row["patron_name"], [(i, n) for i, n in roster if i[0] == row["chamber"][0]])
    return fits.pop() if len(fits) == 1 else ""


def main():
    known, rows, counts, wanted = lis.members(), [], [], []
    for path in sorted((IN / "raw").glob("20*/[HS]B*.html"), reverse=True):
        every = list({tuple(r.values()): r for r in listed(path)}.values())
        here = [r for r in every if not re.match(r"Governor |\(Not Categorized", r["patron_name"])]
        found, coded = pdf_blocks(path.with_suffix(".pdf")), codes(path.parent)
        code = path.parent.name.replace("-", "")
        roster = [(m["MBR_MBRNO"].strip(), lis.person(m["MBR_NAME"])) for m in lis.rows(code, "Members.csv")] if code in lis.SESSIONS else []
        n = collections.Counter()
        times = collections.Counter(r["url"] for r in every)
        for r in here:
            alone = times[r["url"]] == 1
            text = pick(r, found, alone)
            if not text:
                own = path.parent / "single" / f"{r['budget_bill']}_{r['item']}_{r['request_number']}.html"
                title, page = single(own) if own.exists() else ("", None)
                text = page if page and letters(title) == letters(r["title"]) and fits(r, page, alone) else None
                n["own page" if text else "no text"] += 1
                wanted += [] if own.exists() else [r["url"].removeprefix("https://budget.lis.virginia.gov")]
            if text:
                agree = same_money(totals(text[1]), (r["dollars_year_1"], r["dollars_year_2"]))
                n["money differs"] += not agree
                r |= {"explanation": text[2]} | (text[1] if agree and r["dollars_year_1"] != "" else {})
            r["member_id"] = member(r, coded, known, roster)
            n["matched"] += bool(r["member_id"])
            n["no explanation"] += not r["explanation"]
        in_pdf = sum(not b[0].startswith("Governor") for bs in found.values() for _, b in bs)
        counts.append({"session": path.parent.name, "budget_bill": path.stem, "requests": len(here), "in_pdf": in_pdf, "governor_or_unnamed": len(every) - len(here), "patrons": len({r["patron_name"] for r in here}),
                       "patrons_matched": len({r["patron_name"] for r in here if r["member_id"]}), "requests_matched": n["matched"], "text_from_own_page": n["own page"],
                       "text_not_found": n["no text"], "no_explanation": n["no explanation"], "fund_split_differs": n["money differs"]})
        rows += here
    OUT.mkdir(parents=True, exist_ok=True)
    for name, table in (("requests.csv", rows), ("counts.csv", counts)):
        with (OUT / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, table[0].keys())
            w.writeheader()
            w.writerows(table)
    (IN / "single_pages.txt").write_text("".join(u + "\n" for u in sorted(set(wanted))))
    for c in counts:
        print(*c.values(), sep="\t")
    print(len(rows), "requests;", len(set(wanted)), "single pages still to fetch")


SAMPLE = """Chief Patron: Cole J.                    Item 6 #1h

Legislative Department                 FY26-27     FY27-28
   Division of Legislative Services   ($250,000)        $0   GF
                                         $5,000    $6,000    NGF
                                           1.00      1.00    FTE
Language:
strike "$10" and insert "$20 $30 GF".
Explanation:
(This is for a non-
profit; call 804-555-1234.)
"""
assert dollars("($1,200)") == -1200 and dollars("$0") == 0 and dollars("") == ""
assert block(SAMPLE) == ("Cole J.", {"gf_1": -250000, "ngf_1": 5000, "gf_2": 0, "ngf_2": 6000}, "This is for a non-profit; call [removed].")
assert unwrap("(Funds a pilot (HB 3).)") == "Funds a pilot (HB 3)." and unwrap("(Funds a pilot (HB 3)") == "Funds a pilot (HB 3)"
assert totals(block(SAMPLE)[1]) == (-245000, 6000)
_K = {"H0314": ("Joshua G. Cole", {}), "H0001": ("Ann Other", {})}
assert member({"chamber": "House", "patron_name": "Cole J."}, {("House", "colej"): ["H0314"]}, _K, []) == "H0314"
assert member({"chamber": "House", "patron_name": "Cole J."}, {("House", "colej"): ["H0001"]}, _K, []) == ""
_R = [("H0350", "Ellen H. Campbell"), ("H0255", "Jeffrey L. Campbell"), ("H0331", "Angelia Williams Graves")]
assert by_name("Campbell, E.H.", _R) == {"H0350"} and len(by_name("Campbell", _R)) == 2 and by_name("Williams Graves", _R) == {"H0331"}

if __name__ == "__main__":
    main()
