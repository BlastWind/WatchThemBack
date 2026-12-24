# Broader topics for the bills on none, 2026-12-23

The user asked for enough new topics that about 90% of the unplaced bills would fit one.

1. **Read.** `raters/new_topics.py broad-prep`: the unplaced bills in the order of the committee each was first sent to, 170 a batch. Two Haiku readers a batch proposed questions and gave every bill an answer (`method/rater_prompt.md`, `proposals.csv`, `answers.csv`).
2. **Merge.** An agent merged 591 proposals into 120 drafts, five of them about how government runs itself (`group` = machinery).
3. **Place, round one** (`../broad_placements`). Two fresh raters placed every unplaced bill on the topics we have, the 53 earlier drafts (`../new_topics`) and these.
4. **Place, round two** (`../broad_placements_2`). The bills left open went to two fresh raters, after 16 drafts were added, three were reworded and the prompt said when a bill belongs to a broad question.
5. **Count** (`coverage.json`, `placements.csv`). Broad drafts that fewer than 5 bills reach are dropped: 112 drafts remain, on the decision page (`data/decisions/2026-12-23-us-va`).

| Of 4,537 bills judged | Bills | Share |
| --- | --- | --- |
| Two raters agree on a topic and an end | 2,577 | 57% |
| Routine business, no two ends | 1,052 | 23% |
| Both raters found a topic, not the same one or not the same end | 391 | 9% |
| Only one rater found a topic | 255 | 6% |
| Neither did | 262 | 6% |

**Weak points.**
- The count is generous: the bills of round two were judged twice, the second time under a looser prompt.
- An agent read 40 agreed placements of round one: 35 hold, 3 are loose, 2 look wrong. A further 40 wait for a person in `handcheck.csv`.
- 202 bills were not judged. The administrator's settings blocked one reader's request on their batch, so they were not sent to the raters who place bills. That request was sent a second time by mistake, stopped, and returned nothing; `raters/run_claude.py` now never repeats a blocked one. The other reader's request on the same batch had gone through.

## What the user decided, 2026-12-23

In chat: "I am going to say yes to all of your suggestions". Recorded in `data/decisions/2026-12-23-us-va/answers.json` for the eight questions that carried a suggestion; the individual wordings were not reviewed one by one, so the topics stay drafts.
- **Topics.** 165 were added to the registry (53 of `../new_topics`, 112 of these). `accepted.csv` says which draft became which id.
- **Split bills.** A third rater (`../broad_third`) chose among the topics the two had named, without being told who named which. 317 bills were settled, 18 were not. The other 56 of the 391 had only drafts dropped for too few bills, and stay off.
- **Routine.** 1,052 bills carry the label (`routine.csv`).
- **Ballot questions.** Two of the five on no topic now have one (`../ballot_2`).
- **On the site** (`final_placements.csv`): 2,891 bills. The file holds three more (HB682, HB1284 and HB1519 of 2026), which the user took off those same topics on 2026-12-19; that ruling stands. 796 bills are neither on a topic nor routine, 202 of them the bills not judged.

**Later.** The 202 bills not judged here were judged on 2026-12-24: `../held_out/METHOD.md`.
