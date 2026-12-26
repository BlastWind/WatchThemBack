"""The industry of a donor no other method labelled, from the type of business stated for it in the filings themselves.

For a government whose campaigns must state a donor's type of business; its load_money.py gives them (stated_business). Phrases such as "PAC" or "corporation" say nothing and are left out.
A donor is labelled only when at least SHARE of the phrases that do say something name one industry. A rule, not a model.

    python3 -I raters/declared_business.py <government>

Writes industry/<run>/ in the government's money folder:declared.csv, and check.csv: the same rule tried on donors that already have a label.
"""
import collections, csv, re, sqlite3, sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(W / "build")]
import government as G  # noqa: E402
sys.path[:0] = [str(G.HOME / "normalize")]
import load_money  # noqa: E402

I = G.data("money") / "industry"
D = I / (sys.argv[1] if len(sys.argv) > 1 else "declared_2026-12-24")
SHARE = .75
WORDS = {
    "party-candidate": r"candidate|campaign (committee|account|fund)|political (campaign|party|club)|party committee|(democrat\w*|republican|gop) (party|committee|club|women\w*|pac|campaign|organization)|women'?s club|local party|leadership (pac|committee)|\b(delegate|senator|senate)\b",
    "labour-unions": r"\blabou?r (union|organi[sz]ation|pac)|\btrade union|\bunions?\b(?! (bank|station))|^labor$",
    "health": r"health|biotech|medic(al|ine)(?! (marijuana|cannabis))|dent(al|ist)|physician|doctor|hospital(?!ity)|pharma|optometr|nurs(e|ing)|chiropract|eye care|orthodont|assisted living|surg(eon|ery)|therap|clinic",
    "finance-insurance": r"insur|bank|financ|lend(ing|er)|\bloans?\b|credit union|accounting|accountant|\bcpa\b|invest(ment|or)(?!.*real estate)|private equity|venture capital|mortgage|title company",
    "real-estate": r"real estate|realt(y|or)|property (manag|develop|rental)|rental/property|apartment|land develop|home ?build|\bhousing\b|self storage",
    "construction": r"construct|contractor(?!s? (for|to) (the )?gov)|engineer|concrete|paving|roofing|plumb|\bhvac\b|architect|building materials|electrical contract|excavat|asphalt",
    "law-lobbying": r"\blaw\b(?! enforce)|law ?(firm|office)|attorney(?!s? gener)|\blegal\b|lawyer|lobby|government (relations|affairs)|consult(?!.*(it|tech|engineer))|public (relations|affairs)",
    "alcohol": r"\b(beer|wines?|winery|vineyard|brewery|brewing|distiller\w*|spirits|alcohol\w*|beverages?)\b",
    "tobacco-cannabis": r"tobacco|cigar|cannabis|marijuana|\bhemp\b|\bvap(e|ing)\b",
    "technology-media": r"(?<!bio)technolog|software|telecom|^it$|\bit (business|consult\w*|services?|company|firm|solutions)\b|computer|internet|broadband|cable|\bmedia\b|newspaper|broadcast|data cent|wireless|advertis|publishing|communications",
    "transport-automotive": r"transport|automo|\bauto\b|\bcars?\b|car wash|truck|towing|shipping|airline|aviation|railroad|logistics|taxi|\bmoving\b|freight|motorcycle",
    "defense-contracting": r"\bdefen[sc]e\b(?! attorney)|government contract|shipbuild|aerospace|military",
    "energy-utilities-environment": r"\benergy\b|electric (util|coop|power)|^electric$|electricity|utilit(y|ies)|natural gas|\bcoal\b|solar|\bwind\b|petroleum|\boil\b|propane|waste|recycl|environment|conservation|power company|uranium",
    "manufacturing": r"manufactur|\bmining\b(?!.*coal)|steel|chemical|paper (mill|products)|packaging|furniture|quarr|aggregates|textile",
    "agriculture-food": r"agricult|farm(?! bureau ins)|forestr|logging|lumber|timber|seafood|poultry|dairy|livestock|food (prod|process)|nursery",
    "retail-hospitality": r"\bretail|restaurant|hotel|hospitality|lodging|tourism|convenience store|grocer|supermarket|gas station|food service|catering|amusement park",
    "gambling": r"gaming|gambl|casino|skill game|lottery|bingo|horse rac|sports bett|racing",
    "guns": r"\bguns?\b|firearm|second amendment|\brifle",
    "public-safety-justice": r"law enforcement|police|fire ?fighter|sheriff|bail bond|corrections",
}
RX = {k: re.compile(v) for k, v in WORDS.items()}


def said(phrase):
    """The industries a phrase names; none for "PAC"."""
    return {k for k, rx in RX.items() if rx.search(phrase)}


def industry(phrases):
    """(industry or '', the share of telling phrases that name it) from {phrase: times}."""
    votes = collections.Counter()
    for p, n in phrases.items():
        for k in (names := said(p)):
            votes[k] += n / len(names)
    if not votes:
        return "", 0
    k, n = votes.most_common(1)[0]
    share = n / votes.total()
    enough = votes.total() >= 2 or votes.total() * 2 >= sum(n for p, n in phrases.items() if p)  # one stray remark among many "PAC"s settles nothing
    return (k if share >= SHARE and enough else ""), round(share, 2)


def tidy(s):
    return " ".join((s or "").lower().split())


def stated(con):
    """{donor id: {type of business as its filings state it: times}} of donors that are not people; {} where the filings state none."""
    people = {i for i, in con.execute("SELECT id FROM funder WHERE kind = 'individual'")}
    gift = {(str(report), tidy(name)): f for f, report, name in con.execute("SELECT funder_id, report_id, raw_donor_name FROM contribution") if f not in people}
    out = collections.defaultdict(collections.Counter)
    for report, name, business in load_money.stated_business() if hasattr(load_money, "stated_business") else ():
        if f := gift.get((report, tidy(name))):
            out[f][tidy(business)] += 1
    return out


def main():
    if not hasattr(load_money, "stated_business"):
        return print("the filings here state no type of business (load_money.py has no stated_business): nothing to do")
    con = sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
    dollars, said_of = dict(con.execute("SELECT funder_id, SUM(amount) FROM contribution GROUP BY 1")), stated(con)
    assert said_of, "no filing states a donor's business"
    with open(I / "assignments.csv", newline="", encoding="utf-8") as fh:
        label = {r["funder_id"]: r["industry"] for r in csv.DictReader(fh) if not r["basis"].endswith("declared.csv")}
    names = dict(con.execute("SELECT id, max(name) FROM names GROUP BY id"))
    new, check = [], []
    for f, phrases in sorted(said_of.items(), key=lambda x: -dollars[x[0]]):
        k, share = industry(phrases)
        if k:
            row = {"funder_id": f, "name": names.get(f, ""), "industry": k, "share": share, "stated": "; ".join(f"{p} ({n})" for p, n in phrases.most_common(5) if p), "dollars": round(dollars[f])}
            (check if f in label else new).append(row | ({"label": label[f]} if f in label else {"your_judgment": ""}))
    D.mkdir(parents=True, exist_ok=True)
    for name, rows in (("declared.csv", new), ("check.csv", check)):
        with open(D / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
            w.writeheader(), w.writerows(rows)
    same = [r for r in check if r["label"].split("-")[0] == r["industry"].split("-")[0]]
    print(len(new), "donors labelled,", f"${sum(r['dollars'] for r in new):,}", "| on donors already labelled the rule agrees on", len(same), "of", len(check))


assert said("pac") == set() and said("medical marijuana") == {"tobacco-cannabis"} and said("hospitality") == {"retail-hospitality"} and said("law enforcement") == {"public-safety-justice"}
assert industry({"pac": 9, "dental pac": 2}) == ("health", 1.0) and industry({"restaurant": 1, "bank": 1})[0] == ""
assert industry({"pac": 3, "venture capital": 1})[0] == "" and industry({"energy": 1})[0] == "energy-utilities-environment" and said("national association of attorneys general") == set()

if __name__ == "__main__":
    main()
