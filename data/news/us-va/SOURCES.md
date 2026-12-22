# News sources (retrieved 2026-12-21)

Searched with `governments/us-va/fetch/news_fetch.py`: each site's own WordPress search API
(`/wp-json/wp/v2/posts?search=...&after=2024-01-01`), client name "research-client", one request a second per site.
robots.txt read first for each site.

| Outlet | Host | Used | Why |
|---|---|---|---|
| Cardinal News | cardinalnews.org | yes | robots allows all |
| VPM | www.vpm.org | yes | robots blocks only ClaudeBot (a training crawler); to confirm with the user |
| WRIC | www.wric.com | yes | robots blocks only anthropic-ai, ClaudeBot, Claude-Web; to confirm with the user |
| Virginia Business | virginiabusiness.com | yes | robots blocks only ClaudeBot; to confirm with the user |
| WTOP | wtop.com | no | robots blocks Claude-User |
| Virginia Mercury | www.virginiamercury.com | no | 403 on its API; robots blocks ClaudeBot |
| GDELT DOC API | api.gdeltproject.org | no | 429 "limit requests to one every 5 seconds" on every try, even minutes apart |

Result: 1,228 entities searched (680 politicians, 548 tier-1 funders); 22,335 candidate mentions in 12,646 articles
for 537 entities (`candidates.csv`: headline, date, address, times named, one quoted sentence; no article text).
58 queries failed (timeouts, 3 refusals) and are listed in `fetch_log.txt`. Not yet judged by the two raters.
