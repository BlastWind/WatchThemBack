# Method: what the Governor and the Attorney General did in office

Built 2026-12-23 by `governments/us-va/normalize/office_acts.py` from the files `acts_fetch.py` downloads. No model judged anything. A person has not checked it.

## Weak points first

1. **An order missing from the governor's page would only show as a gap in the numbers.** There is no gap, but the last number is only as good as the last capture: Governor Youngkin's list is from the night before he left office (17 January 2026, 04:43 UTC), Governor Northam's from 15 January 2022, 04:08 UTC. We did not compare against the Virginia Register.
2. **Most opinions are scans**, so their dates were read by text recognition (tesseract). A date is used only if it falls in the month the office lists the opinion under. A misread day within that month would not be caught.
3. **An opinion's number is a file number, not a count.** Gaps are normal and do not show which requests went unanswered. The latest opinion listed is from July 2026.
4. **Clemency counts are counted by program from the reports, which print no totals.** "Restoration of civil rights" counts lines in a list, not checked for people listed twice: the report for 2022 has 26 lines that repeat another line exactly.
5. **The consumer cases list has no dates**, so a case cannot be tied to an Attorney General from the list. The office publishes no list of its other cases that we found; we did not search widely.
6. An amended order is a row of its own, so rows are more than numbers under Governor Northam.

## Files

- `orders.csv`: number, kind, date, title, governor, url. Titles are as listed. The date is the day signed, read from the document; for the 16 documents where it could not be read, the list's date. The two differ for 26 orders. For 15 of those, from January 2022, the later copy of the list is one day early (it dates orders signed on inauguration day, 15 January, to the 14th).
- `clemency.csv`: year, governor, kind, count, url. `year` is the year the report covers, mid-January to mid-January, not the year it was published. A zero is a section the report marks "None"; no row means the report has no such section. No name or detail of any person is kept.
- `opinions.csv`: number, date, attorney_general, asked_by, subject, url. Asked by and subject are as published, misspellings included. The Attorney General is whoever held the office that day (changes on 15 January 2022 and 17 January 2026).
- `cases.csv`: case, document, url, as the office's consumer page lists them.

## How clemency is counted

Reports are split at their own headings. Simple pardons: the closing sentence "will not operate to erase". Medical: "In view of". Absolute, conditional and partial: "hereby grant". Restoration of rights: one date per person. A pardon that is both conditional and partial counts once, under the heading it is printed below.

## Checks

- Orders: every number from 1 to the highest is present for each governor (Northam 84 orders and 18 directives, Youngkin 58 and 14, Spanberger 25 and 6). Titles were compared with the words of the document for every row; six fell short, five of them scans where only the last page was read.
- Clemency: for absolute, conditional and partial pardons, "hereby grant", "Given under" and "Now, therefore" give the same count in every section. For simple pardons a second phrase ("In view of") agrees in six of seven reports; the report for 2021 has 892 against 891.
- Opinions: every row on the five year pages with a document is loaded.
- 15 random rows (8 orders, 7 opinions) were set beside their documents. The seven opinions matched on date and Attorney General, and on who asked where the address block was read (six). For the orders this showed the title itself for two; the rest rest on the word comparison above.
