import csv
W = "/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/merge_second_pass/web_round/"
S, D, U = "same", "different", "unsure"
SPORT = "https://cfreports.elections.virginia.gov/Report/ReportPDF/460436"
PATCH = "https://patch.com/virginia/mclean/3-5m-spent-comstock-holdings-advance-tysons-casino-bill"
SEC_CSK = "https://www.sec.gov/Archives/edgar/data/1299969/000129996923000018/csk-279investorpresentat.htm"
DOM = "https://www.transparencyusa.org/va/contributor/dominion-energy-pac/also-known-as?cycle=2023-election-cycle"
REP = "https://fintel.io/doc/sec-republic-services-inc-1060391-ex21-2024-may-01-19844-1788"
FRANK = "https://www.potomaclocal.com/2025/12/12/woodbridge-supervisor-margaret-franklin-announces-candidacy-for-virginia-house-of-delegates-23rd-district/"
R = {
1: (U, "Several unrelated Virginia firms are called Blueline or Blue Line; search did not show which one the bare name is.", ""),
2: (S, "A state filing lists Virginia Sportsmen's Alliance PAC at the same Powhatan P.O. box as the registered Commonwealth Sportsmen's Alliance PAC.", SPORT),
3: (U, "Found The Franklin Group (Virginia Beach) but nothing tying Franklin Holdings LLC to it.", ""),
4: (U, "Bare 'Comstock' is probably the Reston developer but nothing found confirms which entity the treasurer meant.", ""),
5: (S, "ARDA-ROC PAC is the Resort Owners Coalition PAC sponsored by the American Resort Development Association.", "https://www.fec.gov/data/committee/C00358663/"),
6: (S, "'Dominion Employees PAC' (Richmond) is listed as a name variant of Dominion Energy's Virginia PAC.", DOM),
7: (S, "The electric cooperative association calls its Community-Owned Power PAC 'CO-OP PAC'.", "https://vmdaec.com/director-legislative-affairs"),
8: (U, "Bare 'Comstock' is probably the Reston developer but nothing found confirms which entity the treasurer meant.", ""),
9: (S, "Only one Henson in the House (Rozia Henson, HD19); both names are his delegate campaign committee.", "https://www.princewilliamdemocrats.com/2024/12/delegate-rozia-a-henson-jr-announces-re-election-bid-for-virginia-house-of-delegates-19th-district/"),
10: (S, "The Franklin Group's own site presents The Franklin Johnston Group as its company.", "https://fgcompanies.com/about-us/"),
11: (S, "Shared Services (now VHHA Solutions) is a division of the Virginia Hospital & Healthcare Association, whose PAC is HosPAC; both belong to VHHA.", "https://www.vhha.com/about-affiliates/"),
12: (S, "Alleman Law Group PLC is the former Messman & Alleman PLC, same attorney and office.", "https://algroup.law/your-attorneys/mykell-messman/"),
13: (S, "Name B is Mondelez Global LLC recorded together with its lobbying firm.", ""),
14: (S, "Both are committees of Margaret Franklin (Woodbridge supervisor, then House candidate; site margaretforva.com); same person, separate offices.", FRANK),
15: (U, "No committee called 'Dominion Electric PAC' found; could be Dominion Energy or an electric cooperative.", ""),
16: (S, "Both are Ghazala Hashmi's committees (state Senate and lieutenant governor); same candidate, separate offices.", ""),
17: (U, "Search found no 'Virginia Transportation Alliance'; it could be VTCA shortened or the Northern Virginia Transportation Alliance.", ""),
18: (S, "Both are committees of Margaret Franklin (Woodbridge supervisor, then House candidate); same person, separate offices.", FRANK),
19: (U, "Bare 'Accel' is not confirmed to be Accel Entertainment.", ""),
20: (U, "Bare 'Rocket' could be Rocket Companies or another firm such as Rocket Lab.", ""),
21: (S, "A state filing lists Virginia Sportsmen's Alliance PAC at the same Powhatan P.O. box as the registered Commonwealth Sportsmen's Alliance PAC.", SPORT),
22: (U, "Name B looks like a gift from LKQ recorded with its law firm, which would make the funder LKQ, but this is not confirmed.", ""),
23: (U, "Bare 'Infrastructure' cannot be tied to the PAC.", ""),
24: (U, "Bare 'Reynolds' could be Reynolds American or another Reynolds company.", ""),
25: (S, "Emerson Ventures LLC and Emerson Companies share the same Chester address (George Emerson's real estate firm); ownership link itself not seen in a filing.", "https://virginia-company.com/co/emerson-ventures-llc"),
26: (S, "Both names are the Virginia Realtors' political action committee, one misspelled.", ""),
27: (U, "Bare 'Prime' is not confirmed to be Prime Therapeutics.", ""),
28: (U, "Bare 'Rocket' could be Rocket Companies or another firm such as Rocket Lab.", ""),
29: (S, "Name B repeats Vantage's exact legal suffix with 'Virginia' typed for 'Vantage'; judged a typo from the names.", ""),
30: (U, "UpVote PAC is a registered Virginia PAC funded by Unite America; no page found tying it to the nonprofit UpVote Virginia.", "https://www.transparencyusa.org/va/committee/upvote-pac-pac-24-00055"),
31: (U, "Found Lawson Realty Corporation (Lawson Companies) but no entity called LOC Realty; 'LOC' may be a filing prefix.", ""),
32: (D, "Two separate organisations: the Council (thevcgc.org) and the Association (formerly Virginia Charitable Bingo Association), with different sites and officers.", "https://vcgaonline.org/who-we-are/"),
33: (U, "'Scott for Congress' is probably Bobby Scott's committee but other Scotts sit in Congress; not confirmed.", ""),
34: (S, "Only one such association exists (VAMMHA) and the PAC is its own; name B is a shortened form.", "https://www.vammha.org/membership-information"),
35: (S, "The Virginia Retail Federation is the legislative arm of the Retail Merchants Association; name B blends the two names for the one PAC.", "https://inunison.org/why/190-2"),
36: (S, "'Dominion Employees PAC' (Richmond) is listed as a name variant of Dominion Energy's Virginia PAC.", DOM),
37: (S, "Both are campaign committees of Suhas Subramanyam; same candidate, possibly separate offices.", ""),
38: (U, "Best Bet Mini Mart is a single store in Amherst; bare 'Minit Mart' may be it or the unrelated chain.", "https://www.manta.com/c/mmddqq7/best-bet-mini-mart"),
39: (U, "Bare 'Reynolds' could be Reynolds American or another Reynolds company.", ""),
40: (S, "Comstock Partners LC and Comstock Holding Companies share a controlling owner (Clemente) and one operating platform since 2018; sister entities rather than parent and subsidiary.", SEC_CSK),
41: (S, "The Virginia Maritime Association raises funds for the Maritime Issues Council PAC, which uses the association's Norfolk P.O. box.", "https://vamaritime.com/Web/Web/Events/Upcoming-Events.aspx"),
42: (U, "Kelly's Tavern has a Strawbridge location, but bare 'Kelly's' is not confirmed to be that chain.", "https://strawbridge.kellystavern.com/"),
43: (S, "Comstock Holdings formed Comstock Hospitality Holdings LLC in 2023.", PATCH),
44: (U, "Bare 'Reynolds' could be Reynolds American or another Reynolds company.", ""),
45: (S, "AWIN Management, Inc. is a listed subsidiary of Republic Services.", REP),
46: (S, "'United Air' is an abbreviation of United Airlines.", ""),
47: (S, "AWIN Management, Inc. is a listed subsidiary of Republic Services.", REP),
48: (S, "The Virginia Sheriffs' Association runs its own PAC, which filings also call the Sheriffs PAC.", "https://vasheriff.org/laws-and-legislation/political-action-committee/"),
49: (U, "Bare 'Enterprise' is not confirmed to be the car rental company.", ""),
50: (U, "'Helmer Sen VA' is probably Dan Helmer's committee but the name is garbled and nothing confirms it.", ""),
51: (U, "No committee called 'Dominion Electric PAC' found; could be Dominion Energy or an electric cooperative.", ""),
52: (U, "The Good Fund is a long-standing Virginia PAC; nothing found on 'For The Good PAC'.", "https://integrityindex.us/pac/C00257956"),
53: (U, "Bare 'Acadia' is not confirmed to be Acadia Healthcare.", ""),
54: (U, "'Committee on Political Education' is used by several unions (SEIU, CWA, AFL-CIO); which one is not shown.", ""),
55: (S, "Associated Distributors, LLC does business as Breakthru Beverage Virginia, its current name.", "https://www.breakthrubev.com/Virginia"),
56: (U, "Could be the same union PAC or a different plasterers' local; search found no PAC record.", ""),
57: (U, "'Committee on Political Education' is used by several unions (SEIU, CWA, AFL-CIO); which one is not shown.", ""),
58: (S, "The Virginia Association of Nurse Anesthetists is the state CRNA association and the PAC is its own.", ""),
59: (S, "The Juno Fund is itself a registered PAC (a donor collaborative that gives through its PAC); 'The Juno PAC' is that committee.", "https://www.fec.gov/data/committee/C00877183/"),
60: (D, "United Coal Company was sold by The United Company to Metinvest in 2009 and is separately owned.", "https://en.wikipedia.org/wiki/United_Coal_Company"),
61: (U, "'Committee on Political Education' is used by several unions (SEIU, CWA, AFL-CIO); which one is not shown.", ""),
62: (U, "Bare 'Enterprise' is not confirmed to be the car rental company.", ""),
63: (U, "Bare 'Comstock' is probably the Reston developer but nothing found confirms which entity the treasurer meant.", ""),
64: (S, "The state-registered 'Metropolitan Washington PAC for Virginia' and the Metropolitan Washington PAC share one Washington office and sponsor.", "https://cfreports.elections.virginia.gov/Report/ReportPDF/413149"),
65: (U, "'Committee on Political Education' is used by several unions (SEIU, CWA, AFL-CIO); which one is not shown.", ""),
66: (U, "Action Fund donations are recorded with a CCSA director, which suggests it is the coalition's political fund, but no page states the relationship.", "https://projects.propublica.org/527-explorer/contributions/122917016"),
}
items = [r["item"] for r in csv.DictReader(open(W + "work/batch_01.csv", newline=""))]
assert items == [f"i{n:04d}" for n in sorted(R)] and len(items) == 66
assert all(v[0] in (S, D, U) for v in R.values())
with open(W + "rater_1/batch_01.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "decision", "reason", "evidence_url"])
    for n in sorted(R):
        w.writerow([f"i{n:04d}", *R[n]])
from collections import Counter
print(Counter(v[0] for v in R.values()), sum(1 for v in R.values() if v[2]))
