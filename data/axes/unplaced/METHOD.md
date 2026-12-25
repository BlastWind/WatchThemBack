# The bills left on no issue, judged again, 2026-12-24

679 bills and resolutions were on no issue and not routine. Of these, 309: neither rater of the earlier runs found an issue that fits. 291: only one did. 59: both agreed,
56 of them on a draft that was then dropped because fewer than 5 bills reached it (`../broad_topics/METHOD.md`, step 5). 20: they named different issues or ends.
The user welcomes new issues as needed, so that limit no longer applies.

1. Claude read all 679 titles and added 59 issues: 44 before the raters judged, 15 after (`data/registry/topics.json`, `source` names this folder).
2. Two raters (Haiku), blind to each other, judged 620 distinct texts against the full list (`method/rater_prompt.md`).
3. Where at least one named an issue and they did not agree, a third saw the issues named (`third/`). Its answer stands where it repeats one of theirs: two of three.
4. Claude decided what was left (`decided.csv`), from the summary alone. `open.csv` holds what the summary does not settle.
5. Claude tagged the political axes of the new issues (`axis_tags.csv`); issues with no clear axis have none.

    python3 -I raters/unplaced.py prep | third | final

`summary.json` has the counts, by who decided.

**Weak points.**
- No person has checked any. `handcheck.csv` holds 40 with an empty column.
- All raters are the same model, so their agreement overstates how right they are. Rounds repeated until something fits lean toward placing a bill.
- The bills Claude decided are the hardest ones, judged once. Many sit on broad issues such as "What duties and powers a state board or agency is given", which say little about a bill.
- Many of the 59 new issues hold one to three bills.
- The 2024 summaries the raters saw here were partly cut short; those bills were judged again (`../cut_2024/METHOD.md`).
