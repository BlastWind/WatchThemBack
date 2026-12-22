"""Read more of the pages already saved, for sections a run left empty: python3 -I raters/reading.py <stage> <spec.json>

  choose        the entities to try, by rule -> <out>/items.csv (never overwritten: fixed before any result is seen)
  write, check  prompts for raters/run_claude.py: the best passages of whole pages (evidence.best_passages) and, for the
                writer only, the drafts an earlier checker found partly supported, to reword or drop
  judge         raters/verify.py's rules -> <out>/claims.csv; `draft` says which refused draft a claim rewords (0: none),
                `unseen` whether its quote stood outside what the first run's writer saw
No web requests. Nothing here touches the published evidence.
"""
import json, re, sys
from collections import Counter
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import evidence as E  # noqa: E402
from deeper import WORDS, choose  # noqa: E402
from raters import read, write  # noqa: E402
from search import names_it  # noqa: E402
from verify import CLAIM_COLS, alleges, check_claim, fate, outputs, page_text, quote_found  # noqa: E402


class Trial:
    def __init__(self, spec, ids=None):
        self.spec, self.out, self.base = spec, W / spec["out"], json.loads((W / spec["base"]).read_text())
        self.items = {r["id"]: r for r in read(self.out / "items.csv")} if (self.out / "items.csv").exists() else {}
        self.run = E.Run(self.base, set(self.items if ids is None else ids))
        self.refused = [r for r in read(W / self.base["out"] / "claims.csv") if r["status"] == "unpublished: checker says partly" and self.text(r["url"])]

    def text(self, url):
        return page_text(url, self.run.index, W / self.base["pages"])

    def sources(self, eid):
        """{address: text} of the pages the first run read that name the entity."""
        run, terms = self.run, "|".join(self.run.terms(eid))
        texts = {u: self.text(u) for u in E.picks_for(run, eid, run.leads.get(eid, {}).get("urls", []))}
        return {u: t for u, t in texts.items() if t and names_it({"title": t, "snippet": "", "url": u}, terms)}

    def drafts(self, eid):
        return [r for r in self.refused if r["id"] == eid and r["blank"] in self.items[eid]["empty"].split("|")]

    def unseen(self, eid, text, blanks):
        """How many pieces with a word of these sections the first run's writer was not shown."""
        shown = " ".join(E.passages(text, self.run.terms(eid), E.PAGE_CHARS).split())
        return sum(bool(re.search("|".join(WORDS[b] for b in blanks), p, re.I)) and " ".join(p.split())[:80] not in shown for p in E.pieces(text))

    def evidence(self, eid, drafts=(), must=()):
        i, run = self.items[eid], self.run
        blanks = i["empty"].split("|")
        texts = self.sources(eid) | {r["url"]: self.text(r["url"]) for r in self.drafts(eid)}
        best = E.best_passages(texts, run.terms(eid), "|".join(WORDS[b] for b in blanks), self.spec["chars"], [*must, *(r["quote"] for r in self.drafts(eid))])
        head = lambda u: f"=== PAGE | {u} | {run.index[u]['outlet']} | {run.index[u]['published'] or 'no date found'} | {run.index[u]['title']}"
        told = ["", "### REFUSED DRAFTS"] + [f"Draft {n} ({r['blank']}): {r['text']}\n    its quote: \"{r['quote']}\"\n    from: {r['url']}\n    the checker: {r['checker_why']}"
                                            for n, r in enumerate(drafts, 1)] if drafts else []
        return "\n".join([f"{i['name']} ({eid}): {run.items[eid]['what']}", "NAME IN THE FILINGS (all one funder): " + i["terms"].replace("|", " | "),
                          "EMPTY SECTIONS: " + ", ".join(blanks), *told, "", "### PASSAGES OF THE PAGES WE OPENED"] +
                         [f"{head(u)}\n{re.sub(r'(?m)^=+', '', t)}\n=== END OF PAGE" for u, t in best.items()]) + "\n"


def main(stage, spec_path):
    spec = json.loads(Path(spec_path).read_text())
    holder = type("Holder", (), {"spec": spec, "out": W / spec["out"]})
    drafted = outputs(W / spec["out"] / "write")
    if stage == "choose":
        t = Trial(spec, ())
        assert not t.items, "items.csv exists: the list is fixed"
        pub, dollars = json.loads((W / t.base["out"] / "published.json").read_text()), {r["funder_id"]: float(r["dollars"]) for r in read(W / spec["dollars"])}
        pools = {n: [] for n in (1, 2)}
        for k, v in pub.items():
            empty = [b for b in spec["sections"] if not v.get(b)]
            pages = t.sources(k) if empty else {}
            late = {u: t.unseen(k, x, empty) for u, x in pages.items()}
            if any(late.values()):
                r = t.run.items[k]
                pools[len(empty)].append({"id": k, "name": r["name"], "terms": r["terms"], "dollars": dollars.get(k, 0), "industry": v["industry"] or "none", "empty": "|".join(empty),
                                          "pages": len(pages), "pages_with_unseen": sum(map(bool, late.values()))})
        got = choose(pools[2], spec["both_empty"]) + choose(pools[1], spec["one_empty"])
        write(t.out / "items.csv", ["id", "name", "terms", "dollars", "industry", "empty", "pages", "pages_with_unseen"], got)
        gaps = Counter(sum(not v.get(b) for b in spec["sections"]) for v in pub.values())
        print("funders by sections empty:", dict(gaps), "| of them with unseen words:", {n: len(p) for n, p in pools.items()})
        return
    t = Trial(spec)
    wrong = lambda c: check_claim({"url": "", "quote": ""} | c, t.run.index, W / t.base["pages"], "", set())
    if stage == "write":
        E.prep(holder, "write", {e: f"- {e} ({i['name']}): {E.save_evidence(holder, 'write', e, t.evidence(e, t.drafts(e)))}" for e, i in t.items.items() if e not in drafted})
        print("refused drafts given:", sum(len(t.drafts(e)) for e in t.items), "for", sum(bool(t.drafts(e)) for e in t.items), "entities")
    elif stage == "check":
        blocks = {}
        for e, d in drafted.items():
            good = [(n, c) for n, c in enumerate(d["claims"], 1) if not wrong(c)]
            if good:
                claims = "\n".join(f"[{n}] ({c['blank']}) {c['text']}\n    quote: \"{c['quote']}\"\n    from: {c['url']}" for n, c in good)
                blocks[e] = f"- {e} ({t.items[e]['name']}): {E.save_evidence(holder, 'check', e, '### THE CLAIMS TO JUDGE' + chr(10) + claims + chr(10) * 2 + t.evidence(e, must=[c['quote'] for _, c in good]))}"
        E.prep(holder, "check", blocks)
    elif stage == "judge":
        checks, out = outputs(t.out / "check"), []
        for e, d in drafted.items():
            chk = checks.get(e, {})
            calls = {c["n"]: c for c in chk.get("claims", [])}
            for n, c in enumerate(d["claims"], 1):
                p, k = t.run.index.get(c["url"], {}), calls.get(n)
                c = c | {"headline": p.get("title", ""), "outlet": p.get("outlet", ""), "date": p.get("published", "")}
                status = fate(c, wrong(c), k, chk.get("main") or {}, None) if c["blank"] in t.items[e]["empty"].split("|") else "unpublished: that section was not empty"
                first = E.passages(t.text(c["url"]) or "", t.run.terms(e), E.PAGE_CHARS)
                out.append(c | {"id": e, "n": n, "draft": c.get("draft", 0), "unseen": "yes" if quote_found(c["quote"], first) else "", "status": status,
                                "allegation": "yes" if alleges(c) else "", "checker": (k or {}).get("supported", ""), "checker_why": (k or {}).get("why", "")})
        write(t.out / "claims.csv", ["draft", "unseen"] + CLAIM_COLS, out)
        for way in (False, True):
            print("reworded:" if way else "more text:", dict(Counter(r["status"] for r in out if bool(r["draft"]) == way)))


if __name__ == "__main__":
    main(*sys.argv[1:])
