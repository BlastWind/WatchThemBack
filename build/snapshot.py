"""A dated snapshot of one government's standard tables: the facts of the public record, with the holes still open
(stage 2 in plan.md, "Reorganisation, 2026-12-20"). Rulings are left out (topics, bill placements, directions,
funder merges, shown names): they live in data/ledger/ and the registries, so a snapshot can be rebuilt under later
rulings. No original source file is included, and no street address, ZIP, phone or email.

  make    <government> <date>   app/trackva.db -> app/snapshots/<government>-<date>/ (tables as .csv.gz, manifest.json)
  publish <government> <date>   upload it as the GitHub release snapshot-<government>-<date> (never overwritten) and
                                add it to catalog.json. Publishing is the user's step.

Run: python3 -I build/snapshot.py make us-va 2026-12-20
"""
import csv, gzip, hashlib, io, json, re, sqlite3, subprocess, sys, tarfile
from pathlib import Path

W = Path(__file__).resolve().parents[1]
DB = W / "app/trackva.db"
OUT = W / "app/snapshots"
# Table -> the query that exports it. The record only: no table here is made from a ruling.
TABLES = {
    "member": "SELECT id, jurisdiction, body, lis_id, name_raw, party, district, party_source_raw, seat_source FROM member",
    "bill": "SELECT * FROM bill",
    "outcome": "SELECT * FROM outcome",
    "roll_call": "SELECT * FROM roll_call",
    "vote": "SELECT * FROM member_vote",
    "committee": "SELECT * FROM committee",
    "committee_seat": "SELECT * FROM committee_seat",
    "bill_committee": "SELECT * FROM bill_committee",
    "campaign_committee": "SELECT * FROM campaign_committee",
    # donor_id is the id before any ruling; funder_id (after the merges) is left out
    "contribution": "SELECT donor_id, committee_id, member_id, politician_id, jurisdiction, body, date, amount, report_id, raw_donor_name, source FROM contribution",
    "committee_politician": "SELECT * FROM committee_politician",
    "payment": "SELECT * FROM payment",
    "names": "SELECT * FROM names WHERE kind IN ('legislator', 'bill', 'committee', 'law')",
    "office": "SELECT * FROM office",
    "election": "SELECT * FROM election",
    "politician": "SELECT * FROM politician",
    "candidacy": "SELECT * FROM candidacy",
    "result": "SELECT * FROM result",
    "industry": "SELECT * FROM industry",
    "funder_industry": "SELECT * FROM funder_industry",
    "law": "SELECT * FROM law",
    "law_change": "SELECT * FROM law_change",
    "bill_law": "SELECT * FROM bill_law",
    "news_article": "SELECT * FROM news_article",
    "news_mention": "SELECT * FROM news_mention",
}
PRIVATE = re.compile(r"zip|address|phone|email|city|street", re.I)
# Tables that may legitimately have 0 rows (2026 bills have no Code-section links published yet).
ALLOW_EMPTY = {"bill_law"}
RAW = {  # the raw files the database was built from, by checksum only (never published)
    "us-va": ["data/samples/06_bill_text/2026_csv/*.csv", "data/samples/08_rosters/2026_csv/*.csv",
              "data/samples/03_committee_votes/2026_csv/*.csv", "data/samples/01_contributions/raw/202[456]_*/*.csv",
              "data/samples/11_results/raw/*.json"],
}
TERMS = {"us-va": "Facts from Virginia's Legislative Information System (copies and a public database approved; the "
                  "original files are not redistributed), the Department of Elections campaign finance files and official results (public). "
                  "Matching and labels made by this project: CC BY 4.0. See governments/us-va/record.md."}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def make(gov, date):
    assert re.fullmatch(r"[a-z0-9-]+", gov) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date), (gov, date)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    folder = OUT / f"{gov}-{date}"
    folder.mkdir(parents=True, exist_ok=True)
    tables = {}
    for name, sql in TABLES.items():
        cur = con.execute(sql)
        cols = [c[0] for c in cur.description]
        assert not [c for c in cols if PRIVATE.search(c)], (name, cols)
        rows = cur.fetchall()
        assert rows or name in ALLOW_EMPTY, f"{name} is empty"
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(cols)
        w.writerows(rows)
        data = gzip.compress(buf.getvalue().encode("utf-8"), mtime=0)  # mtime 0: the same tables give the same bytes
        (folder / f"{name}.csv.gz").write_bytes(data)
        tables[name] = {"file": f"{name}.csv.gz", "rows": len(rows), "columns": cols, "sha256": sha256(data)}
    raw = {str(p.relative_to(W)): sha256(p.read_bytes()) for pattern in RAW[gov] for p in sorted(W.glob(pattern))}
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=W, capture_output=True, text=True).stdout.strip()
    manifest = {"government": gov, "date": date, "git_commit": commit, "terms": TERMS[gov],
                "meta": dict(con.execute("SELECT key, value FROM meta")), "tables": tables,
                "raw_files_sha256": raw, "left_out": "rulings: topics, bill placements, directions, funder merges, shown names (data/ledger/, data/registry/)"}
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(f"{folder}: {len(tables)} tables, {sum(t['rows'] for t in tables.values()):,} rows, {len(raw)} raw files by checksum")
    return folder


def publish(gov, date):
    folder = OUT / f"{gov}-{date}"
    tag, archive = f"snapshot-{gov}-{date}", OUT / f"{gov}-{date}.tar.gz"
    with tarfile.open(archive, "w:gz") as t:
        t.add(folder, arcname=folder.name)
    data = archive.read_bytes()
    # A snapshot is never overwritten: creating a release that exists fails, and so does this step.
    subprocess.run(["gh", "release", "create", tag, str(archive), "--title", f"{gov} standard tables, {date}",
                    "--notes", f"Standard tables of {gov} as of {date}: the record's facts, rulings left out. manifest.json lists sources, terms and checksums."], cwd=W, check=True)
    repo = subprocess.run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"], cwd=W, capture_output=True, text=True, check=True).stdout.strip()
    cat = json.loads((W / "catalog.json").read_text())
    cat["snapshots"].append({"government": gov, "date": date, "url": f"https://github.com/{repo}/releases/download/{tag}/{archive.name}",
                             "sha256": sha256(data), "manifest": f"{folder.name}/manifest.json"})
    (W / "catalog.json").write_text(json.dumps(cat, indent=1) + "\n")
    print(f"published {tag}; catalog.json updated (commit it)")


if __name__ == "__main__":
    {"make": make, "publish": publish}[sys.argv[1]](*sys.argv[2:4])
