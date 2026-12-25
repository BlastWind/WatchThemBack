"""The state's campaign finance files that hold Fairfax County's filings: python3 -I governments/us-va-fairfax-county/fetch/money.py

One folder a month, January 2020 to December 2026, into data/samples/01_contributions/raw/, which this county shares with its state.
A file already there is not asked for again. The host's robots.txt disallows programs; plan.md allows files an agency publishes for public
download, once per update, under our own client name; one file at a time, at the rate web.py keeps.
"""
import csv, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # -I leaves it off
import web  # noqa: E402

W = Path(__file__).resolve().parents[3]
RAW = W / "data/samples/01_contributions/raw"
LOG = W / "data/money/us-va-fairfax-county/fetch_log.csv"
SITE = "https://apps.elections.virginia.gov/SBE_CSV/CF/"
FILES = ("Report.csv", "ScheduleA.csv", "ScheduleD.csv", "ScheduleG.csv")


def save(url, to):
    """Bytes written, or 0 when the state has no such file. Written aside first, so a cut-off download is never taken for a whole one."""
    data = web.get(url)
    if data:
        to.parent.mkdir(parents=True, exist_ok=True)
        part = to.with_suffix(".part")
        part.write_bytes(data)
        part.rename(to)
    return len(data)


if __name__ == "__main__":
    for month in (f"{y}_{m:02}" for y in range(2020, 2027) for m in range(1, 13)):
        for name in FILES:
            to, url = RAW / month / name, f"{SITE}{month}/{name}"
            if to.exists():
                continue
            size = save(url, to)
            with open(LOG, "a", newline="") as f:
                csv.writer(f, lineterminator="\n").writerow([month, name, url, 200 if size else 404, size, date.today()])
            print(month, name, size, flush=True)
    print("complete:", web.speed())
