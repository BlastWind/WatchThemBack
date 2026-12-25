"""Download the Code of Virginia, one CSV for each title, from the state's own online law library.

Usage: python3 -I governments/us-va/fetch/law_fetch.py
One file every 10 seconds, as the site's robots.txt asks; generic client name. Files already on disk are not fetched
again. Sources and terms: data/samples/13_code_of_virginia/SOURCES.md. Read by governments/us-va/normalize/load_law.py.
"""
import re, time, urllib.request
from pathlib import Path

W = Path(__file__).resolve().parents[3]  # governments/<id>/<stage>/ -> the repository
OUT = W / "data/samples/13_code_of_virginia/raw"
SITE = "https://law.lis.virginia.gov"


def get(path):
    with urllib.request.urlopen(urllib.request.Request(SITE + path, headers={"User-Agent": "research-client"}), timeout=300) as r:
        return r.read()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    titles = sorted(set(re.findall(r"/CSV/(CoVTitle_[\w.]+\.csv)", get("/law-library/").decode("utf-8"))))
    assert len(titles) >= 60, titles
    for name in titles:
        if (OUT / name).exists():
            continue
        time.sleep(10)
        body = get("/CSV/" + name)
        part = OUT / (name + ".part")  # a download cut short never looks finished
        part.write_bytes(body)
        part.rename(OUT / name)
        print(name, len(body), flush=True)


if __name__ == "__main__":
    main()
