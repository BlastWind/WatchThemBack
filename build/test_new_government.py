"""The smallest government builds from nothing: playbook/example/, copied into a throwaway copy of the code, goes through every step and every
shared check, with each of the records a government may turn out to have. python3 -I build/test_new_government.py [folder to leave the copies in]"""
import json, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

W, ID = Path(__file__).resolve().parents[1], "us-zz-exampleton"
CASES = {"all": ("votes", "money"), "votes": ("votes",), "money": ("money",), "people": ()}  # people: it publishes who holds office and no more


# What makes the raters' input, on a government that has nothing judged yet. No rater runs here.
PREPARE = ["file_bills propose", "file_bills place", "bill_tags subjects-prep", "bill_tags directions-prep trial", "measures prep", "measures prep local", "join_people", "join_names evidence", "join_names queries",
           "join_names urls", "join_names items", "industries registered trial_2026-01-01", "industries items trial_2026-01-01", "industries urls trial_2026-01-01", "industries evidence trial_2026-01-01",
           "industries publish", "spending_categories purposes", "declared_business", "build_news items"]


def prepare(to, has):
    for step in PREPARE:
        name, *args = step.split()
        if "money" in has or name in ("file_bills", "bill_tags", "measures", "join_people"):
            got = subprocess.run([sys.executable, "-I", str(to / ("build" if name.startswith("build") else "raters") / f"{name}.py"), ID, *args], capture_output=True, text=True)
            assert not got.returncode, f"{step}:\n" + got.stderr[-1500:]


def build(to, case, has):
    skip = shutil.ignore_patterns("__pycache__")
    for d in ("build", "raters", "data/registry", "data/ledger", "app/src"):
        shutil.copytree(W / d, to / d, ignore=skip)
    for f in ("data/axes/directions/directions.json", "data/axes/directions/wording_approved.csv", "data/money/spending/categories.csv", "app/static/index.html"):
        (to / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(W / f, to / f)
    home = to / "governments" / ID
    shutil.copytree(W / "playbook/example", home, ignore=skip)
    if "money" not in has:
        (home / "normalize/load_money.py").unlink()
    if not has:
        (home / "normalize/load_elections.py").unlink()
    if "votes" not in has:  # its loader still runs, for the members
        for f in ("votes", "placements", "routine"):
            (home / f"source/{f}.csv").write_text((home / f"source/{f}.csv").read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
    if case == "votes":  # a nonpartisan council, beside a government whose rulings are in the shared ledger
        f = home / "normalize/load_votes.py"
        f.write_text(f.read_text(encoding="utf-8").replace("who, party, str(i), ", 'who, "", str(i), '), encoding="utf-8")
        assert 'who, "", ' in f.read_text(encoding="utf-8")
        f = home / "normalize/load_elections.py"
        f.write_text(f.read_text(encoding="utf-8").replace("in RAN:\n", "in RAN:\n        party = ''\n"), encoding="utf-8")
        assert "party = ''" in f.read_text(encoding="utf-8")
    if case == "people":  # a council elected by the whole city
        f = home / "normalize/load_votes.py"
        text = f.read_text(encoding="utf-8")
        assert "party, str(i), " in text
        f.write_text(text.replace("party, str(i), ", 'party, "", '), encoding="utf-8")
    entry = json.loads((home / "governments-entry.json").read_text(encoding="utf-8"))
    entry["examples"] = {k: v for k, v in entry["examples"].items() if "votes" in has or k not in ("bill", "topic")}
    (to / "app/static/governments.json").write_text(json.dumps({"governments": [entry | ({} if "money" in has else {"money": ""})]}), encoding="utf-8")
    return subprocess.run([sys.executable, "-I", str(to / "build/build_all.py"), ID], capture_output=True, text=True)


def main(to, case):
    has = CASES[case]
    got = build(to, case, has)
    assert not got.returncode, f"{case}:\n" + got.stdout[-3000:] + got.stderr[-3000:]
    read = lambda f: json.loads((to / "app/static/data" / ID / f).read_text(encoding="utf-8"))
    assert {b[0]: b[6] for b in read("v3-bills.json")} == ({"2025-ORD1": ["housing-01"], "ORD2": [], "ORD3": []} if "votes" in has else {})
    assert {m["body"] for m in read("v2.json")["members"]} == {"City Council"} and "Virginia" not in (to / "app/static/data" / ID / "v2.json").read_text()
    assert bool(read("v3-gifts.json")["gifts"]) == ("money" in has)
    prepare(to, has)
    return f"built from nothing, every shared check passed, every rater's input made: {case}"


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(2) as ex:
        to = (Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tmp)).resolve()
        for said in ex.map(lambda case: main(to / case, case), CASES):
            print(said)
