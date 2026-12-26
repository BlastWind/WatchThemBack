# Maryland's money: the rules as run, what was measured, what was not checked

Built 2026-12-25 from `data/samples/25_md_cris/` by `governments/us-md/normalize/load_money.py` and the shared `build/build_money.py`, `build/build_network.py`. What raters judged (names, industries, spending) is under "Judged". Numbers are from `measurements.json`, rewritten by each build.

## Weak points first

- **4,104 gifts, $2,065,683, have no donor name in the State's file**, nearly all of 2018 to 2020 and mostly transfers between committees. The State's own search shows none either. A page says "the State's file does not name", one line for each receiver. The payer's own report often lists the payment, so many could be named later by amount and date; not done.
- **2 members have no committee**: H. Kevin Anderson, Wanika Fisher. For H. Kevin Anderson and Wanika Fisher: not found by us, not "raised nothing".
- **Eight committees were tied to seven members by an agent's reading, not checked by a person** (`confirmed_committees.csv`): the registered name is the member's in another form (M-D James, Mary-Dulany James).
- **59 of 939 committees differ from the total the State's list states**, by a dollar or more; 890 are within 1%. All together: ours $78,496,564, stated $78,748,185. The largest: Addison, Jackie Citizens to Elect +37,162; Brooks, Amy For Maryland +11,066; Chang, Mark Citizens To Elect -7,875; Chiawah, Tambei Friends of,  for Maryland House of Delegates District 23 -7,300; Cox, Dan for Governor -25,406; Dixon, (Spencer) for MD -57,365; Friends of Ly Xinzhen Brown -13,323; Henson (Johnson), Shaneka Friends of -94,476. Not explained one by one.
- **The stated totals cover 2023 to 2026 only.** 2018 to 2022 was not compared with any total; only that every row the search counts is held.
- A slate has no type of its own in the shared list and is loaded as a PAC. Thirteen slates of judges running together count as committees of candidates.
- A person is told apart by name and ZIP code. No employer or occupation is published.

## Rules

- **Period**: 14 November 2018, when the State's system starts, to the last report due (10 November 2026).
- **Whose**: committees of candidates for Senate, House, Governor, Lieutenant Governor, Attorney General, Comptroller, and judge of the Circuit, Appellate and Supreme Courts (1,452); and every other committee that gave to one of them or was paid by one, by exact name (510). A committee's office comes from its registration, else its reports, else the ballot (same name, same year).
- **A gift**: monetary, transfer, ticket, raffle, payroll, anonymous. A return is filed as a positive amount and is turned negative. Money a candidate files as their own ("Self") is under the candidate's name.
- **Left out**: In-Kind $8,168,403 in 5,620; Other Income $833,067 in 815; Other Income - Electronic Fund Transfer (EFT) $432,380 in 85; no kind given $264,225 in 80; Rebate/Refund - Electronic Fund Transfer (EFT) $132,983 in 72; Bank Interest $121,312 in 803; Rebate/Refund - Check $66,940 in 24; Rebate/Refund $35,688 in 45; Other Income - Check $10,229 in 21; In-Kind (Return) $3,494 in 8; Rebate/Refund - Credit Card $2,030 in 6; Other Income - Credit Card $103 in 1. Loans are not in these files.
- **Amended reports**: the site shows each report once, at its latest version, and its rows are the latest state. 48-hour reports count as notices of large gifts, dropped where a regular report repeats them.
- **Check of one report by eye**: Citizens for Bill Ferguson, 19 October to 10 November 2026: $41,610.00 stated, $41,610.00 here.

## Measured

| | |
| --- | --- |
| Gifts to candidates loaded | 558,430, $166,337,142.81, 1,864 of them returns |
| Payments by candidates | 160,248, $158,034,206.96 |
| Members with a committee | Senate 55 of 55; House 151 of 153 (everyone who sat since 2023) |
| Politicians with money | 1,217 |
| Lines dated outside the period, or undated | 73 |
| Lines of a loaded committee with no report we hold | 135 gifts, 80 payments |

## For a person to check

`handcheck_funders.csv`, `inspection_sample_50.csv`, `possible_same_funder.csv` (9,565 pairs that may be one donor): empty columns for a judgment.

## Judged

Two Haiku raters, blind to each other, and only what both said is applied. No person has checked any of it.

**Names** (`join_names/`). 265 spellings joined by the user's rule for abbreviations; two more were stopped by it. 196 pairs went to the raters: 165 agreed (71 same, 85 related, 1 different, 8 unclear), 31 split. In the ledger: 69 same, 57 pairs in families, 1 different. A family's name is a rater's wording. 58 questions went to the user. **The user's answers, 2026-12-26:** the same words in another order are one donor, unless one paid the other or both are registered. That made 559 rulings (`rule_merges.csv`, column `rule`) and stopped 50 pairs, 22 of them because a third spelling would have joined two names that paid each other; the first count, `same_words_other_order.csv` (338 groups, $7.9 million), did not look for payments. It settles 19 of the 58 questions, eight of them against two raters' "related". Of the rest, 9 pairs both raters settled alike were accepted, 2 are a group and its own registered PAC (related), and 28 stay apart. A weak point: a name whose words are swapped by chance would be joined ("Air Tech" and "Tech-air", $200, were); names that read as a person's never are.

**What payments were for** (`spending/`). The State has a fixed list of 149 purposes: 141 agreed, 8 split. "Other Expenses: Other" says nothing, and is most of the dollars left unclear.

**Industries** (`industry/`): 53.7% of the dollars politicians got from organisations and committees has one, short of the goal of 90%; the user stopped it there on 2026-12-26. It was 52.1% before donors' names were joined and the Comptroller's money got a kind of its own; now 16.3% was judged with no page that settles it, 3.5% has no donor name in the State's file, and 26.5% comes from 13,159 smaller donors never judged. Stopped short of it on 2026-12-25 after five runs (1,734 tries; the last run went back to 134 donors the others left unclear). Counted then: 52.1% labelled, 17.9% judged with no page that settles it, 3.8% with no donor name in the State's file, 26.3% from 13,203 smaller donors never judged. So 90% could not be reached even if every donor left got a label; about four in ten do, and the next 400 donors hold 4.0% of the dollars, so each further run would add under two points. Labels by who decided: two raters agreeing 4,308; one writer and one blind checker 26; by rule: the register of committees 869; Claude, asked by the user to decide 22; the user 7 (this counts labels another government made for donors who gave in both). A candidate's or party's committee is labelled by the State's register, by its number, or by its exact name in any word order when no other kind of committee has that name; slates and publicly financed campaigns count as candidates'.

| Run | Donors | Both raters said the same | Labelled | Unclear | Split | Taken off by the agent |
| --- | --- | --- | --- | --- | --- | --- |
| `first_2026-12-25` | 400 | 382 (96%) | 143 | 235 | 18 | 4 |
| `second_2026-12-25` | 400 | 379 (95%) | 130 | 241 | 21 | 3 |
| `third_2026-12-25` | 400 | 369 (92%) | 154 | 207 | 31 | 6 |
| `fourth_2026-12-25` | 400 | 382 (96%) | 150 | 229 | 18 | 2 |
| `named_2026-12-25` | 134 | 116 (87%) | 64 | 51 | 18 | 0 |

"Unclear" mostly means no page could be opened: the sites that list donors refuse robots, and many donors are small companies with no page. The Comptroller of Maryland ($874,649) paid public campaign financing to one campaign for Governor in 2022: it has the kind the user added for it, "Public campaign funds" (2026-12-26). Its page shows the office, not the fund; that the money is public financing rests on the office and on whom it went to, not on a page that names the gifts.
