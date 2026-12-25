"""The county's election results since June 2019, when today's first Board was nominated: python3 -I governments/us-va-fairfax-county/fetch/elections.py

Each PDF on the Office of Elections' index into data/samples/31_fairfax_election_results/raw/<YYYY-MM-DD>[-2].pdf, and results.csv beside
it (date, title, address, checksum). A file already there is not asked for again. Run after board.py, not beside it: they share a site."""
import csv, hashlib, html, re, sys, urllib.parse
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # -I leaves it off
from board import SITE, W, fetch, links  # noqa: E402

HOME = W / "data/samples/31_fairfax_election_results"
FIRST = "2019-06"


def main():
    rows, seen = [["date", "title", "address", "sha256"]], {}
    for url, title in links((HOME / "raw/results_index.html").read_text(errors="replace")):
        m = re.match(r"([A-Z][a-z]+ \d{1,2}, ?\d{4})", title)
        if not m or ".pdf" not in url.lower():
            continue
        day = datetime.strptime(m[1].replace(", ", ","), "%B %d,%Y").strftime("%Y-%m-%d")
        if day < FIRST:
            continue
        seen[day] = seen.get(day, 0) + 1
        to = HOME / "raw" / (day + (f"-{seen[day]}" if seen[day] > 1 else "") + ".pdf")
        if not to.exists():
            data = fetch(url)
            assert data[:4] == b"%PDF", url
            to.write_bytes(data)
            print(to.name, len(data), flush=True)
        rows.append([to.stem, title, urllib.parse.urljoin(SITE, html.unescape(url)), hashlib.sha256(to.read_bytes()).hexdigest()])
    with open(HOME / "results.csv", "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)
    print("complete:", len(rows) - 1)


if __name__ == "__main__":
    main()
