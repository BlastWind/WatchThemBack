import csv, re, sys
W = "/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/merge_second_pass/final_rater/names/"
CFR = "https://cfreports.elections.virginia.gov/Committee/Index/"
P = {
"i0078": (1, "Suffix not needed for a complete name; clean and most dollars", ""),
"i0079": (1, "Clean, most dollars", ""),
"i0080": (2, "Business is John Alderson Agency, Inc. (Daleville); short form cuts the name", "https://naicslist.com/company-profile/john-alderson-agency-inc-daleville-va-24083"),
"i0081": (1, "Correct name, most dollars; missing period on Inc is not a typo", ""),
"i0082": (1, "Clean, most dollars", ""),
"i0083": (2, "PAC only; normal capitals over all capitals", ""),
"i0084": (3, "Organisation name (Virginia Assisted Living Association), not its PAC", ""),
"i0085": (1, "Clean, most dollars", ""),
"i0086": (3, "REPRO Rising Virginia is the organisation behind the PAC; its own styling", ""),
"i0087": (4, "Organisation name (Enterprise Holdings), not its PAC", ""),
"i0088": (1, "Clean, most dollars", ""),
"i0089": (1, "Independent PAC, no separate organisation; slot 2 has odd capital 'An'", CFR + "19662ac0-4de4-40ef-ac59-49f84c4cf0c9"),
"i0090": (2, "Organisation (the bank), not the PAC; only org spelling offered", ""),
"i0091": (1, "Clean, most dollars", ""),
"i0092": (6, "PEC is the body (council behind it not offered); full name, Virginia spelled out", CFR + "1ebda4c3-7009-40f7-a2c4-8b564b5a10c9"),
"i0093": (2, "Organisation CWA with its correct words; slot 1 adds a stray 'Union'", ""),
"i0094": (2, "Group is Moms Fed Up; slot 1 has stray apostrophe", "https://bluevoterguide.org/fr/endorser-org/Moms_Fed_Up/VA/2493"),
"i0095": (2, "Dollar tie with slot 1; fuller, normal capitals (VPAP styles it FIBER Virginia, unconfirmed)", "https://www.vpap.org/committees/282028/donor/468236"),
"i0096": (2, "Dollar tie; fuller name with PC", ""),
"i0097": (1, "Clean, most dollars", ""),
"i0098": (1, "Independent PAC, no organisation behind it", "https://www.vpap.org/committees/364977/virginia-future-pac"),
"i0099": (3, "Organisation is the union UFCW Local 400, not its ABC PAC", ""),
"i0100": (2, "Organisation (VA NOW), not its PAC; only org spelling", ""),
"i0101": (3, "Full 'Company' over abbreviation, no typo", ""),
"i0102": (2, "Dollar tie; fuller name with Corp", ""),
"i0103": (2, "Full 'Corporation' over abbreviation", ""),
"i0104": (3, "Only spelling of the association, not its PAC", ""),
"i0105": (8, "Organisation (Dominion Energy), not its PAC", ""),
"i0106": (2, "PEF is the body; registered name has the possessive apostrophe", "https://cfreports.elections.virginia.gov/Report/Index/401751"),
"i0107": (2, "Dollar tie; fuller name with LLC", ""),
"i0108": (2, "Organisation, not its PAC", ""),
"i0109": (1, "Clean company name, most dollars", ""),
"i0110": (2, "Organisation spelling with most dollars", ""),
"i0111": (1, "Clean, most dollars", ""),
"i0112": (2, "Dollar tie; fuller with Inc.", ""),
"i0113": (5, "Association behind it not offered; PAC's full name with correct 'of the Revenue'", ""),
"i0114": (2, "PAC only; normal capitals over all capitals", ""),
"i0115": (1, "Clean, most dollars", ""),
"i0116": (1, "Clean, most dollars", ""),
"i0117": (2, "Organisation (Appalachian Power), not its PAC", ""),
"i0118": (2, "Association behind it (VACRE) not offered; PAC's full name, no typo", ""),
"i0119": (1, "Clean, most dollars", ""),
"i0120": (1, "Independent PAC; no organisation behind it", CFR + "b06e407c-17aa-447a-b250-ed75923d6f7d"),
"i0121": (1, "Dollar tie, equally complete; first", ""),
"i0122": (1, "Clean, most dollars", ""),
"i0123": (3, "Organisation (Virginia Chapter Sierra Club), most dollars among org spellings", ""),
"i0124": (1, "PAC sponsor is Virginia Forestry Association, not offered (Forest Products Assn spellings look like a different body); PAC name", "https://vfa.memberclicks.net/vaforestpac"),
"i0125": (6, "Organisation, not its PAC", ""),
"i0126": (3, "Organisation, not its PAC", ""),
"i0127": (1, "Clean, most dollars", ""),
"i0128": (1, "Party committee is itself the body; clean, most dollars", ""),
"i0129": (8, "Full 'Company' over abbreviation", ""),
"i0130": (2, "Organisation (VHCA), not its PAC; only org spelling though lower case", ""),
"i0131": (2, "Organisation (the union), apostrophes correct", ""),
"i0132": (2, "Organisation, correctly spelled (slot 3 misspells Practitioners)", ""),
"i0133": (1, "Clean, most dollars", ""),
"i0134": (1, "ACE is the brand's capitals; clean, most dollars", ""),
"i0135": (2, "Organisation, clean, most dollars among org spellings", ""),
"i0136": (2, "Organisation NAMIC, not its administrative fund account", ""),
"i0137": (3, "Association name, Virginia spelled out; slot 6 abbreviated", ""),
"i0138": (2, "Able Dems is a group with endorsements; organisation not its PAC", "https://bluevoterguide.org/endorser-org/Able_Dems/VA/2802"),
"i0139": (1, "Clean, most dollars", ""),
"i0140": (2, "Organisation (Truist), not its PAC", ""),
"i0141": (7, "Organisation (Virginia Association of Realtors), not its PAC", ""),
"i0142": (1, "Electric co-op PAC; association behind it not offered; PAC name, most dollars", CFR + "10e14766-4f4a-4046-94aa-bed4635d4bac"),
"i0143": (2, "Organisation, not its PAC", ""),
"i0144": (3, "Organisation (the casino venture), not its PAC", ""),
"i0145": (6, "Trucking association not offered; PAC's full name, Virginia spelled out", ""),
"i0146": (5, "Organisation (Virginia Education Association), not its fund", ""),
"i0147": (2, "Full name without bracketed acronym", ""),
"i0148": (1, "No separate association found; PAC name", CFR + "dbbe30a1-3280-4bfa-8d62-140628570a17"),
"i0149": (3, "Organisation (Home Builders Association of Virginia), not its PAC", ""),
"i0150": (3, "Organisation, most dollars, no abbreviation", ""),
"i0151": (2, "Organisation, not its PAC", ""),
"i0152": (6, "Organisation (NiSource Inc.), not its PAC", ""),
"i0153": (2, "Company name not offered (only employee-PAC forms); PAC full name, correct spelling", ""),
}
rows = list(csv.DictReader(open(W + "work/batch_02.csv", newline="")))
assert len(rows) == 76 and set(r["item"] for r in rows) == set(P), "item mismatch"
changed = 0
for r in rows:
    k = P[r["item"]][0]
    assert r[f"name_{k}"].strip(), r["item"]
    prior = {int(x) for x in re.findall(r"chose (\d)", r["why_asked"])}
    changed += k not in prior
with open(W + "rater_1/batch_02.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "pick", "reason", "evidence_url"])
    for r in rows:
        k, why, url = P[r["item"]]
        w.writerow([r["item"], k, why, url])
print("rows", len(rows), "changed", changed, "with url", sum(1 for v in P.values() if v[2]))
