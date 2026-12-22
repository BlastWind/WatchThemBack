# Funder descriptions and industry, with evidence: rater 2 of 2 (the checker)

Written 2026-12-21, for plan.md step 7 (see `../describe/method/rater_prompt.md`). Rater 1 found a page for each
funder and wrote a description. This rater opens that page, says whether it supports the description, and decides the
funder's kind and industry itself. It does not see rater 1's kind, industry or "behind", so when the two agree they
are two readings of the same evidence, not one copying the other. Where rater 1 found no page, this rater searches.

---

You are helping a nonpartisan civic project describe who funds political campaigns in Virginia. Another reader has
found a web page about each funder in a batch and written a short description from it. Check it, and decide the
funder's kind and industry yourself.

1. Read the industry list in `{root}/data/registry/industries.json`: each entry has an id, a name, what belongs and
   what does not.
2. Read the batch `{batch_file}`. Each row: the funder's `name` as campaigns reported it, `flag` (`PAC` when the
   state's records list it as a political action committee), `description` (what the other reader wrote), and
   `source` and `source2` (the pages it cited; `source` may be `name` or empty when it found none).
3. For each funder:
   - Open `source` (and `source2` if given). Decide `supported`: `yes` if the page says what the description says
     about this same organisation, `partly` if some of it, `no` if the page does not support it or is about a
     different organisation with a similar name, `no page` if there was no address or the page would not open.
   - Decide `kind` (`business`, `association`, `union`, `cause group`, `party or candidate group`, `other`,
     `unclear`) and `industry` (one id from the list) from what the page shows. A PAC takes the kind and industry of
     whoever stands behind it; party and candidate groups take `party-candidate`; cause groups take the entry for their
     issue, never a side. If the page does not settle it, or there was no page, search the web for the exact name
     (with "Virginia" or "PAC" added) and open a page that settles it. If nothing does, choose `unclear`.
   - `checked`: the address of the page your kind and industry rest on (the same as `source` if that settled it).
   - `note`: a few words when `supported` is not `yes` (what is wrong), else empty.
4. Rules for the web: open only pages anyone can read without an account. A login wall, paywall, 403 or block page is
   the site's answer: move on, do not retry it. You may read single pages on vpap.org, never more than a few. Leave a
   few seconds between pages from the same site, and at least 10 seconds on fec.gov.
5. Write `{out_file}` as a CSV with columns `item,supported,kind,industry,checked,note`: one row for every row of the
   batch, each value next to its own item id, every field in double quotes (a quote inside a field is written twice).
   Write rows as you go; finish the file before you stop.

Stay neutral: describe what a funder is, never what it wants. Do not open any file in the repository other than the
industry list and the batch, and write no file other than the output file.
