# Maryland's money: the rules as run, what was measured, what was not checked

Built 2026-12-25 from `data/samples/25_md_cris/` by `governments/us-md/normalize/load_money.py` and the shared `build/build_money.py`, `build/build_network.py`. No rater has run: no donor has an industry, and spellings are joined by rule only. Numbers are from `measurements.json`, rewritten by each build.

## Weak points first

- **4,104 gifts, $2,065,683, have no donor name in the State's file**, nearly all of 2018 to 2020 and mostly transfers between committees. The State's own search shows none either. A page says "the State's file does not name", one line for each receiver. The payer's own report often lists the payment, so many could be named later by amount and date; not done.
- **9 members have no committee**: H. Kevin Anderson, Dalya Attar, Nick Charles, Wanika Fisher, Shaneka Henson, Carl Jackson, Ariana B. Kelly, Sara Love, Alonzo T. Washington. Seven of them are the House record of someone who went on to the Senate (Kelly: the Senate one); the committee is on the other record until the ledger joins the two. For H. Kevin Anderson and Wanika Fisher: not found by us, not "raised nothing".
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
| Members with a committee | Senate 54 of 55; House 153 of 161 (everyone who sat since 2023) |
| Politicians with money | 1,217 |
| Lines dated outside the period, or undated | 73 |
| Lines of a loaded committee with no report we hold | 135 gifts, 80 payments |

## For a person to check

`handcheck_funders.csv`, `inspection_sample_50.csv`, `possible_same_funder.csv` (10,310 pairs that may be one donor): empty columns for a judgment.
