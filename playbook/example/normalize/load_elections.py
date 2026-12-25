"""Exampleton's offices, elections and candidates, read into the standard tables (build/tables.py, OFFICES). Run after build_money.py, which
gives each candidate's committee the politician it belongs to; it works without any money too."""
import sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(W / "build"), str(W / "raters")]
import government as G, names as L, tables  # noqa: E402

RESULTS = "https://example.org/results"
RAN = [("Avery Stone", "Council Member", "1", "D", "won", 900), ("Casey Lane", "Council Member", "3", "R", "won", 700), ("Dana Reed", "Mayor", "", "I", "won", 2600), ("Robin Quinn", "Mayor", "", "D", "lost", 1900)]


def build():
    con = sqlite3.connect(G.DB)
    tables.fresh(con, tables.OFFICES)
    member = {n: i for i, n in con.execute("SELECT id, name_raw FROM member")}
    code = {p: (c, n) for c, p, n in con.execute("SELECT code, politician_id, name FROM committee_politician")}
    for who, office, district, party, result, votes in RAN:
        pid, slug = member.get(who) or L.politician_id(who), "-".join([*office.lower().split(), *([district] if district else [])])
        oid, eid = f"{G.ID}-office-{slug}", f"{G.ID}-election-{slug}-2025-11"
        con.execute("INSERT OR IGNORE INTO office VALUES (?,?,?,?,?,?)", (oid, G.PREFIX, office, G.body_of(office), district, "https://example.org/charter"))
        con.execute("INSERT OR IGNORE INTO election VALUES (?,?,?,?)", (eid, oid, "2025-11", "general"))
        con.execute("INSERT INTO politician VALUES (?,?,?,?,?)", (pid, G.PREFIX, who, member.get(who, ""), "on the official results"))
        con.execute("INSERT INTO candidacy VALUES (?,?,?,?,?,?,?,?,?,?)", (pid, eid, *code.get(pid, ("", "")), party, who, result, RESULTS, votes, RESULTS))
    for t in G.read_csv(G.HOME / "terms.csv"):
        con.execute("INSERT INTO office_term VALUES (?,?,?,?)", (t["office"], t["from"], L.politician_id(t["name"]), t["name"]))
    con.commit()


if __name__ == "__main__":
    build()
