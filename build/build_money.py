"""Campaign money, for any government: python3 -I build/build_money.py [government]

Run after build_issues.py. Reads the filings through the government's own load_money.py (governments/<id>/normalize/; what it must
give is in goal/README.md, "Money"), finds whose committee each one is, groups the donors, applies the ledger's rulings, and writes the
money tables (tables.MONEY), the page data under money/ and funder/, and the review files in the government's money folder. Touches
nothing else in the database but its own rows in names (kind 'funder'). Rules and measurements: data/money/METHOD.md.
"""
import csv, json, random, re, shutil, sqlite3, sys
from collections import Counter, defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(W / "build"), str(W / "raters")]  # -I leaves the script's folder off the path
import government as G  # noqa: E402
import ledger as LG  # noqa: E402
import names as L  # noqa: E402
import tables  # noqa: E402
sys.path.append(str(G.HOME / "normalize"))
import load_money as S  # noqa: E402  (this government's filings)
from names import CONTACT, SMALL, by_count, near_matches, shown_name  # noqa: E402

OUT, DB, PAGE, JUR = G.data("money"), G.DB, G.PAGE, G.PREFIX
STATUS = "matched by rule, not checked by a person"
SMALL_NAME = "Individuals giving under $100 in total"
FLOOR = 100.0
WORTH_ASKING = 25000.0  # a donor of earlier years only is looked at for possible duplicates from here up
SAFE_ID = re.compile(r"[A-Za-z0-9-]+")
def write_csv(path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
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
REGISTER = OUT / "private/individual_ids.csv"  # (name, ZIP key) -> id; holds ZIP codes, so out of git


def ids_elsewhere():
    """{(name, ZIP key): id} from every other government's register, the parent's first: one ledger rules on people for all of them, so
    one id must mean one person. An id two registers gave to two people stays with the first."""
    out, taken = {}, set()
    for g in sorted(G.HELD, key=lambda g: (not G.ID.startswith(g + "-"), g)):
        path = G.data("money", g) / "private/individual_ids.csv"
        for r in G.read_csv(path) if g != G.ID and path.exists() else []:
            k = (r["name"], r["zip_key"])
            if k not in out and r["id"] not in taken:
                out[k] = r["id"]
                taken.add(r["id"])
    return out


def assign_ids(groups, base=None, register=REGISTER, elsewhere=None):
    """groups: {key: [lines]}. Returns {key: funder id}. Organisations: a hash of the normalised name.
    Individuals: the id another government's register gave the same name and ZIP code (elsewhere: ids_elsewhere()), else
    a hash of the normalised name plus a counter over the ZIP codes that name appears with. Once given,
    an individual's id is kept in the register and never changes; a new one takes the next counter for its name, in
    order of first gift date. The first government's empty register is seeded with the ids the members-only build gave (base: the same
    groups restricted to gifts to members' committees), which are the ids the ledger and published data use."""
    held, elsewhere = {}, ids_elsewhere() if elsewhere is None else elsewhere
    if register.exists():
        with open(register, encoding="utf-8", newline="") as f:
            held = {(r["name"], r["zip_key"]): r["id"] for r in csv.DictReader(f)}
    elif base is not None and not elsewhere:
        held = {k: v for k, v in counter_ids(base).items() if k[0] == "i"}
        held = {(k[1], k[2]): v for k, v in held.items()}
    ids, new = {}, defaultdict(list)
    ours = set(held.values())
    for key in groups:
        if key[0] == "i" and key[1:] not in held and (known := elsewhere.get(key[1:])) and known not in ours:
            held[key[1:]] = known
        if key[0] == "o":
            ids[key] = "funder-" + L.name_hash("o", key[1])
        elif (key[1], key[2]) in held:
            ids[key] = held[(key[1], key[2])]
        else:
            new[key[1]].append(key)
    top = defaultdict(int)  # by the hash, not the name: among some hundred thousand names two can share one
    for i in (*held.values(), *elsewhere.values()):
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
    smaller id). An id not in this build is never kept or merged, but still links two that are: the ledger is shared, and the
    spelling that ties two names may be found only in another government. Fails if two ids ruled different would end up
    in one group: that is a contradiction for the user to settle, never guessed."""
    parent = {}
    def find(x):
        while parent.get(x, x) != x:
            x = parent[x]
        return x
    why = {}
    for a, b, ans in same:
        parent[find(a)] = find(b)
        why |= {x: ans for x in (a, b) if x in totals}
    clash = [(a, b) for a, b, _ in diff if a in totals and b in totals and find(a) == find(b)]
    assert not clash, f"ruled different but joined by 'same' rulings: {clash}"
    groups = defaultdict(list)
    for x in why:  # every id of this build named in a "same" pair
        groups[find(x)].append(x)
    plan = {}
    for members in groups.values():
        keep = min(set(members), key=lambda x: (-totals[x], x))
        plan.update({x: (keep, why[x]) for x in set(members) if x != keep})
    return plan


def build():
    assert DB.exists(), "run the government's load_votes.py and build_issues.py first"
    OUT.mkdir(parents=True, exist_ok=True)
    m = Counter()  # measurements, written to data/money/measurements.json
    reports = S.reports(m)
    m["report_versions"] = len(reports)

    con = sqlite3.connect(DB)
    members = [(i, n.strip(), b, p) for i, n, b, p in con.execute("SELECT id, name_raw, body, party FROM member")]
    sits = {b["name"]: b["letter"] for b in G.NAMES["bodies"]}
    body_of = {i: b for i, _, b, _ in members}
    display = dict(con.execute("SELECT id, name FROM names WHERE kind = 'legislator' AND valid_to IS NULL"))

    # ---- step 2: committees to members
    confirmed, older = {}, {}  # the user's rulings on members the name rule would not match
    if (OUT / "confirmed_committees.csv").exists():
        with open(OUT / "confirmed_committees.csv", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                who = L.KEPT.get(r["member_id"], r["member_id"])
                confirmed[r["committee_code"]] = who
                older[r["committee_code"]] = (who, r["evidence"] or f"by the {r['decided_by']}")
    for r in reports:  # a candidate the ledger says is a member: the committee is that member's, whatever office it is for
        if r["CommitteeType"] == "candidate" and r["office"]:
            pid = L.politician_id(re.sub(r"\s+", " ", r["CandidateName"]).strip())
            if pid.startswith(f"{JUR}-member-"):
                confirmed.setdefault(r["CommitteeCode"], pid)
                older.setdefault(r["CommitteeCode"], (pid, "the ledger says this candidate is the member"))
    matches, unmatched = [], [{"mid": i, "name": n} for i, n, _, _ in members]
    for since in S.SINCE:  # districts are redrawn and names repeat over the years: the newest filings that name a member decide
        taken = {x["committee_code"] for x in matches}
        rows = [r for r in reports if r["month"] >= since[:7] and r["CommitteeCode"] not in taken]
        found, unmatched = L.match_committees([(u["mid"], u["name"], sits[body_of[u["mid"]]]) for u in unmatched], rows, {c: i for c, i in confirmed.items() if i in {u["mid"] for u in unmatched}})
        matches += found
    last = {r["CommitteeCode"]: r for r in sorted(reports, key=lambda r: int(r["ReportId"]))}
    taken, of = {x["committee_code"] for x in matches}, {x["mid"]: x for x in matches}
    matches += [{**of[i], "committee_code": c, "committee_name": last[c]["CommitteeName"].strip(), "candidate_name": last[c]["CandidateName"].strip(), "evidence": "confirmed: " + why, "chamber": last[c]["body"],
                 "rows": sum(r["CommitteeCode"] == c for r in reports)} for c, (i, why) in older.items() if c not in taken and i in of]  # an earlier committee of a member matched above
    owner = {}
    for x in matches:
        assert x["committee_code"] not in owner, f"{x['committee_code']} matched two members"
        owner[x["committee_code"]] = x["mid"]
    write_csv(OUT / "committee_member.csv",
              ["committee_code", "committee_name", "candidate_name_in_reports", "committee_chamber", "member_id",
               "party", "district", "districts_seen", "evidence", "report_rows", "status"],
              [[x["committee_code"], x["committee_name"], x["candidate_name"], x["chamber"], x["mid"], x["party"],
                x["district"], x["districts_seen"], x["evidence"], x["rows"], STATUS] for x in matches])
    by_member = defaultdict(list)
    for x in matches:
        by_member[x["mid"]].append(x)
    write_csv(OUT / "member_party.csv", ["member_id", "party", "district", "source_rows_count", "districts_seen", "committees"],
              [[i, xs[0]["party"], xs[0]["district"], sum(x["rows"] for x in xs), xs[0]["districts_seen"],
                " ".join(x["committee_code"] for x in xs)] for i, xs in sorted(by_member.items())])
    # for each unmatched member, the candidate committees a person could look at (same last name, any office)
    lasts = defaultdict(set)
    for r in reports:
        if r["CommitteeType"] == "candidate" and r["CandidateName"].strip():
            lasts[L.person_key(r["CandidateName"])[0]].add(
                f"{r['CommitteeCode']} | {r['CommitteeName'].strip()} | {r['CandidateName'].strip()} | {r['Party']} | "
                f"office: {r['OfficeSought'].strip() or '(blank)'} | district: {r['District'].strip() or '(blank)'}")
    write_csv(OUT / "unmatched_members.csv", ["member_id", "name", "reason", "same_last_name_candidate_committees", "your_decision"],
              [[u["mid"], u["name"], u["reason"],
                " ;; ".join(sorted(lasts[L.person_key(u["name"])[0]])[:12]), ""] for u in unmatched])
    for body in G.BODIES:
        m[f"members_{body}"] = sum(b == body for _, _, b, _ in members)
        m[f"members_matched_{body}"] = sum(body_of[i] == body for i in by_member)
    m["committees_matched"] = len(owner)
    m["matches_by_rule"] = dict(Counter(x["evidence"] for x in matches))
    # every other candidate committee for the offices agreed (candidates who are not members, losers included): its money
    # is filed under a politician id from the name on its latest report (the government's load_elections.py uses the same id)
    other = {}
    for r in reports:
        code = r["CommitteeCode"]
        if code not in owner and r["CommitteeType"] == "candidate" and r["office"]:
            if code not in other or int(r["ReportId"]) > int(other[code]["ReportId"]):
                other[code] = r
    rec = {code: (who, who, body_of[who]) for code, who in owner.items()}  # committee -> (politician, member, body)
    for code, r in other.items():
        rec[code] = (L.politician_id(re.sub(r"\s+", " ", r["CandidateName"]).strip()), "", G.body_of(r["office"]))
    m["other_candidate_committees"] = len(other)

    # ---- step 3: contributions, latest version of each report only
    latest = L.latest(reports)
    kept = {r["ReportId"]: r for r in latest.values() if r["CommitteeCode"] in rec}
    m["report_versions_of_matched_committees"] = sum(r["CommitteeCode"] in rec for r in reports)
    m["reports_kept_latest_version"] = len(kept)
    lines = S.gifts(kept, m)
    m["lines_in_kept_reports"] = len(lines)
    by_report = defaultdict(list)
    for a in lines:
        by_report[a["ReportId"]].append(a["amount"])
        a["key"] = L.funder_key(a, a["rep"]["CommitteeCode"])
    S.check(by_report, kept, m)
    lines = drop_large_report_repeats(lines, m)
    # money moved between one candidate's own committees is not a gift from a funder
    # (a middle initial does not make it another campaign: "Friends of Amanda F. Chase" is Amanda Chase's own)
    own_name = lambda n: " ".join(w for w in L.norm_org(n).split() if len(w) > 1)
    assert own_name("Friends of Amanda F. Chase") == own_name("Friends of Amanda Chase") != own_name("Friends of Amanda Chaser")
    own = defaultdict(set)
    for x in matches:
        own[x["mid"]] |= {own_name(n) for n in x["committee_name"].split(" / ")}
    for code, r in other.items():
        own[rec[code][0]] |= {own_name(n) for n in r["CommitteeName"].split(" / ")}
    is_own = lambda a: own_name(L.raw_name(a)) in own[rec[a["rep"]["CommitteeCode"]][0]]
    m["lines_dropped_from_members_own_committee"] = sum(map(is_own, lines))
    m["dollars_dropped_from_members_own_committee"] = round(sum(a["amount"] for a in lines if is_own(a)), 2)
    lines = [a for a in lines if not is_own(a)]
    before = len(lines)
    last_day = max(r["SubmittedDate"][:10] for r in reports)
    lines = [a for a in lines if S.PERIOD_FROM <= a["date"] <= last_day]
    m["lines_dropped_dated_outside_period_or_undated"] = before - len(lines)
    m["contributions_loaded"] = len(lines)
    m["dollars_loaded"] = round(sum(a["amount"] for a in lines), 2)
    m["contributions_with_negative_amount"] = sum(a["amount"] < 0 for a in lines)

    # ---- steps 4 and 5: funders
    registered = {}
    for r in reports:  # every registered committee, by normalised name
        registered.setdefault(L.norm_org(r["CommitteeName"]), r["CommitteeType"] if r["CommitteeType"] in ("candidate", "party") else "PAC")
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
        basis = S.KIND_BASIS.get(basis, basis)
        funders[ids[key]] = {"id": ids[key], "key": key, "norm": key[1], "kind": kind, "detail": detail, "basis": basis,
                             "spellings": spell, "name": by_count(spell)[0][0], "rows": rows,
                             "total": sum(a["amount"] for a in rows), "small": False}
    for f in funders.values():  # each funder as it stood before any merge
        f["parts"] = [{"id": f["id"], "name": f["name"], "kind": f["kind"], "detail": f["detail"],
                       "total": round(f["total"], 2)}]
    # the user's "same funder" rulings: fold each merged funder into the one kept
    # Among merged ids, the one kept is the one with the most dollars since S.RECENT, as when the ids were first published; older gifts change no id.
    lately = {i: sum(a["amount"] for a in f["rows"] if a["date"] >= S.RECENT) for i, f in funders.items()}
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
    near = near_matches({i: f for i, f in named.items() if lately.get(i, 0) >= FLOOR or f["total"] >= WORTH_ASKING}, {SMALL})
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
    tables.fresh(con, tables.MONEY)
    con.execute("DELETE FROM names WHERE kind = 'funder'")
    con.executemany("INSERT INTO committee_politician VALUES (?,?,?,?,?)",
                    [(x["committee_code"], x["mid"], x["mid"], x["committee_name"], "member's committee") for x in matches]
                    + [(code, rec[code][0], "", re.sub(r"\s+", " ", r["CandidateName"]).strip(), r["office"])
                       for code, r in other.items()])
    for x in matches:
        con.execute("INSERT INTO campaign_committee VALUES (?,?,?,?,?,?,?)",
                    (f"{JUR}-cf-{x['committee_code']}", x["mid"], JUR, x["committee_code"], x["committee_name"],
                     x["evidence"], STATUS))
    part = {x["id"]: x for f in funders.values() for x in f["parts"]}
    con.executemany("INSERT INTO funder_merge VALUES (?,?,?,?,?,?,?)",
                    [(old, keep, ans, part[old]["name"], part[old]["kind"], part[old]["detail"], part[old]["total"])
                     for old, (keep, ans) in sorted(merged.items())])
    m["merged_funders_including_a_political_committee_and_an_organisation"] = sum(
        len({x["kind"] for x in f["parts"]} & {"political committee", "business or organisation"}) == 2
        for f in funders.values())
    con.execute("INSERT INTO funder VALUES (?,?,?,?,?)", (SMALL, "individual", "", S.KIND_BASIS["individual"],
                                                         "aggregate of individuals whose gifts total under $100"))
    con.execute("INSERT INTO names VALUES (?,?,?,?,NULL,?,?)", (SMALL, "funder", SMALL_NAME, S.PERIOD_FROM, JUR, "build/build_money.py"))
    for f in funders.values():
        fid = SMALL if f["small"] else f["id"]
        if not f["small"]:
            con.execute("INSERT INTO funder VALUES (?,?,?,?,?)", (fid, f["kind"], f["detail"], f["basis"], STATUS))
            first = {}
            for a in sorted(f["rows"], key=lambda a: a["date"]):
                first.setdefault(a["raw"], a)
            for s, a in first.items():
                con.execute("INSERT INTO names VALUES (?,?,?,?,NULL,?,?)",
                            (fid, "funder", s, a["date"], JUR, a["rep"]["source"]))
        for a in f["rows"]:
            pid, member, body = rec[a["rep"]["CommitteeCode"]]
            con.execute("INSERT INTO contribution VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (fid, f"{JUR}-cf-{a['rep']['CommitteeCode']}", member, JUR, body, a["date"],
                         a["amount"], a["ReportId"], "" if f["small"] else a["raw"],
                         S.REPORT + a["ReportId"], "" if f["small"] else ids[a["key"]], pid))
    reg = [e for e in json.loads((W / "data/registry/industries.json").read_text())["industries"] if e["status"] != "merged"]
    con.executemany("INSERT INTO industry VALUES (?,?,?,?,?,?)", [(e["id"], e["name"], e["description"], e["not_included"], e["decided_by"], e["source"]) for e in reg])
    industry_name = {e["id"]: e["name"] for e in reg}
    tags = {r["funder_id"]: r for r in G.read_held(OUT / "industry/assignments.csv")}
    con.executemany("INSERT INTO funder_industry VALUES (?,?,?,?,?,?,?)", [(k, r["industry"], r["kind"], r["behind"], r["decided_by"], r["basis"], r["source"]) for k, r in tags.items()])
    m["industry_tags_published"] = len(tags)
    about = {}
    if (OUT / "industry/described.csv").exists():  # funder_descriptions.py apply: a description rater 2 found supported
        with open(OUT / "industry/described.csv", newline="", encoding="utf-8") as f:
            about = {r["funder_id"]: {"text": r["description"], "source": r["description_source"], "decided_by": "two raters (written, then checked against the page)"}
                     for r in csv.DictReader(f) if r["description"]}
    m["descriptions_published"] = len(about)
    industry_of = lambda fid: {"id": tags[fid]["industry"], "name": industry_name[tags[fid]["industry"]], "behind": tags[fid]["behind"], "source": tags[fid]["source"]} | ({"stated": True} if tags[fid]["basis"].endswith("declared.csv") else {}) if fid in tags else None
    payments = S.payments(kept, m)
    category = {CONTACT.sub("[removed]", r["key"]): r["category"] for r in G.read_held(OUT / "spending/assignments.csv")}
    alike = defaultdict(set)  # the same words with other punctuation or spacing: one category, when all spellings sorted so far agree on it
    for k, c in category.items():
        alike[L.purpose_key(k)].add(c)
    alike = {k: next(iter(cs)) for k, cs in alike.items() if k and len(cs) == 1}
    category_name = {r["category_id"]: r["name"] for r in G.read_csv(W / "data/money/spending/categories.csv")} | {"": "Not yet sorted"}  # one list for every government
    for d in payments:
        (pid, member, body), payee = rec[d["rep"]["CommitteeCode"]], CONTACT.sub("[removed]", L.raw_name(d)) or "(no name given)"
        purpose = CONTACT.sub("[removed]", d["purpose"])
        con.execute("INSERT INTO payment VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (f"{JUR}-cf-{d['rep']['CommitteeCode']}", member, JUR, body, d["date"], d["amount"], payee,
                     int(d["IsIndividual"]), "" if d["IsIndividual"] else registered.get(L.norm_org(payee), ""),
                     purpose, d["ReportId"],
                     S.REPORT + d["ReportId"], pid, category.get(purpose.lower()) or alike.get(L.purpose_key(purpose), "")))
    m["payments"], m["payment_dollars"] = len(payments), round(sum(d["amount"] for d in payments), 2)
    m["payments_not_sorted"] = con.execute("SELECT COUNT(*) FROM payment WHERE category = ''").fetchone()[0]
    m["payments_to_registered_committees"] = con.execute("SELECT COUNT(*) FROM payment WHERE payee_committee != ''").fetchone()[0]
    con.commit()

    # ---- step 6: page data, read back from the database so the files and the tables cannot disagree
    period = {"from": S.PERIOD_FROM, "to": con.execute("SELECT MAX(date) FROM contribution").fetchone()[0],
              "reports_submitted_through": last_day}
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
    cand_name = {pid: L.shown(n) for _, pid, mem, n, _ in con.execute("SELECT * FROM committee_politician") if not mem}
    per_member, per_funder = defaultdict(list), defaultdict(list)
    for pid, member, fid, total, n, d0, d1 in agg:
        row = {"total": total, "gifts": n, "first_date": d0, "last_date": d1}
        per_member[pid].append({"id": fid, "name": name_of[fid], "kind": kind_of[fid], "industry": (industry_of(fid) or {}).get("name", ""), **row})
        per_funder[fid].append({"politician_id": pid, "member_id": member, "name": display.get(member) or cand_name.get(pid, ""), **row})
    their = defaultdict(list)  # politician -> its committees, as listed on the money page
    for x in matches:
        their[x["mid"]].append({"id": f"{JUR}-cf-{x['committee_code']}", "name": x["committee_name"], "evidence": x["evidence"]})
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
            "member_id": member_id if member_id.startswith(f"{JUR}-member-") else "", "politician_id": member_id, "period": period, "basis": S.BASIS, "status": STATUS, "total_raised": total,
            "contributions": sum(f["gifts"] for f in fs), "by_kind": by_kind, "top_funders": top, "spent": spent,
            "committees": their[member_id],
            "source": S.SOURCE}, indent=1))
    for fid in sorted(in_top):
        f = named[fid]
        gave = sorted(per_funder[fid], key=lambda r: (-r["total"], r["politician_id"]))
        (PAGE / "funder" / f"{fid}.json").write_text(json.dumps({
            "id": fid, "name": f["name"], "kind": f["kind"], "detail": f["detail"], "kind_basis": f["basis"], "industry": industry_of(fid), "about": about.get(fid),
            "status": STATUS, "spellings": [s for s, _ in by_count(f["spellings"])], "period": period,
            # the funders merged into this one by the user's rulings (one entry, itself, if none), largest first
            "merged_from": sorted(f["parts"], key=lambda x: (-x["total"], x["id"])),
            "total_given": round(sum(r["total"] for r in gave), 2), "gave_to": gave, "source": S.SOURCE}, indent=1))
    m["member_files"], m["politician_files"], m["funder_files"] = len(by_member), len(their), len(in_top)
    m["members_matched_with_no_contribution_in_period"] = sum(i not in per_member for i in by_member)
    con.close()
    (OUT / "measurements.json").write_text(json.dumps(m, indent=1, sort_keys=True))
    for k, v in sorted(m.items()):
        print(f"{k}: {v}")


if __name__ == "__main__":
    build()
