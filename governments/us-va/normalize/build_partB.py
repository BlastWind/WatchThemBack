"""Build the Part B blind inputs and answer keys (plan.md, "Part B: test AI bill labelling").

Run: python3 -I governments/us-va/normalize/build_partB.py <worktree root>
Reads the LIS CSVs and the scorecard CSVs as data only; writes data/partB/{blind,keys}/ and NOTES.md.
All exclusions and borderline flags are fixed in TOPICS below, before any labelling exists.
"""
import csv, html, random, re, sys
from pathlib import Path

SEED = 20261217
MAX_KEYWORD_ROWS = 250
N_CONTROLS = 30

OUT_SCOPE = "outside the proposition's scope: "
AMEND = "scores an amendment or budget item, not a bill: "

TOPICS = [
    dict(
        slug="environment", prefix="E", sessions=[2026],
        scorecard="valcv_2026.csv",
        proposition="Strengthen environmental protection in Virginia: reduce pollution and greenhouse gas "
                    "emissions, expand renewable energy, energy storage and vehicle electrification, and "
                    "conserve land, water and wetlands.",
        scope="In scope: bills that change rules, programmes, funding or planning for air and water pollution "
              "(including PFAS and sewage sludge), greenhouse gas programmes, solar, wind and other renewable "
              "generation, energy storage, electricity demand management, electric vehicle charging, "
              "conservation easements, wetlands, invasive species, and environmental or resource assessments in "
              "permitting, siting and local planning. A bill is pro if it adds, tightens, funds or speeds such "
              "measures, and anti if it removes, weakens, delays or blocks them. A bill with no direct bearing "
              "on these subjects is unrelated, including energy bills that deal only with rates, billing or "
              "utility governance, and the general budget bill.",
        excluded={
            "1": AMEND + "the budget bill as a whole; the same bill number is also scored as two supported "
                 "Governor's amendments (items 15 and 21), so no single bill-level position exists",
            "15": AMEND + "Governor's Amendment #10 to HB30",
            "21": AMEND + "Governor's Amendment #2 to HB30",
            "13": OUT_SCOPE + "voter registration data sharing",
            "14": OUT_SCOPE + "constitutional amendment on the right to vote",
        },
        borderline={
            "3": "electricity demand flexibility programmes: named in the scope note, but the summary states no "
                 "environmental effect",
            "10": "contract and disclosure rules for residential solar sales: about solar, but the direction "
                  "under the proposition is not evident from the subject",
        },
        keywords=[
            "solar", "wind", "renewable", "clean energy", "energy storage", "energy efficien", "greenhouse",
            "carbon", "emission", "climate", "pollut", "environmental", "wetland", "stormwater", "water quality",
            "groundwater", "surface water", "water use", "water withdrawal", "drinking water", "pfas",
            "perfluoro", "sewage", "wastewater", "biosolid", "conservation", "open-space", "easement",
            "invasive", "noxious weed", "wildlife", "fisher", "menhaden", "oyster", "chesapeake bay", "flood",
            "resilien", "electric vehicle", "charging", "electric utilit", "electric cooperative", "data center",
            "high energy", "landfill", "solid waste", "hazardous", "recycl", "plastic", "coal", "natural gas",
            "nuclear", "pipeline", "forest", "tree", "air quality", "erosion", "pesticide", "mining", "mineral",
            "agrivoltaic", "net metering", "distributed generation", "geothermal", "hydrogen", "fossil",
            "state park", "natural resources", "marine resources", "waterworks", "septic",
        ],
    ),
    dict(
        slug="public_employees", prefix="P", sessions=[2026],
        scorecard="vea_2026.csv",
        proposition="Expand the workplace rights, job protections and pay of public school employees and other "
                    "public employees in Virginia.",
        scope="In scope: bills on collective bargaining and employee associations, grievance, suspension and "
              "dismissal procedures, contract and continuing-contract status, leave, pay and pay supplements, "
              "and the application of labor and employment protections, where the employees concerned work for "
              "school boards, the Commonwealth, localities or other public bodies. A bill is pro if it adds or "
              "strengthens such rights, protections or pay, and anti if it removes, narrows or weakens them. "
              "Unrelated: bills on school funding formulas, curriculum, testing, licensure requirements, data "
              "reporting, school facilities, retirement or workers' compensation benefits, and bills that "
              "concern private-sector employment only.",
        excluded={
            "1": OUT_SCOPE + "school funding formulas and staffing ratios",
            "2": OUT_SCOPE + "data reporting on staff exits and a review of licensure pathways",
            "8": OUT_SCOPE + "school building indoor air quality inspections",
            "9": OUT_SCOPE + "Standards of Learning assessments",
            "10": OUT_SCOPE + "history and social science standards",
        },
        borderline={},
        keywords=[
            "teacher", "instructional personnel", "school personnel", "school employee", "school board employee",
            "support staff", "public employee", "state employee", "local employee", "local government employee",
            "employees of the commonwealth", "employees of local", "county employee", "city employee",
            "collective bargaining", "bargaining", "grievance", "labor organization", "labor union", "union",
            "employee association", "employee organization", "right to work", "continuing contract",
            "probationary", "dismissal", "suspension", "salary", "salaries", "pay raise", "compensation",
            "incentive", "bonus", "wage", "overtime", "paid leave", "sick leave", "family and medical leave",
            "educational leave", "whistleblower", "retaliat", "labor and employment", "employment protection",
            "definition of employer", "principal", "superintendent", "firefighter", "state police",
            "correctional officer", "personnel act", "human resource management",
        ],
    ),
    dict(
        slug="reproductive_health", prefix="R", sessions=[2024, 2025],
        scorecard="family_foundation_2024_2025.csv",
        proposition="Limit legal protections for, and access to, abortion and other reproductive health care "
                    "services, including contraception, in Virginia.",
        scope="In scope: bills on the legality, regulation, funding, insurance coverage or provision of abortion "
              "and contraception; on legal protections or liabilities for patients, providers and people who "
              "assist them (including extradition, professional discipline and the privacy of reproductive "
              "health information); and on access to facilities that provide these services. A bill is pro if "
              "it restricts, conditions, defunds or reduces protections for these services, and anti if it "
              "establishes, expands, funds or protects them. Unrelated: bills on maternal, prenatal, postpartum "
              "or infant care, fertility treatment or surrogacy, and other health bills, unless they also change "
              "access to or protections for abortion or contraception.",
        excluded={
            "7": OUT_SCOPE + "marriage licences",
            "8": OUT_SCOPE + "constitutional amendment on marriage",
            "9": OUT_SCOPE + "parental access to a minor's records",
            "10": OUT_SCOPE + "school instructional material policies",
            "11": OUT_SCOPE + "community schools",
            "12": OUT_SCOPE + "definition of student bullying",
            "13": OUT_SCOPE + "skill game machines",
            "14": OUT_SCOPE + "retail marijuana market",
            "15": OUT_SCOPE + "surrogacy brokers",
            "17": OUT_SCOPE + "Virginia Human Rights Act definition of employer",
            "18": OUT_SCOPE + "continuing education for Board of Medicine licensees",
            "19": AMEND + "a floor amendment and a Governor's amendment to HB1614 and SB1418; also internally "
                  "inconsistent marks (item carries the Supports symbol, House column marks No as the "
                  "group's preferred vote)",
            "20": AMEND + "one budget amendment item (4.05#1h) to HB1600; also internally inconsistent marks "
                  "(item carries the Supports symbol, House column marks No as the group's preferred vote)",
            "21": OUT_SCOPE + "medical aid in dying",
        },
        borderline={
            "4": "the LIS summary concerns a right to contraception; the group's own description gives its "
                 "reasons in terms of abortion-causing drugs, sterilization and parental consent",
            "5": "the LIS summary concerns insurance coverage of contraceptive drugs and devices; the group's "
                 "own description gives its reasons in terms of abortion-causing drugs and conscience protections",
            "16": "the LIS summary refers to health care facilities generally and does not name abortion or "
                  "reproductive health",
        },
        keywords=[
            "abortion", "reproductive", "contracept", "birth control", "family planning", "steriliz", "pregnan",
            "fetus", "fetal", "unborn", "born alive", "gestation", "viab", "embryo", "in vitro", "fertility",
            "surroga", "maternal", "maternity", "midwi", "doula", "prenatal", "perinatal", "postpartum",
            "obstetric", "infant", "newborn", "menstrual", "sexual health", "health care facility",
            "informed consent", "parental consent", "conscience", "extradition", "unprofessional conduct",
            "mifepristone", "women's health", "human rights act", "state plan for medical assistance",
            "health insurance; coverage",
        ],
    ),
]

SRC = {
    2026: ("06_bill_text/2026_csv/Bills.csv", "06_bill_text/2026_csv/Summaries.csv"),
    2025: ("06_bill_text/2025_csv/Bills.csv", "06_bill_text/2025_csv/Summaries.csv"),
    2024: ("04_bill_history/2024_Bills.csv", "06_bill_text/2024_csv/Summaries.csv"),
}


def read_csv(path):
    # 2024 legacy files are Windows-1252; 2025 and 2026 are UTF-8 with BOM.
    for enc in ("utf-8-sig", "cp1252"):
        try:
            with open(path, encoding=enc, newline="") as f:
                return list(csv.DictReader(f))
        except UnicodeDecodeError:
            continue
    raise SystemExit(f"cannot decode {path}")


def norm(b):
    m = re.match(r"([A-Z]+)0*(\d+)", b.strip().upper())
    return m.group(1) + m.group(2) if m else b.strip()


def clean(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def load_session(samples, year):
    bills_path, sums_path = SRC[year]
    titles = {norm(r["Bill_id"]): clean(r["Bill_description"]) for r in read_csv(samples / bills_path)}
    summ = {}
    for r in read_csv(samples / sums_path):
        if "INTRODUCED" in r["SUMMARY_TYPE"].upper():
            summ.setdefault(norm(r["SUM_BILNO"]), clean(r["SUMMARY_TEXT"]))
    # Only measures with both a title and an introduced summary can be shown to the labeller.
    return {b: (titles[b], summ[b]) for b in titles if titles[b] and summ.get(b)}


def kw_hits(kws, title, summary):
    t, s = title.lower(), summary.lower()
    return [k for k in kws if k in t], [k for k in kws if k in s]


def same_text(a, b):
    strip = lambda x: re.sub(r"This bill is identical to [HS][BJR] ?\d+\.", "", x).strip().lower()
    return strip(a) == strip(b)


def build(root, topic, sessions):
    rng = random.Random(f"{SEED}-{topic['slug']}")
    pool = {(y, b): ts for y in topic["sessions"] for b, ts in sessions[y].items()}
    with open(root / "data/samples/scorecards" / topic["scorecard"], encoding="utf-8-sig", newline="") as f:
        card = list(csv.DictReader(f))

    key = []
    for r in card:
        year, item = int(r["session_year"]), r["item_no"]
        bill = norm(r["bill_number"])
        found = (year, bill) in pool
        if item in topic["excluded"]:
            label, reason = "excluded", topic["excluded"][item]
        elif not found:
            label, reason = "excluded", "bill not found in the session file"
        else:
            label, reason = {"support": "pro", "oppose": "anti"}[r["position"].split()[0]], ""
        key.append(dict(
            topic=topic["slug"], group=r["group"], session_year=year, item_no=item,
            bill_number=bill, scorecard_bill_as_printed=r["bill_number"], scorecard_position=r["position"],
            expected_label=label, exclusion_reason=reason,
            borderline=topic["borderline"].get(item, "") if label != "excluded" else "",
            lis_title=pool[(year, bill)][0] if found else "", _desc=r["group_description"], _found=found))
    # A judgment is one (item, description) group; an item holding two descriptions is split a/b.
    descs = {}
    for k in key:
        d = descs.setdefault(k["item_no"], [])
        if k["_desc"] not in d:
            d.append(k["_desc"])
    for k in key:
        d = descs[k["item_no"]]
        k["judgment_id"] = f"{topic['prefix']}-{k['item_no']}{'abc'[d.index(k['_desc'])] if len(d) > 1 else ''}"
    for k in key:
        mates = [m for m in key if m["judgment_id"] == k["judgment_id"] and m["bill_number"] != k["bill_number"]]
        k["companion_of"] = " ".join(m["bill_number"] for m in mates)
        k["companion_intro_summaries_differ"] = ""
        if mates and k["_found"]:
            mine = pool[(k["session_year"], k["bill_number"])][1]
            others = [pool[(m["session_year"], m["bill_number"])][1] for m in mates if m["_found"]]
            k["companion_intro_summaries_differ"] = "no" if all(same_text(mine, o) for o in others) else "yes"

    card_bills = sorted({(k["session_year"], k["bill_number"]) for k in key if k["_found"]})
    scored = []
    for yb in sorted(set(pool) - set(card_bills)):
        th, sh = kw_hits(topic["keywords"], *pool[yb])
        if th or sh:
            scored.append((3 * len(th) + len(sh), rng.random(), yb, sorted(set(th + sh))))
    scored.sort(key=lambda x: (-x[0], x[1]))
    kept, dropped = scored[:MAX_KEYWORD_ROWS], scored[MAX_KEYWORD_ROWS:]
    hit_bills = {x[2] for x in scored}
    # Controls: bills and not resolutions (most resolutions are commending or memorial), with zero keyword hits.
    rest = [yb for yb in sorted(set(pool) - set(card_bills) - hit_bills) if yb[1][:2] in ("HB", "SB")]
    controls = rng.sample(rest, N_CONTROLS)

    rows = ([(yb, "scorecard", []) for yb in card_bills] + [(x[2], "keyword", x[3]) for x in kept]
            + [(yb, "control", []) for yb in controls])
    rng.shuffle(rows)
    blind, roles, rid = [], [], {}
    for i, (yb, role, hits) in enumerate(rows, 1):
        rid[yb] = f"{topic['prefix']}{i:03d}"
        blind.append(dict(row_id=rid[yb], session_year=yb[0], bill_number=yb[1],
                          title=pool[yb][0], summary=pool[yb][1]))
        roles.append(dict(row_id=rid[yb], role=role, matched_keywords="; ".join(hits)))
    for k in key:
        k["row_id"] = rid.get((k["session_year"], k["bill_number"]), "")

    part = root / "data/partB"
    (part / "blind").mkdir(parents=True, exist_ok=True)
    (part / "keys").mkdir(parents=True, exist_ok=True)
    write(part / "blind" / f"{topic['slug']}_bills.csv", blind)
    (part / "blind" / f"{topic['slug']}_proposition.txt").write_text(
        f"Proposition: {topic['proposition']}\n\nScope note: {topic['scope']}\n", encoding="utf-8")
    cols = ["topic", "group", "session_year", "item_no", "judgment_id", "bill_number", "row_id",
            "scorecard_bill_as_printed", "scorecard_position", "expected_label", "exclusion_reason",
            "companion_of", "companion_intro_summaries_differ", "borderline", "lis_title"]
    write(part / "keys" / f"{topic['slug']}_key.csv", [{c: k[c] for c in cols} for k in key])
    write(part / "keys" / f"{topic['slug']}_rows.csv", roles)

    live = [k for k in key if k["expected_label"] != "excluded"]
    judg = lambda ks: len({k["judgment_id"] for k in ks})
    excl = [k for k in key if k["expected_label"] == "excluded"]
    why = {}
    for j, reason in {k["judgment_id"]: k["exclusion_reason"] for k in excl}.items():
        why[reason.split(":")[0]] = why.get(reason.split(":")[0], 0) + 1
    return dict(
        topic=topic, key_rows=len(key), key_judgments=judg(key), excluded_judgments=judg(excl), why=why,
        pro=judg([k for k in live if k["expected_label"] == "pro"]),
        anti=judg([k for k in live if k["expected_label"] == "anti"]),
        borderline=judg([k for k in live if k["borderline"]]),
        differ=sorted({k["judgment_id"] for k in live if k["companion_intro_summaries_differ"] == "yes"}),
        pairs=judg([k for k in live if k["companion_of"]]),
        blind_rows=len(blind), scorecard_rows=len(card_bills), keyword_rows=len(kept),
        keyword_hits=len(scored), keyword_dropped=len(dropped), controls=len(controls), control_pool=len(rest),
        min_score=kept[-1][0] if kept else 0)


def write(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def notes(stats):
    out = ["# Part B: blind labelling test inputs", "",
           "Generated by `governments/us-va/normalize/build_partB.py` on 2026-12-17. Do not edit by hand; rerun the script.",
           "Labellers are given `blind/<topic>_proposition.txt` and `blind/<topic>_bills.csv` only. "
           "`keys/` holds the answer keys and row roles and must not be shown to them.", "",
           f"Seed: `{SEED}` (per topic the generator is seeded with `\"{SEED}-<topic slug>\"`).",
           f"Keyword filter: case-insensitive substring match on LIS title and introduced summary. Rows ranked by "
           f"3 x (keywords matched in title) + (keywords matched in summary), ties broken by the seeded generator; "
           f"top {MAX_KEYWORD_ROWS} kept. Controls: {N_CONTROLS} House and Senate bills (not resolutions) drawn at "
           f"random from measures with no keyword match. Text: LIS title (Bills.csv `Bill_description`) and "
           f"\"summary as introduced\" (Summaries.csv), HTML tags stripped, nothing else changed.", "",
           "Rules fixed before labelling: group supports => pro, group opposes => anti. Excluded: items that score "
           "an amendment or budget item; items with internally inconsistent marks; items outside the proposition's "
           "scope; bills not found in the session file. Companion bills sharing one scorecard row with one "
           "description are one judgment (`judgment_id`). `borderline` marks in-scope items whose fit to the "
           "proposition was uncertain when the key was written; they stay in the main score and the scoring "
           "script also reports the rate without them. `companion_intro_summaries_differ` marks companions whose "
           "introduced summaries are not the same text. None of this is to be revised after labels exist.", ""]
    for s in stats:
        t = s["topic"]
        out += [f"## {t['slug']}", "",
                f"- Scorecard: `data/samples/scorecards/{t['scorecard']}`; sessions {', '.join(map(str, t['sessions']))}.",
                f"- Proposition: {t['proposition']}",
                f"- Scope note: {t['scope']}",
                f"- Answer key: {s['key_rows']} bill rows, {s['key_judgments']} judgments; "
                f"{s['excluded_judgments']} excluded ({'; '.join(f'{v} {k}' for k, v in sorted(s['why'].items()))}); "
                f"expected pro {s['pro']}, anti {s['anti']}; borderline {s['borderline']}; companion groups "
                f"{s['pairs']}, of which introduced summaries differ in {len(s['differ'])} ({', '.join(s['differ']) or 'none'}).",
                f"- Blind file: {s['blind_rows']} rows = {s['scorecard_rows']} scorecard bills + {s['keyword_rows']} "
                f"keyword rows (of {s['keyword_hits']} matches; {s['keyword_dropped']} lowest-ranked dropped, lowest "
                f"kept rank score {s['min_score']}) + {s['controls']} controls (from {s['control_pool']} bills with no match).",
                f"- Keywords: {', '.join(t['keywords'])}", ""]
    return "\n".join(out)


def main(root):
    root = Path(root)
    sessions = {y: load_session(root / "data/samples", y) for y in SRC}
    stats = [build(root, t, sessions) for t in TOPICS]
    (root / "data/partB/NOTES.md").write_text(notes(stats), encoding="utf-8")
    for s in stats:
        print({k: v for k, v in s.items() if k != "topic"}, s["topic"]["slug"])


if __name__ == "__main__":
    # self-check of the helpers on made-up values
    assert norm("HB0001") == "HB1" and norm("sj0249") == "SJ249" and norm("HB30 (Governor's Amendment #10)") == "HB30"
    assert clean("<p>A &amp; B</p>\n c") == "A & B c"
    assert same_text("X. This bill is identical to SB 1.", "x.")
    main(sys.argv[1])
