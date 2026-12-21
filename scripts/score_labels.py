"""Score blind bill labels against the Part B answer keys.

Run: python3 -I scripts/score_labels.py PARTB_DIR HANDCHECK_OUT.csv LABELS.csv [LABELS2.csv ...]

PARTB_DIR holds blind/<topic>_bills.csv, blind/<topic>_proposition.txt, keys/<topic>_key.csv and
keys/<topic>_rows.csv (written by governments/us-va/normalize/build_partB.py). Each labels CSV has columns row_id, label
(pro, anti or unrelated), reason; row ids are unique across topics, so the files may be given in any order.

Prints per topic: agreement on non-excluded scorecard judgments (companion bills count once; a companion
group whose bills got different labels is "split" and counts as a disagreement), a confusion table, the
disagreements, the controls labelled unrelated, and the label distribution. Writes a 50-row hand-check CSV
in shuffled order with an empty your_label column, and HANDCHECK_OUT + ".strata.csv" saying which stratum
each row came from (keep that one closed until the hand-check is done).
"""
import csv, random, sys
from collections import Counter
from pathlib import Path

SEED = 20261217
LABELS = ("pro", "anti", "unrelated")
MODEL_COLS = LABELS + ("split", "missing", "invalid")
HANDCHECK_N = 50
MIX = ("other", "agree", "other", "control", "agree")  # fill order after the disagreements


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def row_label(labels, row_id):
    if row_id not in labels:
        return "missing"
    lab = labels[row_id]["label"].strip().lower()
    return lab if lab in LABELS else "invalid"


def score_topic(blind, key, roles, labels):
    """blind/key/roles: lists of dict rows; labels: {row_id: {"label":..., "reason":...}}."""
    bills = {r["row_id"]: r for r in blind}
    judgments = {}
    for k in key:
        if k["expected_label"] != "excluded":
            judgments.setdefault(k["judgment_id"], []).append(k)
    results, stratum = [], {}
    for jid, members in judgments.items():
        got = {row_label(labels, m["row_id"]) for m in members}
        model = got.pop() if len(got) == 1 else "split"
        expected = members[0]["expected_label"]
        results.append(dict(judgment_id=jid, expected=expected, model=model, agree=model == expected,
                            borderline=bool(members[0]["borderline"]), members=members))
        for m in members:
            stratum[m["row_id"]] = "agree" if model == expected else "disagree"
    for r in roles:
        if r["row_id"] not in stratum:
            lab = row_label(labels, r["row_id"])
            if r["role"] == "control":
                stratum[r["row_id"]] = "control"
            elif r["role"] == "keyword" and lab in ("pro", "anti"):
                stratum[r["row_id"]] = "other"
    confusion = Counter((r["expected"], r["model"]) for r in results)
    firm = [r for r in results if not r["borderline"]]
    controls = [row_label(labels, r["row_id"]) for r in roles if r["role"] == "control"]
    dist = Counter((r["role"], row_label(labels, r["row_id"])) for r in roles)
    return dict(results=results, n=len(results), agree=sum(r["agree"] for r in results),
                n_firm=len(firm), agree_firm=sum(r["agree"] for r in firm), confusion=confusion,
                controls_unrelated=controls.count("unrelated"), n_controls=len(controls),
                dist=dist, stratum=stratum, bills=bills)


def pick_handcheck(strata_by_topic, n=HANDCHECK_N, seed=SEED):
    """strata_by_topic: {topic: {row_id: stratum}} -> [(topic, row_id, stratum)], disagreements first."""
    rng = random.Random(seed)
    pools = {}
    for s in ("disagree", "agree", "other", "control"):
        per_topic = []
        for topic in sorted(strata_by_topic):
            ids = sorted(r for r, st in strata_by_topic[topic].items() if st == s)
            rng.shuffle(ids)
            per_topic.append([(topic, r, s) for r in ids])
        # interleave topics so no topic crowds out the others
        pools[s] = [x for i in range(max(map(len, per_topic), default=0)) for p in per_topic if i < len(p) for x in [p[i]]]
    chosen = pools["disagree"][:n]
    i = 0
    while len(chosen) < n and any(pools[s] for s in set(MIX)):
        s = MIX[i % len(MIX)]
        i += 1
        if pools[s]:
            chosen.append(pools[s].pop(0))
    return chosen


def pct(a, b):
    return f"{a}/{b}" + (f" ({100 * a / b:.0f}%)" if b else "")


def report(topic, proposition, s, labels):
    print(f"\n===== {topic} =====\n{proposition}")
    print(f"Agreement on scorecard judgments (companions counted once): {pct(s['agree'], s['n'])}")
    print(f"  without items flagged borderline when the key was written: {pct(s['agree_firm'], s['n_firm'])}")
    print("Confusion (rows: expected; columns: model)")
    print("  " + "expected".ljust(10) + "".join(c.rjust(10) for c in MODEL_COLS))
    for e in ("pro", "anti"):
        print("  " + e.ljust(10) + "".join(str(s["confusion"][(e, c)]).rjust(10) for c in MODEL_COLS))
    bad = [r for r in s["results"] if not r["agree"]]
    print(f"Disagreements: {len(bad)}")
    for r in bad:
        flags = "; borderline" if r["borderline"] else ""
        if any(m["companion_intro_summaries_differ"] == "yes" for m in r["members"]):
            flags += "; companions' introduced summaries differ"
        print(f"  {r['judgment_id']}: expected {r['expected']}, model {r['model']}{flags}")
        for m in r["members"]:
            lab = labels.get(m["row_id"], {})
            print(f"    {m['session_year']} {m['bill_number']} [{row_label(labels, m['row_id'])}] "
                  f"{s['bills'][m['row_id']]['title']}\n      reason: {lab.get('reason', '').strip()}")
    print(f"Controls labelled unrelated: {pct(s['controls_unrelated'], s['n_controls'])}")
    print("Label distribution (all rows)")
    print("  " + "role".ljust(10) + "".join(c.rjust(10) for c in LABELS + ("missing", "invalid")))
    for role in ("scorecard", "keyword", "control", "all"):
        cnt = lambda c: sum(v for (ro, la), v in s["dist"].items() if la == c and role in (ro, "all"))
        print("  " + role.ljust(10) + "".join(str(cnt(c)).rjust(10) for c in LABELS + ("missing", "invalid")))


def main(partb, handcheck_out, label_paths):
    partb = Path(partb)
    labels, dupes = {}, 0
    for p in label_paths:
        for r in read(p):
            dupes += r["row_id"].strip() in labels
            labels[r["row_id"].strip()] = r
    if dupes:
        print(f"WARNING: {dupes} row_id(s) labelled more than once; the last label was used")
    scores, props = {}, {}
    for key_path in sorted((partb / "keys").glob("*_key.csv")):
        topic = key_path.name[:-len("_key.csv")]
        props[topic] = (partb / "blind" / f"{topic}_proposition.txt").read_text(encoding="utf-8").split("\n")[0]
        scores[topic] = score_topic(read(partb / "blind" / f"{topic}_bills.csv"), read(key_path),
                                    read(partb / "keys" / f"{topic}_rows.csv"), labels)
        report(topic, props[topic], scores[topic], labels)
    known = {r for s in scores.values() for r in s["bills"]}
    if set(labels) - known:
        print(f"\nWARNING: {len(set(labels) - known)} labelled row_id(s) are not in any blind file")
    tot_a, tot_n = sum(s["agree"] for s in scores.values()), sum(s["n"] for s in scores.values())
    print(f"\nAll topics: agreement {pct(tot_a, tot_n)}")

    chosen = pick_handcheck({t: s["stratum"] for t, s in scores.items()})
    random.Random(SEED + 1).shuffle(chosen)  # so the order does not show the stratum
    cols = ["check_id", "topic", "proposition", "row_id", "session_year", "bill_number", "title", "summary",
            "model_label", "model_reason", "your_label", "your_note"]
    with open(handcheck_out, "w", encoding="utf-8", newline="") as f, \
            open(str(handcheck_out) + ".strata.csv", "w", encoding="utf-8", newline="") as g:
        w, ws = csv.writer(f), csv.writer(g)
        w.writerow(cols)
        ws.writerow(["check_id", "row_id", "stratum"])
        for i, (topic, rid, stratum) in enumerate(chosen, 1):
            b, lab = scores[topic]["bills"][rid], labels.get(rid, {})
            w.writerow([i, topic, props[topic], rid, b["session_year"], b["bill_number"], b["title"], b["summary"],
                        row_label(labels, rid), lab.get("reason", "").strip(), "", ""])
            ws.writerow([i, rid, stratum])
    print(f"Hand-check: {len(chosen)} rows written to {handcheck_out} "
          f"({dict(Counter(c[2] for c in chosen))}); strata in {handcheck_out}.strata.csv")


def _selfcheck():
    # Tiny made-up example: one companion pair, one single bill, one split pair, one excluded item.
    k = lambda j, rid, exp, bl="": dict(judgment_id=j, row_id=rid, expected_label=exp, borderline=bl,
                                        companion_intro_summaries_differ="", session_year="2000", bill_number=rid)
    key = [k("J1", "a", "pro"), k("J1", "b", "pro"), k("J2", "c", "anti", "unsure"), k("J3", "d", "pro"),
           k("J3", "e", "pro"), k("J4", "f", "excluded")]
    roles = [dict(row_id=x, role="scorecard") for x in "abcdef"] + [dict(row_id="g", role="keyword"),
             dict(row_id="h", role="keyword"), dict(row_id="i", role="control"), dict(row_id="j", role="control")]
    blind = [dict(row_id=r["row_id"], title="t") for r in roles]
    lab = lambda x: {"label": x, "reason": "r"}
    labels = dict(a=lab("pro"), b=lab(" PRO "), c=lab("unrelated"), d=lab("pro"), e=lab("anti"), f=lab("pro"),
                  g=lab("anti"), h=lab("unrelated"), i=lab("unrelated"), j=lab("maybe"))
    s = score_topic(blind, key, roles, labels)
    assert (s["n"], s["agree"]) == (3, 1), "pair counted once; excluded item ignored"
    assert (s["n_firm"], s["agree_firm"]) == (2, 1)
    assert s["confusion"] == Counter({("pro", "pro"): 1, ("anti", "unrelated"): 1, ("pro", "split"): 1})
    assert (s["controls_unrelated"], s["n_controls"]) == (1, 2)
    assert s["dist"][("control", "invalid")] == 1 and "h" not in s["stratum"] and "f" not in s["stratum"]
    assert s["stratum"] == dict(a="agree", b="agree", c="disagree", d="disagree", e="disagree",
                                g="other", i="control", j="control")
    picked = pick_handcheck({"t": s["stratum"]}, n=5)
    assert sorted(p[1] for p in picked[:3]) == ["c", "d", "e"] and [p[2] for p in picked[3:]] == ["other", "agree"]
    assert len(pick_handcheck({"t": s["stratum"]}, n=50)) == 8  # runs out of rows without looping forever
    assert row_label({}, "zz") == "missing"


if __name__ == "__main__":
    _selfcheck()
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
