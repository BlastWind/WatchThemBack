"""Which government a shared script works on, and where its things are. The only place that decides it.

Every shared script takes the government's id: python3 -I build/build_v3.py us-va. With one government in the repository the
id may be left out; with several, a script without one stops and says so, rather than build the wrong one.

A government's own folder holds what only it needs (AGENTS.md, "What goes where"):
  build.json          what the shared build has to be told: the prefix of its ids, its rulings files, and where its data is kept
  names.json          what the pages call things here: its chambers, offices, sources
  offices.json, terms.csv, transparency.json, record.md
  fetch/, normalize/  its sources read into the standard tables (build/tables.py)"""
import csv, html, json, re, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
HELD = sorted(p.parent.name for p in (W / "governments").glob("*/build.json"))


def choose(args, held):
    """The id among a script's arguments, else the only government there is."""
    named = [a for a in args if a in held]
    unknown = [a for a in args if re.fullmatch(r"us(-[a-z0-9]+)*", a) and a not in held]
    if unknown or len(named) > 1 or not named and len(held) != 1:
        raise SystemExit(f"say which government, one of: {', '.join(held)}" + (f" (not {unknown[0]})" if unknown else ""))
    return named[0] if named else held[0]


assert choose(["build", "us-va"], ["us", "us-va"]) == "us-va" and choose(["x"], ["us-va"]) == "us-va"

ID = choose(sys.argv[1:], HELD)
sys.argv = [a for a in sys.argv if a != ID]  # what is left is the script's own arguments
HOME = W / "governments" / ID
CONFIG = json.loads((HOME / "build.json").read_text(encoding="utf-8"))
NAMES = json.loads((HOME / "names.json").read_text(encoding="utf-8"))
PREFIX = CONFIG["prefix"]  # the first part of this government's ids: '<prefix>-member-...', '<prefix>-cf-<committee code>'
DB = W / "app" / f"{ID}.db"
PAGE = W / "app/static/data" / ID
BODIES = [b["name"] for b in NAMES["bodies"]]  # its voting bodies, in the order the pages show them
LETTER = {b["letter"]: b["name"] for b in NAMES["bodies"]}  # the letter its bills' history lines begin with -> the body


def body_of(office):
    """The voting body an office sits in; 'statewide' for an office the whole place elects (a governor, a mayor)."""
    return next((b["name"] for b in NAMES["bodies"] if b["member"] == office), "statewide")


def data(kind, of=ID):
    """The folder of one kind of data for this government, or another: data/<kind>/<id>, unless its build.json names another."""
    config = CONFIG if of == ID else json.loads((W / "governments" / of / "build.json").read_text(encoding="utf-8"))
    return W / config.get("folders", {}).get(kind, f"data/{kind}/{of}")


def rulings(kind):
    """The rulings files of one kind, as build.json lists them, first in force first. None listed: none made yet."""
    return [W / p for p in CONFIG["rulings"].get(kind, [])]


def shared_rulings(kind):
    """The rulings files of one kind that every government lists, once each: for what belongs to an issue, which all governments share."""
    return list(dict.fromkeys(W / p for g in HELD for p in json.loads((W / "governments" / g / "build.json").read_text(encoding="utf-8"))["rulings"].get(kind, [])))


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_held(path):
    """The rows of a file our own judging makes (industries, spending, news); none, and it says so, where that has not been run for this government."""
    if path.exists():
        return read_csv(path)
    print(f"not made yet, so nothing is shown from it: {path.relative_to(W)}")
    return []


def read_all(paths):
    return [r for p in paths for r in read_csv(p)]


def run_step(steps):
    """Run the step named on the command line; a file an earlier step makes is asked for in words."""
    if len(sys.argv) < 2 or sys.argv[1] not in steps:
        sys.exit("name a step: " + ", ".join(steps))
    try:
        steps[sys.argv[1]]()
    except FileNotFoundError as e:
        sys.exit(f"nothing to do yet: {e.filename} is not there. An earlier step, or the raters, make it (the script's first lines).")


def clean(text):
    """Markup as plain text: tags dropped, entities decoded, runs of space collapsed."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())


def mdy(d):
    """'2/18/2026' or '2026-02-18' -> (2026, 2, 18); blank or odd -> (0, 0, 0), which sorts first."""
    if m := re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", d.strip()):
        return int(m[3]), int(m[1]), int(m[2])
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", d.strip())
    return (int(m[1]), int(m[2]), int(m[3])) if m else (0, 0, 0)


def iso(d):
    """'2/18/2026' -> '2026-02-18'; blank or odd -> ''."""
    y, m, day = mdy(d)
    return f"{y:04d}-{m:02d}-{day:02d}" if y else ""


assert iso("2/3/2026") == iso("2026-02-03") == "2026-02-03" and iso("") == "" and clean("<b>Minimum&nbsp;wage.</b>  Raises it.") == "Minimum wage. Raises it."
