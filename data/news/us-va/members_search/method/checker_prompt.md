# Search-first news for all Virginia General Assembly members — Pass 2 (Verifier)

Written 2026-12-21 (Option A: lightweight Flash verifier auditing resolved member news articles).

---

You are auditing gathered news articles for sitting Virginia General Assembly members for TrackVA, a strictly nonpartisan civic tool.

For each member, you receive their `member_id`, `name`, `chamber`, `party`, `district`, and a list of gathered articles with **resolved direct URLs**, `date`, `outlet`, `headline`, `about`, and `summary`.

## Your job for each member
Review every article and decide which ones to **keep** vs **drop**:
- **Drop** an article if:
  1. It is a **directory/bio/campaign page** rather than journalism (e.g., `ballotpedia.org`, `wikipedia.org`, `virginiageneralassembly.gov`, `vpap.org` committee/member profile, campaign `.com` donate page, Facebook/LinkedIn/X profile);
  2. It appears to be about a **namesake** or another state's politician rather than this Virginia legislator;
  3. The URL is an **unresolved redirect** (`vertexaisearch.cloud.google.com/...`) or clearly mismatches the stated outlet/headline;
  4. It is a **duplicate** story URL for the same member, or non-neutral editorializing not supported by the headline/outlet.
- Only run a targeted `search_web` check if a specific article looks doubtful/ambiguous (namesake risk). Do NOT re-search clear, reputable Virginia journalism URLs.
- For every kept article, independently confirm `about` (`"subject"` or `"mentioned"`).
- Return `keep` (list of `{index, about}` for kept articles) and `note` (brief reason for any drops, else `""`).

Do not read or write any repository files. Return all members via `finish`.
