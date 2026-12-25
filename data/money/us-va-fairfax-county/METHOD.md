# Money for Fairfax County: how it was loaded, measured, and where it is weak

2026-12-25. `python3 -I build/build_money.py us-va-fairfax-county`; the rules are in `governments/us-va-fairfax-county/normalize/load_money.py` and `ballots.py`. Numbers: `measurements.json`.

## Weak points first

- **Most of what paid for the November 2019 campaigns is missing.** Files are read from January 2020. Seats last won in 2019 are the clearest case; everyone now in office has won since.
- **Not counted:** gifts too small to itemise ($1,136,631), goods and services ($2,104,096), loans ($465,348), as the reports state them.
- **July to December 2026 is mostly not filed.** Those reports are due 15 January 2027.
- **Two records for what is probably one person.** Kyle McDaniel ran for the Springfield seat in 2019 and at large in 2023, both under the filed name Robert Kyle McDaniel. The committees share no address, phone, email or payment, so our rule keeps them apart (stage 7 settles it).
- **Nine people on a ballot have no committee found:** Bowen, Billger, Dudik, McGovern, Peters and Thomas (soil and water, 2019), Mosley, Ononiwu and Tompkins (School Board, 2019). That is "not found by us": they may have filed only before 2020. McGovern's committees for the House of Delegates are left out.
- **A gift is itemised by the filer.** Donors are grouped by name and ZIP code; 301 pairs of names wait in `possible_same_funder.csv` for stage 7.

## Whose committee is it

A candidate committee is ours when its filing names one of the county's offices and a person on a ballot for it in November 2019 or later. The office is free text; `seat()` reads it. A last name is enough only when the filing names the seat. A School Board filing with no district and no "at large" is taken for another county's. No address is used. Result: 114 committees of 103 people. The list was read through once by the agent that made it, and by nobody else.

- Added by hand, both people on our ballots: CC-19-00019 (Ryan McElveen, for Chairman, June 2019 primary) and CC-25-00765 (Ilryong Moon, for Braddock supervisor, 2025). In each case a filing shows the money of one committee moving to the person's other one.
- Rachna Sizemore Heizer's School Board committees are joined to the member in `confirmed_committees.csv`: each paid the next.
- Left out: committees for other offices (Patrick Herrity's two for Lieutenant Governor, several for the House of Delegates and the Senate), and committees for our offices whose candidate reached no ballot we loaded: the June 2019 primary's, those who withdrew, those of earlier office holders, and two opened in 2026 for the 2027 election (CC-26-00364, CC-26-00015).

Other committees (176) are kept only when their exact name is a donor to, or was paid by, one of ours. Large sums between statewide campaigns come in this way; they are in the network of donors, never in a county politician's total.

## Counting

- Latest version of each report: 1,551 kept of 1,949.
- **Check against the reports' own totals (Schedule G): 1,191 regular reports, gifts and payments, no difference in any.**
- Of 289 lines in notices of large gifts, 288 were dropped because a regular report covers their date; 277 of those were found again there line by line.
- 1,730 lines are dated outside January 2020 to now, all of them in 2018 or 2019, in reports filed since. Seven lines ($75,648) moved between one person's own campaigns and are not gifts.
- Loaded: 16,832 gifts, $7,100,580; 15,702 payments, $8,413,089.
- ActBlue Virginia is a payment service: no committee of ours reports a gift from it, and each reports the donor.

## The files

- Values are quoted, and quotes inside a value are not escaped, so a csv reader breaks 83 rows of `Report.csv`. Rows are split at `","`. Every row of 84 months then has the right number of columns.
- Days are written `2023-07-01 00:00:00` in some months and `07/01/2023` in others.
- 42 of 84 `Report.csv` files are not UTF-8.
- 5,584 reports are "Large Expenditure Report"; they are not read. None is from a committee of ours.
- Schedules B (goods and services) and C were not fetched.
