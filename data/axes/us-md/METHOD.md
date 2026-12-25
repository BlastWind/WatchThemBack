# How Maryland's bills were filed (stage 8), 2026-12-25

10,306 bills and resolutions, sessions 2023 to 2026. Two raters (Haiku) judged each text apart, from its title and the General Assembly's own synopsis. The synopses name no sponsor, vote or party, and `blind()` in `raters/bill_tags.py` took out the few names it knows (4 texts changed). A third rater chose where the two differed. The steps are in `raters/file_bills.py`, `raters/bill_tags.py` and `scripts/cross_filed_md.py`.

| Where they ended | Bills |
| --- | --- |
| On an issue | 9,020 |
| Routine | 964 |
| On no issue yet | 322 |

## Weak points, worst first

- **No person has checked these.** Two raters agreeing is not an accuracy rate. Each `handcheck.csv` holds a sample with an empty column.
- **Judged from the synopsis, not the bill's full text.** Synopses often say only "altering" a rule, which settles no end. That is why most of the 322 are open.
- **Broad issues hold many bills.** The largest is "What duties and powers a state board or agency is given" (245).
- **189 bills on an issue have only secondary placements:** one rater called the issue main, the other secondary. They are shown, and count in nobody's record.
- **The new issues came after the first run.** Only 228 bills already placed, picked by words in their titles, were judged again with them. Others may belong there.
- **Pairs filed in both chambers can still sit on different issues** where their texts differ more than the test below allows, or no agreed choice was found (`twins/open.csv`, 12 pairs).
- **Ballot questions and orders are not judged:** neither is loaded.

## Bills filed in both chambers

One ruling is given to both only when title and synopsis are the same: they are one item, and `items.csv` lists every bill of an item. That made 8,503 items of 10,306 bills. Pairs whose texts differ were judged apart, which left some uneven. `scripts/cross_filed_md.py` found the pairs with one title, one session and synopses more than 80% alike:

- 162 pairs shared no main issue, or only one of the two had one. A third rater chose among the issues named for either: 149 bills were placed with their pair, 124 of those placements replacing an older one. Their basis says so. **This gives one ruling to texts that are nearly, not exactly, the same.**
- 6 pairs were on opposite ends of one issue (`twins/opposite.csv`). The agent read both texts and ruled five; for the sixth (Uninsured Employers' Fund, 2025) it took the placement off.

## What was run

| Folder | What | Result |
| --- | --- | --- |
| `trial/` | 60 bills | The two raters agreed on 48. Read by Claude; nothing had to be changed |
| `unplaced/` | All bills, 8,503 items | 1,490 items went to the third rater |
| `unplaced_2/issues/` | Missing issues | 9 proposals, merged to 5 issues; the agent added 6 from reading what was left (`new_topics/proposed.json`) |
| `unplaced_2/` | The 552 bills left open, with the new issues in the list | 131 of 444 items went to the third rater |
| `recheck/` | 228 placed bills that might fit a new issue | 76 moved (`moved.csv`); the rest kept their first placement, and `placements.csv` there is not in force |
| `twins/` | Uneven pairs, above | One rater |
| `bill_subjects/` | Subjects of 1,181 bills on no issue, 954 items; 105 more by rule | 38 items went to the third rater; 43 bills fit no subject, 8 have no agreement |
| `../directions/maryland_2026-12-25/` | Political axes of the new issues | 10 tags agreed, on 8 of 11 issues; 2 not agreed |

**What the agent decided** is in the two `decided.csv` files, each line with its reason. An empty issue and kind means the agent took a ruling off.

**Read by Claude, not a person's check:** a random 40 placements of the first run, against title and synopsis. None clearly wrong. Three are a stretch: 2026 SB 220 (lifetime supervision under sex offenses involving children), 2025 HB 1110 (automatic registration under felons' voting), 2023 HB 768 (a board's members under an agency's duties). One, 2025 HB 210 (mail theft), is on a broad issue where a narrower one fits.

**The 149 pair rulings in `twins/` are not in force (Claude, 2026-12-25).** For most of them one more rater would have overruled two who agreed, on a text that is not the same. Each bill keeps what its own raters gave, so the table at the top counts them wrongly until the next build says otherwise; some pairs sit on two issues.

A second reading by Claude, a random 30 of those in force: 26 fit, four are a stretch (2026 HB 1569 parking citations under buyer protection, 2023 HB 523 pregnant prisoners under prison visits, 2023 HB 419 job applicants under police searches, 2026 HB 298 assessors under state hiring).
