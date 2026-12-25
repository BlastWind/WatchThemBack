"""The Virginia legislature's bulk files (LIS), any session read into one shape: 2026's. The files are untrusted data, read with
the csv module only. What differs from session to session, and is evened out here: two addresses with two encodings, a misspelled
column, three date styles, bill numbers padded with zeros, members written "Last, First", and how a committee vote's id is built."""
import csv, functools, re
from pathlib import Path

W = Path(__file__).resolve().parents[3]
DIR = W / "data/samples/14_lis_sessions"
SessionCode = str
NOW: SessionCode = "20261"  # the latest regular session: its bills go by their number alone, any other's carry the year
SESSIONS: dict[SessionCode, str] = {"20231": "2023 regular session", "20241": "2024 regular session", "20242": "2024 special session", "20251": "2025 regular session",
                                    "20261": "2026 regular session", "20262": "2026 special session"}
START: dict[SessionCode, str] = {"20231": "2023-01-11", "20241": "2024-01-10", "20242": "2024-05-13", "20251": "2025-01-08", "20261": "2026-01-14", "20262": "2026-04-23"}
SOURCE = {s: "https://legacylis.virginia.gov/SiteInformation/csv/231/" if s == "20231" else f"https://lis.blob.core.windows.net/lisfiles/{s}/" for s in SESSIONS}
RENAMED = {"COMMITTE_NUMBER": "COMMITTEE_NUMBER"}


def number(b):
    """'HB0019', 'HB 19' -> 'HB19'; '' when it is not a bill number."""
    m = re.match(r"([A-Z]+)\s*0*(\d+)", (b or "").strip().upper())
    return m.group(1) + m.group(2) if m else ""


def date(d):
    """'01/03/22', '2023-11-20T00:00:00' or '1/3/2022' -> '1/3/2022'; anything else unchanged."""
    d = (d or "").strip()
    if m := re.match(r"(\d{4})-(\d\d)-(\d\d)", d):
        return f"{int(m[2])}/{int(m[3])}/{m[1]}"
    if m := re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d\d|\d{4})", d):
        return f"{int(m[1])}/{int(m[2])}/{m[3] if len(m[3]) == 4 else '20' + m[3]}"
    return d


def person(name):
    """'Ware, R. Lee, Jr.' -> 'R. Lee Ware, Jr.'; a name already in order is unchanged."""
    name = re.sub(r'\.?"([^",]+),"', r'. "\1",', name)  # 2023 writes 'Fowler, Hyland F."Buddy," Jr.'
    parts = [p.strip() for p in re.sub(r"\s+", " ", name).strip().split(",")]
    if len(parts) == 1 or re.fullmatch(r"(Jr|Sr|I{1,3}|IV)\.?", parts[1]):
        return ", ".join(parts)
    return f"{parts[1]} {parts[0]}" + "".join(f", {p}" for p in parts[2:])


assert number("HB0019") == number("HB 19") == "HB19" and date("01/03/22") == date("2022-01-03T00:00:00") == "1/3/2022"
assert person("Ware, R. Lee, Jr.   ") == "R. Lee Ware, Jr." and person("Jeion A. Ward  ") == "Jeion A. Ward" and person("R. Lee Ware, Jr.") == "R. Lee Ware, Jr." and person('Fowler, Hyland F."Buddy," Jr. ') == 'Hyland F. "Buddy" Fowler, Jr.'


ROW = re.compile(r'^("[A-Z]+\d+ *","[^"\n]*","[^"\n]*",")(.*?)"[ \t]*(?=\n"[A-Z]+\d+ *","[^"\n]*","[^"\n]*","|\s*\Z)', re.M | re.S)


def quoted(text):
    """A Summaries.csv whose texts hold bare quotes (2024 regular session), with those doubled as csv wants them: read as it is, a text ends at its first comma."""
    return ROW.sub(lambda m: m[1] + m[2].replace('"', '""') + '"', text) if re.search(r'<p class="sumtext"', text) else text


_cut = '"SUM_BILNO","A","B","T"\n"HB1","HB1S ","KIND","<p class="sumtext">One, "two",\nthree."\n"HB2","HB2S ","KIND","<p class="sumtext">Four."\n'
assert [r[3] for r in csv.reader(quoted(_cut).splitlines(keepends=True))] == ["T", '<p class="sumtext">One, "two",\nthree.', '<p class="sumtext">Four.']


def _open(session, name):
    path = DIR / session / name
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = path.read_text(encoding="cp1252", errors="replace")
    return (quoted(text.replace("\r\n", "\n")) if name == "Summaries.csv" else text).splitlines(keepends=True)


@functools.cache
def rows(session, name):
    """One file as dicts, with 2026's column names, blank for a missing value, and dates in one style."""
    rd = csv.reader(_open(session, name), skipinitialspace=True)
    head = [RENAMED.get(c.strip(), c.strip()) for c in next(rd)]
    dated = {i for i, c in enumerate(head) if "date" in c.lower()}
    return [{c: date(r[i]) if i in dated else r[i] if i < len(r) else "" for i, c in enumerate(head)} for r in rd if r]


# In 2023 the Speaker's floor votes are filed under H0000: it is on all 1,414 of them, and Speaker C. Todd Gilbert, H0181, is on none.
SPEAKER_2023 = "H0181"


@functools.cache
def votes(session):
    """{vote id: [(member id, 'Y' | 'N' | 'A' | 'X')]} for every roll call with names. Some ids are listed without any."""
    return {r[0].strip(): [(SPEAKER_2023 if m.strip() == "H0000" else m.strip(), v.strip()) for m, v in zip(r[1::2], r[2::2]) if m.strip()] for r in csv.reader(_open(session, "Vote.csv")) if len(r) > 1 and r[1].strip()}


# 2023 and 2024 write H01V0041 (committee 1) and H0101V0020 (its subcommittee 1). Since 2025 it is H1V..., H14003V...: the
# committee's number not padded, the subcommittee's three digits.
_PADDED, _PLAIN = re.compile(r"([HS])(\d\d)(\d\d)?[VC]\d+"), re.compile(r"([HS])(\d{1,2})(\d{3})?[VC]\d+")


def committee_of(session, ref):
    """(chamber letter, committee number, subcommittee '001' or '') of a committee's roll call; None for any other id."""
    m = (_PADDED if session < "20250" else _PLAIN).fullmatch(ref)
    return (m[1], int(m[2]), f"{int(m[3]):03d}" if m[3] else "") if m else None


assert committee_of("20231", "H0801V0003") == ("H", 8, "001") and committee_of("20231", "S03V0224") == ("S", 3, "") and committee_of("20261", "H14003V2610048") == ("H", 14, "003")


def label(session, n):
    """How a bill is named on every page: 'HB 19' in the latest regular session, 'HB 19 (2025)' in any other. A special
    session numbers its bills from 5001 or 6001, so number and year name one bill."""
    m = re.match(r"([A-Z]+)(\d+)", n)
    return f"{m[1]} {m[2]}" + ("" if session == NOW else f" ({session[:4]})")


def key(shown):
    """The name in file names and addresses: 'HB 19 (2025)' -> '2025-HB19', 'HB 19' -> 'HB19'."""
    m = re.fullmatch(r"([A-Z]+) (\d+)(?: \((\d{4})\))?", shown)
    return (m[3] + "-" if m[3] else "") + m[1] + m[2]


assert key(label("20251", "HB19")) == "2025-HB19" and key(label("20261", "HB19")) == "HB19"


# ---- every bill once, across the files ----
# A bill can be in two files: a two-year term numbers its bills once, so the second year's file repeats what was carried over (with
# its whole history), and a special session repeats what it took up again. Its id keeps the session it was introduced in.
FILES = [s for s in SESSIONS]
SAME_TERM = {"20242": "20241", "20251": "20241", "20262": "20261"}
FILED_BEFORE = "20221"  # the 2023 file holds bills of 2022 that were carried over; 2022's own file is not published
CEREMONY = re.compile(r"(commending|celebrating|commemorating|recognizing|honoring|in memoriam)\b", re.I)  # resolutions that honour someone
TALLY = re.compile(r"\((\d+)-Y (\d+)-N")
PASSED = re.compile(r"^(?!.*\b(?:Reconsideration|Recede)\b).*\b(passed|defeated by) (House|Senate)\b", re.I)
AGREED = re.compile(r"^[HS] (Engrossed and |Taken up.*?|Received.*?|Reading waived,? )?(agreed to|adopted|rejected|defeated) by (House|Senate)\b|^[HS] passed (House|Senate)( ·|\s*\(|\s*$)", re.I)  # "Passed Senate" is how 2026's constitutional amendments read
PROCEDURE = re.compile(r"reading (dispensed|waived)|dispense|rules? suspended|suspend the rules|waive|pass(ed)? by( for the day|\b.*temporarily)?\s*(\(|$)|reading of (report|amendment)|immediate consideration|limit debate|"
                       r"special and continuing order|motion to (adjourn|recess)|quorum|^[HS] election\b", re.I)


def iso_year(d):
    m = re.fullmatch(r"(\d+)/(\d+)/(\d{4})", d)
    return (int(m[3]), int(m[1]), int(m[2])) if m else (0, 0, 0)


def _lines(session):
    """{bill number: [(date, line, vote id)]} in the file's order. In 2023 and 2024 a House floor vote is a line of its own, 'H VOTE:
    Passage (52-Y 47-N)', under the line that says what was voted on; the two are read as one where the vote line is."""
    out = {}
    for r in rows(session, "History.csv"):
        n, text, ref = number(r["Bill_id"]), " ".join(r["History_description"].split()), r["History_refid"].strip()
        before = out.setdefault(n, [])
        if m := re.match(r"H (?:BLOCK )?VOTE:\s*(.*)", text):
            told = next((t for d, t, _ in reversed(before) if d == r["History_date"] and t.startswith("H ") and not re.match(r"H (BLOCK )?VOTE", t)), "")
            told = re.sub(r"\s*(BLOCK VOTE\s*)?\(\d+-Y.*", "", told) or "H"
            text = f"{told} · vote: {m[1]}"
        before.append((r["History_date"], text, ref))
    return out


@functools.cache
def bills():
    """{bill id: {session, number, kind, row, lines: [(date, line, vote id, the file that holds its votes or '')]}} for every bill and every
    resolution that does more than honour someone. `row` and the history come from the newest file that has the bill."""
    out, home = {}, {}
    for s in FILES:
        lines = _lines(s)
        for r in rows(s, "Bills.csv"):
            n, title = number(r["Bill_id"]), " ".join(r["Bill_description"].split())
            if n[:2] not in ("HB", "SB") and CEREMONY.match(title):
                continue
            first = SAME_TERM.get(s, s)
            begun = home.get((first, n)) or (FILED_BEFORE if s == "20231" and (0, 0, 0) < iso_year(r["Introduction_date"]) < (2022, 7, 1) else s)
            home[first, n] = begun
            tried = [s, *([first] if first != s else [])]
            where = lambda ref: next((f for f in tried if ref in votes(f)), "")
            out[f"va-{begun}-{n}"] = {"session": begun, "number": n, "title": title, "row": r, "file": s,
                                      "lines": [(d, t, ref, where(ref)) for d, t, ref in lines.get(n, [])]}
    return out


def honors():
    """[(id, session, number, title, row, history lines)] of the resolutions that only honour someone. bills() leaves them out: their votes and patrons count toward
    nothing. A number carried over to a later file with the same title is one resolution; the House used some numbers twice in one term, for two."""
    out, home = [], {}
    for s in FILES:
        lines = None
        for r in rows(s, "Bills.csv"):
            n, title = number(r["Bill_id"]), " ".join(r["Bill_description"].split())
            if n[:2] in ("HB", "SB") or not CEREMONY.match(title):
                continue
            lines = lines if lines is not None else _lines(s)
            term = (SAME_TERM.get(s, s), n, title)
            if term in home:
                out[home[term]] = (*out[home[term]][:4], r, lines.get(n, []))
            else:
                home[term] = len(out)
                out.append((f"honor-{s}-{n}", s, n, title, r, lines.get(n, [])))
    return out


def bill_id(session, n):
    """The id of a bill as one session's file names it: 'va-20241-HB17' for the HB17 that 2025's file carried over; '' when it is not held."""
    return next((i for i in (f"va-{s}-{n}" for s in (session, SAME_TERM.get(session, ""), FILED_BEFORE if session == "20231" else "")) if i in bills()), "")


def floor_chamber(ref):
    """The House's floor votes: HV and HC numbers in 2023 and 2024 (some with '_H0021' after them), bare 7 or 8 digit numbers since 2025. The Senate's: SV, SC."""
    return "H" if re.fullmatch(r"\d{7,8}|H[VC]\d+(_H\d+)?", ref) else "S" if re.fullmatch(r"S[VC]\d+", ref) else ""


def calls(b, wrong=None):
    """The named roll calls of one bill in history order: [(file, vote id, chamber letter, stage, date, line, [(member, vote)])]. stage:
    'committee', 'subcommittee', 'floor', or 'final passage' for the last vote in each chamber on passing the bill (or agreeing to the
    resolution). Left out: votes of procedure, calls where nobody is recorded yes or no (a voice vote), and a vote whose count is not
    the one the line prints, because LIS gave one id to two votes (added to `wrong`); a list one name short of the count is kept."""
    last, out = {}, []
    done = PASSED if b["number"][1] == "B" else AGREED
    for date, text, ref, file in b["lines"]:
        com, ch = (committee_of(file, ref), floor_chamber(ref)) if file else (None, "")
        if not com and not ch:
            continue
        cast = votes(file)[ref]
        y, n = (sum(v == x for _, v in cast) for x in "YN")
        said = TALLY.search(text)
        if y + n == 0:
            continue
        short = (int(said[1]) - y, int(said[2]) - n) if said else (0, 0)
        if short not in ((0, 0), (1, 0), (0, 1)):  # one name fewer than printed: the vote is kept, and its page says a name is missing
            if wrong is not None:
                wrong.append((b["session"], b["number"], ref, text, y, n))
            continue
        if ch and done.search(text):
            last[ch] = ref
        elif ch and PROCEDURE.search(text):
            continue
        out.append((file, ref, com[0] if com else ch, ("subcommittee" if com[2] else "committee") if com else "floor", date, text, cast))
    return [(f, ref, ch, "final passage" if stage == "floor" and last.get(ch) == ref else stage, *rest) for f, ref, ch, stage, *rest in out]


def patrons(b):
    """[(member id, name, 'chief patron' | 'chief co-patron' | 'co-patron')] of one bill, in the file's order. "Offered" is not a patron."""
    out = []
    for r in _sponsors(b["file"]).get(b["number"], []):
        what = r["PATRON_TYPE"].split("-", 1)[-1].strip().lower().replace("incorporated ", "")
        if what in ("chief patron", "chief co-patron", "co-patron"):
            out.append((r["MEMBER_ID"].strip(), person(r["MEMBER_NAME"]), what))
    return out


def chief(b):
    """(member id, name) of the chief patron. The bill file of 2023 and 2024 writes 'S45' for S0045 and a last name alone."""
    raw = b["row"]["Patron_id"].strip()
    lis_id = raw[:1] + raw[1:].zfill(4) if raw else ""
    return lis_id, next((n for i, n, what in patrons(b) if i == lis_id), "") or members().get(lis_id, (person(b["row"]["Patron_name"]),))[0]


@functools.cache
def _sponsors(session):
    out = {}
    for r in rows(session, "Sponsors.csv"):
        out.setdefault(number(r["BILL_NUMBER"]), []).append(r)
    return out


# Members who left before the first file's list was made but voted on bills in it (names from its Sponsors.csv), and one who joined after the last (the House's own list).
ALSO = {"S0109": "Jen Kiggans", "H0221": "Mark L. Keam", "H0309": "Ronnie R. Campbell", "H0408": "Sonia V\u00e1squez Luna"}


def members():
    """{member id: (name now, {every other spelling: the first session it was used in})}, everyone on a session's list and ALSO."""
    seen, last = {}, {}
    for s in FILES:
        for r in rows(s, "Members.csv"):
            seen.setdefault(r["MBR_MBRNO"].strip(), {}).setdefault(person(r["MBR_NAME"]), s)
            last[r["MBR_MBRNO"].strip()] = person(r["MBR_NAME"])
    return {**{i: (n, {}) for i, n in ALSO.items()}, **{i: (last[i], {n: s for n, s in names.items() if n != last[i]}) for i, names in seen.items()}}


def bill_url(session, n):
    """The legislature's own page for a bill. The older site is used up to 2024: its addresses take the ids these files use."""
    return f"https://lis.virginia.gov/bill-details/{session}/{n}" if session > "20250" else f"https://legacylis.virginia.gov/cgi-bin/legp604.exe?{session[2:]}+sum+{n}"


def vote_url(session, n, ref, file):
    """session: the bill's. file: the session the vote was held in, which is where the older site keeps it (checked 2026-12-23)."""
    if file < "20250":
        return f"https://legacylis.virginia.gov/cgi-bin/legp604.exe?{file[2:]}+vot+{ref}+{n}"
    if session < "20250":
        return bill_url(session, n)  # a bill of 2024 voted on in 2025: neither site answers for the vote, so its bill page
    # shortcut: since 2025 the link assumes the vote id is the one LIS uses in its vote-details address (the route is confirmed, the id is not), drop to the bill's page if one fails.
    return f"https://lis.virginia.gov/vote-details/{n}/{session}/{ref}"

assert vote_url("20221", "HB53", "HC0933", "20231").endswith("?231+vot+HC0933+HB53") and vote_url("20241", "HJ1", "2510005", "20251").endswith("?241+sum+HJ1")
