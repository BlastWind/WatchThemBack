"""Maryland General Assembly: the open data of each session, then the page of every bill, the vote sheets those pages link to, and the members
who sponsored them. Newest session first, paced by pace.py, everything resumable: a file that is there is not asked for again.

  python3 -I governments/us-md/fetch/legislature.py [2026 2025 2024 2023]

A session is complete when data/samples/24_md_votes/raw/<year>/complete.json is there. It stops at the first refusal."""
import concurrent.futures as cf, gzip, html, json, re, sys, time
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path.append(str(Path(__file__).parent))  # -I leaves the script's folder off the path
import pace  # noqa: E402
RAW, OPEN = W / "data/samples/24_md_votes/raw", W / "data/samples/20_md_mga/raw"
SITE = "https://mgaleg.maryland.gov"
MGA = pace.Site()


def keep(job):
    """Fetch one file. A missing page is kept as an empty file, so it is not asked for again and can be counted."""
    path, url = job
    if path.exists():
        return
    body = MGA.ask(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(b"" if body is None else gzip.compress(body) if path.suffix == ".gz" else body)
    part.rename(path)


def every(jobs, what):
    todo = [j for j in jobs if not j[0].exists()]
    print(time.strftime("%H:%M"), what, len(jobs), "to fetch", len(todo), flush=True)
    with cf.ThreadPoolExecutor(pace.MOST) as pool:
        for n, f in enumerate(cf.as_completed([pool.submit(keep, j) for j in todo]), 1):
            if f.exception():
                MGA.stop.set()
                raise SystemExit(f"stopped: {f.exception()}")
            if n % 500 == 0:
                print(time.strftime("%H:%M"), what, n, "of", len(todo), MGA.speed(), flush=True)


def page(path):
    return html.unescape(gzip.decompress(path.read_bytes()).decode("utf-8", "replace")) if path.stat().st_size else ""


def held(sheet):
    """The file a vote sheet is kept in: /2025S1/votes/House/0030.pdf -> 2025s1_votes_house_0030.pdf."""
    return sheet.strip("/").lower().replace("/", "_")


def session(year):
    names = [f"legislation_{year}.json"] + (["legislation_2026s1.json"] if year == "2026" else [])
    jobs = []
    for name in names:
        special = "s1" in name
        folder = "2026s1" if special else f"{year}rs"
        if not (OPEN / name).exists():
            keep((OPEN / name, f"{SITE}/{folder}/misc/billsmasterlist/legislation.json"))
        for b in json.loads((OPEN / name).read_text(encoding="utf-8-sig")):
            n = b["BillNumber"].lower()
            jobs.append((RAW / year / "bill" / f"{n}{'_s1' if special else ''}.html.gz", f"{SITE}/mgawebsite/Legislation/Details/{n}?ys={folder.upper()}"))
    pages, sheets = [], set()
    for at in range(0, len(jobs), 400):  # a part's vote sheets before the next part's pages, so a loader can be tried early
        part = jobs[at:at + 400]
        every(part, f"{year} bill pages from {at}")
        texts = [page(p) for p, _ in part]
        found = {s for t in texts for s in re.findall(r'"(/\w+/votes(?:_comm)?/[^"]+?\.pdf)"', t)}
        every([(RAW / "sheet" / held(s), SITE + s) for s in sorted(found - sheets)], f"{year} vote sheets of those")
        pages, sheets = pages + texts, sheets | found
    sheets = sorted(sheets)
    wrong = [p.name for (p, _), t in zip(jobs, pages) if not t or "Legislation History" not in t]
    slugs = sorted({s.lower() for t in pages for s in re.findall(r'Members/Details/([^"?]+)\?ys=', t)})
    slugs = sorted({*slugs, *(s.lower() for f in ("members_h.html", "members_s.html") for s in re.findall(r'Members/Details/([^"?]+)"', (OPEN / f).read_text(encoding="utf-8")))} if year == "2026" else slugs)
    every([(RAW / year / "member" / f"{s}.html.gz", f"{SITE}/mgawebsite/Members/Details/{s}?ys={year}RS") for s in slugs], f"{year} members")
    missing = [s for s in sheets if not (RAW / "sheet" / held(s)).stat().st_size]
    (RAW / year / "complete.json").write_text(json.dumps({"finished": time.strftime("%Y-%m-%d %H:%M"), "bills": len(jobs), "pages_without_history": wrong, "sheets": len(sheets), "sheets_missing": missing, "members": len(slugs)}, indent=1))
    print("COMPLETE", year, len(jobs), "bills", len(sheets), "sheets", len(missing), "missing", len(wrong), "pages without history", flush=True)


if __name__ == "__main__":
    for y in sys.argv[1:] or ["2026", "2025", "2024", "2023"]:
        session(y)
