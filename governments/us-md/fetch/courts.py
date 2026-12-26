"""Who sits on Maryland's elected courts, and since when: the Maryland Manual's page of each court and of each judge it links to.
python3 -I governments/us-md/fetch/courts.py. The Judiciary's own site, mdcourts.gov, answers a program with a CAPTCHA: refused, 2026-12-25."""
import concurrent.futures as cf, re, sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import pace  # noqa: E402

RAW = Path(__file__).resolve().parents[3] / "data/samples/26_md_courts/raw"
AT = "https://msa.maryland.gov"
FORMER = "/msa/mdmanual/08conoff/gov/staff/former/html/msa15447.html"  # when Eric Luedtke left the House
COURTS = ["/msa/mdmanual/29ap/html/ap.html", "/msa/mdmanual/30sp/html/sp.html", "/msa/mdmanual/31cc/html/ccname.html"]
MSA = pace.Site()


def keep(path):
    to = RAW / path.strip("/").replace("/", "_")
    if not to.exists():
        to.write_bytes(MSA.ask(AT + path) or b"")
    return to.read_text(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    found = {u for c in COURTS for u in re.findall(r'href="(/msa/mdmanual/(?:29ap|30sp|31cc)/[^"#]+\.html)"', keep(c))} - set(COURTS)
    with cf.ThreadPoolExecutor(pace.MOST) as pool:
        list(pool.map(keep, sorted(found)))
    if not (RAW / "former_msa15447.html").exists():
        (RAW / "former_msa15447.html").write_bytes(MSA.ask(AT + FORMER) or b"")
    print(len(found), "pages linked from the three courts' pages;", MSA.speed())
