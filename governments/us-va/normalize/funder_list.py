"""Every PAC and business or organisation that gave, with its evidence leads: data/money/industry/funders.csv.

The list the industry and description runs work from (plan.md, step 7). Candidate and party committees are left
out: their kind is known and their industry is party-candidate. Leads, for a rater to check and never to trust:
- registry: FEC committee and IRS exempt-organisation records with the same name (registry_match.py), with the
  address of each record's own page;
- va_committee and va_donors: when the funder files its own Virginia reports, its committee code and the five largest
  givers to it in those reports (name, employer or business, dollars). Public filings; no address is copied.
Run with python3 -I after build_money.py (it reads app/trackva.db and the raw files, which are untrusted data).
"""
import csv, glob, sqlite3, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent)]  # -I leaves the script's folder off the path
import registry_match as RM  # noqa: E402

W = Path(__file__).resolve().parents[3]
RAW = W / "data/samples/01_contributions/raw"
OUT = W / "data/money/industry/funders.csv"


def page_of(reg, rid):
    return f"https://www.fec.gov/data/committee/{rid}/" if reg == "FEC" else \
        f"https://projects.propublica.org/nonprofits/organizations/{rid}"


def va_donors(names):
    """norm name -> (committee code, top five givers) for funders that file their own Virginia reports."""
    csv.field_size_limit(10**9)
    code_of, reports = {}, defaultdict(set)
    for f in glob.glob(str(RAW / "*/Report.csv")):
        with open(f, encoding="utf-8", errors="replace", newline="") as fh:
            for r in csv.DictReader(fh):
                k = RM.norm(r["CommitteeName"])
                if k in names:
                    code_of.setdefault(k, r["CommitteeCode"])
                    reports[k].add(r["ReportId"])
    rep_to = {rid: k for k, ids in reports.items() for rid in ids}
    tot = defaultdict(Counter)
    for f in glob.glob(str(RAW / "*/ScheduleA.csv")):
        with open(f, encoding="utf-8", errors="replace", newline="") as fh:
            for r in csv.DictReader(fh):
                k = rep_to.get(r["ReportId"])
                if k:
                    who = " ".join(x for x in (r["FirstName"], r["LastOrCompanyName"]) if x).strip()
                    work = (r["NameOfEmployer"] or r["OccupationOrTypeOfBusiness"] or "").strip()
                    try:
                        tot[k][f"{who} ({work})" if work else who] += float(r["Amount"])
                    except ValueError:
                        pass
    return {k: (code_of[k], "; ".join(f"{w}: ${v:,.0f}" for w, v in tot[k].most_common(5))) for k in code_of}


def main():
    con = sqlite3.connect(W / "app/trackva.db")
    rows = con.execute("""SELECT f.id, f.kind, f.detail, SUM(c.amount), COUNT(*) FROM funder f JOIN contribution c ON c.funder_id = f.id
        WHERE f.kind = 'business or organisation' OR (f.kind = 'political committee' AND f.detail = 'PAC') GROUP BY f.id""").fetchall()
    name = dict(con.execute("SELECT id, name FROM names WHERE kind = 'funder' AND (valid_to IS NULL OR valid_to = '')"))
    with open(W / "data/money/industry/tag1/items.csv", newline="", encoding="utf-8") as f:
        tier1 = {r["funder_id"]: r["name"] for r in csv.DictReader(f)}
    leads = defaultdict(list)
    base = [{"funder_id": fid, "name": tier1.get(fid) or name.get(fid) or ""} for fid, *_ in rows]
    for m in RM.match(base):
            leads[m["funder_id"]].append(f"{m['registry']} {m['registry_name']} ({m['type'] or 'type not given'}"
                                         f"{', NTEE ' + m['code'] if m['registry'] == 'IRS' and m['code'] else ''}, {m['state']}) {page_of(m['registry'], m['record_id'])}")
    out = []
    for fid, kind, detail, dollars, gifts in sorted(rows, key=lambda r: (-r[3], r[0])):
        n = tier1.get(fid) or name.get(fid) or ""
        out.append({"funder_id": fid, "name": n, "flag": "PAC" if detail == "PAC" else "", "dollars": round(dollars, 2),
                    "gifts": gifts, "tier": 1 if fid in tier1 else 2, "registry": " | ".join(leads[fid][:3])})
    vd = va_donors({RM.norm(r["name"]) for r in out})
    for r in out:
        code, top = vd.get(RM.norm(r["name"]), ("", ""))
        r["va_committee"], r["va_donors"] = code, top
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader(), w.writerows(out)
    assert all(r["name"] for r in out), "a funder with no current name"
    assert sum(r["tier"] == 1 for r in out) == len(tier1), "tier 1 not all found"
    print(len(out), "funders;", sum(r["tier"] == 2 for r in out), "tier 2;", sum(bool(r["va_committee"]) for r in out),
          "file their own Virginia reports;", sum(bool(r["registry"]) for r in out), "with a registry lead")


if __name__ == "__main__":
    main()
