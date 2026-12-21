"""Second pass over funder merges, and the name each merged funder is shown under (the user, 2026-12-20: "there are
some that are obviously the same"; the shown name is chosen by two raters and the other names are kept).

Why a second pass: the first search (governments/us-va/normalize/build_money.py, near_matches) lists a pair only when the two spellings are
at least 0.85 alike. "Virginia House Democratic Caucus" and "House Democratic Caucus" score 0.84, so nobody was ever
asked. This pass compares committees and organisations on their distinctive words instead. It only lists pairs; the
judging is done by raters through raters/raters.py (data/money/merge_second_pass/).

  find   <database> <repo root>   pairs.csv (to judge) and known.csv (pairs the user already ruled, for the blind test)
  apply  <repo root> [folder] [items to skip]   add the pairs both raters called the same or different to the ledger
  names  <database> <repo root>   names/groups.csv (committees and organisations) and names/people.csv: every
                                  funder that will have two or more spellings, to pick one
  shown  <repo root>              data/money/shown_names.csv from the names both raters picked
  final  <repo root>              the one rater's last word on what stayed open: ledger and shown_names.csv
  selfcheck
"""
import csv, json, re, sqlite3, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger as LG  # noqa: E402

OUT = "data/money/merge_second_pass"
TODAY = "2026-12-20"
MAX_SPELLINGS = 8  # a rater picks among at most this many spellings, the ones carrying the most dollars
# Words that say nothing about who the funder is. Used only to find pairs, never to group.
GENERIC = set("""virginia va of the and for in a inc incorporated llc llp lp ltd pllc pc plc co corp corporation company
companies pac political action committee cmte fund association assoc assn group holdings services""".split())


def core(name):
    """The distinctive words of a name, in order: 'Dominion Energy Inc. PAC - Virginia' -> ('dominion', 'energy')."""
    words = re.sub(r"[^a-z0-9 ]", " ", name.lower().replace("&", " and ").replace("'", "")).split()
    return tuple(w for w in words if w not in GENERIC and not w.endswith("pac"))


def worth_a_look(a, b):
    """Two cores that could be one funder: the same words in any order, or one wholly inside the other. A single
    word counts only when it is the other name's first word and at least five letters ('dominion' meets
    'dominion energy', not 'old dominion highway')."""
    if not a or not b:
        return ""
    sa, sb = set(a), set(b)
    if sa == sb:
        return "same distinctive words"
    small, big = (a, b) if len(sa) < len(sb) else (b, a)
    if set(small) < set(big) and (len(set(small)) >= 2 or (big[0] == small[0] and len(small[0]) >= 5)):
        return "one name's distinctive words are all in the other"
    return ""


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(p, cols, rows):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def funders(db):
    """{id: {kind, total, spellings: [(raw name, gifts, dollars)] most dollars first}} for every funder with gifts."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    out = {i: {"id": i, "kind": k, "detail": d, "total": 0.0, "spellings": []}
           for i, k, d in con.execute("SELECT id, kind, detail FROM funder")}
    for i, raw, n, t in con.execute("SELECT funder_id, TRIM(raw_donor_name), COUNT(*), SUM(amount) FROM contribution "
                                    "GROUP BY 1, 2 ORDER BY 4 DESC, 2"):
        if i in out and raw:
            out[i]["spellings"].append((raw, n, round(t, 2)))
            out[i]["total"] = round(out[i]["total"] + t, 2)
    merged = dict(con.execute("SELECT from_id, into_id FROM funder_merge"))
    return {i: f for i, f in out.items() if f["spellings"]}, merged


def find(db, root):
    fs, merged = funders(db)
    now = lambda i: merged.get(i, i)  # noqa: E731  the id a ruled id lives under in this build
    ruled = {frozenset((now(a), now(b))) for (a, b) in LG.current(LG.load(LG.path(root)), "funder")}
    orgs = sorted((f for f in fs.values() if f["kind"] != "individual"), key=lambda f: (-f["total"], f["id"]))
    for f in orgs:
        f["name"] = f["spellings"][0][0]
        f["cores"] = {core(s) for s, _, _ in f["spellings"]} - {()}
    by_word = defaultdict(set)
    for n, f in enumerate(orgs):
        for c in f["cores"]:
            for w in c:
                by_word[w].add(n)
    pairs, skipped = [], 0
    for n, a in enumerate(orgs):  # a has the more dollars
        for m in sorted({m for c in a["cores"] for w in c for m in by_word[w] if m > n}):
            b = orgs[m]
            why = next((w for ca in a["cores"] for cb in b["cores"] if (w := worth_a_look(ca, cb))), "")
            if not why:
                continue
            if frozenset((a["id"], b["id"])) in ruled:
                skipped += 1
                continue
            pairs.append({"pair": f"{a['id']}|{b['id']}", "name_a": a["name"], "kind_a": a["kind"], "total_a": a["total"],
                          "name_b": b["name"], "kind_b": b["kind"], "total_b": b["total"], "why_listed": why})
    show = ["pair", "name_a", "kind_a", "total_a", "name_b", "kind_b", "total_b", "why_listed"]
    write(Path(root) / OUT / "pairs.csv", show, pairs)
    # Blind test: organisation pairs the user ruled personally in the first pass, both answers.
    known = []
    for r in read(Path(root) / "data/money/possible_same_funder.csv"):
        d = r["same_funder_your_decision"].strip()
        if "individual" in (r["kind_a"], r["kind_b"]) or LG.who(d) != "user" or d.split(" ")[0] not in ("same", "different"):
            continue
        known.append({"pair": f"{r['funder_a_id']}|{r['funder_b_id']}", **{k: r[k] for k in show[1:7]},
                      "why_listed": "", "decision": d.split(" ")[0]})
    same = [k for k in known if k["decision"] == "same"][:60]
    known = same + [k for k in known if k["decision"] == "different"]
    write(Path(root) / OUT / "known.csv", show + ["decision"], known)
    print(f"{len(orgs)} committees and organisations; {len(pairs)} pairs to judge; {skipped} listed pairs already ruled, "
          f"left out; blind test {len(known)} ({len(same)} same)")


def hold_back(in_force, new):
    """Split new rulings into (safe, held). in_force: {(a, b): relation} already in the ledger. new: [(a, b,
    relation)]. A ruling is held when it sits in a group that would join a pair ruled different: that is a
    contradiction for the user to settle, never guessed. Everything else is safe."""
    parent = {}
    def find(x):
        while parent.get(x, x) != x:
            x = parent[x]
        return x
    every = [(a, b, r) for (a, b), r in in_force.items()] + list(new)
    for a, b, r in every:
        if r == "same":
            parent[find(a)] = find(b)
    bad = {find(a) for a, b, r in every if r == "different" and find(a) == find(b)}
    held = [x for x in new if find(x[0]) in bad or find(x[1]) in bad]
    return [x for x in new if x not in held], held


def apply(root, sub="", skip=""):
    """Both raters agreed: 'same' and 'different' go to the ledger, except those that would contradict a ruling
    (held_back.csv, for the user). 'unsure' and splits wait for the user too (disagreements.csv, agreed.csv)."""
    out, left = Path(root) / OUT / sub, set(skip.split(",")) - {""}  # skip: pairs kept for the user, by item id
    rows = {tuple(r["pair"].split("|")): r for r in read(out / "agreed.csv")
            if r["decision"] in ("same", "different") and r["item"] not in left}
    now = {k: r["relation"] for k, r in LG.current(LG.load(LG.path(root)), "funder").items()}
    safe, held = hold_back(now, [(a, b, r["decision"]) for (a, b), r in rows.items()])
    names_of = {tuple(r["pair"].split("|")): r for r in read(out / "pairs.csv")}
    write(out / "held_back.csv", ["pair", "name_a", "total_a", "name_b", "total_b", "raters_said", "why_held", "your_ruling"],
          [{**names_of[(a, b)], "raters_said": r, "your_ruling": "",
            "why_held": "joining these would put two funders ruled different into one group"} for a, b, r in held])
    done = LG.import_review(LG.path(root), "funder", [(a, b, f"{r} (two raters agreed, {TODAY})") for a, b, r in safe],
                            str((Path(OUT) / sub / "agreed.csv").as_posix()))
    LG.groups(LG.load(LG.path(root)), "funder")
    print(f"ledger: {done} funder rulings added; {len(held)} held back for the user (held_back.csv)")


def names(db, root):
    """One row per funder as it will stand after the ledger's merges, where it has two or more spellings."""
    fs, _ = funders(db)
    root_of = LG.groups(LG.load(LG.path(root)), "funder")
    grouped = defaultdict(list)
    for i, f in fs.items():
        grouped[root_of.get(i, i)].append(f)
    rows = []
    for members in grouped.values():
        spell = defaultdict(lambda: [0, 0.0])
        for f in members:
            for s, n, t in f["spellings"]:
                spell[s][0] += n
                spell[s][1] += t
        if len(spell) < 2:
            continue
        top = sorted(spell.items(), key=lambda x: (-x[1][1], x[0]))[:MAX_SPELLINGS]
        keep = min(members, key=lambda f: (-f["total"], f["id"]))  # the build keeps the id with the most dollars
        row = {"funder": keep["id"], "kind": keep["kind"], "spellings_in_all": len(spell)}
        for n, (s, (gifts, dollars)) in enumerate(top, 1):
            row[f"name_{n}"] = s
            row[f"gifts_{n}"] = gifts
            row[f"dollars_{n}"] = round(dollars)
        rows.append(row)
    rows.sort(key=lambda r: (-r["dollars_1"], r["funder"]))
    cols = ["funder", "kind", "spellings_in_all"] + [f"{c}_{n}" for n in range(1, MAX_SPELLINGS + 1) for c in ("name", "gifts", "dollars")]
    people = [r for r in rows if r["kind"] == "individual"]
    write(Path(root) / OUT / "names/groups.csv", cols, [r for r in rows if r["kind"] != "individual"])
    write(Path(root) / OUT / "names/people.csv", cols, people)  # same columns; not yet put to raters (2026-12-20)
    print(f"{len(rows)} funders with two or more spellings: {len(rows) - len(people)} committees and organisations "
          f"(groups.csv), {len(people)} individuals (people.csv)")


def shown(root):
    """The spelling both raters picked becomes the funder's shown name. The build reads this file; every other
    spelling stays on the funder (the names table, and 'spellings' and 'merged_from' on its page)."""
    groups = {r["funder"]: r for r in read(Path(root) / OUT / "names/groups.csv")}
    rows = [{"funder_id": r["funder"], "shown_name": groups[r["funder"]][f"name_{r['pick']}"],
             "decided_by": "two raters agreed", "date": TODAY, "source": f"{OUT}/names/agreed.csv"}
            for r in read(Path(root) / OUT / "names/agreed.csv")]
    assert all(r["shown_name"] for r in rows), "a rater picked a spelling that was not offered"
    write(Path(root) / "data/money/shown_names.csv", ["funder_id", "shown_name", "decided_by", "date", "source"], rows)
    print(f"{len(rows)} shown names written")


def final(root):
    """The last word on what was still open (the user, 2026-12-20: "one more rater that is web search enabled to make
    a single conclusion"). Funder questions: pair_ rulings to the ledger; a conflict_ ruled same overturns the
    earlier "different", after which the pairs held back for crossing it are applied if nothing else blocks them.
    Names: data/money/shown_names.csv from the two raters' agreed picks, with the one rater's pick wherever it was
    asked (the splits, and the PAC spellings rechecked under the user's rule)."""
    f = Path(root) / OUT / "final_rater"
    tag = f"one rater with web search, {TODAY}"
    calls = {r["question_id"]: r for r in read(f / "pairs/agreed.csv")}
    rulings = [(*q.split("_")[1:], r["decision"]) for q, r in calls.items() if q.startswith("pair_")]
    rulings += [(*q.split("_")[1:], "same") for q, r in calls.items() if q.startswith("conflict_") and r["decision"] == "same"]
    now = {k: r["relation"] for k, r in LG.current(LG.load(LG.path(root)), "funder").items()}
    for a, b, _ in rulings:  # a new ruling on a pair replaces the one standing on it (the latest row wins)
        now.pop((a, b), None)
        now.pop((b, a), None)
    safe, held = hold_back(now, rulings)
    assert not held, f"the rater's calls contradict standing rulings: {held}"
    added = LG.import_review(LG.path(root), "funder", [(a, b, f"{v} ({tag})") for a, b, v in safe],
                             f"{OUT}/final_rater/pairs/agreed.csv")
    # the pairs both raters called the same but that crossed an earlier "different": apply what is now unblocked
    waiting = [(*r["pair"].split("|"), "same") for r in read(Path(root) / OUT / "held_back.csv")]
    now = {k: r["relation"] for k, r in LG.current(LG.load(LG.path(root)), "funder").items()}
    ok, still = hold_back(now, waiting)
    added_held = LG.import_review(LG.path(root), "funder", [(a, b, f"same (two raters agreed, {TODAY}; held until "
                                  f"the earlier ruling was settled)") for a, b, _ in ok], f"{OUT}/held_back.csv")
    LG.groups(LG.load(LG.path(root)), "funder")
    print(f"ledger: {added} rulings from the one rater; {added_held} held-back pairs now applied; {len(still)} stay "
          f"apart because the earlier ruling stands")
    # shown names
    groups = {r["funder"]: r for r in read(Path(root) / OUT / "names/groups.csv")}
    picks = {r["funder"]: (r["pick"], "two raters agreed") for r in read(Path(root) / OUT / "names/agreed.csv")}
    picks.update({r["funder"]: (r["pick"], f"one rater with web search (the user's choice), under the user's naming "
                                f"rule") for r in read(f / "names/agreed.csv")})
    rows = [{"funder_id": fid, "shown_name": groups[fid][f"name_{k}"], "decided_by": who, "date": TODAY,
             "source": f"{OUT}/names/agreed.csv" if who.startswith("two") else f"{OUT}/final_rater/names/agreed.csv"}
            for fid, (k, who) in sorted(picks.items())]
    assert all(r["shown_name"] for r in rows), "a pick names an empty slot"
    write(Path(root) / "data/money/shown_names.csv", ["funder_id", "shown_name", "decided_by", "date", "source"], rows)
    print(f"shown names: {len(rows)} ({sum(r['decided_by'].startswith('one') for r in rows)} from the one rater)")


def _self_check():
    assert core("Dominion Energy Inc. Political Action Committee - Virginia") == ("dominion", "energy")
    assert core("VADPAC") == () and core("Virginia PAC") == ()
    look = lambda a, b: bool(worth_a_look(core(a), core(b)))  # noqa: E731
    assert look("Virginia House Democratic Caucus", "House Democratic Caucus")  # 0.84 alike: missed by the first search
    assert look("Dominion Political Action Committee - VA", "Dominion Energy PAC")
    assert look("Virginia Dental Association", "Dental PAC of Virginia")  # a PAC and the group behind it
    assert not look("Dominion PAC", "Old Dominion Highway Contractors PAC")  # shared word is not the first
    assert not look("Virginia House Democratic Caucus", "Virginia Senate Democratic Caucus")
    assert not look("Altria Client Services, LLC", "Amazon.com Services LLC")
    # a chain of "same" rulings that would join a pair ruled different is held back whole; the rest goes through
    safe, held = hold_back({("a", "x"): "different"}, [("a", "b", "same"), ("b", "x", "same"), ("p", "q", "same")])
    assert safe == [("p", "q", "same")] and len(held) == 2


if __name__ == "__main__":
    step, args = sys.argv[1], sys.argv[2:]
    if step == "selfcheck":
        _self_check()
        print("funder_second_pass.py self-check passes")
    else:
        {"find": find, "apply": apply, "names": names, "shown": shown, "final": final}[step](*args)
