"""Rules for the money side: committee-to-member matching, amendment de-duplication, donor name
normalisation, same-funder grouping keys and kind-of-funder tagging. Pure functions; governments/us-va/normalize/build_money.py
runs them and governments/us-va/normalize/test_money.py checks them. The rules as run are described in data/money/METHOD.md.

The bulk files are untrusted data: they are parsed with the csv module and nothing else.
"""
import csv, functools, hashlib, re
from collections import Counter, defaultdict

REPORT_COLS = ("ReportId", "CommitteeCode", "CommitteeName", "CommitteeType", "CandidateName", "Party", "ReportYear",
               "StartDate", "EndDate", "FilingType", "AmendmentCount", "OfficeSought", "District", "SubmittedDate",
               "ReportUID")  # the address, phone and email columns are never read into memory
SCHED_A_COLS = ("ReportId", "FirstName", "MiddleName", "LastOrCompanyName", "Suffix", "ZipCode", "IsIndividual",
                "TransactionDate", "Amount", "ScheduleAId")  # ZipCode is used for matching only, never written
SCHED_D_COLS = ("ReportId", "FirstName", "MiddleName", "LastOrCompanyName", "Suffix", "IsIndividual", "TransactionDate",
                "Amount", "ItemOrService", "ScheduleDId")  # payments made; the payee's address is never read


MONTHS = re.compile(r"20(1[2-9]|2\d)_\d\d$")  # the monthly folders of the bulk files: they start in March 2012, and the older ones (1999 to 2011) hold no gifts to candidates


# The state's own tests of its filing system, left among the real reports: 'XXXXX_SMOKETEST_XXXXX' reports $111.8M raised for Governor by a Mr Tester Mc Tester.
TEST_NAME = re.compile(r"X{3,}_.*_X{3,}")
TEST_CODES = {"CC-22-00751", "CC-24-00379", "CC-25-00914", "IC-12-00001", "PAC-16-00033", "PAC-23-00053"}  # tests under another kind of name, each read by hand (data/money/METHOD.md)


def is_test(report):
    return bool(TEST_NAME.fullmatch(report["CommitteeName"].strip())) or report["CommitteeCode"] in TEST_CODES


assert is_test({"CommitteeName": "XXXXX_SMOKETEST_XXXXX", "CommitteeCode": ""}) and is_test({"CommitteeName": "TEST Commitee", "CommitteeCode": "CC-25-00914"})
assert not is_test({"CommitteeName": "Testerman for Sheriff", "CommitteeCode": "CC-15-00496"})


def read_cols(path, cols):
    """Yield one dict per row holding only `cols`. A row with the wrong number of fields (the source has a few
    with unescaped quotes) is yielded as None so the caller can count it."""
    with open(path, encoding="cp1252", errors="replace", newline="") as f:
        rd = csv.reader(f)
        head = next(rd)
        idx = [(c, head.index(c)) for c in cols]
        for row in rd:
            yield {c: row[i] for c, i in idx} if len(row) == len(head) else None


# ---- committees to members ---------------------------------------------------------------------------------

TITLES = {"jr", "sr", "ii", "iii", "iv", "mr", "mrs", "ms", "dr", "hon", "miss", "delegate", "senator", "del", "sen"}
# Each tuple is one person-name equivalence. The first five were given by the user; the rest were added only
# after seeing the pair in Report.csv on a House or Senate candidate committee (METHOD.md lists the rows).
# shortcut: LIS gives no district for a member, so "district agrees" could not be checked for the added pairs;
# upgrade when the member table has a district from a source other than these same reports.
NICKNAMES = [("bill", "william"), ("mike", "michael"), ("chris", "christopher"), ("jackie", "jacqueline"),
             ("timmy", "timothy"), ("will", "william"), ("dan", "daniel"), ("danny", "daniel"),
             ("phil", "philip"), ("charlie", "charles"), ("cliff", "clifton"), ("lily", "lillian")]
NICK = defaultdict(set)
for group in NICKNAMES:
    for n in group:
        NICK[n] |= set(group)
PARTY = {"Democratic": "D", "Republican": "R", "Independent": "I", "Liberarian": "Libertarian"}  # the last is the state's own misspelling


def person_key(name):
    """(last name, set of given names). Same rule as governments/us-va/normalize/build_db.py person_key, plus two more titles."""
    toks = re.findall(r"[a-z][a-z'\-]*", name.lower().replace(".", ""))
    toks = [t for t in toks if t not in TITLES]
    return (toks[-1], {t for t in toks[:-1] if len(t) > 1}) if toks else ("", set())


def chamber(office, committee_name=""):
    """'H', 'S' or '' from the free-text office. Only when the office is blank or a placeholder ('0.00', 'N/A')
    is the committee's own name read instead ('... for Delegate', '... for State Senate')."""
    o = office.lower().strip()
    if o in ("", "0.00", "n/a", "na"):
        m = re.search(r"\bfor (delegate|house of delegates|state senate|senate)\b", committee_name.lower())
        return "" if not m else "S" if "senate" in m.group(1) else "H"
    if re.search(r"senat|\bsd\b", o):
        return "S"
    return "H" if re.search(r"deleg|delg|house|\bhod\b|\bhd\b", o) else ""


def district_no(text):
    m = re.search(r"(\d+)", text)
    return str(int(m.group(1)) or "") if m else ""  # a statewide committee may file "0", which is no district


assert district_no("State Senate - 22nd District") == "22" and district_no("0") == district_no("") == ""


def name_rule(member_name, candidate_name):
    """How a candidate name matches a member name: 'given name', 'nickname a=b', or '' for no match."""
    last, given = person_key(member_name)
    clast, cgiven = person_key(candidate_name)
    if not last or last != clast:
        return ""
    if given & cgiven:
        return "last name + given name"
    for g in sorted(given):
        for c in sorted(NICK.get(g, set()) & cgiven):
            return f"last name + listed nickname ({g}={c})"
    return ""


def match_committees(members, reports, confirmed=None):
    """members: [(lis_id, name)]; reports: Report.csv rows. Returns (matches, unmatched).
    matches: [{lis_id, committee_code, committee_name, party, district, chamber, evidence, rows}];
    unmatched: [{lis_id, name, reason}].
    Never guesses: a committee counts only if it is a candidate committee for a House or Senate seat whose
    candidate has the member's last name and a given name or listed nickname; all such committees together
    must name at most one party; and two different committees for the member's own chamber must share a
    district number (one committee may carry old and new numbers after redistricting; two committees with
    no number in common may be two people). Any disagreement leaves the member unmatched. The district
    reported is the most common one on own-chamber rows of the latest report year, blank on a tie. A committee that matches two member ids goes to
    the one whose chamber is the committee's (one person who sat in both chambers has two LIS ids)."""
    confirmed = confirmed or {}  # {committee code: lis_id}: matches a person ruled on, which the name rule refused
    coms = {}
    for r in reports:
        ch = chamber(r["OfficeSought"], r["CommitteeName"]) or confirmed.get(r["CommitteeCode"], "")[:1]
        if r["CommitteeType"] != "Candidate Campaign Committee" or not ch or not r["CandidateName"].strip():
            continue
        c = coms.setdefault(r["CommitteeCode"], {"names": set(), "cnames": set(), "parties": set(), "ch": set(),
                                                 "dist": defaultdict(set), "rows": 0, "by_name": chamber(r["OfficeSought"]) == ""})
        c["names"].add(r["CandidateName"].strip())
        c["cnames"].add(r["CommitteeName"].strip())
        c["parties"].add(r["Party"].strip())
        c["ch"].add(ch)
        c["rows"] += 1
        if district_no(r["District"]):
            c["dist"][ch].add(district_no(r["District"]))
            c.setdefault("dist_year", []).append((ch, r["ReportYear"], district_no(r["District"])))
    hits = defaultdict(dict)  # lis_id -> {code: rule}
    for lis_id, name in members:
        for code, c in coms.items():
            rules = sorted({name_rule(name, n) for n in c["names"]} - {""})
            if rules:
                hits[lis_id][code] = rules[0]
    for code, lis_id in confirmed.items():
        if code in coms:
            hits[lis_id][code] = "confirmed by the user"
    # one person, two LIS ids: the committee goes to the id of its own chamber
    owners = defaultdict(list)
    for lis_id, d in hits.items():
        for code in d:
            owners[code].append(lis_id)
    for code, ids in owners.items():
        if len(ids) > 1:
            for lis_id in ids:
                if lis_id[0] not in coms[code]["ch"]:
                    del hits[lis_id][code]
    matches, unmatched = [], []
    for lis_id, name in members:
        d = hits.get(lis_id, {})
        if not d:
            unmatched.append({"lis_id": lis_id, "name": name, "reason": "no candidate committee with this last name and a given name or listed nickname"})
            continue
        parties = set().union(*(coms[c]["parties"] for c in d)) - {""}
        own_sets = [coms[c]["dist"][lis_id[0]] for c in d if coms[c]["dist"][lis_id[0]]]
        own = set().union(*own_sets)
        disjoint = any(not (a & b) for a in own_sets for b in own_sets)
        if len(parties) > 1:
            unmatched.append({"lis_id": lis_id, "name": name, "reason": "matched committees name more than one party: " + ", ".join(sorted(parties))})
            continue
        if disjoint:
            unmatched.append({"lis_id": lis_id, "name": name, "reason": "two matched committees for the member's chamber share no district number: " + ", ".join(sorted(own, key=int))})
            continue
        dy = [x for c in d for x in coms[c].get("dist_year", []) if x[0] == lis_id[0]]
        top = Counter(x[2] for x in dy if x[1] == max(y[1] for y in dy)).most_common(2)
        district = top[0][0] if top and (len(top) == 1 or top[0][1] > top[1][1]) else ""
        party = PARTY.get(next(iter(parties), ""), "")
        for code, rule in sorted(d.items()):
            c = coms[code]
            matches.append({"lis_id": lis_id, "committee_code": code, "committee_name": " / ".join(sorted(c["cnames"])),
                            "candidate_name": " / ".join(sorted(c["names"])), "party": party,
                            "district": district, "districts_seen": " ".join(sorted(own, key=int)),
                            "chamber": "".join(sorted(c["ch"])),
                            "evidence": rule + ("; office read from committee name" if c["by_name"] else ""),
                            "rows": c["rows"]})
    return matches, unmatched


# ---- amended reports ---------------------------------------------------------------------------------------

def latest(reports):
    """One report per ReportUID: the highest AmendmentCount, then the highest ReportId. Returns {uid: row}."""
    best = {}
    for r in reports:
        k, v = r["ReportUID"], (int(r["AmendmentCount"]), int(r["ReportId"]))
        if k not in best or v > (int(best[k]["AmendmentCount"]), int(best[k]["ReportId"])):
            best[k] = r
    return best


# ---- donor names -------------------------------------------------------------------------------------------

ORG_SUFFIX = {"inc", "incorporated", "llc", "llp", "lp", "ltd", "plc", "pllc", "pc", "corp", "corporation", "co",
              "company", "pac"}
PERSON_SUFFIX = {"jr", "sr", "ii", "iii", "iv"}


def _words(text):
    t = text.lower().replace("&", " and ").replace("'", "").replace("\u2019", "")
    t = re.sub(r"(?<=[a-z])\?(?=[a-z])", "", t)  # the source prints some apostrophes as '?': O?Connor, America?s
    t = re.sub(r"political action committee", " pac ", t)
    return re.sub(r"[^a-z0-9]+", " ", t).split()


def purpose_key(text):
    """A payment's purpose with case, punctuation and spacing ignored: 'Media-buy.' and 'media buy' are one purpose."""
    return re.sub(r"[^a-z0-9$%#&+]+", " ", text.lower()).strip()


assert purpose_key(" Media-buy. ") == purpose_key("media  BUY") == "media buy" and purpose_key("--") == ""


def norm_org(name):
    """Organisation name for grouping: case, punctuation, a leading 'The', '&' = 'and', and trailing
    Inc/LLC/Corp/Co/PAC-type words are ignored. 'Political Action Committee' reads as PAC."""
    w = _words(name)
    if w[:1] == ["the"]:
        w = w[1:]
    while len(w) > 1 and w[-1] in ORG_SUFFIX:
        w.pop()
    return " ".join(w)


def norm_person(first, last, suffix=""):
    """Person name for grouping: first name without a trailing middle initial, last name, and Jr/Sr/II kept
    (a father and son at one address are two funders). Middle names are ignored."""
    f, l = _words(first), _words(last)
    suf = [s for s in _words(suffix) + l[-1:] + f[-1:] if s in PERSON_SUFFIX][:1]
    f = [x for x in f if x not in PERSON_SUFFIX]
    l = [x for x in l if x not in PERSON_SUFFIX]
    if len(f) > 1 and len(f[-1]) == 1:
        f.pop()
    return " ".join(f + l + suf)


def zip5(z):
    m = re.match(r"\s*(\d{5})", z)
    return m.group(1) if m else ""


def funder_key(row, committee_code):
    """Grouping key of one Schedule A line. Organisations: normalised name. Individuals: normalised name and
    5-digit ZIP code; an individual with no ZIP code is grouped only within the receiving committee. A name flagged as an
    individual that reads as a committee is a committee (the user, 2026-12-22)."""
    if row["IsIndividual"] == "True" and not reads_as_committee(raw_name(row)):
        n = norm_person(row["FirstName"], row["LastOrCompanyName"], row["Suffix"])
        z = zip5(row["ZipCode"])
        return ("i", n, z if z else "committee " + committee_code)
    return ("o", norm_org(" ".join(x for x in (row["FirstName"], row["MiddleName"], row["LastOrCompanyName"]) if x.strip())), "")


def raw_name(row):
    parts = (row["FirstName"], row["MiddleName"], row["LastOrCompanyName"], row["Suffix"])
    return re.sub(r"\s+", " ", " ".join(p.strip() for p in parts if p.strip()))


def name_hash(kind, name):
    return hashlib.sha1(f"{kind}|{name}".encode()).hexdigest()[:10]


# ---- kind of funder ----------------------------------------------------------------------------------------

PARTY_WORDS = re.compile(r"\b(democratic|republican|gop|libertarian)\b.*\b(party|committee|caucus|cmte)\b|\bcaucus\b", re.I)
CANDIDATE_WORDS = re.compile(r"\bfor (delegate|senate|state senate|governor|lt\.? governor|lieutenant governor|attorney general|congress|virginia|va|supervisor|mayor|sheriff|city council|school board)\b|^friends (of|for)\b|^(committee )?to elect\b|\bcampaign committee\b", re.I)
PAC_WORDS = re.compile(r"(?i:\bpac\b|political action|\bvictory fund\b|\bleadership (fund|committee)\b|\bgood government\b)|[A-Za-z]PAC\b")  # the last arm is case-sensitive: VADPAC, RealtorsPAC
COMMITTEE_TYPE = {"Candidate Campaign Committee": "candidate", "Political Action Committee": "PAC",
                  "Political Party Committee": "party", "Out of State Political Committee": "PAC",
                  "Out Of State Political Committee": "PAC", "Referendum Committee": "PAC",
                  "Inaugural Committee": "PAC"}


@functools.cache
def reads_as_committee(name):
    """In title case, so that a surname in capitals (KOPAC, MACASPAC) does not read as '...PAC'."""
    return kind_of(False, [name.title()], {})[0] == "political committee"


def kind_of(is_individual, spellings, registered):
    """(kind, detail, basis) for one funder. kind: 'individual', 'business or organisation' or
    'political committee'; detail is 'party', 'candidate' or 'PAC' for political committees.
    registered: {normalised committee name: detail} built from every Report.csv row. The file's own
    individual flag decides first; a registered committee name second; words in the name third."""
    if is_individual:
        return "individual", "", "IsIndividual flag in Schedule A"
    for s in spellings:
        if norm_org(s) in registered:
            return "political committee", registered[norm_org(s)], "name equals a committee registered with the Department of Elections"
    for rx, detail in ((PARTY_WORDS, "party"), (CANDIDATE_WORDS, "candidate"), (PAC_WORDS, "PAC")):
        if any(rx.search(s) for s in spellings):
            return "political committee", detail, "words in the donor name"
    return "business or organisation", "", "not flagged as an individual; no committee name or committee words"
