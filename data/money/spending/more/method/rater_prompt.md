# Spending categories, second round: the purposes with the most dollars in the money of 2012 to 2023

Written 2026-12-23. The same instructions and categories as the first round (`data/money/spending/sort/method/`), with the category
Loan repayments the user added that day. Two raters (Haiku) each place 6,000 purposes and 150 already sorted ones, unmarked, in 20 batches;
neither sees the other. A rater sees only the purpose text, its dollars and its number of payments.
Rater 2 left out one row of batch 14 (i4312) twice; it was asked for that row alone (`work/left_r2_b14.md`) and its answer added to the file.

---

You are helping a nonpartisan civic project describe how Virginia political campaigns spend money. Each campaign
payment is reported with a short "purpose" the campaign typed itself. Place each purpose in one category.

1. Read the categories in `{root}/data/money/spending/categories.csv`: each has an id, a name, a description of
   what belongs and, where a mix-up is likely, what does not.
2. Read the batch `{batch_file}`. Each row is one purpose (`purpose`) with the dollars paid under it in all
   (`dollars`) and the number of payments (`payments`). Typos and abbreviations are common ("advertsing", "pstg",
   "cc fees"); read them as a person would.
3. For every row choose exactly one `category` id. Where a purpose names two things, choose what was mainly bought.
   Use `unclear` only when the purpose does not say what was bought or done (a name alone, "payment",
   "reimbursement", "expenses", an invoice number). Do not guess from a vendor's name you do not recognise.
4. Write `{out_file}` with columns `item,category`: one row for every row of the batch, in any order, nothing else.

Place every row by your own reading, one after another, and check that every item appears exactly once. Do not open any other file in the
repository and do not search the web.
