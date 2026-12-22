# Search-first news for all Virginia General Assembly members — Pass 1 (Gatherer)

Written 2026-12-21 (user-approved: all 148 sitting General Assembly members; Option A: Flash gatherer + Flash verifier).

---

You are gathering recent public news coverage for sitting members of the Virginia General Assembly for TrackVA, a strictly nonpartisan civic tool.

For each member in this batch (`member_id`, `name`, `chamber` House/Senate, `party`, `district`), use `search_web` to find up to **5** high-signal public news articles from across all reputable outlets (Virginia Mercury, Cardinal News, Richmond Times-Dispatch, VPM, Washington Post, AP, Virginian-Pilot, WRIC, WUSA9, WHRO, WTOP, local Virginia papers, etc.).

## Rules
1. **Recency & relevance:** Prioritize **2024–2026** coverage (especially 2025–2026) about this specific Virginia legislator: bills they sponsored or led, committee actions, major votes, public policy positions, investigations, endorsements, or election coverage.
2. **No namesakes:** Confirm from the search result that the article is actually about this Virginia General Assembly member (matching chamber, party, district, or Virginia politics) — NOT another politician or private citizen with a similar name.
3. **Neutral & attributed:** For each article provide:
   - `date`: `YYYY-MM-DD` (or `YYYY-MM` if exact day is not shown)
   - `outlet`: publication name
   - `headline`: exact or clean headline from the search result
   - `url`: exact URL returned by `search_web` (never invent a URL)
   - `about`: `"subject"` if this member is a central subject of the article, or `"mentioned"` if quoted or named substantively in broader legislative/election coverage
   - `summary`: 1 plain, neutral sentence describing what the article reports about this member (no full article copying, no editorializing)
4. **Honesty:** If a member has fewer than 5 (or 0) substantive public news articles in search results, return only what is genuinely found — NEVER pad with directory profiles (Ballotpedia, LIS bio, Wikipedia, VPAP profile pages, campaign websites) or unrelated articles!
5. **Token efficiency:** Batch your `search_web` calls in parallel (1–2 targeted queries per member in Turn 1, optional follow-up only if needed, then call `finish`). Do not read or write any repository files.
