"""The Maryland General Assembly's bills, votes, members and committees, read into the standard tables (build/tables.py, VOTES).

A session is loaded only when fetch/legislature.py has all of it (raw/<year>/complete.json), so no page ever shows part of one. Bills and sponsors
come from the open data and the bill pages, every vote from its own sheet. A sheet whose names do not add up to the counts it prints is left out and
listed in data/samples/24_md_votes/raw/problems.json. Traps: ../record.md."""
import collections, concurrent.futures as cf, datetime, gzip, html, json, re, sqlite3, subprocess, sys, unicodedata, urllib.parse
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(W / "build"), str(W / "raters"), str(Path(__file__).parent)]
import government as G, load_elections as E, tables  # noqa: E402

RAW, OPEN = W / "data/samples/24_md_votes/raw", W / "data/samples/20_md_mga/raw"
SITE = "https://mgaleg.maryland.gov"
HOUSE, SENATE = G.BODIES
PARTY = {"Democrat": "D", "Republican": "R"}
plain = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("'", "").replace("-", " ").strip()


# ---- the bill page ------------------------------------------------------------------------------------------


def read_page(path):
    return gzip.decompress(path.read_bytes()).decode("utf-8", "replace") if path.stat().st_size else ""


def history(page):
    """[(chamber, day, line, address of the vote sheet or '')], in the page's order; the lines that only link a text are left out."""
    i, out = page.find('id="detailsHistoryMobile"'), []
    for row in re.findall(r'<dl class="row">(.*?)</dl>', page[i:page.find("</table>", i)], re.S) if i >= 0 else ():
        f = {k.strip(): v for k, v in re.findall(r"<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", row, re.S)}
        line = re.sub(r" ?\{ ?(?=\d)", " ", G.clean(f.get("Action", "")))
        if line and not line.startswith(("Text - ", "Governor's Veto Letter")):
            sheet = re.search(r'href="(/\w+/votes[^"]*\.pdf)"', html.unescape(f["Action"]))
            out.append((G.clean(f.get("Chamber", "")), G.clean(f.get("Calendar Date", "")), line, sheet[1] if sheet else ""))
    return out


FINAL = re.compile(r"^(Third Readings? |Overridden|Override|Veto (Overridden|Sustained)|Motion .*(override|veto)|(House|Senate) Concur|Conference Committee Report)", re.I)


def stage_of(line):
    """Whether the chamber voted on the whole measure (its last reading, agreeing to the other house's changes, a conference report, a veto) or on something else."""
    return "final passage" if FINAL.match(line) else "floor"


UNDONE = ("defeated on the floor", "died in committee", "withdrawn by its patron")


def outcome_of(lines, resolution):
    """(outcome, chamber, place, day, the line that decided it), from the whole history: the open data's status is only its last line. Every session loaded is over."""
    end, last, where, sent, passed, talks = ("", "", "", "", ""), None, "", "", set(), False
    for chamber, day, line, _ in lines:
        at, here = {"House": "H", "Senate": "S"}.get(chamber, ""), None
        if m := re.match(r"(First Reading|Referred|Rereferred to|Recommitted to) (.+)", line):
            where, sent = "committee", m[2]
        elif "Report by" in line or line.startswith("Second Reading Passed"):
            where = "floor"
        if m := re.match(r"Unfavorable Report by (.+)", line):
            here = ("died in committee", at, m[1])
        elif line.startswith("Withdrawn by Sponsor"):
            here = ("withdrawn by its patron", at, "")
        elif re.match(r"(Second|Third) Readings? (Failed|Rejected)", line):
            here = ("defeated on the floor", at, "")
        elif re.match(r"Third Readings? Passed", line):
            passed.add(at)
            end = ("", "", "", "", "") if end[0] in UNDONE else end  # taken up again
        elif re.search(r"Refuses Concur|Conference Committee Appointed|Refuses Recede", line):
            talks = True
        elif re.search(r"\bVetoed\b", line):
            here = ("vetoed", "G", "")
        elif re.search(r"^(Approved by the Governor|Enacted under|Became law|Signed by the|Chapter )|Joint Resolution \d+", line, re.I):
            here = ("agreed to" if resolution else "became law", "G" if "Governor" in line else "", "")
        end = (*here, day, line) if here else end
        last = (at, day, line)
    if end[0] or not last:
        return end
    if passed == {"H", "S"}:  # the second house changed it, and the session ended before the first agreed or a conference did
        return ("died in conference" if talks else "died without a final vote", "", "", last[1], last[2])
    return ("died without a final vote" if where == "floor" else "died in committee", last[0], sent if where == "committee" else "", last[1], last[2])


_h = lambda *lines: [({"H": "House", "S": "Senate"}.get(x[0], "Post Passage"), "1/1/2026", x[2:], "") for x in lines]
assert outcome_of(_h("H First Reading Health", "H Hearing"), False)[:3] == ("died in committee", "H", "Health")
assert outcome_of(_h("H First Reading Health", "H Third Reading Passed (9-1)", "S Third Reading Passed (9-1)", "P Vetoed by the Governor (Policy)", "H Overridden (9-1)", "H Became law per Maryland Constitution, Chapter 2"), False)[0] == "became law"
assert outcome_of(_h("H First Reading Health", "H Unfavorable Report by Health"), False)[0] == "died in committee"
assert outcome_of(_h("H Third Reading Passed (9-1)", "S Referred Finance"), False)[:3] == ("died in committee", "S", "Finance")
assert stage_of("Third Reading Passed (9-1)") == stage_of("Overridden (98-37)") == "final passage"
assert stage_of("Floor Amendment 1/1 (Delegate Fair) Rejected (1-9)") == "floor" == stage_of("Motion Recommit to Committee (Delegate Metzgar) Rejected (3-9)")


# ---- the vote sheets ----------------------------------------------------------------------------------------


def sheet_file(address):
    return RAW / "sheet" / address.strip("/").lower().replace("/", "_")


def text_of(path):
    """A sheet's text with its columns kept, read once by pdftotext."""
    to = path.with_suffix(".txt")
    if not to.exists():
        to.write_bytes(subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, check=True).stdout if path.stat().st_size else b"")
    return to.read_text(encoding="utf-8", errors="replace").replace("\f", "\n")


LISTS = {"Voting Yea": "Y", "Voting Nay": "N", "Not Voting": "X", "Excused from Voting": "X", "Excused (Absent)": "X"}


def floor_sheet(text):
    """{'day', 'cast': {name as printed: vote}, 'printed': (yeas, nays)}, or None when the names do not add up to every printed count."""
    day, cast, printed, now = re.search(r"Calendar Date: (\w+ \d+, \d{4})", text), {}, {}, None
    for line in text.splitlines():
        if m := re.match(r"\s*(Voting Yea|Voting Nay|Not Voting|Excused from Voting|Excused \(Absent\)) - (\d+)\s*$", line):
            now, printed[m[1]] = m[1], int(m[2])
        elif now and line.strip() and not re.match(r"\s*(- )?COPY -|\s*(\* Indicates|SEQ NO|Presiding|Maryland House|Senate of Maryland|\d{4} )", line):
            for name in re.split(r"\s{2,}", line.strip()):
                cast.setdefault(name.strip("* "), []).append(now)
    got = collections.Counter(k for ks in cast.values() for k in ks)
    if not day or len(printed) != 5 or any(got[k] != n for k, n in printed.items()) or any(len(v) > 1 for v in cast.values()):
        return None
    return {"day": datetime.datetime.strptime(day[1], "%b %d, %Y").strftime("%Y-%m-%d"), "cast": {n: LISTS[v[0]] for n, v in cast.items()}, "printed": (printed["Voting Yea"], printed["Voting Nay"])}


COLUMNS = {"Yea": "Y", "Nay": "N", "Abstain": "A", "Excused": "X", "Absent": "X"}


def committee_sheet(text):
    """{'day', 'action', 'cast', 'printed', 'names': everyone listed}, or None when the marks do not add up to the printed totals. The chair usually has no mark."""
    lines = text.splitlines()
    head = next((l for l in lines if re.search(r"\bYea\b.*\bNay\b.*\bAbstain\b", l)), None)
    totals = next((re.findall(r"\d+", l) for l in lines if re.match(r"\s*Totals\b", l)), [])
    day, action = re.search(r"Vote Date:\s*(\d+/\d+/\d{4})", text), re.search(r"Final Action:\s*(\S.*)", text)
    if not head or len(totals) != 5 or not day:
        return None
    at = {k: head.index(k) + len(k) / 2 for k in COLUMNS}
    cast, names, got = {}, [], collections.Counter()
    for l in lines[lines.index(head) + 1:]:
        if re.match(r"\s*Totals\b", l):
            break
        if m := re.match(r"\s*([A-Z][^✓,]*,\s*[A-Z][\w. ]*?\.?)(?:, (?:Vice )?Chair|, Vice)?(?=\s{2,}|\s*$|\s*✓)", l):
            names.append(m[1])
        if "✓" in l:  # on the line of its name, or under it where "Vice Chair" takes two lines
            if not names or names[-1] in cast:
                return None
            col = min(at, key=lambda k: abs(at[k] - l.index("✓")))
            cast[names[-1]] = COLUMNS[col]
            got[col] += 1
    if [got[k] for k in COLUMNS] != [int(x) for x in totals] or len(set(names)) != len(names):
        return None
    return {"day": G.iso(day[1]), "action": action[1].strip() if action else "", "cast": cast, "printed": (got["Yea"], got["Nay"]), "names": names}


def call_id(address):
    """/2025S1/votes/House/0030.pdf -> md-2025S1-vote-H30; /2026RS/votes_comm/hb0003_app.pdf -> md-2026-vote-HB3app."""
    session, kind, *rest = address.strip("/").removesuffix(".pdf").split("/")
    ref = rest[0][0].upper() + str(int(re.sub(r"\D", "", rest[1]))) + re.sub(r"\d", "", rest[1]) if kind == "votes" else re.sub(r"^([a-z]+)0*(\d+)", lambda m: m[1].upper() + m[2], rest[0].lower())
    return f"{G.PREFIX}-{session.upper().removesuffix('RS')}-vote-{re.sub(r'[^A-Za-z0-9]', '', ref)}"


assert call_id("/2025S1/votes/House/0030.pdf") == "md-2025S1-vote-H30" and call_id("/2026RS/votes_comm/hb0013_w&m.pdf") == "md-2026-vote-HB13wm"


# ---- people -------------------------------------------------------------------------------------------------


def member_page(page):
    """(title, name, district, party) on a member's page for one session, or None. Someone who left during a session has a page for it with no district and no party."""
    t = G.clean(re.sub(r"(?s)<(script|style).*?</\1>", "", page))
    who = re.search(r"Members - (Delegate|Senator) (.+?) Legislative Services", t)
    seat = who and re.search(re.escape(who[2]) + r" District (\d+[ABC]?)\b.*?\bParty (\w+)", t)
    return (who[1], who[2].strip(), *((seat[1], seat[2]) if seat else ("", ""))) if who else None


SUFFIX = re.compile(r",? (Jr|Sr|II|III|IV)\.?$")


class Roster:
    """Who a name on a sheet is: the one member of that house in that session with that last name, and that initial where the sheet gives one."""

    def __init__(self, people, gone=()):  # [(slug, full name, last names as printed elsewhere)]; gone: slugs of those who left during the session
        self.of, self.gone, self.all = collections.defaultdict(set), set(gone), {slug for slug, *_ in people} - set(gone)
        for slug, full, lasts in people:
            for last in {plain(x) for x in lasts} | {plain(SUFFIX.sub("", full).split()[-1])}:
                self.of[last].add((slug, plain(full)))

    def find(self, name):
        last, _, initial = name.partition(",")
        hits, initials = self.of.get(plain(SUFFIX.sub("", last)), set()), plain(initial)[:1]
        if initials and len(hits) > 1:
            hits = {h for h in hits if h[1][:1] == initials} or {h for h in hits if any(w[:1] == initials for w in h[1].split()[1:-1])}
        elif len(hits) > 1:  # a sheet prints a last name alone only while one person of that name sits
            hits = {h for h in hits if h[0] not in self.gone}
        return next(iter(hits))[0] if len(hits) == 1 else None


_r = Roster([("jones", "Adrienne A. Jones", {"Jones"}), ("jones01", "Dana Jones", {"Jones"}), ("pena", "Joseline A. Peña-Melnyk", {"Pena-Melnyk"})])
assert _r.find("Jones, A.") == "jones" and _r.find("Jones, D.") == "jones01" and _r.find("Pena-Melnyk") == "pena" and _r.find("Jones") is None
assert Roster([("a", "Jazz Lewis", ()), ("b", "Robbyn Lewis", ())], {"a"}).find("Lewis") == "b"


# ---- the load -----------------------------------------------------------------------------------------------

TITLED = {HOUSE: [("2019-05-01", "jones"), ("2025-12-16", "pena")], SENATE: [("2020-01-08", "ferguson")]}  # who "Speaker" and "Mr. President" are on a sheet, from which day; a sheet that also prints their own name is refused
MOTION = {"FAV": "report", "FWA": "report", "UNF": "kill"}  # a sheet's own code for what was voted on; WDR (withdrawn), RRF (sent to another committee) and the like move the bill nowhere
MANUAL = {"2023": "2023-01-11", "2024": "2024-01-10", "2025": "2025-01-08", "2026": "2026-01-14", "2025S1": "2025-12-16", "2026S1": "2026-08-03"}  # first day; https://mgaleg.maryland.gov/mgawebsite/Legislation/Details/hb0128?ys=2025RS and the open data's first readings


def sessions():
    """The years all of whose files are here, newest first."""
    return sorted((p.parent.name for p in RAW.glob("*/complete.json")), reverse=True)


def byline(page):
    """(who introduced it, as the page says; [slug of each member named, in order])."""
    m = re.search(r"Sponsored by</dt>\s*<dd[^>]*>(.*?)</dd>", page, re.S)
    raw = re.sub(r"<!--.*?-->", "", m[1], flags=re.S) if m else ""
    return re.sub(r"^(Delegate|Senator)s? ", "", G.clean(raw)).replace(" ,", ",").replace(" )", ")").replace("( ", "("), [urllib.parse.unquote(s).lower() for s in re.findall(r'Members/Details/([^"?]+)\?', raw)]


def bills_of(year):
    """Every bill of a year: (session, open data record, its page)."""
    for session, name in ((year, f"legislation_{year}.json"), (year + "S1", f"legislation_{year}s1.json")):
        for b in json.loads((OPEN / name).read_text(encoding="utf-8-sig")) if (OPEN / name).exists() else ():
            yield session, b, read_page(RAW / year / "bill" / f"{b['BillNumber'].lower()}{'_s1' if session != year else ''}.html.gz")


# Constitutional amendments passed in the years loaded and what voters decided, by the chapters of the bill and its twin in the other house
DECIDED = {("2023", "244"): "2024_1", ("2023", "245"): "2024_1", ("2026", "155"): "2026_1", ("2026", "156"): "2026_1", ("2026", "878"): "2026_2", ("2026S1", "881"): "2026_3"}
VOTERS = {"2024_1": "2024-11-05", "2026_1": "2026-11-03", "2026_2": "2026-11-03", "2026_3": "2026-11-03"}  # all four approved: elections.maryland.gov, gen_qresults_<year>_<question>.html


def by_voters(session, end, lines):
    """How an amendment to the constitution ended: law only once voters approved it; '' when we found no vote on it."""
    chapter = next((m[1] for _, _, l, _ in lines if "constitutional referendum" in l and (m := re.search(r"Chapter (\d+)", l))), None)
    if not chapter:
        return end
    if q := DECIDED.get((session, chapter)):
        return ("became law", "", "", VOTERS[q], f"Approved by the voters as Question {q[-1]} of {q[:4]}")
    return ("", "", "", end[3], end[4])


assert by_voters("2025", ("became law", "", "", "", "x"), [("", "", "enactment subject to constitutional referendum - Chapter 848", "")])[0] == ""


def build():
    years, notes = sessions(), collections.Counter()
    assert years, "no session is complete: fetch/legislature.py is still running"
    problems = {"sheets left out": [], "names left out": collections.Counter()}
    data = {y: [(s, b, p, history(p), byline(p)) for s, b, p in bills_of(y)] for y in years}
    calls = {sh for y in years for *_, h, _ in data[y] for *_, sh in h if sh}
    with cf.ThreadPoolExecutor(12) as pool:
        text = dict(zip(calls, pool.map(lambda a: text_of(sheet_file(a)), calls)))
    sheet = {a: (committee_sheet if "/votes_comm/" in a else floor_sheet)(t) for a, t in text.items()}
    problems["sheets left out"] = sorted(a for a, s in sheet.items() if not s)

    G.DB.unlink(missing_ok=True)
    con = sqlite3.connect(G.DB)
    tables.fresh(con, tables.VOTES)
    put = lambda table, *row: con.execute(f"INSERT INTO {table} VALUES ({','.join('?' * len(row))})", row)
    mid = lambda slug: f"{G.PREFIX}-member-{re.sub(r'[^a-z0-9]+', '-', slug)}"

    # ---- members: today's official list, and the page of everyone else who sponsored a bill in a session loaded
    today = {urllib.parse.unquote(s).lower(): G.clean(n) for f in ("members_h.html", "members_s.html") for s, n in re.findall(r'<a href="/mgawebsite/Members/Details/([^"?]+)">([^<]+)</a>', (OPEN / f).read_text(encoding="utf-8"))}
    rosters, newest = {}, {}
    for y in sorted(years):
        printed = collections.defaultdict(set)  # last names as bylines print them: "White Holland", "Pena-Melnyk"
        for *_, p, _, _ in data[y]:
            for s, n in re.findall(r'Members/Details/([^"?]+)\?ys[^>]*>([^<]+)<', p):
                printed[urllib.parse.unquote(s).lower()].add(re.sub(r"^(?:[A-Z]\. ?)+", "", html.unescape(n)))
        people, gone = collections.defaultdict(list), set()
        for path in (RAW / y / "member").glob("*.html.gz"):
            slug = urllib.parse.unquote(path.name.removesuffix(".html.gz"))
            if not (m := member_page(read_page(path))):
                notes["member pages not read"] += 1
                continue
            body, last = {"Delegate": HOUSE, "Senator": SENATE}[m[0]], today.get(slug, "").split(",")[0]
            people[body].append((slug, m[1], printed[slug] | ({last} if last else set())))
            gone |= set() if m[2] else {slug}
            before = newest.get(slug, ("",) * 5)
            newest[slug] = (body, m[1], m[2] or before[2], m[3] or before[3], y)  # who left during a session: the seat of the one before
        rosters[y] = {b: Roster(x, gone) for b, x in people.items()}
    anyone = {b: Roster([(s, n[1], set()) for s, n in newest.items() if n[0] == b]) for b in G.BODIES}
    ids, elected = {}, [x for x in E.ballot() if x["cycle"] == "2022-11" and x["office"] in ("Delegate", "Senator") and any(w for _, w in x["won"])]
    for slug, (body, name, district, party, y) in sorted(newest.items()):
        if not party:  # left before the first session loaded was over, so no page states a seat: the 2022 result does
            hits = [x for x in elected if E.L.name_rule(name, x["name"])]
            here = [x for x in hits if G.body_of(x["office"]) == body]
            party = {"D": "Democrat", "R": "Republican"}.get(hits[0]["party"], "") if len(hits) == 1 else ""
            district = here[0]["district"] if len(here) == 1 else ""
        url = f"{SITE}/mgawebsite/Members/Details/{urllib.parse.quote(slug)}"
        ids[slug] = E.L.KEPT.get(mid(slug), mid(slug))
        if ids[slug] != mid(slug):  # the ledger joined it to another, usually the seat they moved to: one member, whose votes keep the house they were cast in
            continue
        put("member", ids[slug], G.PREFIX, body, slug, name, PARTY.get(party, ""), district, party,
            f"official member list, {SITE}/mgawebsite/Members/Index/{'house' if body == HOUSE else 'senate'} (retrieved 2026-12-25)" if slug in today else f"their page for the {y} session, {url}?ys={y}RS")
        put("names", ids[slug], "legislator", name, f"{y}-01-01", None, G.PREFIX, url)
    missing = sorted(set(today) - set(ids))
    assert not missing, f"on today's list, with no page read: {missing}"

    def who(name, body, year, day):
        """The member a sheet's name is."""
        if name in ("Speaker", "Mr. President", "Madam President", "President"):
            return next(s for d, s in reversed(TITLED[body]) if d <= day)
        return (rosters[year][body].find(name) or next((s for y in years if (s := rosters[y][body].find(name))), None) or anyone[body].find(name)
                or next((s for b in G.BODIES if b != body and (s := rosters[year][b].find(name))), None))  # who changed house during the year has a page for one of them only

    # ---- committees: a code from the links, a name and a house from the open data
    code, house = {}, {}
    for y in sorted(years):
        for s, b, p, *_ in data[y]:
            first = HOUSE if b["BillNumber"][0] == "H" else SENATE
            for where, body in (("Origin", first), ("Opposite", SENATE if first == HOUSE else HOUSE)):
                for rank in ("Primary", "Secondary"):
                    if n := b[f"Committee{rank}{where}"].strip():
                        house.setdefault(n, body)
            for c, n in re.findall(r'Committees/Details\?cmte=([^&"]+)&[^>]*>([^<]+)</a>', p):
                code[G.clean(n)] = urllib.parse.unquote(html.unescape(c)).lower()
    committee = {n: f"{G.PREFIX}-committee-{re.sub(r'[^a-z0-9]', '', code[n])}" for n in house if n in code}
    problems["committees with no code"] = sorted(set(house) - set(code))
    made = set()
    for n, cid in reversed(committee.items()):  # the newest name of a committee that kept its code
        if cid not in made:
            made.add(cid)
            put("committee", cid, G.PREFIX, house[n], "", code[n], n, f"{SITE}/mgawebsite/Committees/Details?cmte={urllib.parse.quote(code[n])}")
    longest = sorted(committee, key=len, reverse=True)

    def named(line, body):
        """The committees of one house a history line names; one name can hold another."""
        found = []
        for n in longest:
            if house[n] == body and n in line:
                found.append((line.index(n), committee[n]))
                line = line.replace(n, " " * len(n))
        return [c for _, c in sorted(found)]

    for s in sorted({*(s for y in years for s, *_ in data[y]), *(call_id(a).split("-")[1] for a in calls)}):
        put("session", s, f"{s[:4]} {'Special' if 'S' in s else 'Regular'} Session", MANUAL[s], 1)

    # ---- bills, their history and their votes
    voted, seats = set(), set()
    for y in years:
        for s, b, page, lines, (by, slugs) in data[y]:
            number = re.sub(r"^([A-Z]+)0*", r"\1", b["BillNumber"])
            letters, digits = re.match(r"([A-Z]+)(\d+)", number).groups()
            bid, now = f"{G.PREFIX}-{s}-{number}", y == years[0]
            key, label = (number, f"{letters} {digits}") if now else (f"{y}-{number}", f"{letters} {digits} ({y})")
            first, resolution = HOUSE if letters[0] == "H" else SENATE, letters not in ("HB", "SB")
            url = f"{SITE}/mgawebsite/Legislation/Details/{b['BillNumber'].lower()}?ys={s if s != y else y + 'RS'}"
            slugs = [x for x in dict.fromkeys(slugs) if x in ids]
            chief = slugs[0] if slugs and "(By Request" not in by and " Delegation" not in by.split(",")[0] else None
            lines = [(c, G.iso(d) or (sheet[a] or {}).get("day", "") if a or d else "", l, a) for c, d, l, a in lines]
            introduced = (b["FirstReadingDateHouseOfOrigin"] or next((d for _, d, *_ in lines if d), ""))[:10]
            put("bill", bid, G.PREFIX, first, s, number, b["Title"], url, key, "resolution" if resolution else "bill", label, s, introduced, b["Synopsis"], "Synopsis", ids.get(chief), newest[chief][1] if chief else by)
            put("names", bid, "bill", label, introduced or MANUAL[s], None, G.PREFIX, url)
            put("bill_alias", s, number, bid)
            for x in slugs:
                put("bill_patron", bid, ids[x], "chief patron" if x == chief else "co-patron")
            for chamber, day, line, address in lines:
                body = {"House": HOUSE, "Senate": SENATE}.get(chamber) or (HOUSE if line.startswith("Vote - House") else SENATE if line.startswith("Vote - Senate") else "")
                letter = next((x["letter"] for x in G.NAMES["bodies"] if x["name"] == body), "G" if "Governor" in line or line.startswith("Enacted under") else "")
                rid = call_id(address) if address else ""
                put("bill_history", bid, day, letter, line, rid)
                if body and re.match(r"First Reading|Referred|Rereferred", line):
                    for c in named(line, body):
                        put("bill_committee", bid, c, day, line)
                got = sheet.get(address)
                if not got:
                    continue
                small = "/votes_comm/" in address
                where = re.sub(r"^Vote - \w+ - Committee - ", "", line) if small else ""
                cast, found = {}, {n: who(n, body, y, got["day"]) for n in got["cast"]}
                for n in found:
                    if "," not in n and list(found.values()).count(found[n]) > 1 and re.search(r"Speaker|President", n):  # somebody else presided: the one member the sheet does not name
                        absent = rosters[y][body].all - set(found.values())
                        found[n] = next(iter(absent)) if len(absent) == 1 else None
                        notes["roll calls somebody else presided over"] += rid not in voted
                for n, v in got["cast"].items():
                    if slug := found[n]:
                        cast[slug] = v
                    else:
                        problems["names left out"][f"{n} ({body}, {y})"] += rid not in voted
                if len(cast) < len(got["cast"]):
                    notes["roll calls with a name we could not place"] += rid not in voted
                yes, no = (list(cast.values()).count(v) for v in "YN")
                stage = "committee" if small else stage_of(line)
                con.execute(f"INSERT OR IGNORE INTO roll_call VALUES ({','.join('?' * 18)})", (rid, bid, G.PREFIX, body, stage, line, got["day"], yes, no, *got["printed"], SITE + urllib.parse.quote(address), where,
                            MOTION.get(got["action"], "other") if small else "", got["action"] if small else "" if stage == "final passage" else line, "", line, ""))
                if small and where in committee:
                    seats |= {(committee[where], ids[x], y) for n in got["names"] if (x := who(n, body, y, got["day"]))}
                if rid not in voted:
                    voted.add(rid)
                    for slug, v in cast.items():
                        put("member_vote", rid, ids[slug], G.PREFIX, body, v)
            put("outcome", bid, G.PREFIX, *by_voters(s, outcome_of(lines, resolution), lines))
    for c, m, y in sorted(seats):
        put("committee_seat", c, m, y, "listed on the committee's vote sheets of the session")
    for k, v in (("session", f"{years[-1]} to {years[0]} sessions" if len(years) > 1 else f"{years[0]} session"), ("retrieved", "2026-12-25"), ("source_name", "Maryland General Assembly"), ("source_url", "https://mgaleg.maryland.gov/mgawebsite/Legislation/Index")):
        put("meta", k, v)
    con.commit()
    problems["names left out"] = dict(problems["names left out"].most_common())
    (RAW / "problems.json").write_text(json.dumps(problems, indent=1, ensure_ascii=False))
    print("sessions", *years, dict(notes), {k: len(v) for k, v in problems.items()})


if __name__ == "__main__":
    build()
