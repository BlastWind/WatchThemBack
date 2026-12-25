"""Exampleton's measures, members and votes, read into the standard tables (build/tables.py, VOTES). It fills a table it has a source for and
leaves the rest empty: this city has no committees, so nothing here mentions them."""
import sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(W / "build"), str(W / "raters")]
import government as G, tables  # noqa: E402

BODY, SITE = G.BODIES[0], "https://example.org/agendas/"
PARTY = {"Avery Stone": "D", "Blake Moss": "D", "Casey Lane": "R", "Drew Hill": "D", "Ellis Park": "R"}  # yours comes from the official member list
OUTCOME = {"Adopted": "became law", "Failed": "defeated on the floor"}  # the words every government shares (build/tables.py, outcome)


def build():
    rows = G.read_csv(G.HOME / "source/votes.csv")
    G.DB.unlink(missing_ok=True)
    con = sqlite3.connect(G.DB)
    tables.fresh(con, tables.VOTES)
    put = lambda table, *row: con.execute(f"INSERT INTO {table} VALUES ({','.join('?' * len(row))})", row)
    name = lambda id_, kind, text: put("names", id_, kind, text, "2025-01-01", None, G.PREFIX, SITE)
    for s in ("2025", "2026"):
        put("session", s, f"{s} meetings", f"{s}-01-01", 1)
    of = {}
    for i, (who, party) in enumerate(PARTY.items(), 1):
        of[who] = f"{G.PREFIX}-member-{i}"
        put("member", of[who], G.PREFIX, BODY, str(i), who, party, str(i), "", "official member list, https://example.org/council (retrieved 2026-12-25)")
        name(of[who], "legislator", who)
    for r in rows:
        s, n, chief = r["session"], r["number"], r["chief"]
        bid, call = f"{G.PREFIX}-{s}-{n}", f"{G.PREFIX}-{s}-vote-{n}"
        shown = n.replace("ORD", "ORD ")  # the page writes the key ORD3 as "ORD 3", so the label must say the same
        key, label = (n, shown) if s == "2026" else (f"{s}-{n}", f"{shown} ({s})")  # the newest session's go by their number alone
        put("bill", bid, G.PREFIX, BODY, s, n, r["title"], SITE + n, key, "bill", label, s, r["introduced"], r["summary"], "As introduced", of[chief], chief)
        name(bid, "bill", label)
        put("bill_alias", s, n, bid)
        put("bill_patron", bid, of[chief], "chief patron")
        put("bill_history", bid, r["introduced"], "C", "Introduced", "")
        put("bill_history", bid, r["date"], "C", r["line"], call)
        cast = {of[who]: r[who] for who in PARTY if r[who]}
        yes, no = (list(cast.values()).count(v) for v in "YN")
        put("roll_call", call, bid, G.PREFIX, BODY, r["stage"], r["line"], r["date"], yes, no, yes, no, SITE + n, "", "", "", "", r["line"], "")
        for who, vote in cast.items():
            put("member_vote", call, who, G.PREFIX, BODY, vote)
        put("outcome", bid, G.PREFIX, OUTCOME[r["line"].split()[0]], "C", "", r["date"], r["line"])
    for k, v in (("session", "2025 and 2026 meetings"), ("retrieved", "2026-12-25"), ("source_name", "Exampleton City Clerk"), ("source_url", SITE)):
        put("meta", k, v)
    con.commit()


if __name__ == "__main__":
    build()
