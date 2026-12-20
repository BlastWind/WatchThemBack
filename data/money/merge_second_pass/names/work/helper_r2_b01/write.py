# Writes rater 2's hand-made picks for batch 01 and checks them against the batch.
import csv, sys
W = "/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/merge_second_pass/names/"
D = "most dollars, clean"
P = {
1:(1,D),2:(8,"PAC under ~80% of money; org name"),3:(2,"fuller candidate name"),4:(2,"PEC ~75% of money; org name"),
5:(1,D),6:(1,D),7:(1,D),8:(1,D),9:(2,"complete name"),10:(1,D),11:(1,"PAC only 1/3 of money"),12:(1,D),13:(1,D),14:(1,D),
15:(2,"complete name, tie"),16:(1,D),17:(1,"PAC ~87% of money"),18:(1,D),19:(1,D),20:(1,D),21:(1,"org got most money"),
22:(1,D),23:(1,D),24:(1,D),25:(1,"full candidate name"),26:(1,"not all caps"),27:(1,D),28:(1,"DRIVE is an acronym"),
29:(1,D),30:(1,D),31:(2,"tie; formal suffix"),32:(1,D),33:(2,"correct case 'of'"),34:(1,D),35:(1,D),36:(1,D),37:(1,D),
38:(1,D),39:(1,"not lowercase"),40:(1,D),41:(1,D),42:(1,D),43:(2,"tie; fuller name"),44:(1,D),45:(1,"apostrophe correct"),
46:(1,"PAC minority of money"),47:(2,"PAC ~58%; org name"),48:(1,D),49:(1,"proper case"),50:(1,D),51:(1,D),52:(1,D),
53:(1,"PAC ~89% of money"),54:(1,D),55:(1,D),56:(1,"other has typo LCC"),57:(1,D),58:(1,D),59:(1,D),60:(1,D),61:(1,D),
62:(1,"other misspelled"),63:(1,D),64:(1,D),65:(1,D),66:(1,D),67:(1,"tie; PAC half of money"),68:(1,"no abbreviation"),
69:(1,D),70:(1,D),71:(1,D),72:(1,D),73:(2,"PAC ~67%; org name"),74:(2,"PAC ~58%; org name"),75:(1,D),76:(1,D),77:(1,D),
78:(1,D),79:(2,"full candidate name"),80:(1,"PAC ~65%; org name"),81:(1,D),82:(1,D),83:(2,"Virginia spelled out"),
84:(1,"PAC ~93%"),85:(1,D),86:(1,D),87:(1,D),88:(2,"PAC ~87%; AgPAC not caps"),89:(1,D),90:(1,D),91:(1,"other misspelled"),
92:(1,"tie, first"),93:(2,"PAC ~69%; org name"),94:(1,D),95:(1,D),96:(1,D),97:(1,D),98:(1,D),99:(1,D),
100:(2,"PAC ~60%; org name"),101:(1,"org got most money"),102:(1,"org got most money"),103:(1,D),104:(1,D),105:(1,D),
106:(2,"tie; Inc. punctuated"),107:(1,D),108:(1,D),109:(1,D),110:(2,"Virginia spelled out"),111:(1,D),112:(1,D),
113:(1,D),114:(2,"full candidate name"),115:(1,D),116:(1,"not all caps"),117:(1,"PAC half; org name"),118:(1,D),
119:(1,"correct plural"),120:(1,D),121:(1,D),122:(1,"other misspelled"),123:(1,D),124:(1,"no branch suffix"),
125:(2,"Womans is a typo"),126:(2,"brand styled ValleyStar"),127:(2,"brand styled TruGreen"),128:(1,D),129:(1,D),
130:(2,"normal spacing"),131:(1,"PAC ~94%"),132:(1,"org got most money"),133:(2,"title case 'the'"),
134:(8,"PAC ~69%; org name with apostrophe"),135:(1,D),136:(1,D),137:(1,D),138:(1,"org got most money"),139:(1,D),
140:(1,D),141:(1,D),142:(1,D),143:(1,D),144:(1,D),145:(1,D),146:(1,D),147:(1,D),148:(1,D),149:(1,D),
150:(2,"tie; common form"),151:(1,D),152:(1,D),153:(2,"full name"),154:(2,"proper case 'for'"),155:(1,D),
156:(2,"PAC ~49%; org name"),157:(1,"tie, first"),158:(1,"org name"),159:(1,"PAC ~87%"),160:(1,D),161:(1,"org name"),
162:(1,D),163:(1,D),164:(1,D),165:(1,D),166:(1,D),167:(1,"PAC ~91%"),168:(1,D),169:(1,D),170:(1,D),171:(1,D),
172:(1,"tie, first"),173:(2,"PAC ~72%; org name"),174:(1,"most dollars; local no. unsure"),175:(3,"PAC ~82%; org name"),
176:(1,D),177:(1,D),178:(2,"proper case 'and'"),179:(1,D),180:(1,D),181:(1,D),182:(2,"proper case 'of'"),183:(1,D),
184:(1,D),185:(1,D),186:(1,"PAC half; org name"),187:(2,"complete org name"),188:(1,D),189:(1,"PAC half; org name"),
190:(1,D),191:(1,D),192:(1,D),193:(1,D),194:(1,D),195:(1,"tie; org name"),196:(1,D),197:(1,"PAC ~75%; org name"),
198:(1,D),199:(1,D),200:(1,D),201:(1,D),202:(2,"PAC ~80%; org name"),203:(1,D),204:(1,D),205:(2,"PAC ~80%; org name"),
206:(2,"PAC ~73%; org name"),207:(2,"PAC ~68%; org name"),208:(1,"org spelling only all caps"),209:(1,D),
210:(2,"PAC ~79%; org name"),211:(1,D),212:(1,"tie, first"),213:(2,"org got most money"),214:(1,D),215:(1,D),
216:(2,"tie; fuller name"),217:(2,"tie; not all caps"),218:(1,D),219:(1,D),220:(1,D),221:(1,D),222:(2,"Virginia spelled out"),
223:(1,D),224:(1,D),225:(1,D),226:(1,D),227:(2,"not inverted 'The'"),228:(1,"PAC ~91%"),229:(1,D),230:(1,D),
231:(1,"org got most money"),232:(1,D),233:(1,D),234:(1,D),235:(2,"PAC ~69%; org name"),236:(3,"PAC ~64%; org name"),
237:(1,D),238:(2,"tie; standard form"),239:(1,D),240:(2,"PAC ~69%; org name"),241:(1,"NOW is acronym"),242:(1,D),
243:(1,D),244:(1,D),245:(1,D),246:(2,"proper case 'for'"),247:(1,D),248:(2,"other is garbled"),249:(1,D),250:(1,D),
251:(1,"tie; others look garbled"),252:(1,D),253:(3,"PAC ~80%; org name"),254:(1,D),255:(2,"No. punctuated"),256:(1,D),
257:(1,D),258:(1,"tie, first"),259:(1,D),260:(1,D),261:(2,"not caps INC"),262:(1,D),263:(1,D),264:(1,D),265:(1,D),
266:(1,D),267:(2,"company name, not account"),268:(3,"PAC ~94%; full association name"),269:(1,D),270:(1,D),271:(1,D),
272:(1,D),273:(1,"org got most money"),274:(1,D),275:(1,D),276:(1,"tie, first"),277:(1,D),278:(1,D),
279:(2,"plain fund name"),280:(1,D),281:(2,"fuller name"),282:(2,"brand styled EarnIn"),283:(1,D),284:(1,D),
285:(2,"complete name"),286:(2,"correct plural, hyphen"),287:(1,D),288:(2,"org, not account"),289:(1,D),
290:(2,"PAC ~75%; org name"),291:(1,D),292:(1,D),293:(2,"tie; fuller name"),294:(1,"tie, first"),
295:(2,"Virginia spelled out"),296:(1,D),297:(1,"AES is the known name"),298:(2,"PAC ~68%; org name"),299:(1,D),
300:(4,"PAC ~83%; org name"),301:(1,D),302:(1,"acronym caps"),303:(1,D),304:(1,"no abbreviation"),305:(1,D),
306:(2,"tie; no typo"),307:(1,D),308:(2,"GEICO is acronym"),309:(1,D),310:(2,"org got most money"),311:(6,"Virginia spelled out"),
312:(1,D),313:(1,D),314:(1,D),315:(1,D),316:(1,D),317:(1,D),318:(1,D),319:(1,"PAC ~67%; org name"),320:(1,"org got most money"),
321:(1,D),322:(1,"PAC ~86%"),323:(1,D),324:(2,"fuller name"),325:(2,"no abbreviation"),326:(2,"standard punctuation"),
327:(1,D),328:(1,D),329:(1,D),330:(2,"Virginia spelled out"),331:(1,D),332:(1,D),333:(1,D),334:(2,"no stray 'Union'"),
335:(2,"no typo caps"),336:(2,"Virginia spelled out"),337:(1,D),338:(1,D),339:(2,"tie; no stray apostrophe"),340:(1,D),
341:(1,D),342:(2,"other misspelled"),343:(1,D),344:(2,"brand styled PrizePicks"),345:(1,"tie, apostrophe"),346:(1,D),
347:(1,D),348:(1,D),349:(1,D),350:(2,"tie; Inc. punctuated"),351:(1,D),352:(1,D),353:(1,D),354:(1,D),355:(1,D),356:(1,D),
357:(2,"proper case 'for'"),358:(1,D),359:(1,D),360:(2,"tie; proper case 'of'"),361:(1,D),362:(1,D),363:(1,D),364:(1,D),
365:(5,"Virginia spelled out; PAC ~half"),366:(2,"PAC ~77%; org name"),
}
rows = list(csv.DictReader(open(W + "work/batch_01.csv", newline="")))
assert len(rows) == 366 == len(P)
with open(W + "rater_2/batch_01.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["item", "pick", "reason"])
    for r in rows:
        k, reason = P[int(r["item"][1:])]
        assert r[f"name_{k}"].strip(), (r["item"], k)
        w.writerow([r["item"], k, reason])
print(sum(1 for k, _ in P.values() if k == 1))
