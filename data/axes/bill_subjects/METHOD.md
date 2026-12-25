# Subjects of the bills on no issue, 2026-12-24

A bill on an issue takes the issue's subjects. The other 1,748 (1,066 routine, 682 not placed yet) had none, so they could not be found by subject.

1. `raters/bill_tags.py subjects-prep`: title and first 300 characters of the summary, from the site's own page data. 1,606 bills are 1,387 distinct texts (`items.csv`). The other 142 go by rule (`by_rule.csv`): every town charter to local government, every budget bill to state agencies and budget.
2. Two raters (Haiku, `method/rater_prompt.md`), blind to each other. A subject both gave stands.
3. A third rater saw the 70 texts where the two shared no subject, or one had skipped it. Its answer stands where it repeats one of theirs.

| Of 1,606 judged | Bills |
| --- | --- |
| One subject | 1,380 |
| Two subjects | 106 |
| None: the raters agreed that it fits none | 117 |
| None: the three did not agree (`open.csv`) | 3 |

**Weak points.**
- No person has checked any. `handcheck.csv` holds 40 with an empty column. An agent read 26 of them and changed none.
- Both raters are the same model, so their agreement (1,241 of 1,386 texts exactly alike) overstates how right they are.
- A subject only one rater gave is dropped when they share another, so second subjects are likely undercounted.
- A bill on a broad issue has only that issue's subject: a bill on what agencies must report, about schools, is not under schools.
