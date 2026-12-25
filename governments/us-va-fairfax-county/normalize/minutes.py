"""One meeting's summary (the Clerk's PDF) read into numbered items and the counted votes under each. No table is written here.

How the Clerk writes a vote: a count, then only the exceptions by name ("carried by a vote of eight, Supervisor Herrity voting 'NAY,' Supervisor
Smith being absent"); on land use and ordinances the "AYE"s are named too. When a motion fails the count is the nays and the names are the ayes.
So who voted yes is, for most votes, everyone who held a seat that day less the named exceptions; read() says when that disagrees with the count.
"""
import re, subprocess
from pathlib import Path

NUMBER = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten".split())}
# Everyone who held a seat since January 2020: surname as the minutes print it, first and last day. An empty end: sits today.
SEATS = [("McKay", "2020-01-01", ""), ("Alcorn", "2020-01-01", ""), ("Foust", "2020-01-01", "2023-12-31"), ("Bierman", "2024-01-01", ""),
         ("Gross", "2020-01-01", "2023-12-31"), ("Jimenez", "2024-01-01", ""), ("Herrity", "2020-01-01", ""), ("Lusk", "2020-01-01", ""),
         ("Palchik", "2020-01-01", ""), ("Smith", "2020-01-01", ""), ("Storck", "2020-01-01", ""),
         ("Walkinshaw", "2020-01-01", "2025-09-09"), ("Sizemore Heizer", "2025-12-10", "")]
VOTE = re.compile(r"\b(carried|carries|passed|failed|defeated)\b,?(?: \w+){0,3}? ?(?:by )?(?:an? )?(?:(unanimous)(?: recorded)?(?: vote)?|(?:recorded |roll call )?vote of (\w+))\b", re.I)
END = re.compile(r"(?<!\b[A-Z])(?<!\bJr)(?<!\bMr)(?<!\bMs)(?<!\bDr)(?<!\bSt)(?<!\bNo)(?<!\bMrs)[.;][”\"’']*(?= +[(A-Z•]|\s*$)")
HOW = [("Y", r"vot(?:ing|ed) ,?[“\"'‘”]?\s*AYES?\b"), ("N", r"vot(?:ing|ed) [“\"'‘”]?\s*NAYS?\b|vot(?:ing|ed) in opposition|vot(?:ing|ed) (?:against|no)\b|being opposed"),
       ("A", r"abstain\w*|abstention|recus\w*"),
       ("X", r"out of (?:the )?room|absent\b|off the dais|not (?:yet )?(?:having )?(?:yet )?(?:arrived|returned|present|been present|being present|voting)|having not (?:yet )?(?:arrived|returned)|having (?:left|departed)|disconnected")]
STATUS = re.compile("|".join(f"(?P<{k}>{p})" for k, p in HOW), re.I)


def text_of(pdf):
    out = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace").replace("\f", "\n")
    return re.sub(r"\n[ \t]*Board Summary[ \t]+[-–][ \t]*\d+[ \t]*[-–][^\n]*", "\n", "\n" + out)


def flat(text):
    return re.sub(r"(?<=\w)- (?=[a-z])", "-", " ".join(text.split()))


def seated(day):
    return [n for n, a, b in SEATS if a <= day and (not b or day <= b)]


def tail(text, at):
    """The rest of the sentence a vote is printed in."""
    end = END.search(text, at)
    return text[at:end.end() if end else at + 900]


def cast(word, count, rest, day):
    """(votes by surname, whether the ayes were named, '' or why the count and the names disagree)."""
    here, votes, run, named = seated(day), {}, [], False
    who = re.compile(r"(?:Supervisors?|Chairman|Chair)\b[ ,]*(?:[A-Z]\. )?(" + "|".join(sorted(here, key=len, reverse=True)) + r")\b|\b(" + "|".join(here) + r")\b")
    marks = sorted([(m.start(), "who", m[1] or m[2]) for m in who.finditer(rest)] + [(m.start(), "how", m.lastgroup) for m in STATUS.finditer(rest)])
    for _, kind, what in marks:
        if kind == "who":
            run.append(what)
        else:
            for n in run:
                if votes.get(n, what) != what:
                    return {}, named, f"{n} named twice"
                votes[n] = what
            named |= what == "Y" and bool(run)
            run = []
    failed = word.lower() in ("failed", "defeated")
    others = [n for n in here if n not in votes]
    votes.update({n: "N" if failed else "Y" for n in others})
    if named and not failed and others:
        return votes, named, "the ayes are named and leave out " + ", ".join(others)
    got = sum(v == ("N" if failed else "Y") for v in votes.values())
    want = len(here) if count == "unanimous" else NUMBER.get(count)
    if want is None:
        return votes, named, f"no count in words: {count}"
    return votes, named, "" if got == want else f"printed {want}, names leave {got}"


def items(text):
    """[(number, title, body)]: every item the Clerk numbered, in order. The numbers run up by one, which tells them from a list inside an item."""
    found, last = [], 0
    for m in re.finditer(r"^ {0,8}(\d{1,3})\. {1,}(?=\S)", text, re.M):
        if int(m[1]) == last + 1:
            found.append((last := int(m[1]), m.start(), m.end()))
    out = []
    for i, (n, _, start) in enumerate(found):
        body = text[start:found[i + 1][1] if i + 1 < len(found) else len(text)]
        lines, title = body.split("\n"), []
        while lines and not (title and (not lines[0].strip() or re.search(r"[a-z]{3}", re.sub(r"\([^)]*\)?", "", lines[0])))):
            title.append(lines.pop(0))
        out.append((n, flat(" ".join(title)), "\n".join(lines)))
    return out


def read(pdf, day):
    """[{number, title, body, votes: [{word, count, line, before, votes, named, wrong}]}] for one meeting. body: the item as one line of text."""
    out = []
    for n, title, body in items(text_of(pdf)):
        t = flat(body)
        votes, since = [], 0
        for m in VOTE.finditer(t):
            rest = tail(t, m.start())
            count = "unanimous" if m[2] else m[3].lower()
            if not m[2] and count not in NUMBER:
                continue
            got, named, wrong = cast(m[1], count, t[m.end():m.start() + len(rest)], day)
            votes.append({"word": m[1].lower(), "count": count, "line": rest, "before": t[since:m.start()], "votes": got, "named": named, "wrong": wrong, "at": m.start()})
            since = m.start() + len(rest)
        out.append({"number": n, "title": title, "body": t, "raw": body, "votes": votes})
    return out


V = lambda s, day="2026-05-05": (lambda m: cast(m[1], "unanimous" if m[2] else m[3].lower(), s[m.end():], day))(VOTE.search(s))
_v, _n, _w = V("it carried by a vote of eight, Supervisor Herrity voting “NAY,” Supervisor Sizemore Heizer being absent.")
assert (_v["Herrity"], _v["Sizemore Heizer"], _v["Smith"], _n, _w) == ("N", "X", "Y", False, "")
_v, _n, _w = V("it FAILED by a recorded vote of seven, Supervisors Herrity, Lusk and Vice-Chairman Smith voting “AYE.”")
assert (_v["Lusk"], _v["Smith"], _v["McKay"], _w) == ("Y", "Y", "N", "")
assert V("carried by a vote of nine, Supervisors Herrity and Lusk being out of the room.")[2] == "printed 9, names leave 8"
assert V("carried by unanimous vote.")[2] == "" == V("carried by unanimous vote.", "2025-11-18")[2] and len(seated("2025-11-18")) == 9
