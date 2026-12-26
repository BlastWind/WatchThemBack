"""Check the evidence with code, then publish what passes: python3 -I raters/verify.py <spec.json> [<spec.json> ...]

A claim is published only if all of these hold, in this order (the first that fails is written to <out>/claims.csv):
  1. its address is a page we opened, or a line of the state's record we gave the writer. An address seen only in a
     search preview is "unpublished: preview only";
  2. its quote is in the saved text word for word (white space and typographic quotes and dashes aside);
  3. the blind checker read it and says the quote supports it ("yes"), and the main claim survived the checker;
  4. it speaks of the group, not of our own search ("no outcome is shown", "in the pages opened");
  5. it alleges no crime or misconduct, and does not rest on a bare court docket, where a matching name is no proof that
     it is the same group: such a claim is HELD for the user, whatever the raters said.
An industry is published only when the writer and the checker chose the same one and it is in the registry.
Writes <out>/claims.csv (every claim and what became of it), <out>/published.json, and three sections of the decision
page: held claims, a 30-claim hand check, industries the two raters split on. The user's answers there are read back.
"""
import csv, datetime, hashlib, json, random, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pages import read_index  # noqa: E402
from raters import SEED, write  # noqa: E402
from search import no_contacts, read_log  # noqa: E402

REGISTRY = W / "data/registry/industries.json"
DECIDE = "data/decide/2026-12-22"  # the first run's decision page; a later spec names its own ("decide"), so no run writes over another's questions
MIN_QUOTE, HAND = 25, 30
GLYPHS = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201b": "'", "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u2013": "-", "\u2014": "-",
                        "\u2011": "-", "\u2010": "-", "\u2212": "-", "\u00ad": None, "\u200b": None, "\ufeff": None})
ALLEGES = re.compile(r"\b(indict\w*|felon\w*|fraud\w*|brib\w+|embezzl\w+|launder\w*|misconduct|convict\w*|arrest\w*|guilty|crim(e|es|inal|inally)|theft|stole\w*"
                     r"|harass\w*|assault(ed|ing)|corrupt\w*|kickback\w*|under investigation|investigat(ed|ion|ions|ing)|pleaded|unethical|ethics complaint"
                     r"|broke the law|illegal contribution\w*|charged with|perjury|extort\w*|abus(ed|ing|ive))\b", re.I)
DOCKET = re.compile(r"//([\w-]+\.)*(pacermonitor|justia|courtlistener|law\.co/)", re.I)
OUR_SEARCH = re.compile(r"\b(pages (we )?opened|in the pages|no outcome is|outcome (is )?not (shown|reported|stated|in))\b", re.I)
CLAIM_COLS = ["id", "n", "blank", "status", "text", "url", "quote", "outlet", "date", "headline", "about", "allegation", "checker", "checker_why"]


def norm(text):
    return " ".join(unicodedata.normalize("NFKC", text.translate(GLYPHS)).split())


def quote_found(quote, page):
    """'' if the quote is in the page word for word, else what is wrong."""
    q = no_contacts(norm(quote))  # a rater's file has them taken out already (run_claude.py)
    if len(q) < MIN_QUOTE:
        return "quote too short to check"
    return "" if q in no_contacts(norm(page)) else "quote not found in the page"


def page_text(url, index, folder):
    row = index.get(url)
    p = Path(folder) / "text" / row["file"] if row and row["status"] == "ok" else None
    return p.read_text(encoding="utf-8") if p and p.exists() else None


def check_claim(claim, index, folder, dossier, seen):
    """'' if the claim's address and quote hold, else why it stays unpublished. seen: addresses found by searches."""
    url = claim["url"].strip()
    on_record = [x.rsplit(" | ", 1)[0] for x in dossier.splitlines() if x.endswith(" | " + url)]
    if on_record:
        return quote_found(claim["quote"], "\n".join(on_record))
    text = page_text(url, index, folder)
    if text is None:
        return "preview only" if url in seen or url in index else "address was never given to the writer"
    return quote_found(claim["quote"], text)


def alleges(claim):
    return bool(claim.get("allegation") is True or ALLEGES.search(f"{claim['text']} {claim.get('headline', '')}"))


def fate(claim, problem, call, main, ruling):
    """What becomes of one claim: 'published', 'held: ...' or 'unpublished: ...'."""
    if problem:
        return f"unpublished: {problem}"
    if not call:
        return "unpublished: not checked yet"
    if call["supported"] != "yes":
        return f"unpublished: checker says {call['supported']}"
    if main.get("n") == call["n"] and main.get("stands") == "no":
        return "unpublished: the checker disproved it"
    if "[contact removed]" in claim["text"] or re.search(r"(?<!\d)\d{3}-\d{3}-\d{4}(?!\d)", claim["url"]):
        return "unpublished: gives an address or a phone number"
    if OUR_SEARCH.search(claim["text"]):
        return "unpublished: speaks of our own search"
    why = "may allege a crime or misconduct" if alleges(claim) or call.get("allegation") is True else \
        "rests on a court docket" if DOCKET.search(claim["url"]) else ""
    if why:
        return {"publish": "published", "drop": "unpublished: the user"}.get(ruling, "held: " + why)
    return "published"


# ---- reading the raters' files -------------------------------------------------------------------------------

def outputs(folder):
    """{entity id: what the rater wrote}, every readable batch of a stage."""
    out = {}
    for p in sorted(Path(folder).glob("rater_1/batch_*.json")):
        out |= {e["id"]: e for e in load_output(p) or []}
    return out


def load_output(path):
    """The entities of one output file, or None if it is not the JSON asked for."""
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))["entities"]
        assert all(isinstance(e["id"], str) for e in rows)
        for c in (c for e in rows for c in e.get("claims", [])):
            for k in ("text", "quote", "url"):
                assert k not in c or isinstance(c[k], str)
        return rows
    except (ValueError, KeyError, TypeError, AssertionError, AttributeError):
        return None


def final_text(out):
    """The writer's last word on each entity: the finishing round where there was one, else the first round."""
    return outputs(out / "write") | outputs(out / "finish")


def ruling_id(eid, claim):
    return f"ev_{eid}_{hashlib.sha1((claim['url'] + claim['text']).encode()).hexdigest()[:8]}"


def judge(spec, answers):
    """Every claim of one spec with its fate, and every entity's two industry picks."""
    out, folder = W / spec["out"], W / spec["pages"]
    index, checks = read_index(folder), outputs(out / "check")
    seen = {r["url"] for x in read_log(W / spec["searches"]) for r in x["results"]}
    rows, picks = [], {}
    for eid, e in final_text(out).items():
        dossier = (out / f"dossiers/{eid}.txt").read_text(encoding="utf-8")
        chk = checks.get(eid, {})
        calls = {c.get("n"): c for c in chk.get("claims", [])}
        picks[eid] = (e.get("industry", ""), chk.get("industry", ""), chk)
        for n, c in enumerate(e.get("claims", []), 1):
            if not all(c.get(k) for k in ("text", "url", "quote", "blank")):
                continue
            page = index.get(c["url"], {})
            record = c["url"] in dossier and not page
            c = c | {"headline": page.get("title", ""), "outlet": "The state's record" if record else page.get("outlet", ""), "date": page.get("published", "")}
            status = fate(c, check_claim(c, index, folder, dossier, seen), calls.get(n), chk.get("main") or {}, answers.get(ruling_id(eid, c), {}).get("value"))
            rows.append(c | {"id": eid, "n": n, "status": status, "allegation": "yes" if alleges(c) or calls.get(n, {}).get("allegation") is True else "",
                             "checker": calls.get(n, {}).get("supported", ""), "checker_why": calls.get(n, {}).get("why", "")})
    return rows, picks


def publish(spec, rows, picks, answers, today):
    """The page's data. Funders: {id: {blank: [...], industry, checked_by, date}}; members: {id: [articles]}."""
    good = defaultdict(list)
    for r in rows:
        if r["status"] == "published":
            good[r["id"]].append(r)
    if spec["kind"] == "members":
        return {eid: sorted(({k: r[k] for k in ("date", "outlet", "headline", "url", "about")} | {"summary": r["text"]} for r in rs),
                            key=lambda a: a["date"], reverse=True)[:5] for eid, rs in good.items()}
    known = {i["id"] for i in json.loads(REGISTRY.read_text())["industries"]}
    def industry(eid):
        said = answers.get(f"evind_{eid}", {}).get("value")
        w, c, _ = picks[eid]
        return said or (c if w == c and c in known else "")
    return {eid: {b: [{k: r[k] for k in ("text", "url", "outlet", "date")} for r in good[eid] if r["blank"] == b] for b in spec["blanks"]}
            | {"industry": industry(eid), "checked_by": spec["checked_by"], "date": today} for eid in picks if good[eid] or industry(eid)}


# ---- the decision page ---------------------------------------------------------------------------------------

def item(r, names, options):
    return {"id": ruling_id(r["id"], r), "lines": [
        {"k": "About", "v": names[r["id"]]}, {"k": "The claim", "v": r["text"], "num": r["blank"]},
        {"k": "The quote", "v": r["quote"], "num": f"{r['outlet']} {r['date']}", "url": r["url"]},
        {"k": "The checker", "v": r["checker_why"] or "supported"}], "options": options}


def section(folder, name, order, title, about, items):
    path = folder / f"queues/{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"order": order, "title": title, "about": about, "stack": True, "items": items}, indent=1, ensure_ascii=False))


def main(specs):
    today = datetime.date.today().isoformat()
    folder, = {W / spec.get("decide", DECIDE) for spec in specs}  # one page for all the specs of a run
    answers = json.loads((folder / "answers.json").read_text()) if (folder / "answers.json").exists() else {}
    held, published, splits, names = [], [], [], {}
    for spec in specs:
        out = W / spec["out"]
        with open(out / "items.csv", encoding="utf-8", newline="") as f:
            names |= {r["id"]: f"{r['name']} ({r['what']})" for r in csv.DictReader(f)}
        rows, picks = judge(spec, answers)
        write(out / "claims.csv", CLAIM_COLS, rows)
        (out / "published.json").write_text(json.dumps(publish(spec, rows, picks, answers, today), indent=1, ensure_ascii=False))
        held += [r for r in rows if r["status"].startswith("held")]
        published += [r for r in rows if r["status"] == "published"]
        splits += [(eid, w, c, chk) for eid, (w, c, chk) in picks.items() if spec["kind"] == "funders" and chk and w != c]
        print(spec["name"], len(picks), "entities;", dict(Counter(r["status"] for r in rows)))
    section(folder, "2-held-claims", 2, "Claims held for you",
            "Each passed the quote check and the blind checker, but it may say that a named person or group did something criminal or improper, or it rests on a court docket that may be about another group of the same name. "
            "Anything left unanswered stays unpublished.",
            [item(r, names, [{"value": "publish", "label": "Publish it", "sub": "as worded, linked to its source"}, {"value": "drop", "label": "Leave it out"}]) for r in held])
    sample = random.Random(SEED).sample(published, min(HAND, len(published)))
    section(folder, "3-evidence-handcheck", 3, f"Hand check: {len(sample)} published claims",
            "A random sample (fixed seed) of the claims that passed. Open the page and say whether it supports the claim. The share you call wrong is the only "
            "measured error rate; nothing is changed if you leave these unanswered.",
            [item(r, names, [{"value": "right", "label": "Right"}, {"value": "partly", "label": "Partly"}, {"value": "wrong", "label": "Wrong"}])
             | {"id": "hc_" + ruling_id(r["id"], r)} for r in sample])
    label = {i["id"]: i["name"] for i in json.loads(REGISTRY.read_text())["industries"]} | {"unclear": "Unclear"}
    section(folder, "4-evidence-industry", 4, "Industries the two raters split on", "Unanswered ones show no industry from this run.",
            [{"id": f"evind_{eid}", "lines": [{"k": "Funder", "v": names[eid]}, {"k": "Writer", "v": label.get(w, w)},
                                              {"k": "Checker, blind", "v": label.get(c, c), "num": chk.get("industry_why", "")}],
              "options": [{"value": x, "label": label[x]} for x in dict.fromkeys([w, c, "unclear"]) if x in label]} for eid, w, c, chk in splits])
    print(len(held), "held for the user;", len(sample), "to hand-check;", len(splits), "industry splits")


if __name__ == "__main__":
    main([json.loads(Path(p).read_text()) for p in sys.argv[1:]])
