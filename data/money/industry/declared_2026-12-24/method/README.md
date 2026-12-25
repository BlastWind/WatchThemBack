# The industry of the remaining donors, from what the state's filings say

2026-12-24. A campaign must state each donor's type of business when it reports a gift (Schedule A, "OccupationOrTypeOfBusiness"). `declared_business.py` reads
that box in every filing we hold, leaves out phrases that say nothing ("PAC", "corporation", "requested") and labels a donor when at least 75% of the rest name one
industry. One stray remark among many "PAC"s settles nothing. A rule: no model. It only fills in donors that no other method labelled, and never one the user left unclear.

    python3 -I governments/us-va/normalize/declared_business.py [folder of raw monthly downloads]
    python3 -I governments/us-va/normalize/funder_industries.py        (once before too, if a label was taken off: the rule skips donors that have one)

**Weak points, first**
- The campaign that got the gift fills in the box, not the donor, and nobody checks it. Many donors have one gift and so one phrase.
- Tried on the 2,201 donors that already had a label, it agrees on 2,071 (94%). That is agreement with our own labels, not an accuracy rate.
  Most differences are two fair readings (a police association: a union, or public safety). `check.csv` lists them all.
- A hand look at 40 random new labels (Claude, not a person) found 2 wrong: a biotech company under technology (rule fixed) and an engineering firm under consulting.
- `declared.csv` has an empty `your_judgment` column for a person.

**Result.** 9,631 donors, $45.6 million. All methods together: 95.4% of the dollars politicians got from organisations and committees since 2012 (58.6% before that day):
71.6 points by two raters agreeing, 14.7 by the state's register, 7.5 by this rule, 1.6 by Claude at the user's request.
