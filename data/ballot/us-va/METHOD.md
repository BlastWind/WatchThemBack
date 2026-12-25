# Virginia ballot questions: method (2026-12-23)

## Weak points first

1. **The state's form gives a side, but the older ones have it backwards.** Each committee's registration has a box, "Position on Referendum: Support / Oppose". On the 30 registrations whose subject text was lost when the state moved its data (RC-12 to RC-17-00653, and RC-18-00410), the box contradicts the committee's own name or the news wherever we could check: "Vote YES for Private Property Rights" shows Oppose, "Vote No on One" shows Support. We did not use the box for these 30. We rendered one PDF to make sure this is the form and not our reading of it. We infer the cause; the state does not say it.
2. **33 sides rest on one rater** ("one rater, unchecked"). In most, the source is the committee's own registration, which rater 2 did not find. RC-12-01367, RC-13-00448, RC-21-00016 and RC-26-00012 rest on weak evidence, and so does RC-16-00342, where both raters agree but we read only a search summary of the page.
3. **For 12 older committees rater 1 had only the registered name** ("Support the School Bond!").
4. **Rater 2 is not fully independent evidence.** Both raters often end at the same state filing. Some of rater 2's quotes come from search snippets or social media, and we did not reopen its pages.
5. **Not found:** the question and side of RC-12-01409 and RC-12-01447 (Richmond County, 2012), and the side of RC-12-01444 and RC-13-00436.
6. **April 2026:** voters approved the question; the Supreme Court of Virginia struck it down on 2026-05-08. The state's results file still does not call those counts official. "Approved" in `questions.csv` is the vote only; the `note` column says it is not in force.
7. **2014's count comes from Wikipedia.** 2012, 2016, 2018 and 2020 come from archived copies of the state's results pages.
8. **Our own words:** no official explanation was found for 2012, and the official pages for 2016 and November 2026 have no yes/no statement. There the explanation or the effect of a vote is ours; `note` says so.
9. **`dollars_received` is a floor:** itemised cash gifts only (Schedule A), without in-kind gifts, loans or small unitemised gifts. 0.00 means nothing itemised, not nothing received.

## Questions

14 statewide questions, 2012 to 2026. We found no statewide bond question in these years. The ballot words were copied by program from the Department of Elections pages, except 2012 (Virginia Amendments Project, compared with the 2012 Acts).

## Committees

114 committees of the type "Referendum Committee" in the state's money files, 2012 to 2026. Two more (RC-22-00004, RC-22-00006) are the state's own system tests and are left out.

- **Rater 1** (Claude Opus, the agent that wrote this): read all 114 registrations and, for the 30 above, news pages, names and spending lines. `method/registrations.csv` holds what each form says, without contact details.
- **Rater 2** (Haiku, `raters/run_claude.py`): given the questions and each committee's name, dates and reports, not rater 1's answers. Pass 1 covered all 114. Pass 2 repeated the 54 it had left open, with instructions to open the state's committee pages and a warning that the box is unreliable before 2018. That warning came from rater 1's work. Prompts are in `method/work` and `method/pass_2/work`, answers in `method/rater_2` and `method/pass_2/rater_2`. Pass 2 fills only what pass 1 left open.
- **Side:** "yes" means the committee asks for a yes vote. Agreement: 73 committees; one rater only: 33; differing: 4; neither: 4. For local questions the raters' descriptions were compared by reading, not word for word. For RC-20-00003 rater 2 gave the side but not the question.
- **Differing (4):** RC-20-00006 has opposite sides, so no side is applied. RC-26-00006 and RC-26-00041 differ on which questions, so only the questions both named are applied. RC-26-00042 differs on the place; the registration's is used.
- `disagreements.csv` lists the 41 the user may want to rule on, the real differences first. Unanswered ones stay as they are in `committees.csv`.

**Dollars:** the last amendment of each report, Schedule A, with a gift that appears in both a large-gift report and a regular report counted once.

## Local campaign groups and their questions (2026-12-24)

`raters/local_groups.py`, `local_match/`. Of the 79 groups on local questions, the 24 that filed in or after August 2023 were put to two raters beside our 97 local questions. They agreed on all 24: 23 groups matched, two of them to two questions each, over 15 questions. Greene Water Authority (Greene County, 2025) matched none: the results site shows no such question. The other 55 filed only before our first local question. A group on two questions shows its whole money on both. No person has checked the matches: `local_match/handcheck.csv`.
