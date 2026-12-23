# The money network: the rules as run, what was measured, what was not verified

> **Updated 2026-12-23: the money of 2012 to 2023 is loaded too** (`PERIOD_FROM` is 2012-01-01). The figures below describe the first
> build, of 2024 to 2026, and are kept as they were measured; today's are in `measurements.json`. What changed in the method:
> the graph shows edges of $25,001 or more (`FLOOR`), names have a page from a total over $5,000 to one name (`PAGED`), and
> `network/pay/<id>.json` holds every single payment behind a total of more than one.

Built on 2026-12-21 by `governments/us-va/normalize/build_network.py`, checked by `test_network.py`. Inputs are the same
files as `data/money/SOURCES.md`; nothing new was fetched. No model judged any record: every step is a fixed rule or a
ruling already in the ledger. Numbers are from `measurements.json`, which each build rewrites, unless marked "one-off".

## Weak points first

- **"No Virginia filing" can be wrong.** A donor not tied to a registered committee gets `ends: no-filing`. 736 such
  donors ($19.2M to other committees) resemble a registered committee and wait for a ruling, "Dominion Energy" and
  "Clean Virginia" among them. For these, no filing means "none tied by us".
- **Dollars must not be added across steps.** The same dollar is counted at each committee it passes. The $704.6M total
  is the sum of all receipts, not money that entered politics. Platforms make this plain: ActBlue Virginia lists a
  giver, and the campaign may list the same giver again. ActBlue's outgoing side is nearly empty here, because
  campaigns list the people and not ActBlue.
- **8,794 people have ids that are not saved.** They gave to no candidate the site had loaded, so the register has no
  id for them. The register is shared by every copy of the repository, so this build only reads it unless run with
  `--keep-ids`. Until then those ids can shift when files change. Run `--keep-ids` before publishing.
- **Ties through rulings rest on rulings about funders, not committees.** $37.1M (2,920 gifts) is tied because the
  ledger already calls two spellings one funder. Most of those rulings are not the user's own: "House Democratic
  Caucus" = "Virginia House Democratic Caucus" is two raters agreeing. The spellings were read through once by the
  agent that wrote the rule, for the 70 committees with the most dollars out; no false tie was seen. No person checked.
- **An exact name can still be the wrong body.** A committee may carry its sponsor's exact name, and earlier names of a
  committee count too (AFSCME's Working Families Fund is tied to the union's plain name this way).
- **Some large-report gifts may be lost.** 822 large-report lines were dropped because a regular report covers their
  date, with no line there of the same date, amount and donor. One-off count before the period filter: 730 lines,
  $4.5M; for 126 of them ($1.08M) the committee's regular reports hold no line of that amount at all. The largest is
  $500,000 from The League of Credit Unions to the Virginia Credit Union PAC. They may be corrections or lost gifts.
- **A few gifts may count twice**: one-off, 22 gifts ($36,054, $10,000 of it a test account since removed) are in more
  than one kept report, mostly ActBlue large reports filed twice, and 5 large-report lines ($17,000) have a twin
  within ten days in a regular report.
- **The person flag is the state's.** 264 spellings ($527,209) read as a committee but are flagged individual. They are
  kept as filed, so a page may call a PAC a person. The largest: HCA for Good Government ($30,000), Building A
  Remarkable Virginia PAC, CONNOLLY FOR CONGRESS ($25,000 each), Friends Of Mountain States ($20,000), Friends of
  Ballad Health PAC ($19,223), Dominion Energy Dominion Energy PAC ($15,000). All are in `flagged_individuals.csv`.
- Cash gifts itemised on Schedule A only: no in-kind gifts (Schedule B), loans or small unitemised gifts.
- The links to cfreports.elections.virginia.gov follow the site's pattern and were not opened.

## Rules

- **Reports.** `build_money.py`'s own functions: the latest version per `ReportUID`; a large-contribution (or
  large-expenditure) line is dropped when a kept regular report of that committee covers its date; dates from
  2024-01-01 to the last submission. The Department's test accounts (names such as "XXX_CAB-1879_TEST Vendor Filer")
  are left out: 9 committees.
- **Donor ids and merges** are the funder pages' own: the same hash, register and ledger. The build counts where it
  differs from `funder_merge`: 0.
- **Tying a donor to a committee.** The name must equal, after case, punctuation and Inc/LLC words are dropped, a name
  exactly one committee has filed under since 2024. The word PAC stays, so "Altria" is not "Altria PAC". Failing that,
  a ledger ruling: a `committee` ruling (none yet), or a spelling that reads as a PAC or party in a funder group tied to
  exactly one committee. The company's own name in that group stays a separate node with the same `funder_id`.
- **A donor named like the committee it gives to** stays apart ($339,423): it is usually the organisation behind it.
- **People** are named when their gifts across the network reach $1,000 (the site's own floor is $100). A committee's
  page also folds people under $1,000 to that committee into `individuals_small`.
- **Graph floor: $5,001.** Exactly $5,000 is the commonest large gift: a $5,000 floor means 13,674 edges, past 1.5 MB.
- `kind` committee with an empty `code` is a donor whose name reads as a committee but is not tied to one here.
- `ends` is never `not-disclosed` and `links` is empty: both wait for research with a source.

## Measured

| | |
|---|---|
| Committees | 4,940 (4,068 candidate, 687 PAC, 118 party, 44 referendum, 19 out-of-state, 4 inaugural); 2,583 with itemised gifts in the period |
| Gifts | 1,265,350 lines, $704,570,998 (before dropping repeats and other dates: 1,383,626 lines, $1,134,807,197) |
| Nodes, flows | 47,649 nodes, 121,654 flows; 33,732 people named of 305,430 |
| `graph.json` | 6,050 nodes, 10,000 edges, $541.8M, 1.41 MB; node files 26.6 MB, largest 2.7 MB (ActBlue Virginia) |
| Tied by exact name | 1,065 donor names, 12,398 gifts, $106.5M |
| Tied by ruling | 382 donor names, 2,920 gifts, $37.1M |
| Not tied, listed | 772 pairs, 736 donors, $19.2M (`possible_committee_donors.csv`) |

Schedule A sums equal the report's own Schedule G total on all 2,398 kept reports of July 2025, the one month on disk.

## Questions for the user

`data/decide/2026-12-22/queues/1-committee-donors.json`: two rules (abbreviations, 32 pairs; names flagged individual),
the 60 pairs with the most dollars, and two pairs the page's builder came across ("VA Future Generations PAC" and
"Dominion Energy Dominion Energy PAC"). Each shows how many of the gifts the committee itself reports paying.
Unanswered, a donor and a committee stay separate. An answer goes in the ledger as entity `committee`, `id_a` the
donor id, `id_b` `va-cf-<code>`. The file is not rewritten once `answers.json` exists.

## What payers say against what receivers say

`crosscheck.csv`: every pair of committees where either reports money from the first to the second. Payers report
$198.8M (Schedule D), receivers $143.6M; $115.1M matches gift by gift (same amount, within 45 days). Schedule D is never
added to the network. "Why" is the first rule that fits, not a finding.

| Why | Pairs | Receiver minus payer |
|---|---|---|
| Agree within $1 | 3,879 | $0 |
| Payer is a platform forwarding others' gifts (ActBlue) | 644 | -$56.3M |
| Payer lists the same amounts to another payee name | 2,890 | +$20.5M |
| Receiver lists the same amounts under another donor name | 3,496 | -$15.3M |
| Receiver's latest report ends before the last payment | 610 | -$6.5M |
| Payer's latest report ends before the last gift | 284 | +$2.4M |
| Payer does not call it a contribution | 231 | -$0.9M |
| Payer calls it in-kind | 22 | -$0.3M |
| Payer has no payment lines | 93 | +$0.2M |
| Receiver has no gift lines | 47 | -$0.04M |
| Not explained | 1,166 | +$2.9M and -$1.8M |

## Against the rough script's figures

| Fact | Rough | Here | Why |
|---|---|---|---|
| Virginia Future Generations PAC received | $7.19M | $6,737,605 | Not fully traced. Without dropping large-report repeats it would be $11.96M; every distinct gift in any version of any report gives $6.90M |
| ... from Altria; from Sports Betting Alliance | $125,000; $675,000 | the same, same four dates | |
| ... paid to the House Democratic Caucus | $3.86M | $3,400,000 | Six payments, each found on both sides. $900,000 more is large-expenditure repeats; how the rough figure got $3.86M was not traced |
| ... to Friends Of Don Scott | none | none, on either side | |
| Friends Of Don Scott to the caucus | $6.476M | $5,626,000 | Ten payments, each found on both sides. The $850,000 difference equals the lines in replaced report versions. A further $100,000 is listed from "Don Scott for Virginia", kept apart |
| Sports Betting Alliance total | $4.38M | $4,309,940 | $50,000 is only in a replaced report and $21,500 is dated before 2024 |
| House Majority Forward to Virginians for Fair Elections | $39.48M | $39,480,000 | |
