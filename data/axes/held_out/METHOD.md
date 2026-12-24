# The 202 held-out bills, judged 2026-12-24

The bills `../broad_placements/held_out.csv` lists were left out on 2026-12-23, after an administrator's settings blocked one reader's request on their batch (`../broad_topics/METHOD.md`). The user asked for them to be judged in a separate session. This was a new task with a different prompt, not a repeat of the blocked request, and nothing was blocked.

1. **Text.** `raters/new_topics.py held-prep`: title and first 300 characters of the summary, as for the other bills. 202 bills have 174 distinct texts (`items.csv`).
2. **Two raters** (Haiku, `method/rater_prompt.md`: word for word the prompt of the second round) saw the bills and every live topic, the 165 added on 2026-12-23 included.
3. **A third rater** (`../held_out_third`, Haiku, the earlier third-rater prompt) judged the 14 texts (18 bills) on which both named a topic but differed. A placement needs two of the three.
4. **Settle.** `raters/new_topics.py held-settle`. Every bill is in exactly one of three files.

| Of 202 bills | Bills | File |
| --- | --- | --- |
| On a topic: two raters agreed (82), or two of three (17) | 99 | `final_placements.csv` |
| Routine | 14 | `routine.csv` |
| Open: neither found a topic (50), only one did (38), or the third settled nothing (1) | 89 | `open.csv` |

**Weak points.**
- No person has checked any of this. `handcheck.csv` holds 30 placements with an empty column for a person's judgment.
- 44% stay open, against about 12% (517 of 4,537) for the other bills after two rounds. These bills had one round, and only one reader's proposals when the broad topics were drafted. Subjects that recur among the open ones: magistrates, who may perform marriages, protective order procedure, easements and entry on a neighbour's land, liens, venue. Topics for them may be missing; none is proposed here.
- 2023 text: the legislature's older site could not be reached from this session, so the 44 bills of the 2023 files (three carried over from 2022) use the project's own published page data. That keeps a bill's latest summary. For 26 it is the one as introduced; for 18 it is a later version, which the raters of the other bills would not have seen. `items.csv` marks each.
- An agent read all 99 placements, and the text of 24 bills. These look loose or wrong, and were left as the raters gave them:
  - SB713 of 2026 (`police-prisons-22`): the reason says sheriffs may work beyond their own jurisdiction; the summary says within it.
  - HB690 of 2026 (`police-prisons-20`, end A): about when a sealed affidavit is served, hardly a wider power to search.
  - HB493 of 2024 (`police-prisons-20`): limits removing an owner from their property, not searches, stops or records.
  - HB1889 of 2025 (`professions-10`): the reason says "limits"; the summary says the existing requirements apply to applicants domiciled in Virginia.
  - HB2131 of 2023 (`criminal-20`): a pilot program; the text the raters saw does not mention immunity.
  - HB2343 of 2023 (`courts-civil-23`): who owes a medical bill, on a topic about liability for harm.

**On the site since 2026-12-24.** `governments/us-va/normalize/build_db.py` reads `final_placements.csv` and `routine.csv`. Before that, a script checked that every bill is in exactly one file and that every topic is live, and an agent read all 99 placements beside the state's summaries. None was changed. The loose ones above stay as the raters gave them, except SB713 of 2026, which fits: the courthouse may stand outside the sheriff's own city or county.

Six bills already had a ruling (`../decided/placements.csv`), which comes first in the build. It agrees with the raters on two (SB720, HB2389) and is on another topic for one (SB145, now on both). On HB2013 ("mixed", raters B) and on HB2434 with SB1510 (B, raters A) it was kept: the raters saw only the first 300 characters, and the rest of the summary decides these.
