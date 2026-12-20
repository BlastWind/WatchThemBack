import csv, sys
src, out = sys.argv[1], sys.argv[2]
BARE = "One side is a bare word that several organisations could match; searching did not settle which."
COPE = "Bare 'Committee on Political Education' could be the SEIU, CWA or AFL-CIO committee of that name."
R = {
1: ("unsure", "Bare 'Enterprise' could be Enterprise Mobility or another Enterprise company.", ""),
2: ("same", "Davis Consultants Inc is Mondelez Global's retained Virginia lobbying firm, so the second record names Mondelez's gift delivered through it.", "https://www.vpap.org/lobbying/lobbyist/11001-charles-j-davis-iii/"),
3: ("unsure", COPE, ""),
4: ("different", "LKQ Corp is a lobbying client of Hunton Andrews Kurth, so the second record reads as LKQ's gift passed through the firm, not the firm's own.", "https://www.vpap.org/lobbying/firm/129605"),
5: ("unsure", COPE, ""),
6: ("same", "Name differs only by the dropped word 'Construction' and a search found no separate Virginia Transportation Alliance.", ""),
7: ("unsure", "Bare 'Rocket' could be Rocket Mortgage or Rocket Lab USA, which both give in Virginia.", "https://www.vpap.org/lobbying/client/492439"),
8: ("same", "Both are the Virginia Realtors' committee, registered as REALTORS Political Action Committee of Virginia.", ""),
9: ("unsure", "Bare 'Reynolds' could be the tobacco company or the unrelated Reynolds family and holdings that also give in Virginia.", "https://www.vpap.org/donors/11528-randolph-n-reynolds-sr/"),
10: ("unsure", "Found the Commonwealth Sportsmen's Alliance PAC but nothing showing a Virginia Sportsmen's Alliance PAC is or is not the same committee.", "https://www.vpap.org/committees/117786/top_donors/?page=5"),
11: ("unsure", "Found a Messman & Alleman PLC in Virginia Beach but nothing tying it to Alleman Law Group PLC.", ""),
12: ("unsure", "Bare 'Accel' is probably Accel Entertainment but was not confirmed.", ""),
13: ("same", "The Plasterers, Cement Masons & Shop Hands PAC is the Operative Plasterers' and Cement Masons' international union committee; 'Plasterers PAC' carries no local number and no other such PAC was found.", "https://projects.propublica.org/527-explorer/orgs/912104535"),
14: ("unsure", "Bare 'Comstock' is probably the Reston developer's group but could be another Comstock.", ""),
15: ("unsure", "Minit Mart is a chain name; could not establish whether Best Bet Minit Mart is one of its stores or an independent shop.", ""),
16: ("unsure", "Bare 'Enterprise' could be Enterprise Holdings/Mobility or another Enterprise company.", ""),
17: ("unsure", "Franklin Group and Franklin Holdings LLC share only a common word; nothing found linking them.", ""),
18: ("unsure", "Bare 'Infrastructure' is not an identifiable organisation.", ""),
19: ("unsure", "Helmer for Virginia is Delegate Dan Helmer's state committee, but 'Helmer Sen VA' is unexplained: he is not a senator.", "https://www.vpap.org/committees/324309/top_donors"),
20: ("same", "UpVote PAC is registered at the same Chesterfield address as the organisation UpVote Virginia, so it is that organisation's PAC.", "https://origin.vpap.org/lobbying/client/454091-upvote-virginia"),
21: ("same", "Maritime Issues Council and the Virginia Maritime Association PAC are two registered committees at the association's Norfolk address, and the council funds the PAC.", "https://cfreports.elections.virginia.gov/Committee/Index/25ebf761-d387-e111-9bed-984be103f032"),
22: ("unsure", "Bare 'Rocket' could be Rocket Companies or Rocket Lab USA, which both give in Virginia.", "https://www.vpap.org/lobbying/client/492439"),
23: ("same", "Identical unusual tail 'Data Centers Management Co LLC'; 'Virginia' reads as a slip for 'Vantage'.", ""),
24: ("unsure", "'Virginia Manufactured Association' could be the manufactured housing association or a slip for the separate Virginia Manufacturers Association.", ""),
25: ("unsure", "Found the Commonwealth Sportsmen's Alliance PAC but nothing showing a Virginia Sportsmen's Alliance PAC is or is not the same committee.", "https://www.vpap.org/committees/117786/top_donors/?page=5"),
26: ("same", "Dominion Energy's committee is the only Dominion PAC found; Old Dominion Electric Cooperative's committee has a different name (Community-Owned Power PAC).", "https://www.vpap.org/committees/409797/top_donors"),
27: ("unsure", COPE, ""),
28: ("same", "Dominion Energy's Virginia committee is the only Dominion PAC found; Old Dominion Electric Cooperative's committee has a different name (Community-Owned Power PAC).", "https://cfreports.elections.virginia.gov/Committee/Index/e6807da1-607e-e111-9bed-984be103f032"),
29: ("same", "The Juno Fund is itself a registered federal PAC and no separate Juno PAC was found.", "https://www.fec.gov/data/committee/C00877183/"),
30: ("different", "The Good Fund is a Republican leadership PAC registered with the FEC; For The Good PAC is a separate Virginia committee backing Democrats.", "https://www.transparencyusa.org/va/committee/for-the-good-pac-pac-24-00043"),
31: ("same", "Both are entities of the Reston developer Comstock, reported together as one donor group behind the Tysons casino bill.", "https://patch.com/virginia/mclean/3-5m-spent-comstock-holdings-advance-tysons-casino-bill"),
32: ("unsure", "Bare 'Prime' could be many organisations.", ""),
33: ("same", "Community Solar Action Fund is a PAC at the same Washington address as the Coalition for Community Solar Access, with staff employed by CCSA.", "https://origin.vpap.org/lobbying/client/289672"),
34: ("unsure", "Probably one Lawson-related company, but no record of either LOC entity was found.", ""),
35: ("unsure", "Bare 'Comstock' is probably the Reston developer's group but could be another Comstock.", ""),
36: ("same", "Both are entities of the Reston developer Comstock led by Christopher Clemente, reported together as one donor group.", "https://patch.com/virginia/mclean/3-5m-spent-comstock-holdings-advance-tysons-casino-bill"),
37: ("same", "Bobby Scott is the only Virginia member of Congress named Scott; both names are his campaign committee.", ""),
38: ("different", "VPAP lists the Virginia Charitable Gaming Council and the Virginia Charitable Gaming Association as two separate lobbying clients.", "https://www.vpap.org/lobbying/client/516615"),
39: ("unsure", "Bare 'Reynolds' could be Reynolds American or the unrelated Reynolds family and holdings that also give in Virginia.", "https://www.vpap.org/donors/11528-randolph-n-reynolds-sr/"),
40: ("unsure", "Bare 'Blueline' is probably Blue Line Solutions, the speed-camera vendor, but was not confirmed.", ""),
41: ("unsure", "Bare 'Reynolds' could be Reynolds American or the unrelated Reynolds family and holdings that also give in Virginia.", "https://www.vpap.org/donors/11528-randolph-n-reynolds-sr/"),
42: ("unsure", "Bare 'Kelly's' could be the same restaurant group or any other business of that name.", ""),
43: ("unsure", COPE, ""),
44: ("unsure", "Bare 'Comstock' is probably the Reston developer's group but could be another Comstock.", ""),
45: ("unsure", "Bare 'Acadia' could be Acadia Healthcare or another Acadia.", ""),
}
items = [r["item"] for r in csv.DictReader(open(src, newline=""))]
assert items == ["i%04d" % i for i in range(1, 46)] and set(R) == set(range(1, 46))
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["item", "decision", "reason", "evidence_url"])
    for i in range(1, 46):
        assert R[i][0] in ("same", "different", "unsure")
        w.writerow(["i%04d" % i, *R[i]])
from collections import Counter
print(Counter(v[0] for v in R.values()), sum(1 for v in R.values() if v[2]))
