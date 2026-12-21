# Review files for the 2026 draft topics (built 2026-12-18)

Nothing here changes the topic list. Each file is a list for the user's ruling.

## overlap_review.csv: questions that may have been drafted under two subjects
`python3 -I raters/topic_overlaps.py .` finds 198 candidate pairs in different subjects: 186 share at least one
bill, 12 share at least 30% of the question's content words. One model then read the pairs (topic text and shared
bill numbers only) and suggested same / overlap / different, a home subject and whether the ends line up
(`method/overlap_prompt.md`; raw output `overlap_suggestions.csv`). Suggestions: same 54 (51 ends aligned, 3
flipped), overlap 95, different 49. One model, one pass, unchecked: a suggestion, not a ruling. Each merge is the
user's ruling (plan.md). The review file sorts "same" first and has an empty ruling column.

Weak points: pairs that share no bill and use different words were not looked for at all, so duplicates can be
missing from this list. The word rule is crude.

## 2026-12-19: two raters, and the merges applied
The user agreed to merging and asked for two raters to decide which pairs merge and into which subject, leaving
only their disagreements to the user. Two raters, each blind to the other and to the earlier one-model
suggestions, read all 198 pairs (`method/overlap_two_raters_prompt.md`, outputs `raters/rater_1.csv` and
`raters/rater_2.csv`). Rater 1: same 51, overlap 99, different 48. Rater 2: same 51, overlap 89, different 58.
- Both said "same" and agreed on the home subject and on the ends: 44 pairs. These are merged, listed in
  `topic_merges.csv`. `governments/us-va/normalize/build_db.py` applies them at build time and leaves the final/ files untouched. The
  merged topic's bills move to the kept topic, with ends swapped if flipped (none were). A bill on both topics
  keeps one row: the shared end, or the kept topic's own reading if the two differ. The `topic_merge` table
  records each retired topic id, its question and where it went. Result: 460 topics become 416, and 113 bill
  placements moved.
- Both said overlap or different: 145 pairs, kept apart; nothing changes.
- They disagree: 9 pairs, in `topic_merge_disagreements.csv` for the user. 5 are pairs both call the same but
  homed in different subjects; 4 are pairs only one calls the same.
Not checked by a person. The raters' agreement is not an accuracy rate. Direction tags
(`data/axes/directions/tags.csv`) on the 44 retired topics are not carried over; the kept topics keep their own.

## 2026-12-19: the topic tree
Run with the generic tool (`raters/raters.py`, spec and prompt in `tree/method/`). Two raters read 124 candidate
pairs (`tree/candidates.csv`, from `raters/topic_tree.py candidates`). They agreed on 108: 39 pairs where one topic
is a narrower case of the other (35 with aligned ends, 4 flipped), 53 related but neither inside the other, and 16
different. `raters/topic_tree.py apply` added the 39 to the ledger, and all fit the tree. The result is 29 broader
topics with narrower ones under them; the biggest is criminal-11, with 4. Of the 16 disagreements, 11 differ only on
"related" vs "different", which both mean no link; they are marked so in `tree/disagreements.csv`. 5 are for the
user: one rater says one topic is inside the other, the other rater says not. Hand-check sample:
`tree/handcheck.csv`.

## AI tag (2026-12-19)

The user asked for an "Artificial intelligence" subject tag (topics keep their other subjects). Two raters read all 411 live
topics (question and ends only) with the prompt in `ai_tag/method/rater_prompt.md`, run through `raters/raters.py`.
Both said yes on 13, both no on 397, split on 1 (`ai_tag/disagreements.csv`: business-consumer-11, pricing from personal
data, which names no automated system; the user ruled it stays untagged). The 13 were tagged with `raters/topic_registry.py tag`; the reason is kept in
the registry's `tag_basis`. No person has checked the tags yet: `ai_tag/handcheck.csv` has an empty column for that.
