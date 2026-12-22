# The decision page

When rulings wait for the user, an agent shows them on a page instead of asking for a CSV to be filled in
(the user, 2026-12-20). The page runs on the user's own computer, the answers land in a file in the repository,
and the agent is told when the user is done.

## For an agent: how to ask

1. **Write the questions** as one JSON file per section in `<folder>/queues/`. Put the folder beside the run it
   belongs to (for example `data/money/merge_second_pass/decide/`), so the questions as asked are kept with the
   results. The format is below; `example/queues/example.json` is a template.
2. **Start the page in the background** from `app/`: `npm run decide -- <folder> [port]` (default port 8010). It
   prints the address. Tell the user the address and how many questions there are.
3. **Wait.** Each answer is written to `<folder>/answers.json` as it is given. When the user presses "I am done"
   the server writes `<folder>/submitted.json` and exits, which ends the background command. If the user says they
   are done without pressing it, read `answers.json` and stop the server yourself.
4. **Read `answers.json`** and write the rulings where they belong (the ledger, a review file). Starting the page
   again on the same folder shows the earlier answers, so the user can change them.

## A section file

```
{ "order": 1,                       sections are shown in this order
  "title": "One funder or two?",
  "about": "What these are and what happens to the ones left unanswered.",
  "stack": false,                   true lists the answers one under another (use it for long answers)
  "items": [
    { "id": "pair_funder-aaaa_funder-bbbb",
      "lines":   [ {"k": "A", "v": "the main text", "num": "small grey text after it", "url": "https://..."} ],
      "options": [ {"value": "same", "label": "Same funder", "sub": "small text under the label"} ] } ] }
```

- `id` is unique across all sections and says where the answer goes: `<kind>_<what>`, letters, digits, `-` and `_`.
- `lines` is the evidence the user needs to decide: what is being asked about, what each rater said and why, and a
  link to the page that settled it. Only `https://` links are shown.
- `options` are the allowed answers. An answer the file does not list is refused by the server.
- Every question also has a note box. A note is often a rule in the user's own words ("Jr is different from
  senior"): apply it to the similar questions and quote it in the method file.

## `answers.json`

`{ "<item id>": {"value": "<an option's value, or empty>", "note": "<text>", "at": "<time>"} }`. A question the
user did not touch is absent, and stays undecided.

## Writing good questions

- Lead with the rule, if there is one: one answer about a rule can settle many items.
- Sort each section so the items that matter most (the most dollars, the most records) come first.
- Say in `about` what happens to anything left unanswered, so the user can stop early.
- Never put a street address, phone number or email in a question.

A section that a later one replaces is listed by file name in `<folder>/retired.json`: it and its answers stay on disk, and the page no longer asks it.
