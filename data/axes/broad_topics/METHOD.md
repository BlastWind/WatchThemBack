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
- Nothing here is on the site.
