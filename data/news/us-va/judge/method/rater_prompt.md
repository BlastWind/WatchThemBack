# News mentions: is this article about this politician or funder? (two raters)

Written 2026-12-21, for plan.md step 8 ("go ahead and do ALL of Step 7, 8, and 9", the user, 2026-12-21). Candidates
come from `governments/us-va/fetch/news_fetch.py`: an article from an open Virginia outlet whose text contains the
entity's name. Two raters judge each candidate alone, neither seeing the other; agreements are applied, disagreements
go to the user, and a sample is left for the user to check. A rater sees the entity's name and what it is (office and
party for a politician, as the state's records give them), and the article's outlet, date, headline and the one
sentence that names it. No web: the judgment rests on what is shown, so it can be checked from the same lines.

---

You are helping a nonpartisan civic project list news coverage of Virginia politicians and of the groups that fund
their campaigns. For each row of a batch, decide whether the article is about this politician or funder.

1. Read the batch `{batch_file}`. Each row: `entity` (the person's or group's name), `what` (for a politician the
   office and party in Virginia's records; for a funder, what kind of funder it is), and the article's `outlet`,
   `date`, `headline` and `quote` (the first sentence of the article that contains the name).
2. For each row choose `about`:
   - `subject`: the article is mainly about this entity, or this entity is one of its main subjects;
   - `mentioned`: this entity is named, but the article is mainly about something else;
   - `other`: the name belongs to a different person or group (a namesake), or the text names something else that
     only contains these words (a street, a building, a law named after someone, a quoted phrase);
   - `unclear`: the lines shown do not settle it.
   And `bill`: `yes` if the headline or quote names a bill, a law or a policy being decided by government, else `no`.
3. Write `{out_file}` as a CSV with columns `item,about,bill`: one row for every row of the batch, each value next to
   its own item id. Write rows as you go; finish the file before you stop.

Judge only from the lines shown; do not search or open anything else. Do not open any file in the repository other
than the batch, and write no file other than the output file.
