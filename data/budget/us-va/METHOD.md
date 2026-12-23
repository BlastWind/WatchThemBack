# What each member asked for in the budget: method

`requests.csv`: one row for each "Member Request" amendment to a budget bill as introduced, 2012 to 2026 (19,897 rows). `counts.csv`: counts for each bill. Fetched 2026-12-23. No model was used.

## Weak points first

1. **Whether a request succeeded is not shown.** The site lists committee-approved and conference amendments separately, without a member's name, and numbers them afresh. It has no link from a request to them. We do not infer one.
2. **No member ids for 2012 to 2015**: the site has no list of member codes for those years. For 2016 to 2022 an id is given only to people who also sat in 2023 to 2026, so a blank there means "not in our list".
3. **A request is not a cost estimate or a sum to add up.** Many are placeholders, several members ask for the same thing, and House and Senate requests repeat each other. Blank dollars mean the site shows none ("Language Only"), not zero. The text of such a request can still name a sum: tax changes (item 0) often do.
4. **Two publications of the site disagree in places.** The list decides which requests exist. A few are only in the list and a few only in the PDF (4 in 2023 HB1400; those are not in the table). For 13 requests the fund split does not add up to the list's total: the total is kept and the split is blank.
5. **29 requests with dollars have no fund split**, and 14 have no explanation. In 2012 to 2014 the site gave several requests one number, so 70 rows share a `url` with another row, and that page may show the other request. Their text is used only when patron and money agree.
6. **About 418 explanations say only "self-explanatory".** The change itself is in the amendment's language, which the table does not hold.
7. Explanations over 600 characters are cut and end in "…" (2,114 rows).
8. Only the chief patron is recorded. The PDFs also name co-patrons for some Senate requests; they are not loaded.
9. "Floor Request" amendments, made later in the chamber, are a separate stage and are not loaded.

## How

- Patron, item, number, title and yearly totals: the bill's list page. Reductions are printed in brackets and stored as negative (419 rows have one).
- General fund (`gf_`) and nongeneral fund (`ngf_`) dollars and the explanation: the PDF, read with `pdftotext` (a program from poppler; Python itself uses only its standard library). Where the PDF lacks the request, or is a scan (2016 SB30), its own page is read.
- `year_1`, `year_2`: fiscal years as printed. A fiscal year ends on 30 June of that year. `session` is the calendar year; 2020 includes the special session's HB5005.
- Left out: 336 rows entered under a governor's name or under "(Not Categorized)", and exact repeats.
- `member_id`: the site's own code for the printed name in that session (H386 is H0386 in the legislature's files), accepted when our list has that id under that surname. From 2023, a member missing from the site's list (such as Bulova and Brewer) is matched by surname, chamber and printed initial on that session's roster, if exactly one fits.

## Checks

- The site prints no totals. The list and the PDF were compared: the numbers of requests are equal for 36 of 47 bills; the rest differ by 1 to 12, and the scan cannot be counted.
- Where a split is given, general and nongeneral dollars add up to the list's total in every row (the build requires it).
- 20 random rows were compared with their own pages by separate code (4 of them reductions): patron, title, dollars and explanation agreed on all 20.
- Match rate, as a share of requests:

| Session | House requests | matched | Senate requests | matched |
|---|---|---|---|---|
| 2026 | 1,070 | 99.9% | 983 | 100% |
| 2025 | 861 | 100% | 841 | 100% |
| 2024 | 1,293 | 100% | 976 | 100% |
| 2023 | 976 | 100% | 791 | 100% |
| 2022 | 883 | 94.1% | 760 | 100% |
| 2021 | 517 | 75.4% | 450 | 100% |
| 2020 | 981 | 69.2% | 699 | 99.6% |
| 2019 | 604 | 54.5% | 519 | 86.5% |
| 2018 | 651 | 52.2% | 525 | 85.7% |
| 2017 | 382 | 36.9% | 363 | 85.4% |
| 2016 | 598 | 35.3% | 540 | 78.3% |
| 2015 | 442 | 0% | 382 | 0% |
| 2014 | 594 | 0% | 570 | 0% |
| 2013 | 412 | 0% | 376 | 0% |
| 2012 | 428 | 0% | 430 | 0% |

The one blank since 2023 is "Bulova" (House, 2026, one request): two members with that name are on the 2026 roster.

## Run again

    python3 -I governments/us-va/fetch/budget_fetch.py
    python3 -I governments/us-va/normalize/budget_requests.py

If the second command lists single pages still to fetch, run both again.
