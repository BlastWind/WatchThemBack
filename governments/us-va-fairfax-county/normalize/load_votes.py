"""The Board of Supervisors' measures, members and votes, from the Clerk's summaries (minutes.py), read into the standard tables (build/tables.py, VOTES).

A measure is a numbered item of a meeting that was put to a counted vote; each "ADMIN" item approved together is one of its own. An item put off to
a later meeting and heard again there is one measure with two numbers; where the later heading says it in other words, decided_later.csv joins them. What an item is, and how it ended, are read by the rules below; what they
leave out is counted in data/votes/us-va-fairfax-county/measurements.json. Votes whose printed count and named exceptions disagree are in dropped.csv there.
"""
import csv, json, re, sqlite3, sys
from collections import Counter
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(W / "build"), str(W / "raters"), str(Path(__file__).parent)]
import government as G, minutes, tables  # noqa: E402
from names import CONTACT  # noqa: E402

BODY, SOURCE = G.BODIES[0], "https://www.fairfaxcounty.gov/boardofsupervisors/board-meeting-summaries"
RAW, OUT = W / "data/samples/30_fairfax_board_summaries", W / "data/votes" / G.ID
OFFICIAL = "official member list, https://www.fairfaxcounty.gov/boardofsupervisors/members-and-districts (retrieved 2026-12-25)"
# surname in the minutes: (name, party, district). The ballot prints no party; it is the one the member's own campaign reports to the state (test_fairfax.py holds the two together).
MEMBERS = {"McKay": ("Jeffrey C. McKay", "D", ""), "Alcorn": ("Walter L. Alcorn", "D", "Hunter Mill"), "Foust": ("John W. Foust", "D", "Dranesville"),
           "Bierman": ("James N. Bierman, Jr.", "D", "Dranesville"), "Gross": ("Penelope A. Gross", "D", "Mason"), "Jimenez": ("Andres F. Jimenez", "D", "Mason"),
           "Herrity": ("Patrick S. Herrity", "R", "Springfield"), "Lusk": ("Rodney L. Lusk", "D", "Franconia"), "Palchik": ("Dalia A. Palchik", "D", "Providence"),
           "Smith": ("Kathy L. Smith", "D", "Sully"), "Storck": ("Daniel G. Storck", "D", "Mount Vernon"), "Walkinshaw": ("James R. Walkinshaw", "D", "Braddock"),
           "Sizemore Heizer": ("Rachna Sizemore Heizer", "D", "Braddock")}
slug = lambda name: re.sub(r"[^a-z]+", "-", name.lower()).strip("-")
ID = {k: f"{G.PREFIX}-member-{slug(n)}" for k, (n, _, _) in MEMBERS.items()}

NOT_A_MEASURE = re.compile(r"CERTIFICATION BY|CLOSED SESSION|^(BOARD )?RECESS|ORDERS OF THE DAY|REMOTE PARTICIPATION|MOMENT OF SILENCE|ADJOURN|MINUTES OF|LATE ARRIVAL|INTENT TO DEFER|SOLID WASTE AUTHORITY", re.I)
HONOR = re.compile(r"PROCLAMATION|RECOGNITION|RECOGNIZ|CERTIFICATES? OF|TO HONOR|HONORING|CONGRATULAT|COMMEND", re.I)
ORDINANCE = re.compile(r"ORDINANCE|\bREZON|\bRZ\b|\bPCA\b|PROFFERED CONDITION|CODE OF THE COUNTY|COUNTY CODE|AMENDMENTS? TO (?:THE )?(?:CODE|CHAPTER)", re.I)
# A motion about a rezoning case (hear it sooner, let the county be a party) names an ordinance and adopts none.
ADOPTS = re.compile(r"^PUBLIC HEARING|^PH ON|ADOPTI|DECISION ONLY|EMERGENCY ORDINANCE", re.I)
ADVERTISE = re.compile(r"ADVERTIS|AUTHORIZ\w+ (?:OF |FOR )?(?:A )?PUBLIC HEARING", re.I)
CASE = re.compile(r"\b(RZPA|RZ|PRCA|PRC|PCA|SEA|SE|CDPA|CDP|FDPA|CSPA|CSP|DPA|AF|AR|AA|SSA|2232)(?:/[A-Z]+)*[ /-]+((?:[A-Z]-)?\d{2,4}-(?:[A-Z]{1,3}-)?\d{2,5}(?:-\d+)*)")
DEFER = re.compile(r"\b(?:defer|deferred|deferral|postpone|be withdrawn from today)\b", re.I)
DENY_IS_IT = re.compile(r"DEN(?:Y|IAL)|REJECT|DISALLOW|SETTLEMENT|CLAIM", re.I)
DENY = re.compile(r"\b(?:deny|denial|reject)\b", re.I)


def tidy(text):
    """The text without street addresses, phones or emails. CONTACT also takes route, resolution and case numbers for addresses: those stay."""
    def one(m):
        before, x = text[:m.start()], m[0]
        if re.fullmatch(r"(?:AT|IN|ON|OF) \d{5}", x):  # "AT 14005 VERNON STREET", taken for a state and its ZIP code
            return x[:3] + "[removed]"
        number = re.fullmatch(r"AS \d{5}", x) or re.search(r"(?:\b[A-Z]{1,3}-|\d-\d{1,2}-|ROUTES? |INTERSTATE |\(FYs?\) )$", before, re.I) or re.match(r"\d+ (?:AND(?! \d)|PREVIOUSLY|TO|THROUGH|PROGRAM) ", x, re.I)
        return re.match(r"(?:AS )?\d+", x)[0] + CONTACT.sub("[removed]", re.sub(r"^(?:AS )?\d+", "", x)) if number else "[removed]"  # an address can follow the number
    return re.sub(r"\b(VIRGINIA|VA),? \d{5}(?:-\d{4})?\b", r"\1", CONTACT.sub(one, text), flags=re.I)


assert tidy("PCA-B-008 AT 6235 BRANDON AVENUE") == "PCA-B-008 AT [removed]"
assert tidy("SAR AS 20243 AT 14005 VERNON STREET, ROUTE 29 AND LEE HIGHWAY, 7700 LEESBURG PIKE") == "SAR AS 20243 AT [removed] VERNON STREET, ROUTE 29 AND LEE HIGHWAY, [removed]"


def title_of(text):
    """The Clerk's own heading, without the hour it was set for, the hour it was heard and its place on the agenda."""
    text = re.sub(r"\s*\((?:\d{1,2}(?::\d\d)? ?[ap]\.?m\.?|12 noon|noon)\)?", "", text, flags=re.I)
    return re.sub(r"^(?:\d{1,2}(?::\d\d)? ?[AP]\.? ?M\.?|[ACI] ?-? ?\d+)\s*[-–—]?\s*", "", text).strip(" -–")


def moved(before, line):
    """The words of the motion voted on, and which kind of vote it was: main, amendment, substitute, defer, deny or hearing."""
    called = (re.findall(r"question was called on ([^.]{0,90})$", before) or [""])[-1]
    starts = [m.start() for m in re.finditer(r"(?:(?:Supervisor|Chairman|Vice-Chairman)(?: [A-Z][\w’'.-]*)+,? (?:relinquished the Chair to [^.]{0,60}?,? and )?(?:further |then |also |jointly |again )?moved\b|\bOn motion\b)", before)]
    changes = lambda s: re.search(r"substitute motion|(?:amend|amended|amendment to) the (?:main )?motion", before[s:s + 160].split(". ")[0])
    main_only = "main motion" in called and "amend" not in called.split("main motion")[0] and "substitute" not in called
    end = lambda s: next((x for x in starts if x > s), len(before))
    pick = [s for s in starts if not (main_only and changes(s)) and "died for lack of a second" not in before[s:end(s)]] or starts
    text = before[pick[-1]:end(pick[-1])] if pick else re.sub(r"^.*?[.”] (?=[A-Z])", "", before[-600:])
    if text.startswith("On motion"):
        text += line
    else:
        text = re.split(r"(?<=[.”)]) [^.]{0,120}\bseconded\b", text)[0].strip()
    act = re.sub(r"^.*?(?:moved|the Board)\b", "", text, count=1)[:170]
    if before.endswith("the motion, as amended, and it "):  # the amendment was accepted, and this is the vote on the whole
        return text, "main"
    if "amendment" in called or "motion to amend" in called or (not called and pick and changes(pick[-1]) and "substitute" not in text[:160]):
        return text, "amendment"
    if "substitute motion" in called:
        return text, "substitute"
    if DEFER.search(act) and "concur" not in act and "waive the deferral" not in act:
        return text, "defer"
    if re.match(r"[^.]{0,30}\b(?:close|reopen|leave open|continue) (?:the|this) (?:public hearing|record)", act):
        return text, "hearing"
    return text, "deny" if DENY.search(act[:90]) and "recommendation to deny" not in act else "main"


def ended(votes):
    """What one meeting did with a measure: 'passed', 'failed', 'deferred' or '' (no vote decided it), and the vote that did it."""
    did = [(v["kind"], v["word"] not in ("failed", "defeated"), v) for v in votes]
    if len(did) and did[-1][0] == "substitute" and did[-1][1]:
        did[-1] = ("defer" if DEFER.search(did[-1][2]["motion"][:260]) else "main", True, did[-1][2])
    for kinds, carried, how in ((("main",), True, "passed"), (("main",), False, "failed"), (("deny",), True, "failed"), (("defer",), True, "deferred"), (("substitute",), True, "deferred")):
        hit = [v for k, c, v in did if k in kinds and c == carried]
        if hit:
            return how, hit[-1]
    return "", None


def admin(item):
    """The "ADMIN" items under one heading, each with the votes that cover it: those that name it, or name none and do not leave it out."""
    heads = list(re.finditer(r"^ {4,}ADMIN(?:ISTRATIVE ITEM)? ?(\d+) ?[-–—:]", item["raw"], re.M))
    place = [len(minutes.flat(item["raw"][:h.start()])) for h in heads] + [len(item["body"]) + 1]
    out = []
    for k, h in enumerate(heads):
        n, lines, title = int(h[1]), item["raw"][h.end():heads[k + 1].start() if k + 1 < len(heads) else None].split("\n"), []
        while lines and lines[0].strip() and not re.search(r"^\(|[a-z]{4}", lines[0].strip()):
            title.append(lines.pop(0))
        votes = []
        for v in item["votes"]:
            said = v["before"][-420:]
            left_out = [int(x) for x in re.findall(r"\d+", (re.findall(r"exception of ((?:(?:Admin|and|Items?)\b[ ,]*|\d+[ ,]*)+)", said, re.I) or [""])[-1])]
            named = re.findall(r"(?:approv\w+|adopt\w*|moved) (?:of |that )?(?:the )?(?:Administrative Items?|Admin) ((?:\d+(?: ?[-–] ?\d+)?(?:,? and |, )?)+)", re.sub(r"exception of .*", "", said))
            of = {x for a, b in re.findall(r"(\d+)(?: ?[-–] ?(\d+))?", named[-1]) for x in range(int(a), int(b or a) + 1)} if named else None
            own = v["at"] > place[0] + 5  # printed under one item, not above them all
            if place[k] < v["at"] <= place[k + 1] if own else n not in left_out and (of is None or n in of):
                votes.append(v)
        out.append({"number": n, "title": minutes.flat(" ".join(title)), "body": minutes.flat("\n".join(lines)), "votes": votes})
    return out


def measures(day, items, m):
    """The measures of one meeting: {word, n, title, body, votes, section}."""
    section = ""
    for i in items:
        for v in i["votes"]:
            v["motion"], v["kind"] = moved(v["before"], v["line"])
            if v["kind"] == "deny" and DENY_IS_IT.search(i["title"]):  # the item itself is a denial (of a claim): a yes agrees to it
                v["kind"] = "main"
    for i in items:
        here, section = section, (re.findall(r"^ {0,6}((?:ADDITIONAL )?BOARD MATTERS?|AGENDA ITEMS?|ACTIONS? FROM CLOSED SESSION)\s*$", i["raw"], re.M) or [section])[-1]
        if "ADMINISTRATIVE ITEMS" in i["title"].upper():
            if not i["votes"]:  # another item was heard while this one was open: the vote on it is printed under the next heading
                i["votes"] = [{**v, "at": 0} for j in items if i["number"] < j["number"] <= i["number"] + 2 for v in j["votes"] if "Administrative Items" in v["before"]]
            for a in admin(i):
                m["admin items"] += 1
                if a["votes"]:
                    yield {"word": "ADMIN", "n": a["number"], "title": a["title"], "body": a["body"], "votes": a["votes"], "section": "ADMIN", "ref": i["number"]}
                else:
                    m["admin items taken out of the common vote, with no vote of their own under it"] += 1
        elif not i["votes"]:
            m["items with no counted vote (consent, announcements, hearings with no decision)"] += 1
        elif NOT_A_MEASURE.search(i["title"]):
            m["items voted on that are no measure (closed session, recess, order of the day, another body's meeting)"] += 1
        else:
            yield {"word": "ITEM", "n": i["number"], "title": i["title"], "body": i["body"], "votes": i["votes"], "section": here, "ref": i["number"]}


def same_as(x):
    """What tells that an item put off is the one heard again later: the case it is about (the first its heading names), or else its heading."""
    case = CASE.search(re.sub(r"(?<=\w-) (?=\w)", "", x["title"]))
    plain = re.sub(r"\([^)]*\)|[^A-Z0-9 ]", " ", re.sub(r"^(?:(?:CONTINUATION OF THE |CONTINUED |DEFERRED )?(?:BOARD )?(?:PUBLIC HEARING|DECISION[- ]ONLY|DECISION)S? (?:ON|TO|FOR|REGARDING)? ?)+", "", title_of(x["title"]).upper()))
    return case[1] + " " + case[2] if case else " ".join(plain.split())


def brought_by(x):
    """(the member, those who joined them) for a Board Matter, which a member brings; ('', []) for what staff or an applicant brought."""
    if "BOARD MATTER" not in x["section"] or HONOR.search(x["title"]):
        return "", []
    who = "|".join(sorted(MEMBERS, key=len, reverse=True))
    first = re.match(r"(?:\([A-Za-z]+\) ?)*(?:Jointly with ((?:[^,.]|, (?=Supervisor|Chairman|and ))+), )?(?:Supervisor|Chairman|Vice-Chairman) (?:[A-Z]\. )?(" + who + r")\b(?! announced that)", x["body"])
    return (first[2], [n for n in re.findall(who, first[1] or "") if n != first[2]]) if first else ("", [])


def build():
    held = G.read_csv(RAW / "meetings.csv")
    G.DB.unlink(missing_ok=True)
    con, m = sqlite3.connect(G.DB), Counter()
    tables.fresh(con, tables.VOTES)
    put = lambda table, *row: con.execute(f"INSERT INTO {table} VALUES ({','.join('?' * len(row))})", row)
    years = sorted({r["date"][:4] for r in held})
    for y in years:
        put("session", y, f"{y} meetings", f"{y}-01-01", 1)
    since = {n: a for n, a, _ in minutes.SEATS}
    for k, (name, party, district) in MEMBERS.items():
        now = not next(b for n, _, b in minutes.SEATS if n == k)
        put("member", ID[k], G.PREFIX, BODY, slug(name), name, party, district, "", OFFICIAL if now else f"listed as present in the Clerk's summaries of {since[k][:4]} on")
        put("names", ID[k], "legislator", name, since[k], None, G.PREFIX, SOURCE)
    waiting, dropped, seen, words = {}, [], set(), {}
    later = {(r["date"], int(r["item"]), int(r["vote"] or 0)): f"{G.PREFIX}-{r['measure']}" for r in G.read_csv(Path(__file__).parent / "decided_later.csv")}

    def write(bid, v, word, stage, day, url):
        """One counted vote, in the measure's history, and with everyone's vote when the count and the names agree."""
        what = {"main": "Motion", "amendment": "Amendment", "substitute": "Substitute motion", "defer": "Motion to put it off", "deny": "Motion to deny", "hearing": "Motion on the hearing"}[v["kind"]]
        line = tidy(f"{what} {v['line']}" if not v["line"].endswith(",") else f"{what} {v['line'][:-1]}")[:600]
        if word == "ADMIN":
            line = line.replace("Motion ", "Motion on the administrative items ", 1)
        put("bill_history", bid, day, "B", line, "" if v["wrong"] else v["call"])
        if v["wrong"]:
            return
        n = Counter(v["votes"].values())
        # the minutes print one number, for the side that won, and name the other side: that side's names are its count
        failed, printed = v["word"] in ("failed", "defeated"), len(v["votes"]) if v["count"] == "unanimous" else minutes.NUMBER[v["count"]]
        put("roll_call", v["call"], bid, G.PREFIX, BODY, stage, line, day, n["Y"], n["N"], n["Y"] if failed else printed, printed if failed else n["N"], url, "", "",
            "" if stage == "final passage" else tidy(v["motion"])[:300], "", line, "")
        for who, vote in v["votes"].items():
            con.execute("INSERT OR IGNORE INTO member_vote VALUES (?,?,?,?,?)", (v["call"], ID[who], G.PREFIX, BODY, vote))

    for meeting in held:
        day, url = meeting["date"], meeting["summary"]
        year, md = day[:4], day[5:7] + day[8:]
        m["meetings"] += 1
        items = minutes.read(RAW / "raw" / f"{day}.pdf", day)
        m["numbered items"] += len(items)
        calls = 0
        for i in items:
            for v in i["votes"]:
                m["counted votes printed"] += 1
                calls += 1
                v["call"] = f"{G.PREFIX}-{year}-vote-{md}-{calls}"
                if v["wrong"]:
                    dropped.append([day, i["number"], title_of(i["title"]), v["wrong"], v["line"][:600], url])
        for x in measures(day, items, m):
            number, title = f"{x['word']}{md}-{x['n']}", tidy(title_of(x["title"]))
            label = f"{x['word']} {md}-{x['n']}" + ("" if year == years[-1] else f" ({year})")
            how, by = ended(x["votes"])
            last = by or x["votes"][-1]
            said = tidy(x["body"] if x["word"] == "ADMIN" or len(last["motion"]) < 60 else last["motion"])
            if HONOR.search(x["title"]) and x["word"] != "ADMIN":
                m["honors"] += 1
                put("honor", f"{G.PREFIX}-{year}-{number}", year, label, title, day, "agreed to" if how == "passed" else "", "", url)
                continue
            tag = same_as(x)
            bid = later.pop((day, x["n"], 0), None) if x["word"] == "ITEM" else None
            if bid:
                waiting = {k: b for k, b in waiting.items() if b != bid}
            else:
                bid = waiting.pop(tag, None)
            chief, joined = brought_by(x)
            if bid:
                m["items joined to one put off earlier"] += 1
                con.execute("UPDATE bill SET last_session = ?, summary = ?, lis_url = ? WHERE id = ?", (year, said[:900], url, bid))
            else:
                bid = f"{G.PREFIX}-{year}-{number}"
                assert bid not in seen, bid
                seen.add(bid)
                law = ORDINANCE.search(title) and ADOPTS.search(title) and not ADVERTISE.search(title) and x["word"] == "ITEM"
                put("bill", bid, G.PREFIX, BODY, year, number, title, url, number if year == years[-1] else f"{year}-{number}", "bill" if law else "resolution", label, year, day,
                    said[:900], "What the Clerk's summary says was moved" if x["word"] == "ITEM" else "The Clerk's summary of the item", ID.get(chief), MEMBERS[chief][0] if chief else "")
                put("names", bid, "bill", label, day, None, G.PREFIX, url)
                if chief:
                    put("bill_patron", bid, ID[chief], "chief patron")
                    for n in dict.fromkeys(joined):
                        put("bill_patron", bid, ID[n], "chief co-patron")
            put("bill_alias", year, number, bid)
            kind, = con.execute("SELECT kind FROM bill WHERE id = ?", (bid,)).fetchone()
            for v in x["votes"]:
                write(bid, v, x["word"], "final passage" if v["kind"] == "main" or v is by and v["kind"] == "substitute" else "floor", day, url)
            if how == "deferred":
                waiting[tag] = bid
            outcome = {"passed": "became law" if kind == "bill" else "agreed to", "failed": "defeated on the floor"}.get(how, "still pending" if year == years[-1] else "put off, not found again" if how == "deferred" else "")
            con.execute("INSERT OR REPLACE INTO outcome VALUES (?,?,?,?,?,?,?)", (bid, G.PREFIX, outcome, "B", "", day, tidy(last["line"])[:400]))
        for i in items:  # a hearing whose question was decided by one of the votes under another item, such as the yearly budget's
            for k, v in enumerate(i["votes"], 1):
                bid = later.pop((day, i["number"], k), None)
                if bid:
                    m["measures decided by a vote under another item"] += 1
                    waiting = {t: b for t, b in waiting.items() if b != bid}
                    kind, = con.execute("SELECT kind FROM bill WHERE id = ?", (bid,)).fetchone()
                    write(bid, v, "ITEM", "final passage", day, url)
                    con.execute("UPDATE bill SET summary = ?, last_session = ? WHERE id = ?", (tidy(v["motion"])[:900], year, bid))
                    con.execute("INSERT OR REPLACE INTO outcome VALUES (?,?,?,?,?,?,?)", (bid, G.PREFIX, "became law" if kind == "bill" else "agreed to", "B", "", day, tidy(v["line"])[:400]))
    assert not later, later
    con.execute("UPDATE outcome SET outcome = 'stricken from the docket', outcome_raw = 'This item was withdrawn.', date_raw = '2020-06-09' WHERE bill_id = ?", (f"{G.PREFIX}-2020-ITEM0512-5",))  # item 8 of that day
    for k, v in (("session", f"{years[0]} to {years[-1]} meetings"), ("retrieved", "2026-12-25"), ("source_name", "Clerk of the Board of Supervisors"), ("source_url", SOURCE)):
        put("meta", k, v)
    con.commit()
    m["votes dropped: the printed count and the names disagree"] = len(dropped)
    m["votes loaded"], = con.execute("SELECT COUNT(DISTINCT id) FROM roll_call").fetchone()
    m["measures"], = con.execute("SELECT COUNT(*) FROM bill").fetchone()
    for o, n in con.execute("SELECT outcome, COUNT(*) FROM outcome GROUP BY 1"):
        m[f"outcome: {o or 'not found by us'}"] = n
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "dropped.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([["date", "item", "title", "why", "line", "summary"], *dropped])
    (OUT / "measurements.json").write_text(json.dumps(m, indent=1) + "\n")
    print(json.dumps(m, indent=1))


assert title_of("3:30 P.M. - PUBLIC HEARING ON RZ 2020-SU-001 (SULLY DISTRICT) (4:02 p.m.)") == "PUBLIC HEARING ON RZ 2020-SU-001 (SULLY DISTRICT)" and title_of("A-2 – APPROVAL OF X") == "APPROVAL OF X"
assert moved("Supervisor Smith moved that the Board defer the public hearing. Supervisor Lusk seconded the motion and it ", "")[1] == "defer"
assert moved("Supervisor Smith moved approval of X. Supervisor Lusk seconded the motion. Supervisor Herrity moved to amend the motion to Y. The question was called on the main motion and it ", "") == ("Supervisor Smith moved approval of X.", "main")

if __name__ == "__main__":
    build()
