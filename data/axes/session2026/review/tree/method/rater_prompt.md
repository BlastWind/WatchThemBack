# Rater prompt: is one topic a narrower case of the other?

Date: 2026-12-19. Two raters, blind to each other, by the user's agreement to the reorganisation (plan.md,
"Reorganisation, 2026-12-19"), which named "one two-rater run" for the topic tree. Run by scripts/raters.py with
spec.json beside this file. Agreed "narrower" pairs go into the ledger (scripts/topic_tree.py apply);
disagreements go to the user.

---

You are sorting pairs of policy topics from Virginia's 2026 legislative session. Work in {root}.

Read exactly one file: {batch_file}. Do not open any other file in the repository. No web access, no git.

Each row is a pair of topics. A topic is a neutral question with two ends (end_a, end_b). subjects_N are the
subject areas the topic is filed under; bills_N is how many bills are placed on it; shared_bills is how many bills
sit on both.

For EVERY row decide relation:
- "1 inside 2": topic 1 is a narrower case of topic 2. Every bill that belongs on topic 1 would also belong on
  topic 2, and topic 1's two ends are a narrower version of topic 2's two ends (example: "factors a home insurer
  may use to price a policy" inside "factors any insurer may use to price a policy").
- "2 inside 1": the reverse.
- "related, neither inside": they share ground, but each has bills the other would not take.
- "same": one question, worded twice (one could replace the other).
- "different": they share bills only because some bills touch two questions.
Be strict about "inside": a topic that is only partly within the other is "related, neither inside".

ends: only for "1 inside 2" and "2 inside 1" (empty otherwise): "aligned" if the narrower topic's end A is a
narrower version of the broader topic's end A, "flipped" if it is a narrower version of the broader topic's end B.

Write {out_file} with columns item, relation, ends, reason. One row per item of the batch, every item once.
reason: one short neutral sentence; never the words pro, anti, liberal or conservative. Use Python's csv module
(python3 -I, standard library); a helper script, if you need one, goes in {helper_dir}/. Judge every row
yourself: no keyword rules in code.

Check before finishing: every item present once; relation one of the five values exactly as written above; ends
filled only for the two "inside" values. Final message, under 60 words: counts by relation.
