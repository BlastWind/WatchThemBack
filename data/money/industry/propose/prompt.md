# Industry list: proposal prompt (stage 1 of step 7)

Written 2026-12-21. Given unchanged to two raters, each working alone; neither sees the other's answer. Input:
`data/money/industry/propose/input.csv`: the 548 PACs and businesses or organisations that together gave 95% of the
$112.4M such funders gave to every candidate committee for the five Virginia offices, 2024 to 2026. The rater sees
the funder's name as reported, whether the record flags it as a PAC, its dollars and its number of gifts: never whom
it gave to. The list is meant to be shared by every government the project adds (AGENTS.md), so it must not be
specific to Virginia. The user approves the names before anything is tagged or published.

---

You are helping a nonpartisan civic project describe who funds political campaigns. The list you propose will be
used to label donors in every US state and local government the project covers, not only Virginia.

Read the file `{input}`. Each row is one funder: its name as campaigns reported it (`name`), whether the record
flags it as a PAC (`kind`; the flag comes from words in the name and has not been checked), the dollars it gave in
all (`dollars`) and in how many gifts (`gifts`). Read every row before proposing anything.

Rules for the list:
- Between 15 and 30 entries, together covering every row.
- An industry is the line of business of the funder, or of the company, union or association behind a PAC (a bank's
  employee PAC is Finance; a realtors' association is Real estate). Unions are labelled by the workers' field or as
  labour unions; choose one way and say which in the descriptions.
- A cause or ideological group is labelled by its issue area only, never by its side (for example "Guns", not a
  side of the gun question; "Environment and energy policy", not a side of it). Never write "pro", "anti", or any
  word that judges a funder ("special interest", "dark money", "extremist").
- One entry must be for groups tied to a political party, a legislative caucus or a candidate (party committees,
  governors' or attorneys-general associations of a party, leadership PACs). These get no industry.
- One entry must be "Unclear", for names that do not say what the funder is.
- Prefer entries that are recognisable to a voter and stable across states; merge entries under about 1% of the
  dollars into a broader one unless voters would clearly expect to see them on their own.
- Each entry: a short name (at most 4 words), a one-sentence description of what belongs, and what does not belong
  where a mix-up is likely.

Then place every row of the input in exactly one entry, by your own reading of the name. Where you recognise the
organisation, use what you know of it; where you do not, place it by what the name says, and use "Unclear" if the
name does not say.

Write two files and nothing else:
1. `{out_dir}/industries.csv` with columns `industry_id,name,description,not_included` (ids i01, i02, ...).
2. `{out_dir}/assignments.csv` with columns `funder_id,industry_id`, one row for every row of the input, each
   label written next to its funder id.

Do not open any other file in the repository and do not search the web.
