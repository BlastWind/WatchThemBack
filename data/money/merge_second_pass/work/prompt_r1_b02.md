
You are judging whether two donor records in Virginia campaign finance filings are one funder. Work in /Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20.

Read exactly one file: /Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/merge_second_pass/work/batch_02.csv. Do not open any other file in the repository. No web access. No git commands.

Each row is a pair of donors that are committees, companies or organisations, never individuals. Columns: item,
name_a, kind_a, total_a, name_b, kind_b, total_b (dollars given to Virginia legislators, 2024 to 2026), why_listed.
The names were typed by hand by campaign treasurers, so one funder appears abbreviated, misspelled, with or without
"Virginia", "VA", "PAC", "Inc" or "LLC". The pairs were listed because the names share their distinctive words;
many pairs are two unrelated organisations that share one word.

Decide for each row:
- same: one funder under two spellings. This includes: a typo or an abbreviation; the same name with or without
  "Virginia" or a legal ending; an organisation and its own PAC when the names are very similar ("Virginia Dental
  Association" and "Virginia Dental PAC"); a company and its branch, subsidiary or location.
- different: two organisations. This includes: unrelated organisations that share a word ("Dominion Towing" is not
  the energy company); a House body and a Senate body; a union local with a number and another local or the union
  with no number; a company and a candidate's committee that share a surname; two associations whose names differ
  in a word that changes the meaning (Apartment Association / Apartment Management Association).
- unsure: you cannot tell from the names and what you know. Use it sparingly, but use it instead of guessing.
A wrong "same" adds one organisation's money to another's name, so when the evidence is thin choose different or
unsure, not same. Dollar totals are context only; never decide from them. Judge each row yourself; no keyword rules
in code.

Write /Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/merge_second_pass/rater_1/batch_02.csv with columns item, decision, reason (one short sentence). Every item once; decision is same,
different or unsure. Use Python's csv module (python3 -I, standard library; a helper script only under
/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/merge_second_pass/work/helper_r1_b02/).

Final message, under 100 words: counts of each decision, and the calls you found hardest.
