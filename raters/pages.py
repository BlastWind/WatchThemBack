"""Open web pages and keep their text: <hound python> -I raters/pages.py <urls.csv> <folder> [links]
"links" keeps the links inside the article, for raters/deeper.py.

<hound python> is "$(uv tool dir)/hound-mcp/bin/python": its trafilatura and pypdfium2 read the text out of a page or a PDF.
None of Hound's own fetching is used. Rules (AGENTS.md): we say we are "research-client", read robots.txt first, send
five requests a second at most to any one site (or what its Crawl-delay asks) with up to 8 sites open at a time, and take a refusal, a 403 or a block page as final.

urls.csv needs a `url` column. <folder>/index.csv (committed) gets one row per address: url, final_url, date, status,
file, title, outlet, published, chars. <folder>/text/ (git-ignored) holds the text. An address already in the index is
not asked for again, whatever its status, except after a network failure ("failed: ...").

If every page fails with CERTIFICATE_VERIFY_FAILED, this computer's network adds a certificate Hound's Python does not know.
Never turn checking off: name the certificates the computer trusts, for example
  export SSL_CERT_FILE="$(python3 -c 'import ssl; print(ssl.get_default_verify_paths().cafile)')"
"""
import collections, contextlib, csv, datetime, fcntl, hashlib, ipaddress, json, re, signal, socket, sys, tempfile, time, urllib.error, urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urljoin, urlsplit

W = Path(__file__).resolve().parents[1]
UA = "research-client"
COLS = ["url", "final_url", "date", "status", "file", "title", "outlet", "published", "chars"]
MAX_BYTES, MIN_CHARS, MAX_DELAY, MAX_SECONDS = 8_000_000, 400, 30, 90
PAUSE = 0.2  # seconds after each request to a site: at most five a second
WORKERS = 8  # sites open at a time (the user, 2026-12-22)
NEVER = {"vertexaisearch.cloud.google.com": "a search redirect, not a page"}
# A site that refuses AI agents by name refuses us (the user, 2026-12-20, plan.md). The question "keep using VPM, WRIC
# and Virginia Business, which name only training crawlers?" is on the decision page; until it says keep, they count too.
AI_NAMES = ("claude-user", "claudebot", "claude-web", "claude-searchbot", "anthropic-ai")
ASKED = {"vpm.org", "wric.com", "virginiabusiness.com"}
ANSWERS = W / "data/decide/2026-12-21/answers.json"
BLOCK_PAGE = re.compile(r"verify (that )?you are (a )?human|are you a robot|enable javascript and cookies|access (to this page has been )?denied"
                        r"|checking your browser|unusual traffic|just a moment\.\.\.|netskope|blocked by your (organi[sz]ation|administrator)", re.I)


# ---- robots.txt (RFC 9309; urllib.robotparser reads neither wildcards nor a second "User-agent: *" group) ----

def parse_robots(text):
    """{agent (lower case): {"rules": [(allow?, path)], "delay": seconds}}"""
    groups, current, in_rules = {}, [], True
    for line in text.splitlines():
        key, _, value = line.split("#", 1)[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent":
            current = [value.lower()] if in_rules else current + [value.lower()]
            in_rules = False
            groups.setdefault(value.lower(), {"rules": [], "delay": 0.0})
        elif key in ("allow", "disallow", "crawl-delay"):
            in_rules = True
            for a in current:
                if key == "crawl-delay":
                    groups[a]["delay"] = float(value) if re.fullmatch(r"\d+(\.\d+)?", value) else 0.0
                elif value:
                    groups[a]["rules"].append((key == "allow", value))
    return groups


def group_for(groups, agent):
    return groups.get(agent) or groups.get("*") or {"rules": [], "delay": 0.0}


def allowed(rules, path):
    """The longest matching rule decides; an allow wins a tie; no match means allowed."""
    rx = lambda p: re.escape(p).replace(r"\*", ".*").removesuffix(r"\$") + ("$" if p.endswith("$") else "")
    hits = [(len(p), ok) for ok, p in rules if re.match(rx(p), path)]
    return max(hits)[1] if hits else True


def refuses(groups, url, exempt=frozenset()):
    """'' if we may read the address, else who is refused: our own name (or everyone), or AI agents by name."""
    u = urlsplit(url)
    path = (u.path or "/") + (f"?{u.query}" if u.query else "")
    if not allowed(group_for(groups, UA)["rules"], path):
        return "robots.txt refuses every automated visitor here"
    named = [a for a in AI_NAMES if a in groups and not allowed(groups[a]["rules"], path)]
    if named and not (on(u.netloc, exempt) and "claude-user" not in named):
        return "robots.txt refuses AI agents by name (" + ", ".join(named) + ")"
    return ""


def on(host, domains):
    return next((d for d in domains if host.lower() == d or host.lower().endswith("." + d)), "")


def exempt_hosts():
    answers = json.loads(ANSWERS.read_text()) if ANSWERS.exists() else {}
    return ASKED if answers.get("news_outlets", {}).get("value") == "keep" else frozenset()


# ---- fetching ------------------------------------------------------------------------------------------------

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):  # each hop is followed by hand, so robots.txt is read for the host it leads to
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def public(url):
    """Only ordinary web addresses: a search result must not send us to a machine on this network."""
    u = urlsplit(url)
    return u.scheme in ("http", "https") and u.hostname and \
        all(ipaddress.ip_address(i[4][0].split("%")[0]).is_global for i in socket.getaddrinfo(u.hostname, None))


def site(url):
    """www.example.com and news.example.com count as one site."""
    return ".".join((urlsplit(url).hostname or "").split(".")[-2:])


@contextlib.contextmanager
def alone(name):
    """One holder at a time on this computer: two workers can meet at one site through a redirect."""
    folder = Path(tempfile.gettempdir()) / "research-client-locks"
    folder.mkdir(exist_ok=True)
    with open(folder / hashlib.sha1(name.encode()).hexdigest(), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)  # let go when the file closes
        yield


def get(url, wait=0):
    """(status, headers, body). The site is ours alone for the wait, the one request and the pause."""
    with alone(site(url)):
        time.sleep(wait)
        return request(url)


def request(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/pdf,text/plain,*/*;q=0.5"})
    try:
        with OPENER.open(req, timeout=20) as r:
            return r.status, r.headers, r.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as e:
        return e.code, e.headers, b""
    finally:
        time.sleep(PAUSE)


def robots_for(host, scheme, cache):
    """A missing robots.txt (4xx) allows all; a server error refuses for now (RFC 9309)."""
    if host not in cache:
        url = f"{scheme}://{host}/robots.txt"
        for _ in range(4):
            status, head, body = get(url)
            if status not in (301, 302, 303, 307, 308) or not head.get("Location"):
                break
            url = urljoin(url, head["Location"])
            if not public(url):
                break
        cache[host] = parse_robots(body.decode("utf-8", "replace")) if status == 200 else \
            {"*": {"rules": [(False, "/")], "delay": 0.0}} if status >= 500 or status in (401, 403, 429) else {}
    return cache[host]


def text_of(body, ctype, url, links=False):
    """(text, title, outlet, published). Boilerplate is left out. links: keep the article's own links, as [words](address)."""
    if body[:5] == b"%PDF-":
        import pypdfium2
        pdf = pypdfium2.PdfDocument(body)
        return "\n".join(pdf[i].get_textpage().get_text_range() for i in range(min(len(pdf), 60))), "", "", ""
    if "html" not in ctype and not body.lstrip()[:1] == b"<":
        return (body.decode("utf-8", "replace"), "", "", "") if ctype.startswith("text/plain") else ("", "", "", "")
    import trafilatura
    text = trafilatura.extract(body, url=url, favor_recall=True, include_comments=False, include_links=links) or ""
    m = trafilatura.extract_metadata(body, default_url=url, extensive=False)  # only a date the page states, never a guess
    return text, *((m.title or "", m.sitename or "", "" if (m.date or "").endswith("-01-01") or not urlsplit(url).path.strip("/") else m.date or "") if m else ("", "", ""))


def fetch(url, cache, exempt, links=False):
    """One index row and the page's text ('' unless its status is ok)."""
    row = dict.fromkeys(COLS, "") | {"url": url, "final_url": url, "date": datetime.date.today().isoformat(), "chars": 0}
    try:
        for _ in range(5):
            here = row["final_url"]
            host = urlsplit(here).netloc
            never = on(host, NEVER)
            if never:
                return row | {"status": f"not opened: {never} is {NEVER[never]}"}, ""
            if not public(here):
                return row | {"status": "not opened: not a public web address"}, ""
            groups = robots_for(host, urlsplit(here).scheme, cache)
            no = refuses(groups, here, exempt)
            if no:
                return row | {"status": f"refused: {no}"}, ""
            delay = min(group_for(groups, UA)["delay"], MAX_DELAY)
            status, head, body = get(here, max(0, delay - PAUSE))
            if status in (301, 302, 303, 307, 308) and head.get("Location"):
                row["final_url"] = urljoin(here, head["Location"])
                continue
            break
        else:
            return row | {"status": "failed: too many redirects"}, ""
        if status != 200:
            return row | {"status": f"refused: {status}" if status in (401, 402, 403, 429, 451) else f"no page: {status}"}, ""
        if len(body) > MAX_BYTES:
            return row | {"status": "no page: too large"}, ""
        text, title, outlet, published = text_of(body, (head.get("Content-Type") or "").lower(), row["final_url"], links)
        sys.path[:0] = [str(Path(__file__).resolve().parent)]  # a worker process does not start in this folder
        from search import no_contacts  # here: search.py imports this file
        title, outlet = no_contacts(title), no_contacts(outlet)  # the index is in git, the text is not
        row |= {"title": title, "outlet": outlet or on(host, [host.removeprefix("www.")]), "published": published, "chars": len(text)}
        if len(text) < 3000 and BLOCK_PAGE.search(title + " " + text):
            return row | {"status": "refused: a block page"}, ""
        if len(text) < MIN_CHARS:
            return row | {"status": "no page: too little text to read"}, ""
        return row | {"status": "ok", "file": hashlib.sha1(url.encode()).hexdigest()[:12] + ".txt"}, text
    except ImportError:  # our own fault, never the site's: stop
        raise
    except Exception as e:  # one bad page must not stop the run; it is logged and tried again next time
        return row | {"status": f"failed: {type(e).__name__} {str(e)[:80]}"}, ""


def read_index(folder):
    """{url: row}; a later row for the same address wins."""
    p = Path(folder) / "index.csv"
    if not p.exists():
        return {}
    with open(p, encoding="utf-8", newline="") as f:
        return {r["url"]: r for r in csv.DictReader(f)}


def too_slow(*_):
    raise TimeoutError(f"no answer within {MAX_SECONDS} seconds")


def open_site(urls, folder, links=False):
    """One worker process, one site's addresses in turn; each row is written as soon as it is known."""
    signal.signal(signal.SIGALRM, too_slow)  # a site that sends a few bytes at a time never trips the socket's own limit
    cache, exempt = {}, exempt_hosts()
    for url in urls:
        signal.alarm(MAX_SECONDS)
        row, text = fetch(url, cache, exempt, links)
        signal.alarm(0)
        if text:
            (folder / "text" / row["file"]).write_text(text, encoding="utf-8")
        with alone(str(folder.resolve())), open(folder / "index.csv", "a", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, COLS, lineterminator="\n").writerow(row)
        print(f"{row['status'][:70]} {row['chars']} {url[:110]}", flush=True)
    return len(urls)


def main(urls_csv, folder, links=False):
    with open(urls_csv, encoding="utf-8", newline="") as f:
        urls = list(dict.fromkeys(r["url"] for r in csv.DictReader(f)))
    have = read_index(folder)
    left = [u for u in urls if u not in have or have[u]["status"].startswith("failed")]
    (folder / "text").mkdir(parents=True, exist_ok=True)
    index, sites = folder / "index.csv", collections.defaultdict(list)
    for u in left:
        sites[site(u)].append(u)
    print(len(left), "pages to open on", len(sites), "sites", flush=True)
    if not index.exists():
        index.write_text(",".join(COLS) + "\n")
    done = 0
    with ProcessPoolExecutor(WORKERS) as pool:  # the sites with most pages first, so none is left alone at the end
        for job in as_completed([pool.submit(open_site, us, folder, links) for us in sorted(sites.values(), key=len, reverse=True)]):
            done += job.result()
            print(f"== {done}/{len(left)} opened", flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), "links" in sys.argv[3:])
