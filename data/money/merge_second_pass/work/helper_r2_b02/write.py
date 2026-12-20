import csv
# Hand-judged decisions, one per row; S/D/U = same/different/unsure.
J = """
i0257|S|Clean Virginia Fund is the political fund of Clean Virginia.
i0258|U|Same candidate; cannot tell if both are the lieutenant governor committee.
i0259|S|Virginia Automobile & Truck Dealers Association and its own PAC.
i0260|S|Same PAC, acronym added.
i0261|D|Teachers' association fund and an unrelated national Republican group.
i0262|S|AFSCME written out and abbreviated.
i0263|D|A women's Republican club and a city Republican committee are separate bodies.
i0264|S|Walmart and its own PAC.
i0265|S|CVS Pharmacy is a subsidiary of CVS Health.
i0266|S|Plasterers PAC is a short form of the plasterers and cement masons union PAC.
i0267|S|Same chiropractic PAC, shortened.
i0268|S|Amazon Fulfillment Services is an Amazon subsidiary.
i0269|S|Same petroleum marketers association PAC, older and newer name.
i0270|U|Second name joins a consultant to Mondelez; unclear who gave.
i0271|S|Same eye physicians PAC, spacing differs.
i0272|U|Cannot tell whether Dominion's employee PAC is the same committee as Dominion PAC - VA.
i0273|D|A towing company is not the energy company's PAC.
i0274|S|Same Sierra Club Virginia chapter PAC.
i0275|S|Same lobbying firm with and without Pepper.
i0276|U|Both may be Comstock real estate entities but the link is not clear from names.
i0277|S|Genentech and its US entity.
i0278|S|Same Dominion Energy PAC, Inc. omitted.
i0279|D|Separate candidate committees for different offices.
i0280|D|United Coal was sold off by The United Company; now separate firms.
i0281|D|Physical therapy practice is unrelated to Dominion Energy.
i0282|S|Typo of American Chemistry Council.
i0283|D|State and national anesthesiologist societies are separate organisations.
i0284|D|SEIU union and a funeral services company PAC are unrelated.
i0285|S|Same delegate committee with and without first name.
i0286|D|Unrelated: a company and a rail union PAC.
i0287|U|Realtors PAC could be the national RPAC or Virginia's.
i0288|D|A candidate committee and an unrelated company share a surname.
i0289|D|Virginia Future PAC and Virginia FREE are different organisations.
i0290|S|Typo of Virginia Assisted Living Association PAC.
i0291|D|A company and a steelworkers union district are unrelated.
i0292|S|Same Verizon entity with garbled word order.
i0293|S|Virginia Realtors association and its own PAC.
i0294|D|Dental and hospital associations are different.
i0295|S|Same delegate committee with and without first name.
i0296|S|Truist and its Virginia PAC.
i0297|D|A state credit union PAC and PenFed are different.
i0298|D|A trade association and one insurer are different.
i0299|S|AFSCME abbreviated and written out.
i0300|D|Waste company and amusement company unrelated.
i0301|S|VA abbreviates Virginia; same PAC.
i0302|D|CPAs and architects societies differ.
i0303|S|Juno Fund and Juno PAC appear to be the same group's committees.
i0304|D|Virginia AIA component and national AIA are separate organisations.
i0305|D|Cable association PAC and Chamber PAC differ.
i0306|S|WALPAC is Walmart's PAC for Responsible Government.
i0307|S|Boeing and its own PAC.
i0308|S|DPVA rent account belongs to the Democratic Party of Virginia.
i0309|S|Dream Fund is 32BJ SEIU's own political fund.
i0310|D|State fire fighters fund and Arlington local PAC are separate bodies.
i0311|S|Dominion Power and the Dominion PAC are the energy company and its PAC.
i0312|S|Same auto dealers PAC, Association added.
i0313|D|Bankers and loggers associations differ.
i0314|U|Same candidate; cannot tell if these are one committee or committees for different offices.
i0315|S|TransCanada and its US PAC.
i0316|S|Same DPVA Women's Caucus, words reordered.
i0317|S|Same 32BJ American Dream fund.
i0318|S|AWIN Management is a Republic Services subsidiary.
i0319|S|Same auto dealers PAC, plural typo.
i0320|D|State labor federation and a painters union are separate.
i0321|S|Same Virginia chiropractic PAC, reordered.
i0322|S|Same chiropractic PAC, truncated.
i0323|S|Verizon and Verizon Communications.
i0324|S|Beer wholesalers association and its PAC, typo.
i0325|S|Bizzack shortened.
i0326|S|Typo of auto dealers PAC.
i0327|S|Same PrizePicks entity, account noted.
i0328|S|GEICO with full name.
i0329|S|Same IUPAT legislative education committee.
i0330|D|Store owners association PAC and Asian American Action Fund differ.
i0331|S|Comstock Hospitality shortened.
i0332|S|Plural typo of VA Operators for Skill.
i0333|S|Same chiropractic PAC, shortened.
i0334|U|LOC Realty may or may not be LOC Lawson Realty.
i0335|S|LKQ employee fund shortened.
i0336|S|PEF abbreviates Political Education Fund.
i0337|S|Same CRNA PAC with and without Virginia.
i0338|S|Verizon and its corporate services subsidiary.
i0339|D|Generic Franklin names, nothing links them.
i0340|S|Auto dealers association and its PAC, typo.
i0341|D|Williams Companies (energy) and Williams Mullen (law firm) are unrelated.
i0342|S|Same casino PAC, board noted.
i0343|S|Atmos Energy and its PAC.
i0344|S|Typo of Virginia House Democratic Caucus.
i0345|U|Best Bet Minit Mart may be a separate store using the Minit Mart name.
i0346|S|The Doctors Company and its PAC.
i0347|U|Reynolds alone is too generic to tie to Reynolds American.
i0348|S|Dharma Pharmaceuticals is the Green Thumb subsidiary named in both.
i0349|S|Typo of VA Operators for Skill.
i0350|D|International union and a local's fund are different bodies.
i0351|S|Auto dealers association and its PAC.
i0352|S|Comcast and its financial subsidiary.
i0353|U|Margaret for Virginia may be a different committee or candidate.
i0354|S|Same Woodbridge committee with and without surname.
i0355|D|Franklin Johnston Group and Franklin Holdings unrelated.
i0356|D|Virginia AIA component and national AIA are separate organisations.
i0357|D|State AFL-CIO and Northern Virginia labor council are separate bodies.
i0358|S|TAV-PAC is the Treasurers' Association PAC.
i0359|D|Funeral company PAC and a union fund unrelated.
i0360|D|Statewide chamber and Hampton Roads chamber differ.
i0361|U|Reynolds alone is too generic to tie to Reynolds Services Company.
i0362|U|Committee on Political Education alone could be any union's COPE.
i0363|D|SEIU international COPE and Local 32BJ COPE are different bodies.
i0364|S|Merck Sharp & Dohme is a Merck subsidiary.
i0365|S|Fluor Enterprises is a Fluor subsidiary.
i0366|D|Law-firm consultancy and a candidate committee differ.
i0367|D|Generic COPE name and transit union not linkable.
i0368|S|Typo of Virginia Trial Lawyers PAC.
i0369|S|Both are March On PAC funds.
i0370|U|Kelly's is too generic to tie to Kelly's at Strawbridge.
i0371|S|UFCW Local 400 and its own PAC.
i0372|S|Eye physicians society and its Eye PAC.
i0373|S|MGM Resorts and a division.
i0374|S|Same Connect Holding II entity, Brightspeed brand.
i0375|S|Sentara Health Plans is a Sentara subsidiary.
i0376|U|Comstock alone may be a different Comstock entity than the hospitality company.
i0377|S|Merck Sharp & Dohme is Merck.
i0378|S|VADPAC exempt account is the dental PAC's own account.
i0379|S|Typo of VA Operators for Skill.
i0380|S|Zillow Group and Zillow Inc.
i0381|S|Same Virginia Society of the AIA.
i0382|S|Rocket Mortgage is part of Rocket Companies.
i0383|D|Health plans and realtors associations differ.
i0384|D|A contractor firm and the contractors association differ.
i0385|D|Spirit of Virginia and Spirit of VMI are different PACs.
i0386|S|Same Sierra Club Virginia chapter PAC.
i0387|D|Paragon Group and Paragon Payroll unrelated.
i0388|D|Sheriffs and spirits associations differ.
i0389|S|Beer wholesalers association PAC shortened.
i0390|S|United Air abbreviates United Airlines.
i0391|D|Cannabis Small Business Association and Virginia Cannabis Association differ.
i0392|D|Health plans association and one insurer differ.
i0393|D|Liquor distributor and Johnson & Johnson unrelated.
i0394|S|Same beer wholesalers PAC.
i0395|D|Unnumbered SMART local and Local 100 cannot be assumed the same.
i0396|S|Everytown and its action fund.
i0397|U|Sheriffs PAC may or may not be the Sheriffs' Association PAC.
i0398|S|Typo of auto dealers PAC.
i0399|S|VCTA is the Virginia Cable association; same PAC.
i0400|S|Same delegate committee with and without first name.
i0401|S|Hospital association PAC under old shorter name.
i0402|S|Associated/Association General Contractors of Virginia typo.
i0403|S|Safelite shortened.
i0404|D|The United Company and an airline unrelated.
i0405|D|Asphalt and hospital associations differ.
i0406|D|Generic COPE name and CWA not linkable.
i0407|S|WALPAC is Walmart's PAC.
i0408|U|Cannot tell whether Dominion's employee PAC is the same committee as Dominion PAC.
i0409|S|Typo of Boyd-Pamunkey Casino PAC.
i0410|D|ACE Development and AES Development differ.
i0411|S|Walgreens and its family of companies.
i0412|S|Virginia Dental PAC is VADPAC.
i0413|D|Bankers and mortgage bankers associations differ.
i0414|S|Smithfield Foods shortened.
i0415|U|Dominion Electric PAC could be Dominion Energy or Dominion Electric Supply.
i0416|S|UpVote PAC and UpVote Virginia appear to be one group.
i0417|D|Hashmi's Senate committee and a statewide committee are separate.
i0418|S|Same auto dealers PAC, Association added.
i0419|S|Rivers Portsmouth Gaming is Portsmouth Gaming.
i0420|S|Typo of Virginia CRNAs PAC.
i0421|S|Typo of NiSource Inc. PAC.
i0422|S|Typo of Realtors PAC of Virginia.
i0423|D|J&J PAC and a realty firm unrelated.
i0424|S|COPE abbreviates Committee on Political Education; SEIU's.
i0425|S|Same CRNA PAC.
i0426|S|Same Caterpillar PAC, CATPAC added.
i0427|U|Link between Comstock Hospitality Holdings and Comstock Holdings unclear.
i0428|D|State PT association PAC and a PT practice differ.
i0429|D|Wrecker service is unrelated to Dominion Energy.
i0430|S|GEICO full name.
i0431|D|Health Care Association (nursing homes) and Hospital & Healthcare Association differ.
i0432|D|Association PAC and a company differ.
i0433|D|Statewide chamber and Northern Virginia chamber differ.
i0434|S|Same Realtors PAC with registration number.
i0435|S|Both are Dominion Energy's Virginia PAC.
i0436|U|Metropolitan PAC of Virginia and Metropolitan Washington PAC unclear.
i0437|S|Same delegate committee with and without first name.
i0438|S|LCC typo of LLC.
i0439|S|Same senate committee with and without first name.
i0440|S|Same CRNA PAC, name shortened.
i0441|S|Same Ortho PAC.
i0442|D|Two unrelated real estate firms.
i0443|S|Sierra Club Virginia and its PAC.
i0444|S|Same Breakthru Beverage Virginia, legal name added.
i0445|D|Radiology and urology groups differ.
i0446|S|Transurban and Transurban Limited.
i0447|D|Oil & gas and propane associations differ.
i0448|U|Shared services corporation may be a hospital association affiliate; not clear.
i0449|D|Association PAC and a home care company differ.
i0450|D|Mutual insurers association and State Farm PAC differ.
i0451|D|Health care and health plans associations differ.
i0452|S|Rocket shortens Rocket Mortgage.
i0453|U|Helmer Sen VA may be a different committee from Helmer for Virginia.
i0454|S|Walmart and its PAC.
i0455|S|APCIA and its PAC.
i0456|S|Same CRNA PAC, shortened.
i0457|S|Same Laborers PAC with LiUNA prefix.
i0458|S|Same CRNA PAC.
i0459|D|Youth Save Democracy PAC is a separate PAC.
i0460|D|Business owners association PAC and Action Fund differ.
i0461|S|Same House Democratic Caucus, typo.
i0462|S|SMART Local 100 is the former Sheet Metal Workers Local 100.
i0463|D|A company and a Republican committee differ.
i0464|D|Wrecker service is unrelated to Dominion PAC.
i0465|S|Same Brightspeed PAC.
i0466|S|Amazon and its services subsidiary.
i0467|D|A company and a county Republican committee differ.
i0468|S|PhRMA and its PAC.
i0469|D|County committee and Republican women's club differ.
i0470|S|Orthopaedic society and its Ortho PAC.
i0471|U|Virginia may be a typo for Vantage, but not certain.
i0472|U|Nurse anesthetists association may run this PAC; names not close enough.
i0473|S|Same Betting on Jobs PAC.
i0474|D|Law firm and energy company unrelated.
i0475|S|Joshco with and without Group.
i0476|S|MVP is Mountain Valley Pipeline.
i0477|S|Same Dominion Energy PAC.
i0478|S|AWIN Management is a Republic Services subsidiary.
i0479|U|Margaret for Virginia may be a different committee.
i0480|S|NRDC and its Action Fund.
i0481|S|Comstock shortens Comstock Holdings.
i0482|D|The United Company and UFCW unrelated.
i0483|D|ACE Development and AES unrelated.
i0484|S|BusPatrol shortened.
i0485|U|Virginia and Commonwealth Sportsmen's Alliance PACs may differ.
i0486|S|RAI and its services company.
i0487|S|Fantasy Sports Coalition shortened.
i0488|D|Sheriffs and spirits associations differ.
i0489|S|HCA's PAC with HCA Virginia noted.
i0490|S|Lifepoint Hospitals PAC and its Virginia PAC.
i0491|S|Newport News Shipbuilding is a Huntington Ingalls division.
i0492|S|Coca-Cola Consolidated full name.
i0493|D|Charitable gaming association and council are likely different bodies.
i0494|S|Same Saslaw senate committee.
i0495|S|Same CVS Pharmacy.
i0496|D|Asphalt and spirits associations differ.
i0497|D|A company and a Republican committee differ.
i0498|D|Funeral company PAC and SEIU local unrelated.
i0499|S|Virginia AFL-CIO and its political fund.
i0500|S|Comcast Cable is part of Comcast.
i0501|S|Delta Dental of Virginia, Plan added.
i0502|S|River(s) Portsmouth Gaming is Portsmouth Gaming.
i0503|U|Reynolds alone is too generic to tie to RAI Services.
i0504|S|Verizon and its corporate subsidiary.
i0505|S|Blueline shortens Blueline Solutions.
i0506|D|State committee and congressional committee are separate.
i0507|S|Publix shortened.
i0508|S|Sentara and its employees PAC.
i0509|S|CATPAC is the Caterpillar employees PAC.
i0510|S|32BJ SEIU and its COPE.
i0511|S|MGM Resorts and its operations company.
i0512|S|DaVita full name.
"""
M = {"S": "same", "D": "different", "U": "unsure"}
rows = [l.split("|", 2) for l in J.strip().splitlines()]
base = "/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/merge_second_pass/"
with open(base + "work/batch_02.csv", newline="") as f:
    items = [r["item"] for r in csv.DictReader(f)]
ids = [r[0] for r in rows]
assert sorted(ids) == sorted(items) and len(set(ids)) == len(ids), "coverage mismatch"
with open(base + "rater_2/batch_02.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "decision", "reason"])
    w.writerows([i, M[d], r] for i, d, r in rows)
from collections import Counter
print(len(rows), Counter(M[d] for _, d, _ in rows))
