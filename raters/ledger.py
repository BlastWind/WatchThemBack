"""The ledger: every identity and relationship ruling, for every kind of entity, in one dated, append-only table
(data/ledger/rulings.csv; plan.md, "Reorganisation, 2026-12-19").

One row is one ruling about two ids:
  entity    funder, topic, person, committee, industry
  relation  same       a and b are one entity. Topics: a is folded into b (b is kept). Funders: undirected; the
                       build keeps the id with the most dollars. People: a is folded into b (people(), below). Industries: a is folded into b (data/registry/industries.json).
            different  a and b are two entities; no chain of "same" may join them.
            narrower   a is a narrower case of b (a's parent is b). Topics only.
            rename     b is a's new name or wording, same meaning. Not merged; recorded for the names table.
            related    a is a member of the family b (data/registry/families.json): tied groups that stay separate, each
                       with its own money. Funders and committees only. "different" on the same pair takes a out again.
  detail    topics, same or narrower: "aligned" (a's end A is toward b's end A) or "flipped"
  decided_by  who decided: user; user accepted one rater; user took the agent's suggestion; two raters agreed;
            one rater with web search (the user's choice)
            (the user ruled that agreements apply); agent; follows from other rulings
  basis     the decision as first written, and why
  source    the review file the proposal came from
The latest row about a pair wins (earlier rows stay, for the record). Builds read only the ledger.

Usage:
  python3 -I raters/ledger.py check <repo root>    load the ledger and run every consistency check
"""
import csv, datetime, json, re, sys
from collections import defaultdict
from pathlib import Path

COLS = ["n", "date", "entity", "relation", "id_a", "id_b", "detail", "decided_by", "basis", "source"]
ENTITIES = {"funder", "topic", "person", "committee", "industry"}
RELATIONS = {"same", "different", "narrower", "rename", "related"}
MAX_DEPTH = 3  # topic tree: at most three levels (the user agreed, 2026-12-19)


def path(root):
    return Path(root) / "data/ledger/rulings.csv"


def load(p):
    if not Path(p).exists():
        return []
    with open(p, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        assert r["entity"] in ENTITIES and r["relation"] in RELATIONS, r
        assert r["id_a"] and r["id_b"] and r["id_a"] != r["id_b"], r
        if r["entity"] == "topic" and r["relation"] in ("same", "narrower"):
            assert r["detail"] in ("aligned", "flipped"), r
        assert r["relation"] != "narrower" or r["entity"] == "topic", r
        assert r["relation"] != "related" or r["entity"] in ("funder", "committee") and r["id_b"].startswith("fam-"), r
        assert r["relation"] != "same" or not (r["id_a"].startswith("fam-") or r["id_b"].startswith("fam-")), r  # a family is never an entity
    return rows


def append(p, rows):
    """Add rulings at the end, numbered on from the last."""
    p = Path(p)
    old = load(p)
    n = max((int(r["n"]) for r in old), default=0)
    p.parent.mkdir(parents=True, exist_ok=True)
    new = not p.exists()
    with open(p, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        if new:
            w.writeheader()
        for r in rows:
            n += 1
            w.writerow({**{c: "" for c in COLS}, **r, "n": n})
    return len(rows)


def who(text):
    """decided_by, read from a decision written in a review file."""
    t = text.lower()
    if "follows from the user's other rulings" in t:
        return "follows from other rulings"
    if "user took the agent's group suggestion" in t:
        return "user took the agent's suggestion"
    if "one rater" in t and "accepted by the user" in t:
        return "user accepted one rater"
    if "two raters agreed" in t:
        return "two raters agreed"
    if "one rater with web search" in t:
        return "one rater with web search (the user's choice)"
    if "agent web search at the user's request" in t:
        return "agent (web search, at the user's request)"
    if "(agent" in t:
        return "agent"
    return "user"  # a bare "same" or "different" typed into a review file is the user's


def date_of(text, default=None):
    found = re.findall(r"20\d\d-\d\d-\d\d", text)
    return found[0] if found else default or datetime.date.today().isoformat()


def split(decision):
    """'same (A; was different (B))' -> [('different', 'different (B)'), ('same', 'same (A; ...)')]."""
    m = re.search(r"; was (.*)\)$", decision)
    out = split(m.group(1)) if m else []
    return out + [(decision.split(" ")[0].lower(), decision)]


def import_review(p, entity, decisions, source):
    """Append the decisions written in a review file that the ledger does not hold yet. decisions: [(a, b, text)],
    text starting "same" or "different" (anything else is not a decision and is skipped). Returns how many rows
    were added. A decision the ledger has recorded before, word for word, is not new even if a later ruling
    overturned it: re-adding it would quietly undo the later ruling at every build."""
    rows = load(p)
    now, seen = current(rows, entity), {(frozenset((r["id_a"], r["id_b"])), r["basis"]) for r in rows if r["entity"] == entity}
    add = []
    for a, b, text in decisions:
        text = text.strip()
        rel = text.split(" ")[0].lower() if text else ""
        if rel not in ("same", "different"):
            continue
        held = now.get((a, b)) or now.get((b, a))
        if (held and held["relation"] == rel) or (frozenset((a, b)), text) in seen:
            continue
        add.append({"date": date_of(text), "entity": entity, "relation": rel, "id_a": a, "id_b": b,
                    "decided_by": who(text), "basis": text, "source": source})
    return append(p, add) if add else 0


def current(rows, entity):
    """The ruling in force for each pair of this entity: the latest row about it. {(a, b): row}, with the
    pair as written in that latest row (direction matters for topics)."""
    out = {}
    for r in rows:
        if r["entity"] == entity:
            out.pop((r["id_b"], r["id_a"]), None)
            out[(r["id_a"], r["id_b"])] = r
    return out


def groups(rows, entity):
    """Union of the "same" rulings in force: {id: group root}. Fails if a "different" pair is joined."""
    now = current(rows, entity)
    parent = {}
    def find(x):
        while parent.get(x, x) != x:
            x = parent[x]
        return x
    for (a, b), r in now.items():
        if r["relation"] == "same":
            parent[find(a)] = find(b)
    clash = [(a, b) for (a, b), r in now.items() if r["relation"] == "different" and find(a) == find(b)]
    assert not clash, f"{entity}: ruled different but joined by 'same' rulings: {clash[:10]}"
    return {x: find(x) for x in {i for pair in now for i in pair}}


def people(root):
    """{id folded in: id kept} for every person ruling in force (a is folded into b, through chains). Every build reads this."""
    return {a: b for a, b in groups(load(path(root)), "person").items() if a != b}


def families(rows):
    """{member id: family id} in force. A member has one family, so its name never says two things."""
    out = {}
    for e in ("funder", "committee"):
        for (a, b), r in current(rows, e).items():
            if r["relation"] == "related":
                assert out.get(a, b) == b, f"{a} is in two families: {out[a]} and {b}"
                out[a] = b
    return out


def topic_folds(rows):
    """Topic "same" rulings in force as {from: (into, flipped)}, resolved through chains to the final kept topic.
    Each topic may be folded only once."""
    step = {}
    for (a, b), r in current(rows, "topic").items():
        if r["relation"] == "same":
            assert a not in step, f"topic {a} folded into two topics"
            step[a] = (b, r["detail"] == "flipped")
    out = {}
    for a in step:
        t, flip, seen = a, False, set()
        while t in step:
            assert t not in seen, f"topic merge loop at {a}"
            seen.add(t)
            t, f = step[t]
            flip ^= f
        out[a] = (t, flip)
    return out


def topic_tree(rows, live):
    """Topic "narrower" rulings in force, read through folds: {child: (parent, flipped)} over live topic ids.
    Fails on a child with two parents, a cycle, a topic narrower than itself, or a tree deeper than MAX_DEPTH."""
    folds = topic_folds(rows)
    to = lambda t: folds.get(t, (t, False))
    tree = {}
    for (a, b), r in current(rows, "topic").items():
        if r["relation"] != "narrower":
            continue
        (ca, fa), (cb, fb) = to(a), to(b)
        assert ca != cb, f"topic {a} narrower than {b}, but they are one topic"
        assert ca in live and cb in live, f"narrower ruling names a topic not in the build: {a}, {b}"
        flip = (r["detail"] == "flipped") ^ fa ^ fb
        assert ca not in tree or tree[ca] == (cb, flip), f"topic {ca} has two parents: {tree.get(ca)} and {cb}"
        tree[ca] = (cb, flip)
    for t in tree:
        depth, x, seen = 1, t, {t}
        while x in tree:
            x = tree[x][0]
            assert x not in seen, f"topic tree loop at {t}"
            seen.add(x)
            depth += 1
        assert depth <= MAX_DEPTH, f"topic tree deeper than {MAX_DEPTH} levels at {t}"
    return tree


def _self_check():
    R = lambda e, rel, a, b, d="": {"entity": e, "relation": rel, "id_a": a, "id_b": b, "detail": d}
    rows = [R("funder", "same", "x", "y"), R("funder", "same", "y", "z"), R("funder", "different", "x", "w")]
    g = groups(rows, "funder")
    assert g["x"] == g["y"] == g["z"] != g["w"]
    try:
        groups(rows + [R("funder", "different", "z", "x")], "funder")
        raise SystemExit("a different pair inside a group must fail")
    except AssertionError:
        pass
    assert groups(rows + [R("funder", "different", "z", "x"), R("funder", "same", "x", "z")], "funder")  # latest wins
    kin = [R("funder", "related", "x", "fam-1"), R("committee", "related", "va-cf-1", "fam-1")]
    assert families(rows + kin) == {"x": "fam-1", "va-cf-1": "fam-1"} and groups(rows + kin, "funder")["x"] == g["x"] != "fam-1"
    assert families(kin + [R("funder", "different", "x", "fam-1")]) == {"va-cf-1": "fam-1"}
    try:
        families(kin + [R("funder", "related", "x", "fam-2")])
        raise SystemExit("a member of two families must fail")
    except AssertionError:
        pass
    t = [R("topic", "same", "m", "k", "flipped"), R("topic", "same", "n", "m", "aligned"),
         R("topic", "narrower", "c", "n", "aligned"), R("topic", "narrower", "g", "c", "flipped")]
    assert topic_folds(t) == {"m": ("k", True), "n": ("k", True)}
    assert topic_tree(t, {"k", "c", "g"}) == {"c": ("k", True), "g": ("c", True)}
    for bad in ([R("topic", "narrower", "k", "g", "aligned")],  # loop
                [R("topic", "narrower", "c", "g", "aligned")],  # second parent
                [R("topic", "narrower", "h", "g", "aligned")]):  # fourth level
        try:
            topic_tree(t + bad, {"k", "c", "g", "h"})
            raise SystemExit(f"must fail: {bad}")
        except AssertionError:
            pass


    assert split("same (x, 2026-12-19; was different (y, 2026-12-18))") == [
        ("different", "different (y, 2026-12-18)"), ("same", "same (x, 2026-12-19; was different (y, 2026-12-18))")]
    assert who("same") == "user" and who("different (one rater, high confidence; accepted by the user, 2026-12-18)") == "user accepted one rater"
    assert date_of("same (user, 2026-12-17)") == "2026-12-17"
    import tempfile  # an overturned review decision stays overturned (it once came back at every build)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "rulings.csv"
        old = [("x", "y", "different (user, 2026-12-18)")]
        assert import_review(f, "funder", old, "review.csv") == 1
        assert import_review(f, "funder", [("y", "x", "same (one rater with web search, 2026-12-20)")], "later.csv") == 1
        assert import_review(f, "funder", old, "review.csv") == 0
        assert current(load(f), "funder")[("y", "x")]["relation"] == "same"
    assert who("same (two raters agreed, 2026-12-20)") == "two raters agreed"  # not the user's
    assert who("same (one rater with web search, 2026-12-20)").startswith("one rater")
    assert who("same (user, decision page, 2026-12-20)") == "user"


_self_check()

if __name__ == "__main__":
    rows = load(path(sys.argv[2]))
    by = defaultdict(int)
    for r in rows:
        by[(r["entity"], r["relation"])] += 1
    for e in sorted({r["entity"] for r in rows}):
        groups(rows, e)
    folds = topic_folds(rows)
    known = Path(sys.argv[2]) / "data/registry/families.json"
    known = {f["id"] for f in json.loads(known.read_text())["families"]} if known.exists() else set()
    assert set(families(rows).values()) <= known, f"families without a name: {set(families(rows).values()) - known}"
    print(dict(sorted(by.items())))
    print(f"checks pass: {len(rows)} rows; topics folded {len(folds)}")
