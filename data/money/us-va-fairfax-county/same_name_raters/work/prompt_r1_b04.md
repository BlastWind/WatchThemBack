
You are judging whether two donor records in campaign finance filings for local office in Fairfax County, Virginia, are one person. Work in /Users/andrew.chen/repos/TrackVA/.claude/worktrees/us-md-and-fairfax.

Read exactly one file: /Users/andrew.chen/repos/TrackVA/.claude/worktrees/us-md-and-fairfax/data/money/us-va-fairfax-county/same_name_raters/work/batch_04.csv. Do not open any other file in the repository. No web access. No git commands.

Each row is a pair of individual donors whose names match (or nearly match: a middle name or initial added) but who
gave from different ZIP codes. Columns: item, name_a, total_a, name_b, total_b (dollars given to the
county's candidates, 2020 to 2026), why_listed (whether the name is the same or only spelled closely). People move and give from home and office addresses, so a different ZIP code alone
does not make two people. The question is how likely it is that two different people in Virginia share this name.

How to judge, mainly from how distinctive the name is:
- same: the full name is distinctive enough that two different donors to this county's candidates sharing it is
  unlikely: a rare surname, a rare first-and-last combination, or a full middle name that matches. Example (made
  up): "Thaddeus Kowalczyk" and "Thaddeus J. Kowalczyk": same.
- different: the name is common enough that two different people could plausibly share it: a common first name
  with a common surname (David Frederick, John Smith, Maria Garcia, Michael Johnson), or a common surname with
  only an initial. Also different when the middle names or initials conflict (John A. Smith vs John B. Smith).
- A name spelled closely (one or two letters off): same only when it reads as a slip in typing a distinctive name; two real, different surnames are different people.
- When in real doubt, different: a wrong "same" adds one person's money to someone else's name.
Judge each row yourself; no keyword rules in code.

Write /Users/andrew.chen/repos/TrackVA/.claude/worktrees/us-md-and-fairfax/data/money/us-va-fairfax-county/same_name_raters/rater_1/batch_04.csv with columns item, decision, reason (one short sentence on how common the name is). Every item
once; decision is same or different. Use Python's csv module (python3 -I, standard library; a helper script only
under /Users/andrew.chen/repos/TrackVA/.claude/worktrees/us-md-and-fairfax/data/money/us-va-fairfax-county/same_name_raters/work/helper_r1_b04/).

Final message, under 100 words: counts of same and different, and the calls you found hardest.
