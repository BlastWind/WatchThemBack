"""Virginia's open questions as one decision page (app/decide/README.md): writes data/decisions/2026-12-23-us-va/queues/*.json, changes nothing else.

Answers come back in that folder's answers.json. An id says where its answer goes: rule_*, topic_<row> and check_topic_<row> (data/axes/all_sessions),
person_<a>_<b> (the ledger), ballot_<code> (data/ballot/us-va), spend_<purpose> and check_spend_<purpose> (data/money/spending/more).
Run: python3 -I governments/us-va/normalize/ask_open.py"""
import collections, csv, json, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(W / "raters"))
import ledger as LG  # noqa: E402

OUT = W / "data/decisions/2026-12-23-us-va/queues"
SPEND_SHOWN = 40


def read(p):
    with open(W / p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def line(k, v, url="", num=""):
    return {"k": k, "v": v, **({"num": num} if num else {}), **({"url": url} if url.startswith("https://") else {})}


def options(*pairs):
    return [{"value": p[0], "label": p[1], **({"sub": p[2]} if len(p) > 2 else {})} for p in pairs]


def bills(con, keys):
    out = []
    for k in keys:
        year = int(k[:4])  # a vote of 2025 can be on a bill filed in 2024
        t = next(filter(None, (con.execute("SELECT number, title_raw, lis_url, session FROM bill WHERE id = ?", (f"va-{y}{k[4:]}",)).fetchone() for y in (year, year - 1))), None)
        out += [line("Bill", f"{t[0]}: {t[1]}", t[2], t[3][:4])] if t else [line("Bill", k)]
    return out


def topics(con, reg):
    rows = read("data/axes/all_sessions/disagreements.csv")
    one = [r for r in rows if "not placed" in (r["rater_1"], r["rater_2"])]
    split = [(i, r) for i, r in enumerate(rows, 1) if r not in one]
    late = [(f"am_{i}", r) for i, r in enumerate(read("data/axes/amendments/disagreements.csv"), 1)]
    word = {"A": "end A", "B": "end B", "mixed": "both ends (mixed)", "not placed": "not on this topic"}

    def ask(i, r):
        t = reg[r["topic_id"]]
        return {"id": f"topic_{i}", "lines": ([line("Item", r["title"])] if "title" in r else []) + bills(con, [b for b in r["bills"].split() if not b.startswith("us-va-ballot")]) + [line("Topic", t["question"]), line("End A", t["end_a"]), line("End B", t["end_b"]),
                line("Rater 1", f"{word[r['rater_1']]}: {r['reason_1']}"), line("Rater 2", f"{word[r['rater_2']]}: {r['reason_2']}")],
                "options": options(("A", "End A", t["end_a"]), ("B", "End B", t["end_b"]), ("mixed", "Both ends (mixed)"), ("off", "Not on this topic"))}
    rule = {"id": "rule_topics_one", "lines": [line("Rule", f"For {len(one)} bill and topic pairs, one rater put the bill on the topic and the other did not."),
            line("Now", "These bills are not shown on those topics."), line("My suggestion", "Leave them off. A bill missing from a topic misleads less than a bill counted there wrongly.")],
            "options": options(("off", "Leave them off"), ("place", "Put them on", "marked \"one rater, unchecked\""), ("third", "A third rater decides", "one more run on Haiku"), ("show", "Ask me one by one", f"{len(one)} more questions"))}
    return {"order": 1, "title": "Which topic, and which end?", "stack": True,
            "about": f"The two raters split {len(rows)} times on bills of 2023 to 2026. The first question settles {len(one)} of them. Below it are the {len(split)} where both put the bill on the topic "
                     "but at different ends, after {len(late)} on constitutional amendments and ballot questions. Any you leave unanswered stay off that topic, as now.",
            "items": [rule] + [ask(i, r) for i, r in late + split]}


def new_topics(con):
    rows = read("data/axes/new_topics/drafts.csv")
    asked = {r["id"]: r["title"] for r in read("data/ballot/us-va/questions.csv")}
    n = len({b for r in rows for b in r["bill_ids"].split()})
    add = options(("add", "Add it"), ("no", "Do not add it"), ("change", "Add it, reworded", "put your wording in the note"))
    items = [{"id": "rule_new_topics", "lines": [line("Rule", f"{len(rows)} new topics are proposed below. Together they would take in about {n} bills that are on no topic now."),
              line("My suggestion", "Add them all, then change or refuse the ones you dislike below.")],
              "options": options(("all", "Add them all", "except those refused or reworded below"), ("picked", "Only the ones I pick"))}]
    for r in rows:
        ids = r["bill_ids"].split()
        items.append({"id": "newtopic_" + r["draft"], "lines": [line("Topic", r["question"], num=r["subject"]), line("End A", r["end_a"]), line("End B", r["end_b"]), line("Bills", f"about {len(ids)}, such as:")]
                      + bills(con, [ids[0], ids[len(ids) // 2]][:len(ids)]) + [line("Voters", asked[q]) for q in r["ballot_questions"].split(";") if q] + [line("Found by", r["found_by"])], "options": add})
    return {"order": 0, "title": "New topics", "about": "Questions that several bills change the answer to, and that no topic asks yet. Two AI readers looked for them separately; an agent merged and reworded what both found. "
            "They are worded to fit other governments too. Nothing is added without your answer. After it, two raters place the bills.", "items": items}


def broad_topics(con):
    """The broader drafts, each with the bills two raters agreed on. A draft too few bills reached is not asked about."""
    placed, far = {}, json.loads((W / "data/axes/broad_topics/coverage.json").read_text())
    for r in read("data/axes/broad_topics/placements.csv"):
        placed.setdefault(r["topic_id"], []).extend(r["bills"].split())
    rows = sorted((r for r in read("data/axes/broad_topics/drafts.csv") if r["draft"] in placed), key=lambda r: -len(placed[r["draft"]]))
    broad, house = [r for r in rows if r["group"] == "broad"], [r for r in rows if r["group"] == "machinery"]
    reach = lambda which: len({b for r in which for b in placed[r["draft"]]})
    add = options(("add", "Add it"), ("no", "Do not add it"), ("change", "Add it, reworded", "put your wording in the note"))
    rules = [{"id": "rule_broad_topics", "lines": [line("Rule", f"{len(broad)} broad topics are proposed below. Two raters agreed that they take in {reach(broad):,} bills that are on no topic now."),
              line("My suggestion", "Add them all. Where a narrower topic fits a bill, the bill goes on the narrower one.")],
              "options": options(("all", "Add them all", "except those refused or reworded below"), ("picked", "Only the ones I pick"))},
             {"id": "rule_housekeeping_topics", "lines": [line("Rule", f"{len(house)} more topics, at the end of this list, are about how government runs itself: whether a board is created, who sits on it, what an agency must report. They take in {reach(house):,} bills, {far['placed_only_on_housekeeping']} of which fit nothing else."),
              line("Why I ask", "They have two ends, so they are real topics, but few voters would look for them."), line("My suggestion", "Add them, under State government.")],
              "options": options(("all", "Add them as topics"), ("label", "Only a label", "\"Government housekeeping\""), ("no", "Leave these bills on no topic"))},
             {"id": "rule_routine_label", "lines": [line("Rule", f"The raters call {far['routine']:,} bills routine business with no two ends: studies ordered, roads and days named, judges elected, town charters."),
              line("My suggestion", "Label each with its kind, such as \"Routine: study\", and list them apart from the topics.")],
              "options": options(("label", "Label them"), ("no", "Leave them as they are"))},
             {"id": "rule_broad_disputes", "lines": [line("Rule", f"On {far['both_raters_say_a_topic_fits_but_not_which']} bills both raters found a topic, but not the same topic or not the same end."),
              line("My suggestion", "A third rater picks between the two, and the bill is marked as decided that way.")],
              "options": options(("third", "A third rater decides"), ("off", "Leave them on no topic"))}]
    ask = lambda r, ids: {"id": "broadtopic_" + r["draft"], "lines": [line("Topic", r["question"], num=r["subject"]), line("End A", r["end_a"]), line("End B", r["end_b"]), line("Bills", f"{len(ids)} that two raters agreed on, such as:")] + bills(con, [ids[0], ids[len(ids) // 2]]), "options": add}
    return {"order": 0.5, "title": "Broader topics", "about": "Questions wide enough to take in most of the bills that fit no topic. Two AI readers went through each committee's bills, an agent merged and worded what they found, and other raters placed the bills. "
            "Nothing is added without your answer.", "items": rules + [ask(r, placed[r["draft"]]) for r in broad + house]}


def people(con):
    root = LG.people(W)
    root = root if isinstance(root, dict) else dict(root)
    ruled = {frozenset((r["id_a"], r["id_b"])) for r in LG.load(LG.path(W)) if r["entity"] == "person"}

    def about(i):
        ran = con.execute("SELECT e.cycle, e.office_id, c.party, c.committee_name, c.source FROM candidacy c JOIN election e ON e.id = c.election_id WHERE c.politician_id = ? ORDER BY e.cycle DESC", (i,)).fetchall()
        seat = con.execute("SELECT body, party, district FROM member WHERE id = ?", (i,)).fetchone()
        what = [f"{o.replace('us-va-office-', '').replace('-', ' ')}, {c}, {p or 'party not found by us'}, committee: {n or 'none found by us'}" for c, o, p, n, _ in ran[:4]]
        return ("Sat in the " + seat[0] + (f", district {seat[2]}" if seat[2] else "") + f" ({seat[1]}). " if seat else "") + ("Ran for: " + "; ".join(what) if what else "No race found by us"), next((r[4] for r in ran if r[4]), "")
    items, here = [], {r[0] for r in con.execute("SELECT id FROM politician UNION SELECT id FROM member")}
    for r in read("data/people/us-va/pairs.csv"):
        a, b = r["id_a"], r["id_b"]
        if not {a, b} <= here:  # a later build already holds the two as one record
            continue
        if r["rule"] != "look up" or r["looked_up"] == "same" or frozenset((a, b)) in ruled or root.get(a, a) == root.get(b, b):
            continue
        rows = [line(k, f"{n}: {text}", url) for k, n, (text, url) in (("A", r["name_a"], about(a)), ("B", r["name_b"], about(b)))]
        items.append({"id": f"person_{a}_{b}", "_jr": "disagree" in r["why"], "lines": rows + [line("Why open", "The middle names or Jr/Sr disagree, and nothing else ties them." if "disagree" in r["why"] else "Only the name ties them.")]
                      + ([line("Lead", r["page_says"], r["page"])] if r["page"] else []), "options": options(("same", "One person"), ("different", "Two people"))})
    items.sort(key=lambda i: i.pop("_jr"))
    return {"order": 2, "title": "One person or two?", "about": f"{len(items)} pairs of politicians whose names fit, with nothing else in our records that ties them. We have not searched the web for most of these. Each side shows what the state's records say. "
            "Any you leave unanswered stay two people, as now, and I look for a page that settles them.", "items": items}


def ballot():
    q = {r["id"]: f"{r['title']} ({r['date']})" for r in read("data/ballot/us-va/questions.csv")}
    side = lambda s: re.sub(r"us-va-ballot-[\d-]+", lambda m: q.get(m[0], m[0]), s).replace(" | ", ", on: ")
    rows = read("data/ballot/us-va/disagreements.csv")
    one = [r for r in rows if r["what_is_open"].startswith("Only rater 1 found a side.")]
    items = [{"id": "rule_ballot_one", "lines": [line("Rule", f"For {len(one)} of these {len(rows)} committees only one rater found a side, usually on the committee's own state registration."),
              line("Now", "We show that side, marked \"one rater, unchecked\", with a link to the page."), line("My suggestion", "Keep showing it: the registration is the committee's own statement.")],
              "options": options(("keep", "Keep showing the side"), ("hide", "Show \"side not settled\" instead"))}]
    for r in rows:
        items.append({"id": "ballot_" + r["code"], "lines": [line("Committee", r["name"], num=r["code"]), line("Open", r["what_is_open"]),
                      *[line(f"Rater {n}", side(r[f"rater_{n}"]) + (f". “{r[f'rater_{n}_quote'][:260]}”" if r[f"rater_{n}_quote"] else ""), r[f"rater_{n}_source"]) for n in (1, 2)]],
                      "options": options(("yes", "For a yes vote"), ("no", "For a no vote"), ("unsettled", "Not settled"))})
    return {"order": 3, "title": "Which side was this ballot committee on?", "about": "Committees that raised money on a ballot question. Real disagreements come first. If the question is wrong and not the side, say so in the note. Any you leave unanswered follow the first answer, or stay as they are.", "items": items}


def spending():
    cats = {r["category_id"]: r.get("name") or r.get("category") or r["category_id"] for r in read("data/money/spending/categories.csv")}
    size = {r["purpose_id"]: r for r in read("data/money/spending/more/items.csv")}
    rows = sorted(read("data/money/spending/more/disagreements.csv"), key=lambda r: -float(size[r["purpose_id"]]["dollars"]))
    usd = lambda xs: f"${sum(float(size[r['purpose_id']]['dollars']) for r in xs):,.0f}"
    pair = lambda r: (r["r1_category"], r["r2_category"])
    items = [{"id": "rule_spend_rest", "lines": [line("Rule", f"The raters split on {len(rows)} spending descriptions worth {usd(rows)}. The {min(SPEND_SHOWN, len(rows))} largest are below ({usd(rows[:SPEND_SHOWN])})."),
              line("Now", "All of them show as Unclear, which is what your last page set for small splits."), line("My suggestion", "Keep the smaller ones as Unclear.")],
              "options": options(("unclear", "Keep them as Unclear"), ("third", "A third rater decides", "one more run on Haiku"))}]
    for r in rows[:SPEND_SHOWN]:
        s, picks = size[r["purpose_id"]], [c for c in dict.fromkeys(pair(r)) if c != "unclear"]
        items.append({"id": "spend_" + r["purpose_id"], "lines": [line("Description", s["purpose"]), line("Spent", f"${float(s['dollars']):,.0f} in {s['payments']} payments"), line("Raters 1 / 2", " / ".join(cats[c] for c in pair(r)))],
                      "options": options(*[(c, cats[c]) for c in picks], ("unclear", "Unclear"), ("other", "Another category", "name it in the note"))})
    return {"order": 4, "title": "What was this money spent on?", "about": "Descriptions campaigns wrote on their spending reports, largest first. Any you leave unanswered follow the first answer.", "items": items}


def checks(con, reg):
    right = options(("right", "Right"), ("wrong", "Wrong", "say what it should be in the note"))
    cats = {r["category_id"]: r.get("name") or r.get("category") or r["category_id"] for r in read("data/money/spending/categories.csv")}
    size = {r["purpose_id"]: r["purpose"] for r in read("data/money/spending/more/items.csv")}
    items = [{"id": f"check_topic_{i}", "lines": bills(con, [f"{r['session']}-{r['bill_number']}"]) + [line("Topic", reg[r["topic_id"]]["question"]),
              line("Placed at", "both ends" if r["end"] == "mixed" else reg[r["topic_id"]]["end_" + r["end"].lower()]), line("Reason", r["reason"])], "options": right}
             for i, r in enumerate(read("data/axes/all_sessions/handcheck.csv"), 1)]
    items += [{"id": "check_spend_" + r["purpose_id"], "lines": [line("Description", size[r["purpose_id"]]), line("Sorted as", cats[r["category"]])], "options": right} for r in read("data/money/spending/more/handcheck.csv")]
    return {"order": 5, "title": "Optional: spot-check what the raters agreed on", "about": f"{len(items)} random picks from what both raters agreed on. They measure how often agreement is right. Skipping them changes nothing; the site keeps saying no person has checked.", "items": items}


def main():
    con = sqlite3.connect(f"file:{W / 'app/trackva.db'}?mode=ro", uri=True)
    reg = {t["id"]: t for t in json.load(open(W / "data/registry/topics.json"))["topics"]}
    sections = {"0-new-topics": new_topics(con), "0b-broad-topics": broad_topics(con), "1-topics": topics(con, reg), "2-people": people(con), "3-ballot": ballot(), "4-spending": spending(), "5-checks": checks(con, reg)}
    ids = [i["id"] for s in sections.values() for i in s["items"]]
    assert len(ids) == len(set(ids)) and all(re.fullmatch(r"[A-Za-z0-9_-]+", i) for i in ids)
    text = json.dumps(sections)
    assert not re.search(r"[\w.]+@[\w-]+\.\w+|\(?\b\d{3}\)?[-. ]\d{3}[-.]\d{4}\b", text), "contact details"
    OUT.mkdir(parents=True, exist_ok=True)
    for name, s in sections.items():
        (OUT / f"{name}.json").write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n")
        print(name, len(s["items"]))


if __name__ == "__main__":
    main()
