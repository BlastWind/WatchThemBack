"""Virginia's legislature into the standard tables (build/tables.py, VOTES): members, bills, votes, histories, outcomes, committees.

Run first: python3 -I governments/us-va/normalize/load_votes.py. Starts a new app/us-va.db, so every later step runs again after it.
Reads the legislature's bulk files for every session we hold (lis.py), the chambers' own member lists and the campaign finance report
headers, as data only. Which issue a bill is on is not decided here: build/build_issues.py comes next."""
import csv, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(W / "build")]  # -I leaves the script's folder off the path
sys.argv[1:] = ["us-va"]
import government as G  # noqa: E402
import lis  # noqa: E402  (every session's bulk files, read into one shape)
import tables  # noqa: E402
from government import clean, mdy  # noqa: E402
from names import KEPT, person_key  # noqa: E402  (KEPT: one person who held two ids -> the id kept)

OFFICIAL = W / "data/samples/08_rosters/official_districts.csv"  # district and party from the chambers' own member lists
MONEY_PARTY = W / "data/money/member_party.csv"  # optional: party and district found from more months of filings
REPORTS = sorted((W / "data/samples/01_contributions/raw").glob("20[0-9][0-9]_[0-9][0-9]/Report.csv"))
JUR = G.PREFIX
RETRIEVED = "2026-12-23"
FIRST_DAY = lis.START["20231"]  # the earliest date these files attest a name
SESSION_NAME = "2023 to 2026 sessions"
BODY = {"H": "House", "S": "Senate"}
TALLY = re.compile(r"\((\d+)-Y (\d+)-N")


def member_id(lis_id):
    mid = f"{JUR}-member-{lis_id}"
    return KEPT.get(mid, mid)


def match_parties(members, reports):
    """members: [(lis_id, name)]. Returns {lis_id: (party letter, district, raw text of the matched rows)}.
    A match needs the same last name and one shared given name on a House or Senate candidate committee,
    and every matched row must name the same party. District is taken only from rows for the member's
    own chamber, and only if they all agree. No match, or any disagreement, leaves the field blank."""
    cands = []
    for r in reports:
        office = r["OfficeSought"].lower()
        ch = "H" if "house" in office else "S" if "senate" in office else ""  # these files hold no federal offices
        if ch and r["CandidateName"].strip():
            cands.append((person_key(r["CandidateName"]), ch, r))
    out = {}
    for lis_id, name in members:
        last, given = person_key(name)
        rows = [(ch, r) for (cl, cg), ch, r in cands if cl == last and cg & given]
        parties = {r["Party"].strip() for _, r in rows}
        if len(parties) != 1:
            continue
        letter = {"Democratic": "D", "Republican": "R", "Independent": "I"}.get(parties.pop(), "")
        dists = {str(int(m.group(1))) for ch, r in rows if ch == lis_id[0] for m in [re.search(r"(\d+)", r["District"])] if m}
        raw = sorted({f"{r['CandidateName'].strip()} | {r['Party']} | {r['OfficeSought']} | {r['District']}" for _, r in rows})
        if letter:
            out[lis_id] = (letter, dists.pop() if len(dists) == 1 else "", "; ".join(raw))
    return out


def motion_kind(desc):
    """The motion a committee voted on, from its history line: report (advance the bill), kill (pass by
    indefinitely, table, continue to a later year) or other. It names the motion, not the outcome:
    on "Failed to report (6-Y 8-N)" the motion was to report, and the 6 voted for the bill."""
    d = desc.lower()
    # shortcut: a kill motion that failed is "other" (3 lines in 2026, and one of them, HB539, prints 7-Y 3-N,
    # so which way a Yes went is unclear), orient them when LIS's vote page for one has been read.
    if re.search(r"failed to recommend (laying|passing|striking|continuing)", d):
        return "other"
    if re.search(r"\b(reported from|recommends reporting|failed to (report|recommend reporting))", d):
        return "report"
    # Striking a bill is usually done at its own sponsor's request: a courtesy, not a position on the bill.
    if re.search(r"stricken|striking", d):
        return "other"
    if re.search(r"pass(ed|ing) by indefinitely|tabled in|laying on the table|continu", d):
        return "kill"
    return "other"


# How a bill ended, from its history lines. Each pattern is tried on every line, and the last line that matches
# any of them decides (a bill continued, then left in committee, ended "left in committee"; a vetoed bill whose
# veto was overridden ended "became law"). The patterns come from the line shapes in
# data/samples/04_bill_history/2026_history_shapes.txt and data/findings/legislation.md.
OUTCOME_LINES = [
    (r"approved by governor\s*-\s*chapter", "became law"),
    (r"without (the )?governor'?s signature|notwithstanding the objections", "became law"),
    (r"^enacted, chapter \d+|^assigned chapter \d+|^acts of assembly chapter text( reprinted)? \(chap\d+\)", "became law"),
    (r"vetoed by (the )?governor", "vetoed"),
    (r"^(left in |passed by indefinitely in|failed to report|tabled in|failed to recommend reporting)", "died in committee"),
    (r"^continued (to (next session|20\d\d) in|pursuant to)", "continued to next session"),
    (r"^stricken at (the )?request of (the )?patron", "withdrawn by its patron"),
    (r"^stricken from (the )?docket", "stricken from the docket"),
    (r"^stricken from (the )?(house|senate) calendar", "stricken from the calendar"),
    (r"^no further action taken", "died without a final vote"),
    (r"^incorporated (into|by)", "incorporated into another bill"),
    (r"failed to pass from conference|conference report rejected|conference report agreed to by each chamber \(failed\)", "died in conference"),
    (r"^(read third time and )?(defeated|rejected) by (house|senate)|^failed to pass in (house|senate)", "defeated on the floor"),
]
OUTCOMES = [o for _, o in OUTCOME_LINES] + ["continued, then left in committee", "agreed to"]


def carried_over_end(outcome, bill_row):
    """History.csv stops at the summer; Bills.csv is newer. A bill continued to the next session that Bills.csv
    marks Failed and Carried_over was later left in committee (data/findings/legislation.md): say so, and keep
    Bills.csv's last action as the raw text. Returns (outcome, extra raw text)."""
    if outcome == "continued to next session" and bill_row["Failed"].strip() == "Y" and bill_row["Carried_over"].strip() == "Y":
        last = max((bill_row["Last_house_action_date"], bill_row["Last_house_action"]),
                   (bill_row["Last_senate_action_date"], bill_row["Last_senate_action"]), key=lambda x: mdy(x[0]))
        return "continued, then left in committee", f"Bills.csv last action: {last[1].strip()} ({last[0].strip()})"
    return outcome, ""


def bill_outcome(lines):
    """lines: [(date, history line)] in History.csv order. Returns (outcome, chamber letter, place, date, raw line):
    the last line matching one of OUTCOME_LINES. place is the committee named after " in " or " by ", if any.
    ("", "", "", "", "") when no line matches: shown as "outcome not found by us", never guessed."""
    got = ("", "", "", "", "")
    for date, raw in lines:
        m = re.match(r"([HSG]) (.*)", raw)
        ch, text = (m.group(1).replace("G", ""), m.group(2)) if m else ("", raw)
        for pattern, outcome in OUTCOME_LINES:
            if re.search(pattern, text.strip().lower()):
                place = re.search(r"\b(?:in|by) ((?:[A-Z][\w,']*\s?(?:and |of |for )?)+)", text)
                where = place.group(1).strip(" ,") if place and outcome not in ("became law", "vetoed") else ""
                if outcome == "died in committee" and text.lower().startswith("left in "):
                    where = re.sub(r"^left in (committee )?", "", text, flags=re.I).strip()
                got = (outcome, ch, re.sub(r"\s*\(.*$", "", where), date, raw)
                break
    return got


def resolution_outcome(lines):
    """A resolution is never signed: it is agreed to when its final text is printed 'as passed' by the chamber or chambers it needed. Any
    other end is read as a bill's."""
    done = [(d, x) for d, x in lines if re.search(r"bill text as passed", x, re.I)]
    return ("agreed to", done[-1][1][0], "", *done[-1]) if done else bill_outcome(lines)


def committee_names(session):
    """{(chamber letter, committee number): name} and {(chamber, committee, subcommittee number): name}, in one session."""
    coms = {(r["COM_COMNO"][0], int(r["COM_COMNO"][1:])): clean(r["COM_NAME"]) for r in lis.rows(session, "Committees.csv")}
    subs = {(r["CHAMBER"].strip(), int(r["COMMITTEE_NUMBER"].strip()[1:]), r["SUBCOMMITTEE_NUMBER"].strip()): clean(r["SUBCOMMITTEE_NAME"])
            for r in lis.rows(session, "SubCommittees.csv")}
    return coms, subs


REFERRED = re.compile(r"(?:Referred|Rereferred|Re-referred) (?:from .+? )?to (?:Committee (?:on|for) )?(.+?)(?: \(|$)", re.I)


def referrals(text):
    """The committee names a history line refers a bill to: 'Referred to Committee on Finance' -> ['Finance'];
    'Rereferred from A to B' -> ['B']; '... A and rereferred to B' -> ['A', 'B']."""
    m = REFERRED.search(text)
    return [n.strip() for n in re.split(r"\s+and rereferred to\s+", m.group(1))] if m else []


assert referrals("Referred to Committee on Finance and Appropriations") == ["Finance and Appropriations"]
assert referrals("Rereferred from Health to Appropriations") == ["Appropriations"]
assert referrals("Referred to Committee for Courts of Justice  and rereferred to Courts of Justice") == ["Courts of Justice", "Courts of Justice"]
assert referrals("Reported from Finance (12-Y 3-N)") == []


def load_committees(con, name, bills):
    """Committees, subcommittees and the seats of every session from the LIS roster files; bills linked to the committees their history
    lines refer them to. A committee is its chamber and number, which LIS keeps from session to session: it goes by its latest name,
    and an earlier one is a dated label. Returns counts for the build's printout."""
    names, source = {}, {}
    for s in lis.FILES:
        coms, subs = committee_names(s)
        for (ch, n, *sub), cname in [*coms.items(), *subs.items()]:
            cid = f"{JUR}-committee-{ch}{n:02d}" + (f"-{sub[0]}" if sub else "")
            names.setdefault(cid, []).append((cname, s))
            source[cid] = lis.SOURCE[s] + ("SubCommittees.csv" if sub else "Committees.csv")
    for cid, said in names.items():
        now, code = said[-1][0], cid.split("-", 2)[2]
        con.execute("INSERT INTO committee VALUES (?,?,?,?,?,?,?)", (cid, JUR, BODY[code[0]], f"{JUR}-committee-{code[:3]}" if len(code) > 3 else None, code, now, source[cid]))
        spans = [(n, s) for i, (n, s) in enumerate(said) if not i or n != said[i - 1][0]]
        for (n, s), nxt in zip(spans, [*spans[1:], None]):
            name(cid, "committee", n, source[cid], lis.START[s], lis.START[nxt[1]] if nxt else None)
    members = {r[0] for r in con.execute("SELECT id FROM member")}
    seats = [(f"{JUR}-committee-{r['CMB_COMNO'].strip()}", member_id(r["CMB_MBRNO"].strip()), s, lis.SOURCE[s] + "CommitteeMembers.csv") for s in lis.FILES for r in lis.rows(s, "CommitteeMembers.csv")]
    seats += [(f"{JUR}-committee-{r['COMMITTEE_NUMBER'].strip()}-{r['SUBCOMMITTEE_NUMBER'].strip()}", member_id(r["MEMBER_NUMBER"].strip()), s, lis.SOURCE[s] + "SubCommitteeMembers.csv")
              for s in lis.FILES for r in lis.rows(s, "SubCommitteeMembers.csv")]
    listed = {(cid, s) for cid, said in names.items() for _, s in said}
    kept = [x for x in seats if x[1] in members and (x[0], x[2]) in listed]  # the 2023 to 2025 files still list seats on subcommittees that had ended
    assert len(kept) > 0.95 * len(seats), (len(kept), len(seats))
    con.executemany("INSERT OR IGNORE INTO committee_seat VALUES (?,?,?,?)", kept)
    by_name = {(cid.split("-")[2][0], n.lower()): cid for cid, said in names.items() for n, _ in said if len(cid.split("-")) == 3}
    links, unmatched = [], []
    for bid, b in bills.items():
        for date, line, *_ in b["lines"]:
            chamber, _, text = line.partition(" · vote")[0].partition(" ")
            for cname in referrals(text):
                plain = re.sub(r"\s+", " ", cname).lower().removeprefix("the ")  # "Privileges and Rereferred to Elections to Education and Health" is LIS's own slip
                cid = by_name.get((chamber, plain)) or by_name.get((chamber, plain.rsplit(" to ", 1)[-1]))
                (links if cid else unmatched).append((bid, cid, date, line))
    con.executemany("INSERT INTO bill_committee VALUES (?,?,?,?)", links)
    print("referral lines naming no known committee:", len(unmatched), sorted({r[3] for r in unmatched})[:6])
    assert len(unmatched) < 0.005 * len(links), unmatched[:5]
    return sum(len(c.split("-")) == 3 for c in names), sum(len(c.split("-")) > 3 for c in names), len(kept), len(seats) - len(kept), len(links)


def chamber_of(line):
    """'H Read first time' -> ('H', 'Read first time'); a line of the governor's carries no letter before 2025."""
    letter, _, text = line.partition(" ")
    return (letter, text) if letter in ("H", "S", "G") else ("G" if "Governor" in line else "", line)


def tie_vote(line):
    """How the chair broke a tie, when the line says: 'yes' for '(20-Y 20-N 0-A, Chair: Yea)', 'no' for ', Chair Votes No', else ''."""
    m = re.search(r"Chair(?::| Votes) (Y|N)", line)
    return {"Y": "yes", "N": "no"}[m[1]] if m else ""


assert chamber_of("Vetoed by Governor") == ("G", "Vetoed by Governor") and chamber_of("H Read") == ("H", "Read")
assert [tie_vote(x) for x in ("passed (20-Y 20-N 0-A, Chair: Yea)", "Defeated (19-Y 19-N 1-A), Chair Votes No", "Ruling of Chair Sustained (20-Y 20-N)")] == ["yes", "no", ""]


def aliases(bills):
    """[(session, number, bill id)]: every session's name for every bill. A carried-over bill is read once but listed in each file that has it, so a
    ruling may name it by the session it began in, the file it was read from, or another year of the same term."""
    read_in, out = {(b["file"], b["number"]): i for i, b in bills.items()}, []
    for s in (*lis.SESSIONS, lis.FILED_BEFORE):
        for n in sorted({b["number"] for b in bills.values()}):
            named = (f"{JUR}-{s}-{n}", read_in.get((s, n)), f"{JUR}-{lis.SAME_TERM.get(s, '')}-{n}", f"{JUR}-{lis.FILED_BEFORE}-{n}")
            if i := next((i for i in named if i in bills), None):
                out.append((s, n, i))
    return out


def build():
    bills, roster = lis.bills(), lis.members()
    reports = []
    for p in REPORTS:
        if not p.exists():  # Department of Elections files not fetched: parties come from MONEY_PARTY alone
            print(f"not found, skipped: {p.relative_to(W)}")
            continue
        with open(p, encoding="cp1252", newline="") as f:
            reports += list(csv.DictReader(f))

    G.DB.unlink(missing_ok=True)
    con = sqlite3.connect(G.DB)
    tables.fresh(con, tables.VOTES)
    con.executemany("INSERT INTO session VALUES (?,?,?,?)", [*((s, n, lis.START[s], 1) for s, n in lis.SESSIONS.items()), (lis.FILED_BEFORE, "Carried over from 2022", "2022-01-12", 0)])
    name = lambda id_, kind, text, source, since=FIRST_DAY, until=None: con.execute(
        "INSERT INTO names VALUES (?,?,?,?,?,?,?)", (id_, kind, text, since, until, JUR, source))

    # A member who changes chamber gets a new LIS id: the ledger says which id the person is kept under. Each vote keeps
    # the chamber it was cast in.
    people = [(i, n) for i, (n, _) in roster.items()]
    parties = {**match_parties(people, reports), **match_parties(people, [r for r in reports if r["ReportYear"] >= "2024"])}  # today's districts begin in January 2024: the filings since then say which
    if MONEY_PARTY.exists():  # fills blanks only; never overrides a match made here
        with open(MONEY_PARTY, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r["party"]:
                    parties.setdefault(r["member_id"].split("-")[-1], (r["party"], r["district"], "data/money/member_party.csv"))
    # District and party: the chamber's official member list first (governments/us-va/fetch/roster_fetch.py); it holds only members
    # serving now, so a member who left falls back to campaign filings, checked against the roster further down.
    official = {}
    if OFFICIAL.exists():
        with open(OFFICIAL, encoding="utf-8", newline="") as f:
            official = {r["lis_id"]: r for r in csv.DictReader(f)}
    for lis_id, (raw, before) in roster.items():
        party, district, source_raw = parties.get(lis_id, ("", "", ""))
        seat = "campaign filings (member not on the chamber's current list)" if district else "not found by us: no filing names one district"
        if lis_id in official:
            o = official[lis_id]
            party, district = o["party"], o["district"]
            seat = f"official member list, {o['source_url']} (retrieved {o['retrieved']})"
        mid = f"{JUR}-member-{lis_id}"
        if mid in KEPT:
            continue
        con.execute("INSERT INTO member VALUES (?,?,?,?,?,?,?,?,?)",
                    (mid, JUR, BODY[lis_id[0]], lis_id, raw, party, district, source_raw, seat))
        name(mid, "legislator", raw, "https://lis.virginia.gov/ (Members.csv)")
        for old, s in before.items():
            name(mid, "legislator", old, lis.SOURCE[s] + "Members.csv", lis.START[s], lis.START[lis.NOW])

    held_members = {i for i, in con.execute("SELECT id FROM member")}
    summaries = {(s, lis.number(row["SUM_BILNO"])): row for s in lis.SESSIONS for row in lis.rows(s, "Summaries.csv")}  # later rows are later versions: the last one wins
    for bid, b in bills.items():
        shown = lis.label(b["session"], b["number"])
        said, (chief, chief_name) = summaries.get((b["file"], b["number"])), lis.chief(b)
        con.execute(f"INSERT INTO bill VALUES ({','.join('?' * 16)})", (bid, JUR, BODY[b["number"][0]], b["session"], b["number"], b["title"], lis.bill_url(b["session"], b["number"]),
                    lis.key(shown), "bill" if b["number"][1] == "B" else "resolution", shown, b["file"], b["row"]["Introduction_date"], clean(said["SUMMARY_TEXT"]) if said else "",
                    said["SUMMARY_TYPE"].strip().capitalize() if said else "", member_id(chief) if member_id(chief) in held_members else None, chief_name))
        con.executemany("INSERT INTO bill_history VALUES (?,?,?,?,?)", [
            (bid, day, *chamber_of(line), f"{JUR}-{file}-vote-{ref}" if file else "") for day, line, ref, file in b["lines"]])
        name(bid, "bill", shown, lis.SOURCE[b["file"]] + "Bills.csv")
        con.executemany("INSERT OR IGNORE INTO bill_patron VALUES (?,?,?)", [(bid, member_id(m), role) for m, _, role in lis.patrons(b)])
    unknown = con.execute("SELECT DISTINCT member_id FROM bill_patron WHERE member_id NOT IN (SELECT id FROM member)").fetchall()
    assert not unknown, f"patrons who are no member we know: {unknown}"
    print("committees: %d, subcommittees %d, seats %d (%d left out: on a subcommittee that had ended), referrals %d" % load_committees(con, name, bills))
    con.executemany("INSERT INTO bill_alias VALUES (?,?,?)", aliases(bills))
    con.executemany("INSERT INTO honor VALUES (?,?,?,?,?,?,?,?)", [
        (i, s, lis.label(s, n), title, row["Introduction_date"], resolution_outcome([(d, x) for d, x, *_ in lines])[0], lis.chief({"row": row, "file": s, "number": n})[1], lis.bill_url(s, n))
        for i, s, n, title, row, lines in lis.honors()])

    # Floor votes first, then committee votes, each in history order: export_json.py reads roll calls in the order they were stored
    # to find a member's last committee vote on a bill.
    # shortcut: no link to LIS for a committee roll call since 2025 (its address is unconfirmed), add one when it has been checked.
    named, wrong = {s: committee_names(s) for s in lis.FILES}, []
    held = {bid: lis.calls(b, wrong) for bid, b in bills.items()}
    seen, voters = set(), {r[0] for r in con.execute("SELECT id FROM member")}
    for floor in (True, False):
        for bid, b in bills.items():
            for file, ref, ch, stage, date, line, cast in held[bid]:
                if floor != (stage in ("final passage", "floor")):
                    continue
                rc, com = f"{JUR}-{file}-vote-{ref}", lis.committee_of(file, ref)
                if con.execute("SELECT 1 FROM roll_call WHERE id = ? AND bill_id = ?", (rc, bid)).fetchone():
                    continue  # History.csv lists the same roll call twice on a few bills
                if rc not in seen:  # a block vote is one roll call attached to several bills
                    seen.add(rc)
                    assert {member_id(m) for m, _ in cast} <= voters, (rc, {m for m, _ in cast if member_id(m) not in voters})
                    con.executemany("INSERT INTO member_vote VALUES (?,?,?,?,?)", [(rc, member_id(m), JUR, BODY[ch], v) for m, v in dict(cast).items()])
                votes_cast, printed, where = [v for _, v in cast], TALLY.search(line), ""
                if com:
                    coms, subs = named[file]
                    where = coms.get(com[:2], "") if not com[2] else f"{coms[com[:2]]}, subcommittee {subs[com]}" if com[:2] in coms and com in subs else ""
                con.execute("INSERT INTO roll_call VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'',?,?)",
                            (rc, bid, JUR, BODY[ch], stage, line, date, votes_cast.count("Y"), votes_cast.count("N"), *(map(int, printed.groups()) if printed else (None, None)),
                             lis.vote_url(b["session"], b["number"], ref, file) if floor or file < "20250" else "", where, motion_kind(line) if com else "",
                             "" if stage == "final passage" else re.sub(r"^[HS] |\s*\(\d+-Y.*$", "", line), chamber_of(line)[1], tie_vote(line)))
    print(f"roll calls left out because the count is not the one the history line prints: {len(wrong)}")

    # A member who left keeps the district from their filings only if no one on the official list holds it while
    # having sat beside them: on any shared roll call (a committee's an old district number, like 81 for H0206).
    for mid, body, d in con.execute("SELECT id, body, district FROM member WHERE district != '' AND seat_source LIKE 'campaign%'").fetchall():
        held = [m for m, in con.execute("SELECT id FROM member WHERE body = ? AND district = ? AND id != ? "
                                        "AND seat_source LIKE 'official%'", (body, d, mid))]
        if held and con.execute("SELECT 1 FROM member_vote a JOIN member_vote b USING (roll_call_id) "
                                "WHERE a.member_id = ? AND b.member_id = ? LIMIT 1", (mid, held[0])).fetchone():
            con.execute("UPDATE member SET district = '', seat_source = ? WHERE id = ?",
                        (f"not found by us: filings say {d}, held by {held[0]} who served alongside", mid))

    # Everyone sat in the old districts until January 2024, and filings of 2023 may name the new one sought: for those whose
    # last vote was before that, a filing does not say which seat was held.
    con.execute("""UPDATE member SET district = '', seat_source = 'not found by us: left before the districts of 2024, and filings may name either seat' WHERE seat_source LIKE 'campaign%'
                   AND EXISTS (SELECT 1 FROM member_vote v WHERE v.member_id = member.id)
                   AND NOT EXISTS (SELECT 1 FROM member_vote v JOIN roll_call r ON r.id = v.roll_call_id WHERE v.member_id = member.id AND CAST(substr(r.date_raw, -4) AS INTEGER) >= 2024)""")

    for bid, b in bills.items():
        lines = [(d, line) for d, line, *_ in b["lines"]]
        outcome, ch, place, date, raw = bill_outcome(lines) if b["number"][1] == "B" else resolution_outcome(lines)
        outcome, extra = carried_over_end(outcome, b["row"])
        con.execute("INSERT INTO outcome VALUES (?,?,?,?,?,?,?)", (bid, JUR, outcome, ch, place, date, raw + ("; " + extra if extra else "")))

    con.executemany("INSERT INTO meta VALUES (?,?)", [
        ("session", SESSION_NAME), ("retrieved", RETRIEVED), ("source_name", "Virginia Legislative Information System (LIS)"),
        ("source_url", "https://lis.virginia.gov/")])
    con.commit()

    con.close()


if __name__ == "__main__":
    build()
