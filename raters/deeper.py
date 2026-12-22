"""One layer deeper for the sections an evidence run left empty: python3 -I raters/deeper.py <stage> <spec.json>

  choose   the entities to try, by rule -> <out>/items.csv (never overwritten: the list is fixed before any result is seen)
  sources  the pages already read about them -> work/sources.csv; pages.py opens them once more with "links"
  urls     (a) results of the searches already logged that nobody opened, (b) links inside those pages -> work/urls.csv.
           Run it, pages.py, then both again: a page that refused us gives its place to the next in line
  write, check   prompts for raters/run_claude.py: only the new pages and the empty sections
  judge    raters/verify.py's rules -> <out>/claims.csv, with the way (a or b) each page was found
Nothing here touches the published evidence. Links are followed one layer and no further.
"""
import json, re, sys
from collections import Counter
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

W = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import evidence as E  # noqa: E402
from pages import read_index  # noqa: E402
from raters import read, write  # noqa: E402
from search import names_it  # noqa: E402
from verify import CLAIM_COLS, alleges, check_claim, fate, outputs  # noqa: E402

COPIES = ("web.archive.org", "archive.org", "archive.ph", "archive.today", "archive.is", "googleusercontent.com")  # a copy is no way round a site that refuses us
LINK = re.compile(r"\[([^\]\n]{2,300})\]\(([^)\s]+)\)")
# words that say a link may fill a section, for any government
WORDS = {"dispute": r"lawsuit|sued?\b|suing|court|ruling|judge|settle|investigat|complaint|violat|penalt|fine[ds]\b|oppos|protest|controvers|appeal|contract terminated|probe",
         "stake": r"\bbill\b|legislat|general assembly|lobb|permit|rezon|zoning|licen[cs]e|tax (credit|break|exemption)|incentive|subsid|contract|\brate\b|regulat|grant\b|approv|propos",
         "other_side": r"oppos|critic|against|coalition|residents|advocates", "own_case": r"statement|testif|letter|position|priorit|policy",
         "money": r"donor|funded|spent|lobbying|contribut|annual report", "who": r"founded|owner|ceo|subsidiary|acquir|board of directors"}
DOCUMENT = re.compile(r"\.pdf\b|filing|order\b|docket|opinion|report|testimony|press release|news", re.I)


def links_in(text, base):
    """[(address, words of the link, the paragraph it stands in)] of an article saved with its links."""
    out = []
    for para in text.splitlines():
        for words, href in LINK.findall(para):
            url = urldefrag(urljoin(base, href))[0]
            if urlsplit(url).scheme in ("http", "https"):
                out.append((url, words, LINK.sub(r"\1", para)))
    return out


def score(url, words, para, blanks, terms):
    """How likely a link is to fill an empty section. 0: no word of an empty section near it, so never opened."""
    own = " ".join((words, re.sub(r"[-_/]+", " ", urlsplit(url).path)))
    hits = sum(3 * bool(re.search(WORDS[b], own, re.I)) + bool(re.search(WORDS[b], para, re.I)) for b in blanks)
    if not hits or urlsplit(url).path in ("", "/"):
        return 0
    names = lambda t: names_it({"title": t, "snippet": "", "url": "https://x.invalid/"}, "|".join(terms))
    return hits + 3 * names(own) + names(para) + bool(DOCUMENT.search(own + " " + url))


def choose(rows, most):
    """One entity per band of money, largest band first: in each band the largest whose industry is not taken yet."""
    rows, taken, out = sorted(rows, key=lambda r: (-r["dollars"], r["id"])), set(), []
    for n in range(most):
        band = rows[n * len(rows) // most:(n + 1) * len(rows) // most]
        best = next((r for r in band if r["industry"] not in taken), band[0])
        taken.add(best["industry"])
        out.append(best)
    return out


class Trial:
    def __init__(self, spec):
        self.spec, self.out, self.base = spec, W / spec["out"], json.loads((W / spec["base"]).read_text())
        self.items = {r["id"]: r for r in read(self.out / "items.csv")} if (self.out / "items.csv").exists() else {}
        self.run = E.Run(self.base, set(self.items)) if self.items else None
        self.index = read_index(W / spec["pages"])

    def names(self, eid, url, folder):
        row = read_index(folder)[url]
        text = (folder / "text" / row["file"]).read_text(encoding="utf-8")
        return names_it({"title": text, "snippet": "", "url": url}, "|".join(self.run.terms(eid)))

    def sources(self, eid):
        """The pages the first run read about this entity."""
        run, folder = self.run, W / self.base["pages"]
        return [u for u in E.picks_for(run, eid, run.leads.get(eid, {}).get("urls", [])) if run.index.get(u, {}).get("status") == "ok" and self.names(eid, u, folder)]

    def wanted(self, eid):
        """[(way, address)]: up to `results` unopened results and `links` links, passing over what refused us."""
        run, s, skip = self.run, self.spec, E.SKIP + tuple(self.base["skip"]) + COPIES
        blanks = self.items[eid]["empty"].split("|")
        fresh = lambda u: u not in run.index
        logged = sorted(run.by_entity[eid], key=lambda x: x["blank"] not in blanks)
        a = E.pick(list(dict.fromkeys(r["url"] for named in (True, False) for x in logged for r in x["results"] if r["named"] == named and fresh(r["url"]))), self.index, skip, s["results"], set())
        found, folder = {}, W / s["pages_links"]
        for u, row in read_index(folder).items():
            if row["status"] == "ok" and u in self.sources(eid):
                for url, words, para in links_in((folder / "text" / row["file"]).read_text(encoding="utf-8"), row["final_url"]):
                    if fresh(url) and url not in a:
                        found[url] = max(found.get(url, 0), score(url, words, para, blanks, run.terms(eid)))
        ranked = sorted((u for u in found if found[u]), key=lambda u: (-found[u], u))
        return [("a", u) for u in a] + [("b", u) for u in E.pick(ranked, self.index, skip, s["links"], set())]


def evidence(t, eid):
    shown = type("Shown", (), {"index": t.index, "spec": t.spec})
    i = t.items[eid]
    return "\n".join([f"{i['name']} ({eid}): {t.run.items[eid]['what']}", "NAME IN THE FILINGS (all one funder): " + i["terms"].replace("|", " | "),
                      "EMPTY SECTIONS: " + i["empty"].replace("|", ", "), "", "### PAGES WE OPENED"] +
                     [E.show_page(shown, u, t.run.terms(eid), E.PAGE_CHARS) for u in t.pages[eid]]) + "\n"


def main(stage, spec_path):
    spec = json.loads(Path(spec_path).read_text())
    t = Trial(spec)
    if stage == "choose":
        assert not t.items, "items.csv exists: the list is fixed"
        pub = json.loads((W / t.base["out"] / "published.json").read_text())
        names, dollars = {r["id"]: r for r in read(W / t.base["out"] / "items.csv")}, {r["funder_id"]: float(r["dollars"]) for r in read(W / spec["dollars"])}
        rows = [{"id": k, "name": names[k]["name"], "terms": names[k]["terms"], "dollars": dollars.get(k, 0), "industry": v["industry"] or "none",
                 "empty": "|".join(b for b in t.base["blanks"] if not v.get(b))} for k, v in pub.items() if not any(v.get(b) for b in spec["must_be_empty"])]
        got = choose(rows, spec["entities"])
        write(t.out / "items.csv", ["id", "name", "terms", "dollars", "industry", "empty"], got)
        print(len(rows), "have both sections empty;", [(r["name"], r["dollars"], r["industry"]) for r in got])
    elif stage == "sources":
        write(t.out / "work/sources.csv", ["entity", "url"], [{"entity": e, "url": u} for e in t.items for u in t.sources(e)])
    elif stage == "urls":
        rows = [{"entity": e, "way": w, "url": u} for e in t.items for w, u in t.wanted(e)]
        write(t.out / "work/urls.csv", ["entity", "way", "url"], rows)
        print(len(rows), "pages,", sum(r["url"] not in t.index for r in rows), "not tried yet")
    else:
        rows = read(t.out / "work/urls.csv")
        t.pages = {e: [r["url"] for r in rows if r["entity"] == e and t.index.get(r["url"], {}).get("status") == "ok" and t.names(e, r["url"], W / spec["pages"])] for e in t.items}
        ways = {(r["entity"], r["url"]): r["way"] for r in rows}
        holder = type("Holder", (), {"spec": spec, "out": t.out})
        drafts = outputs(t.out / "write")
        wrong = lambda c: check_claim({"url": "", "quote": ""} | c, t.index, W / spec["pages"], "", set())
        if stage == "write":
            E.prep(holder, "write", {e: f"- {e} ({i['name']}): {E.save_evidence(holder, 'write', e, evidence(t, e))}" for e, i in t.items.items() if t.pages[e]})
        elif stage == "check":
            blocks = {}
            for e, d in drafts.items():
                claims = [f"[{n}] ({c['blank']}) {c['text']}\n    quote: \"{c['quote']}\"\n    from: {c['url']}" for n, c in enumerate(d["claims"], 1) if not wrong(c)]
                if claims:
                    blocks[e] = f"- {e} ({t.items[e]['name']}): {E.save_evidence(holder, 'check', e, '### THE CLAIMS TO JUDGE' + chr(10) + chr(10).join(claims) + chr(10) * 2 + evidence(t, e))}"
            E.prep(holder, "check", blocks)
        elif stage == "judge":
            checks, out = outputs(t.out / "check"), []
            for e, d in drafts.items():
                calls = {c["n"]: c for c in checks.get(e, {}).get("claims", [])}
                for n, c in enumerate(d["claims"], 1):
                    p, k = t.index.get(c["url"], {}), calls.get(n)
                    c = c | {"headline": p.get("title", ""), "outlet": p.get("outlet", ""), "date": p.get("published", "")}
                    status = fate(c, wrong(c), k, {}, None) if c["blank"] in t.items[e]["empty"].split("|") else "unpublished: that section was not empty"
                    out.append(c | {"id": e, "n": n, "way": ways.get((e, c["url"]), ""), "status": status, "allegation": "yes" if alleges(c) else "",
                                    "checker": (k or {}).get("supported", ""), "checker_why": (k or {}).get("why", "")})
            write(t.out / "claims.csv", ["way"] + CLAIM_COLS, out)
            print(Counter((r["way"], r["status"]) for r in out))
        for e in t.items if stage == "write" else ():
            print(t.items[e]["name"], {w: f"{sum(r['entity'] == e and r['way'] == w for r in rows)} asked, {sum(ways.get((e, u)) == w for u in t.pages[e])} used" for w in "ab"})


if __name__ == "__main__":
    main(*sys.argv[1:])
