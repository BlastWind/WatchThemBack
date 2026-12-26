"""Maryland's ballot questions since 2018, statewide and local, with the State Board of Elections' official counts: data/ballot/us-md/questions.csv, local.csv
and committees.csv.  python3 -I governments/us-md/normalize/load_ballot.py, by hand after fetch/elections.py and fetch/cris.py: the build only reads what it wrote.

The counts are the Board's file of every question by congressional district, added up. The words are the Board's own page or PDF of that year's questions. The
State's letters of 2022 and 2024 are pictures of paper: those six questions were typed out by reading, below."""
import csv, html, itertools, re, subprocess, sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

W = Path(__file__).resolve().parents[3]
RAW, OUT = W / "data/samples/22_md_elections/raw", W / "data/ballot/us-md"
NAMED = {"archive/2018/Ballot_Questions/index.html": "bq2018.html", "archive/2020/2020_county_question.pdf": "q2020_local.pdf", "archive/2020/2020_state_question.pdf": "q2020_state.pdf",  # as fetch/elections.py keeps them
         "archive/2022/2022_local_ballot_questions.pdf": "q2022_local.pdf", "archive/2024/All_Local_Questions_PG24.pdf": "q2024_local.pdf", "2026/ballot_questions.html": "quest2026.html"}
AT = "https://elections.maryland.gov/elections/"
READ = "2026-12-25"
YEARS = {  # day, file of counts, page or file of the local questions, page of the statewide ones
    "2018": ("2018-11-06", "archive/2018/election_data/Questions_State_Congressional_Districts_2018.csv", "archive/2018/Ballot_Questions/index.html", "archive/2018/Ballot_Questions/index.html"),
    "2020": ("2020-11-03", "archive/2020/election_data/Questions_State_Congressional_Districts_2020.csv", "archive/2020/2020_county_question.pdf", "archive/2020/2020_state_question.pdf"),
    "2022": ("2022-11-08", "archive/2022/election_data/GG22_AllQuestionsCongressionalBreakDown.csv", "archive/2022/2022_local_ballot_questions.pdf", "archive/2022/Linda Lamone ltr., ballot language, 8.3.2022.pdf"),
    "2024": ("2024-11-05", "archive/2024/election_data/PG24_AllQuestionsCongressionalBreakDown.csv", "archive/2024/All_Local_Questions_PG24.pdf", "archive/2024/Ballot Language Certification 2024 Question 1.pdf"),
    "2026": ("2026-11-03", "2026/election_data/GG26_AllQuestionsCongressionalBreakDown.csv", "2026/ballot_questions.html", "2026/ballot_questions.html")}
COUNTIES = dict(zip([f"{n:02d}" for n in range(1, 25)], ["Allegany County", "Anne Arundel County", "Baltimore City", "Baltimore County", "Calvert County", "Caroline County", "Carroll County", "Cecil County", "Charles County",
    "Dorchester County", "Frederick County", "Garrett County", "Harford County", "Howard County", "Kent County", "Montgomery County", "Prince George's County", "Queen Anne's County", "St. Mary's County", "Somerset County", "Talbot County",
    "Washington County", "Wicomico County", "Worcester County"]))  # the Board's own order and numbers
TYPED = {  # {(year, number): (chapter of the laws, title, words)}
    ("2022", "1"): ("Ch. 82 of 2021", "Court of Appeals and Special Appeals – Renaming", "Changes the names of Maryland’s appellate courts from the Court of Appeals to the Supreme Court of Maryland and from the Court of Special Appeals to the Appellate Court of Maryland. Under the new law, judges serving on the Court of Appeals will be justices of the Supreme Court of Maryland and the Chief Judge of the Court of Appeals will be the Chief Justice of the Supreme Court of Maryland."),
    ("2022", "2"): ("Ch. 808 of 2021", "Legislative Department – Eligibility to Serve as Senators and Delegates – Place of Abode", "Adds to the eligibility requirements to serve as a senator or a delegate to the Maryland General Assembly by requiring a person to have maintained a primary place of abode in the district that the person has been chosen to represent. Under current law, a person must have resided in the district to which the person has been elected for at least six months immediately preceding the date of the person’s election or, if the district has been established for less than six months prior to the date of election, as long as the district has been established. The new law requires, beginning January 1, 2024, a person must have both resided in and maintained a primary place of abode in the district for the same time periods as under current law."),
    ("2022", "3"): ("Ch. 809 of 2021", "Civil Jury Trials", "Authorizing the General Assembly to enact legislation that limits the right to a jury trial in a civil proceeding to those proceedings in which the amount in controversy exceeds $25,000, excluding attorney's fees if attorney's fees are recoverable in the proceeding. Under current law, the amount in controversy must exceed $15,000 before a party to a proceeding may demand a jury trial. In cases where the amount in controversy does not exceed this threshold amount, a judge, rather than a jury, determines the verdict."),
    ("2022", "4"): ("Ch. 45 of 2022", "Cannabis – Legalization of Adult Use and Possession", "Do you favor the legalization of the use of cannabis by an individual who is at least 21 years of age on or after July 1, 2023, in the State of Maryland?"),
    ("2022", "5"): ("Ch. 539 of 2022", "Circuit Court for Howard County – Judges Sitting as Orphans’ Court", "Repeals county elections of Howard County orphans’ court judges and requires the Howard County Circuit Court judges to sit as the orphans’ court for Howard County. The current law provides for the voters of Howard County to elect three orphans’ court judges. Under the amended law, a party could no longer appeal a final judgment of the Howard County Orphans Court to the Howard County Circuit Court and would instead take an appeal directly to the Court of Special Appeals."),
    ("2024", "1"): ("Ch. 245 of 2023", "Declaration of Rights – Right to Reproductive Freedom", "The proposed amendment confirms an individual’s fundamental right to reproductive freedom, including but not limited to the ability to make and effectuate decisions to prevent, continue, or end the individual’s pregnancy, and provides the State may not, directly or indirectly, deny, burden, or abridge the right unless justified by a compelling State interest achieved by the least restrictive means.")}
# {committee: (question, side, the registration's own words)}. Each form says the question and "Support" or "Oppose"; one of 2008 has no form online.
REGISTERED = {
    "4015029": ("us-md-ballot-2024-11-1", "no", "Amendment to Maryland Constitution, Declaration of Rights - Right to Reproductive Freedom. Position: Oppose"),
    "4015062": ("us-md-ballot-2024-11-1", "yes", "Declaration of Rights - Right to Reproductive Freedom. Position: Support"),
    "16020303": ("us-md-ballot-2026-11-3", "yes", "Clarifying state and federal districting standards. Position on Issue: Support"),
    "16020315": ("us-md-ballot-2026-11-3", "no", "QUESTION 3: ELECTION DISTRICTS. Position on Issue: Oppose"),
    "4015315": ("us-md-ballot-local-2024-11-05-baltimore-city-h", "no", "Decrease in the number of Council Seats. Position: Oppose. Location: Baltimore City")}
NOISE = re.compile(r"^(Date:.*|Report No.*|Page \d+ of \d+|Ballot Questions( Date:.*)?|Election: .*|Questions:\s*No|STATE BOARD OF ELECTIONS|ANNAPOLIS, MARYLAND|Ballot Questions For:.*|State\s+November.*)$")
CHOICE = re.compile(r"^(for|against)( .{0,60})?$", re.I)
KIND = re.compile(r"^\(?((proposed |local )?(charter|constitutional) amendment|(local |county )?(bond issue|ordinance|law|referendum|legislation)\b.*|local bond.*|.*referendum|general assembly.*|resolution.*|council.* (bill|resolution).*|bill.*|ch\..*|cb-.*|petition.*|question|statutory.*)( \(.*\)|\W*)$", re.I)
same = lambda s: re.sub(r"[^a-z]", "", s.lower().replace("wimcomico", "wicomico").replace("county", "").replace("maryland", ""))


def lines(path):
    """[(is a heading, words)] of a page or a PDF, with every question and county on a line of its own."""
    if path.suffix == ".pdf":
        text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True).stdout.replace("\f", "\n")
        return [(len(x) - len(x.lstrip()) > 3, re.sub(r"\s+", " ", x).strip()) for x in text.splitlines() if x.strip()]
    s = path.read_text(encoding="utf-8", errors="replace")
    s = re.sub(r'(?s)<div lang="es">.*?</div>|<(script|style).*?</\1>|<!--.*?-->', " ", s[s.index('id="bodyMain"'):])
    out = []
    for tag, inner in re.findall(r"(?s)<(h[1-6]|p|li|summary)\b[^>]*>(.*?)</\1>", s):
        for part in re.split(r"<br\s*/?>", inner) if tag in ("h3", "h4", "li", "p") else [inner]:
            words = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", part))).strip()
            if words:
                out.append((tag != "p" or not (words[-1] in ".?!:;" or len(words) > 130 or words.startswith("To ")), words))
    return out


def questions(path):
    """{(place, letter or number): (kind, title, words, {for or against: what the page says that vote does})}; the place of a statewide question is ''."""
    names, out, place, now, body = {same(c): c for c in COUNTIES.values() if c not in ("Baltimore City", "Baltimore County")}, defaultdict(lambda: ([], [], {})), "", None, False
    for heading, x in lines(path):
        if NOISE.match(x) or re.search(r"\(PDF\)$|^Non-Technical", x):
            continue
        c = "Baltimore City" if re.match(r"Baltimore City\b(,.*)?$", x) else "Baltimore County" if re.match(r"Baltimore( County)?\b(,.*)?$", x) else names.get(same(re.sub(r", Maryland.*", "", x)))
        if c and (heading or ", Maryland" in x) and (now is None or out[now][1]):
            place, now = c, None
        elif m := re.match(r"question\s+0?([A-Z]|\d)$", x, re.I):
            now, body = (place, m[1].upper()), False
        elif now and (m := re.match(r"(For|Against) the .{0,40}? ?- ?(A vote .*)", x)):
            out[now][2][m[1]], body = m[2], True
        elif now and CHOICE.match(x):
            body = True
        elif now:
            body = body or not heading
            out[now][body].append(x)
    done = {}
    for key, (heads, words, votes) in out.items():
        kinds = list(itertools.takewhile(KIND.match, heads[:-1]))
        title = heads[len(kinds):]
        title = re.sub(r"^((Charter Amendment (by|via) (act of County Council|(Local )?Petition)|Charter Resolution) ?|\([^()]*\) (?=\S))+", "", " ".join(title), flags=re.I)
        title = re.sub(r"\b(And|Of|For|The|To|In)\b(?!$)", lambda m: m[0].lower(), re.sub(r"\(\w+\)", lambda m: m[0].upper(), title.title())) if title.isupper() else title
        title = f"{kinds[0].capitalize()} {title}" if title.startswith("(") and kinds else title
        done[key] = ("; ".join(kinds), title, " ".join(words), votes)
    return done


def counts(path):
    """{(place, letter): (for, against)}"""
    out = defaultdict(lambda: [0, 0])
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        head = [h.strip() for h in next(rows)]
        county, number, first = head.index("County"), next(i for i, h in enumerate(head) if h.replace(" ", "") == "QuestionNumber"), next(i for i, h in enumerate(head) if h.lower().startswith("cong"))
        for r in rows:
            if r and r[0].strip() in ("1", "2"):
                out[COUNTIES.get(r[county].strip(), ""), r[number].strip().lstrip("0")][int(r[0]) - 1] += sum(int(x) for x in r[first:] if x.strip())
    return {k: v for k, v in out.items() if any(v)}


def held(path):
    return RAW / (NAMED.get(path) or path.rsplit("/", 1)[1])


def write(name, rows):
    with open(OUT / name, "w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def main():
    state, local, wordless, unasked = [], [], [], []
    for year, (day, counted, places, statewide) in YEARS.items():
        said, got = questions(held(places)), counts(held(counted))
        if statewide != places and (year, "1") not in TYPED:
            said |= questions(held(statewide))
        unasked += [(year, *k) for k in said if k not in got]
        for (place, n), (yes, no) in sorted(got.items()):
            result, link = "approved" if yes > no else "rejected", AT + quote(counted)
            if not place:
                law, title, words = TYPED.get((year, n)) or said[place, n][:3]
                law = law if (year, n) in TYPED else re.search(r"Ch\. ?\d+ of the \d{4}", law)[0].replace("of the", "of")
                before, _, after = words.rpartition(" now reads: ")  # 2026, question 3: the page says first that a court changed the words
                words = after
                note = "The Supreme Court of Maryland ordered these words on 2026-09-03, says the page." if before else "The words are typed from the State's scanned letter." if (year, n) in TYPED else ""
                if (year, n) == ("2024", "1"):  # the one question where we know of groups that are not loaded
                    note += " The money here is not all of it: at least two more groups opposed it, Freedom From Violence Maryland and Reproductive Trojan Horse. We loaded only groups with money to or from a campaign on this site."
                votes = said.get((place, n), ("", "", "", {}))[3]
                state.append(dict(id=f"us-md-ballot-{day[:7]}-{n}", date=day, title=title, question_text=words, explanation="", what_yes_does=votes.get("For", ""), what_no_does=votes.get("Against", ""), yes_votes=yes, no_votes=no, result=result,
                                  resolution_numbers=law, text_source=AT + quote(statewide), result_source=link, note=note, retrieved=READ))
                continue
            _, title, words, _ = said.get((place, n), ("", "", "", {}))
            if not words:
                wordless.append((year, place, n))
            local.append(dict(id=f"us-md-ballot-local-{day}-{re.sub(r'[^a-z]+', '-', place.lower().replace(chr(39), ''))}-{n.lower()}", date=day, place=place, title=title or f"Question {n}", question_text=words, yes_votes=yes, no_votes=no, result=result, official="yes", url=AT + quote(places)))
    write("questions.csv", state)
    write("local.csv", local)
    with open(OUT / "committees.csv", encoding="utf-8", newline="") as f:
        groups = list(csv.DictReader(f))
    ids, here = {q["id"] for q in state}, {q["id"] for q in local}
    for g in groups:
        q, side, words = REGISTERED.get(g["code"], ("", "", ""))
        assert not q or q in ids | here, q
        if q:
            g |= dict(question_id=q if q in ids else "", local_question=next((f"{x['place']}: {x['title']}" for x in local if x["id"] == q), ""), side=side, basis="its own registration names the question and its position", quote=words)
    write("committees.csv", groups)
    (OUT / "local_match").mkdir(exist_ok=True)
    write("local_match/matches.csv", [dict(code=c, question_id=q, basis="its own registration") for c, (q, _, _) in REGISTERED.items() if q in here])
    print(len(state), "statewide,", len(local), "local;", "no words found for", wordless, "; words with no count", unasked)
    return state, local


if __name__ == "__main__":
    main()
