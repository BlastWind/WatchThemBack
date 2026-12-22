"""Checks of the evidence pipeline that need no network: python3 -I raters/test_evidence.py"""
import json, sys, tempfile, threading, time
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(W / "raters"), str(W / "governments/us-va/normalize")]
import deeper as D  # noqa: E402
import evidence as E  # noqa: E402
import evidence_inputs as V  # noqa: E402
import pages as P  # noqa: E402
import run_claude as R  # noqa: E402
import search as S  # noqa: E402
import verify as Q  # noqa: E402
REQUEST = P.request  # test_never_opened replaces it


def test_quotes():
    page = "The group\u2019s \u201cmain goal\u201d is\u00a0a casino \u2014 in\n  Tysons, its chairman said on Monday."
    assert Q.quote_found("group's \"main goal\" is a casino - in Tysons", page) == ""
    assert Q.quote_found("group's main goal is a casino in Tysons", page) == "quote not found in the page"
    assert Q.quote_found("is a casino ... chairman said on Monday", page) == "quote not found in the page"
    assert Q.quote_found("a casino", page) == "quote too short to check"


def test_claims():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "text").mkdir()
        (Path(d) / "text/a.txt").write_text("The alliance spent two million dollars on lobbying in 2026.")
        index = {"https://a.org/1": {"status": "ok", "file": "a.txt"}, "https://a.org/2": {"status": "refused: 403", "file": ""}}
        record = "To Friends of X: $5,000 in 1 gifts, 2025-01-02 to 2025-01-02 | https://cf.gov/7\n"
        find = lambda url, quote: Q.check_claim({"url": url, "quote": quote}, index, d, record, {"https://a.org/3"})
        good = "spent two million dollars on lobbying"
        assert find("https://a.org/1", good) == ""
        assert find("https://a.org/2", good) == find("https://a.org/3", good) == "preview only"
        assert find("https://made-up.org", good) == "address was never given to the writer"
        assert find("https://cf.gov/7", "To Friends of X: $5,000 in 1 gifts") == ""
        assert find("https://cf.gov/7", "To Friends of X: $9,000 in 1 gifts") == "quote not found in the page"


def test_fate():
    claim, yes = {"text": "It backs the bill.", "url": "u"}, {"n": 1, "supported": "yes"}
    assert Q.fate(claim, "", yes, {}, None) == "published"
    assert Q.fate(claim, "preview only", yes, {}, "publish") == "unpublished: preview only"
    assert Q.fate(claim, "", None, {}, None) == "unpublished: not checked yet"
    assert Q.fate(claim, "", yes | {"supported": "partly"}, {}, None) == "unpublished: checker says partly"
    assert Q.fate(claim, "", yes, {"n": 1, "stands": "no"}, None) == "unpublished: the checker disproved it"
    crime = claim | {"text": "Its founder was indicted for fraud."}  # code holds it though neither rater flagged it
    assert Q.fate(crime, "", yes, {}, None).startswith("held")
    assert Q.fate(crime, "", yes, {}, "publish") == "published"
    assert Q.fate(crime, "quote not found in the page", yes, {}, "publish").startswith("unpublished")
    assert Q.fate(claim, "", yes | {"allegation": True}, {}, None).startswith("held")
    docket = claim | {"url": "https://www.pacermonitor.com/public/case/1/Doe_v_Acme"}
    assert Q.fate(docket, "", yes, {}, None) == "held: rests on a court docket" and Q.fate(docket, "", yes, {}, "publish") == "published"
    assert Q.fate(claim | {"text": "It was sued; the outcome is not in the pages opened."}, "", yes, {}, None) == "unpublished: speaks of our own search"


def test_robots():
    r = P.parse_robots("User-agent: *\nDisallow: /private\nAllow: /private/open\n\nUser-agent: *\nDisallow: */search/\nDisallow: /*.pdf$\nCrawl-delay: 10\n"
                       "User-agent: GPTBot\nUser-agent: ClaudeBot\nDisallow: /\n")
    named = "robots.txt refuses AI agents by name (claudebot)"
    assert P.refuses(r, "https://vpm.org/news") == named and P.refuses(r, "https://www.vpm.org/news", {"vpm.org"}) == ""
    r.pop("claudebot")
    ok = lambda path: P.refuses(r, "https://x.org" + path) == ""
    assert ok("/news") and ok("/") and ok("/private/open/1") and ok("/a.pdf?x=1")
    assert not ok("/private/1") and not ok("/en/search/1") and not ok("/a.pdf")
    assert P.group_for(r, P.UA)["delay"] == 10
    assert P.refuses(P.parse_robots("User-agent: *\nDisallow:"), "https://x.org/a") == ""
    assert P.refuses(P.parse_robots("User-agent: *\nDisallow: /"), "https://x.org/a")
    both = P.parse_robots("User-agent: ClaudeBot\nUser-agent: Claude-User\nDisallow: /")
    assert P.refuses(both, "https://vpm.org/", {"vpm.org"})  # the exemption never covers a site that refuses Claude-User


def test_never_opened():
    P.request = lambda url: (_ for _ in ()).throw(AssertionError("a request was sent"))
    P.socket.getaddrinfo = lambda host, port: [(0, 0, 0, "", ("127.0.0.1" if host == "inside.example" else "93.184.216.34", 0))]
    assert P.fetch("https://www.vpap.org/donors/1", {}, ())[0]["status"].startswith("not opened: vpap.org")
    assert P.fetch("http://inside.example/", {}, ())[0]["status"] == "not opened: not a public web address"
    refusing = {"x.org": P.parse_robots("User-agent: *\nDisallow: /")}
    assert P.fetch("https://x.org/a", refusing, ())[0]["status"].startswith("refused: robots.txt")
    sent = []
    P.request = lambda url: sent.append(url) or (403, {}, b"")
    assert P.fetch("https://y.org/a", {"y.org": {}}, ())[0]["status"] == "refused: 403" and sent == ["https://y.org/a"]
    P.request = lambda url: (302, {"Location": "https://x.org/b"}, b"")  # a redirect is no way round another site's robots.txt
    assert P.fetch("https://y.org/a", refusing | {"y.org": {}}, ())[0]["status"].startswith("refused: robots.txt")


def test_search_log():
    qs = [{"entity": "a", "blank": "stake", "query": q, "terms": "Acme Corp"} for q in ("casino licence Virginia", "two", "three", "casino licence Virginia")]
    done = S.entry(qs[0], {"results": [{"title": "Acme Corp wins", "url": "https://n.org/1", "snippet": "", "source": "brave"},
                                       {"title": "Acme Corp", "url": "/l?u=x", "snippet": ""}, {"title": "Acme", "url": "https://n.org/2", "snippet": "corporate"},
                                       {"title": "A casino licence", "url": "https://n.org/3", "snippet": ""}],
                           "engines_used": ["brave"]}, "2026-12-21")
    failed = S.entry(qs[1], {"error": "timed out"}, "2026-12-21")
    assert [r["url"] for r in done["results"]] == ["https://n.org/1", "https://n.org/3"] and len(done["dropped"]) == 2 and not done["error"]
    assert [q["query"] for q in S.todo(qs, [done, failed])] == ["two", "three"]  # a failure is tried again, an answer is not
    assert [r["named"] for r in done["results"]] == [True, False]
    assert S.names_it({"title": "", "url": "https://sportsbettingalliance.org/va/", "snippet": ""}, "Sports Betting Alliance")


def test_best_passages():
    page = "Opening line.\n" + "\n".join(f"Filler number {n} about nothing much at all, long enough to matter here." for n in range(200)) + "\nAcme opposes the bill on permits.\n" + "Later filler text. " * 300
    assert "opposes the bill" not in E.passages(page, ["Filler", "Acme"], 6000)
    got = E.best_passages({"u": page, "v": "Nothing here.\n" + "x y. " * 400}, ["Acme"], r"\bbill\b", 2500)
    assert "Acme opposes the bill" in got["u"] and got["u"].startswith("Opening line.") and "[...]" in got["u"] and sum(map(len, got.values())) < 2700
    assert "Acmeville" not in E.best_passages({"u": "a. " * 400 + "\nAcmeville bill."}, ["Acme"], "bill", 800)["u"]  # a name is a whole word
    assert "y" * 50 in E.best_passages({"u": "a. " * 900 + "\n" + "y" * 80}, ["Acme"], "bill", 1500, ["y" * 80])["u"]


def test_no_contacts():
    said = '{"preview": "Call 1-804-698-1063 or a.b@house.virginia.gov, 9900 Clinton Road", "url": "https://x.org/804-698-10634/2025-11-04", "t": "2025 Virginia Supreme Court"}'
    assert S.no_contacts(said) == '{"preview": "Call [contact removed] or [contact removed], [contact removed]", "url": "https://x.org/804-698-10634/2025-11-04", "t": "2025 Virginia Supreme Court"}'


def test_queries():
    ask = [{"blank": "stake", "query": "Acme casino; rm -rf <b>"}, {"blank": "gossip", "query": "Acme secrets Virginia"},
           {"blank": "dispute", "query": "Acme lawsuit Virginia"}, {"blank": "dispute", "query": "acme lawsuit virginia"}, {"blank": "who", "query": "Acme owner parent"}]
    got = E.clean_queries("f1", ask, ["stake", "dispute", "who"], "Virginia", ["Acme"], 2)
    assert [q["query"] for q in got] == ["Acme casino rm -rf b Virginia", "Acme lawsuit Virginia"]
    assert E.clean_queries("f1", None, ["who"], "Virginia", [], 3) == []
    assert V.short_name("R. Lee Ware") == "Lee Ware" and V.short_name('J.D. "Danny" Diggs') == "Danny Diggs"
    titles = {"HB161": "Virginia Lottery; internet gaming authorized", "SB118": "Virginia Lottery; casinos, internet gaming authorized", "HB9": "Oysters; harvest"}
    assert V.bills_in("It backs internet gaming (HB 161, SB118). In 2024 it fought HB 9 on taxes.", titles) == {"HB161", "SB118"}
    assert V.join_companions({"HB161": {1}, "SB118": {1, 2}, "HB9": {1}}, titles) == [("HB161", "SB118"), ("HB9",)]


def test_own_committee():
    gifts = [("Acme PAC", "Political Action Committee", "2025-01-01", 900.0, "1"), ("Friends of X", "Candidate Campaign Committee", "2025-02-01", 100.0, "2")]
    lines = V.recipient_lines(gifts, {"acme"})
    assert lines[0].startswith("Gave $100 in 1 gifts to 1 committees") and "$900 was paid into its own committee" in lines[1]


def test_pages_picked():
    index = {"https://a.org/1": {"status": "refused: 403"}, "https://b.org/1": {"status": "ok"}}
    urls = ["https://a.org/1", "https://www.vpap.org/x", "https://b.org/1", "https://c.org/1", "https://d.org/1"]
    assert E.pick(urls, index, ("vpap.org",), 2, set()) == ["https://b.org/1", "https://c.org/1"]
    text = "\n".join(["Opening."] + ["Filler line." * 10] * 30 + ["Acme said no."] + ["Filler line." * 10] * 30)
    cut = E.passages(text, ["acme"], 1000)
    assert cut.startswith("Opening.") and "Acme said no." in cut and "[...]" in cut and len(cut) < 1100


def test_batches_resume():
    with tempfile.TemporaryDirectory() as d:
        E.W, d = Path(d), Path(d)
        (d / "m").mkdir()
        (d / "m/ask_prompt.md").write_text("head\n---\n{n} to {out_file}\n{items}\n")
        run = type("Run", (), {"spec": {"name": "t", "out": "o", "method": "m", "place": "Virginia", "batch": {"ask": 2}}, "out": d / "o"})
        blocks = {k: f"about {k}" for k in "abc"}
        E.prep(run, "ask", blocks)
        first, second = [d / f"o/ask/rater_1/batch_0{n}.json" for n in (1, 2)]
        first.parent.mkdir()
        first.write_text(json.dumps({"entities": [{"id": "a"}, {"id": "b"}]}))
        second.write_text("Here is the JSON you asked for")
        E.prep(run, "ask", blocks)  # only c is asked again; its unreadable answer is set aside, not deleted
        prompts = sorted(p.name for p in (d / "o/ask/work").glob("prompt*"))
        assert prompts == ["prompt_r1_b01.md", "prompt_r1_b02.md"] and "about c" in (d / "o/ask/work/prompt_r1_b02.md").read_text()
        assert second.with_suffix(".unreadable").exists() and set(Q.outputs(d / "o/ask")) == {"a", "b"}


def test_quote_under_wrong_page():
    with tempfile.TemporaryDirectory() as d:
        E.W = Path(d)
        (Path(d) / "text").mkdir()
        (Path(d) / "text/a.txt").write_text("Dominion opposed the legislation, as it always does.")
        run = type("Run", (), {"spec": {"pages": "."}, "index": {"https://a.org/1": {"status": "ok", "file": "a.txt"}}})
        say = lambda quote: E.elsewhere(run, {"quote": quote}, ["https://b.org/2", "https://a.org/1"])
        assert "https://a.org/1" in say("Dominion opposed the legislation") and say("Dominion backed the legislation") == ""


def test_runner():
    assert R.out_of(Path("x/work/prompt_r1_b01.md"), "json") == Path("x/rater_1/batch_01.json")
    assert R.flags(None, Path("x")) == ["--allowedTools", R.TOOLS, "--disallowedTools", "Bash"]  # older specs run as before
    assert not {"WebSearch", "WebFetch", "Bash"} & set(",".join(R.flags("Read,Write", Path("/x/rater_1/b.json"))).split(","))


def test_one_request_a_second_per_site():
    begun, was = [], P.OPENER

    class Fake:
        def open(self, req, timeout):
            begun.append((P.site(req.full_url), time.monotonic()))
            raise P.urllib.error.HTTPError(req.full_url, 404, "", {}, None)
    P.OPENER, P.request = Fake(), REQUEST
    try:
        jobs = [threading.Thread(target=P.get, args=(u,)) for u in ("https://www.a.test/1", "https://news.a.test/2", "https://b.test/1", "https://c.test/1")]
        [j.start() for j in jobs]
        [j.join() for j in jobs]
    finally:
        P.OPENER = was
    first, second = sorted(t for s, t in begun if s == "a.test")
    assert second - first >= 1, "two requests to one site within a second"
    assert max(t for s, t in begun if s != "a.test") - min(t for _, t in begun) < 0.9, "different sites must not wait for each other"


def test_deeper():
    text = "Acme was [sued by the state](/news/acme-lawsuit#top) in May.\nSee [our menu](https://a.org/menu) or [mail](mailto:x@a.org)."
    found = D.links_in(text, "https://a.org/story")
    assert [u for u, _, _ in found] == ["https://a.org/news/acme-lawsuit", "https://a.org/menu"]
    assert D.score(*found[0], ["dispute"], ["acme"]) > 3 and D.score(*found[1], ["dispute"], ["acme"]) == 0
    assert D.score("https://a.org/", "lawsuit", "lawsuit", ["dispute"], []) == 0  # a site's front page is never the document
    rows = [{"id": str(n), "dollars": 10 - n, "industry": i} for n, i in enumerate(["x", "x", "x", "y"])]
    assert [r["id"] for r in D.choose(rows, 2)] == ["0", "3"]


if __name__ == "__main__":
    tests = [(k, v) for k, v in list(globals().items()) if k.startswith("test_")]
    for name, test in tests:
        test()
    print(len(tests), "tests pass")
