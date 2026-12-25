# Bills of 2024 judged again on their full summary, 2026-12-24

The state's Summaries.csv of the 2024 regular session does not double the quotes inside its texts, so our reader ended many texts at their first comma. 961 of 2,428
summaries shown on the site were cut, and 343 bills had been judged by raters on a cut text. `governments/us-va/normalize/lis.py` (`quoted`) now reads them whole; no other session's file has the fault.

Two raters (Haiku) judged the 343 again on the full text, with the current list of issues, not told why. Where both agree on something other than what the site had, theirs
replaces it (`placements.csv`, `off.csv`, `not_routine.csv`). Where they do not agree, what was there stays (`unsettled.csv`). Claude's own decisions of the same day
(`../unplaced/decided.csv`) were made on the full text and stand. In five cases Claude kept the old issue, alone or beside the new one (`keep.csv`, with the reason).

    python3 -I raters/cut_2024.py prep <full.json> <cut.json> ; python3 -I raters/run_claude.py data/axes/cut_2024/spec.json 6 haiku ; python3 -I raters/cut_2024.py final

`summary.json` has the counts; `handcheck.csv` 30 for a person to check.

**Weak points.** A bill on the same issue as before was not looked at further, so a second issue seen only in the full text may be missing. `unsettled.csv` still rests on a cut
summary. Subjects of the routine bills were tagged on the cut text and were not tagged again.
