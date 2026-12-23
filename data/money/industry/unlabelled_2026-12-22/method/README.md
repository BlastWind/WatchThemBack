# Labels for the larger groups in New Money that had none

Asked for by the user on 2026-12-22 ("yup, label them"): every business or organisation that gave $25,000 or more, ballot measures left
out, and had no industry. Same rules, prompt and code as `../../face_2026-12-22/`: two Haiku raters, blind to each other, to the money and to earlier labels.
Names the filing form cut short or shortened are spelled out for the search only.

    python3 -I governments/us-va/normalize/face_labels.py items unlabelled
    sh data/money/industry/unlabelled_2026-12-22/method/run.sh
    python3 -I governments/us-va/normalize/face_labels.py apply unlabelled
    python3 -I governments/us-va/normalize/funder_industries.py

## Result

274 groups: 150 labelled by the raters, 7 of the 8 splits by the user (2026-12-22), 112 both raters called unclear, 4 taken off by Claude after reading the page
(`claude.csv`: the page was about another group of the same name, or did not show what the group is).
The questions the first run had not already asked are in `data/decide/2026-12-22-unlabelled/`.

Weak points: 4 wrong or unsupported of 154 were found only by reading the list, so others may remain; no accuracy figure until
`rate/handcheck.csv` is filled in. Many sources are business directories, not the group's own site. The largest groups still
without a label are those whose page we could not open or find, not groups that do not exist.
