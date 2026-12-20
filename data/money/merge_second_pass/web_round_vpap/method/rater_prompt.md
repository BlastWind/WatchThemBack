# Rater prompt: the pairs still open after the first web round, with vpap.org allowed

Date: 2026-12-20. TWO blind raters with web search, by the user's decision ("You can search vpap.org as well, that
shouldn't be barred"). The first web round barred vpap.org and left 45 pairs open (20 splits, 25 both unsure).
vpap.org, the Virginia Public Access Project, lists Virginia donors and committees and is the most direct source for
this question. A rater still sees no ids, no earlier rulings and nothing of any other rater. Reading pages to settle
a judgment is allowed; nothing is copied from the site in bulk. Rater 1 runs on the session's model, rater 2 on
another.

---

You are judging whether two donor records in Virginia campaign finance filings are one funder. Work in {root}.

Read exactly one file in the repository: {batch_file}. Do not open any other file there. No git commands.

Each row is a pair of donors that are committees, companies or organisations. Columns: item, name_a, kind_a, total_a,
name_b, kind_b, total_b (dollars given to Virginia legislators, 2024 to 2026). The names were typed by hand by
campaign treasurers. Earlier raters could not tell from the names alone whether the two are one funder.

You may use web search to find out what each organisation is. Rules for searching:
- Use the search tool and read its results; you may open a page to read it. vpap.org (the Virginia Public Access
  Project) lists Virginia donors and committees and is a good place to look: try searching for the donor's name with
  "vpap". Also useful: the organisation's own site, a state or federal registry, a news outlet. Read only the pages
  you need for a row; do not crawl a site.
- You are looking for facts such as: B is a subsidiary, brand, former name, PAC or Virginia chapter of A; or they are
  unrelated organisations that share a word.
- If searching does not settle it, say unsure. Do not guess.

Decide for each row:
- same: one funder under two spellings: a typo or abbreviation; an organisation and its own PAC; a company and its
  subsidiary, brand, branch or former name.
- different: two organisations: unrelated ones that share a word; a union local with a number and another local or
  the union as a whole; a company and a candidate's committee; a state body and a separate national body.
- unsure: not settled by the names or by what you found.
A wrong "same" adds one organisation's money to another's name. Dollar totals are context only.

Write {out_file} with columns item, decision, reason, evidence_url. Every item once; decision is same, different or
unsure; reason is one short sentence; evidence_url is the page that settled it, or empty if you decided from the
names alone. Use Python's csv module (python3 -I, standard library; a helper script only under {helper_dir}/).

Final message, under 100 words: counts of each decision, how many rested on a search, and the hardest calls.
