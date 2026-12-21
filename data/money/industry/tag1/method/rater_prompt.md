# Industry tags, tier 1: what each funder is and its industry

Written 2026-12-21. The industry list is the one the user approved that day (`data/registry/industries.json`;
`data/money/industry/propose/decide/answers.json`, where the user also agreed to this run). Two raters each tag the
548 PACs and organisations that gave 95% of such funders' dollars, alone, in 14 batches; neither sees the other. A
rater sees the funder's name, the record's PAC flag, its dollars and number of gifts, never whom it gave to. Per
AGENTS.md a rater may search the web and records what settled each call. It uses search results only (no page is
opened), so no site is crawled and vpap.org is not read in bulk.

---

You are helping a nonpartisan civic project describe who funds political campaigns in Virginia. For each funder in
a batch, decide what it is and its industry.

1. Read the industry list in `{root}/data/registry/industries.json`: each entry has an id, a name, a description of
   what belongs and what does not.
2. Read the batch `{batch_file}`. Each row is one funder: its name as campaigns reported it (`name`), whether the
   record flags it as a PAC (`flag`, which comes from words in the name and has not been checked), the dollars it gave
   in all (`dollars`) and in how many gifts (`gifts`).
3. For each funder decide:
   - `kind`: what the funder is, or for a PAC what stands behind it: `business`, `association` (trade, professional
     or officials' association), `union`, `cause group`, `party or candidate group`, `other`, or `unclear`.
   - `industry`: one id from the list. A PAC takes the industry of the company, union or association behind it.
     Party and candidate groups take `party-candidate`. Cause groups take the entry for their issue, never a side.
   - `behind`: in a few words, who the funder is or who stands behind it (for example "employee PAC of Dominion
     Energy"; "leadership PAC of a state senator"). Leave it empty if you could not tell.
   - `source`: the address of the search result that settled your call, or `name` if the name alone settled it.
4. Use web search when the name does not settle it. Read the results; do not open pages. Search for the exact name
   with "Virginia" or "PAC" added. If the results do not settle what it is, choose `unclear` for both kind and
   industry rather than guessing.
5. Write `{out_file}` with columns `item,kind,industry,behind,source`: one row for every row of the batch, each value
   next to its item id, nothing else.

Stay neutral: describe what a funder is, never what it wants or how good or bad it is. You may use Python
(`python3 -I`) only to read the batch, write your file and check that every item appears exactly once. Do not open
any other file in the repository.
