# Hand-made judgments for batch 02 (rater 1); this script only writes them out and checks coverage.
import csv, sys
D = sys.argv[1]
J = """
257|s|Clean Virginia Fund is Clean Virginia's own PAC.
258|u|Same candidate, but cannot tell whether these are one committee or two.
259|s|Auto dealers association and its own PAC, abbreviated.
260|s|Same PAC with its acronym added.
261|d|Unrelated education funds (VEA and GOPAC).
262|s|AFSCME spelled out versus with acronym.
263|d|A Republican women's club and a local party committee are separate bodies.
264|s|WALPAC is Walmart's own PAC, named as such.
265|s|CVS Pharmacy is the operating subsidiary of CVS Health.
266|u|Short name could be the same local PAC or the international union's PAC.
267|s|Same chiropractic PAC abbreviated.
268|s|Amazon subsidiary.
269|s|Same association PAC with and without 'Convenience' (its older name).
270|u|Second record is a consultant paying on Mondelez's behalf; unclear whose money to count.
271|s|Same Eye PAC, spacing differs.
272|u|Could be Dominion Energy's employee-funded PAC or another Dominion-named body.
273|d|Towing company is not the energy company's PAC.
274|s|Same Sierra Club Virginia chapter PAC.
275|s|Same lobbying firm before and after dropping 'Pepper'.
276|u|Probably affiliated Comstock entities but cannot confirm from the names.
277|s|Genentech with and without USA.
278|s|Same PAC with and without 'Inc.'.
279|d|Same candidate but committees for different offices.
280|u|United Coal was once part of The United Company but may now be separately owned.
281|d|Physical therapy practice is unrelated to the energy PAC.
282|s|Misspelling of American Chemistry Council.
283|d|State society PAC versus national society PAC.
284|d|Funeral company PAC versus a labour union.
285|s|Same candidate committee with and without first name.
286|d|Unrelated organisations sharing 'United'.
287|s|Same Realtors PAC, misspelled long form.
288|d|A candidate committee and a company sharing a surname.
289|d|Different organisations (Virginia Future PAC, Virginia FREE).
290|s|Garbled spelling of Virginia Assisted Living Association PAC.
291|d|Unrelated organisations sharing 'United'.
292|s|Same Verizon entity with words reordered.
293|s|Virginia Association of Realtors and its own PAC.
294|d|Dental association versus hospital association.
295|s|Same candidate committee with and without first name.
296|s|Truist and its Virginia PAC.
297|d|State credit union league PAC versus one credit union.
298|d|Trade association versus one insurer.
299|s|AFSCME acronym versus acronym with full name.
300|d|Waste company versus amusement company.
301|s|VA versus Virginia, with and without PAC.
302|d|Accountants' society versus architects' society.
303|u|Fund and PAC share the Juno name but I do not know the organisation.
304|d|State society versus the national institute.
305|d|Cable association PAC versus Chamber PAC.
306|s|WALPAC for Responsible Government is the Walmart PAC's full name.
307|s|Boeing and its own PAC.
308|s|Democratic Party of Virginia (DPVA), with a memo word 'Rent'.
309|s|Local 32BJ SEIU and its own Dream Fund.
310|d|Statewide firefighters fund versus the Arlington local's PAC.
311|s|Dominion Power is the energy company, whose PAC this is.
312|s|Same auto dealers PAC with 'Association' and acronym.
313|d|Bankers versus loggers.
314|u|Same person, but 'Campaign Fund' may be a different (federal) committee.
315|s|TransCanada and its own PAC.
316|s|Same caucus, words reordered.
317|s|Same 32BJ American Dream Fund, 'Foundation' versus 'Fund'.
318|u|I believe AWIN Management is a Republic Services payer entity but the names do not show it.
319|s|Plural typo of the same PAC.
320|d|State labour federation versus one member union.
321|s|Same chiropractic PAC, words reordered.
322|s|Same chiropractic PAC, truncated.
323|s|Verizon and Verizon Communications.
324|s|Misspelled association behind the same PAC.
325|s|Bizzack and Bizzack Construction, a distinctive name.
326|s|Typo of the same auto dealers PAC.
327|s|Same company, 'Operating Account' added.
328|s|Geico with its full name.
329|s|Same IUPAT committee, shortened.
330|d|Store owners association PAC versus a national action fund.
331|s|Same company without 'Holdings LLC'.
332|s|Plural typo of the same committee.
333|s|Same chiropractic PAC abbreviated.
334|u|Could be the same realty firm with 'Lawson' dropped, or two firms.
335|s|Same LKQ employee fund, shortened.
336|s|PEF abbreviates Political Education Fund.
337|s|Same CRNA PAC with and without Virginia.
338|s|Verizon subsidiary.
339|u|Only the common word 'Franklin' is shared.
340|s|Auto dealers association and its PAC, misspelled.
341|d|Energy pipeline company versus the Williams Mullen law firm.
342|s|Same casino PAC with 'Board' added.
343|s|Atmos Energy and its own PAC.
344|s|Typo of Virginia.
345|u|Could be one store of the chain or an unrelated shop.
346|s|The Doctors Company and its PAC, same name.
347|u|'Reynolds' alone could be Reynolds American or another Reynolds.
348|s|Dharma Pharmaceuticals is the Green Thumb Industries subsidiary named in both.
349|s|Typo of Operators.
350|d|Local 32BJ's fund versus the international union with no local number.
351|s|Auto dealers association and its own PAC.
352|s|Comcast subsidiary.
353|d|Same person but committees for different offices.
354|s|Same Woodbridge committee with and without surname.
355|d|Property management firm versus a differently named holding company.
356|d|State society versus the national institute.
357|d|State federation versus the Northern Virginia regional federation.
358|s|Same treasurers' PAC with acronym.
359|d|Funeral company PAC versus a union fund.
360|d|State chamber PAC versus a regional chamber.
361|u|'Reynolds' alone could be Reynolds American or another Reynolds.
362|u|'Committee on Political Education' with no union named could be any union's COPE.
363|d|International union's COPE versus Local 32BJ's COPE.
364|s|Merck Sharp & Dohme is Merck & Co.'s operating subsidiary.
365|s|Fluor subsidiary.
366|d|Lobbying firm versus a candidate committee sharing a surname.
367|d|Nothing in the names ties the unnamed COPE to the transit union.
368|s|Typo of Virginia.
369|s|Same March On PAC fund, 'Victory' dropped.
370|u|Could be the same restaurant or another Kelly's.
371|s|UFCW Local 400 and its own PAC, same local number.
372|s|Eye physicians' society and its own Eye PAC.
373|s|Same company with 'Division' added.
374|s|Same Connect Holding II entity with brand name added.
375|s|Sentara and its health plans arm.
376|u|'Comstock' alone may be this company or another Comstock.
377|s|Merck and its operating subsidiary.
378|s|An account of the same dental PAC (VADPAC).
379|s|Typo of Operators.
380|s|Zillow Group and Zillow, Inc.
381|s|Same Virginia society of the AIA, words reordered.
382|s|Rocket Mortgage is a Rocket Companies subsidiary.
383|d|Health plans association versus Realtors.
384|d|One contractor versus the contractors' association.
385|d|Unrelated committees sharing 'Spirit of'.
386|s|Same Sierra Club Virginia chapter PAC.
387|d|Only the common word 'Paragon' is shared.
388|d|Sheriffs versus spirits.
389|s|Beer wholesalers association and its PAC.
390|u|'United Air' is probably United Airlines but could be another business.
391|d|Two differently named cannabis associations.
392|d|Trade association versus one health plan.
393|d|Liquor distributor versus the healthcare company's PAC.
394|s|Same beer wholesalers PAC, 'Assoc' added.
395|d|A numbered local versus a record with no local number.
396|s|Everytown and its action fund.
397|u|'Sheriffs PAC' may be the association's PAC or another sheriffs' group.
398|s|Typo of the same PAC.
399|s|Same cable PAC with acronym.
400|s|Same candidate committee with and without first name.
401|s|Same hospital association PAC, older shorter name.
402|s|Misnaming of Associated General Contractors of Virginia.
403|s|Safelite with and without 'Auto Glass'.
404|d|Unrelated organisations sharing 'United'.
405|d|Asphalt versus hospital association.
406|d|Nothing in the names ties the unnamed COPE to the CWA.
407|s|Both are Walmart's PAC.
408|u|Could be Dominion Energy's employee-funded PAC or another Dominion-named body.
409|s|Typo of Pamunkey.
410|d|ACE and AES are different companies.
411|s|Walgreens and its family of companies.
412|s|Same Virginia dental PAC with registration number.
413|d|Bankers association versus mortgage bankers association.
414|s|Smithfield Foods shortened.
415|u|Could be Dominion Energy's PAC or Old Dominion Electric Cooperative's.
416|u|May be the same group or a separate PAC with the same brand.
417|d|Same candidate but committees for different offices.
418|s|Same PAC with 'Association' added.
419|s|Same casino company without 'Rivers'.
420|s|Typo of Virginia.
421|s|Typo of Inc.
422|s|Same Realtors PAC, misspelled long form.
423|d|Unrelated organisations sharing 'Johnson'.
424|s|COPE spelled out.
425|s|Same CRNA PAC with and without Virginia.
426|s|Same PAC with acronym added.
427|s|Comstock Hospitality Holdings is an affiliate of Comstock Holdings.
428|d|State association PAC versus one practice.
429|d|Wrecker service is not the energy company's PAC.
430|s|GEICO's full name.
431|d|Nursing home association versus hospital association.
432|d|Trade association PAC versus one company.
433|d|State chamber PAC versus a regional chamber.
434|s|Same PAC with registration number.
435|s|Both name Dominion Energy's Virginia PAC.
436|d|Differently named 'Metropolitan' PACs.
437|s|Same candidate committee with and without first name.
438|s|Typo of LLC.
439|s|Same candidate committee with and without first name.
440|s|Same CRNA PAC, shortened.
441|s|Same Ortho PAC with society named.
442|d|Two real estate firms.
443|s|Virginia Sierra Club and its PAC.
444|s|Legal name with the same DBA.
445|d|Radiology PAC versus a urology practice.
446|s|Transurban with legal ending.
447|d|Oil and gas association versus propane association.
448|u|May be the hospital association's services arm, but the names differ.
449|d|Trade association PAC versus one company.
450|d|Trade association versus one insurer's PAC.
451|d|Nursing home association versus health plans association.
452|u|'Rocket' alone may be Rocket Mortgage or another company.
453|u|Same surname, but 'Sen' suggests a different committee.
454|s|Walmart and its own PAC.
455|s|Insurance association and its PAC.
456|s|Same CRNA PAC, shortened.
457|s|Same laborers PAC with LiUNA prefix.
458|s|Same CRNA PAC, shortened and misspelled.
459|d|'Youth' marks a separate PAC.
460|d|Business owners association PAC versus a national action fund.
461|s|Virginia House Democratic Caucus with and without Virginia.
462|s|Same SMART Local 100.
463|d|Company versus a local party committee.
464|d|Wrecker service is not the energy company's PAC.
465|s|Same Brightspeed PAC with parent named.
466|s|Amazon subsidiary.
467|d|Company versus a local party committee.
468|s|PhRMA and its own PAC.
469|d|County party committee versus a Republican women's club.
470|s|Orthopaedic society and its own PAC.
471|s|Identical name apart from Vantage mistyped as Virginia.
472|s|Nurse anesthetists association and its own PAC.
473|s|Same PAC with 'VA' dropped.
474|d|Law firm versus the pipeline company.
475|s|Joshco with and without 'Group'.
476|s|MVP is Mountain Valley Pipeline.
477|s|VA versus Virginia.
478|u|I believe AWIN Management is a Republic Services payer entity but the names do not show it.
479|d|Same person but committees for different offices.
480|s|NRDC and its action fund.
481|u|'Comstock' alone may be this company or another Comstock.
482|d|Unrelated organisations sharing 'United'.
483|d|ACE and AES are different companies.
484|s|BusPatrol with legal ending.
485|u|Could be a rename or two sportsmen's groups.
486|s|Both are Reynolds American (RAI) entities.
487|s|Same coalition, 'Operator' dropped.
488|d|Sheriffs versus spirits.
489|s|Same HCA PAC with its Virginia unit named.
490|s|Lifepoint Hospitals PAC with and without Virginia.
491|s|Newport News Shipbuilding is a division of Huntington Ingalls Industries.
492|s|Coca-Cola Consolidated's former full name.
493|u|Association versus Council may be two charitable gaming groups.
494|s|Same candidate's Senate committee.
495|s|Same CVS Pharmacy entity.
496|d|Asphalt versus spirits.
497|d|Company versus a local party committee.
498|d|Funeral company PAC versus a union local.
499|s|Virginia AFL-CIO and its own political fund.
500|s|Comcast's cable arm.
501|s|Delta Dental of Virginia's legal name.
502|s|Same casino company, 'River(s)' dropped.
503|u|'Reynolds' alone could be Reynolds American or another Reynolds.
504|s|Verizon subsidiary.
505|u|'Blueline' is a common business name.
506|d|State committee versus a federal committee.
507|s|Publix described as a grocery store.
508|s|Sentara and its employees' PAC.
509|s|CATPAC is Caterpillar's employee PAC.
510|s|Local 32BJ SEIU and its own COPE.
512|s|DaVita's former full name.
511|s|MGM Resorts International subsidiary.
"""
K = {"s": "same", "d": "different", "u": "unsure"}
rows = [l.split("|", 2) for l in J.strip().splitlines()]
out = sorted(("i0" + n, K[d], r) for n, d, r in rows)
want = [r["item"] for r in csv.DictReader(open(D + "/work/batch_02.csv", newline=""))]
assert [o[0] for o in out] == sorted(want) and len(set(want)) == len(want), "coverage mismatch"
with open(D + "/rater_1/batch_02.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["item", "decision", "reason"]); w.writerows(out)
from collections import Counter
print(len(out), Counter(o[1] for o in out))
