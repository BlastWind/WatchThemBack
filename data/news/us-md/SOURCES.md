# News: Maryland (searched 2026-12-25 and 12-26)

## Weak points first

- The largest outlets refuse AI agents, so this is a thin and uneven slice: the suburbs of Washington, southern Maryland and one statewide site. Western Maryland and the Eastern Shore have none. No news on a page says nothing about the person.
- At most ten articles a name are judged, those that name it most often. Two Haiku raters judged each from its headline and one sentence, not from the article.
- Three sites answered 429 (too many requests) at five requests a second: The Washington Informer, Baltimore Fishbowl and Baltimore Beat. We went back at one a second, stopping five minutes at each further 429, for the politicians they had not reached. The 500 largest donors were not searched on these three.
- Southern Maryland News Net answered 403 near the end, among the donors: final, and the donors after that were not searched there. `fetch_log.txt` lists every error.
- A name of one short word is not searched.

## Searched

1,020 politicians and the 500 largest donors, articles since 2023, through each site's own WordPress search. No account, no paywall. Only the headline, the address and one sentence are kept.

| Outlet | Site |
| --- | --- |
| Maryland Reporter | marylandreporter.com |
| Baltimore Fishbowl | baltimorefishbowl.com |
| The Southern Maryland Chronicle | southernmarylandchronicle.com |
| Montgomery Community Media | mymcmedia.org |
| Source of the Spring | sourceofthespring.com |
| Southern Maryland News Net | smnewsnet.com |
| The Washington Informer | washingtoninformer.com |
| Baltimore Beat | baltimorebeat.com |
| Baltimore Jewish Times | jewishtimes.com |

The outlets that refuse us, and those with no search a program can use, are in `governments/us-md/record.md`. Left out by choice: Montgomery Perspective (opinion), The Lexington Leader, The DC Line.


## Results (2026-12-26)

13,402 mentions found in 8,254 articles, of 678 politicians and donors. 3,538 were judged, by two Haiku raters each; they agreed on 3,132 (89%), which is not an accuracy rate.

| Outlet | Judged | Shown | Agreed: someone else, or cannot tell | Held | Raters differ |
| --- | --- | --- | --- | --- | --- |
| Maryland Reporter | 1,059 | 611 | 163 | 99 | 186 |
| The Washington Informer | 495 | 272 | 178 | 6 | 39 |
| Montgomery Community Media | 485 | 293 | 111 | 32 | 49 |
| Baltimore Fishbowl | 450 | 291 | 96 | 32 | 31 |
| Southern Maryland News Net | 438 | 107 | 239 | 50 | 42 |
| The Southern Maryland Chronicle | 368 | 175 | 118 | 37 | 38 |
| Source of the Spring | 115 | 76 | 25 | 2 | 12 |
| Baltimore Beat | 85 | 44 | 27 | 9 | 5 |
| Baltimore Jewish Times | 43 | 12 | 26 | 1 | 4 |
| All | 3,538 | 1,881 | 983 | 268 | 406 |

- **Held**: 244 the raters marked as a possible accusation, and 24 more found by reading (`judge/held.csv`): the shown articles with a word of accusation in them, and one item for each of 307 names below the members. One of the 24 is a namesake, and one has a street address for a headline. No one has read the other shown items.
- Held and split ones wait for the user, as 674 questions in `decide/queues/1-news.json`. None is on a page.
- Some shown items say little: a company named in passing, or in sponsored text.
- `judge/rater_1`, `judge/work` and `judge/items_of_the_stopped_run.csv` are what is left of a run stopped half way. Nothing uses them. The run in force is `judge/full_2026-12-26/`.
