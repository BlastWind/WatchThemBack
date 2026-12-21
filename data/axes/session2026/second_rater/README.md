# Second rater, 2026 whole-session placements

Run 2026-12-19 because the user asked for a second rater on the 1,622 one-rater placements.
Method: `scripts/second_rater_2026.py` (docstring), prompt `method/rater_prompt.md` (rater 1's word for word, paths
changed), one blind rater per subject (26), same model as rater 1. The raters saw the same bill files as rater 1
(controls included) and today's topic list per subject (`subjects/<slug>/topic_list.json`: merged topics, tags).
Blindness checked: no rater's tool log or helper script opens rater 1's rater.csv, final/assignments.csv or the
database.

## Result (`summary.json`)
Of 1,605 rater-1 placements on bills rater 2 was shown, 1,552 agreed exactly (topic, end and main/secondary): 96.7%.
(A first count said 1,622 and 95.7%: it wrongly included 17 one-rater energy placements rater 2 never saw. They stay
"one rater".) Not agreed:
- end: 10 (both raters chose the topic, different ends)
- centrality: 25 (same end; one says main, the other secondary)
- only_rater_1: 18 (rater 2 put the bill elsewhere or nowhere)
- only_rater_2: 33 new placements (not used unless the user accepts them)
Rater 2 placed 2 control bills (dropped).

The build (`governments/us-va/normalize/build_db.py`, `verdicts.csv`) marks agreed placements "agreed by two raters, not checked by a person";
the rest keep rater 1's call, marked "two raters differ (...), awaiting the user". `disagreements.csv` has an empty
column for the user.
User rulings go in `rulings.csv` (bill, topic, action keep/drop/add, end, centrality, who, date); the build applies
them and `final` copies them into the your_ruling column. 2026-12-19: the 10 end disagreements, the user accepting
the agent's suggestions (SB536 A, HB952 B, SB298 B, HB125 and SB117 A, HB1125 HB396 HB722 HB842 HB1521 mixed).
The comparison reads rater 1 from `final/assignments.csv` carried through the merges, never from the database. `handcheck.csv`: 40 agreed placements for a person to check.

## Weak points
- Both raters are the same model with the same instructions: agreement shows the reading is stable, not that it is
  right. Shared misreadings (for example of a summary that does not say what current law is) pass unseen.
- Rater 2 saw merged topics; rater 1 saw the pre-merge lists. Some only_rater_1/only_rater_2 pairs may be that.
- 110 of the 1,552 agreed placements have word-for-word identical reasons; checked as short, plain sentences
  describing the same bill, not copying (see the blindness check above).

2026-12-19, the user's rule for the 25 main-or-secondary splits: secondary (listed on the topic, not counted).
2026-12-19, the 18 placements only rater 1 made (user accepting the agent's suggestions): all kept as rater 1 made them, except HB1421 (dropped: the summary does not say which way) and SB85 (made secondary).
2026-12-19, the 33 placements only rater 2 made (user accepting the agent's suggestions): 26 added (12 secondary, 14 main); 7 not added (HB1519, SB811, HB1284: summary too thin; HB43, HB682, HB131: rater 2 itself doubted them; HB985: not housing-specific). All 103 differences are now ruled.
2026-12-19, hand check: the user asked the agent to rule instead of checking by hand. The agent (the same model as
both raters, so not an independent check) read the 40 agreed placements in `handcheck.csv` and found all 40 right;
weakest: SB309 (a required information item counted as added instruction), HB962 on working conditions (schedule
notice). No person has checked a sample, so the labels stay "not checked by a person".
