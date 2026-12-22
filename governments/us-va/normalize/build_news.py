"""News, a hidden noun (plan.md, step 8): python3 -I build_news.py items | build

items: the raters' input (data/news/us-va/judge/items.csv) from the fetched candidates: one row per article and
       entity, with the entity's name, what it is, and the article's outlet, date, headline and quoted sentence.
build: tables news_article (outlet, date, address, headline) and news_mention (article -> politician or funder, about,
       bill, the quote, who decided), and the page data news.json: for each entity, the articles judged about it
       ("subject" or "mentioned"; namesakes and unsettled ones left out). Two raters agreeing; the user's answers on
       the decision page win over them. No article text is kept: the headline and one quoted sentence, linked.
Run after build_politicians.py (needs the politician, candidacy and funder tables).
"""
import csv, json, sqlite3, sys
from collections import defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(W / "raters"))  # -I leaves it off the path
import ledger as LG  # noqa: E402
N = W / "data/news/us-va"
J = N / "judge"
DB = W / "app/trackva.db"
PAGE = W / "app/static/data/us-va"
CAP = 10
SCHEMA = """
CREATE TABLE news_article (id TEXT PRIMARY KEY, outlet TEXT, date TEXT, url TEXT, headline TEXT);
CREATE TABLE news_mention (article_id TEXT, entity_kind TEXT, entity_id TEXT, about TEXT, bill TEXT, quote TEXT, decided_by TEXT);
"""


def read(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def what(con):
    out = {}
    for pid, office, district, party in con.execute("""SELECT c.politician_id, o.name, o.district, c.party FROM candidacy c
            JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id ORDER BY e.cycle"""):
        out[pid] = f"ran for {office}{' district ' + district if district else ''}" + (f", {party}" if party else "")
    for fid, kind, detail in con.execute("SELECT id, kind, detail FROM funder"):
        out[fid] = "political action committee" if detail == "PAC" else "business or organisation" if kind == "business or organisation" else kind
    return out


def items():
    con = sqlite3.connect(DB)
    wh = what(con)
    rows = [{"mention_id": f"{r['article_id']}~{r['entity_id']}", "entity": r["entity_name"], "what": wh.get(r["entity_id"], ""),
             "outlet": r["outlet"], "date": r["date"], "headline": r["headline"], "quote": r["quote"], "_n": int(r["times_named"]),
             "_e": r["entity_id"]} for r in read(N / "candidates.csv")]
    rows = list({r["mention_id"]: r for r in rows}.values())
    # shortcut: the CAP articles naming each entity most often (then newest) are judged; the rest wait for a later run
    per = defaultdict(list)
    for r in rows:
        per[r["_e"]].append(r)
    newest = lambda r: -int(r["date"].replace("-", "") or 0)
    rows = [{k: v for k, v in r.items() if not k.startswith("_")} for e in per.values() for r in sorted(e, key=lambda r: (-r["_n"], newest(r)))[:CAP]]
    J.mkdir(parents=True, exist_ok=True)
    with open(J / "items.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(), w.writerows(rows)
    print(len(rows), "mentions to judge")


def build():
    con = sqlite3.connect(DB)
    con.executescript("DROP TABLE IF EXISTS news_article; DROP TABLE IF EXISTS news_mention;" + SCHEMA)
    cand = {f"{r['article_id']}~{r['entity_id']}": r for r in read(N / "candidates.csv")}
    rul = {}
    for r in read(J / "agreed.csv"):
        rul[r["mention_id"]] = (r["about"], r["r1_bill"] if r["r1_bill"] == r["r2_bill"] else "unclear", "two raters agreeing")
    ans = W / "data/decide/2026-12-21/answers.json"  # the decision page of 2026-12-21 (all of steps 7-9)
    if ans.exists():  # the user's rulings on splits: value is the "about" chosen
        for k, v in json.loads(ans.read_text()).items():
            if k.startswith("m_") and v.get("value"):
                rul[k[2:]] = (v["value"], rul.get(k[2:], ("", "", ""))[1] or "unclear", "the user")
    joined = {a: b for (a, b), r in LG.current(LG.load(LG.path(W)), "person").items() if r["relation"] == "same"}  # judged under an id since joined to another
    arts = {}
    mentions = {}
    for mid, (about, bill, who) in rul.items():
        c = cand[mid]
        arts[c["article_id"]] = (c["article_id"], c["outlet"], c["date"], c["url"], c["headline"])
        eid = joined.get(c["entity_id"], c["entity_id"])
        mentions.setdefault((c["article_id"], eid), (c["article_id"], c["entity_kind"], eid, about, bill, c["quote"], who))  # one article, one person: once
    mentions = list(mentions.values())
    con.executemany("INSERT INTO news_article VALUES (?,?,?,?,?)", sorted(arts.values()))
    con.executemany("INSERT INTO news_mention VALUES (?,?,?,?,?,?,?)", mentions)
    con.commit()
    page = defaultdict(list)
    for aid, kind, eid, about, bill, quote, who in sorted(mentions, key=lambda m: arts[m[0]][2], reverse=True):
        if about in ("subject", "mentioned"):
            _, outlet, date, url, headline = arts[aid]
            page[eid].append([date, outlet, headline, url, about, quote, who])
    (PAGE / "news.json").write_text(json.dumps(page, separators=(",", ":")))
    print(len(arts), "articles;", len(mentions), "judged mentions;", sum(len(v) for v in page.values()), "shown, for", len(page), "entities")


if __name__ == "__main__":
    {"items": items, "build": build}[sys.argv[1]]()
