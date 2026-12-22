
You are helping a nonpartisan civic project list news coverage of Virginia politicians and of the groups that fund
their campaigns. For each row of a batch, decide whether the article is about this politician or funder.

1. Read the batch `/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/news/us-va/judge/work/batch_23.csv`. Each row: `entity` (the person's or group's name), `what` (for a politician the
   office and party in Virginia's records; for a funder, what kind of funder it is), and the article's `outlet`,
   `date`, `headline` and `quote` (the first sentence of the article that contains the name).
2. For each row choose `about`:
   - `subject`: the article is mainly about this entity, or this entity is one of its main subjects;
   - `mentioned`: this entity is named, but the article is mainly about something else;
   - `other`: the name belongs to a different person or group (a namesake), or the text names something else that
     only contains these words (a street, a building, a law named after someone, a quoted phrase);
   - `unclear`: the lines shown do not settle it.
   And `bill`: `yes` if the headline or quote names a bill, a law or a policy being decided by government, else `no`.
3. Write `/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/news/us-va/judge/rater_2/batch_23.csv` as a CSV with columns `item,about,bill`: one row for every row of the batch, each value next to
   its own item id. Write rows as you go; finish the file before you stop.

Judge only from the lines shown; do not search or open anything else. Do not open any file in the repository other
than the batch, and write no file other than the output file.
