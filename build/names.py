"""The rules for names, the same for every government: which committee is a politician's, which spellings are one donor, what
kind of donor a name is, and which name is shown. Pure functions; build_money.py and build_network.py run them, build/test_money.py
checks them, and data/money/METHOD.md says why each one is there. The words of the place itself ("VA" for Virginia) come from the
government's build.json."""
import difflib, functools, hashlib, re, sys
from collections import Counter, defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(W / "build"), str(W / "raters")]  # -I leaves the script's folder off the path
import government as G  # noqa: E402
import ledger as LG  # noqa: E402
import people as PE  # noqa: E402

SMALL = "funder-individuals-under-100"  # one aggregate funder: individuals whose gifts total under $100
PLACE = G.CONFIG["place_words"]  # {"va": "virginia"}: the place's abbreviation and its name
IS_PLACE = "|".join(sorted({*PLACE, *PLACE.values()}, reverse=True))

# ---- committees to members ---------------------------------------------------------------------------------

TITLES = {"jr", "sr", "ii", "iii", "iv", "mr", "mrs", "ms", "dr", "hon", "miss", "delegate", "senator", "del", "sen"}


NICK = defaultdict(set)  # one list for every rule: raters/people.py
for group in PE.NICKNAMES:
    for n in group:
        NICK[n] |= group


def person_key(name):
    """(last name, set of given names). Initials, titles and suffixes are dropped; a quoted nickname counts as a given name."""
    toks = re.findall(r"[a-z][a-z'\-]*", name.lower().replace(".", ""))
    toks = [t for t in toks if t not in TITLES]
    return (toks[-1], {t for t in toks[:-1] if len(t) > 1}) if toks else ("", set())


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


def in_order(district):
    """'9' before '10', and a named district by its name."""
    return (len(district), district) if district.isdigit() else (99, district)


def match_committees(members, reports, confirmed=None):
    """members: [(id, name, letter of the body they sit in)]; reports: the loader's rows (goal/README.md, "Money"). Returns (matches, unmatched).
    matches: [{mid, committee_code, committee_name, party, district, chamber, evidence, rows}];
    unmatched: [{mid, name, reason}].
    Never guesses: a committee counts only if it is a candidate committee for a seat in a voting body, whose
    candidate has the member's last name and a given name or listed nickname; all such committees together
    must name at most one party; and two different committees for the member's own chamber must share a
    district number (one committee may carry old and new numbers after redistricting; two committees with
    no number in common may be two people). Any disagreement leaves the member unmatched. The district
    reported is the most common one on own-chamber rows of the latest report year, blank on a tie. A committee that matches two member ids goes to
    the one whose chamber is the committee's (one person who sat in both chambers has two ids)."""
    confirmed = confirmed or {}  # {committee code: mid}: matches a person ruled on, which the name rule refused
    sits = {i: letter for i, _, letter in members}
    coms = {}
    for r in reports:
        ch = r["body"] or sits.get(confirmed.get(r["CommitteeCode"]), "")
        if r["CommitteeType"] != "candidate" or not ch or not r["CandidateName"].strip():
            continue
        c = coms.setdefault(r["CommitteeCode"], {"names": set(), "cnames": set(), "parties": set(), "ch": set(),
                                                 "dist": defaultdict(set), "rows": 0, "by_name": not r["office_stated"], "party": r["party"]})
        c["names"].add(r["CandidateName"].strip())
        c["cnames"].add(r["CommitteeName"].strip())
        c["parties"].add(r["Party"].strip())
        c["ch"].add(ch)
        c["rows"] += 1
        if r["district"]:
            c["dist"][ch].add(r["district"])
            c.setdefault("dist_year", []).append((ch, r["ReportYear"], r["district"]))
    hits = defaultdict(dict)  # mid -> {code: rule}
    for mid, name, letter in members:
        for code, c in coms.items():
            rules = sorted({name_rule(name, n) for n in c["names"]} - {""})
            if rules:
                hits[mid][code] = rules[0]
    for code, mid in confirmed.items():
        if code in coms:
            hits[mid][code] = "confirmed by a ruling"
    # one person, two ids: the committee goes to the id of its own chamber
    owners = defaultdict(list)
    for mid, d in hits.items():
        for code in d:
            owners[code].append(mid)
    for code, ids in owners.items():
        if len(ids) > 1:
            for mid in ids:
                if sits[mid] not in coms[code]["ch"]:
                    del hits[mid][code]
    matches, unmatched = [], []
    for mid, name, letter in members:
        d = hits.get(mid, {})
        if not d:
            unmatched.append({"mid": mid, "name": name, "reason": "no candidate committee with this last name and a given name or listed nickname"})
            continue
        parties = set().union(*(coms[c]["parties"] for c in d)) - {""}
        own_sets = [coms[c]["dist"][letter] for c in d if coms[c]["dist"][letter]]
        own = set().union(*own_sets)
        disjoint = any(not (a & b) for a in own_sets for b in own_sets)
        if len(parties) > 1:
            unmatched.append({"mid": mid, "name": name, "reason": "matched committees name more than one party: " + ", ".join(sorted(parties))})
            continue
        if disjoint:
            unmatched.append({"mid": mid, "name": name, "reason": "two matched committees for the member's chamber share no district number: " + ", ".join(sorted(own, key=in_order))})
            continue
        dy = [x for c in d for x in coms[c].get("dist_year", []) if x[0] == letter]
        top = Counter(x[2] for x in dy if x[1] == max(y[1] for y in dy)).most_common(2)
        district = top[0][0] if top and (len(top) == 1 or top[0][1] > top[1][1]) else ""
        party = next((coms[c]["party"] for c in d if coms[c]["parties"] - {""}), "")
        for code, rule in sorted(d.items()):
            c = coms[code]
            matches.append({"mid": mid, "committee_code": code, "committee_name": " / ".join(sorted(c["cnames"])),
                            "candidate_name": " / ".join(sorted(c["names"])), "party": party,
                            "district": district, "districts_seen": " ".join(sorted(own, key=in_order)),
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
    if row["IsIndividual"] and not reads_as_committee(raw_name(row)):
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


CANDIDATE_WORDS = re.compile(r"\bfor (delegate|senate|state senate|governor|lt\.? governor|lieutenant governor|attorney general|congress|" + IS_PLACE + r"|supervisor|mayor|sheriff|city council|school board)\b|^friends (of|for)\b|^(committee )?to elect\b|\bcampaign committee\b", re.I)


PAC_WORDS = re.compile(r"(?i:\bpac\b|political action|\bvictory fund\b|\bleadership (fund|committee)\b|\bgood government\b)|[A-Za-z]PAC\b")  # the last arm is case-sensitive: VADPAC, RealtorsPAC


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
        return "individual", "", "individual"
    for s in spellings:
        if norm_org(s) in registered:
            return "political committee", registered[norm_org(s)], "registered"
    for rx, detail in ((PARTY_WORDS, "party"), (CANDIDATE_WORDS, "candidate"), (PAC_WORDS, "PAC")):
        if any(rx.search(s) for s in spellings):
            return "political committee", detail, "words in the donor name"
    return "business or organisation", "", "not flagged as an individual; no committee name or committee words"


# ---- people's names ----------------------------------------------------------------------------------------

TITLE = re.compile(r"^(?:(?:mr|mrs|ms|miss|dr|hon|honorable|the|attorney|col(?:onel)?|(?:lt\.? )?gov(?:ernor)?|del(?:egate)?|sen(?:ator)?|rev)\.?\s+)+", re.I)


def shown(name):
    """The name without the titles typed before it: 'Lt Gov Winsome Earle-Sears' -> 'Winsome Earle-Sears'. Two slips of the state's files are
    mended: a nickname whose quotes moved ('Thomas Tag" Greason"'), and a name typed all in one case."""
    name = re.sub(r'^([^"]*?)(\S+)" ([^"]*)"$', r'\1"\2" \3', TITLE.sub("", name).strip() or name)
    name = re.sub(r"(?<=[a-zA-Z]) \d+$", "", name)
    if name in (name.upper(), name.lower()):
        name = " ".join(w.upper() if re.fullmatch(r"(?i)[ivx]+|jd", w) else w.title() for w in name.split())
    return name
assert shown("Lt Gov Winsome Earle-Sears") == "Winsome Earle-Sears" and shown("Mr. Paul Richard Davis") == "Paul Richard Davis"
assert shown('Thomas Tag" Greason"') == 'Thomas "Tag" Greason' and shown("COL. JAMES LEWIS LESLIE") == "James Lewis Leslie" and shown("robert houck III") == "robert houck III"
assert shown("LEONARD MYERS II") == "Leonard Myers II" and shown('Richard C. "Rip" Sullivan, Jr.') == 'Richard C. "Rip" Sullivan, Jr.'
assert shown("Mr Merle Travis Rutledge Jr") == "Merle Travis Rutledge Jr" and shown("Delia Smith") == "Delia Smith"


def person(name):
    """(last name, given names) with titles, initials' dots and Jr/II dropped: 'John J. Reid, II' -> ('reid', ['john', 'j'])."""
    toks = [t for t in re.findall(r"[a-z][a-z'\-]*", shown(name).lower().replace(".", "")) if t not in PERSON_SUFFIX]
    return (toks[-1], toks[:-1]) if toks else ("", [])


def same_person(a, b):
    (la, ga), (lb, gb) = person(a), person(b)
    if la != lb or not ga or not gb:
        return False
    fa, fb = ga[0], gb[0]  # first given names equal, one the other's initial, or a shared full given name
    return fa == fb or (min(len(fa), len(fb)) == 1 and fa[0] == fb[0]) or bool({g for g in ga if len(g) > 1} & {g for g in gb if len(g) > 1})
assert same_person("Abigail D. Spanberger", "Abigail Spanberger") and same_person("John J. Reid, II", "John Joseph Reid II")
assert not same_person("Mark Levine", "Mary Levine") and same_person("Lt Gov Winsome Earle-Sears", "Winsome Earle-Sears")


def matches(name, others):
    """The names in others that are this person: same_person, or else the only one with the same last name."""
    hit = [o for o in others if same_person(name, o)]
    return hit or [o for o in others if person(o)[0] == person(name)[0]][:1] if sum(person(o)[0] == person(name)[0] for o in others) == 1 else hit
assert matches("Josh E. Thomas", ["Joshua Thomas", "Greg Gorham"]) == ["Joshua Thomas"] and matches("Ann Lee", ["Bob Lee", "Cy Lee"]) == []


def name_key(name):
    last, given = person_key(name)
    return last + "|" + " ".join(sorted(given))


KEPT = LG.people(W)  # {id folded in: id kept}: one person who held two ids


def name_id(name):
    """A hash of the name key, so the same name gives the same id."""
    return f"{G.PREFIX}-politician-" + hashlib.sha1(name_key(name).encode()).hexdigest()[:10]


def politician_id(name):
    """The id of whoever ran under this name: a member's id when the ledger says it is a member."""
    return KEPT.get(name_id(name), name_id(name))


# ---- the name shown, and possible repeats --------------------------------------------------------------------

# an email, phone, street address, post box or "VA 24112" typed into a name or purpose field
CONTACT = re.compile(r"\S+@\S+\.\w+|\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b"
                     r"|\b\d{1,6}\s+(?:[A-Za-z0-9.'-]+\s+){1,4}(?:street|st|avenue|ave|road|rd|drive|dr|lane|ln|boulevard|blvd|court|ct|way|"
                     r"parkway|pkwy|highway|hwy|place|pl|circle|cir|terrace|ter|pike|trail|trl|square|sq)\b\.?"
                     r"|p\.?\s?o\.?\s?box\s*#?\s*\d+"
                     r"|(?-i:\b[A-Z]{2}\s+\d{5}(?:-\d{4})?\b)", re.I)
assert CONTACT.sub("[removed]", "Cards by Quantum Copy located at 1874 Virginia Ave Martinsville VA 24112 via Card") == \
    "Cards by Quantum Copy located at [removed] Martinsville [removed] via Card"
assert CONTACT.sub("[removed]", "USPS - PO BOX 12 for 1 Yr") == "USPS - [removed] for 1 Yr"
assert CONTACT.sub("[removed]", "Friends of 2025 for Delegate") == "Friends of 2025 for Delegate"
assert CONTACT.sub("[removed]", "rent of 12000 for May") == "rent of 12000 for May"


def by_count(counter):
    """Spellings, most used first; a tie goes to alphabetical order, so the shown name never depends on file order."""
    return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))


def shown_name(spellings, part_ids, shown):
    """The name a funder is shown under: the spelling two raters picked for it, or for a funder merged into it
    (data/money/shown_names.csv), while that is still one of its spellings; otherwise the most used. Every other
    spelling stays on the funder. If that name was also filed with its abbreviations spelled out, the spelled-out one
    is shown (the user, 2026-12-22)."""
    picks = [shown[i] for i in part_ids if shown.get(i) in spellings]
    return in_full(picks[0] if picks else by_count(spellings)[0][0], spellings)


def in_full(name, spellings):
    """The most used filed spelling of the same name with fewer abbreviations, else the name itself: none is made up."""
    words = _words
    short = lambda s: sum(w in ABBREV for w in words(s))
    better = Counter({s: n for s, n in spellings.items() if short(s) < short(name) and spelled_out(norm_org(s)) == spelled_out(norm_org(name))
                      and ("pac" in words(s)) == ("pac" in words(name))})
    return min(better, key=lambda s: (short(s), s.isupper(), -better[s], s)) if better else name


# Spelled-out forms, used only to find possible duplicates (never to group): "VA Beer" meets "Virginia Beer".
ABBREV = {**PLACE, "assoc": "association", "assn": "association", "asso": "association",
          "intl": "international", "natl": "national", "amer": "american", "govt": "government", "mgmt": "management",
          "svc": "services", "svcs": "services", "dept": "department", "bros": "brothers", "ctr": "center",
          "cmte": "committee", "mfg": "manufacturing"}


def spelled_out(norm):
    return " ".join(ABBREV.get(w, w) for w in norm.split())


def any_order(norm):
    """The words of a normalised name in no order, a "the" left out: "Friends of Jane Doe" and "Doe, Jane Friends of" are one key (the user, 2026-12-26)."""
    norm = re.sub(r"\b\w( \w\b)+", lambda m: m[0].replace(" ", "."), norm)  # initials keep their own order: "I.M.A." is not "A.I.M.", nor "IMA"
    return " ".join(sorted(w for w in norm.split() if w != "the"))
assert len({any_order(x) for x in ("i m a", "a i m", "ima")}) == 3 and any_order("marshall c l for delegate") == any_order("c l marshall for delegate")
assert any_order("doe jane friends of") == any_order("friends of jane doe") != any_order("friends of john doe") and any_order("justice association pac the state") == any_order("state justice association pac")


NOT_A_PERSON = ORG_SUFFIX | set("friends friend of for to the and citizens committee elect people team vote association council union local fund club group party democratic republican state county city bank center "
                                "services foundation society institute company partners slate".split()) - {"co"}


def reads_as_person(norm, given):
    """Whether a name filed as an organisation's may be a private person's: two to four words, none of an organisation, one of them a given name (given: a set).
    Their words are never put in another order to join two of them: "James Henry" and "Henry James" are two people."""
    w = [x for x in norm.split() if x not in PERSON_SUFFIX and len(x) > 1]
    return len(w) in (2, 3, 4) and not NOT_A_PERSON & set(norm.split()) and any(x in given for x in w)
assert reads_as_person("doe jane", {"jane"}) and not reads_as_person("friends of jane doe", {"jane"}) and not reads_as_person("tile world", {"jane"})


def _person_alike(a, b):
    """Two individuals' names worth a look: same number of words and each word close (O'Neill/ONeil), so that
    William Murray does not meet William Ray or William Murdy."""
    wa, wb = a.split(), b.split()
    return len(wa) == len(wb) and all(x == y or x[0] == y[0] and _close(x, y) for x, y in zip(wa, wb))


@functools.lru_cache(1 << 20)
def _close(x, y):
    return 2 * min(len(x), len(y)) >= 0.8 * (len(x) + len(y)) and difflib.SequenceMatcher(None, x, y).ratio() >= 0.8


def _ratio(x, y):
    sm = difflib.SequenceMatcher(None, x, y)
    return 0.0 if sm.real_quick_ratio() < 0.85 or sm.quick_ratio() < 0.85 else sm.ratio()


def near_matches(funders, leave_out=()):
    """Possible same funder, for a person to decide; nothing here is merged. Every funder is compared with every
    other funder of the same type (individual or not) whose name, with abbreviations spelled out, shares its first
    word: listed when one name's words start the other's, the spelled-out names are equal, or the spelling is
    similar (organisations: ratio >= 0.85; individuals: every word close). Individuals with the same name under
    another ZIP code are listed too, and a name flagged individual in one place and not in another.
    Each pair is listed once, the funder with more dollars as A; sorted by A's dollars, then B's."""
    fs = sorted((f for f in funders.values() if f["id"] not in leave_out), key=lambda f: (-f["total"], f["id"]))
    by_first = defaultdict(list)
    for f in fs:
        f["_sp"] = spelled_out(f["norm"])
        by_first[f["_sp"].split(" ")[0] if f["_sp"] else ""].append(f)
    out = []
    for bucket in by_first.values():
        for i, a in enumerate(bucket):
            ia = a["key"][0] == "i"
            wa = a["_sp"].split()
            for b in bucket[i + 1:]:  # b never has more dollars than a
                ib = b["key"][0] == "i"
                wb = b["_sp"].split()
                if ia != ib:
                    if wa != wb:
                        continue
                    why = "same name, one flagged individual and one not"
                elif ia and a["norm"] == b["norm"]:
                    why = "same name, different ZIP code"
                elif ia:
                    if not _person_alike(a["_sp"], b["_sp"]):
                        continue
                    why = "similar spelling (each word close)"
                else:
                    short, long_ = sorted((wa, wb), key=len)
                    if wa == wb:
                        why = "same name once abbreviations are spelled out"
                    elif len(short) >= 2 and long_[:len(short)] == short:
                        why = "one name begins with the other"
                    else:
                        ratio = max(_ratio(a["_sp"], b["_sp"]), _ratio(a["norm"], b["norm"]))
                        if ratio < 0.85:
                            continue
                        why = f"similar spelling ({ratio:.2f})"
                out.append([a["id"], a["name"], a["kind"], round(a["total"], 2), b["id"], b["name"], b["kind"],
                            round(b["total"], 2), why, ""])
    for f in fs:
        del f["_sp"]
    return sorted(out, key=lambda r: (-r[3], -r[7], r[0], r[4]))
