# Models used, 2026-12-21

Rater 1 (`../describe/`) ran all 93 batches (2,774 funders) on Opus.

Rater 2 (`check/`) ran across three model groups:
- **Opus (32 batches, 960 rows):** `batch_01.csv` through `batch_31.csv`, plus `batch_33.csv`. Stopped when the user asked to switch to a cheaper model to save tokens. Industry agreement with rater 1: 825/960 (85.9%); `supported = yes`: 362 (37.7%); blank `supported`: 0.
- **Haiku (43 batches, 1,290 rows):** `batch_32.csv`, `batch_34.csv` through `batch_62.csv`, `batch_65.csv`–`batch_67.csv`, `batch_70.csv`, `batch_72.csv`–`batch_76.csv`, `batch_78.csv`–`batch_81.csv`. Industry agreement with rater 1: 1,065/1,290 (82.6%); `supported = yes`: 318 (24.7%); blank `supported`: 14 (left unedited in the raw batch files; `funder_descriptions.py` reads the raw files directly and treats anything other than `yes` as unsupported).
- **Antigravity `flash` (18 batches, 524 rows, requested by the user as Gemini Flash to finish the paused run with minimal tokens):** `batch_63.csv`, `batch_64.csv`, `batch_68.csv`, `batch_69.csv`, `batch_71.csv`, `batch_77.csv`, `batch_82.csv` through `batch_93.csv`.
  - To save tokens and respect per-host rate limits, the 616 unique `source` / `source2` URLs cited in those 18 batches were pre-fetched once with `User-Agent: research-client` (`robots.txt` checked per host; >=1.1s per host, >=10.5s on `fec.gov`; `vpap.org` capped at 3 single pages; 449 returned readable text) into a scratch cache outside git, and each `flash` agent received its batch rows plus those pre-fetched excerpts and used `search_web` for rows without a readable or settling page. Raters remained blind to rater 1's `kind`, `industry`, and `behind`.
  - Grounding redirect URLs (`vertexaisearch.cloud.google.com/grounding-api-redirect/...`) returned by `search_web` were resolved to their direct public `Location` URLs via HTTP HEAD/GET without following redirects (224 of 226 resolved; 2 remained unresolved on `i1904` and `i2537`).
  - Industry agreement with rater 1: 442/524 (84.4%); `supported = yes`: 125 (23.9%); blank `supported`: 0; total workflow tokens across the 18 batches: 4,985,202 (1,281,190 input, 449,230 output, 3,254,782 cache read).

