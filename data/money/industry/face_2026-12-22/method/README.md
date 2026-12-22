How the run is repeated, from the repo root (each step skips what is done):

    python3 -I governments/us-va/normalize/face_labels.py items
    sh data/money/industry/face_2026-12-22/method/run.sh
    python3 -I governments/us-va/normalize/face_labels.py apply
    python3 -I governments/us-va/normalize/funder_industries.py

`labels.csv` holds every group judged and what became of it, with an empty `your_judgment` column; `rate/handcheck.csv` is a sample to check.

## Result, 2026-12-22

150 groups: 79 labelled (two raters agreed, and code found the quote in a page we opened), 60 both raters called unclear (33 of
the 150 had no page we could open), 11 split. 40 older labels came off the site; 47 questions wait on the decision page
(`data/decide/2026-12-22/queues/5-face-labels.json`), with the earlier label as a choice where there was one.
Money into committees other than candidates' from donors with no label: $156.7M of $407.4M (38%) before, about $46M (11%) after.

Weak points: no accuracy figure until `rate/handcheck.csv` is filled in; both raters are the same model. Two entries for one
group can differ (ACLU Virginia: public safety; ACLU of Virginia: multi-issue). Fourteen sources are Wikipedia or
InfluenceWatch pages, not the group's own site.
