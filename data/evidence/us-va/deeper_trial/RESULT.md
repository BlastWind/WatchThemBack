# One layer deeper: a trial on 10 funders, 2026-12-22

**Result: no new claim passed.** Neither the unopened search results nor the links inside pages filled an empty section.

Asked for by the user on 2026-12-22. Code: `raters/deeper.py` (`raters/pages.py ... links` keeps an article's links).
Prompts and settings: `method/`. Every claim and its fate: `claims.csv`. Pages asked for: `pages/index.csv`.

- **Who:** of the 274 funders with published evidence, 111 have neither `stake` nor `dispute`. Sorted by money and cut into
  ten equal bands, one from each: the largest whose industry was not taken yet. `items.csv` was fixed before any page was
  opened. These are the hardest cases; the 137 with only one of the two empty were not tried.
- **(a) Unopened results** of searches already logged, at most 4 a funder; **(b) links** in the articles already read,
  ranked by words of the empty section, at most 5 a funder, one layer.
- Only pages that name the funder went to the writer: 6 of (a), none of (b), about 3 funders. The writer drafted 2 claims,
  both about the Democratic Governors Association, neither about Virginia. The checker refused both.
- Cost: about 6 minutes with the page visits, $0.011 of Haiku at list price.

## Why, and what looks better

- Links in these articles mostly go to front pages, tables and other subjects, not to a document about the funder.
- Unopened results rank low for a reason: most do not name the funder.
- 75 of the 111 have a page **we already read** that names them and was cut at 6,000 characters, with words such as "bill",
  "permit" or "lawsuit" in the part the writer never saw (165 pages). Example: the Virginia Society of Anesthesiologists'
  newsletter, on nurse anesthetists' scope of practice. A word count, not yet tested with a rater.
- 35 of the 111 had a `stake` or `dispute` drafted that was not published: 25 claims were only "partly" supported as worded.

## Corrected during the trial

Two links led to web.archive.org copies of news stories, one of a site that refuses us (WTOP). A copy is no way round a
refusal: the text was deleted, the rows removed from the index, and archive sites are now barred in the code.
