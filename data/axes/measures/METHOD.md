# Executive orders and ballot questions on the issues, 2026-12-24

The user decided that every kind of measure is filed the way a bill is (AGENTS.md, "how a bill is filed").

1. `raters/measures.py prep`: 251 executive orders and directives (`data/offices/us-va/acts/orders.csv`) with the first 900 characters of what each says, and the 3 statewide ballot questions that were on no issue.
2. Two raters (Haiku), blind to each other: the issue and end (`place/method/rater_prompt.md`) and the subjects (`subjects/method/rater_prompt.md`). What both gave stands.
3. A third rater saw the 16 on which both named an issue and did not agree. Its answer stands where it repeats one of theirs.
4. Subjects are used only for a measure on no issue; one on an issue takes the issue's.
5. Resolutions that only honor someone: no rater. By rule they are routine, kind "honor", with no subject.
6. `local/`: the same steps for the local ballot questions in `data/ballot/us-va/local.csv`.

| Of 254 judged | |
| --- | --- |
| On an issue | 83 |
| Routine | 97 (56 declare or extend an emergency, 29 order a study, 6 appoint, 4 set procedure, 2 honor) |
| Not on an issue yet | 74 (`open.csv`) |

A new kind of routine was added to the shared list: **emergency**, a measure that declares, extends or ends a state of emergency and does nothing else an issue covers.

Local questions (`local/`), 97 judged: 80 on an issue, 11 routine (7 budget, 4 charter), 6 not on an issue yet. A third rater saw 17.

**Decided** (`decided.csv`): the user asked Claude to decide the 80 that were left open (74 orders and statewide questions, 6 local questions). A row there replaces the raters' answer for that measure; their answers stay in the files above. 28 more were changed: COVID-19 and curfew orders moved from routine to the new issue on emergency limits, so that all versions of one order are together; duties handed over inside the government got one routine kind; seven bond questions left "budget" for what the money builds; and four scanned orders were corrected, because the raters had been given only their signature page. Claude read those by OCR. Ten issues were added (`added` in the registry), with axis tags in `axis_tags.csv`. One reader decided all of this; nobody has checked it.

**Weak points.**
- No person has checked any. `handcheck.csv` holds 40 with an empty column.
- Both raters are the same model, so their agreement overstates how right they are.
- An order was read by its first 900 characters only.
- An amended order is a measure of its own, so one order can be counted several times (Governor Northam's of 2020, most of all).
- Whether an order is still in force is not recorded. "Passed" for an order means only that it was signed.
- The redistricting question of April 2026 is on no issue: one rater placed it, one did not.
