# Joining names of organisations, Virginia, 2026-12-22

The rules are the user's (AGENTS.md, "how two names of organisations are joined"). The program is
`governments/us-va/normalize/join_names.py`; every ruling is in `data/ledger/rulings.csv` with the page or filing behind it.

1. **`evidence`** reads the filings. `rule_merges.csv`: names identical once abbreviations are spelled out (88 merged, 2 stopped).
   The rule never merges people, two registered committees, a name whose group paid the other, or a redacted name.
   `pairs.csv`: the other candidate pairs of donor and committee worth $5,000 or more, with counts from the committees' own reports.
2. **`queries`, `urls`** (`run_pages.sh`): one search for each of the 73 pairs the filings did not settle, then at most two pages each.
   A refusal was final. `searches.jsonl` holds the searches; the pages are in `data/evidence/us-va/pages/index.csv`.
3. **`items`**, then two Haiku raters, blind to each other and to the user's earlier answers (`method/prompt.md`, `method/spec.json`):
   221 pairs, 192 agreed. Rater 2 left one item out of batch 9; that whole batch was run again and the short file was not used.
4. **`settle`** writes the ledger, the families (`data/registry/families.json`) and the questions (`data/decide/2026-12-22-names/`).
   - "Same" needs both raters, a cited source, at least half the gifts in the committee's own reports, and no payment either way.
   - "Related" and "different" need both raters and a cited source. Two spellings of one candidate's name are not a family
     unless the other name is registered too or one paid the other.
   - A tie that would chain two families is asked about, not applied.
   - An answer of "same" the user gave when only same and different were offered is applied only where filings and raters agree.
     The others are asked again with the evidence; the first answers file is unchanged.

Weak points. Two raters agreeing is not an accuracy rate: `handcheck.csv` holds 30 agreed pairs with an empty column for a person.
Family names are a rater's wording. Most "related" rulings rest on the filings alone (the names plus the counts), with no page opened.
Donor-to-donor pairs that differ by more than an abbreviation, and pairs under $5,000, were not judged. The first evidence step
runs against the database as it was before the merges; run later, it lists fewer pairs.

Not yet consistent: for 41 family members (a group and its PAC), a merge ruled before families existed still counts both under one
funder. Their funder page says so; Money paths keeps the two apart. Asked by the user to decide (2026-12-22), Claude tried to undo
those merges in the ledger and left them: in 32 of 34 groups one donor id already holds both "X" and "X PAC", because `norm_org`
drops the word PAC. Parting them means keeping PAC in the donor key, which changes donor ids across the site.

## Closed or idle committees (the user, 2026-12-22)

`join_names.py closed` compares each donor name's gift dates with the committee's own reports. A committee whose final
report ends before the first gift, or that reported no activity in every report covering those dates, did not make the
gifts, so the pair is never merged. It rules out "same" only: a closed committee can be an earlier one of the same people
("Nick for Roanoke" and "Nick Hagen for Roanoke"). Found 2026-12-22: 9 of 222 pairs (`closed.csv`), none of them merged;
the 5 still open say so on the decision page and no longer offer "same". Weak point: gifts are dated by the receiving
committees, and the span is that of the donor's whole group of spellings.

## The open pairs, decided by Claude (2026-12-22)

The user asked Claude to decide what was left open. `join_names.py apply` reads the answers, notes included, into the ledger; those rows say
"Claude, asked by the user to decide", never "user". Of 49 open pairs, 14 are the same (a typing slip, a middle initial, an office added,
or at least half the gifts in the committee's own reports), 18 related, 1 different; 16 stay apart because the filings and pages leave
them open. No second reader checked these.
