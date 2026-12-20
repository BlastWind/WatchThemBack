import csv

OUT = "/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/merge_second_pass/web_round_vpap/rater_2/batch_01.csv"

COPE = "'Committee on Political Education' is the PAC name used by several unions (SEIU, CWA, AFL-CIO and others); the bare name does not say which."
CP_SEC = "https://www.sec.gov/Archives/edgar/data/1299969/000129996924000014/a2023annualreportfinal.htm"

rows = [
    ("i0001", "unsure", "Enterprise Mobility is Enterprise Holdings' name, but bare 'Enterprise' is a common word and could be another firm.", "https://cfreports.elections.virginia.gov/Report/ScheduleA/472206"),
    ("i0002", "unsure", "Davis Consultants is Mondelez's Virginia lobbying firm; the combined entry does not say which of the two paid.", "https://www.vpap.org/lobbying/client/222846"),
    ("i0003", "unsure", COPE, ""),
    ("i0004", "unsure", "Combined entry naming LKQ and Hunton Andrews Kurth; not clear whether the law firm or its client LKQ paid.", ""),
    ("i0005", "unsure", COPE, ""),
    ("i0006", "unsure", "No group named exactly 'Virginia Transportation Alliance'; could be the Construction Alliance or the separate Northern Virginia Transportation Alliance.", "https://web.novachamber.org/Transportation/Northern-Virginia-Transportation-Alliance-1294"),
    ("i0007", "same", "Rocket Mortgage is a subsidiary of Rocket Companies, whose Rocket Limited Partnership gives in Virginia and lobbies as Rocket Mortgage.", "https://www.vpap.org/lobbying/client/492439"),
    ("i0008", "unsure", "The Virginia committee is 'REALTORS Political Action Committee of Virginia', but bare 'Realtors PAC' is also the national association's PAC name.", "https://cfreports.elections.virginia.gov/Committee/Index/05d69a09-d684-e111-9bed-984be103f032"),
    ("i0009", "unsure", "Reynolds Services Company is Reynolds American's RAI Services; bare 'Reynolds' may be another firm.", ""),
    ("i0010", "unsure", "The registered PAC is Commonwealth Sportsmen's Alliance PAC; no 'Virginia Sportsmen's Alliance PAC' found, and the national Sportsmen's Alliance is separate, so the label is unresolved.", "https://cfreports.elections.virginia.gov/Committee/Index/ee215fee-7c72-e511-a23c-984be103f032"),
    ("i0011", "unsure", "Two firms tied to the same lawyer (Alleman Law Group in Verona, Messman & Alleman in Virginia Beach); successor or separate not established.", "https://cfreports.elections.virginia.gov/Report/ScheduleA/420233"),
    ("i0012", "same", "Accel Entertainment Gaming makes $1,000 gifts to Virginia legislators and VPAP records them under Accel; bare 'Accel' fits.", "https://www.vpap.org/candidates/304898/donor/361719/"),
    ("i0013", "unsure", "The union has two PACs (Shop Hands PAC and the OPCMIA Action Committee); bare 'Plasterers PAC' could be either.", "https://projects.propublica.org/itemizer/committee/C00856963/pac-donations/C00134742"),
    ("i0014", "unsure", "Bare 'Comstock' could be Comstock Partners or the separate public Comstock Holding Companies.", CP_SEC),
    ("i0015", "unsure", "Could not find what 'Best Bet Minit Mart' is or whether it belongs to the Minit Mart donor.", ""),
    ("i0016", "unsure", "Bare 'Enterprise' is a common word; not confirmed to be Enterprise Holdings.", ""),
    ("i0017", "unsure", "Generic names; no record found tying Franklin Group to Franklin Holdings LLC.", ""),
    ("i0018", "unsure", "Bare 'Infrastructure' cannot be tied to the PAC from the name.", ""),
    ("i0019", "unsure", "Helmer for Virginia is Del. Dan Helmer's committee; 'Helmer Sen VA' is unexplained (he is not a senator).", ""),
    ("i0020", "same", "UpVote PAC is run by people from UpVote Virginia (founder Liz White appears in its filings); the org and its own PAC.", "https://cfreports.elections.virginia.gov/Report/Index/460883"),
    ("i0021", "same", "Maritime Issues Council PAC files from the Virginia Maritime Association's address (236 E. Plume St, PO Box 3487, Norfolk); it is the VMA's PAC.", "https://cfreports.elections.virginia.gov/Report/Index/320278"),
    ("i0022", "same", "Rocket Companies' Rocket Limited Partnership gives in Virginia; 'Rocket' is its short name.", "https://contracts.justia.com/companies/rocket-companies-inc-10465/contract/1331908"),
    ("i0023", "same", "Same 'Data Centers Management Co LLC' name; 'Virginia' is a mistyping of 'Vantage'.", ""),
    ("i0024", "same", "Truncated name of the Virginia Manufactured & Modular Housing Association, whose PAC is A.", ""),
    ("i0025", "unsure", "No 'Virginia Sportsmen's Alliance PAC' found; it may be a mislabel of Commonwealth Sportsmen's Alliance PAC or the national group's.", "https://cfreports.elections.virginia.gov/Committee/Index/ee215fee-7c72-e511-a23c-984be103f032"),
    ("i0026", "same", "Dominion's Virginia PAC files under varied names (Dominion PAC, Dominion Energy PAC); no separate 'Dominion Electric PAC' exists, and Old Dominion Electric Coop gives directly.", "https://cfreports.elections.virginia.gov/Committee/Index/e6807da1-607e-e111-9bed-984be103f032"),
    ("i0027", "unsure", COPE, ""),
    ("i0028", "same", "Dominion PAC - VA is Dominion Energy's Virginia PAC, which files under varied names; no separate 'Dominion Electric PAC' found.", "https://cfreports.elections.virginia.gov/Committee/Index/e6807da1-607e-e111-9bed-984be103f032"),
    ("i0029", "unsure", "The Juno Fund is a federal PAC; no 'Juno PAC' record found to confirm it is the same.", "https://www.fec.gov/data/committee/C00877183/"),
    ("i0030", "different", "The Good Fund is a long-running Republican-giving federal PAC; For The Good PAC is a 2024 Virginia PAC electing Democrats.", "https://www.fec.gov/data/committee/C00257956/"),
    ("i0031", "unsure", "Comstock Hospitality Holdings is a Reston Comstock entity, but whether it belongs to Comstock Holding Companies or Clemente's Comstock Partners is not shown.", "https://cfreports.elections.virginia.gov/Report/ScheduleB/441761"),
    ("i0032", "unsure", "Bare 'Prime' is too generic to tie to Prime Therapeutics.", ""),
    ("i0033", "unsure", "Community Solar Action Fund is a federal hybrid PAC with no connected organization listed; link to the Coalition for Community Solar Access not shown.", "https://www.fec.gov/data/committee/C00829598/?cycle=2024"),
    ("i0034", "unsure", "No record found for either LOC name; the link is not shown.", ""),
    ("i0035", "unsure", "Bare 'Comstock' could be any of several Clemente-related Comstock companies.", ""),
    ("i0036", "unsure", "Comstock Partners is a Clemente-family company separate from the public Comstock Holding Companies (affiliate, not subsidiary).", CP_SEC),
    ("i0037", "unsure", "'Scott for Congress' could be a committee of another candidate named Scott.", ""),
    ("i0038", "unsure", "Could not find either group; association and council may be different bodies.", ""),
    ("i0039", "unsure", "Bare 'Reynolds' may not be Reynolds American.", ""),
    ("i0040", "unsure", "Blue Line Solutions (traffic cameras) gives and lobbies in Virginia, but bare 'Blueline' could be another firm.", "https://vpap.org/lobbying/client/441010-blue-line-solutions-llc"),
    ("i0041", "unsure", "B is RAI Services (Reynolds American); bare 'Reynolds' may be another firm.", ""),
    ("i0042", "unsure", "Bare 'Kelly's' could be any of several businesses.", ""),
    ("i0043", "unsure", COPE, ""),
    ("i0044", "unsure", "Bare 'Comstock' could be Comstock Holding Companies or Clemente's separate Comstock Partners.", CP_SEC),
    ("i0045", "same", "Acadia Healthcare gives to Virginia legislators both directly and through its FEDPAC; the company and its own PAC.", "https://cfreports.elections.virginia.gov/Report/ScheduleA/316948"),
]

ids = [r[0] for r in rows]
assert ids == [f"i{n:04d}" for n in range(1, 46)], ids
assert all(r[1] in {"same", "different", "unsure"} for r in rows)

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "decision", "reason", "evidence_url"])
    w.writerows(rows)
print({d: sum(r[1] == d for r in rows) for d in ("same", "different", "unsure")})
