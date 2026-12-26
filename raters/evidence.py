"""The evidence pipeline for any entity in any government: code searches and opens pages, a rater reads what was saved,
code checks every quote (plan.md, "Money network and evidence search, 2026-12-21"; data/evidence/METHOD.md).

python3 -I raters/evidence.py <stage> <spec.json> [ids]     ids: "a,b,c", to work on those entities only
  ask       prompts: turn each entity's notes into search names and starting searches (specs with "ask" only)
  queries   those searches (or the spec's ready-made ones), the shared fights' and the writers' follow-ups -> <out>/work/queries.csv
  urls      the best pages to open for each entity and fight -> <out>/work/urls.csv. Run it, pages.py, then both again:
            the second time replaces the pages that refused us
  write     prompts: the writer drafts claims with quotes and may ask for follow-up searches
  finish    prompts: entities with follow-ups or with quotes code could not find get the new evidence and a second go
  check     prompts: the blind checker (never shown the writer's kind and industry, nor the first pass's notes)
  report    what the run cost and which searches paid

Prompt stages write <out>/<stage>/spec.json and <out>/<stage>/work/prompt_r1_bNN.md for raters/run_claude.py. An entity
whose output exists is never put in a new batch, so any stage can be re-run for whatever is missing.
"""
import csv, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

W = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pages import NEVER, on, read_index  # noqa: E402
from raters import read, write  # noqa: E402
from search import names_it, read_log  # noqa: E402
from verify import REGISTRY, check_claim, final_text, load_output, outputs, page_text, quote_found  # noqa: E402

CONTACT = re.compile(r"@[\w-]+\.[a-z]|\b\d{3}[-.]\d{3}[-.]\d{4}\b")  # an address that holds an email or a phone number cannot be linked
PAGE_CHARS, FIGHT_PAGE_CHARS, FIGHTS_EACH, PREVIEWS = 6000, 2500, 2, 12
# never worth a page: social sites, bill trackers and other people's copies of the same filings
SKIP = ("facebook.com", "linkedin.com", "x.com", "twitter.com", "instagram.com", "youtube.com", "tiktok.com", "reddit.com",
        "legiscan.com", "billtrack50.com", "fastdemocracy.com", "trackbill.com", "openstates.org", "pluralpolicy.com", "capitollens.org", "polityus.org",
        "transparencyusa.org", "followthemoney.org", "legiplex.com", "civicstream.tv", *NEVER)
DIRECTORIES = ("ballotpedia.org", "wikipedia.org", "votesmart.org", "ballotready.org", "congress.gov")  # and, in a spec's "skip", the government's own
QUERY_COLS = ["entity", "blank", "query", "terms"]


class Run:
    """A spec with its files read in."""
    def __init__(self, spec, ids):
        self.spec, self.out = spec, W / spec["out"]
        self.items = {r["id"]: r for r in read(self.out / "items.csv") if not ids or r["id"] in ids}
        assert not ids or len(self.items) == len(ids), "an id is not in items.csv"
        self.leads = json.loads((self.out / "leads.json").read_text())
        self.asked = outputs(self.out / "ask")
        self.fights = json.loads((W / spec["fights"]).read_text()) if spec.get("fights") else {}
        self.log = read_log(W / spec["searches"])
        self.index = read_index(W / spec["pages"])
        self.by_entity = defaultdict(list)
        for x in self.log:
            self.by_entity[x["entity"]].append(x)

    def terms(self, eid):
        """Words that show a text is about this entity: the search names the first stage found, and the filed names."""
        named = [n for n in self.asked.get(eid, {}).get("names", []) if isinstance(n, str) and len(n) > 2]
        return named + [t for t in self.items[eid]["terms"].split("|") if len(t) > 2]

    def fights_of(self, eid):
        """The entity's shared fights, bills first, then the ones fewest others share (the most telling)."""
        mine = [k for k, f in self.fights.items() if eid in f["funders"]]
        return sorted(mine, key=lambda k: (not self.fights[k]["record"], len(self.fights[k]["funders"])))[:FIGHTS_EACH]


# ---- searches ------------------------------------------------------------------------------------------------

def clean_queries(eid, wanted, blanks, place, terms, most):
    """A rater's searches made safe to run: known blanks, plain words, the place named, no repeats, at most `most`."""
    out = {}
    for q in wanted if isinstance(wanted, list) else []:
        text = " ".join(re.sub(r"[^\w\s$'&.\"-]", " ", str(q.get("query", ""))).split())[:140]
        if q.get("blank") in blanks and len(text) > 8:
            text = text if place.lower() in text.lower() else f"{text} {place}"
            out.setdefault(text.lower(), {"entity": eid, "blank": q["blank"], "query": text, "terms": "|".join(terms)})
    return list(out.values())[:most]


def follow_ups(run, eid, draft):
    return clean_queries(eid, draft.get("followups"), run.spec["blanks"], run.spec["place"], run.terms(eid), run.spec["followups"])


def all_queries(run):
    drafts = outputs(run.out / "write")
    ready = [r for r in read(W / run.spec["queries"]) if r["entity"] in run.items] if run.spec.get("queries") else []
    ask = [q for eid in run.items for q in clean_queries(eid, run.asked.get(eid, {}).get("queries"), run.spec["blanks"], run.spec["place"], run.terms(eid), run.spec.get("starts", 0))]
    used = {k for eid in run.items for k in run.fights_of(eid)}
    fights = [q for k in sorted(used) for q in clean_queries(k, run.asked.get(k, {}).get("queries"), ["own_case", "other_side"], run.spec["place"], [], 2)]
    return ready + ask + fights + [q for eid in run.items if eid in drafts for q in follow_ups(run, eid, drafts[eid])]


# ---- pages ---------------------------------------------------------------------------------------------------

def pick(urls, index, skip, most, taken):
    """The first `most` addresses that are open or untried: one that failed is passed over, so its next in line is
    opened instead. At most two from one site. `taken` is the set already chosen for this entity; it is added to."""
    out, sites = [], Counter(urlsplit(u).netloc for u in taken)
    for u in urls:
        host = urlsplit(u).netloc
        if len(out) == most:
            break
        if u in taken or CONTACT.search(u) or on(host, skip) or sites[host] >= 2 or (u in index and index[u]["status"] != "ok"):
            continue
        out.append(u)
        taken.add(u)
        sites[host] += 1
    return out


def picks_for(run, eid, leads=()):
    """The entity's pages: a few of the addresses already known, then the best results of each of its searches."""
    s, taken = run.spec, set()
    skip = SKIP + tuple(s["skip"]) + (DIRECTORIES if s["kind"] == "members" else ())
    out = pick(leads, run.index, skip, s["lead_pages"], taken)
    for x in run.by_entity[eid]:
        ranked = sorted(x["results"], key=lambda r: not r["named"])
        out += pick([r["url"] for r in ranked], run.index, skip, s["pages_per_search"], taken)
    return out


def all_urls(run):
    used = {k for eid in run.items for k in run.fights_of(eid)}
    return [{"entity": e, "url": u} for eid in run.items for e, u in ((eid, u) for u in picks_for(run, eid, run.leads.get(eid, {}).get("urls", [])))] + \
           [{"entity": k, "url": u} for k in sorted(used) for u in picks_for(run, k)]


# ---- what a rater reads --------------------------------------------------------------------------------------

def passages(text, terms, cap):
    """The page's opening and the paragraphs near one of the terms, in order, up to `cap` characters. A cut shows as [...]."""
    paras = [p.strip() for p in text.splitlines() if p.strip()]
    if len(text) <= cap:
        return "\n".join(paras)
    rx = re.compile("|".join(re.escape(t) for t in terms), re.I) if terms else re.compile("$^")
    near = {j for i, p in enumerate(paras) if rx.search(p) for j in (i, i + 1, i - 1)}
    out, size, last = [], 0, -1
    for i in sorted(set(range(3)) | near) if near else range(len(paras)):
        if not 0 <= i < len(paras):
            continue
        if size + len(paras[i]) > cap and out:
            out.append("[...]")
            break
        out += (["[...]"] if i != last + 1 else []) + [paras[i][:cap]]
        size, last = size + len(paras[i]), i
    return "\n".join(out)


def pieces(text, size=700):
    """The text in pieces of about `size` characters: short lines (a PDF's) joined, long paragraphs cut after a sentence."""
    out = [""]
    for part in (s for p in text.splitlines() if p.strip() for s in (re.split(r"(?<=[.!?]) ", p.strip()) if len(p) > size else [p.strip()])):
        if out[-1] and len(out[-1]) + len(part) > size:
            out.append("")
        out[-1] += ("\n" if out[-1] else "") + part
    return out if out[0] else []


def best_passages(texts, terms, words, cap, must=()):
    """{address: passages} of whole pages under one cap: each page's opening, then across all pages the pieces that show the
    entity's name with one of `words` (a pattern), before those with only one of the two. Pieces holding a `must` text come first.
    passages() reads from the top and stops at its cap, so what stands late in a long page is never seen."""
    name = re.compile(r"(?<!\w)(" + "|".join(map(re.escape, terms)) + r")(?!\w)", re.I) if terms else re.compile("$^")
    word, flat, ranked, cut = re.compile(words, re.I), lambda t: " ".join(t.split()), [], {}
    for u, text in texts.items():
        cut[u] = pieces(text)
        named = [bool(name.search(p)) for p in cut[u]]
        for i, p in enumerate(cut[u]):
            near = any(named[max(0, i - 1):i + 2])
            hit = len({m.group(0).lower() for m in word.finditer(p)})
            # a quote may run over the end of a piece, so it is looked for in this piece and the next
            held = any(flat(m)[:60] in flat(" ".join(cut[u][i:i + 2])) for m in must)
            rank = 100 * held + 50 * (i == 0) + 10 * (named[i] and hit > 0) + 6 * (near and hit > 0) + 3 * named[i] + min(hit, 3) * near
            if rank:
                ranked.append((-rank, u, i))
    kept, size = {u: set() for u in texts}, 0
    for _, u, i in sorted(ranked, key=lambda r: r[0]):
        if size + len(cut[u][i]) <= cap:
            kept[u].add(i)
            size += len(cut[u][i])
    return {u: "\n".join(("[...]\n" if i and i - 1 not in on else "") + cut[u][i] for i in sorted(on)) for u, on in kept.items() if on}


def show_page(run, url, terms, cap):
    r = run.index[url]
    text = (W / run.spec["pages"] / "text" / r["file"]).read_text(encoding="utf-8")
    head = f"=== PAGE | {url} | {r['outlet']} | {r['published'] or 'no date found'} | {r['title']}"
    return head + "\n" + re.sub(r"(?m)^=+", "", passages(text, terms, cap)) + "\n=== END OF PAGE"


def evidence(run, eid, with_notes, only_new_since=None, cited=None):
    """Everything a rater may use about one entity, as one text file. cited: {address: [quotes]} that must be in it."""
    i, terms = run.items[eid], run.terms(eid)
    ok = lambda urls: [u for u in urls if run.index.get(u, {}).get("status") == "ok"]
    names = lambda u: names_it({"title": page_text(u, run.index, W / run.spec["pages"]), "snippet": "", "url": u}, "|".join(terms))
    cited = cited or {}
    mine = [u for u in ok(picks_for(run, eid, run.leads.get(eid, {}).get("urls", []))) if names(u)]
    mine = ok(cited) + [u for u in mine if u not in cited]
    look_for = lambda u: terms + [q[:40] for q in cited.get(u, [])]
    parts = [f"{i['name']} ({eid}): {i['what']}", "", "### THE STATE'S RECORD (facts from official files; each line ends with its address)",
             (run.out / f"dossiers/{eid}.txt").read_text(encoding="utf-8").strip()]
    fights = [] if only_new_since else run.fights_of(eid)
    if with_notes and run.leads.get(eid, {}).get("notes"):
        parts += ["", "### EARLIER NOTES, UNCHECKED: leads to confirm or drop, never a source", run.leads[eid]["notes"]]
    parts += ["", "### PAGES WE OPENED ABOUT IT"] + [show_page(run, u, look_for(u), PAGE_CHARS) for u in mine if not only_new_since or u not in only_new_since]
    for k in fights:
        f = run.fights[k]
        words = [w for w in re.findall(r"[HS]B\d+|[a-z]{6,}", f["label"])]
        parts += ["", f"### A FIGHT IT MAY BE PART OF: {f['label']}", *f["record"]] + \
            [show_page(run, u, words, FIGHT_PAGE_CHARS) for u in ok(picks_for(run, k)) if u not in mine]
    seen = {r["url"]: r for x in run.by_entity[eid] for r in x["results"] if r["url"] not in mine}
    parts += ["", "### SEARCH PREVIEWS ONLY: pages we did not or could not open. Leads; nothing resting on them is published"] + \
        [f"- {r['title']} | {r['url']} | {r['snippet'][:260]}" for r in list(seen.values())[:PREVIEWS]]
    return "\n".join(parts) + "\n"


def urls_shown(text):
    return set(re.findall(r"(?m)^=== PAGE \| (\S+) \|", text))


# ---- prompts -------------------------------------------------------------------------------------------------

def prep(run, stage, blocks):
    """Batch `blocks` ({id: text for the prompt}) of entities that have no output yet into new prompt files."""
    s, folder = run.spec, run.out / stage
    work = folder / "work"
    work.mkdir(parents=True, exist_ok=True)
    for p in folder.glob("rater_1/batch_*.json"):
        if load_output(p) is None:
            p.rename(p.with_suffix(".unreadable"))
            print("unreadable output set aside, its entities will be asked again:", p.name)
    for p in work.glob("prompt_r1_b*.md"):  # prompts never answered are made again from today's evidence
        if not (folder / f"rater_1/batch_{p.stem.split('_b')[1]}.json").exists():
            p.unlink()
    left = [eid for eid in blocks if eid not in outputs(folder)]
    size, first = s["batch"][stage], max([int(p.stem.split("_b")[1]) for p in work.glob("prompt_r1_b*.md")], default=0) + 1
    template = (W / s["method"] / f"{stage}_prompt.md").read_text(encoding="utf-8").split("\n---\n", 1)[1]
    industries = "\n".join(f"- `{i['id']}`: {i['description']} Not: {i['not_included']}" for i in json.loads(REGISTRY.read_text())["industries"] if i["status"] != "merged")
    for n, at in enumerate(range(0, len(left), size), first):
        batch = left[at:at + size]
        text = template
        for k, v in {"{out_file}": str(folder / f"rater_1/batch_{n:02d}.json"), "{place}": s["place"], "{n}": str(len(batch)),
                     "{industries}": industries, "{items}": "\n\n".join(blocks[e] for e in batch)}.items():
            text = text.replace(k, v)
        (work / f"prompt_r1_b{n:02d}.md").write_text(text, encoding="utf-8")
    (folder / "spec.json").write_text(json.dumps({"name": f"{s['name']}-{stage}", "out": f"{s['out']}/{stage}", "tools": "Read,Write", "ext": "json"}, indent=1))
    print(f"{s['name']} {stage}: {len(left)} entities in {-(-len(left) // size)} new batches; {len(blocks) - len(left)} already answered")


def save_evidence(run, stage, eid, text):
    p = run.out / stage / f"evidence/{eid}.txt"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def ask(run):
    used = sorted({k for eid in run.items for k in run.fights_of(eid)})
    return {eid: f"## {eid}\nName in the filings: {i['name']}\n{run.leads.get(eid, {}).get('notes', '')[:2500]}" for eid, i in run.items.items()} | \
        {k: "\n".join([f"## {k}\nA SHARED FIGHT: {run.fights[k]['label']}", *run.fights[k]["record"]]) for k in used}


def write_stage(run):
    return {eid: f"- {eid} ({i['name']}): {save_evidence(run, 'write', eid, evidence(run, eid, True))}" for eid, i in run.items.items()
            if eid not in outputs(run.out / "write")}


def problems(run, eid, e):
    """{claim number: what code found wrong with its address or quote}"""
    dossier = (run.out / f"dossiers/{eid}.txt").read_text(encoding="utf-8")
    seen = {r["url"] for x in run.log for r in x["results"]}
    return {n: p for n, c in enumerate(e.get("claims", []), 1)
            for p in [check_claim({"url": "", "quote": ""} | c, run.index, W / run.spec["pages"], dossier, seen)] if p}


def elsewhere(run, claim, shown_in):
    """The address of a page shown to the writer that does hold the quote: a right quote put under the wrong page."""
    found = [u for u in shown_in if not quote_found(claim.get("quote", ""), page_text(u, run.index, W / run.spec["pages"]) or "")]
    return f" (these words are in {found[0]}: is that the page you meant?)" if found else ""


def finish(run):
    out, done = {}, outputs(run.out / "finish")
    for eid, e in outputs(run.out / "write").items():
        if eid not in run.items or eid in done:
            continue
        bad, asked = problems(run, eid, e), follow_ups(run, eid, e)
        before = run.out / f"write/evidence/{eid}.txt"
        new = evidence(run, eid, False, urls_shown(before.read_text(encoding="utf-8")) | {"-"})
        if not bad and not (asked and urls_shown(new)):
            continue
        draft = json.dumps({k: v for k, v in e.items() if k != "followups"}, indent=1, ensure_ascii=False)
        first = before.read_text(encoding="utf-8")
        told = "\n".join(f"Claim {n}: {p}{elsewhere(run, e['claims'][n - 1], urls_shown(first))}." for n, p in bad.items()) or "Every quote was found."
        p = save_evidence(run, "finish", eid, f"### YOUR FIRST DRAFT\n{draft}\n\n### WHAT CODE FOUND WRONG WITH ITS QUOTES\n{told}\n\n### NEW EVIDENCE\n{new}")
        out[eid] = f"- {eid} ({run.items[eid]['name']}): new evidence and draft {p} ; the evidence of the first round {before}"
    return out


def check(run):
    out = {}
    for eid, e in final_text(run.out).items():
        if eid not in run.items or eid in outputs(run.out / "check"):
            continue
        bad = problems(run, eid, e)
        claims = [f"[{n}] ({c.get('blank')}{', ' + c['about'] if c.get('about') else ''}) {c['text']}\n    quote: \"{c['quote']}\"\n    from: {c['url']}"
                  for n, c in enumerate(e.get("claims", []), 1) if n not in bad and c.get("text")]
        cited = defaultdict(list)
        for n, c in enumerate(e.get("claims", []), 1):
            if n not in bad:
                cited[c["url"]].append(c["quote"])
        if claims:
            p = save_evidence(run, "check", eid, "### THE CLAIMS TO JUDGE\n" + "\n".join(claims) + "\n\n### THE EVIDENCE\n" + evidence(run, eid, False, cited=cited))
            out[eid] = f"- {eid} ({run.items[eid]['name']}): {p}"
    return out


# ---- what it cost ---------------------------------------------------------------------------------------------

def report(run):
    mine = {eid for eid in run.items} | {k for eid in run.items for k in run.fights_of(eid)}
    log = [x for x in run.log if x["entity"] in mine]
    print("searches:", len(log), "| failed:", sum(1 for x in log if x["error"]), "| results kept:", sum(len(x["results"]) for x in log), "| dropped:", sum(len(x["dropped"]) for x in log))
    urls = {r["url"] for x in log for r in x["results"]} | {u for eid in run.items for u in run.leads.get(eid, {}).get("urls", [])}
    print("pages asked for:", Counter(re.sub(r" \(.*|: .*Error.*", "", run.index[u]["status"]) for u in urls if u in run.index).most_common())
    paid = {r["url"] for r in read(run.out / "claims.csv") if r["status"] == "published"} if (run.out / "claims.csv").exists() else set()
    by = defaultdict(lambda: [0, 0])
    for x in log:
        by[x["blank"]][0] += 1
        by[x["blank"]][1] += any(r["url"] in paid for r in x["results"])
    print("searches that led to a published claim, by blank:", {k: f"{b} of {a}" for k, (a, b) in by.items()})
    for stage in ("write", "finish"):
        got = {eid: e for eid, e in outputs(run.out / stage).items() if eid in run.items}
        print(f"{stage}: {sum(len(e['claims']) for e in got.values())} claims about {len(got)} entities; code refused:",
              dict(Counter(p for eid, e in got.items() for p in problems(run, eid, e).values())))
    for stage in ("ask", "write", "finish", "check"):
        logs = [json.loads(p.read_text().split("\n[stderr]")[0]) for p in sorted((run.out / stage / "work").glob("log_r1_b*.txt")) if p.read_text().startswith("{")]
        u = Counter()
        for l in logs:
            u.update({k: v for k, v in l["usage"].items() if isinstance(v, int)})
            u.update(ms=l["duration_ms"], turns=l["num_turns"])
        if logs:
            n = len(logs)
            print(f"{stage}: {n} batches; per batch {u['ms'] / n / 1000:.0f} s, {u['turns'] / n:.0f} turns, tokens: new input {(u['input_tokens'] + u['cache_creation_input_tokens']) / n:,.0f}, "
                  f"re-read {u['cache_read_input_tokens'] / n:,.0f}, output {u['output_tokens'] / n:,.0f}; ${sum(l['total_cost_usd'] for l in logs) / n:.3f} at list price")


def main(stage, spec_path, ids=""):
    run = Run(json.loads(Path(spec_path).read_text()), set(ids.split(",")) - {""})
    if stage == "queries":
        rows = all_queries(run)
        write(run.out / "work/queries.csv", QUERY_COLS, rows)
        print(len(rows), "searches in work/queries.csv")
    elif stage == "urls":
        rows = all_urls(run)
        write(run.out / "work/urls.csv", ["entity", "url"], rows)
        print(len(rows), "pages in work/urls.csv,", sum(1 for r in rows if r["url"] not in run.index), "not tried yet")
    elif stage == "report":
        report(run)
    else:
        prep(run, stage, {"ask": ask, "write": write_stage, "finish": finish, "check": check}[stage](run))


if __name__ == "__main__":
    main(*sys.argv[1:])
