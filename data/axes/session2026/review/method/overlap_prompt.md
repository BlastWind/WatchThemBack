# Prompt: suggest which candidate topic pairs are one question

Date: 2026-12-18. One model, one pass. Its output is a suggestion for the user's ruling, never applied by itself
(plan.md: each merge is the user's ruling). Input: review/overlap_candidates.csv (built by
scripts/topic_overlaps.py). Output: review/overlap_suggestions.csv.

---

Work in {root}. Read exactly one file: {root}/data/axes/session2026/review/overlap_candidates.csv. Each row is a pair
of draft policy topics from Virginia's 2026 session, filed under two different subjects. Each topic is a neutral
question with two ends (end_a, end_b). shared_bills lists bills assigned to both; word_overlap is a crude
similarity of the questions. No web access, no git, no other files.

For EVERY pair decide:
- same: the two topics ask the same question along the same axis; one could replace the other with at most a
  small change of wording or scope.
- overlap: they share part of their scope (one is narrower, or they share some bills for different reasons),
  but are different questions. Keeping both is defensible; a scope note could separate them.
- different: they share bills only because a bill touches two questions.
For "same", also name the subject that should be the home (the one whose question is the better general
statement, or where most of the bills sit), and whether the ends line up (A with A) or are flipped (A with B).

Write {root}/data/axes/session2026/review/overlap_suggestions.csv with columns pair, suggestion
(same/overlap/different), home_subject (only for same), ends (aligned/flipped, only for same), reason (one
neutral sentence). One row per pair, every pair present. Use Python's csv module (python3 -I); a helper, if
needed, goes in {root}/data/axes/session2026/review/work/. Judge each pair yourself; no keyword rules in code.

Final message, under 120 words: counts by suggestion and the hardest calls.
