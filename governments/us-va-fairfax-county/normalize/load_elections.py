"""Fairfax County's offices, elections and candidates, read into the standard tables (build/tables.py, OFFICES). Run after build_money.py, which
says whose committee each one is; the ballots themselves are read by ballots.py.

Party is what a candidate's own filing says, since Virginia prints none on the ballot for these offices; it is left empty for the School Board and
the soil and water directors, which nobody is nominated to by a party. Primaries: only those who lost one get a row for it; the winners are on the
November ballot. June 2019's primary is not loaded. terms.csv holds who is in office now, from the day the results or the law give: a whole term
starts on 1 January after the election, and a month alone means a special election whose winner's first day we did not find. A soil and water
director who was elected twice is there from the start of the present term, since three hold that office at once."""
import sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(W / "build"), str(W / "raters"), str(Path(__file__).parent)]
import government as G, names as L, tables  # noqa: E402
import ballots, load_money  # noqa: E402

LAW = "https://law.lis.virginia.gov/vacode/"
SOURCES = {"Chairman": "15.2-802", "Supervisor": "15.2-802", "Commonwealth's Attorney": "15.2-1627", "Sheriff": "15.2-1609", "Clerk of the Circuit Court": "24.2-217",
           ballots.SCHOOL: "22.1-57.3", ballots.SOIL: "10.1-515"}
# The body a seat is in, where it is neither the Board nor an office of one: its votes are not loaded, so names.json does not list it.
BODY = {ballots.SCHOOL: "School Board", ballots.SOIL: "Soil and Water Conservation District"}


def person(name, members):
    """The one id of whoever stood under this name: a Board member's, or the name's own."""
    return next((i for n, i in members.items() if L.name_rule(n, name)), None) or L.politician_id(name)


def build():
    con = sqlite3.connect(G.DB)
    tables.fresh(con, tables.OFFICES)
    members = {n: i for i, n in con.execute("SELECT id, name_raw FROM member")}
    every, ours = load_money.held()
    filed = {r["CommitteeCode"]: (r["CommitteeName"].strip(), r["Party"]) for r in every if r["CommitteeCode"] in ours}
    runs = [r for r in ballots.runs() if not (r["kind"] == "primary" and r["result"].startswith("won"))]
    for r in sorted(runs, key=lambda r: r["cycle"]):  # so that a person goes by the name on their newest ballot
        name, office, district = r["name"], r["office"], r["district"] or ("At Large" if r["office"] == ballots.SCHOOL else "")
        pid = person(name, members)
        slug = "-".join(L.re.findall(r"[a-z]+", f"{office} {district}".lower().replace("'", "")))
        oid, eid = f"{G.ID}-office-{slug}", f"{G.ID}-election-{slug}-{r['cycle']}"
        con.execute("INSERT OR IGNORE INTO office VALUES (?,?,?,?,?,?)", (oid, G.PREFIX, office, BODY.get(office) or G.body_of(office), district, LAW + SOURCES[office] + "/"))
        con.execute("INSERT OR IGNORE INTO election VALUES (?,?,?,?)", (eid, oid, r["cycle"], r["kind"]))
        con.execute("INSERT INTO politician VALUES (?,?,?,?,?) ON CONFLICT DO UPDATE SET name = excluded.name", (pid, G.PREFIX, name, pid if pid in members.values() else "", "on the official results"))
        # the newest committee they had opened for this office by that year (its code starts with the year)
        codes = [c for c, (n, o, _) in ours.items() if n == name and o == office and int(c[3:5]) <= int(r["cycle"][2:4])]
        code = max(codes, default="")
        party = "" if office in BODY else filed[code][1] if code else ""
        con.execute("INSERT INTO candidacy VALUES (?,?,?,?,?,?,?,?,?,?)", (pid, eid, code, filed[code][0] if code else "", party, name, r["result"], r["source"], r["votes"], r["source"]))
    held = {i for i, in con.execute("SELECT id FROM politician")}
    for t in G.read_csv(G.HOME / "terms.csv"):
        pid = person(t["name"], members)
        assert pid in held, t
        con.execute("INSERT INTO office_term VALUES (?,?,?,?)", (t["office"], t["from"], pid, t["name"]))
    # everyone who sat on the Board won the seat, and everyone in terms.csv won theirs
    winners = {p for p, in con.execute("SELECT politician_id FROM candidacy WHERE result LIKE 'won%'")}
    missing = (set(members.values()) | {p for p, in con.execute("SELECT politician_id FROM office_term")}) - winners
    assert not missing, missing
    con.commit()
    for t in ("office", "election", "politician", "candidacy", "office_term"):
        print(t, con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
    print("no party:", con.execute("SELECT DISTINCT name_raw FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id WHERE party = '' AND o.body NOT IN (?, ?)", tuple(BODY.values())).fetchall())


if __name__ == "__main__":
    build()
