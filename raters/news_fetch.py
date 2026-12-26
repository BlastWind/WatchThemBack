"""News candidates for every politician and the largest donors of a government: python3 -I raters/news_fetch.py <government> (plan.md, step 8).

Writes candidates.csv in its news folder; build/build_news.py items turns that into the raters' input. Rows already there stay, so an article judged once
keeps its judgment. Searches the WordPress search API of the outlets in its build.json ("news_sites") from the year names.json gives on. A host followed by a path is a paper on Ellington
(site software many local papers use): the path is its story search, and each article found is opened, so run this with Hound's Python then. Before an outlet
goes on that list, read its robots.txt and say in SOURCES.md what it allows: a site that refuses AI agents by name refuses us. Five requests a second at most per site; sites run side by side. An article is kept as a candidate
when the entity's name appears in its text; whether it is about this entity (and not a namesake) is for two raters.
What is kept: outlet, date, address, headline, how often the name appears and one short quoted sentence. The article
text itself is read and dropped.
"""
import csv, hashlib, html, json, re, sqlite3, sys, threading, time, urllib.parse, urllib.request
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(W / "build"), str(W / "raters")]
import government as G  # noqa: E402
from people import NICKNAMES  # noqa: E402
from search import no_contacts  # noqa: E402

OUT = G.data("news")
OUTLETS = G.CONFIG.get("news_sites", {})  # {outlet: its host, or its host and the path of its story search}
AFTER, PAGES, UA = f"{G.NAMES['news']['since']}-01-01T00:00:00", 3, "research-client"
DONORS = 500  # the largest donors that are not people
DROP = r"\b(pac|inc|llc|corp|corporation|co|company|the|political action committee|fund)\b"


def text_of(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h or ""))).strip()


def pattern(kind, name):
    """([search words], regex that must match the article text) for one entity. A politician is looked for under a nickname too: the filed name is not the one papers use."""
    if kind == "politician":
        w = [t for t in re.sub(r"[^A-Za-z' -]", " ", name).split() if len(t) > 1 and t.lower() not in {"jr", "sr", "ii", "iii"}]
        first, last, quoted = w[0], w[-1], re.findall(r'"([A-Za-z]+)"', name)
        firsts = list(dict.fromkeys([first, *quoted, *(n.capitalize() for g in NICKNAMES if first.lower() in g for n in sorted(g))]))
        return [f"{f} {last}" for f in firsts], re.compile(rf"\b(?:{'|'.join(map(re.escape, firsts))})\b(?:\s+[A-Z][a-z]*\.?){{0,2}}\s+{re.escape(last)}\b")
    core = re.sub(r"\s+", " ", re.sub(DROP, " ", re.sub(r"\([^)]*\)|[,.]", " ", name), flags=re.I)).strip()
    return [core], re.compile(r"\b" + r"\s+".join(map(re.escape, core.split())) + r"\b", re.I)


assert pattern("politician", "Timothy P. Griffin")[1].search("Del. Timothy P. Griffin, R-Forest")
assert not pattern("politician", "Timothy P. Griffin")[1].search("Timothy Smith and Griffin")
assert pattern("funder", "Dominion Energy, Inc. PAC")[0] == ["Dominion Energy"]
assert pattern("politician", 'Patrick S. "Pat" Herrity')[1].search("Supervisor Pat Herrity (R)") and "Pat Herrity" in pattern("politician", 'Patrick S. "Pat" Herrity')[0]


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


STORY = re.compile(r'href="(/[a-z/]+/(20\d\d)/([a-z]{3})/(\d\d)/[^"#?]+)"')  # an Ellington address carries its date
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def stories(page):
    """[(address, day)] of an Ellington result page, those before the year names.json gives left out."""
    return [(u, f"{y}-{MONTHS.index(m) + 1:02d}-{d}") for u, y, m, d in dict.fromkeys(STORY.findall(page)) if m in MONTHS and y >= AFTER[:4]]


assert stories('<a href="/news/2099/nov/04/a-b/"><a href="/news/2099/nov/04/a-b/#c"><a href="/news/1999/nov/04/a/">') == [("/news/2099/nov/04/a-b/", "2099-11-04")]


def ellington(site, words, page, held):
    """The same as get() for WordPress: ([posts], number of pages). held: {address: post} of this outlet, so an article is opened once."""
    import pages as P  # needs Hound's Python, only for such a paper
    host = site.split("/")[0]
    def read(url):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
            return r.read()
    found = read(f"https://{site}?" + urllib.parse.urlencode({"q": f'"{words}"', "search_type": "all_results", "page": page})).decode("utf-8", "replace")
    out = []
    for path, day in stories(found):
        url = f"https://{host}{path}"
        if url not in held:
            time.sleep(0.2)
            body = read(url)
            text, title = P.text_of(body, "text/html", url)[0], (re.search(r"<title>(.*?)</title>", body.decode("utf-8", "replace"), re.S) or ["", ""])[1]
            held[url] = {"date": day, "link": url, "title": {"rendered": title}, "content": {"rendered": html.escape(text)}}
        out.append(held[url])
    return out, page + (f"page={page + 1}" in found)


def entities():
    con = sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
    out = [("politician", pid, n) for pid, n in con.execute("SELECT id, name FROM politician ORDER BY id")]
    out += [("funder", i, n) for i, n in con.execute("""SELECT g.funder_id, n.name FROM contribution g JOIN funder f ON f.id = g.funder_id JOIN names n ON n.id = f.id AND n.kind = 'funder'
        WHERE f.kind <> 'individual' GROUP BY 1 ORDER BY sum(g.amount) DESC, 1 LIMIT ?""", (DONORS,))]
    return out


def run_outlet(outlet, host, ents, rows, lock, log):
    held = {}
    for kind, eid, name, words, rx in ((*e, w, rx) for e in ents for ws, rx in [pattern(*e[::2])] for w in ws):
        if len(words) < 4:
            continue  # shortcut: names of one short word (an acronym) match too much; left for a later pass
        for page in range(1, (PAGES if "/" not in host else 8) + 1):  # Ellington lists the oldest among the newest
            q = urllib.parse.urlencode({"search": words, "after": AFTER, "per_page": 100, "page": page,
                                        "_fields": "date,link,title,content"})
            time.sleep(0.2)
            try:
                posts, pages = ellington(host, words, page, held) if "/" in host else get(f"https://{host}/wp-json/wp/v2/posts?{q}")
            except Exception as e:  # a refusal or error is the site's answer for this query: record and go on
                log.append(f"{outlet}\t{eid}\t{page}\t{e}")
                if getattr(e, "code", 0) in (401, 403, 429, 503):
                    return  # refused or overloaded: leave this site alone
                break
            for p in posts:
                t = text_of(p["content"]["rendered"])
                n = len(rx.findall(t)) + len(rx.findall(text_of(p["title"]["rendered"])))
                if n:
                    with lock:
                        rows.append({"entity_kind": kind, "entity_id": eid, "entity_name": name, "outlet": outlet,
                                     "date": p["date"][:10], "url": p["link"], "headline": text_of(p["title"]["rendered"]),
                                     "times_named": n, "quote": no_contacts(quote(t, rx))})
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
    held = G.read_csv(OUT / "candidates.csv") if (OUT / "candidates.csv").exists() else []
    rows = list({(r["article_id"], r["entity_id"]): r for r in [*rows, *held]}.values())  # one found under two first names once; one held before stays as it was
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
