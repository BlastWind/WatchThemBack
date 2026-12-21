"""One pipeline for every model-made judgment (plan.md, "Reorganisation, 2026-12-19"):
propose -> one or two blind raters -> agreements applied -> disagreements to the user -> a sample hand-checked.

A run is described by a spec (JSON), kept with its results so the run can be repeated and disputed:
  name        the run's name
  input       CSV of the items to judge, relative to the repo root
  id          the column that names an item
  show        the columns a rater sees (nothing else of the input is shown)
  known       optional CSV of items already decided by the user, same columns plus the answer fields; they are
              mixed in unmarked as a blind test and scored, never applied
  prompt      the rater instructions (markdown; the part after a line '---' is what the rater gets). Placeholders:
              {root}, {batch_file}, {out_file}, {helper_dir}
  raters      1 or 2 (ask the user which, AGENTS.md)
  batches     how many batches each rater's items are split into
  fields      {field: [allowed values]} the rater must fill; "" allowed only if listed
  agree_on    the fields that must match for two raters to agree
  free        free-text fields the rater also writes (for example reason)
  out         the run's folder, relative to the repo root
Items get neutral ids (i0001 ...) so a rater cannot tell a blind-test item; the key is out/work/key.csv.

Usage: python3 -I raters/raters.py prep|final <spec.json> <repo root>
  prep   writes out/work/batch_NN.csv and one filled prompt per rater and batch (out/work/prompt_rN_bNN.md)
  final  checks every rater file (out/rater_N/batch_NN.csv), writes out/agreed.csv, out/disagreements.csv
         (empty column for the user), out/blind_test.csv, out/handcheck.csv (a sample of the agreed items with an
         empty column for the user's own judgment) and out/summary.json
"""
import csv, json, random, sys
from collections import Counter
from pathlib import Path

SEED = 20261219


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(p, cols, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def load_spec(path, root):
    spec = json.loads(Path(path).read_text())
    for k in ("name", "input", "id", "show", "prompt", "raters", "batches", "fields", "agree_on", "out"):
        assert k in spec, f"spec lacks {k}"
    assert spec["raters"] in (1, 2) and set(spec["agree_on"]) <= set(spec["fields"])
    spec["_root"] = Path(root).resolve()
    return spec


def prep(spec):
    root, out = spec["_root"], spec["_root"] / spec["out"]
    items = [dict(r, _part="to judge") for r in read(root / spec["input"])]
    if spec.get("known"):
        items += [dict(r, _part="blind test") for r in read(root / spec["known"])]
    random.Random(SEED).shuffle(items)
    for n, r in enumerate(items, 1):
        r["item"] = f"i{n:04d}"
    write(out / "work/key.csv", ["item", spec["id"], "_part"] + list(spec["fields"]),
          [dict(r, **{f: r.get(f, "") for f in spec["fields"]}) for r in items])
    size = -(-len(items) // spec["batches"])
    text = Path(root / spec["prompt"]).read_text().split("\n---\n", 1)[1]
    for b in range(spec["batches"]):
        part = items[b * size:(b + 1) * size]
        bf = out / f"work/batch_{b + 1:02d}.csv"
        write(bf, ["item"] + spec["show"], part)
        for n in range(1, spec["raters"] + 1):
            fill = {"{root}": str(root), "{batch_file}": str(bf),
                    "{out_file}": str(out / f"rater_{n}/batch_{b + 1:02d}.csv"),
                    "{helper_dir}": str(out / f"work/helper_r{n}_b{b + 1:02d}")}
            t = text
            for k, v in fill.items():
                t = t.replace(k, v)
            (out / f"work/prompt_r{n}_b{b + 1:02d}.md").write_text(t)
    print(f"{spec['name']}: {len(items)} items in {spec['batches']} batches, {spec['raters']} rater(s)")


def final(spec):
    root, out = spec["_root"], spec["_root"] / spec["out"]
    key = {r["item"]: r for r in read(out / "work/key.csv")}
    cols = list(spec["fields"]) + spec.get("free", [])
    got = {n: {} for n in range(1, spec["raters"] + 1)}
    for b in range(spec["batches"]):
        batch = {r["item"] for r in read(out / f"work/batch_{b + 1:02d}.csv")}
        for n in got:
            rows = read(out / f"rater_{n}/batch_{b + 1:02d}.csv")
            assert len(rows) == len(batch) == len({r["item"] for r in rows}) and \
                {r["item"] for r in rows} == batch, f"rater {n} batch {b + 1}: items missing, extra or twice"
            for r in rows:
                for f, allowed in spec["fields"].items():
                    assert r[f] in allowed, f"rater {n}, {r['item']}: {f}={r[f]!r} not in {allowed}"
                got[n][r["item"]] = {c: r.get(c, "") for c in cols}
    agreed, split, test = [], [], Counter()
    for item, k in key.items():
        calls = [got[n][item] for n in got]
        same = all(tuple(c[f] for f in spec["agree_on"]) == tuple(calls[0][f] for f in spec["agree_on"]) for c in calls)
        row = {spec["id"]: k[spec["id"]], "item": item}
        for n, c in zip(got, calls):
            row.update({f"r{n}_{f}": c[f] for f in cols})
        if k["_part"] == "blind test":
            answer = tuple(k[f] for f in spec["agree_on"])
            test[("agreed" if same else "split", "right" if same and answer == tuple(calls[0][f] for f in spec["agree_on"]) else
                  "wrong" if same else "-")] += 1
            continue
        if same:
            agreed.append(dict(row, **{f: calls[0][f] for f in spec["agree_on"]}))
        else:
            split.append(dict(row, your_ruling=""))
    rcols = [f"r{n}_{f}" for n in got for f in cols]
    write(out / "agreed.csv", [spec["id"], "item"] + spec["agree_on"] + rcols, agreed)
    write(out / "disagreements.csv", [spec["id"], "item"] + rcols + ["your_ruling"], split)
    write(out / "blind_test.csv", ["raters", "against the user's answer", "items"],
          [{"raters": a, "against the user's answer": b, "items": n} for (a, b), n in sorted(test.items())])
    sample = random.Random(SEED).sample(agreed, min(30, len(agreed)))
    write(out / "handcheck.csv", [spec["id"], "item"] + spec["agree_on"] + rcols + ["your_judgment (right / wrong)"], sample)
    summary = {"name": spec["name"], "items": len(agreed) + len(split), "agreed": len(agreed), "disagreed": len(split),
               "agreed_by_value": dict(Counter(" / ".join(r[f] for f in spec["agree_on"]) for r in agreed)),
               "blind_test": {f"{a}, {b}": n for (a, b), n in test.items()}}
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def _self_check():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        write(d / "in.csv", ["pair", "x"], [{"pair": "P1", "x": "a"}, {"pair": "P2", "x": "b"}])
        write(d / "known.csv", ["pair", "x", "v"], [{"pair": "K1", "x": "c", "v": "yes"}])
        (d / "p.md").write_text("head\n---\nread {batch_file}, write {out_file}\n")
        spec = {"name": "t", "input": "in.csv", "known": "known.csv", "id": "pair", "show": ["x"], "prompt": "p.md",
                "raters": 2, "batches": 1, "fields": {"v": ["yes", "no"]}, "agree_on": ["v"], "free": ["reason"], "out": "o"}
        (d / "s.json").write_text(json.dumps(spec))
        s = load_spec(d / "s.json", d)
        prep(s)
        key = {r["pair"]: r["item"] for r in read(d / "o/work/key.csv")}
        assert "pair" not in read(d / "o/work/batch_01.csv")[0]  # the rater sees neutral ids, not the input's ids
        for n, vals in ((1, {"P1": "yes", "P2": "no", "K1": "yes"}), (2, {"P1": "yes", "P2": "yes", "K1": "yes"})):
            write(d / f"o/rater_{n}/batch_01.csv", ["item", "v", "reason"],
                  [{"item": key[p], "v": v, "reason": "r"} for p, v in vals.items()])
        final(s)
        assert [r["pair"] for r in read(d / "o/agreed.csv")] == ["P1"]
        assert [r["pair"] for r in read(d / "o/disagreements.csv")] == ["P2"]
        assert json.loads((d / "o/summary.json").read_text())["blind_test"] == {"agreed, right": 1}


if __name__ == "__main__":
    if sys.argv[1] == "selfcheck":
        _self_check()
        print("raters.py self-check passes")
    else:
        {"prep": prep, "final": final}[sys.argv[1]](load_spec(sys.argv[2], sys.argv[3]))
