# Rater 1 hand judgments for batch_01, one per line: item number|pick|reason. No rules decide rows; this only writes and checks.
import csv, sys
batch, out = sys.argv[1], sys.argv[2]
PICKS = """
1|6|Co., LLC fully punctuated
2|8|PAC share not nearly all; formal company name
3|2|fuller, includes surname
4|6|spelled out in full
5|1|clean, most dollars
6|2|fuller with LLC
7|1|full name of the fund
8|1|organisation, known name
9|2|fuller, clean
10|2|formal name
11|1|PAC not nearly all
12|1|complete, punctuated
13|1|clean, most dollars
14|1|clean, most dollars
15|2|1 is cut off
16|1|clean, most dollars
17|1|PAC nearly all, most dollars
18|1|association name, most dollars
19|1|known acronym, capitals correct
20|1|clean, most dollars
21|1|mostly not PAC; organisation
22|1|clean, most dollars
23|1|clean, most dollars
24|1|equally good, most dollars
25|1|fuller, most dollars
26|1|not all capitals
27|1|clean, most dollars
28|1|DRIVE is an acronym
29|1|2 repeats a word
30|1|firm name without stray word
31|2|fuller, equal dollars
32|1|dominant plain name
33|2|lower-case of
34|1|clean, most dollars
35|1|brand spelling, fullest
36|1|equally good, most dollars
37|1|brand capitalisation
38|1|full name, most dollars
39|1|other is lower case
40|3|PAC nearly all; fully punctuated
41|1|complete, most dollars
42|1|fuller, most dollars
43|2|fuller, equal dollars
44|2|formal name with Inc.
45|1|apostrophe correct
46|1|PAC share small; organisation
47|2|PAC not nearly all; firm name
48|1|formal firm name
49|1|capitalised
50|3|Inc. with period
51|1|clean, most dollars
52|1|committee name, most dollars
53|1|PAC nearly all
54|2|LLC forms carry most money
55|1|fully punctuated
56|1|2 has LCC typo
57|1|fully punctuated
58|2|formal with Inc.
59|1|clean, most dollars
60|1|fully punctuated
61|1|most dollars by far
62|1|2 is a typo
63|1|fully punctuated
64|1|PAC nearly all
65|1|equally good, most dollars
66|1|most dollars, clean
67|1|PAC not nearly all
68|1|not abbreviated
69|2|Inc. with period
70|2|possessive apostrophe correct
71|1|Company spelled out
72|1|full name, most dollars
73|2|PAC not nearly all; full association name
74|2|PAC not nearly all; union name
75|1|most dollars, clean
76|1|complete, most dollars
77|1|clean, most dollars
78|1|fuller, most dollars
79|2|fuller, includes first name
80|1|committee share not nearly all; company
81|1|clean, most dollars
82|1|fuller, most dollars
83|2|Virginia spelled out
84|1|PAC nearly all
85|2|fuller with PC
86|1|dominant, clean
87|1|name spelled right, complete
88|2|PAC nearly all; AgPAC styling
89|4|fully punctuated
90|1|clean, most dollars
91|1|2 misspells surname
92|2|Inc. with period
93|2|PAC not nearly all
94|1|complete, most dollars
95|1|fuller, most dollars
96|1|lower-case of
97|1|fuller, most dollars
98|2|fuller with LLC
99|1|organisation, dominant
100|2|PAC not nearly all
101|1|firm, most dollars
102|1|PAC not nearly all; no capitals
103|1|lower-case for
104|5|PAC nearly all; Ltd. with period
105|1|clean, most dollars
106|2|Inc. with period
107|1|full name, most dollars
108|1|spelled out, most dollars
109|1|PAC capitalised
110|2|Virginia spelled out
111|2|fuller with LLC
112|1|Company spelled out
113|1|most dollars
114|1|2 has capital For
115|2|Company spelled out
116|1|dominant known name
117|1|PAC half; association
118|2|capitalisation looks deliberate
119|1|Physician Assistants correct
120|1|current firm name
121|1|fuller, most dollars
122|1|2 has typo
123|1|EPIC is capitals, most dollars
124|1|company, not one store
125|2|Womens closer to Women's
126|2|brand capitalisation
127|2|brand capitalisation
128|1|most dollars
129|2|Inc. forms carry most money
130|2|proper capitals
131|1|PAC nearly all
132|1|PAC not nearly all
133|2|lower-case the
134|8|PAC not nearly all; apostrophe
135|1|most dollars, clean
136|2|LLC forms carry most money
137|3|fully punctuated
138|1|PAC not nearly all
139|2|initial lacks period in 1
140|1|complete, most dollars
141|1|punctuated, most dollars
142|3|organisation; Inc. with period
143|1|equally good
144|1|fuller, most dollars
145|1|most dollars, clean
146|1|clean, most dollars
147|1|PAs capitalised right
148|1|PAC share small
149|3|Inc. with period
150|2|usual form of county name
151|1|clean, most dollars
152|1|clean, most dollars
153|2|fuller formal name
154|2|lower-case for
155|1|most dollars, clean
156|2|PAC under half
157|1|equally good
158|1|PAC not nearly all
159|1|PAC nearly all
160|2|organisation; Inc. forms carry most
161|1|PAC not nearly all
162|1|fuller, most dollars
163|1|PAC not nearly all; company
164|1|fuller, most dollars
165|1|fully punctuated
166|2|fuller with LLC
167|1|PAC nearly all
168|4|Inc. forms carry most; period
169|1|apostrophe correct
170|1|capitals correct
171|1|normal capitals
172|1|simpler, equal dollars
173|2|PAC not nearly all; current name
174|2|local number 2924 is right
175|3|PAC not nearly all
176|3|fully punctuated Co., Inc.
177|1|not all capitals
178|2|lower-case and
179|1|PAC nearly all
180|1|spelled out, most dollars
181|1|Inc. with period, most dollars
182|2|lower-case of
183|1|most dollars
184|1|spelled out, capitalised
185|2|formal with Inc.
186|1|PAC half
187|2|of Commerce fuller
188|1|no typo, not abbreviated
189|1|PAC half
190|4|Inc. with period, brand capitals
191|1|2 has capital An
192|1|fuller, most dollars
193|1|fully punctuated
194|1|spelled out in full
195|1|PAC about half
196|1|no typo, most dollars
197|1|PAC not nearly all; company
198|2|LLC forms carry most money
199|1|PAC share small
200|1|lower-case the
201|2|Corporation spelled out
202|2|PAC not nearly all
203|1|brand capitals
204|1|clean, most dollars
205|2|PAC not nearly all
206|2|PAC not nearly all
207|2|PAC not nearly all; company
208|1|other is all capitals
209|1|nearly all money, full name
210|2|PAC not nearly all
211|1|dominant
212|2|fuller, equal dollars
213|2|PAC under half
214|1|dominant
215|2|PAC small; formal Pfizer Inc.
216|2|fuller, equal dollars
217|2|not all capitals
218|1|PAC not nearly all
219|1|full name, most dollars
220|1|equally good, most dollars
221|1|fuller, most dollars
222|2|Virginia spelled out
223|1|most dollars
224|1|brand capitals
225|1|has middle initial, complete
226|1|dominant
227|2|not inverted
228|1|PAC nearly all
229|1|known name, most dollars
230|1|clean, punctuated
231|1|PAC under half
232|1|fuller, most dollars
233|1|most dollars
234|1|spelled out
235|2|PAC not nearly all
236|4|PAC not nearly all; fuller company name
237|1|normal word order
238|2|compact initials, comma
239|1|correct spelling, most dollars
240|2|PAC not nearly all
241|1|NOW is an acronym
242|1|fuller, most dollars
243|1|full, normal capitals
244|1|clean, most dollars
245|1|spelled out, most dollars
246|2|lower-case for
247|1|most dollars
248|2|correct name of NCSL
249|1|PAC nearly all
250|1|Virginia spelled out
251|2|fuller formal
252|1|clean, most dollars
253|3|PAC not nearly all; and spelled out
254|1|dominant
255|2|No. with period
256|2|formal with LLC
257|1|fully punctuated
258|1|fuller
259|1|plural correct, most dollars
260|1|most dollars
261|2|normal capitals, punctuated
262|1|lower-case of
263|2|full name, no bracketed acronym
264|2|hyphenated compound, no stray spaces
265|1|most dollars
266|1|full name, most dollars
267|2|PAC forms not nearly all; company
268|1|PAC nearly all
269|1|spelled out in full
270|1|lower-case and, most dollars
271|1|SMART is an acronym
272|1|fuller
273|1|PAC not nearly all
274|4|fully punctuated
275|1|complete, capitalised
276|2|fuller, equal dollars
277|1|clean, most dollars
278|1|plural correct
279|2|Fund is the right name
280|1|most dollars by far
281|4|fullest formal name
282|2|brand capitalisation
283|1|complete, most dollars
284|1|PAC half
285|2|fuller with Inc.
286|2|Health-System Pharmacists correct
287|2|plural Moms, no stray apostrophe
288|1|most dollars
289|1|PAC share small
290|2|PAC not nearly all
291|1|fuller, most dollars
292|1|PAC nearly all, current name
293|2|Company spelled out
294|1|equally good
295|2|Virginia spelled out
296|1|and spelled out, most dollars
297|1|known by AES, dominant
298|2|PAC not nearly all
299|1|fuller
300|4|PAC not nearly all
301|1|fully punctuated
302|1|acronym in capitals
303|1|fuller, most dollars
304|1|not abbreviated
305|3|Inc. with period
306|2|North spelled out
307|2|fuller with LLC
308|2|acronym in capitals, known name
309|2|Corporation spelled out
310|6|PAC about half; Inc. with period
311|2|Virginia spelled out
312|1|normal capitals
313|2|fuller
314|2|LP forms carry most money
315|1|capital W
316|1|fuller, most dollars
317|1|fuller, spelled right
318|2|fuller with PC
319|1|PAC not nearly all
320|1|PAC not nearly all
321|1|initials punctuated
322|1|PAC nearly all
323|4|fuller with Inc.
324|2|fuller
325|2|Behavioral spelled out
326|3|commas and P.C., formal
327|1|PAC not nearly all
328|1|PAC nearly all
329|1|fuller, most dollars
330|2|Virginia spelled out
331|1|clean, most dollars
332|1|PAC nearly all
333|1|PAC not nearly all
334|1|lower-case of, most dollars
335|2|1 has capital I typo
336|2|Virginia spelled out
337|1|PAC share small
338|1|most dollars
339|2|no apostrophe in company name
340|1|most dollars
341|1|most dollars
342|2|1 misspells Solutions
343|1|normal capitals, most dollars
344|2|brand capitalisation
345|1|apostrophe correct
346|2|Corp. with period
347|1|brand capitals
348|1|dominant
349|1|fuller, most dollars
350|2|Inc. with period
351|1|most dollars
352|1|fuller, most dollars
353|1|known name, most dollars
354|1|dominant
355|1|fuller, most dollars
356|1|correct styling
357|2|lower-case for
358|1|dominant, spelled right
359|2|formal with LLC
360|4|lower-case of, with LLC
361|2|fuller with LP
362|1|most dollars, clean
363|1|complete, most dollars
364|1|fully punctuated
365|5|PAC under half; Virginia spelled out
366|2|PAC not nearly all
"""
rows = {r["item"]: r for r in csv.DictReader(open(batch, newline="", encoding="utf-8"))}
picks = [l.split("|") for l in PICKS.strip().splitlines()]
ids = ["i%04d" % int(n) for n, _, _ in picks]
assert len(ids) == len(set(ids)) and set(ids) == set(rows), (set(rows) ^ set(ids))
for i, (_, p, _) in zip(ids, picks):
    assert rows[i]["name_" + p].strip(), (i, p)
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["item", "pick", "reason"])
    for i, (_, p, r) in zip(ids, picks): w.writerow([i, int(p), r])
print(len(ids), "rows;", sum(p == "1" for _, p, _ in picks), "picked spelling 1")
