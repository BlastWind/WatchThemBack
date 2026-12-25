"""What the evidence pipeline (raters/evidence.py) starts from, for Virginia. No web, no model:
python3 -I governments/us-va/normalize/evidence_inputs.py

Writes, under data/evidence/us-va/:
  funders/items.csv       id, name, what, terms (words a search result must show)
  funders/leads.json      {id: {notes, urls}}: the first pass's text and addresses, UNCHECKED, without its kind and industry
  funders/dossiers/<id>.txt  the state's record: whom the funder gave to (every committee type), its bills, gifts near a vote
  fights.json             bills and issues that several funders share: {id: {label, funders, record}}
  members/items.csv, members/leads.json, members/dossiers/<id>.txt, members/queries.csv
Bills are matched by number in the notes, and only when a word of the 2026 bill's title is near the number: the same
number is another bill in another year.
Reads app/us-va.db, the raw bulk files (through build_money's loaders) and data/money/industry/deep_top10/.
"""
import csv, json, re, sqlite3, sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(W / "build"), str(W / "raters"), str(W / "governments/us-va/normalize")]
import build_money as B
import government as G
import load_money as M
import names as L

OUT = W / "data/evidence/us-va"
DEEP = W / "data/money/industry/deep_top10"
BILL = re.compile(r"\b([HS])\.?B\.?\s?(\d{1,4})\b")
TYPE = {short: filed.title().replace(" Of ", " of ") for filed, short in M.COMMITTEE_TYPE.items()}  # as the filings write it: the raters read these lines
NEAR_DAYS, NEAR_FLOOR, TOP = 120, 5000, 20
LAW = ("Va. Code 24.2-954 restricts fundraising by members and statewide officials while the General Assembly is in regular "
       "session, so gifts to them tend to fall before or after it. | https://law.lis.virginia.gov/vacode/24.2-954/")
STOP = {"virginia", "certain", "bill", "relating", "report", "penalty", "penalties", "established", "existing", "state", "with", "from", "that",
        "public", "requirements", "definitions", "effective", "clause", "date", "delayed", "prohibited", "authorized"}


def write_csv(path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def words(text):
    return {w for w in re.findall(r"[a-z]{4,}", text.lower())} - STOP


def bills_in(text, titles):
    """Bills of the 2026 session named in the text, with a word of their title within 300 characters."""
    return {b for m in BILL.finditer(text) for b in [f"{m[1]}B{m[2]}"]
            if b in titles and words(titles[b]) & words(text[max(0, m.start() - 300):m.end() + 300])}


def join_companions(named, titles):
    """Groups of bills that are one fight: a House and a Senate bill with near-equal titles named by a common funder.
    named: {bill: {funder ids}}. Returns a list of sorted bill lists."""
    group = {b: {b} for b in named}
    for a in named:
        for b in named:
            wa, wb = words(titles[a]), words(titles[b])
            if a[0] < b[0] and named[a] & named[b] and len(wa & wb) >= max(2, 0.5 * max(len(wa), len(wb))):
                both = group[a] | group[b]
                for x in both:
                    group[x] = both
    return sorted({tuple(sorted(g)) for g in group.values()})


def money(x):
    return f"${x:,.0f}"


def iso(mdy):
    m, d, y = mdy.split("/")
    return f"{y}-{int(m):02d}-{int(d):02d}"


def days(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def bill_lines(con, bill):
    """The record of one 2026 bill, one fact a line, each with its address."""
    bid = f"va-20261-{bill}"
    title, url = con.execute("SELECT title_raw, lis_url FROM bill WHERE id = ?", (bid,)).fetchone()
    out = [f"{bill} (2026): {title} | {url}"]
    for body, d, y, n, link in con.execute("SELECT body, date_raw, yeas, nays, lis_url FROM roll_call WHERE bill_id = ? AND stage = 'final passage'", (bid,)):
        out.append(f"{bill} (2026): {body} final passage {iso(d)}, {y} yes to {n} no, a margin of {abs(y - n)} | {link}")
    for act, d in con.execute("SELECT action, date FROM governor_action WHERE bill_id = ? ORDER BY date", (bid,)):
        out.append(f"{bill} (2026): Governor's action on {d}: {act} | {url}")
    for what, place, d in con.execute("SELECT outcome, place, date_raw FROM outcome WHERE bill_id = ?", (bid,)):
        out.append(f"{bill} (2026): how it ended: {what}{' in ' + place if place else ''}, {iso(d) if d else 'no date'} | {url}")
    return out


def gifts_near_votes(con, fid, bills):
    """Gifts of NEAR_FLOOR or more to a member within NEAR_DAYS after that member's final vote on one of the bills."""
    rows = con.execute("SELECT member_id, date, SUM(amount), MIN(source) FROM contribution WHERE funder_id = ? AND member_id IS NOT NULL "
                       "AND member_id != '' GROUP BY member_id, date HAVING SUM(amount) >= ?", (fid, NEAR_FLOOR)).fetchall()
    name = dict(con.execute("SELECT id, name FROM names WHERE kind = 'legislator' AND valid_to IS NULL"))
    out = []
    for bill in sorted(bills):
        votes = {}
        for d, y, n, m, v in con.execute("""SELECT r.date_raw, r.yeas, r.nays, v.member_id, v.vote FROM roll_call r JOIN member_vote v
                ON v.roll_call_id = r.id WHERE r.bill_id = ? AND r.stage = 'final passage'""", (f"va-20261-{bill}",)):
            votes[m] = (iso(d), v, abs(y - n))
        for m, d, amount, src in rows:
            if m in votes and 0 <= days(votes[m][0], d) <= NEAR_DAYS:
                vd, v, margin = votes[m]
                out.append((-amount, f"{money(amount)} to {name.get(m, m)} on {d}, {days(vd, d)} days after voting {VOTE.get(v, v)} on {bill} (margin {margin}) | {src}"))
    return [t for _, t in sorted(out)[:12]]


VOTE = {"Y": "yes", "N": "no", "X": "'not voting'", "A": "'abstain'"}


def all_gifts(spellings):
    """Schedule A lines of organisations with one of these normalised names, in every committee's filings.
    spellings: {normalised name: funder id}. Returns {funder id: [(committee, type, date, amount, report id)]}."""
    out, counts = defaultdict(list), Counter()
    kept = {r["ReportId"]: r for r in L.latest(M.reports(counts)).values()}
    lines = [a for a in M.gifts(kept, counts) if not a["IsIndividual"]]
    for a in lines:
        a["key"] = L.funder_key(a, a["rep"]["CommitteeCode"])
    for a in B.drop_large_report_repeats(lines, counts):  # a gift told of at once and again in the regular report counts once
        fid = spellings.get(a["key"][1])
        if fid and a["date"] >= M.RECENT:
            out[fid].append((a["rep"]["CommitteeName"].strip(), TYPE.get(a["rep"]["CommitteeType"], ""), a["date"], a["amount"], a["ReportId"]))
    return out


def recipient_lines(gifts, own):
    """own: the funder's normalised names. What a group pays into its own committee is moved money, not a gift to others."""
    moved = [g for g in gifts if L.norm_org(g[0]) in own]
    gifts = [g for g in gifts if L.norm_org(g[0]) not in own]
    by = defaultdict(list)
    for g in gifts:
        by[g[0], g[1]].append(g)
    ranked = sorted(by.items(), key=lambda kv: -sum(g[3] for g in kv[1]))
    head = f"Gave {money(sum(g[3] for g in gifts))} in {len(gifts)} gifts to {len(by)} committees, 2024 to 2026, every committee type"
    lines = [f"{head}. | https://cfreports.elections.virginia.gov/"] if gifts else ["No gift under this name was found in the state's files."]
    if moved:
        lines.append(f"Besides that, {money(sum(g[3] for g in moved))} was paid into its own committee, {moved[0][0]} (not a gift to others)."
                     f" | https://cfreports.elections.virginia.gov/Report/Index/{max(moved, key=lambda g: g[3])[4]}")
    for (name, kind), gs in ranked[:TOP]:
        big = max(gs, key=lambda g: g[3])
        lines.append(f"To {name} ({kind}): {money(sum(g[3] for g in gs))} in {len(gs)} gifts, {min(g[2] for g in gs)} to {max(g[2] for g in gs)}"
                     f" | https://cfreports.elections.virginia.gov/Report/Index/{big[4]}")
    return lines + ([f"... and {len(ranked) - TOP} more committees"] if len(ranked) > TOP else [])


def notes_of(x):
    """The first pass's words and addresses about one funder. Its kind and industry are left out on purpose."""
    text = [f"Behind it: {x['behind']}", f"What it is: {x['profile']}", f"Stakes: {x['va_stakes']}", f"Its own case: {x['own_case']}"] + \
        [f"News: {n['date']} {n['outlet']}: {n['headline']}. {n['summary']} <{n['url']}>" for n in x["news"]] + \
        [f"Debate ({p['source_name']}): {p['point']} <{p['url']}>" for p in x["public_debate"]] + [f"Not settled: {x['gaps_or_uncertainty']}"]
    urls = [x["own_case_url"]] + x["profile_sources"] + [n["url"] for n in x["news"]] + [p["url"] for p in x["public_debate"]]
    return {"notes": "\n".join(text), "urls": list(dict.fromkeys(u for u in urls if u.startswith("http")))}


def short_name(name):
    """A person's name as the press prints it: 'R. Lee Ware' is Lee Ware, 'J.D. "Danny" Diggs' is Danny Diggs."""
    nick = re.search(r'"(.+?)"', name)
    parts = [p for p in re.sub(r'".*?"', " ", name).replace(",", " ").split() if not re.fullmatch(r"([A-Z]\.)+|[A-Z]|Jr\.?|Sr\.?|I{2,3}|IV", p)]
    return f"{nick[1]} {parts[-1]}" if nick else " ".join(parts)


def member_terms(name):
    """The full name, then the last name alone (the press writes "Mike Jones"); the raters tell namesakes apart."""
    who = short_name(name)
    return f"{who}|{who.split()[-1]}"


def member_queries(mid, name, chamber):
    title, who = ("Senator" if chamber == "Senate" else "Delegate"), short_name(name)
    return [{"entity": mid, "blank": "news", "query": q, "terms": member_terms(name)}
            for q in (f"{title} {who} Virginia General Assembly 2026 bill", f"{who} Virginia {title} news 2025")]


def funders(con):
    items = list(csv.DictReader(open(DEEP / "items.csv", encoding="utf-8", newline="")))
    notes = {x["funder_id"]: notes_of(x) for f in sorted((DEEP / "resolved").glob("*.json")) for x in json.loads(f.read_text())["funders"]}
    titles = {n: t for n, t in con.execute("SELECT number, title_raw FROM bill WHERE id LIKE 'va-20261-%'")}
    bills = {i["funder_id"]: bills_in(notes[i["funder_id"]]["notes"], titles) for i in items}

    # ---- fights: bills, then issues, that several funders share
    named = defaultdict(set)
    for fid, bs in bills.items():
        for b in bs:
            named[b].add(fid)
    fights = {}
    for group in join_companions(named, titles):
        who = set().union(*(named[b] for b in group))
        if len(who) > 1:
            fights["fight-" + "-".join(group).lower()] = {"label": f"{' '.join(group)}: {titles[group[0]]}", "funders": sorted(who),
                                                          "record": [x for b in group for x in bill_lines(con, b)]}
    issues = json.loads((OUT / "funders/method/issues.json").read_text())
    for i in issues["issues"]:
        who = {fid for fid, n in notes.items() if re.search(i["match"], n["notes"], re.I)}
        same = next((f for f in fights.values() if re.search(i["match"], f["label"], re.I)), None)
        if same:  # the issue is a bill already found
            same["funders"] = sorted(who | set(same["funders"]))
        elif len(who) >= issues["least"]:
            fights[f"fight-{i['id']}"] = {"label": i["label"], "funders": sorted(who), "record": []}
    (OUT / "fights.json").write_text(json.dumps(fights, indent=1, ensure_ascii=False))
    # ---- the state's record
    spell = defaultdict(set)
    for fid, name in con.execute("SELECT id, name FROM names WHERE kind = 'funder' AND id IN (%s)" % ",".join("?" * len(items)), [i["funder_id"] for i in items]):
        spell[fid].add(name)
    for i in items:
        spell[i["funder_id"]].add(i["name"])
    gifts = all_gifts({L.norm_org(n): fid for fid, ns in spell.items() for n in ns})
    rows = []
    for i in items:
        fid = i["funder_id"]
        text = [f"NAME IN THE FILINGS: {i['name']} (also: {'; '.join(sorted(spell[fid] - {i['name']})[:20]) or 'no other spelling'})",
                "", "WHOM IT GAVE TO", *recipient_lines(gifts.get(fid, []), {L.norm_org(n) for n in spell[fid]})]
        if i["va_donors"]:
            text += ["", "ITS OWN LARGEST GIVERS, 2024 TO 2026", i["va_donors"]]
        if bills[fid]:
            near = gifts_near_votes(con, fid, bills[fid])
            text += ["", "BILLS NAMED IN THE NOTES ABOUT IT", *(x for b in sorted(bills[fid])[:6] for x in bill_lines(con, b))]
            text += ["", f"GIFTS OF {money(NEAR_FLOOR)} OR MORE WITHIN {NEAR_DAYS} DAYS AFTER A MEMBER'S FINAL VOTE (timing only; it shows no cause)", *near, LAW] if near else []
        p = OUT / f"funders/dossiers/{fid}.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join(text) + "\n", encoding="utf-8")
        rows.append({"id": fid, "name": i["name"], "what": "gave to politicians in Virginia, 2024 to 2026",
                     "terms": "|".join(sorted({L.norm_org(n) for n in spell[fid]}))})
    write_csv(OUT / "funders/items.csv", ["id", "name", "what", "terms"], rows)
    (OUT / "funders/leads.json").write_text(json.dumps(notes, indent=1, ensure_ascii=False))
    print(len(rows), "funders;", sum(1 for f in gifts if gifts[f]), "with gifts found;", len(fights), "shared fights")


def members(con):
    items = list(csv.DictReader(open(W / "data/news/us-va/members_search/items.csv", encoding="utf-8", newline="")))
    news = defaultdict(list)
    for mid, url in con.execute("""SELECT p.member_id, a.url FROM news_mention m JOIN politician p ON p.id = m.entity_id JOIN news_article a
            ON a.id = m.article_id WHERE m.about = 'subject' AND p.member_id IS NOT NULL ORDER BY a.date DESC"""):
        news[mid].append(url)
    rows, qs = [], []
    for i in items:
        what = f"member of the Virginia {'Senate' if i['chamber'] == 'Senate' else 'House of Delegates'}, {i['party']}, district {i['district']}"
        rows.append({"id": i["member_id"], "name": i["name"], "what": what, "terms": member_terms(i["name"])})
        qs += member_queries(i["member_id"], i["name"], i["chamber"])
        p = OUT / f"members/dossiers/{i['member_id']}.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"{i['name']}, {what}\n", encoding="utf-8")
    write_csv(OUT / "members/items.csv", ["id", "name", "what", "terms"], rows)
    write_csv(OUT / "members/queries.csv", ["entity", "blank", "query", "terms"], qs)
    (OUT / "members/leads.json").write_text(json.dumps({r["id"]: {"notes": "", "urls": news[r["id"]][:4]} for r in rows}, indent=1))
    print(len(rows), "members;", sum(1 for r in rows if news[r["id"]]), "with an article already found")


TOTALS = re.compile(r"(Gave \$|To .+ \(.+\): \$|Besides that, )")


def recheck(con):
    """Published claims quoting a total of the state's record that merges or splits have since changed -> funders/out_of_date.csv,
    which build/build_evidence.py leaves off the site. The claims file itself stays as it was made."""
    claims = [c for c in csv.DictReader(open(OUT / "funders/claims.csv", encoding="utf-8", newline="")) if c["status"] == "published" and TOTALS.match(c["quote"])]
    spell = defaultdict(set)
    for fid, name in con.execute("SELECT id, name FROM names WHERE kind = 'funder'"):
        spell[fid].add(name)
    ask = {c["id"] for c in claims}
    gifts = all_gifts({L.norm_org(n): fid for fid in ask for n in spell[fid]})
    now = {fid: "\n".join(recipient_lines(gifts.get(fid, []), {L.norm_org(n) for n in spell[fid]})) for fid in ask}
    line = lambda q: " ".join(q.split(" | ")[0].split()).rstrip(". ")
    old = [c for c in claims if line(c["quote"]) not in " ".join(now[c["id"]].split())]
    write_csv(OUT / "funders/out_of_date.csv", ["id", "text", "quote"], [{k: c[k] for k in ("id", "text", "quote")} for c in old])
    print(len(old), "of", len(claims), "claims quote a total that has changed, about", len({c["id"] for c in old}), "funders")


if __name__ == "__main__":
    con = sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
    if sys.argv[1:] == ["recheck"]:
        sys.exit(recheck(con))
    funders(con)
    members(con)
