import csv

OUT = "/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/merge_second_pass/final_rater/pairs/rater_1/batch_01.csv"
ROCKET = "https://cfreports.elections.virginia.gov/Report/ScheduleA/460669?page=4"
VPAP_GAMING = "https://www.vpap.org/lobbying/client/516615"
SCOTT = "https://www.fec.gov/data/committee/C00256925/"

ROWS = [
    ("i0001", "different", "VPAP lists the Charitable Gaming Council and the Charitable Gaming Association as two separate lobbying clients.", VPAP_GAMING),
    ("i0002", "same", "Virginia filings show 'Rocket' and Rocket Limited Partnership (business listed as Rocket Mortgage) at Rocket's Detroit headquarters, 1050 Woodward Ave; this is one Rocket company family.", ROCKET),
    ("i0003", "same", "RAI Services Company (Reynolds American Inc. Services Company) is a wholly owned subsidiary of Reynolds American; under the rules a company and its subsidiary are one funder.", ""),
    ("i0004", "same", "'Rocket' gives from Rocket Companies' Detroit headquarters (1050 Woodward Ave), where Rocket Limited Partnership also gives; it is the short name of Rocket Companies.", ROCKET),
    ("i0005", "same", "Both are wholly owned subsidiaries of Amazon.com, Inc.; the user's Comstock rulings treat one corporate family as one funder.", ""),
    ("i0006", "different", "No body named exactly 'Virginia Transportation Alliance' was found; it could be VTCA with a dropped word or the separate Northern Virginia Transportation Alliance, so the evidence stays thin.", ""),
    ("i0007", "different", "Bare 'Reynolds' could not be tied to Reynolds American; other Reynolds businesses give in Virginia.", ""),
    ("i0008", "same", "The user already joins all of Clemente's Comstock companies; no other Comstock giving to Virginia legislators is known, so bare 'Comstock' is that group.", ""),
    ("i0009", "different", "Two firms sharing one lawyer's name in different cities; no record shows one succeeded the other.", ""),
    ("i0010", "same", "The user has ruled bare 'Committee on Political Education' to be SEIU COPE, which is SEIU's own PAC.", ""),
    ("i0011", "different", "The user has ruled bare 'Committee on Political Education' to be SEIU's COPE; CWA's committee is a different union's PAC.", ""),
    ("i0012", "same", "VPAP records Accel Entertainment Gaming's $1,000 gifts to Virginia legislators under 'Accel'.", "https://www.vpap.org/candidates/304898/donor/361719/"),
    ("i0013", "different", "Bare 'Reynolds' could not be tied to RAI Services; other Reynolds businesses give in Virginia.", ""),
    ("i0014", "different", "The national Sierra Club and its Virginia chapter are kept apart, as with a union and its local; the earlier ruling stands.", ""),
    ("i0015", "same", "The only Virginia-registered Sportsmen's Alliance PAC is Commonwealth Sportsmen's Alliance PAC, which gives $500 to candidates; 'Virginia' reads as a slip for 'Commonwealth'.", "https://cfreports.elections.virginia.gov/Committee/Index/ee215fee-7c72-e511-a23c-984be103f032"),
    ("i0016", "different", "The national Sierra Club and its Virginia chapter are kept apart, as with a union and its local; the earlier ruling stands.", ""),
    ("i0017", "different", "Dan Helmer has run for Congress, not for the state Senate; nothing ties 'Helmer Sen VA' to his committee.", "https://virginiamercury.com/2026/02/18/after-helping-steer-redistricting-push-helmer-seeks-seat-in-proposed-7th-district/"),
    ("i0018", "different", "'Virginia Manufactured Association' could equally be the separate Virginia Manufacturers Association.", ""),
    ("i0019", "different", "Generic names sharing one word; nothing links them.", ""),
    ("i0020", "different", "Filings show Enterprise Holdings giving under its full name; bare 'Enterprise' was not found and could be another firm.", "https://cfreports.elections.virginia.gov/Report/ScheduleA/472206"),
    ("i0021", "different", "Filings found show only the Acadia Healthcare FEDPAC; bare 'Acadia' was not tied to it.", "https://cfreports.elections.virginia.gov/Report/ScheduleA/316948"),
    ("i0022", "different", "Blue Line Solutions LLC gives in Virginia under its full name; bare 'Blueline' (the larger total) was not tied to it.", ""),
    ("i0023", "same", "The user already joins all of Clemente's Comstock companies; no other Comstock giving to Virginia legislators is known, so bare 'Comstock' is that group.", ""),
    ("i0024", "different", "FEC lists the Community Solar Action Fund as a hybrid PAC with no connected organisation; the tie to CCSA could not be confirmed.", "https://www.fec.gov/data/committee/C00829598/?cycle=2024"),
    ("i0025", "same", "The user already joins all of Clemente's Comstock companies; no other Comstock giving to Virginia legislators is known, so bare 'Comstock' is that group.", ""),
    ("i0026", "same", "Both are Suhas Subramanyam's committees; the user's Ghazala ruling treats one candidate's committees for different offices as one funder.", "https://www.fec.gov/data/committee/C00856963/"),
    ("i0027", "same", "Both are Verizon Communications subsidiaries; the user's Comstock rulings treat one corporate family as one funder.", ""),
    ("i0028", "different", "Bare 'Reynolds' could not be tied to RAI Services; other Reynolds businesses give in Virginia.", ""),
    ("i0029", "different", "Could not find whether Best Bet Minit Mart is part of Minit Mart or an independent shop.", ""),
    ("i0030", "different", "No record of either LOC entity was found; the link to Lawson stays unproven.", ""),
    ("i0031", "different", "The user's rule of 2026-12-19 keeps a PAC and its association's for-profit affiliate apart.", ""),
    ("i0032", "same", "Both are Margaret Franklin's committees; the user's Ghazala ruling treats one candidate's committees for different offices as one funder.", "https://ballotpedia.org/Margaret_Franklin_(Virginia)"),
    ("i0033", "same", "Both are wholly owned subsidiaries of Amazon.com, Inc.; the user's Comstock rulings treat one corporate family as one funder.", ""),
    ("i0034", "same", "The only Virginia-registered Sportsmen's Alliance PAC is Commonwealth Sportsmen's Alliance PAC ('Commonweath' is a typo); 'Virginia' reads as a slip for 'Commonwealth'.", "https://cfreports.elections.virginia.gov/Committee/Index/ee215fee-7c72-e511-a23c-984be103f032"),
    ("i0035", "different", "Bare 'Kelly's' could be any business of that name.", ""),
    ("i0036", "same", "Both are Margaret Franklin's committees; the user's Ghazala ruling treats one candidate's committees for different offices as one funder.", "https://ballotpedia.org/Margaret_Franklin_(Virginia)"),
    ("i0037", "same", "The Juno Fund is a registered PAC, and no separate Juno PAC exists in FEC or Virginia records; 'The Juno PAC' is a short name for it.", "https://www.fec.gov/data/committee/C00877183/"),
    ("i0038", "different", "Filings show Enterprise Holdings giving under its full name; bare 'Enterprise' was not found and could be another firm.", "https://cfreports.elections.virginia.gov/Report/ScheduleA/472206"),
    ("i0039", "same", "FEC lists 'Scott for Congress' (C00256925) as Rep. Robert C. (Bobby) Scott's principal campaign committee.", SCOTT),
    ("i0040", "different", "Bare 'Infrastructure' is not an identifiable organisation.", ""),
    ("i0041", "same", "Davis Consultants is Mondelez's Virginia lobbying firm, so the combined entry records Mondelez Global's gift delivered through it.", "https://www.vpap.org/lobbying/client/222846"),
    ("i0042", "different", "LKQ is a lobbying client of Hunton Andrews Kurth, so the combined entry reads as LKQ's gift, not the law firm's.", "https://www.vpap.org/lobbying/firm/129605"),
    ("i0043", "same", "Rozia Henson is the only Henson in the House; both names are his committee, and the Ghazala ruling joins one candidate's committees.", "https://ballotpedia.org/Rozia_Henson"),
    ("i0044", "different", "Bare 'Prime' is too generic to tie to Prime Therapeutics.", ""),
    ("i0045", "different", "The union has more than one PAC, and bare 'Plasterers PAC' could also be a local's; the link stays unproven.", ""),
]

assert len(ROWS) == 45 and len({r[0] for r in ROWS}) == 45
assert all(r[1] in ("same", "different") for r in ROWS)
with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "decision", "reason", "evidence_url"])
    w.writerows(ROWS)
print(sum(r[1] == "same" for r in ROWS), "same;", sum(r[1] == "different" for r in ROWS), "different;", sum(bool(r[3]) for r in ROWS), "with url")
