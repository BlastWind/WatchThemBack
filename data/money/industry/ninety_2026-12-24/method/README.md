# Labels until 90% of the dollars from organisations and committees are covered

Asked for by the user on 2026-12-24 ("Until 90% of dollars are covered? Individuals are just individuals."). Dollars are gifts to politicians since 2012 from donors
that are not people. 58.6% were covered before.

1. `registered.csv`: 911 donors that the state's own register lists as a party's or a candidate's committee. Labelled by rule, no rater. A committee known only by its name ("Friends of ...") is not in it.
2. The 400 largest donors still without a label: same rules, prompt and code as `../../face_2026-12-22/`: two Haiku raters, blind to each other, to the money and to earlier labels, and a label needs a quote from a page we opened.

    python3 -I governments/us-va/normalize/face_labels.py registered ninety
    python3 -I governments/us-va/normalize/face_labels.py items ninety
    sh data/money/industry/ninety_2026-12-24/method/run.sh
    python3 -I governments/us-va/normalize/face_labels.py apply ninety
    python3 -I governments/us-va/normalize/funder_industries.py

**Result.** Of the 400, two raters agreed on a label with a page for 132. Claude read them and took 3 off (`claude.csv`): the page was about another group, or the label did not fit it. 15 were split,
3 had no page, 250 were unclear, mostly because no page we could open was about them. Coverage went from 58.6% to 83.0%. Then `../../again_2026-12-24/` (87.95%) and `../../declared_2026-12-24/` (95.4%).
The questions written to `data/decide/2026-12-24-ninety/` were not put to the user: the state's filings settled most of them.

**Weak points.** Each quote was checked to be on its page word for word; whether the page is about the same group was read by Claude, not by a person. `labels.csv` has an empty `your_judgment` column.
