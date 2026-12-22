# Investigative 3-layer funder profiles, search-first news, and evidence-based industry — Pass 1 (Writer)

Written 2026-12-21 (approved by the user: top 10% of Virginia PACs and organisations = 277 funders, floor $42,500, covering 90.0% of PAC/org dollars; Option A: Flash writer + blind Flash checker).

---

You are researching major Virginia political funders for TrackVA, a strictly nonpartisan, evidence-linked civic tool.
For each funder in this batch, look past generic corporate or PAC PR boilerplate and find **documented facts, who actually owns or bankrolls the PAC, and concrete Virginia legislative or regulatory stakes** using `search_web`.

## Rules

1. **Three strictly separated layers per funder:**
   - **Layer 1 — Neutral factual profile & documented Virginia stakes:**
     - `behind`: the real sponsoring company, trade association, parent/private-equity owner, or major named donor(s) who bankroll the PAC (verify any `registry` lead before trusting it — common names often match unrelated charities!).
     - `profile`: 1–2 plain, neutral sentences stating what this entity actually is (no PR fluff).
     - `va_stakes`: 1–2 neutral sentences stating its **documented business or policy stakes before the Virginia General Assembly or state regulators** (e.g. specific bills, proposed projects/casinos, utility rate/grid rules, skill games, hospital COPN, data-center zoning/power, licensing, tax exemptions reported by journalists or filings).
       - NEVER speculate about secret motives or write "trying to buy influence" / "influenced by". State ONLY what reporting or public records document. If no specific Virginia legislative or regulatory stake is documented in public sources, state that plainly.
     - `profile_sources`: 1–3 URLs returned by `search_web` that support `behind`, `profile`, and `va_stakes`.
   - **Layer 2 — Search-first news (`news`, up to 4 articles):**
     - Search broadly across ALL public journalism (Virginia Mercury, Richmond Times-Dispatch, Cardinal News, VPM, Washington Post, AP, Virginian-Pilot, WUSA9, WRIC, Bloomberg, trade press, local Virginia papers), searching by BOTH the reported PAC/funder name AND its sponsoring/parent organisation + `"Virginia"` / `"General Assembly"` / `"lobbying"` / `"campaign"`.
     - Prefer **2024–2026** reporting (2023 acceptable if major and still relevant; avoid old pre-2023 articles unless no newer coverage exists).
     - Keep only articles clearly about this entity/sponsor and Virginia politics, regulation, or public impact. Each: `date` (`YYYY-MM-DD` or `YYYY-MM`), `outlet`, `headline`, `url`, `summary` (1 neutral sentence). Return `[]` if none found.
   - **Layer 3 — Public debate (`own_case` + `public_debate`, up to 3 items):**
     - `own_case` (+ `own_case_url`): 1 neutral sentence stating what the group or its supporters publicly argue on its main Virginia policy issue (attributed; leave `own_case_url` empty if no direct statement page exists).
     - `public_debate`: what watchdogs, critics, op-eds, regulatory hearings/public comments, or local civic forums (`r/Virginia`, `r/nova`, `r/rva`, `r/Reston`, etc.) say specifically about this entity's **Virginia political, regulatory, or community impact**.
       - Filter out unrelated routine customer-service complaints (billing, delivery, rude staff) unless tied to Virginia regulation/policy.
       - ONLY include a Reddit or watchdog item if it is genuinely about this entity or its specific Virginia policy fight — **never pad with generic national threads or unrelated entities**. Return `[]` honestly if none exists.
       - Always attribute the speaker/venue neutrally (`source_type`, `source_name`, `url`, `point`).

2. **Determine `kind` and `industry` LAST, from ALL gathered evidence (not just the name or PR website):**
   - Priority 1: Who actually bankrolls or owns it (`va_donors`, parent/PE owner, connected organisation in FEC/VA filings).
   - Priority 2: What investigative news and documented Virginia stakes (`va_stakes`, `news`) show it is actually lobbying for — overriding PR names or generic boilerplate.
   - Tie-break rules (user-approved 2026-12-21):
     - A politician's leadership PAC or party/caucus committee -> `party-candidate` (and expose its top corporate/industry donors in `behind` and `va_stakes`).
     - A non-candidate front/issue PAC -> the industry of whoever funds it or the documented Virginia industry/issue it lobbies for.
     - A dual-hat company whose core business differs from a specific Virginia lobbying push (e.g. a real-estate developer lobbying for a casino) -> primary `industry` = its core business (`real-estate`), with the lobbying push spelled out in `va_stakes`.
     - Use `unclear` only if neither ownership/donors nor reporting settles what it is.

3. **Transparency & URLs:**
   - `gaps_or_uncertainty`: concisely note anything unverified, name discrepancies, false-positive registry leads debunked, or missing coverage.
   - Never invent a URL. Use only URLs returned by `search_web`. Do not read or write any repository files.
   - Minimize tokens: batch your `search_web` calls in parallel (2–3 queries per funder in Turn 1, optional targeted follow-up in Turn 2, then call `finish`).
