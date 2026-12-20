# Hand-made decisions for batch_01 (rater 1), one line per item: item|decision|reason. No rules, only literal rows.
import csv, sys
ROWS = """
1|same|Special Payables is an AFSCME paying account.
2|same|Brightspeed company entity and its PAC.
3|same|Rivers Gaming is a short form of the Rivers casino operator in Portsmouth.
4|same|SEIU COPE is the union's own political committee.
5|unsure|Probably Bobby Scott but other Scotts run for Congress.
6|same|Misspelling of Associated General Contractors of Virginia.
7|same|Publix and its North Carolina entity.
8|same|Same name with a word dropped.
9|different|Nursing home association versus nurse anesthetists.
10|different|All Points Broadband and All Point Services are different names and businesses.
11|same|A Sheetz store location.
12|same|Two Novartis corporate entities.
13|different|Franchisee coalition is separate from the franchisor.
14|same|Sierra Club and its Virginia chapter PAC.
15|same|Same PAC name with Virginians added.
16|different|Suburban Republican Women's Club and Virginia Beach Republican Women's Club are separate clubs.
17|same|Publix with legal ending.
18|same|Amazon and its subsidiary.
19|same|Law firm and its state PAC.
20|same|Electric cooperatives association and its PAC.
21|same|JD Spain's Arlington County Board committee under a short name.
22|same|Diageo and its North America entity.
23|same|Verizon paying entity.
24|same|Same PAC with abbreviation added.
25|same|Typo of Virginia.
26|same|Typo of Altria Client Services.
27|same|AOBA's Metro Virginia PAC.
28|different|Unrelated organisations sharing Valley.
29|same|Chiropractic PAC with and without Virginia.
30|same|Same PAC name without Virginia.
31|unsure|I believe Breakthru Beverage Virginia was formerly Associated Distributors but names give no proof.
32|same|Abbreviation of the same truckers PAC.
33|same|Walmart with legal ending.
34|same|CareFirst and its management company.
35|same|Realtors association and its PAC.
36|same|Same name missing 'and'.
37|same|Plural typo.
38|same|Same PAC with abbreviation.
39|same|Same words reordered.
40|unsure|Committee on Political Education is a generic name used by several unions.
41|unsure|Committee on Political Education is a generic name used by several unions.
42|same|Reynolds American services company, short and long form.
43|same|Deloitte entity and Deloitte PAC.
44|different|A union PAC and a funeral company PAC.
45|different|State association and national association are separate bodies.
46|different|Trade association PAC versus one firm.
47|different|Unrelated real estate firms.
48|same|Same candidate committee, longer name.
49|same|VoteVets and its federal PAC.
50|different|Unrelated organisations sharing United.
51|different|AFSCME is not the AFL-CIO state federation.
52|different|Party committee versus a company.
53|same|CCBCC Operations is Coca-Cola Consolidated's operating subsidiary.
54|same|CareFirst short and full brand name.
55|same|Virginia Realtors and its PAC.
56|same|Same candidate with first name.
57|same|Paid by a vendor for the benefit of Amazon.com Services.
58|same|Truncated name.
59|same|Same local 602.
60|different|House body and Senate body.
61|same|Realtors association and its PAC.
62|same|NiSource PAC with subsidiary named.
63|same|Capital One entities.
64|unsure|Could be the manufactured housing group or a typo of Virginia Manufacturers Association.
65|same|Same PAC with registration number.
66|different|Company versus mine workers union.
67|different|Party committee versus county government.
68|same|Virginia/Virginians variant of one PAC.
69|same|Altria and its services entity.
70|same|Same name with VA.
71|unsure|Bare 'Enterprise' could be several companies.
72|same|Tenaska Virginia Partners with Virginia dropped and a typo.
73|different|Party committee versus county government.
74|same|Dominion Power is the utility behind the Dominion PAC.
75|different|Franchisor versus franchisee coalition.
76|same|Jushi with and without Holdings.
77|unsure|Franklin Group may or may not be The Franklin Johnston Group.
78|same|Misspelled Realtors PAC and the association behind it.
79|same|Same company with a prefix code.
80|same|VGW Luckyland under two entity names.
81|different|Towing company is not the energy company.
82|different|Parking company versus a PAC.
83|same|VEA is Virginia Education Association.
84|same|Micron short form.
85|same|Same truckers PAC abbreviated.
86|same|Shortened name of the same CRNA PAC.
87|same|Same words reordered.
88|same|Two Deloitte entities.
89|same|Novartis and its pharmaceuticals entity.
90|unsure|Bare 'Prime' is too thin to tie to Prime Therapeutics.
91|same|Sierra Club and its Virginia PAC.
92|same|Same insurance agency with owner's first name.
93|different|Unrelated companies sharing United.
94|same|Same PAC with VA suffix.
95|same|Novartis and its services entity.
96|same|Cintra and its US services entity.
97|same|WALPAC is Walmart's PAC.
98|different|State firefighters fund versus a county local's PAC.
99|same|Typo of Pamunkey.
100|same|Association dropped from the same PAC name.
101|same|Anthem Blue Cross Blue Shield is Elevance Health's subsidiary brand.
102|same|for/of typo.
103|unsure|Bare 'Acadia' could be another company.
104|same|Sideprize with and without its trade name.
105|same|Transurban and its USA entity.
106|same|Reynolds American and its services company.
107|different|Unrelated real estate firms.
108|different|Company versus steelworkers union.
109|same|The Doctors Company and its Virginia PAC.
110|same|PhRMA with Association for America.
111|same|Association and its PAC, with typo.
112|different|Unrelated companies sharing United.
113|same|Amgen and its state PAC.
114|same|Reynolds American with abbreviation.
115|unsure|Two Emerson LLCs may or may not be one business.
116|same|VEA and its fund.
117|different|State association versus the Central Virginia local association.
118|same|Pharmacist Care PAC is the pharmacists association's PAC.
119|same|Two names for HCA's PAC.
120|same|Marcia Price's committee without the first name.
121|same|Philip Morris International US corporate services, two spellings.
122|same|Automobile/Automotive variant.
123|same|EYEPAC is the society's PAC.
124|same|Law firm and its lobbying affiliate.
125|same|Abbreviated Association.
126|same|Holding/Holdings typo.
127|same|Law firm and its Virginia PAC.
128|same|Virginia Natural Gas's committee under its formal name.
129|different|Waste company versus liquor distributor.
130|same|Abbreviated Association.
131|same|Deloitte entity and Deloitte PAC.
132|unsure|Maritime Issues Council may be the association's PAC but the names do not show it.
133|same|Same name without Virginia.
134|same|Virginia CRNA PAC under a short name.
135|same|Mondelez with legal form.
136|same|NiSource PAC, typo.
137|same|Same words reordered.
138|different|State federation versus one international union.
139|same|Smithfield and its support services entity.
140|same|Same law firm with a stray prefix.
141|unsure|Bare 'Rocket' could be Rocket Companies or another firm such as Rocket Lab.
142|same|Same PAC with Virginia suffix.
143|different|A political committee versus an unrelated LLC.
144|same|Two Amazon subsidiaries.
145|unsure|Similar words but cannot tell if one organisation.
146|same|Auto/Automobile abbreviation.
147|same|Auto/Automobile abbreviation.
148|same|Typo and dropped word of the same PAC.
149|same|Association dropped from the name.
150|same|State Farm agents PAC with Virginia.
151|different|Trade association PAC versus a single company.
152|same|Same caucus without Virginia.
153|unsure|Bare 'Enterprise' could be several companies.
154|same|Same PAC with VA suffix.
155|different|Company versus auto workers union.
156|same|Law firm and its consulting subsidiary.
157|same|Dominion's PAC, short form.
158|same|Copart paying account.
159|same|Appalachian Power and its PAC.
160|different|Unrelated companies sharing United.
161|same|McKesson and its employees fund.
162|same|Same PAC, words reordered.
163|same|Same candidate with first name.
164|different|Different PAC names sharing Future.
165|unsure|ARDA-ROC is an affiliated owners' coalition PAC, possibly distinct from ARDA itself.
166|different|State fund versus a county local.
167|same|Mondelez short and full.
168|same|Same PAC with VA.
169|same|Law firm and its government relations arm.
170|same|Virginia Realtors is the Virginia Association of Realtors.
171|same|Same society, words reordered.
172|different|Company versus pipefitters union.
173|different|Unrelated real estate firms.
174|same|CWA's COPE under two labels.
175|different|Waste company versus liquor distributor.
176|same|Verizon's Virginia PAC.
177|same|WALPAC is Walmart's PAC.
178|unsure|CO-OP PAC may abbreviate Community-Owned Power or be another cooperative PAC.
179|different|Company versus a union local's PAC.
180|same|Services/Solutions slip for the same Caesars entity.
181|different|Law firm versus a candidate committee.
182|same|Cigna and its employee PAC.
183|same|Sierra Club Virginia chapter and its PAC.
184|same|Abbreviation of Political Action.
185|same|Same PAC with Virginia.
186|unsure|Generic COPE name may or may not be the CWA's.
187|same|Same coalition, words dropped.
188|unsure|Could be a slip or the separate Retail Merchants Association.
189|different|Franchised dealers association versus independent dealers association.
190|same|Typo of Virginia.
191|same|Typo of Allen.
192|same|PhRMA and its Better Government Committee.
193|same|Safelite and its fulfillment entity.
194|different|Oil and gas association versus propane gas association.
195|different|Law firm versus a farm.
196|unsure|Could be Dominion's PAC or a truncated Old Dominion Electric Cooperative PAC.
197|same|Association and its PAC, with typo.
198|same|NAMIC paying account.
199|different|Unrelated organisations sharing Valley.
200|same|Same PAC spelled out.
201|same|Same PAC with VA suffix.
202|same|Distinctive name Abyon, same business.
203|same|AIA spelled out.
204|same|Brightspeed entity and its PAC.
205|same|Association dropped.
206|same|Elevance short form.
207|same|HBAV is the Home Builders Association of Virginia.
208|same|MGM Resorts short form.
209|same|Reworld short form.
210|same|Genworth short form.
211|same|SEIU and its own COPE.
212|same|Same PAC with Virginia suffix.
213|same|Enterprise Holdings was renamed Enterprise Mobility.
214|same|SEIU spelled out and its own COPE.
215|same|Typo of Virginia.
216|different|A regional council's PAC versus the international union.
217|same|Same PAC with registration number.
218|same|Caterpillar's PAC under two names.
219|different|Energy company versus an unrelated media LLC.
220|same|Universal Leaf Tobacco is Universal Corporation's operating company.
221|same|Merck with legal ending.
222|same|CRNA PAC short form.
223|same|Tremco and its parent group name.
224|different|Unrelated real estate firms.
225|same|Sentara's self-insurance account.
226|same|Typo plus registration number.
227|unsure|Likely a shortened name, but the dropped word changes the meaning.
228|different|Office building association versus an apartment association PAC.
229|same|PEC spelled out.
230|different|Physical therapy practice is not the energy company.
231|unsure|Law firms sharing a surname; may be successor or separate.
232|unsure|Bare 'Comstock' could be any of several Comstock entities or another firm.
233|different|A health plan versus the plans' trade association.
234|same|Same law firm before and after its merger name.
235|same|Invenergy and its project subsidiary.
236|unsure|Bare 'Accel' is too thin.
237|different|Trade association versus one contractor.
238|unsure|Possibly affiliated but names differ.
239|same|JPMorgan Chase bank and its PAC.
240|same|Sierra Club Virginia chapter and its PAC.
241|same|Same law firm under successive names.
242|same|Same words reordered.
243|same|Same county government.
244|same|Abbreviation added.
245|same|Typo of Pamunkey.
246|different|Unrelated companies' committees.
247|unsure|Bare 'Infrastructure' is too thin.
248|same|Virginia Realtors and its PAC.
249|unsure|Could be one candidate's two committees or two Hensons.
250|same|Beverage association and its PAC.
251|unsure|Probably the same group misnamed, but could be separate.
252|same|Typo of America.
253|same|Abbreviation.
254|same|Stray PAC in the same name.
255|same|Spelled out with typo.
256|same|Abbreviated Association.
"""
batch, out = sys.argv[1], sys.argv[2]
items = [r["item"] for r in csv.DictReader(open(batch, newline=""))]
rows = [l.split("|") for l in ROWS.strip().splitlines()]
rows = [("i%04d" % int(n), d, r) for n, d, r in rows]
assert [r[0] for r in rows] == items, "items must match batch exactly once, in order"
assert all(d in ("same", "different", "unsure") for _, d, _ in rows)
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["item", "decision", "reason"]); w.writerows(rows)
from collections import Counter; print(Counter(d for _, d, _ in rows))
