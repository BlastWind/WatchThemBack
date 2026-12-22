
You are helping a nonpartisan civic project describe who funds political campaigns in Virginia. For each funder in
a batch, decide what it is and its industry.

1. Read the industry list in `/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/registry/industries.json`: each entry has an id, a name, a description of
   what belongs and what does not.
2. Read the batch `/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/industry/tag1/work/batch_01.csv`. Each row is one funder: its name as campaigns reported it (`name`), whether the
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
5. Write `/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/industry/tag1/rater_1/batch_01.csv` with columns `item,kind,industry,behind,source`: one row for every row of the batch, each value
   next to its item id, nothing else.

Stay neutral: describe what a funder is, never what it wants or how good or bad it is. You may use Python
(`python3 -I`) only to read the batch, write your file and check that every item appears exactly once. Do not open
any other file in the repository.
