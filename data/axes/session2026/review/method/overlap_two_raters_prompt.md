# Prompt: two raters decide which candidate topic pairs are one question, and which subject keeps it

Date: 2026-12-19. TWO model raters, each blind to the other and to the earlier one-model suggestions
(overlap_suggestions.csv), by the user's decision: "You can make the decision on which to merge into by using two
rater subagents, only leave the ones that both didn't agree on, to me." A pair is merged only when both raters say
"same" and agree on the home subject and on whether the ends line up. Every other disagreement goes to the user.
Input: review/overlap_candidates.csv (built by scripts/topic_overlaps.py). Output: review/raters/rater_{n}.csv.

---

Work in {root}. Read exactly one file: {root}/data/axes/session2026/review/overlap_candidates.csv. Do not open any
other file in the repository (in particular nothing else under review/). No web access, no git.

Each row is a pair of draft policy topics from Virginia's 2026 legislative session, filed under two different
subjects. Each topic is a neutral question with two ends (end_a, end_b). bills_1 and bills_2 are how many bills
each topic has; shared_bills lists bills assigned to both; word_overlap is a crude similarity of the questions.

For EVERY pair decide:
- same: the two topics ask the same question along the same axis; one could replace the other with at most a
  small change of wording or scope. If they merge, every member is compared on one question, not two.
- overlap: they share part of their scope (one is clearly narrower, or they share some bills for different
  reasons), but they are different questions.
- different: they share bills only because a bill touches two questions.
For "same", also give:
- home_subject: subject_1 or subject_2, written out as the subject's name. The home is the subject whose question
  is the better general statement of the shared question; when that is a tie, the one with more bills.
- ends: aligned if end_a of one matches end_a of the other, flipped if end_a of one matches end_b of the other.

Write {root}/data/axes/session2026/review/raters/rater_{n}.csv with columns pair, suggestion (same / overlap /
different), home_subject (only for same), ends (aligned / flipped, only for same), reason (one neutral sentence;
never the words pro, anti, liberal, conservative). One row per pair, every pair present once. Use Python's csv
module (python3 -I); a helper, if needed, goes in {root}/data/axes/session2026/review/work/rater_{n}/. Judge each
pair yourself; no keyword rules in code.

Check before finishing: every pair present once; values valid; home_subject is one of the pair's two subjects.
Final message, under 80 words: counts by suggestion.
