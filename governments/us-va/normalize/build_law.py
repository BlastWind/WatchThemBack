"""Law, a hidden noun: the sections of the Code of Virginia and the bills that changed them (plan.md, step 9).

Sources (raw, git-ignored; data/samples/13_code_of_virginia/SOURCES.md): the Code of Virginia, one CSV per title, from
law.lis.virginia.gov; the LIS bill files of each session (Bills.csv names the Acts chapter a bill became).
- law: one row per Code section, with a permanent id (va-law-<section>), its heading, title and chapter. No text of
  the Code is kept, only numbers and headings.
- law_change: from each section's own history line ("2024, cc. 12, 340."), one row per section, year and Acts chapter
  of a regular session, and the bill that became that chapter, when the session's bill file is on disk.
- bill_law: a bill that became law linked to each section it changed: from LIS's own section file for 2023 and 2024, and
  from the Code's history lines for every year. Nothing for 2026 until the Code is updated with the 2026 Acts (checked
  2026-12-21: no section cites a 2026 chapter yet, and LIS publishes no section file after 2024).
The 2024 section file is also the check: test_law below compares it with the 2024 links found in the Code.
Run with python3 -I after build_db.py.
"""
import csv, glob, re, sqlite3, sys  # noqa: E401
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lis  # noqa: E402

W = Path(__file__).resolve().parents[3]
CODE = W / "data/samples/13_code_of_virginia/raw"
DB = W / "app/trackva.db"
REGULAR = {s[:4]: s for s in lis.SESSIONS if s[4] == "1"}  # year -> its regular session, whose chapters the Code cites as "2024, c. 12"
SRC = "https://law.lis.virginia.gov/law-library/"
SCHEMA = """
CREATE TABLE law (id TEXT PRIMARY KEY, jurisdiction TEXT, section TEXT, heading TEXT, title_num TEXT, title_name TEXT,
                  chapter_num TEXT, chapter_name TEXT, url TEXT, source TEXT);
CREATE TABLE law_change (law_id TEXT, year TEXT, acts_chapter INTEGER, bill_number TEXT, bill_id TEXT, source TEXT);
CREATE TABLE bill_law (bill_id TEXT, law_id TEXT, basis TEXT);
"""
# a regular-session citation: "2024, c. 12" or "2024, cc. 12, 340" (special sessions put "Sp. Sess." between)
CITE = re.compile(r"\b(19\d\d|20\d\d), cc?\. ((?:\d+(?:, )?)+)")


def history(body):
    paras = re.findall(r"<p>(.*?)</p>", body or "", re.S)
    return re.sub(r"<[^>]+>", "", paras[-1]) if paras else ""


def changes(hist):
    return [(y, int(c)) for y, cs in CITE.findall(hist) for c in re.findall(r"\d+", cs)]


assert changes("Code 1950, § 1; 2020, c. 5; 2024, cc. 12, 340; 2025, Sp. Sess. I, c. 2.") == [("2020", 5), ("2024", 12), ("2024", 340)]


def chapters(year):
    """Acts chapter number -> bill number, from that session's Bills.csv."""
    return {int(v.strip()[4:]): lis.number(r["Bill_id"]) for r in lis.rows(REGULAR[year], "Bills.csv") for k, v in r.items()
            if k and k.startswith("Full_text_doc") and v and v.strip().startswith("CHAP")}


def listed(session):
    """{(bill number, section)} in LIS's own section file for a session."""
    return {(lis.number(r["Bill_Number"]), s.replace("§", "").strip()) for r in lis.rows(session, "Section.csv") for s in r["CodeSection"].split(",") if s.strip()}


def test_law(links):
    """Compare the 2024 bill-to-section links found from the Code with LIS's own 2024 section file."""
    ours = {(b, s) for b, s in links}
    bills = {b for b, _ in ours}
    lis_same_bills = {(b, s) for b, s in listed("20241") if b in bills}
    both = ours & lis_same_bills
    return {"2024 links found from the Code": len(ours), "of them also in LIS's 2024 file": len(both),
            "LIS links for those bills": len(lis_same_bills), "found / LIS": round(len(both) / max(1, len(lis_same_bills)), 3)}


def main():
    csv.field_size_limit(10**9)
    con = sqlite3.connect(DB)
    con.executescript("DROP TABLE IF EXISTS law; DROP TABLE IF EXISTS law_change; DROP TABLE IF EXISTS bill_law;"
                      "DELETE FROM names WHERE kind = 'law';" + SCHEMA)
    chap = {y: chapters(y) for y in REGULAR}
    enacted = {r[0] for r in con.execute("SELECT bill_id FROM outcome WHERE outcome = 'became law'")}
    laws, ch, links24 = [], [], []
    for f in sorted(glob.glob(str(CODE / "CoVTitle_*.csv"))):
        with open(f, encoding="utf-8-sig", errors="replace", newline="") as fh:
            for r in csv.DictReader(fh):
                sec = r["Section"].strip()
                if not sec:
                    continue
                lid = f"va-law-{sec}"
                laws.append((lid, "va", sec, r["Title"].strip(), r["TitleNum"], r["TitleName"], r["ChapterNum"], r["ChapterName"],
                             f"https://law.lis.virginia.gov/vacode/{sec}/", SRC))
                for y, c in changes(history(r["Body"])):
                    bn = chap.get(y, {}).get(c, "")
                    bid = lis.bill_id(REGULAR[y], bn) if bn else ""
                    ch.append((lid, y, c, bn, bid, SRC))
                    if y == "2024" and bn:
                        links24.append((bn, sec))
    laws = list({l[0]: l for l in laws}.values())  # a section listed twice keeps one row
    con.executemany("INSERT INTO law VALUES (?,?,?,?,?,?,?,?,?,?)", laws)
    con.executemany("INSERT INTO law_change VALUES (?,?,?,?,?,?)", ch)
    known, gone = {l[2] for l in laws}, set()
    links = {(c[4], c[0]): "the section's history cites the bill's Acts chapter" for c in ch if c[4]}
    for s in ("20231", "20241"):
        for n, sec in listed(s):
            if (bid := lis.bill_id(s, n)) in enacted:
                if sec in known:
                    links.setdefault((bid, f"va-law-{sec}"), "LIS's list of the sections each bill amends")
                else:
                    gone.add((bid, sec))
    con.executemany("INSERT INTO bill_law VALUES (?,?,?)", sorted((b, l, why) for (b, l), why in links.items()))
    con.executemany("INSERT INTO names VALUES (?,?,?,?,?,?,?)", [(l[0], "law", l[3], "", "", "va", SRC) for l in laws])
    con.commit()
    by_year = defaultdict(lambda: [0, 0])
    for c in ch:
        by_year[c[1]][0] += 1
        by_year[c[1]][1] += bool(c[3])
    print(len(laws), "sections;", len(ch), "changes cited;", "by year (cited, matched to a bill):",
          {y: tuple(v) for y, v in sorted(by_year.items()) if y >= "2020"})
    print("bill_law by session:", dict(con.execute("SELECT b.session, COUNT(*) || ' links, ' || COUNT(DISTINCT b.id) || ' bills' FROM bill_law l JOIN bill b ON b.id = l.bill_id GROUP BY 1")),
          "; sections LIS lists that the Code no longer has, left out:", len(gone))
    assert not con.execute("SELECT COUNT(*) FROM bill_law WHERE bill_id NOT IN (SELECT id FROM bill)").fetchone()[0]
    print("check against LIS 2024:", test_law(links24))


if __name__ == "__main__":
    sys.exit(main())
