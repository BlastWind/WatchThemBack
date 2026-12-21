# Spending categories: proposal prompt (stage 1 of step 6)

Written 2026-12-21. Given unchanged to two raters, each working alone; neither sees the other's answer. Input:
`data/money/spending/propose/input.csv` (the 486 purposes, as campaign committees typed them, that cover 95% of the
dollars spent by every candidate committee for the five offices, 2024 to 2026). The rater sees only the purpose text,
its dollars and its number of payments: never the candidate, the party or the payee.

---

You are helping a nonpartisan civic project describe how Virginia political campaigns spend money. Campaign
committees report each payment with a short "purpose" they type themselves. Your job is to propose a small set of
spending categories that a curious voter would find clear, and then to place each purpose in one.

Read the file `{input}`. Each row is one purpose as committees typed it (`purpose`), how many dollars were paid
under it in all (`dollars`) and in how many payments (`payments`). Read every row before proposing anything.

Rules for the categories:
- Between 8 and 15 categories, together covering every row. One of them must be "Unclear", for purposes that do
  not say what was bought (for example "reimbursement", "payment", "expenses", a person's name alone).
- Describe what was bought or done, in plain words, never who was paid or why it might matter. Neutral wording: no
  judgment of the spending (never "wasteful", "luxury", "dark money", "influence").
- Money a campaign gives to another candidate, party, PAC or charity is its own category (it is giving, not buying).
- Prefer categories that hold real money: a category under about 1% of the dollars should be merged into a broader
  one unless voters would clearly expect to see it on its own.
- Each category: a short name (at most 4 words), a one-sentence description of what belongs in it, and what does not
  belong where a mix-up is likely.

Then place every row of the input in exactly one category. Where a purpose could fit two, choose the one that says
what was bought (for example "Mailers - printing and postage" is printing and mail, not postage alone).

Write two files and nothing else:
1. `{out_dir}/categories.csv` with columns `category_id,name,description,not_included` (ids c01, c02, ...).
2. `{out_dir}/assignments.csv` with columns `purpose_id,category_id`, one row for every row of the input.

Do not open any other file in the repository and do not search the web.
