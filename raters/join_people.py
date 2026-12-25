"""Politicians the state's records hold twice or more: proposes who is one person (raters/people.py), and changes nothing.

Writes data/people/<government>/pairs.csv: each pair, the rule's verdict and why, and for the pairs the rule cannot settle the page
that does (pages.csv, by hand after searches.jsonl; "lead" is a search preview of a page we did not open, which settles nothing). A pair the ledger has already ruled on is left out.
Run after the government's election loader and build/build_network.py: python3 -I raters/join_people.py <government>"""
import collections, csv, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(W / "raters"), str(W / "build")]
import government as G  # noqa: E402
import ledger as LG  # noqa: E402
import people as H  # noqa: E402

D = G.data("people")


def records(con):
    out = {i: H.Record(i, n) for i, n in con.execute("SELECT id, name FROM politician")}
    out.update({i: H.Record(i, n) for i, n in con.execute("SELECT m.id, n.name FROM member m JOIN names n ON n.id = m.id AND n.valid_to IS NULL") if i not in out})
    for i, seat, code in con.execute("SELECT c.politician_id, e.office_id, c.committee_code FROM candidacy c JOIN election e ON e.id = c.election_id"):
        out[i].seats.add(seat)
        if code:
            out[i].committees.add(code)
    for i, code in con.execute("SELECT politician_id, code FROM committee_politician UNION SELECT member_id, code FROM campaign_committee"):
        if i in out:
            out[i].committees.add(code)
    days = collections.defaultdict(set)
    for i, body, day in con.execute("SELECT DISTINCT v.member_id, v.body, r.date_raw FROM member_vote v JOIN roll_call r ON r.id = v.roll_call_id"):
        days[i, body].add(G.iso(day))
    for (i, body), ds in days.items():
        out[i].voted = (body, min(ds), max(ds))
    # Off the chamber's own list: left. On it, in a seat someone in our records left: joined.
    seats = {i: (b, d, not s.startswith("official")) for i, b, d, s in con.execute("SELECT id, body, district, seat_source FROM member")}
    left = {(b, d) for b, d, gone in seats.values() if gone}
    for i, (b, d, gone) in seats.items():
        out[i].moved = "left" if gone else "joined" if (b, d) in left else ""
    return out


def main():
    con = sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
    recs, dollars = records(con), collections.Counter()
    for a, b, x in con.execute("""SELECT a.code, b.code, f.total FROM network_flow f JOIN network_node a ON a.id = f.from_id JOIN network_node b ON b.id = f.to_id
                                  WHERE a.code != '' AND b.code != ''"""):
        dollars[frozenset((a, b))] += x
    ruled = {frozenset(k) for k in LG.current(LG.load(LG.path(W)), "person")}
    pages = {frozenset((r["id_a"], r["id_b"])): r for r in csv.DictReader(open(D / "pages.csv", encoding="utf-8"))} if (D / "pages.csv").exists() else {}
    found = [p for p in H.pairs(list(recs.values()), lambda x, y: dollars[frozenset((x, y))]) if frozenset((p[0].id, p[1].id)) not in ruled]
    rows, same = [], []
    for a, b, v, why in found:
        page = pages.get(frozenset((a.id, b.id)), {})
        rows.append([a.id, a.name, b.id, b.name, v, "; ".join(why), page.get("verdict", ""), page.get("page", ""), page.get("says", ""), ""])
        if (page.get("verdict") or v) == "same":
            same.append((a.id, b.id))
    linked = H.groups(same)
    of = {i: k for k, g in enumerate(linked) for i in g}
    for r in rows:  # a pair joined through a third record needs no page of its own
        if r[4] == "look up" and r[6] != "same" and r[0] in of and of.get(r[0]) == of.get(r[2]):
            r[6], r[8] = "same", "follows from the other pairs"
    past = list(csv.reader(open(D / "pairs.csv", encoding="utf-8")))[1:] if (D / "pairs.csv").exists() else []
    now = {frozenset((r[0], r[2])) for r in rows}
    D.mkdir(parents=True, exist_ok=True)
    with open(D / "pairs.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        rows = [r for r in past if frozenset((r[0], r[2])) not in now] + rows  # pairs already settled stay on file
        w.writerow(["id_a", "name_a", "id_b", "name_b", "rule", "why", "looked_up", "page", "page_says", "your_check"])
        w.writerows(rows)
    rows = [r for r in rows if frozenset((r[0], r[2])) in now]
    print(len(recs), "records;", len(rows), "pairs:", dict(collections.Counter(r[4] for r in rows)), "; still open:", [(r[1], r[0], r[3], r[2]) for r in rows if r[4] == "look up" and r[6] != "same"])
    print(len(linked), "people held as", sum(map(len, linked)), "records:", [recs[g[0]].name for g in linked])


if __name__ == "__main__":
    main()
