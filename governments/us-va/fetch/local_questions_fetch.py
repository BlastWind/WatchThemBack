"""Local ballot questions, words and results, from the Department of Elections results site (enr.elections.virginia.gov), 2023 on.

Usage: python3 -I governments/us-va/fetch/local_questions_fetch.py <folder to keep what was read>
The statewide file of an election leaves local questions out; each county's and city's own file has them. One request a second; a file already read is not
asked for again. Writes data/ballot/us-va/local.csv: one row per question and place. Primaries have no questions and are skipped."""
import csv, json, re, sys, time, urllib.error, urllib.request
from pathlib import Path

W = Path(__file__).resolve().parents[3]
API = "https://enr.elections.virginia.gov/results/public/api"
SITE = "https://enr.elections.virginia.gov/results/public"
COLUMNS = ["id", "date", "place", "title", "question_text", "yes_votes", "no_votes", "result", "official", "url"]


def english(texts):
    text = next((t["text"] or "" for t in texts or [] if t["languageId"] == "en"), "")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).replace("\xa0", " ").strip()


def get(path):
    for wait in (5, 30, None):
        time.sleep(1)
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{API}/{path}", headers={"User-Agent": "research-client"}), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None  # this place had no part in that election
            if wait is None:
                raise
        except (urllib.error.URLError, TimeoutError):
            if wait is None:
                raise
        time.sleep(wait)


def questions(data):
    """[(title, words, yes, no)] of one place's file; only what asks yes or no."""
    out = []
    for x in data["ballotItems"]:
        words = english(x.get("referendum"))
        votes = {english(o["name"]).lower(): o["voteCount"] for o in x["summaryResults"]["ballotOptions"]}
        if words:
            out.append([english(x["name"]), words, votes.get("yes"), votes.get("no"), sorted(votes)])
    return out


assert english([{"languageId": "en", "text": "<p>Shall\u00a0it?</p>"}]) == "Shall it?"


def main():
    keep = Path(sys.argv[1])
    keep.mkdir(parents=True, exist_ok=True)
    top, rows = get("jurisdictions/virginia"), []
    for e in top["elections"]:
        name = e["publicElectionId"]
        if re.search(r"primary|PRI$", name, re.I):
            continue
        voted = {x["jurisdictionId"].lower() for x in get(f"elections/virginia/{name}/localities")}
        for place in (p for p in top["childLocalities"] if p["id"].lower() in voted):
            kept = keep / f"{name}.{place['shortName']}.json"
            if not kept.exists():
                d = get(f"elections/{place['shortName']}/{name}/data")
                kept.write_text(json.dumps({"official": d["election"].get("isOfficialResults"), "questions": questions(d)} if d else None))
                print(name, place["shortName"], len(json.loads(kept.read_text())["questions"]) if d else "-", flush=True)
            d = json.loads(kept.read_text())
            for n, (title, words, yes, no, options) in enumerate(d["questions"] if d else [], 1):
                if "constitutional amendment" in title.lower():
                    continue  # statewide: in questions.csv
                rows.append({"id": f"us-va-ballot-local-{e['electionDate']}-{place['shortName']}-{n}", "date": e["electionDate"], "place": english(place["name"]).title(), "title": title, "question_text": words, "yes_votes": yes, "no_votes": no,
                             "result": "" if yes is None or no is None else "approved" if yes > no else "rejected", "official": "yes" if d["official"] else "no", "url": f"{SITE}/{place['shortName']}/elections/{name}"})
    with open(W / "data/ballot/us-va/local.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["id"]))
    print(len(rows), "questions; without a yes and a no:", [r["id"] for r in rows if not r["result"]])


if __name__ == "__main__":
    main()
