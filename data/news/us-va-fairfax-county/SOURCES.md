# News: Fairfax County (searched 2026-12-25)

## Weak points first

- The outlets that cover the county most refuse AI agents, so this is a thin and uneven slice: most of what is here is from Annandale Today and the
  Connection Newspapers. A person with few articles may only live outside Mason District.
- Raters saw the headline and one sentence, not the article. An accusation deeper in an article is not caught.
- Two raters agreed on 1,025 of 1,139 (90%) about whom an item is about. Agreement is not an accuracy rate; no person has checked a sample.
- At most 10 articles for each person or group are judged and shown. "Kyle McDaniel" is held as two records, so their articles appear on both.
- Capitals or short names match too much (Commonwealth PAC, The Impact Fund): nearly all of those were turned down as `other`.

## Method

`raters/news_fetch.py` searched each outlet's own search for every politician and the largest donors that are not private people (570 names, also by nickname), from
2020 on, client name `research-client`, at most 5 requests a second to a site. 10,141 mentions in 7,498 articles. One query failed (`fetch_log.txt`).
Street addresses, phones and emails were taken out of the quotes. `build/build_news.py items` picked 1,139; two Haiku raters judged each alone
(`judge/method/`): whom it is about, whether it alleges wrongdoing, whether it names a bill.

Both said it is about or names them: 767. Of those 52 are held for the user: 26 where either rater saw an allegation, and 27 an agent added on reading
the rest (one is in both): crimes, funeral notices, likely namesakes, the county named as a place (`judge/held.csv`). The 114 splits wait too.
All 166 are in `decide/queues/1-news.json`; none is shown until answered. 715 are shown.

## Outlets

| Outlet | Host | Used | Why |
| --- | --- | --- | --- |
| Annandale Today | annandaletoday.com | yes | robots.txt allows us |
| Cardinal News | cardinalnews.org | yes | allows us |
| Connection Newspapers | www.connectionnewspapers.com | yes | allows us; its own story search (Ellington), each article opened |
| Falls Church News-Press | www.fcnp.com | yes | allows us |
| Potomac Local News | www.potomaclocal.com | yes | allows us |
| The Zebra | thezebra.org | yes | allows us |
| Washingtonian | washingtonian.com | yes | allows us |
| FFXnow, ALXnow, ARLnow, Tysons Reporter, Fairfax Times, WTOP, Virginia Mercury, InsideNoVa, WJLA, NBC Washington, Virginia Business, VPM, WAMU, Blue Virginia, The Center Square, Greater Greater Washington, Patch, Local DVM, WSET | - | no | robots.txt refuses AI agents by name |
| Sun Gazette | - | no | robots.txt refuses everyone |
| Gazette Leader | - | no | 403 |
| Reston Journal, Centreville Now, WUSA9, Fox 5, DCist, Red Virginia News, Vienna Today | - | no | no search service we can use |
| Dogwood, The Bull Elephant, Royal Examiner, The Burn, Asian Fortune | - | no | left out by choice: partisan, or little about the county |
