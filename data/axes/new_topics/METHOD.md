# Topics missing from the registry, 2026-12-23

1. `raters/new_topics.py prep`: the 4,041 distinct bills on no topic, title and the first 360 characters of the summary, in title order, 135 a batch.
2. Two Haiku readers a batch, apart from each other, proposed missing questions (`method/rater_prompt.md`): 127 and 140 proposals (`proposals.csv`).
3. 102 questions were proposed by both readers with at least 40% of the same bills behind them. An agent dropped the narrow ones, merged near-copies and reworded the rest for any government.
4. `drafts.csv`: 53 drafts for the user to accept, refuse or reword on the decision page (`data/decisions/2026-12-23-us-va`). Four rest wholly or partly on the constitutional amendments and ballot questions that fitted no topic (`data/axes/amendments`).

**Weak points.** Bills in title order hide a question spread over many titles. Which drafts to keep, and all the final wording, is one agent's judgment. The bill counts are the readers' and are not placements: after the user's answer, two raters place the bills on the accepted topics.
