# News mentions: is this article about this politician or donor? (two raters)

Written 2026-12-21 for the first government, made shared 2026-12-25 with the question `alleges` added. A rater sees the name, what it is, and the article's
outlet, date, headline and the one sentence that names it. No web: the judgment rests on what is shown, so it can be checked from the same lines.
Agreements are applied. Splits, and every row either rater marks as an allegation, wait for the user (build/build_news.py questions).

---

You are helping a nonpartisan civic project list news coverage of {place} politicians and of the groups that fund
their campaigns. For each row of a batch, decide whether the article is about this politician or funder.

1. Read the batch `{batch_file}`. Each row: `entity` (the person's or group's name), `what` (for a politician the
   office and party in the records; for a funder, what kind of funder it is), and the article's `outlet`,
   `date`, `headline` and `quote` (the first sentence of the article that contains the name).
2. For each row choose `about`:
   - `subject`: the article is mainly about this entity, or this entity is one of its main subjects;
   - `mentioned`: this entity is named, but the article is mainly about something else;
   - `other`: the name belongs to a different person or group (a namesake), or the text names something else that
     only contains these words (a street, a building, a law named after someone, a quoted phrase);
   - `unclear`: the lines shown do not settle it.
   A politician here holds or ran for a local office in the place named above, and later may have run for another. The same name with a different
   job, town or state is a namesake: `other`. A donor's name is often a common phrase: `other` unless the lines show this group.
   And `alleges`: `yes` if the headline or quote says or suggests that any named person or group did something criminal, corrupt or improper, or was
   charged, sued for it, arrested or investigated; a prosecutor or sheriff doing their work on such a case counts too, because the accused is named.
   Else `no`. A dispute over policy is `no`.
   And `bill`: `yes` if the headline or quote names a bill, a law or a policy being decided by government, else `no`.
3. Write `{out_file}` as a CSV with columns `item,about,alleges,bill`: one row for every row of the batch, each value next to
   its own item id. Write rows as you go; finish the file before you stop.

Judge only from the lines shown; do not search or open anything else. Do not open any file in the repository other
than the batch, and write no file other than the output file.
