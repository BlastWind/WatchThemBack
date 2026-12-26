# One politician, several records

**Why it happens.** A state gives a person a new id for each chamber, office and campaign committee. Virginia's legislature numbers Elizabeth Bennett-Parker H0334 in the House and S0135 in the Senate, and a ballot can name someone differently from their filing.

**The rule** (`raters/people.py`, the same for every government). Names that fit are only a reason to look. Two records are proposed as one person when the names fit, nothing disagrees, and something other than the name ties them: one campaign paid the other, the same seat, the same committee, or leaving one chamber and joining the other in one session. Only the name, or middle names or Jr/Sr that disagree: a page must settle it. Votes in two chambers over the same days: different people.

**Why the name is not enough.** Against the 3,395 names that ran for local office in the same filings, 102 fitted a state politician under a looser first version, among them Michael Jones with Michelle Morris Jones and James Christopher Lewis with James Calvin Lewis Jr. Those two are now tests of the rule.

**Adding a government.** `raters/join_people.py` makes the records from the standard tables; nothing to write. What it uses: names, seats, committees, days of recorded votes, who left or joined a chamber. The rule, its tests and the ledger stay the same.

**Virginia, 2026-12-22.** `pairs.csv`: 678 records, 24 pairs. 15 settled by the rule, 2 follow from those, 3 by a page we opened. 4 are open: Antwhon Suiter, Alayzia Coney and Jonathan Lucci have only a search preview that says one person (a lead, not a source), and Gregory Moulthrop (Senate 13 and Senate 32 in 2023) has nothing. That is 16 people held as 34 records. The rule gives "same" for the two joins the user made earlier (Hashmi, Rouse). Searches: `queries.csv`, `searches.jsonl` (Hound).

**Weak points.** Nobody has checked these by hand (`your_check` is empty). A person who changed their last name with no hyphen is not found. Every pair here seems to be one person, so the rule has not been shown a real pair of two people with one name inside state politics.

**Joined on 2026-12-22.** The user agreed to the rule for every government and to the 16 people it found, and asked the agent to decide the 4 open ones; the agent joined those too (ledger rows 3263 to 3284 say who decided what). No page settles the agent's four: they rest on the name, party and election in the state's own records. Hashmi and Rouse were joined earlier, so 22 people had held 46 records.

**What joining does.** The ledger folds one id into another (`raters/ledger.py`, `people()`), and every build step reads that. Votes keep the chamber they were cast in, and a bill voted on in both chambers counts once in each. Money between one person's own campaigns is not a gift, so $107,369 left the totals (Bennett-Parker, Wade, Thomas, Berry). An id is never deleted or reused: `v2.json` lists each joined id and the page sends its old address to the person. To undo a join, add a "different" ruling and rebuild.

## The 33 pairs left open, decided 2026-12-23

The user asked Claude to decide them ("do a suggestion and just accept it for me"). One agent (not two raters) searched the web for 29 of them on 2026-12-23, with Hound and, for about ten searches, the built-in search, and opened the page that settled each; Claude read its evidence. The other four differ by first name or by Jr., Sr., II or III. Result: 26 the same person, 6 different, and 1 (Kimberly Adams) not settled, which stays two records and is not in the ledger. Every reason and page is in `data/decisions/2026-12-23-us-va/decided_by_claude.csv`.

Weakest: Ian Lovejoy, Victoria Luevanos and Bill Carico rest on state campaign filings (one mailing address behind both campaigns; for Carico, one group name too), with no news page naming both runs. Tina Ramirez's page speaks of the 7th Congressional District where the state's record says House 7. The two Holly Hazards are told apart by running in two parties and two districts in one spring, not by a page that contrasts them. Ballotpedia and vpap.org refused automated reading and were not used. No person has checked these.

## Joined on 2026-12-24

The user asked for the data to be made clean and to fix what can be fixed. The rule above, run again after names damaged in the state's files were mended (`shown()` in `build_politicians.py`), found four more people held as two records: Terence McAuliffe (2013 and 2021, same seat), Sam Rasoul (his 2021 campaign for Lieutenant Governor and his House campaign paid each other), Elizabeth Belt Webster and James Leslie (same seat). "Terrance" was added to the shared list of names that mean the same. A fifth, Joseph Edward Preston, rests on a $760 payment between his two campaigns and on Wikipedia. No person has checked these five. To undo one, add a "different" ruling and rebuild.

## Maryland, 2026-12-25

`us-md/pairs.csv`: 1,032 records, 12 pairs. The rule settled six (delegates who became senators in one session). The agent settled five by a page it opened (`us-md/pages.csv`): Carl Jackson and Ariana Kelly (delegates, then senators), C. T. Wilson (delegate, elected senator in 2026; Wikipedia), Renaud Brown (candidate in 2022 and 2026; their own site), and two judges who are different people. That is ten people held as twenty records. Open: Angela McIntosh (Senate 3 in 2022, House 3 in 2026), only the name and party. The rule called Carl Jackson's two records different people, because the House printed the name once, as absent, days after the Senate had it: one stray line on a vote sheet is enough to mislead that rule. No person has checked these.
