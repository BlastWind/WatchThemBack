"""Which elected offices Virginia's campaign finance record names, as evidence for the list of offices whose holders
and candidates are Politicians of Virginia's state government (plan.md, "Politicians, Office and Election").

Reads the Department of Elections Report.csv files on disk (governments/us-va/fetch/money_fetch.py), keeps candidate committees,
and sorts each hand-typed OfficeSought spelling into an office. Writes data/offices/us-va/office_spellings.csv
(spelling, office, candidate committees) and summary.json. The user agrees the list before anyone is loaded.

Usage: python3 -I governments/us-va/normalize/offices_research.py 2024_01 2026_12
"""
import collections, csv, json, re, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
RAW = W / "data/samples/01_contributions/raw"
OUT = W / "data/offices/us-va"
STATE = ("Governor", "Lieutenant Governor", "Attorney General", "Senator", "Delegate")


def office(spelling):
    """One OfficeSought spelling as an office of Virginia's state government, or where else it belongs."""
    t = spelling.strip().lower()
    if re.search(r"united states|u\.s\.|congress|federal", t):
        return "federal: the United States government"
    if re.fullmatch(r"lieutenant governor|lt\.? governor|lg", t):
        return "Lieutenant Governor"
    if t in ("governor", "attorney general"):
        return t.title()
    if re.search(r"house of delegate|delegate|^hd\b|^(va |virginia |state )?house$|house district", t):
        return "Delegate"
    if re.search(r"senate|senator|^sd\b", t):
        return "Senator"
    # a placeholder typed into the field names no office
    return "not named" if t in ("", "0.00", "0", "n/a", "na", "none", "tbd") else "local: a county, city or town government"


assert office("Member, House Of Delegates") == office("HD") == office("House of Delegate") == "Delegate"
assert office("Member Senate of Virginia - 2001 SD Lines") == office("State Senator") == "Senator"
assert office("LG") == office("Lieutenant Governor") == "Lieutenant Governor" and office("Attorney General") == "Attorney General"
assert office("Member School Board") == office("Treasurer") == "local: a county, city or town government"
assert office("Member, U.S. House of Representatives").startswith("federal") and office("") == office("0.00") == "not named"
assert office("State House") == office("Hosue of Delegates") == "Delegate"


def main(first, last):
    latest = {}  # committee code -> (OfficeSought, IsStateWide), from its latest report on disk
    for f in sorted(RAW.glob("20[0-9][0-9]_[0-9][0-9]/Report.csv")):
        if first <= f.parent.name <= last:
            with open(f, encoding="utf-8-sig", errors="replace", newline="") as fh:
                for r in csv.DictReader(fh):
                    if r["CommitteeType"].strip().lower().startswith("candidate"):
                        latest[r["CommitteeCode"]] = (r["OfficeSought"].strip(), r["IsStateWide"].strip())
    spellings = collections.Counter(o for o, _ in latest.values())
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "office_spellings.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["spelling", "office", "candidate_committees"])
        w.writerows(sorted(([s, office(s), n] for s, n in spellings.items()), key=lambda r: (r[1], -r[2], r[0])))
    by_office = collections.Counter()
    for s, n in spellings.items():
        by_office[office(s)] += n
    flags = collections.Counter((office(o) in STATE[3:], sw) for o, sw in latest.values())
    summary = {"months": [first, last], "candidate_committees": len(latest), "spellings": len(spellings),
               "committees_by_office": dict(by_office.most_common()),
               "general_assembly_committees_flagged_statewide_false": flags[(True, "False")],
               "note": "IsGeneralAssembly is False and IsLocal True on every General Assembly committee in these files, "
                       "so the office comes from the OfficeSought text, not the flags."}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
