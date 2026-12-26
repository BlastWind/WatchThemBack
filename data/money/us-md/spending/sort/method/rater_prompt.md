# Spending categories, Maryland

Written 2026-12-25 from the prompt of 2026-12-21; the categories are the shared list (data/money/spending/categories.csv). Two raters, blind to each other, each place all 149 purposes. The raters see the purpose, its dollars and its number of payments, never the candidate or the payee.

---

You are helping a nonpartisan civic project describe how Maryland political campaigns spend money. Each campaign
payment is reported under a category and a purpose picked from the State's own fixed list, written here as "category: purpose". Place each purpose in one category.

1. Read the categories in `{root}/data/money/spending/categories.csv`: each has an id, a name, a description of
   what belongs and, where a mix-up is likely, what does not.
2. Read the batch `{batch_file}`. Each row is one purpose (`purpose`) with the dollars paid under it in all
   (`dollars`) and the number of payments (`payments`). Read both halves; where they point to different categories,
   what was bought is the part after the colon.
3. For every row choose exactly one `category` id. Where a purpose names two things, choose what was mainly bought.
   Use `unclear` only when the purpose does not say what was bought or done (a name alone, "payment",
   "reimbursement", "expenses", an invoice number). Do not guess from a vendor's name you do not recognise.
4. Write `{out_file}` with columns `item,category`: one row for every row of the batch, in any order, nothing else.

Place every row by your own reading, not with a keyword script: you may use Python (`python3 -I`) only to read the
batch and write your file, and to check that every item appears exactly once. Do not open any other file in the
repository and do not search the web.
