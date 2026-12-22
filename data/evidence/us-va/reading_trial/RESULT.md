# Reading more of the saved pages: a trial on 30 funders, 2026-12-22

**Result: the cut at 6,000 characters is not why sections are empty.** All 20 drafted claims quote words the first run's
writer had already been shown. About a third of the text shown (175,000 of 499,000 characters) was new, and it gave no claim.
What little was gained came from asking a second time, about the empty sections only.

Code: `raters/reading.py`, `best_passages` in `raters/evidence.py`. No web requests. Prompts and settings: `method/`. Every claim: `claims.csv`.

- **Who:** 248 of 274 funders lack `stake`, `dispute` or both. 178 of them have a page naming them with a word of the empty
  section in a part not shown before. By bands of money and different industries: 20 of the 76 lacking both, 10 of the 102
  lacking one. `items.csv` was fixed before any rater ran.
- **What the writer saw:** the best passages of whole pages, 40,000 characters a funder, and 7 refused drafts (6 funders).

| | Drafted | Accepted | Held (may be an allegation) | Refused ("partly") |
|---|---|---|---|---|
| More text | 15 | 5 | 7 | 3 |
| Reworded drafts | 5 (2 of 7 dropped) | 1 | 1 | 3 |

17 of the 30 funders got no claim, with a reason written for each. Most often the pages are about a parent, a namesake or another state.

## Claude's reading of the 14 that passed the checker (not the user's hand check)

None is false to its page. Of the 6 accepted, 3 are useful:
- Airbnb, `stake`, twice: the 2025 compromise behind HB 2383 and SB 1402, and its monthly reporting to localities
  (vaco.org). One of the two is the reworded draft.
- Micron, `dispute`: Manassas extended its tax incentive to 2035 (potomaclocal.com). Useful, but it is a stake, not a dispute.
- Not useful: CVS (a general sentence on its politics), RAGA Action Fund (a gift put under `stake`; the state's record has it),
  Virginia Education Association (does not say which veto it is about).

Of the 8 held, 5 look worth a ruling: Huntington Ingalls (a $3.5 million hiring-discrimination settlement, 2020), AT&T (data
breaches, a multistate settlement, 2026), Bloom Energy (IPO lawsuit settled for $3 million, 2024), Republic Services (Clean
Water Act, Pennsylvania) and Freedom Virginia (its words on the governor's veto of the drug-price board). Weak: McGuireWoods
(from Wikipedia), Virginia Education Association (an opponent's opinion), and Bloom's second claim, which repeats the first.

## If it were run on all 248

Scaled up from a sample that was picked to be promising, so likely too high: useful new claims on the page for about 15
funders, and about 65 more held for the user. About $1.60 of Haiku at list price and 35 minutes at 3 parallel.

## Not verified

- No control run: the same old text shown twice was not tried, so "asking again" is the likely cause, not a proven one.
- 7 refused drafts are too few to judge rewording.
- Pages shared by a fight, and the state's record, were not shown to the raters.
- One checker file was not valid JSON; it was set aside (`.unreadable`) and its one funder asked again.
