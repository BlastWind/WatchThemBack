"""Match funders to official registries by name: data/money/industry/registry/matches.csv (plan.md, step 7, evidence pass).

Registries (raw, git-ignored, data/samples/12_registries/SOURCES.md):
- FEC committee master files (cm24, cm26): committee name, organisation type (ORG_TP), connected organisation.
- IRS Exempt Organizations Business Master File (eo1-eo4): name, 501(c) subsection, NTEE activity code.
A match is the same name after normalising (case, punctuation, legal suffixes, "PAC"). It is evidence of who a funder
is, not yet an industry: the record id is kept so every claim links to the registry entry. Addresses are not copied.
Run with python3 -I (the registries are untrusted data).
"""
import csv, glob, re, sqlite3, sys
from collections import defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[3]
RAW = W / "data/samples/12_registries/raw"
OUT = W / "data/money/industry/registry"
DROP = {"inc", "llc", "corp", "corporation", "co", "company", "the", "pac", "political", "action", "committee",
        "ltd", "lp", "llp", "pc", "plc", "na", "of", "and", "a"}


def norm(s):
    s = re.sub(r"\([^)]*\)", " ", (s or "").lower()).replace("&", " and ")
    return " ".join(t for t in re.sub(r"[^a-z0-9]+", " ", s).split() if t not in DROP)


assert norm("Dominion Energy, Inc. PAC (DEPAC)") == norm("DOMINION ENERGY INC POLITICAL ACTION COMMITTEE") == "dominion energy"
assert norm("AT&T Inc.") == "at t"

ORG_TP = {"C": "corporation", "L": "labor organization", "M": "membership organization", "T": "trade association",
          "V": "cooperative", "W": "corporation without capital stock"}


def fec():
    idx = defaultdict(dict)  # norm name -> {cmte_id: row}
    for cyc in ("cm24", "cm26"):
        with open(RAW / cyc / "cm.txt", encoding="latin-1") as f:
            for line in f:
                c = line.rstrip("\n").split("|")
                if len(c) < 15:
                    continue
                row = {"record_id": c[0], "registry_name": c[1], "type": ORG_TP.get(c[12], ""), "connected": c[13], "code": c[9], "state": c[6]}
                for k in {norm(c[1]), norm(c[13])} - {""}:
                    idx[k][c[0]] = row
    return idx


def irs(want):
    idx = defaultdict(dict)
    for n in range(1, 5):
        with open(RAW / f"eo{n}.csv", encoding="latin-1", newline="") as f:
            for r in csv.DictReader(f):
                k = norm(r["NAME"])
                if k in want:
                    idx[k][r["EIN"]] = {"record_id": r["EIN"], "registry_name": r["NAME"], "type": f"501(c)({int(r['SUBSECTION'] or 0)})",
                                        "connected": "", "code": r["NTEE_CD"], "state": r["STATE"]}
    return idx


def donor_states(ids):
    """The states each funder gave as its own address in the Virginia filings (state code only; nothing else is kept)."""
    con = sqlite3.connect(W / "app/trackva.db")
    want = defaultdict(set)
    for fid, rep, raw in con.execute(f"SELECT funder_id, report_id, raw_donor_name FROM contribution WHERE funder_id IN ({','.join('?' * len(ids))})", list(ids)):
        want[(rep, raw.strip().lower())].add(fid)
    out = defaultdict(set)
    csv.field_size_limit(10**9)
    for f in glob.glob(str(W / "data/samples/01_contributions/raw/*/ScheduleA.csv")):
        with open(f, encoding="utf-8", errors="replace", newline="") as fh:
            for r in csv.DictReader(fh):
                for fid in want.get((r["ReportId"], (r["LastOrCompanyName"] or "").strip().lower()), ()):
                    if r["StateCode"]:
                        out[fid].add(r["StateCode"].strip().upper())
    return out


def main():
    with open(W / "data/money/industry/tag1/items.csv", newline="", encoding="utf-8") as f:
        match(list(csv.DictReader(f)))


def match(funders):
    """funders: rows with funder_id and name. Writes matches.csv and returns its rows."""
    want = {norm(r["name"]) for r in funders}
    F, I = fec(), irs(want)
    S = donor_states({r["funder_id"] for r in funders})
    out = []
    for r in funders:
        k = norm(r["name"])
        for reg, hits in (("FEC", F.get(k, {})), ("IRS", I.get(k, {}))):
            vals = list(hits.values())
            if reg == "IRS" and len(vals) > 1 and any(v["state"] == "VA" for v in vals):
                vals = [v for v in vals if v["state"] == "VA"]  # several chapters: prefer the Virginia one
            for v in vals[:5]:
                st = sorted(S.get(r["funder_id"], ()))
                # confirmed: the only record by that name, and its state is one the funder itself reported in Virginia
                out.append({"funder_id": r["funder_id"], "name": r["name"], "registry": reg, "candidates": len(vals),
                            **{c: v[c] for c in ("record_id", "registry_name", "type", "connected", "code", "state")},
                            "donor_states": " ".join(st), "confirmed": "yes" if len(vals) == 1 and v["state"] in st else "no"})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "matches.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader(), w.writerows(out)
    got = {(m["funder_id"], m["registry"]) for m in out}
    for reg in ("FEC", "IRS"):
        print(reg, "funders matched:", sum(1 for r in funders if (r["funder_id"], reg) in got))
    print("either:", len({m["funder_id"] for m in out}), "of", len(funders), "; confirmed by state:", len({m["funder_id"] for m in out if m["confirmed"] == "yes"}),
          "; funders with a reported state:", len(S))
    return out


if __name__ == "__main__":
    sys.exit(main())
