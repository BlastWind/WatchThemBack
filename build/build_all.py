"""Build one government, every step in order: python3 -I build/build_all.py <government> [first step to run]

A step the government has no loader for is skipped, and the pages that need it say so. It stops at the first step that fails. The checks run
last; `npm run publish-data` is for a build they all pass. A step named after the government starts from there, the data of the steps before
it being in place: python3 -I build/build_all.py us-va build_network"""
import subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import government as G  # noqa: E402

OWN = f"governments/{G.ID}/normalize/"
MONEY = OWN + "load_money.py"  # not run by itself: the money steps read the filings through it
STEPS = [  # (script, its arguments, the government's file it needs)
    (OWN + "load_votes.py", [], None),
    ("build/build_issues.py", [], None),
    ("build/build_money.py", [], MONEY),
    (OWN + "load_elections.py", [], OWN + "load_elections.py"),
    ("build/build_network.py", ["--keep-ids"], MONEY),
    (OWN + "load_law.py", [], OWN + "load_law.py"),
    ("build/build_news.py", ["build"], None),
    ("build/build_evidence.py", [], None),
    ("build/build_v2.py", [], None),
    ("build/build_v3.py", [], None),  # packs the pages last
]
CHECKS = [("build/test_app.py", None), ("build/test_money.py", MONEY), ("build/test_network.py", MONEY), *((str(p.relative_to(G.W)), None) for p in sorted(G.HOME.glob("test_*.py")))]


def run(script, args=(), **how):
    return subprocess.run([sys.executable, "-I", script, *args, G.ID], cwd=G.W, **how)


def main(start):
    names = [Path(s).stem for s, *_ in STEPS]
    assert not start or start in names, f"no step called {start}: {', '.join(names)}"
    for script, args, needs in STEPS[names.index(start) if start else 0:]:
        if needs and not (G.W / needs).exists():
            print(f"-- {script}: skipped, there is no {needs}", flush=True)
            continue
        print(f"== {script}", flush=True)
        t = time.time()
        if run(script, args).returncode:
            raise SystemExit(f"stopped: {script} failed. Mend it, then: python3 -I build/build_all.py {G.ID} {Path(script).stem}")
        print(f"   {time.time() - t:.0f} s", flush=True)
    due = [c for c, needs in CHECKS if not needs or (G.W / needs).exists()]
    with ThreadPoolExecutor(4) as pool:  # they only read
        done = list(pool.map(lambda c: run(c, capture_output=True, text=True), due))
    for c, r in zip(due, done):
        print(f"{'passed' if not r.returncode else 'FAILED'}  {c}", "" if not r.returncode else "\n" + r.stderr[-1500:])
    raise SystemExit(any(r.returncode for r in done))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
