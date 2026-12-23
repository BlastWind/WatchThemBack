"""Build the input for the axis-finding test on one subject: energy, 2026 regular session
(plan.md, "How axes are found", step 2 input and step 4 check data).

Run: python3 -I governments/us-va/normalize/build_axes_energy.py <worktree root>
Reads LIS CSVs, the roster and one scorecard CSV as data only. Writes
  data/axes/energy/blind/  energy_bills.csv, README.txt       (all that axis-proposing agents may see)
  data/axes/energy/keys/   energy_rows.csv, scorecard_rows.csv, companions.csv, members.csv
  data/axes/energy/keys/2026_csv/votes.csv                    (derived from original LIS files; git-ignored)
This script selects bills by subject only. It holds no axes and no guesses about axes.
"""
import csv, difflib, random, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_partB import clean, load_session, norm, read_csv, same_text, write  # noqa: E402

SEED = "20261217-axes-energy"
MAX_SUBJECT_ROWS = 320
N_CONTROLS = 20
NEAR_TITLE = 0.90  # difflib ratio at or above which an HB and SB title count as near-identical

# Regex fragments, matched case-insensitively at a word start in the title and the introduced summary.
KEYWORDS = [
    "energy", "electric", "utilit", "solar", r"wind\b", "renewable", "nuclear", "reactor", "geothermal",
    "hydrogen", "hydroelectric", "biomass", r"coal\b", r"gas\b", "pipeline", "fossil", "fuel", "gasoline",
    "petroleum", "propane", "power plant", "power purchase", "generating facilit", "generation facilit",
    "megawatt", "kilowatt", "transmission line", "transmission infrastructure", "grid", "interconnect",
    "net metering", "distributed generation", "energy storage", "battery storage", "data center", "high load",
    "ratepayer", "rate case", "phase i utilit", "dominion energy", "appalachian power", "carbon", "greenhouse",
    "emission", "climate", "charging station", "vehicle charging", "weatheriz", "heat pump", "microgrid",
    "clean economy", "electric cooperative", "substation", "transformer", "generator", "public service compan",
]
# Same matching, applied only to the LIS catch-line (the title up to its first semicolon).
CATCH_TERMS = [
    "electric", "utilit", "energy", "solar", "data center", "transmission line", "nuclear", r"wind\b",
    "geothermal", "high load", "generator", "transformer", "public service compan", "carbon", r"coal\b",
    r"gas\b", "petroleum", "fuel", "state corporation commission", "electrification",
]
# Sentences LIS appends to a summary that name another bill; removed from the blind file only.
CROSS_REF = re.compile(r"\s*This bill (?:is identical to|was incorporated into|incorporates) [^.]*\.", re.I)
# Not "Recede from Senate substitute defeated by Senate" (HB 19, 2026): that vote is on the other version, not on the bill.
PASSAGE = re.compile(r"^(?!.*\b(?:Reconsideration|Recede)\b).*\b(passed|defeated by) (House|Senate)\b", re.I)


def hits(terms, text):
    return [t for t in terms if re.search(r"\b" + t, text.lower())]


def floor_chamber(refid):
    """House floor votes are bare 7 or 8 digit numbers, Senate floor votes are SV<digits> (legislation.md)."""
    if re.fullmatch(r"\d{7,8}", refid):
        return "H"
    if re.fullmatch(r"SV\d+", refid):
        return "S"
    return ""


def select(pool, rng):
    scored = []
    for b, (title, summary) in sorted(pool.items()):
        catch = title.split(";")[0].strip()
        ch, th, sh = hits(CATCH_TERMS, catch), hits(KEYWORDS, title), hits(KEYWORDS, summary)
        if ch or th or sh:
            scored.append((5 * len(ch) + 3 * len(th) + len(sh), rng.random(), b,
                           sorted(set(th + sh)), catch if ch else ""))
    scored.sort(key=lambda x: (-x[0], x[1]))
    kept = scored[:MAX_SUBJECT_ROWS]
    rest = sorted(set(pool) - {x[2] for x in scored})
    return scored, kept, rng.sample(rest, N_CONTROLS)


def companions(rows, pool, card):
    """rows: {bill: row_id}. Pairs one HB with one SB; a pair can be found by more than one method."""
    found = {}
    by_item = {}
    for r in card:
        by_item.setdefault(r["item_no"], set()).add(norm(r["bill_number"]))
    for item, bills in by_item.items():
        for a in sorted(bills):
            for b in sorted(bills):
                if a[:2] == "HB" and b[:2] == "SB" and a in rows and b in rows:
                    found.setdefault((a, b), []).append(f"same scorecard item ({item})")
    hbs, sbs = [b for b in rows if b[:2] == "HB"], [b for b in rows if b[:2] == "SB"]
    for a in hbs:
        for b in sbs:
            ta, tb = pool[a][0].lower(), pool[b][0].lower()
            if ta == tb:
                found.setdefault((a, b), []).append("identical title")
            elif (ratio := difflib.SequenceMatcher(None, ta, tb).ratio()) >= NEAR_TITLE:
                found.setdefault((a, b), []).append(f"near-identical title (ratio {ratio:.2f})")
    return [dict(row_id_a=rows[a], bill_a=a, row_id_b=rows[b], bill_b=b, how_identified="; ".join(how),
                 introduced_summaries_same_text="yes" if same_text(pool[a][1], pool[b][1]) else "no")
            for (a, b), how in sorted(found.items(), key=lambda kv: rows[kv[0][0]])]


def floor_votes(rows, src):
    """One line per member vote, for every floor vote History.csv attaches to a bill in rows."""
    members = {}
    with open(src / "Vote.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.reader(f):
            if len(r) > 1:  # rows holding only a vote id have no member votes
                members[r[0].strip()] = list(zip(r[1::2], r[2::2]))
    lines, unnamed = {}, []
    for r in read_csv(src / "History.csv"):
        b, ref = norm(r["Bill_id"]), r["History_refid"].strip()
        ch = floor_chamber(ref)
        if b in rows and ch:
            if ref in members:
                lines.setdefault(b, []).append((ch, ref, r["History_date"], clean(r["History_description"])))
            else:
                unnamed.append((b, ref, clean(r["History_description"])))
    out = []
    for b in sorted(lines, key=rows.get):
        # Final passage: the last line in each chamber that says the bill passed or was defeated there.
        last = {}
        for ch, ref, _, desc in lines[b]:
            if PASSAGE.search(desc):
                last[ch] = ref
        for ch, ref, date, desc in lines[b]:
            for m, v in members[ref]:
                out.append(dict(row_id=rows[b], bill_number=b, vote_id=ref, chamber=ch, member_id=m.strip(),
                                vote=v.strip(), final_passage="yes" if last.get(ch) == ref else "no",
                                history_date=date, history_line=desc))
    return out, unnamed


def main(root):
    root = Path(root)
    samples = root / "data/samples"
    src = samples / "06_bill_text/2026_csv"
    pool = {b: ts for b, ts in load_session(samples, 2026).items() if b[:2] in ("HB", "SB")}
    rng = random.Random(SEED)
    scored, kept, controls = select(pool, rng)

    order = [(x[2], "subject", x[3], x[4]) for x in kept] + [(b, "control", [], "") for b in controls]
    rng.shuffle(order)
    rows = {b: f"N{i:03d}" for i, (b, *_) in enumerate(order, 1)}
    out = root / "data/axes/energy"
    for d in ("blind", "keys/2026_csv"):
        (out / d).mkdir(parents=True, exist_ok=True)

    blind = [dict(row_id=rows[b], bill_number=b, title=pool[b][0],
                  summary=CROSS_REF.sub("", pool[b][1]).strip()) for b, *_ in order]
    assert not any(re.search(r"\b[HS]B ?\d", r["title"] + r["summary"]) for r in blind), "blind text names a bill"
    assert list(blind[0]) == ["row_id", "bill_number", "title", "summary"]
    write(out / "blind/energy_bills.csv", blind)
    (out / "blind/README.txt").write_text(
        "energy_bills.csv lists bills of the 2026 regular session of the Virginia General Assembly on energy. "
        "Each row is one House or Senate bill. The title and the summary as introduced are taken from the "
        "Virginia Legislative Information System (LIS), with HTML tags removed. row_id is an arbitrary "
        "identifier and the row order carries no meaning.\n", encoding="utf-8")

    write(out / "keys/energy_rows.csv", [dict(row_id=rows[b], bill_number=b, role=role,
          matched_keywords="; ".join(kw), matched_catch_line=catch) for b, role, kw, catch in order])

    with open(samples / "scorecards/valcv_2026.csv", encoding="utf-8-sig", newline="") as f:
        card = list(csv.DictReader(f))
    on_card = [dict(row_id=rows[norm(r["bill_number"])], bill_number=norm(r["bill_number"]), item_no=r["item_no"],
                    position=r["position"], scorecard_bill_as_printed=r["bill_number"], category=r["category"],
                    group_description=r["group_description"], note=r["note"])
               for r in card if norm(r["bill_number"]) in rows]
    write(out / "keys/scorecard_rows.csv", on_card)
    pairs = companions(rows, pool, card)
    write(out / "keys/companions.csv", pairs)

    votes, unnamed = floor_votes(rows, src)
    write(out / "keys/2026_csv/votes.csv", votes)
    # The 2026 roster files carry no party column; party is left blank instead of guessed.
    members = [dict(member_id=m["MBR_MBRNO"].strip(), chamber=m["MBR_HOU"].strip(), party="")
               for m in read_csv(samples / "08_rosters/2026_csv/Members.csv")]
    write(out / "keys/members.csv", members)

    # checks on the real output
    assert len(set(rows.values())) == len(order) == len(kept) + N_CONTROLS
    assert not set(controls) & {x[2] for x in scored}
    assert all(v["chamber"] == v["member_id"][0] for v in votes), "vote id shape disagrees with member chamber"
    known = {m["member_id"] for m in members}
    unknown = sorted({v["member_id"] for v in votes} - known)
    voted = {v["bill_number"] for v in votes}
    final = {(v["bill_number"], v["chamber"]) for v in votes if v["final_passage"] == "yes"}
    not_on = sorted({norm(r["bill_number"]) for r in card} - set(rows))
    print(f"HB/SB with title and introduced summary: {len(pool)}")
    print(f"matched: {len(scored)}; kept: {len(kept)}; cut: {len(scored) - len(kept)}; "
          f"lowest kept score: {kept[-1][0]}; controls: {len(controls)} (from {len(pool) - len(scored)})")
    print(f"catch-lines matched: {sorted({x[4] for x in kept if x[4]})}")
    print(f"scorecard rows: {len(on_card)}; distinct bills: {len({r['bill_number'] for r in on_card})}; "
          f"items: {len({r['item_no'] for r in on_card})}; scorecard bills not in the set: {not_on}")
    print(f"companion pairs: {len(pairs)}")
    print(f"bills with floor votes: {len(voted)}; floor votes: {len({(v['bill_number'], v['vote_id']) for v in votes})}; "
          f"vote lines: {len(votes)}; bills with a final-passage vote in House: "
          f"{sum(1 for b, c in final if c == 'H')}, Senate: {sum(1 for b, c in final if c == 'S')}")
    print(f"floor-vote history lines whose id has no member votes in Vote.csv: {unnamed}")
    print(f"vote codes: {sorted({v['vote'] for v in votes})}; members: {len(members)}; "
          f"member ids in votes missing from roster: {unknown}")


if __name__ == "__main__":
    # self-check of the helpers on made-up values
    assert hits(KEYWORDS, "Window tinting; coalition of gasoline sellers") == ["gasoline"]
    assert hits(KEYWORDS, "Offshore wind; coal and natural gas plants") == [r"wind\b", r"coal\b", r"gas\b"]
    assert floor_chamber("2619841") == "H" and floor_chamber("26110820") == "H" and floor_chamber("SV77") == "S"
    assert not floor_chamber("H14V2610186") and not floor_chamber("S2V1872") and not floor_chamber("VSV12")
    assert CROSS_REF.sub("", "Does X. This bill was incorporated into SB 12.") == "Does X."
    assert PASSAGE.search("S Passed Senate with substitute (21-Y 19-N 0-A)")
    assert PASSAGE.search("S Defeated by Senate (18-Y 22-N 0-A)")
    assert not PASSAGE.search("S Recede from Senate substitute defeated by Senate (18-Y 22-N 0-A)")
    assert not PASSAGE.search("S Reconsideration of Defeated by Senate (38-Y 2-N 0-A)")
    assert not PASSAGE.search("S Constitutional reading dispensed Block Vote (40-Y 0-N 0-A)")
    main(sys.argv[1])
