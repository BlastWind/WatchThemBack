"""Pack a government's small page files into few: 12,000 files become about 1,100 (Cloudflare serves at most 20,000 in one version, all governments together).

One file for each donor, bill or person is easy to build and check, so the build steps keep writing those. This last step
puts them into packs, and only the packs are deployed and read by the page (app/src/v3pack.ts, v3lib.ts `entry`):
  static/data/<id>/pack/index.json          {folder: {n: number of packs, own: [ids kept as a file of their own]}}
  static/data/<id>/pack/<folder>/<slot>.json   {id: what <folder>/<id>.json held}; slot = FNV-1a of the id, modulo n
  static/data/<id>/pack/<folder>/own/<id>.json   anything larger than a pack, so its neighbours do not carry it
The page works out the slot from the id, so no list of ids is ever downloaded.
Run: python3 -I build/pack.py us-va          pack one government (build_v3.py does this last)
     python3 -I build/pack.py --archives <folder>   pack every government and write what `npm run publish-data` uploads:
       data.tar.gz (what the site is deployed with) and data-<id>.tar.gz (one government's files unpacked, for readers)"""
import json, math, shutil, sys, tarfile
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "app/static/data"
FOLDERS = ("network/node", "network/pay", "funder", "v3/bill", "money", "topic", "v2/member", "v3/budget", "v3/final", "v3/said")
SIZE = 120_000  # bytes in a pack, before compression: about 10 kB sent for one click


def slot(id_, n):
    h = 2166136261
    for b in id_.encode():
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h % n


assert [slot(i, 256) for i in ("funder-af132f4efa", "HB1", "é")] == [slot(i, 1 << 32) % 256 for i in ("funder-af132f4efa", "HB1", "é")] and slot("a", 1 << 32) == 0xE40C292C


def pack(gov):
    root, out, index = DATA / gov, DATA / gov / "pack", {}
    shutil.rmtree(out, ignore_errors=True)
    for folder in FOLDERS:
        texts = {f.stem: f.read_text(encoding="utf-8") for f in sorted((root / folder).glob("*.json"))}
        if not texts:
            continue
        to = out / folder.replace("/", "-")
        (to / "own").mkdir(parents=True)
        own = [i for i, t in texts.items() if len(t.encode()) > SIZE]
        rest = {i: t for i, t in texts.items() if i not in own}
        n = 2 ** max(0, math.ceil(math.log2(max(1, sum(len(t.encode()) for t in rest.values())) / SIZE)))
        slots = [[] for _ in range(n)]
        for i, t in rest.items():
            slots[slot(i, n)].append(f"{json.dumps(i)}:{t}")
        for k, xs in enumerate(slots):
            (to / f"{k}.json").write_text("{" + ",".join(xs) + "}", encoding="utf-8")
        for i in own:
            (to / "own" / f"{i}.json").write_text(texts[i], encoding="utf-8")
        index[folder] = {"n": n, "own": own}
    out.mkdir(exist_ok=True)
    (out / "index.json").write_text(json.dumps(index, separators=(",", ":")), encoding="utf-8")
    return index


def archives(to):
    """Written with tarfile, not macOS's tar, which adds a hidden file beside each one. static/data/<id>/member is read by no page."""
    govs = [g["id"] for g in json.loads((DATA.parent / "governments.json").read_text())["governments"]]

    def keep(*out):
        def one(t):
            if any(t.name == o or t.name.startswith(o + "/") for o in out) or Path(t.name).name.startswith("."):
                return None
            t.uid, t.gid, t.uname, t.gname = 0, 0, "", ""  # not whose computer built it
            return t
        return one

    with tarfile.open(to / "data.tar.gz", "w:gz") as site:
        for g in govs:
            pack(g)
            site.add(DATA / g, f"data/{g}", filter=keep(*(f"data/{g}/{f}" for f in ("member", *FOLDERS))))
            with tarfile.open(to / f"data-{g}.tar.gz", "w:gz") as one:
                one.add(DATA / g, g, filter=keep(f"{g}/member", f"{g}/pack"))


if __name__ == "__main__":
    if sys.argv[1] == "--archives":
        archives(Path(sys.argv[2]))
    else:
        for gov in sys.argv[1:]:
            index = pack(gov)
            print(gov, {f: (x["n"], len(x["own"])) for f, x in index.items()}, sum(1 for f in (DATA / gov / "pack").rglob("*.json")), "files")
