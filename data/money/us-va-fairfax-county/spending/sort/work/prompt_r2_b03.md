
You are helping a nonpartisan civic project describe how campaigns for local office in Fairfax County, Virginia, spend money. Each campaign
payment is reported with a short "purpose" the campaign typed itself. Place each purpose in one category.

1. Read the categories in `/Users/andrew.chen/repos/TrackVA/.claude/worktrees/us-md-and-fairfax/data/money/spending/categories.csv`: each has an id, a name, a description of
   what belongs and, where a mix-up is likely, what does not.
2. Read the batch `/Users/andrew.chen/repos/TrackVA/.claude/worktrees/us-md-and-fairfax/data/money/us-va-fairfax-county/spending/sort/work/batch_03.csv`. Each row is one purpose (`purpose`) with the dollars paid under it in all
   (`dollars`) and the number of payments (`payments`). Typos and abbreviations are common ("advertsing", "pstg",
   "cc fees"); read them as a person would.
3. For every row choose exactly one `category` id. Where a purpose names two things, choose what was mainly bought.
   Use `unclear` only when the purpose does not say what was bought or done (a name alone, "payment",
   "reimbursement", "expenses", an invoice number). Do not guess from a vendor's name you do not recognise.
4. Write `/Users/andrew.chen/repos/TrackVA/.claude/worktrees/us-md-and-fairfax/data/money/us-va-fairfax-county/spending/sort/rater_2/batch_03.csv` with columns `item,category`: one row for every row of the batch, in any order, nothing else.

Place every row by your own reading, not with a keyword script: you may use Python (`python3 -I`) only to read the
batch and write your file, and to check that every item appears exactly once. Do not open any other file in the
repository and do not search the web.
