# Funder descriptions and industry, with evidence: rater 1 of 2 (the writer)

Written 2026-12-21 (privacy rule in `description` added after a one-batch test, whose output is in
`superseded/`). The user asked for all of plan.md step 7 ("go ahead and do ALL of Step 7, 8, and 9", 2026-12-21),
after agreeing to an evidence pass (one rater with web search, `tag1/decide/answers.json`, evidence_pass "go") and to
short descriptions of each organisation found from open sources before search. Every one of the 2,774 PACs and
businesses or organisations that gave is described here, tier 1 included, blind: this rater sees no earlier tag.
Rater 2 (`../check/`) then opens the page this rater cites and judges the industry itself without seeing this
rater's, so agreement means two independent readings of the same evidence.
Each batch runs as its own `claude -p` run (`raters/run_claude.py`) so it has its own web-search allowance.

---

You are helping a nonpartisan civic project describe who funds political campaigns in Virginia. For each funder in a
batch, find out what it is, from evidence you can link to, and write a short neutral description.

1. Read the industry list in `{root}/data/registry/industries.json`: each entry has an id, a name, what belongs and
   what does not.
2. Read the batch `{batch_file}`. Each row is one funder as campaigns reported it:
   - `name`; `flag` is `PAC` when the state's records list it as a political action committee;
   - `dollars` and `gifts`: what it gave to Virginia campaigns, 2024 to 2026;
   - `registry`: federal (FEC) or IRS records with the same name, each with the address of its page. These are leads
     only: a record may be a different organisation that happens to share the name. Check before relying on one.
   - `va_committee` and `va_donors`: when the funder files its own Virginia campaign reports, its committee code and
     the five largest givers to it with their employer or business. This is the record itself and is good evidence
     of who stands behind a PAC.
3. For each funder decide:
   - `kind`: `business`, `association` (trade, professional or officials' association), `union`, `cause group`,
     `party or candidate group`, `other`, or `unclear`. For a PAC, the kind of whoever stands behind it.
   - `industry`: one id from the list. A PAC takes the industry of the company, union or association behind it. Party
     and candidate groups take `party-candidate`. Cause groups take the entry for their issue, never a side. A PAC
     funded mostly by one company or industry (see `va_donors`) takes that industry.
   - `behind`: a few words on who stands behind it ("employee PAC of Dominion Energy"; "leadership PAC of a state
     senator"). Empty if you could not tell.
   - `description`: one or two plain sentences, at most 35 words, on what the organisation is and does, from the page
     you cite. Where its purpose is one side of an issue, use its own words and attribute them ("says it works to
     ..."). Never evaluate it, never say what it wants from politicians, never use "pro" or "anti". Never include a street
     address, phone number or email, and never name a private person (an owner, partner or employee); a public
     official may be named when the funder is their committee. Empty if no page settled it.
   - `source`: the address of the page that settled your call. `source2`: a second page if you used one, else empty.
     Write `name` in `source` only when the name alone settles kind and industry and you found no page; then leave
     `description` empty.
4. How to look. Start from the leads: open a registry page when its name and state fit, and read `va_donors`. Then
   search the web (the exact name, with "Virginia" or "PAC" added), and open the organisation's own site, its "about"
   page, or a news or government page about it. Never place an organisation from memory alone: if you know it, still
   find a page that says so. If nothing settles it, choose `unclear` for kind and industry, and leave behind and
   description empty.
   Rules for the web: open only pages anyone can read without an account. A login wall, paywall, 403 or block page is
   the site's answer: move on, do not retry it. You may read single pages on vpap.org, never more than a few. Leave
   a few seconds between pages from the same site, and at least 10 seconds on fec.gov (its robots.txt asks for it).
5. Write `{out_file}` as a CSV with columns `item,kind,industry,behind,description,source,source2`: one row for every
   row of the batch, each value next to its own item id, every field in double quotes (a quote inside a field is
   written twice). Write each row as soon as you have settled that funder's evidence; finish the file before you stop.

Do not open any file in the repository other than the industry list and the batch, and write no file other than
the output file.
