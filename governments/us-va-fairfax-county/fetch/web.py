"""One polite request, for every script in this folder: at most 5 a second to a site (the user, 2026-12-25), or what its robots.txt asks if slower.

One connection, one after another, so run scripts that share a site one at a time. A 429, a 503, a timeout or a reply three times slower than usual
halves the rate, and Retry-After is honoured. A 403 or a page that is a block is final: the run stops."""
import time, urllib.error, urllib.request

FASTEST = 0.2
DELAY = {"law.lis.virginia.gov": 10}  # Crawl-delay in its robots.txt
state = {"gap": FASTEST, "last": 0.0, "usual": 0.0, "asked": 0, "slowed": 0, "began": 0.0}


def slower(why, url):
    state["gap"], state["slowed"] = state["gap"] * 2, state["slowed"] + 1
    print(f"slowing to one request in {state['gap']}s: {why} {url}", flush=True)


def get(url):
    """The bytes at an address, or b'' when the site has no such file (404)."""
    for tries in range(5):
        time.sleep(max(0, state["last"] + max(state["gap"], DELAY.get(url.split("/")[2], 0)) - time.monotonic()))
        state["last"] = began = time.monotonic()
        state["began"], state["asked"] = state["began"] or began, state["asked"] + 1
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=300) as r:
                first = time.monotonic() - began  # to the first byte: a large file is not a slow site
                data, size = r.read(), r.headers.get("Content-Length")
            if size and len(data) != int(size):
                raise OSError("cut off")
            if state["usual"] and first > 3 * state["usual"] and first > 2:
                slower(f"reply took {first:.1f}s", url)
            state["usual"] = 0.9 * state["usual"] + 0.1 * first if state["usual"] else first
            return data
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return b""
            if e.code not in (429, 500, 502, 503, 504):
                raise SystemExit(f"stopped, refused: {e.code} {url}")
            slower(e.code, url)
            wait = e.headers.get("Retry-After") or ""
            time.sleep(int(wait) if wait.isdigit() else 30 * 2 ** tries)
        except OSError as e:
            slower(e, url)
            time.sleep(30 * 2 ** tries)
    raise SystemExit(f"stopped, no answer after 5 tries: {url}")


def speed():
    took = time.monotonic() - state["began"] if state["asked"] else 0
    return f"{state['asked']} requests in {took:.0f}s" + (f", {state['asked'] / took:.1f} a second" if took > 1 else "") + f", slowed {state['slowed']} times"
