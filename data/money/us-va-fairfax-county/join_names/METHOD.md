# Joining donors' names, Fairfax County, 2026-12-25

`raters/join_names.py us-va-fairfax-county`, only for donors who gave to this county's politicians (`names_asked_from` in `build.json`: at least one of a pair gave $500 or more). Rulings: `data/ledger/rulings.csv`.

**Weak points first**

- Two raters agreeing is not an accuracy rate. `handcheck.csv` waits for a person.
- Names that share no word are not compared by code. Seven such pairs were added by eye (`extra_pairs.csv`); others were surely missed.
- Several restaurants of one company (Coastal Flats, Sweetwater Tavern, Artie's, Ozzie's and others) are separate donors here. No name ties them.
- Two of the "same" rulings rest on one gift of $2,500 each on the same day (Coastal Flats, Sweetwater Tavern). They may be two branches of one restaurant.
- **A program fault wrote 14 bad rows to the ledger** (3879 to 3884 name no committee and do nothing; 3891 to 3898 tied eight donors to a family that is not theirs). The ledger is append-only, so they stay; rows 3899 to 3906 withdraw the eight, and 3907 on carry the raters' rulings under the right ids.

**What was done**

1. The state's rulings apply here first. A committee has the same code in both, so the ledger's rulings on `va-cf-...` are read for this county's copy (`committees_registered_with`). Six pairs already ruled were not asked again.
2. By the user's abbreviation rule: 8 merges.
3. 74 pairs to two Haiku raters, blind to each other, with the filings and pages found by 62 searches: 64 agreed (34 same, 13 related, 6 different, 11 unclear), 10 split.
4. A tie that would chain two families is asked about, not applied (Northern Virginia Realtors PAC and the state Realtors PAC).
5. 23 pairs wait for the user: `data/name_questions/us-va-fairfax-county/queues/1-names.json`. Until answered they stay apart.

People: `../same_name_raters/METHOD.md`.
6. One committee that changed its name (PAC-21-00082, Virginia Criminal Justice Reform until January 2022, Justice For All since) is one donor, by rule.
7. `build_money.py` dropped a ruling when the spelling that links two names appears only in another government. It now follows the chain (two SEIU spellings were left apart).
