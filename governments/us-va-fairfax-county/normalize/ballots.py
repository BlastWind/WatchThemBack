"""Everyone on a ballot for the offices this report covers since November 2019, read from the official results. No table is written here.

November 2019 is typed from the county's PDF, a grid with the names split over lines (test_fairfax.py finds each total again in the file). Later
elections are read from the county's PDFs, and the three offices the county shares with the City of Fairfax from the state's file, which has both
places' votes. The county's PDFs mark no winner: the winner is who had the most votes, as many as the ballot says to vote for."""
import json, re, subprocess, sys
from pathlib import Path

W = Path(__file__).resolve().parents[3]
PDF = W / "data/samples/31_fairfax_election_results"
STATE = W / "data/samples/11_results/raw"
STATE_PAGE = "https://enr.elections.virginia.gov/results/public/virginia/elections/"
SHARED = ("Commonwealth's Attorney", "Sheriff", "Clerk of the Circuit Court")
BOARD, SCHOOL, SOIL = "Supervisor", "School Board Member", "Soil and Water Conservation Director"
VOTE_FOR = {("2019-11", SCHOOL, ""): 3, ("2019-11", SOIL, ""): 3}
# office, district, [(name on the ballot, votes in the county)]
IN_2019 = [
    ("Commonwealth's Attorney", "", [("Steve T. Descano", 180875), ("Jonathan L. Fahey", 113949)]),
    ("Sheriff", "", [("Stacey Ann Kincaid", 218904), ("Christopher F. DeCarlo", 57315)]),
    ("Chairman", "", [("Joseph F. Galdo", 97608), ("Jeffrey C. McKay", 195342)]),
    (BOARD, "Braddock", [("S. Jason Remer", 11441), ("James R. Walkinshaw", 20480), ("Carey Chet Campbell", 2006)]),
    (BOARD, "Hunter Mill", [("Walter L. Alcorn", 30282)]),
    (BOARD, "Dranesville", [("Ed R. Martin, Jr.", 12298), ("John W. Foust", 23468)]),
    (BOARD, "Franconia", [("Rodney L. Lusk", 22739)]),
    (BOARD, "Mason", [("Gary N. Aiken", 9204), ("Penelope A. \"Penny\" Gross", 16459)]),
    (BOARD, "Mount Vernon", [("Daniel G. \"Dan\" Storck", 26570)]),
    (BOARD, "Providence", [("Eric Anthony Jones", 8750), ("Dalia A. Palchik", 20901)]),
    (BOARD, "Springfield", [("Patrick S. \"Pat\" Herrity", 20389), ("Linda D. Sperling", 19950)]),
    (BOARD, "Sully", [("Srilekha R. Palle", 13070), ("Kathy L. Smith", 22270)]),
    (SCHOOL, "", [("Abrar E. Omeish", 161258), ("Karen A. Keys-Gamarra", 179258), ("Rachna Sizemore Heizer", 156397), ("Cheryl A. Buford", 112108), ("Vinson Xavier Palathingal", 86751), ("Priscilla M. DeStefano", 108708)]),
    (SCHOOL, "Braddock", [("Zia A. Tompkins", 10779), ("Megan O. McLaughlin", 23004)]),
    (SCHOOL, "Hunter Mill", [("Melanie K. Meren", 25401), ("Laura Ramirez Drain", 10830)]),
    (SCHOOL, "Dranesville", [("Elaine V. Tholen", 20689), ("Ardavan Mobasheri", 1876), ("Anastasia S. Karloutsos", 12616)]),
    (SCHOOL, "Franconia", [("Tamara J. Derenak Kaufax", 22465)]),
    (SCHOOL, "Mason", [("Ricardy J. Anderson", 17597), ("Tom L. Pafford", 4921)]),
    (SCHOOL, "Mount Vernon", [("Karen L. Corbett Sanders", 20021), ("Steven D. Mosley", 9723), ("Pamela C. Ononiwu", 2000)]),
    (SCHOOL, "Providence", [("Karl V. Frisch", 18518), ("Andrea L. \"Andi\" Bayer", 11004)]),
    (SCHOOL, "Springfield", [("Laura Jane H. Cohen", 19910), ("R. Kyle McDaniel", 2898), ("Elizabeth L. Schultz", 16517)]),
    (SCHOOL, "Sully", [("Stella G. Pekarsky", 20355), ("Tom A. Wilson", 14383)]),
    (SOIL, "", [("Gerald Owen \"Jerry\" Peters, Jr.", 164607), ("Chris E. Koerner", 155938), ("Edward F. McGovern", 87059), ("Christopher A. Bowen", 86048), ("C. Jane Dudik", 89466), ("Monica A. Billger", 170632), ("Jonah E. \"Jet\" Thomas", 19672)]),
]
CONTEST = re.compile(r"^ *((?:Chairman Board|Member Board of Sup|Member School Board|Soil and Water)[^\n]*)\n *Vote For (\d)(.*?)Contest Totals", re.M | re.S)
KIND = {"2023-06-20": "Democratic primary", "2023-11-07": "general", "2025-12-09": "special", "2026-03-03": "special"}


def text_of(day):
    return subprocess.run(["pdftotext", "-layout", str(PDF / f"raw/{day}.pdf"), "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace").replace("\f", "\n")


def seat(heading, day):
    if heading.startswith("Chairman"):
        return "Chairman", ""
    office = SOIL if heading.startswith("Soil") else SCHOOL if "School" in heading else BOARD
    where = re.search(r"(\w+(?: \w+)?) District$", heading.replace("Supervisors ", "Supervisors  ").replace("Board ", "Board  "))
    if office == SCHOOL and day == "2026-03-03":  # the contest is headed only "Member School Board"; the index says whose seat
        return office, "Braddock"
    return office, "" if office == SOIL or not where else where[1]


def contests():
    """(cycle, kind, office, district, how many win, [(name, votes or None)], source) for each contest."""
    where = {r["date"]: r["address"] for r in __import__("csv").DictReader(open(PDF / "results.csv", encoding="utf-8"))}
    for office, district, people in IN_2019:  # the county's file has only the county's votes for the three shared offices, so no number is shown
        yield "2019-11", "general", office, district, VOTE_FOR.get(("2019-11", office, district), 1), [(n, v) for n, v in people], where["2019-11-05"]
    for day, kind in KIND.items():
        seen = set()
        for heading, n, body in CONTEST.findall(text_of(day)):
            key = seat(heading.strip(), day)
            if key in seen:  # the summary comes first; the same contests follow by precinct
                continue
            seen.add(key)
            people = [(name, int(v.replace(",", ""))) for name, v in re.findall(r"^ *([A-Z][^\n]*?) {3,}([\d,]+)(?= )", body, re.M) if not re.match(r"Write-In|Total Votes|Not Assigned|Overvotes|Undervotes", name)]
            yield day[:7], kind, *key, int(n), people, where[day]
    for file, cycle, kind in (("2023DEMPRI", "2023-06", "Democratic primary"), ("2023-Nov-Gen", "2023-11", "general")):
        data = json.loads((STATE / f"{file}.json").read_text(encoding="utf-8"))
        en = lambda x: next(t["text"] for t in x if t["languageId"] == "en")
        for b in data["ballotItems"]:
            m = re.fullmatch(r"(Commonwealth's Attorney|Sheriff|Clerk of Court) \(Fairfax City, Fairfax County\)", en(b["name"]))
            if m:
                office = "Clerk of the Circuit Court" if m[1].startswith("Clerk") else m[1]
                yield cycle, kind, office, "", 1, [(en(o["name"]), o["voteCount"]) for o in b["summaryResults"]["ballotOptions"] if "rite-in" not in en(o["name"]).lower()], STATE_PAGE + data["election"]["id"]


def runs():
    """One row for each candidate in each contest."""
    out = []
    for cycle, kind, office, district, n, people, source in contests():
        top = {name for name, _ in sorted(people, key=lambda p: -p[1])[:n]}
        for name, votes in people:
            what = {"general": "", "special": " the special election"}.get(kind, f" the {kind}")
            county_only = cycle == "2019-11" and office in SHARED
            out.append({"cycle": cycle, "kind": "primary" if "primary" in kind else kind, "office": office, "district": district, "name": name, "votes": None if county_only else votes,
                        "result": ("won" if name in top else "lost") + what, "source": source})
    return out


if __name__ == "__main__":
    rows = runs()
    print(len(rows), "runs;", len({r["name"] for r in rows}), "names")
    for r in rows:
        if r["cycle"] != "2019-11":
            print(r["cycle"], r["kind"], r["office"], r["district"], "|", r["name"], r["votes"], r["result"])
