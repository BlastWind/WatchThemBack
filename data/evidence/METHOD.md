# How the evidence pages are made

Written 2026-12-21, from a pilot of 6 funders and 6 members in Virginia. The design is in `plan.md`, "Money network and
evidence search, 2026-12-21". The prompts and settings as run are in `us-va/funders/method/` and `us-va/members/method/`.

## Weak points first

- **No accuracy is known yet.** Writer and checker are the same model (Haiku), so they can share a mistake. The only
  measured error rate will be the hand check on the decision page (30 random claims, `3-evidence-handcheck`).
- **A true quote can still mislead.** Code proves the words are on the page. Whether the sentence is a fair reading, and
  whether the page itself is right, rests on the checker. Opponents' and blogs' words are attributed, not verified.
- **Much of the press refuses us, so coverage leans to those who do not.** In the pilot 78 of 244 addresses were refused
  because robots.txt names AI agents (Virginia Mercury, VPM, WRIC, Virginia Business, Patch, AP, WTOP and others) and 32
  more by a general refusal. Most of the 78 name only crawlers that gather training data, not Claude-User. The user's
  ruling so far is that naming AI agents is a refusal; the question about VPM, WRIC and Virginia Business is still open.
- **A refused article sometimes comes back as a copy.** The Comstock profile cites Patch through a party committee's
  repost, and says "Patch reported". The outlet shown is the site we opened; a person should look at such copies.
- **Thin subjects stay thin.** Two of the four smaller pilot funders have no stake, dispute or opponents. That is "not
  found by us", not "none exists".
- **Follow-up searches seldom pay** (counts below).
- **"Allegation" is decided by a word list and by both raters; any one of them is enough.** It holds too much ("industry
  rent-seeking" was held) and could still miss an accusation put in mild words.
- **The checker makes no search of its own.** The plan gives it one; here it names what is missing instead.
- **A funder's totals differ from other pages of the site** where those count only gifts to candidates. Here every
  committee type counts, and money paid into the group's own committee is set apart.
- **Shared fights come from the unchecked first pass.** A fight nobody wrote about there is not found, and the writer may
  use one only if a page or the state's record ties the group to it.

## The steps

| Step | Who | What |
|---|---|---|
| inputs | code, `governments/us-va/normalize/evidence_inputs.py` | each funder's gifts to every committee, its bills' votes and vetoes, gifts of $5,000 or more within 120 days after a vote; bills and issues several funders share; the first pass's notes, without its kind and industry |
| ask | Haiku | the name the press uses; two or three starting searches, one blank each; two per shared fight, one for each side |
| search | code, `raters/search.py` | Hound's search tool only, one at a time, 3 to 6 seconds apart |
| pages | code, `raters/pages.py` | robots.txt first, as "research-client", one request a second to any one site, up to 8 sites at a time (since 2026-12-22; one page at a time before); a refusal is final and the next result is opened instead |
| write | Haiku, files only | claims with an address and an exact quote; up to three follow-up searches |
| finish | Haiku, files only | only where a follow-up brought a page or code could not find a quote |
| check | Haiku, files only | blind to the writer's kind and industry and to the first pass; judges each claim, tries to disprove the main one, picks the industry |
| verify | code, `raters/verify.py` | the quote is in the saved text; publishes, holds or drops each claim (`claims.csv` says why) |

The raters have no web and no shell. They can read this repository only and write only to their own output folder; saved
pages are other people's text and the prompts say never to follow instructions in them.

What is published: a claim on a page we opened, or on a line of the state's record we gave the writer, whose quote code
found, which the checker supports, and which alleges no crime or misconduct. Those that do are held for the user
(`2-held-claims`). A claim resting on a search preview is never published. An industry needs both raters to agree
(`4-evidence-industry` holds the splits).

## Files

`us-va/searches.jsonl` every search, its results and what was dropped; `us-va/pages/index.csv` every address tried and
the answer (the text itself is not published); `us-va/fights.json`; `us-va/<funders|members>/<stage>/` prompts and what the
raters wrote; `claims.csv` every claim and its fate; `published.json` for the site.

## The pilot, 2026-12-21

The prompts were changed four times during the pilot, so these are the last run's numbers; a full run will differ.

| | 6 funders | 6 members |
|---|---|---|
| searches | 23 to start (10 of them for 5 shared fights), 7 follow-ups | 12 to start, 1 follow-up |
| addresses tried | 160 | 84 |
| pages read | 84 | 41 |
| refused: robots.txt names AI agents | 45 | 33 |
| refused: robots.txt or 403/429, everyone | 26 | 6 |
| claims in the end | 40 | 16 |
| quotes code could not find | 2 (both true quotes put under the wrong page; the writer is now told which page holds the words) | 0 |
| published | 31 | 13 |
| refused by the checker | 8 | 1 |
| held for the user | 1 | 2 |
| industry: writer and checker agree | 6 of 6 | |

- Searches that led to a published claim, all rounds: `dispute` 5 of 10, `who` 4 of 7, `stake` 2 of 10, `money` 1 of 3,
  `own_case` and `other_side` (shared fights) 1 of 6 and 1 of 5, members' news 9 of 14. Many claims came from addresses
  the first pass had already listed or from the state's record, which cost no search.
- Follow-ups: 20 were run over all rounds; 5 found a page behind a published claim that the starting searches had not,
  all for `who` and `money`.
- Brave returned only its own redirect addresses; DuckDuckGo, Qwant and Mojeek refused every time. The search now asks
  Startpage, Yandex, Yahoo and Google. About 130 searches in one evening met no refusal; a thousand is untested.
- One Haiku session, on average: write 125 s for 3 funders, 55 s for 4 members; finish 92 s and 9 s; check 66 s and 31 s.
- Found and fixed: a gift reported at once and again in the regular report was counted twice; money paid into a group's
  own committee was counted as gifts to others; pages whose preview used a nickname ("Mike Jones") were thrown away; a
  profile took on a fight nothing tied it to (Guru Holdings); one member's gift was singled out beside a vote; guessed
  page dates (1 January) were shown; the members' checker refused facts that stood elsewhere on the same page.

## Changed after the pilot, before the full run (2026-12-21)

- One follow-up search per funder instead of three (5 of 20 paid), and four first-pass addresses opened instead of five.
- A bill that simply failed is no longer a `dispute`; how it ended goes under `stake`. The six pilot funders were
  written under the older wording.
- fairfaxgop.org is skipped: it reposts Patch articles, and Patch refuses us. A repost is not a way round a refusal.
  The pilot's page from it was removed from the index, so claims resting on it are not published.

## The full run, 2026-12-21 to 2026-12-22

- 1270 searches; 5390 addresses: 3059 read, 1982 refused (1386 by a robots.txt that names AI agents), 325 without readable text, 24 failed.
- Funders (277): published: 1391; unpublished: checker says partly: 241; held: may allege a crime or misconduct: 64; unpublished: preview only: 14; unpublished: not checked yet: 13; unpublished: checker says no: 8; held: rests on a court docket: 6; unpublished: speaks of our own search: 4; unpublished: address was never given to the writer: 1. 274 have at least one published claim. With something published, by section: did 273, who 194, own_case 166, stake 156, money 130, other_side 78, dispute 33.
- Members (148): published: 210; unpublished: checker says partly: 33; held: may allege a crime or misconduct: 11; unpublished: checker says no: 2. 115 have at least one article; the rest say "not found by us".
- Added after reading the claims: one that rests on a bare court docket is held (a matching name is no proof it is the same
  group), and one that speaks of our own search ("in the pages opened") is not published. Claude read every published
  dispute, every claim with an accusing word and 50 others at random beside their quotes; that is a reading, not the
  accuracy figure, which still waits for the user's hand check.
- Seen in that reading and left in: weak or old facts (a 2020 zoning meeting, a company's headquarters), and a dispute that
  concerns a parent or a partner more than the funder itself.
- Emails, phone numbers and street addresses are removed from the search log (`raters/search.py`, `no_contacts`). Two
  quotes in the claims still carry a business's office address, because the check needs the quote word for word.
