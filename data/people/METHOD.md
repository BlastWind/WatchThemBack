# One politician, several records

**Why it happens.** A state gives a person a new id for each chamber, office and campaign committee. Virginia's legislature numbers Elizabeth Bennett-Parker H0334 in the House and S0135 in the Senate, and a ballot can name someone differently from their filing.

**The rule** (`raters/people.py`, the same for every government). Names that fit are only a reason to look. Two records are proposed as one person when the names fit, nothing disagrees, and something other than the name ties them: one campaign paid the other, the same seat, the same committee, or leaving one chamber and joining the other in one session. Only the name, or middle names or Jr/Sr that disagree: a page must settle it. Votes in two chambers over the same days: different people.

**Why the name is not enough.** Against the 3,395 names that ran for local office in the same filings, 102 fitted a state politician under a looser first version, among them Michael Jones with Michelle Morris Jones and James Christopher Lewis with James Calvin Lewis Jr. Those two are now tests of the rule.

**Adding a government.** Write its `records()` as `governments/us-va/normalize/join_people.py` does: names, seats, committees, days of recorded votes, who left or joined a chamber. The rule, its tests and the ledger stay the same.

**Virginia, 2026-12-22.** `pairs.csv`: 678 records, 24 pairs. 15 settled by the rule, 2 follow from those, 3 by a page we opened. 4 are open: Antwhon Suiter, Alayzia Coney and Jonathan Lucci have only a search preview that says one person (a lead, not a source), and Gregory Moulthrop (Senate 13 and Senate 32 in 2023) has nothing. That is 16 people held as 34 records. The rule gives "same" for the two joins the user made earlier (Hashmi, Rouse). Searches: `queries.csv`, `searches.jsonl` (Hound).

**Weak points.** Nobody has checked these by hand (`your_check` is empty). A person who changed their last name with no hyphen is not found. Every pair here seems to be one person, so the rule has not been shown a real pair of two people with one name inside state politics.

**Nothing is joined yet.** A joined pair goes in the ledger (`person`, `same`) after the user agrees. An id is never deleted or reused: the one that is folded in keeps leading to the person.
