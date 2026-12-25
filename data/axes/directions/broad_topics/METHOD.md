# Directions of the 165 issues added on 2026-12-23

Run 2026-12-24. The method is `../two_raters/README.md`: the same 16 directions and the same rules, word for word, with two blind raters (Haiku). Code: `raters/bill_tags.py directions-prep`, `directions-final`.

138 tags stand, on 127 issues (`tags.csv`). 45 were given by one rater only (`not_agreed.csv`); the two never put an end on opposite sides. Rater 2 skipped or misanswered 3 issues (business-consumer-25, courts-civil-27, taxes-34), which get no tag. 38 of the 165 have none.

**Weak points.** Both raters are the same model and no person has checked a tag; `handcheck.csv` holds 40. The vote test (`../two_raters/vote_test.csv`) was not run again with these tags.
