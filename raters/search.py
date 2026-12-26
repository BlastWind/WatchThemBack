"""Run search queries through Hound, one at a time: <hound python> -I raters/search.py <queries.csv> <searches.jsonl>

<hound python> is "$(uv tool dir)/hound-mcp/bin/python" (it has the MCP client). The server started is the one pinned in
.mcp.json, and only its search tool is called: its fetch, crawl and screenshot tools pose as a browser (AGENTS.md).

queries.csv: entity, blank, query, terms. `terms` ('|' between them) are words of which a result must show at least one
             in its title, preview or address to count as naming the entity; empty: a fight, which has no name.
searches.jsonl: one line per search, appended: entity, blank, query, date, engines (that answered), blocked (that did
             not), error, dropped (title and address of the results left out), results [{title, url, snippet, engines, named}]. A result is dropped when its address is a search engine's
             own redirect, or when it neither names the entity nor shares two words with the search. A page whose
             preview does not name the entity may still be about it (the press writes "Mike Jones"), so it is kept with
             named = false and raters/evidence.py ranks it last and leaves it out if the page itself never names it.
A search already in the file without an error is skipped, so the script can be re-run after a stop. It stops by itself
(exit code 2) after DRY searches in a row with no result at all: the engines are refusing us, so wait an hour and re-run.
"""
import asyncio, csv, datetime, json, random, re, sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pages import alone  # noqa: E402

W = Path(__file__).resolve().parents[1]
PLACES = sorted({json.loads(p.read_text(encoding="utf-8"))["place"] for p in (W / "governments").glob("*/names.json")})  # a place's own name says nothing about a result
PACE, JITTER, DRY, TIMEOUT = 3.0, 3.0, 4, 60
# Measured 2026-12-21 over 35 searches: Brave's addresses are its own redirects (useless here), and DuckDuckGo, Qwant and
# Mojeek refused every time. Asking only these four leaves the places in the list to addresses we can open.
OPTIONS = {"max_results": 10, "engines": ["startpage", "yandex", "yahoo", "google"]}


CONTACT = re.compile(r"[\w.+-]+@[\w-]+(\.[a-z]{2,})+|(?<![\d/=_-])(\+?1[-. ])?(\(\d{3}\) ?|\d{3}[-. ])\d{3}[-. ]\d{4}(?![\d-])"
                     r"|\bP\.? ?O\.? Box \d+|\b[A-Z]{2},? \d{5}(-\d{4})?(?![\d-])"  # a post box; a state and its ZIP code
                     r"|\b\d{2,5} (?:[NSEW]\.? )?(?!Supreme |General |House |Senate " + "".join(f"|{re.escape(p)} " for p in PLACES) + r")([A-Z][a-z]+ ){1,3}(Street|Road|Avenue|Drive|Lane|Court|Boulevard|Highway|Pike|Suite|St\.?|Rd\.?|Ave\.?|Dr\.?|Ln\.?|Blvd\.?|Ct\.?|Hwy\.?)(?!\w)")


def no_contacts(text):
    """Emails, phone numbers and street addresses stay out of the log, which is in git (AGENTS.md)."""
    return CONTACT.sub("[contact removed]", text)


def read_log(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def todo(queries, log):
    """Queries not yet answered. An error or an empty answer from no engine at all is tried again."""
    done = {(x["entity"], x["query"]) for x in log if not x["error"]}
    return list({(q["entity"], q["query"]): q for q in queries if (q["entity"], q["query"]) not in done}.values())


def plain(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def shown(result):
    u = urlsplit(result["url"])
    return f" {plain(' '.join((result['title'], result['snippet'], u.netloc, u.path)))} "


def names_it(result, terms):
    """Whether a result shows one of the terms, as whole words in any case, or run together in the site's name."""
    text, host = shown(result), plain(urlsplit(result["url"]).netloc).replace(" ", "")
    return any(f" {w} " in text or (len(w) > 7 and w.replace(" ", "") in host) for w in map(plain, terms.split("|")) if w)


def keep(result, q):
    u = urlsplit(result["url"])
    stems = lambda text: {w[:5] for w in plain(text).split() if len(w) > 3 and w not in {x for p in PLACES for x in plain(p).split()}}  # donation, donations
    return u.scheme in ("http", "https") and "." in u.netloc and \
        (names_it(result, q.get("terms", "")) or len(stems(q["query"]) & stems(shown(result))) >= 2)


def entry(q, reply, today):
    """One line of the log from Hound's reply."""
    got = reply.get("results", [])
    kept = [{"title": r["title"], "url": r["url"], "snippet": r["snippet"], "engines": r.get("source", ""),
             "named": names_it(r, q.get("terms", ""))} for r in got if keep(r, q)]
    engines = reply.get("engines_used", [])
    return {"entity": q["entity"], "blank": q["blank"], "query": q["query"], "date": today, "engines": engines,
            "blocked": reply.get("engine_blocked", []), "dropped": [f"{r['title']} | {r['url'][:200]}" for r in got if not keep(r, q)],
            "error": "" if got or engines else reply.get("error") or "no engine answered", "results": kept}


async def main(queries_csv, log_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    with open(queries_csv, encoding="utf-8", newline="") as f:
        left = todo(list(csv.DictReader(f)), read_log(log_path))
    hound = json.loads((W / ".mcp.json").read_text())["mcpServers"]["hound"]
    log_path.parent.mkdir(parents=True, exist_ok=True)
    print(len(left), "searches to run", flush=True)
    dry = 0
    async with stdio_client(StdioServerParameters(command=hound["command"], args=hound["args"])) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        for n, q in enumerate(left, 1):
            with alone("hound-search"):  # one search at a time on this computer, whichever run it belongs to
                try:
                    res = await asyncio.wait_for(s.call_tool("mcp_smart_search", {"query": q["query"], "options": OPTIONS}), TIMEOUT)
                    reply = json.loads(res.content[0].text)
                except Exception as e:  # logged as a failed search and tried again on the next run
                    reply = {"error": repr(e)[:200]}
                line = entry(q, reply, datetime.date.today().isoformat())
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(no_contacts(json.dumps(line, ensure_ascii=False)) + "\n")
                print(f"{n}/{len(left)} {q['entity']} [{q['blank']}] {len(line['results'])} kept, {len(line['dropped'])} dropped {line['error']}", flush=True)
                dry = 0 if line["results"] or line["dropped"] else dry + 1
                if dry == DRY:
                    print(f"STOPPED: {DRY} searches in a row found nothing. The engines are probably refusing us. Wait an hour, then run the same command.")
                    return 2
                await asyncio.sleep(PACE + random.random() * JITTER)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(Path(sys.argv[1]), Path(sys.argv[2]))))
