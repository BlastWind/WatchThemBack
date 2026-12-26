"""The General Assembly's own portrait of everyone who sat since 2023: data/photos/us-md/<the site's id of the member>.jpg, the newest session that has one.
python3 -I governments/us-md/fetch/portraits.py. The pictures belong to the State and stay out of git; data/samples/24_md_votes/portraits.csv says where each is from."""
import concurrent.futures as cf, csv, sqlite3, sys
from pathlib import Path
from urllib.parse import quote

W = Path(__file__).resolve().parents[3]
sys.path.append(str(Path(__file__).parent))
import pace  # noqa: E402

OUT, MGA = W / "data/photos/us-md", pace.Site()
SESSIONS = ("2027RS", "2026RS", "2025RS", "2024RS", "2023RS")


def file(slug):  # as load_votes.py writes the member's id
    return slug.replace(" ", "-") + ".jpg"


def one(slug):
    for s in SESSIONS if not (OUT / file(slug)).exists() else ():
        url = f"https://mgaleg.maryland.gov/{s}/images/{quote(slug)}.jpg"
        body = MGA.ask(url)
        if body and body[:3] == b"\xff\xd8\xff":  # the site answers a missing picture with a page
            (OUT / file(slug)).write_bytes(body)
            return {"member": slug, "session": s, "url": url, "retrieved": "2026-12-25"}
    return None if (OUT / file(slug)).exists() else {"member": slug, "session": "none", "url": "", "retrieved": "2026-12-25"}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    slugs = [r[0] for r in sqlite3.connect(f"file:{W / 'app/us-md.db'}?mode=ro", uri=True).execute("SELECT source_id FROM member ORDER BY 1")]
    log = W / "data/samples/24_md_votes/portraits.csv"
    held = {r["member"]: r for r in csv.DictReader(open(log, encoding="utf-8"))} if log.exists() else {}
    with cf.ThreadPoolExecutor(pace.MOST) as pool:
        held |= {r["member"]: r for r in pool.map(one, slugs) if r}
    with open(log, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["member", "session", "url", "retrieved"], lineterminator="\n")
        w.writeheader(), w.writerows(held[k] for k in sorted(held))
    print(len(slugs), "members;", sum(r["session"] != "none" for r in held.values()), "portraits; none for", [k for k, r in held.items() if r["session"] == "none"], MGA.speed())
