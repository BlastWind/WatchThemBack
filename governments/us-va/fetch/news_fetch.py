"""News candidates for every politician and tier-1 funder: data/news/us-va/candidates.csv (plan.md, step 8).

Searches the WordPress search API of Virginia outlets whose robots.txt lets us read them (data/news/us-va/SOURCES.md),
for articles from 2024 on. One request a second per site; sites run side by side. An article is kept as a candidate
when the entity's name appears in its text; whether it is about this entity (and not a namesake) is for two raters.
What is kept: outlet, date, address, headline, how often the name appears and one short quoted sentence. The article
text itself is read and dropped. Run with python3 -I.
"""
import csv, hashlib, html, json, re, sqlite3, sys, threading, time, urllib.parse, urllib.request
from pathlib import Path

W = Path(__file__).resolve().parents[3]
OUT = W / "data/news/us-va"
OUTLETS = {"Cardinal News": "cardinalnews.org", "VPM": "www.vpm.org", "WRIC": "www.wric.com",
           "Virginia Business": "virginiabusiness.com"}
AFTER, PAGES, UA = "2024-01-01T00:00:00", 3, "research-client"
DROP = r"\b(pac|inc|llc|corp|corporation|co|company|the|political action committee|fund)\b"


def text_of(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h or ""))).strip()


def pattern(kind, name):
    """(search words, regex that must match the article text) for one entity."""
    if kind == "politician":
        w = [t for t in re.sub(r"[^A-Za-z' -]", " ", name).split() if len(t) > 1 and t.lower() not in {"jr", "sr", "ii", "iii"}]
        first, last = w[0], w[-1]
        return f"{first} {last}", re.compile(rf"\b{re.escape(first)}\b(?:\s+[A-Z][a-z]*\.?){{0,2}}\s+{re.escape(last)}\b")
    core = re.sub(r"\s+", " ", re.sub(DROP, " ", re.sub(r"\([^)]*\)|[,.]", " ", name), flags=re.I)).strip()
    return core, re.compile(r"\b" + r"\s+".join(map(re.escape, core.split())) + r"\b", re.I)


assert pattern("politician", "Timothy P. Griffin")[1].search("Del. Timothy P. Griffin, R-Forest")
assert not pattern("politician", "Timothy P. Griffin")[1].search("Timothy Smith and Griffin")
assert pattern("funder", "Dominion Energy, Inc. PAC")[0] == "Dominion Energy"


def quote(text, rx):
    for s in re.split(r"(?<=[.!?])\s+", text):
        if rx.search(s):
            w = s.split()
            return " ".join(w[:40]) + (" ..." if len(w) > 40 else "")
    return ""


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8")), int(r.headers.get("X-WP-TotalPages") or 1)


def entities():
    con = sqlite3.connect(W / "app/trackva.db")
    out = [("politician", pid, n) for pid, n in con.execute("SELECT id, name FROM politician ORDER BY id")]
    with open(W / "data/money/industry/tag1/items.csv", newline="", encoding="utf-8") as f:
        out += [("funder", r["funder_id"], r["name"]) for r in csv.DictReader(f)]
    return out


def run_outlet(outlet, host, ents, rows, lock, log):
    for kind, eid, name in ents:
        words, rx = pattern(kind, name)
        if len(words) < 4:
            continue  # shortcut: names of one short word (an acronym) match too much; left for a later pass
        for page in range(1, PAGES + 1):
            q = urllib.parse.urlencode({"search": words, "after": AFTER, "per_page": 100, "page": page,
                                        "_fields": "date,link,title,content"})
            time.sleep(1)
            try:
                posts, pages = get(f"https://{host}/wp-json/wp/v2/posts?{q}")
            except Exception as e:  # a refusal or error is the site's answer for this query: record and go on
                log.append(f"{outlet}\t{eid}\t{page}\t{e}")
                break
            for p in posts:
                t = text_of(p["content"]["rendered"])
                n = len(rx.findall(t)) + len(rx.findall(text_of(p["title"]["rendered"])))
                if n:
                    with lock:
                        rows.append({"entity_kind": kind, "entity_id": eid, "entity_name": name, "outlet": outlet,
                                     "date": p["date"][:10], "url": p["link"], "headline": text_of(p["title"]["rendered"]),
                                     "times_named": n, "quote": quote(t, rx)})
            if page >= pages:
                break


def main():
    ents = entities()
    rows, lock, log = [], threading.Lock(), []
    ts = [threading.Thread(target=run_outlet, args=(o, h, ents, rows, lock, log)) for o, h in OUTLETS.items()]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    for r in rows:
        r["article_id"] = "news-" + hashlib.sha1(r["url"].encode()).hexdigest()[:10]
    rows.sort(key=lambda r: (r["entity_id"], r["date"], r["url"]))
    OUT.mkdir(parents=True, exist_ok=True)
    cols = ["article_id", "entity_kind", "entity_id", "entity_name", "outlet", "date", "url", "headline", "times_named", "quote"]
    with open(OUT / "candidates.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader(), w.writerows(rows)
    (OUT / "fetch_log.txt").write_text("\n".join(log) + "\n")
    print(len(ents), "entities;", len(rows), "candidate mentions;", len({r["url"] for r in rows}), "articles;",
          len({r["entity_id"] for r in rows}), "entities with any;", len(log), "errors")


if __name__ == "__main__":
    sys.exit(main())
