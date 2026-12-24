"""Add campaign money to app/trackva.db and write the money page data.

Run after governments/us-va/normalize/build_db.py (which recreates the database and empties app/static/data/us-va):
    python3 -I governments/us-va/normalize/build_money.py
Reads data/samples/01_contributions/raw/<YYYY_MM>/Report.csv and ScheduleA.csv (governments/us-va/fetch/money_fetch.py gets
them) as data only. Drops and recreates its own tables (funder, campaign_committee, contribution) and its own
rows in names (kind 'funder'); touches nothing else in the database. Also writes the review files in
data/money/. Rules and measurements: data/money/METHOD.md.
"""
import csv, datetime, difflib, functools, json, random, re, shutil, sqlite3, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(W / "raters")]  # -I leaves the script's folder off the path
import money_load as L  # noqa: E402
import ledger as LG  # noqa: E402
import build_politicians as P  # noqa: E402  (the politician id and the five offices, shared)
shown_candidate = P.shown

RAW = W / "data/samples/01_contributions/raw"
OUT = W / "data/money"
DB = W / "app/trackva.db"
PAGE = W / "app/static/data/us-va"  # shortcut: Virginia is the only government built; the reorg's shared build takes the id as an argument.
SOURCE = "https://apps.elections.virginia.gov/SBE_CSV/CF/"
MONTHS = L.MONTHS
PERIOD_FROM = "2012-01-01"  # gifts dated earlier reach us only through late amendments, so they are left out
RECENT = "2024-01-01"  # the first period loaded: the ids and names given then stay as they were
JUR = "va"
STATUS = "matched by rule, not checked by a person"
SMALL = "funder-individuals-under-100"  # one aggregate funder: individuals whose gifts total under $100
SMALL_NAME = "Individuals giving under $100 in total"
FLOOR = 100.0
WORTH_ASKING = 25000.0  # a donor of earlier years only is looked at for possible duplicates from here up
SAFE_ID = re.compile(r"[A-Za-z0-9-]+")
# an email, phone, street address or "VA 24112" typed into a name or purpose field
CONTACT = re.compile(r"\S+@\S+\.\w+|\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b"
                     r"|\b\d{1,6}\s+(?:[A-Za-z0-9.'-]+\s+){1,4}(?:street|st|avenue|ave|road|rd|drive|dr|lane|ln|boulevard|blvd|court|ct|way|"
                     r"parkway|pkwy|highway|hwy|place|pl|circle|cir|terrace|ter|pike|trail|trl|square|sq)\b\.?"
                     r"|(?-i:\b[A-Z]{2}\s+\d{5}(?:-\d{4})?\b)", re.I)
assert CONTACT.sub("[removed]", "Cards by Quantum Copy located at 1874 Virginia Ave Martinsville VA 24112 via Card") == \
    "Cards by Quantum Copy located at [removed] Martinsville [removed] via Card"
assert CONTACT.sub("[removed]", "Friends of 2025 for Delegate") == "Friends of 2025 for Delegate"
assert CONTACT.sub("[removed]", "rent of 12000 for May") == "rent of 12000 for May"

SCHEMA = """
CREATE TABLE funder (id TEXT PRIMARY KEY, kind TEXT, detail TEXT, kind_basis TEXT, status TEXT);
-- Industry (a hidden noun): the shared list (data/registry/industries.json) and the published tags
-- (data/money/industry/assignments.csv: two raters agreeing, with their evidence; memory-only tags are held).
CREATE TABLE industry (id TEXT PRIMARY KEY, name TEXT, description TEXT, not_included TEXT, decided_by TEXT, source TEXT);
CREATE TABLE funder_industry (funder_id TEXT PRIMARY KEY, industry_id TEXT, kind TEXT, behind TEXT, decided_by TEXT, basis TEXT, source TEXT);
-- A funder id merged into another by the user's "same funder" ruling: the old id points to the one kept.
-- from_name/kind/detail/total: what the merged id was on its own, so a parent organisation's page can list the
-- names folded into it (its PAC, other spellings) with their own kind and dollars (user, 2026-12-19).
CREATE TABLE funder_merge (from_id TEXT PRIMARY KEY, into_id TEXT, ruling TEXT, from_name TEXT, from_kind TEXT,
                           from_detail TEXT, from_total REAL);
CREATE TABLE campaign_committee (id TEXT PRIMARY KEY, member_id TEXT, jurisdiction TEXT, code TEXT, name_raw TEXT,
                                 evidence TEXT, status TEXT);
CREATE TABLE contribution (funder_id TEXT, committee_id TEXT, member_id TEXT, jurisdiction TEXT, body TEXT,
                           date TEXT, amount REAL, report_id TEXT, raw_donor_name TEXT, source TEXT, donor_id TEXT, politician_id TEXT);
-- politician_id: whose committee received it (a member's id for a member, blank member_id otherwise).
-- committee_politician: every candidate committee whose money is loaded, and the politician it belongs to.
CREATE TABLE committee_politician (code TEXT PRIMARY KEY, politician_id TEXT, member_id TEXT, name TEXT, office TEXT);
-- donor_id: the donor's id before any ruling merged it (funder_id is after); blank in the small-gift aggregate.
-- Spending: Schedule D payments by the member's candidate committees (latest version of each report). payee_committee
-- is the committee type when the payee's name is a registered committee's name, else ''. purpose_raw is the
-- committee's own words. category is the spending category of that purpose (data/money/spending/assignments.csv,
-- matched case- and space-insensitively); '' when the purpose has not been sorted yet.
CREATE TABLE payment (committee_id TEXT, member_id TEXT, jurisdiction TEXT, body TEXT, date TEXT, amount REAL,
                      payee_raw TEXT, payee_is_individual INTEGER, payee_committee TEXT, purpose_raw TEXT,
                      report_id TEXT, source TEXT, politician_id TEXT, category TEXT);
CREATE INDEX payment_member ON payment (member_id);
CREATE INDEX payment_politician ON payment (politician_id);
CREATE INDEX contribution_member ON contribution (member_id);
CREATE INDEX contribution_funder ON contribution (funder_id);
CREATE INDEX contribution_politician ON contribution (politician_id);
"""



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
    words = L._words
    short = lambda s: sum(w in ABBREV for w in words(s))
    better = Counter({s: n for s, n in spellings.items() if short(s) < short(name) and spelled_out(L.norm_org(s)) == spelled_out(L.norm_org(name))
                      and ("pac" in words(s)) == ("pac" in words(name))})
    return min(better, key=lambda s: (short(s), s.isupper(), -better[s], s)) if better else name


@functools.cache
def iso(mdy):
    """'06/11/2025' -> '2025-06-11'; '' if it is not a date."""
    try:
        return datetime.datetime.strptime(mdy.strip()[:10], "%m/%d/%Y").date().isoformat()
    except ValueError:
        return ""


def write_csv(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows([r[c] for c in cols] if isinstance(r, dict) else r for r in rows)


def keep_answers(path, cols, rows, keys, unordered=False):
    """rows for a review file, with the person's answers (last column) carried over from the file already on
    disk, matched on the key columns. Answered rows that are no longer proposed are kept at the end."""
    rows = [[r[c] for c in cols] if isinstance(r, dict) else list(r) for r in rows]
    key = (lambda v: tuple(sorted(v))) if unordered else tuple
    if not path.exists():
        return rows
    with open(path, encoding="utf-8", newline="") as f:
        old = {key(r[k] for k in keys): r for r in csv.DictReader(f) if r.get(cols[-1], "").strip()}
    at = [cols.index(k) for k in keys]
    for r in rows:
        r[-1] = r[-1] or old.pop(key(str(r[i]) for i in at), {}).get(cols[-1], "")
    return rows + [[r.get(c, "") for c in cols] for r in old.values()]


def load_reports(folders):
    reports, bad = [], 0
    for fo in folders:
        for r in L.read_cols(fo / "Report.csv", L.REPORT_COLS):
            if r is None or not r["ReportId"].isdigit() or not r["AmendmentCount"].isdigit():
                bad += 1
                continue
            r["folder"] = fo.name
            if not L.is_test(r):
                reports.append(r)
    return reports, bad


def _month(job):
    """One month's file in a worker process: (rows of the kept reports, {what was counted}, whether the file exists)."""
    path, cols, ids = job
    if not path.exists():
        return [], 0, 0, False
    rows = list(L.read_cols(path, cols))
    return [r for r in rows if r and r["ReportId"] in ids], len(rows), sum(r is None for r in rows), True


def each_month(folders, name, cols, kept):
    """_month() for every folder, in the folders' order; read by several processes, since most of the build's time is parsing."""
    with ProcessPoolExecutor(8) as pool:
        yield from pool.map(_month, [(fo / name, cols, frozenset(kept)) for fo in folders])


def load_contributions(folders, kept, m):
    """Schedule A lines of the kept reports. kept: {ReportId: report row}. Returns the list of line dicts."""
    lines = []
    for rows, n, bad, _ in each_month(folders, "ScheduleA.csv", L.SCHED_A_COLS, kept):
        m["schedule_a_rows_unparseable"] += bad
        m["schedule_a_rows_read"] += n - bad
        for a in rows:
            try:
                amount = float(a["Amount"])
            except ValueError:
                m["lines_dropped_amount_not_a_number"] += 1
                continue
            a["amount"], a["date"], a["rep"] = amount, iso(a["TransactionDate"]), kept[a["ReportId"]]
            lines.append(a)
    return lines


def load_payments(folders, kept, m):
    """Schedule D lines (payments made) of the kept reports. A month without ScheduleD.csv on disk is counted, not
    guessed (governments/us-va/fetch/money_fetch.py 2012_03 2026_12 ScheduleD.csv fetches them)."""
    lines = []
    for rows, _, bad, there in each_month(folders, "ScheduleD.csv", L.SCHED_D_COLS, kept):
        m["payment_months_not_on_disk"] += not there
        m["schedule_d_rows_unparseable"] += bad
        for d in rows:
            try:
                d["amount"] = float(d["Amount"])
            except ValueError:
                m["payments_dropped_amount_not_a_number"] += 1
                continue
            d["date"], d["rep"] = iso(d["TransactionDate"]), kept[d["ReportId"]]
            lines.append(d)
    return lines


def drop_large_report_repeats(lines, m):
    """A 'Large Contribution Report' is an early notice of a gift that the committee's next regular report
    lists again. Drop a large-report line when its date falls inside the period of a kept regular report of
    the same committee; keep it when no regular report covers that date yet."""
    periods = defaultdict(set)
    regular = Counter()
    for a in lines:
        r = a["rep"]
        if r["FilingType"] == "Report":
            periods[r["CommitteeCode"]].add((r["StartDate"][:10], r["EndDate"][:10]))
            regular[(r["CommitteeCode"], a["date"], a["amount"], a["key"])] += 1
    out = []
    for a in lines:
        r = a["rep"]
        if r["FilingType"] == "Report":
            out.append(a)
            continue
        m["large_report_lines"] += 1
        if any(s <= a["date"] <= e for s, e in periods[r["CommitteeCode"]]):
            m["large_report_lines_dropped_as_covered"] += 1
            k = (r["CommitteeCode"], a["date"], a["amount"], a["key"])
            if regular[k] > 0:
                regular[k] -= 1
                m["large_report_lines_dropped_and_found_in_regular_report"] += 1
        else:
            m["large_report_lines_kept_not_yet_covered"] += 1
            out.append(a)
    return out


def check_against_schedule_g(lines_by_report, kept, m, folder="2025_07"):
    """Self-check on one month: our Schedule A sum per report equals the report's own ScheduleATotal."""
    path = RAW / folder / "ScheduleG.csv"
    if not path.exists():
        m["schedule_g_check"] = "skipped: ScheduleG.csv for 2025_07 not on disk"
        return
    n = ok = 0
    for g in L.read_cols(path, ("ReportId", "ScheduleACount", "ScheduleATotal")):
        if g is None or g["ReportId"] not in kept:
            continue
        n += 1
        got = lines_by_report.get(g["ReportId"], [])
        ok += abs(sum(got) - float(g["ScheduleATotal"] or 0)) < 0.005
        m["schedule_g_check_reports_same_line_count"] += len(got) == int(g["ScheduleACount"] or 0)
    m["schedule_g_check_reports"] = n
    m["schedule_g_check_reports_equal"] = ok
    assert n == 0 or ok / n >= 0.98, f"Schedule A sums disagree with Schedule G on {n - ok} of {n} reports"


REGISTER = W / "data/money/private/individual_ids.csv"  # (name, ZIP key) -> id; holds ZIP codes, so out of git


def assign_ids(groups, base=None, register=REGISTER):
    """groups: {key: [lines]}. Returns {key: funder id}. Organisations: a hash of the normalised name.
    Individuals: a hash of the normalised name plus a counter over the ZIP codes that name appears with. Once given,
    an individual's id is kept in the register and never changes; a new one takes the next counter for its name, in
    order of first gift date. An empty register is seeded with the ids the members-only build gave (base: the same
    groups restricted to gifts to members' committees), which are the ids the ledger and published data use."""
    held = {}
    if register.exists():
        with open(register, encoding="utf-8", newline="") as f:
            held = {(r["name"], r["zip_key"]): r["id"] for r in csv.DictReader(f)}
    elif base is not None:
        held = {k: v for k, v in counter_ids(base).items() if k[0] == "i"}
        held = {(k[1], k[2]): v for k, v in held.items()}
    ids, new = {}, defaultdict(list)
    for key in groups:
        if key[0] == "o":
            ids[key] = "funder-" + L.name_hash("o", key[1])
        elif (key[1], key[2]) in held:
            ids[key] = held[(key[1], key[2])]
        else:
            new[key[1]].append(key)
    top = defaultdict(int)  # by the hash, not the name: among some hundred thousand names two can share one
    for i in held.values():
        of, n = i.rsplit("-", 1)
        top[of] = max(top[of], int(n))
    for name, keys in new.items():
        of = f"funder-{L.name_hash('i', name)}"
        for k in sorted(keys, key=lambda k: (min(a["date"] for a in groups[k]), k[2])):
            top[of] += 1
            ids[k] = held[(k[1], k[2])] = f"{of}-{top[of]}"
    assert len(set(held.values())) == len(held), "two individuals given one id"
    register.parent.mkdir(parents=True, exist_ok=True)
    with open(register, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "zip_key", "id"])
        w.writerows(sorted((n, z, i) for (n, z), i in held.items()))
    return ids


def counter_ids(groups):
    """The ids as first given, before the register: a counter over a name's ZIP codes by first gift date."""
    ids, by_name = {}, defaultdict(list)
    for key in groups:
        if key[0] == "o":
            ids[key] = "funder-" + L.name_hash("o", key[1])
        else:
            by_name[key[1]].append(key)
    for name, keys in by_name.items():
        keys.sort(key=lambda k: (min(a["date"] for a in groups[k]), k[2]))
        for n, k in enumerate(keys, 1):
            ids[k] = f"funder-{L.name_hash('i', name)}-{n}"
    assert len(set(ids.values())) == len(ids), "funder id collision"
    assert all(SAFE_ID.fullmatch(i) for i in ids.values())
    return ids


def rulings(review, ledger_path):
    """The funder rulings in force, from the ledger (raters/ledger.py): (same pairs, different pairs), each a list
    of (id, id, basis). Decisions the user wrote into the review file since the last build are added to the ledger
    first, so the review file stays the place to rule and the ledger the record the build reads."""
    if review.exists():
        with open(review, encoding="utf-8", newline="") as f:
            new = [(r["funder_a_id"], r["funder_b_id"], r["same_funder_your_decision"]) for r in csv.DictReader(f)]
        added = LG.import_review(ledger_path, "funder", new, str(review.relative_to(W)))
        if added:
            print(f"ledger: {added} new funder rulings from {review.name}")
    rows = LG.load(ledger_path)
    now = LG.current(rows, "funder")
    LG.groups(rows, "funder")  # the generic contradiction check
    same = [(a, b, r["basis"]) for (a, b), r in now.items() if r["relation"] == "same"]
    diff = [(a, b, r["basis"]) for (a, b), r in now.items() if r["relation"] == "different"]
    return same, diff


def merge_plan(same, diff, totals):
    """same, diff: [(id, id, answer)]. totals: {id: dollars} for the funders in this build. Returns {id: (id kept,
    answer)} for every id merged into another. The id kept in a group is the one with the most dollars (ties: the
    smaller id). Pairs naming an id not in this build are skipped. Fails if two ids ruled different would end up
    in one group: that is a contradiction for the user to settle, never guessed."""
    parent = {}
    def find(x):
        while parent.get(x, x) != x:
            x = parent[x]
        return x
    why = {}
    for a, b, ans in same:
        if a in totals and b in totals:
            parent[find(a)] = find(b)
            why[a] = why[b] = ans
    clash = [(a, b) for a, b, _ in diff if a in totals and b in totals and find(a) == find(b)]
    assert not clash, f"ruled different but joined by 'same' rulings: {clash}"
    groups = defaultdict(list)
    for x in why:  # every id named in a "same" pair of this build
        groups[find(x)].append(x)
    plan = {}
    for members in groups.values():
        keep = min(set(members), key=lambda x: (-totals[x], x))
        plan.update({x: (keep, why[x]) for x in set(members) if x != keep})
    return plan


# Spelled-out forms, used only to find possible duplicates (never to group): "VA Beer" meets "Virginia Beer".
ABBREV = {"va": "virginia", "assoc": "association", "assn": "association", "asso": "association",
          "intl": "international", "natl": "national", "amer": "american", "govt": "government", "mgmt": "management",
          "svc": "services", "svcs": "services", "dept": "department", "bros": "brothers", "ctr": "center",
          "cmte": "committee", "mfg": "manufacturing"}


def spelled_out(norm):
    return " ".join(ABBREV.get(w, w) for w in norm.split())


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


def near_matches(funders):
    """Possible same funder, for a person to decide; nothing here is merged. Every funder is compared with every
    other funder of the same type (individual or not) whose name, with abbreviations spelled out, shares its first
    word: listed when one name's words start the other's, the spelled-out names are equal, or the spelling is
    similar (organisations: ratio >= 0.85; individuals: every word close). Individuals with the same name under
    another ZIP code are listed too, and a name flagged individual in one place and not in another.
    Each pair is listed once, the funder with more dollars as A; sorted by A's dollars, then B's."""
    fs = sorted((f for f in funders.values() if f["id"] != SMALL), key=lambda f: (-f["total"], f["id"]))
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


def build():
    assert DB.exists(), "run governments/us-va/normalize/build_db.py first"
    OUT.mkdir(parents=True, exist_ok=True)
    m = Counter()  # measurements, written to data/money/measurements.json
    folders = sorted(p for p in RAW.iterdir() if MONTHS.match(p.name) and (p / "Report.csv").exists()
                     and (p / "ScheduleA.csv").exists())
    reports, bad = load_reports(folders)
    m["months_loaded"], m["report_rows_unparseable"], m["report_versions"] = len(folders), bad, len(reports)

    con = sqlite3.connect(DB)
    members = [(i, n.strip(), b, p) for i, n, b, p in con.execute("SELECT lis_id, name_raw, body, party FROM member")]
    body_of = {i: b for i, _, b, _ in members}
    display = dict(con.execute("SELECT id, name FROM names WHERE kind = 'legislator' AND valid_to IS NULL"))

    # ---- step 2: committees to members
    confirmed, older = {}, {}  # the user's rulings on members the name rule would not match
    if (OUT / "confirmed_committees.csv").exists():
        with open(OUT / "confirmed_committees.csv", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                lis_id = P.KEPT.get(r["member_id"], r["member_id"]).split("-")[-1]
                confirmed[r["committee_code"]] = lis_id
                older[r["committee_code"]] = (lis_id, r["evidence"] or f"by the {r['decided_by']}")
    for r in reports:  # a candidate the ledger says is a member: the committee is that member's, whatever office it is for
        if r["CommitteeType"].strip().lower().startswith("candidate") and P.five(r["OfficeSought"], r["CommitteeName"]):
            pid = P.politician_id(re.sub(r"\s+", " ", r["CandidateName"]).strip())
            if pid.startswith(f"{JUR}-member-"):
                confirmed.setdefault(r["CommitteeCode"], pid.split("-")[-1])
                older.setdefault(r["CommitteeCode"], (pid.split("-")[-1], "the ledger says this candidate is the member"))
    matches, unmatched = [], [{"lis_id": i, "name": n} for i, n, _, _ in members]
    for since in (RECENT, "2022-01-01", PERIOD_FROM):  # a seat's number changed in 2022, and names repeat over the years: the newest filings that name a member decide
        taken = {x["committee_code"] for x in matches}
        rows = [r for r in reports if r["folder"] >= since[:7].replace("-", "_") and r["CommitteeCode"] not in taken]
        found, unmatched = L.match_committees([(u["lis_id"], u["name"]) for u in unmatched], rows, {c: i for c, i in confirmed.items() if i in {u["lis_id"] for u in unmatched}})
        matches += found
    last = {r["CommitteeCode"]: r for r in sorted(reports, key=lambda r: int(r["ReportId"]))}
    taken, of = {x["committee_code"] for x in matches}, {x["lis_id"]: x for x in matches}
    matches += [{**of[i], "committee_code": c, "committee_name": last[c]["CommitteeName"].strip(), "candidate_name": last[c]["CandidateName"].strip(), "evidence": "confirmed: " + why, "chamber": L.chamber(last[c]["OfficeSought"], last[c]["CommitteeName"]),
                 "rows": sum(r["CommitteeCode"] == c for r in reports)} for c, (i, why) in older.items() if c not in taken and i in of]  # an earlier committee of a member matched above
    owner = {}
    for x in matches:
        assert x["committee_code"] not in owner, f"{x['committee_code']} matched two members"
        owner[x["committee_code"]] = x["lis_id"]
    mid = lambda lis_id: f"{JUR}-member-{lis_id}"
    write_csv(OUT / "committee_member.csv",
              ["committee_code", "committee_name", "candidate_name_in_reports", "committee_chamber", "member_id",
               "party", "district", "districts_seen", "evidence", "report_rows", "status"],
              [[x["committee_code"], x["committee_name"], x["candidate_name"], x["chamber"], mid(x["lis_id"]), x["party"],
                x["district"], x["districts_seen"], x["evidence"], x["rows"], STATUS] for x in matches])
    by_member = defaultdict(list)
    for x in matches:
        by_member[x["lis_id"]].append(x)
    write_csv(OUT / "member_party.csv", ["member_id", "party", "district", "source_rows_count", "districts_seen", "committees"],
              [[mid(i), xs[0]["party"], xs[0]["district"], sum(x["rows"] for x in xs), xs[0]["districts_seen"],
                " ".join(x["committee_code"] for x in xs)] for i, xs in sorted(by_member.items())])
    # for each unmatched member, the candidate committees a person could look at (same last name, any office)
    lasts = defaultdict(set)
    for r in reports:
        if r["CommitteeType"] == "Candidate Campaign Committee" and r["CandidateName"].strip():
            lasts[L.person_key(r["CandidateName"])[0]].add(
                f"{r['CommitteeCode']} | {r['CommitteeName'].strip()} | {r['CandidateName'].strip()} | {r['Party']} | "
                f"office: {r['OfficeSought'].strip() or '(blank)'} | district: {r['District'].strip() or '(blank)'}")
    write_csv(OUT / "unmatched_members.csv", ["member_id", "name", "reason", "same_last_name_candidate_committees", "your_decision"],
              [[mid(u["lis_id"]), u["name"], u["reason"],
                " ;; ".join(sorted(lasts[L.person_key(u["name"])[0]])[:12]), ""] for u in unmatched])
    for body, letter in (("House", "H"), ("Senate", "S")):
        m[f"members_{body}"] = sum(b == body for _, _, b, _ in members)
        m[f"members_matched_{body}"] = sum(i[0] == letter for i in by_member)
    m["committees_matched"] = len(owner)
    m["matches_by_rule"] = dict(Counter(x["evidence"] for x in matches))
    # every other candidate committee for the five offices (candidates who are not members, losers included): its money
    # is filed under a politician id from the name on its latest report (build_politicians.py uses the same id)
    other = {}
    for r in reports:
        code = r["CommitteeCode"]
        if code not in owner and r["CommitteeType"].strip().lower().startswith("candidate") and P.five(r["OfficeSought"], r["CommitteeName"]):
            if code not in other or int(r["ReportId"]) > int(other[code]["ReportId"]):
                other[code] = r
    rec = {code: (mid(lis), mid(lis), body_of[lis]) for code, lis in owner.items()}  # committee -> (politician, member, body)
    for code, r in other.items():
        o = P.five(r["OfficeSought"], r["CommitteeName"])
        rec[code] = (P.politician_id(re.sub(r"\s+", " ", r["CandidateName"]).strip()), "", "Senate" if o == "Senator" else "House" if o == "Delegate" else "statewide")
    m["other_candidate_committees"] = len(other)

    # ---- step 3: contributions, latest version of each report only
    latest = L.latest(reports)
    kept = {r["ReportId"]: r for r in latest.values() if r["CommitteeCode"] in rec}
    m["report_versions_of_matched_committees"] = sum(r["CommitteeCode"] in rec for r in reports)
    m["reports_kept_latest_version"] = len(kept)
    lines = load_contributions(folders, kept, m)
    m["lines_in_kept_reports"] = len(lines)
    by_report = defaultdict(list)
    for a in lines:
        by_report[a["ReportId"]].append(a["amount"])
        a["key"] = L.funder_key(a, a["rep"]["CommitteeCode"])
    check_against_schedule_g(by_report, kept, m)
    lines = drop_large_report_repeats(lines, m)
    # money moved between one candidate's own committees is not a gift from a funder
    # (a middle initial does not make it another campaign: "Friends of Amanda F. Chase" is Amanda Chase's own)
    own_name = lambda n: " ".join(w for w in L.norm_org(n).split() if len(w) > 1)
    assert own_name("Friends of Amanda F. Chase") == own_name("Friends of Amanda Chase") != own_name("Friends of Amanda Chaser")
    own = defaultdict(set)
    for x in matches:
        own[mid(x["lis_id"])] |= {own_name(n) for n in x["committee_name"].split(" / ")}
    for code, r in other.items():
        own[rec[code][0]] |= {own_name(n) for n in r["CommitteeName"].split(" / ")}
    is_own = lambda a: own_name(L.raw_name(a)) in own[rec[a["rep"]["CommitteeCode"]][0]]
    m["lines_dropped_from_members_own_committee"] = sum(map(is_own, lines))
    m["dollars_dropped_from_members_own_committee"] = round(sum(a["amount"] for a in lines if is_own(a)), 2)
    lines = [a for a in lines if not is_own(a)]
    before = len(lines)
    last_day = max(r["SubmittedDate"][:10] for r in reports)
    lines = [a for a in lines if PERIOD_FROM <= a["date"] <= last_day]
    m["lines_dropped_dated_outside_period_or_undated"] = before - len(lines)
    m["contributions_loaded"] = len(lines)
    m["dollars_loaded"] = round(sum(a["amount"] for a in lines), 2)
    m["contributions_with_negative_amount"] = sum(a["amount"] < 0 for a in lines)

    # ---- steps 4 and 5: funders
    registered = {}
    for r in reports:  # every committee registered with the Department, by normalised name
        registered.setdefault(L.norm_org(r["CommitteeName"]), L.COMMITTEE_TYPE.get(r["CommitteeType"], "PAC"))
    registered.pop("", None)
    groups = defaultdict(list)
    for a in lines:
        a["raw"] = CONTACT.sub("[removed]", L.raw_name(a)) or "(no name given)"
        groups[a["key"]].append(a)
    member_codes = {c for c, (_, member, _) in rec.items() if member}
    base = {k: [a for a in rows if a["rep"]["CommitteeCode"] in member_codes] for k, rows in groups.items()}
    ids = assign_ids(groups, {k: v for k, v in base.items() if v})
    funders = {}
    for key, rows in groups.items():
        spell = Counter(a["raw"] for a in rows)
        kind, detail, basis = L.kind_of(key[0] == "i", list(spell), registered)
        funders[ids[key]] = {"id": ids[key], "key": key, "norm": key[1], "kind": kind, "detail": detail, "basis": basis,
                             "spellings": spell, "name": by_count(spell)[0][0], "rows": rows,
                             "total": sum(a["amount"] for a in rows), "small": False}
    for f in funders.values():  # each funder as it stood before any merge
        f["parts"] = [{"id": f["id"], "name": f["name"], "kind": f["kind"], "detail": f["detail"],
                       "total": round(f["total"], 2)}]
    # the user's "same funder" rulings: fold each merged funder into the one kept
    # Among merged ids, the one kept is the one with the most dollars since RECENT, as when the ids were first published; older gifts change no id.
    lately = {i: sum(a["amount"] for a in f["rows"] if a["date"] >= RECENT) for i, f in funders.items()}
    merged = merge_plan(*rulings(OUT / "possible_same_funder.csv", LG.path(W)), {i: f["total"] + 1e9 * max(0, lately[i]) for i, f in funders.items()})
    for old, (keep, _) in merged.items():
        f, g = funders.pop(old), funders[keep]
        g["rows"] += f["rows"]
        g["spellings"] += f["spellings"]
        g["total"] += f["total"]
        g["parts"] += f["parts"]
    shown = {}
    if (OUT / "shown_names.csv").exists():
        with open(OUT / "shown_names.csv", encoding="utf-8", newline="") as fh:
            shown = {r["funder_id"]: r["shown_name"] for r in csv.DictReader(fh)}
    for f in funders.values():
        f["name"] = shown_name(f["spellings"], [x["id"] for x in f["parts"]], shown)
    m["funders_shown_under_a_name_two_raters_picked"] = sum(
        any(shown.get(x["id"]) == f["name"] for x in f["parts"]) for f in funders.values())
    m["funders_merged_by_user_ruling"] = len(merged)
    m["funder_groups_after_merges"] = len(funders)
    for f in funders.values():
        f["small"] = f["kind"] == "individual" and f["total"] < FLOOR
    m["raw_spellings"] = len({(a["raw"], a["key"][0], a["key"][2]) for a in lines})
    m["funder_groups"] = len(funders)
    m["funder_groups_with_more_than_one_spelling"] = sum(len(f["spellings"]) > 1 for f in funders.values())
    m["distinct_raw_names_organisations"] = len({a["raw"] for a in lines if a["key"][0] == "o"})
    m["organisation_groups"] = sum(f["key"][0] == "o" for f in funders.values())
    m["individual_groups"] = sum(f["key"][0] == "i" for f in funders.values())
    m["individual_groups_with_no_zip_kept_inside_one_committee"] = sum(f["key"][2].startswith("committee ") for f in funders.values())
    m["individuals_under_100_folded_into_aggregate"] = sum(f["small"] for f in funders.values())
    m["funders_by_kind"] = dict(Counter(f["kind"] + (": " + f["detail"] if f["detail"] else "") for f in funders.values() if not f["small"]))
    m["kind_basis"] = dict(Counter(f["basis"] for f in funders.values()))

    # review files: fuzzy near-matches, my own 50-group inspection sample, 40 groups for the user
    named = {i: f for i, f in funders.items() if not f["small"]}
    near = near_matches({i: f for i, f in named.items() if lately.get(i, 0) >= FLOOR or f["total"] >= WORTH_ASKING})
    pair_cols = ["funder_a_id", "name_a", "kind_a", "total_a", "funder_b_id", "name_b", "kind_b", "total_b", "why_listed",
                 "same_funder_your_decision"]
    held = LG.current(LG.load(LG.path(W)), "funder")
    listed = keep_answers(OUT / "possible_same_funder.csv", pair_cols, near, ["funder_a_id", "funder_b_id"], unordered=True)
    for r in listed:  # a pair the ledger has ruled shows that ruling
        h = held.get((r[0], r[4])) or held.get((r[4], r[0]))
        r[-1] = r[-1] or (h["basis"] if h else "")
    write_csv(OUT / "possible_same_funder.csv", pair_cols, listed)
    m["possible_same_funder_pairs"] = len(near)
    m["possible_same_funder_pairs_by_reason"] = dict(Counter(re.sub(r" \(\d\.\d\d\)", "", r[8]) for r in near))
    show = lambda f: [f["id"], f["kind"], f["detail"], round(f["total"], 2), len(f["rows"]),
                      len({a["rep"]["CommitteeCode"] for a in f["rows"]}),
                      " | ".join(f"{s} ({n})" for s, n in by_count(f["spellings"]))]
    cols = ["funder_id", "kind", "detail", "total", "gifts", "committees_given_to", "spellings_with_line_counts"]
    multi = sorted(i for i, f in named.items() if len(f["spellings"]) > 1)
    inspect_ids = random.Random(20261218).sample(multi, min(50, len(multi)))
    write_csv(OUT / "inspection_sample_50.csv", cols, [show(named[i]) for i in inspect_ids])
    hand = random.Random(40).sample(sorted(named), min(40, len(named)))
    hand_cols = cols + ["status", "one_funder_your_judgment"]
    write_csv(OUT / "handcheck_funders.csv", hand_cols,
              keep_answers(OUT / "handcheck_funders.csv", hand_cols, [show(named[i]) + [STATUS, ""] for i in hand], ["funder_id"]))

    # ---- step 6: database
    con.executescript("DROP TABLE IF EXISTS funder; DROP TABLE IF EXISTS campaign_committee; "
                      "DROP TABLE IF EXISTS contribution; DROP TABLE IF EXISTS funder_merge; DROP TABLE IF EXISTS payment; DROP TABLE IF EXISTS committee_politician; DROP TABLE IF EXISTS industry; DROP TABLE IF EXISTS funder_industry; DELETE FROM names WHERE kind = 'funder';" + SCHEMA)
    con.executemany("INSERT INTO committee_politician VALUES (?,?,?,?,?)",
                    [(x["committee_code"], mid(x["lis_id"]), mid(x["lis_id"]), x["committee_name"], "member's committee") for x in matches]
                    + [(code, rec[code][0], "", re.sub(r"\s+", " ", r["CandidateName"]).strip(), P.five(r["OfficeSought"], r["CommitteeName"]))
                       for code, r in other.items()])
    for x in matches:
        con.execute("INSERT INTO campaign_committee VALUES (?,?,?,?,?,?,?)",
                    (f"{JUR}-cf-{x['committee_code']}", mid(x["lis_id"]), JUR, x["committee_code"], x["committee_name"],
                     x["evidence"], STATUS))
    part = {x["id"]: x for f in funders.values() for x in f["parts"]}
    con.executemany("INSERT INTO funder_merge VALUES (?,?,?,?,?,?,?)",
                    [(old, keep, ans, part[old]["name"], part[old]["kind"], part[old]["detail"], part[old]["total"])
                     for old, (keep, ans) in sorted(merged.items())])
    m["merged_funders_including_a_political_committee_and_an_organisation"] = sum(
        len({x["kind"] for x in f["parts"]} & {"political committee", "business or organisation"}) == 2
        for f in funders.values())
    con.execute("INSERT INTO funder VALUES (?,?,?,?,?)", (SMALL, "individual", "", "IsIndividual flag in Schedule A",
                                                         "aggregate of individuals whose gifts total under $100"))
    con.execute("INSERT INTO names VALUES (?,?,?,?,NULL,?,?)", (SMALL, "funder", SMALL_NAME, PERIOD_FROM, JUR, "governments/us-va/normalize/build_money.py"))
    for f in funders.values():
        fid = SMALL if f["small"] else f["id"]
        if not f["small"]:
            con.execute("INSERT INTO funder VALUES (?,?,?,?,?)", (fid, f["kind"], f["detail"], f["basis"], STATUS))
            first = {}
            for a in sorted(f["rows"], key=lambda a: a["date"]):
                first.setdefault(a["raw"], a)
            for s, a in first.items():
                con.execute("INSERT INTO names VALUES (?,?,?,?,NULL,?,?)",
                            (fid, "funder", s, a["date"], JUR, f"{SOURCE}{a['rep']['folder']}/ScheduleA.csv report {a['ReportId']}"))
        for a in f["rows"]:
            pid, member, body = rec[a["rep"]["CommitteeCode"]]
            con.execute("INSERT INTO contribution VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (fid, f"{JUR}-cf-{a['rep']['CommitteeCode']}", member, JUR, body, a["date"],
                         a["amount"], a["ReportId"], "" if f["small"] else a["raw"],
                         f"https://cfreports.elections.virginia.gov/Report/Index/{a['ReportId']}", "" if f["small"] else ids[a["key"]], pid))
    reg = [e for e in json.loads((W / "data/registry/industries.json").read_text())["industries"] if e["status"] != "merged"]
    con.executemany("INSERT INTO industry VALUES (?,?,?,?,?,?)", [(e["id"], e["name"], e["description"], e["not_included"], e["decided_by"], e["source"]) for e in reg])
    industry_name = {e["id"]: e["name"] for e in reg}
    with open(W / "data/money/industry/assignments.csv", newline="", encoding="utf-8") as f:
        tags = {r["funder_id"]: r for r in csv.DictReader(f)}
    con.executemany("INSERT INTO funder_industry VALUES (?,?,?,?,?,?,?)", [(k, r["industry"], r["kind"], r["behind"], r["decided_by"], r["basis"], r["source"]) for k, r in tags.items()])
    m["industry_tags_published"] = len(tags)
    about = {}
    if (W / "data/money/industry/described.csv").exists():  # funder_descriptions.py apply: a description rater 2 found supported
        with open(W / "data/money/industry/described.csv", newline="", encoding="utf-8") as f:
            about = {r["funder_id"]: {"text": r["description"], "source": r["description_source"], "decided_by": "two raters (written, then checked against the page)"}
                     for r in csv.DictReader(f) if r["description"]}
    m["descriptions_published"] = len(about)
    industry_of = lambda fid: {"id": tags[fid]["industry"], "name": industry_name[tags[fid]["industry"]], "behind": tags[fid]["behind"], "source": tags[fid]["source"]} if fid in tags else None
    payments = load_payments(folders, kept, m)
    with open(W / "data/money/spending/assignments.csv", newline="", encoding="utf-8") as f:
        category = {r["key"]: r["category"] for r in csv.DictReader(f)}
    alike = defaultdict(set)  # the same words with other punctuation or spacing: one category, when all spellings sorted so far agree on it
    for k, c in category.items():
        alike[L.purpose_key(k)].add(c)
    alike = {k: next(iter(cs)) for k, cs in alike.items() if k and len(cs) == 1}
    with open(W / "data/money/spending/categories.csv", newline="", encoding="utf-8") as f:
        category_name = {r["category_id"]: r["name"] for r in csv.DictReader(f)} | {"": "Not yet sorted"}
    for d in payments:
        (pid, member, body), payee = rec[d["rep"]["CommitteeCode"]], CONTACT.sub("[removed]", L.raw_name(d)) or "(no name given)"
        purpose = CONTACT.sub("[removed]", d["ItemOrService"].strip())
        con.execute("INSERT INTO payment VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (f"{JUR}-cf-{d['rep']['CommitteeCode']}", member, JUR, body, d["date"], d["amount"], payee,
                     int(d["IsIndividual"].strip().lower() == "true"), "" if d["IsIndividual"].strip().lower() == "true" else registered.get(L.norm_org(payee), ""),
                     purpose, d["ReportId"],
                     f"https://cfreports.elections.virginia.gov/Report/Index/{d['ReportId']}", pid, category.get(purpose.lower()) or alike.get(L.purpose_key(purpose), "")))
    m["payments"], m["payment_dollars"] = len(payments), round(sum(d["amount"] for d in payments), 2)
    m["payments_not_sorted"] = con.execute("SELECT COUNT(*) FROM payment WHERE category = ''").fetchone()[0]
    m["payments_to_registered_committees"] = con.execute("SELECT COUNT(*) FROM payment WHERE payee_committee != ''").fetchone()[0]
    con.commit()

    # ---- step 6: page data, read back from the database so the files and the tables cannot disagree
    period = {"from": PERIOD_FROM, "to": con.execute("SELECT MAX(date) FROM contribution").fetchone()[0],
              "reports_submitted_through": last_day}
    basis = ("Itemised cash contributions (Schedule A) to the candidate's campaign committees, latest version of "
             "each report. Gifts too small to be itemised and in-kind gifts are not included.")
    KINDS = (("individuals", "individual"), ("businesses_and_organisations", "business or organisation"),
             ("political_committees", "political committee"))
    name_of = {f["id"]: f["name"] for f in named.values()}
    name_of[SMALL] = SMALL_NAME
    kind_of = dict(con.execute("SELECT id, kind FROM funder"))
    for d in ("money", "funder"):
        shutil.rmtree(PAGE / d, ignore_errors=True)
        (PAGE / d).mkdir(parents=True)
    agg = con.execute("SELECT politician_id, member_id, funder_id, ROUND(SUM(amount), 2), COUNT(*), MIN(date), MAX(date) FROM contribution "
                      "GROUP BY politician_id, member_id, funder_id").fetchall()
    cand_name = {pid: shown_candidate(n) for _, pid, mem, n, _ in con.execute("SELECT * FROM committee_politician") if not mem}
    per_member, per_funder = defaultdict(list), defaultdict(list)
    for pid, member, fid, total, n, d0, d1 in agg:
        row = {"total": total, "gifts": n, "first_date": d0, "last_date": d1}
        per_member[pid].append({"id": fid, "name": name_of[fid], "kind": kind_of[fid], "industry": (industry_of(fid) or {}).get("name", ""), **row})
        per_funder[fid].append({"politician_id": pid, "member_id": member, "name": display.get(member) or cand_name.get(pid, ""), **row})
    their = defaultdict(list)  # politician -> its committees, as listed on the money page
    for x in matches:
        their[mid(x["lis_id"])].append({"id": f"{JUR}-cf-{x['committee_code']}", "name": x["committee_name"], "evidence": x["evidence"]})
    for code, r in sorted(other.items()):
        their[rec[code][0]].append({"id": f"{JUR}-cf-{code}", "name": r["CommitteeName"].strip(), "evidence": "the candidate's own committee"})
    in_top = set()
    for member_id in sorted(their):  # a politician: a member's id for a member
        assert SAFE_ID.fullmatch(member_id)
        fs = per_member.get(member_id, [])
        total = round(sum(f["total"] for f in fs), 2)
        by_kind = {}
        for label, kind in KINDS:
            t = round(sum(f["total"] for f in fs if f["kind"] == kind), 2)
            by_kind[label] = {"total": t, "share": round(t / total, 4) if total else 0}
        top = sorted((f for f in fs if f["id"] != SMALL), key=lambda f: (-f["total"], f["id"]))[:25]
        spent_total, spent_n = con.execute("SELECT ROUND(COALESCE(SUM(amount), 0), 2), COUNT(*) FROM payment WHERE politician_id = ?", (member_id,)).fetchone()
        purposes = lambda payee: [r[0] for r in con.execute(  # the payee's most common purposes, as the committee typed them
            "SELECT purpose_raw FROM payment WHERE politician_id = ? AND payee_raw = ? AND purpose_raw != '' GROUP BY purpose_raw "
            "ORDER BY COUNT(*) DESC, purpose_raw LIMIT 3", (member_id, payee))]
        payees = [{"name": n, "total": t, "payments": c, "committee": k, "purposes": purposes(n)} for n, t, c, k in con.execute(
            "SELECT payee_raw, ROUND(SUM(amount), 2) t, COUNT(*), MAX(payee_committee) FROM payment "
            "WHERE politician_id = ? GROUP BY payee_raw ORDER BY t DESC, payee_raw LIMIT 15", (member_id,)).fetchall()]
        by_category = [{"id": c, "name": category_name[c], "total": t, "payments": n} for c, t, n in con.execute(
            "SELECT category, ROUND(SUM(amount), 2) t, COUNT(*) FROM payment WHERE politician_id = ? GROUP BY category ORDER BY t DESC, category", (member_id,))]
        spent = {"total": spent_total, "payments": spent_n, "top_payees": payees, "by_category": by_category,
                 "to_committees": con.execute("SELECT ROUND(COALESCE(SUM(amount), 0), 2) FROM payment WHERE politician_id = ? AND payee_committee != ''", (member_id,)).fetchone()[0]}
        in_top |= {f["id"] for f in top}
        (PAGE / "money" / f"{member_id}.json").write_text(json.dumps({
            "member_id": member_id if member_id.startswith(f"{JUR}-member-") else "", "politician_id": member_id, "period": period, "basis": basis, "status": STATUS, "total_raised": total,
            "contributions": sum(f["gifts"] for f in fs), "by_kind": by_kind, "top_funders": top, "spent": spent,
            "committees": their[member_id],
            "source": SOURCE}, indent=1))
    for fid in sorted(in_top):
        f = named[fid]
        gave = sorted(per_funder[fid], key=lambda r: (-r["total"], r["politician_id"]))
        (PAGE / "funder" / f"{fid}.json").write_text(json.dumps({
            "id": fid, "name": f["name"], "kind": f["kind"], "detail": f["detail"], "kind_basis": f["basis"], "industry": industry_of(fid), "about": about.get(fid),
            "status": STATUS, "spellings": [s for s, _ in by_count(f["spellings"])], "period": period,
            # the funders merged into this one by the user's rulings (one entry, itself, if none), largest first
            "merged_from": sorted(f["parts"], key=lambda x: (-x["total"], x["id"])),
            "total_given": round(sum(r["total"] for r in gave), 2), "gave_to": gave, "source": SOURCE}, indent=1))
    m["member_files"], m["politician_files"], m["funder_files"] = len(by_member), len(their), len(in_top)
    m["members_matched_with_no_contribution_in_period"] = sum(mid(i) not in per_member for i in by_member)
    con.close()
    (OUT / "measurements.json").write_text(json.dumps(m, indent=1, sort_keys=True))
    for k, v in sorted(m.items()):
        print(f"{k}: {v}")


if __name__ == "__main__":
    build()
