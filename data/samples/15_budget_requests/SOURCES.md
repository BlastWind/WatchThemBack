# 15_budget_requests sources

All retrieved 2026-12-23 by `governments/us-va/fetch/budget_fetch.py` (one request a second, client name `research-client`). Base: https://budget.lis.virginia.gov. Every address with its time, status and size: `fetch_log.csv`. The files are in `raw/`, not in git.

| Saved as (`raw/<year>-<session>/`) | Address |
|---|---|
| stages.html | /amendments/{year}/{session}/ : which bills and stages exist |
| members.html | /mbramendments/{year}/{session}/ : the site's code for each member. 2012 to 2015 redirect (302), so there is none |
| {bill}.html | /amendments/{year}/{session}/{bill}/Introduced/MR/ : every request, by member, with title and totals |
| {bill}.pdf | /get/amendmentpdf/{number}/ : the "Patron Order PDF" of the same requests, with fund and explanation |
| single/{bill}_{item}_{number}.html | /amendment/{year}/{session}/{bill}/Introduced/MR/{item}/{number}/ : one request, only where the PDF did not give its text |

- robots.txt: the site has none (the address answers with its "can't find the page" page, 2026-12-23).
- Terms: none found. The footer says "Copyright Commonwealth of Virginia, 2026. All rights reserved."
- Sessions 2024/2 and 2023/2 redirect: no amendments page. 2021/2, 2021/3, 2022/2 and 2026/2 have no "Member Request" stage. The site lists sessions back to 1996; we took 2012 on.
- The site's "Create a Report" page, tried once with three requests, answered 500 and was not used.
