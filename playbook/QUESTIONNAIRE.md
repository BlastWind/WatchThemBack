<!-- Exported on 2026-12-23 from the maintainer's playbook doc, so that every contributor can read it. AGENTS.md wins where the two differ. -->

# Data Transparency: Does this government have the records we need?

The agent for a government says what the government has, finds which data it publishes, works out which views we can show, then writes the conclusion. No loading starts before the conclusion is done.

## How to answer

Give every data item in step 2 one status, a link to the page or file that shows it, the years covered and the date checked. Open the source and try a small sample. A search preview or memory is not evidence.

| Status | Use it when | Whose gap is it? |
| --- | --- | --- |
| Published as data | A file or service a program can read | No gap |
| Published, needs scraping | It is on web pages or PDFs only | Partly theirs |
| Recorded, not reachable | It exists behind a login, a block, a fee or a records request | Theirs |
| Not kept | It was recorded and later removed | Theirs |
| Not recorded | An official source says, or the full record shows, that nobody writes it down | Theirs |
| Not found by us | We looked and cannot say more | Ours |
| Does not apply | This government has no such thing | No gap |

“Not recorded” needs proof. Without proof, the answer is “not found by us”.

## The government

| Field | Answer |
| --- | --- |
| Name and Open Civic Data id |  |
| Parent government |  |
| Voting bodies, and number of seats in each |  |
| Session or years covered |  |

## Step 1: What does this government have?

These answers decide which data to look for. A “no” means the matching data does not apply, which is not a gap.

| If this government has… | Yes or no, and which | Then also look for |
| --- | --- | --- |
| More than one voting body, such as a House and a Senate |  | Every B and C item, once for each body |
| More than one kind of bill: bills, ordinances, resolutions, zoning cases, budgets |  | Every B item, once for each kind |
| Parties |  | P3 |
| Committees |  | C1 to C4 |
| An executive who signs or vetoes |  | B9 |
| Elected offices that do more than vote, such as attorney general, comptroller or sheriff |  | R1 to R4, once for each office |
| Ballot questions that voters decide directly |  | Q1 to Q3 |
| Campaign filings held by another government |  | Every M item, from that government |
| Registered lobbyists |  | N3 |
| Budget requests made by members |  | N4 |

A **bill** here means anything a voting body decides by vote. Leave out routine votes, such as approving minutes. A **ballot question** is decided by voters, so no politician has a vote on it.

## Step 2: Which data can we get?

This is everything we would want in an ideal record. Fill in the last two columns. **Core** data feeds a main view; **Extra** data makes a view richer.

### Years

Answer these before the other items. The Playbook’s “Which years to cover” says how to choose.

| ID | Data we want | Type | Status | Source, years, date checked |
| --- | --- | --- | --- | --- |
| Y1 | The first and last year published, separately for bills, votes, election results, gifts and payments | Core |  |  |
| Y2 | How long each office’s term is, and when today’s holders were elected | Core |  |  |
| Y3 | Whether each gift has its own date, or only the date of the report it is in | Core |  |  |
| Y4 | When campaign reports are due, and which recent months are not in yet | Core |  |  |
| Y5 | What changed between those years: district lines, number of seats, or the layout of the files | Extra |  |  |
| Y6 | The years we propose to load for votes and for money, why, and whose winning campaign would be missing | Core |  |  |

### People

| ID | Data we want | Type | Status | Source, years, date checked |
| --- | --- | --- | --- | --- |
| P1 | Every elected office, the area it covers, and who holds it now | Core |  |  |
| P2 | Everyone who ran for each office, their votes, and who won | Core |  |  |
| P3 | The party of each politician | Core, if parties |  |  |
| P5 | An official photo of each office holder | Extra |  |  |
| P6 | One id for a person across offices and terms | Extra |  |  |
| P7 | The dates each person took and left office | Extra |  |  |

### Bills and votes

| ID | Data we want | Type | Status | Source, years, date checked |
| --- | --- | --- | --- | --- |
| B1 | A full list of bills: number, title, date introduced | Core |  |  |
| B2 | Each bill’s outcome, and where it stopped | Core |  |  |
| B3 | Who introduced each bill: a member, staff or an applicant | Core |  |  |
| B4 | The final vote count | Core |  |  |
| B5 | How each member voted in the final vote, by name | Core |  |  |
| B6 | A summary or the full text | Core |  |  |
| B7 | Which section of law the bill changes | Extra |  |  |
| B8 | Every step in the bill’s history, with dates | Extra |  |  |
| B9 | What the executive did: signed, changed or vetoed | Extra |  |  |

### Offices that do more than vote

Answer once for each such office. The answers make up its role card, explained in the Playbook tab.

| ID | Data we want | Type | Status | Source, years, date checked |
| --- | --- | --- | --- | --- |
| R1 | The office’s powers, with the law that gives each one | Core, if such offices |  |  |
| R2 | A dated list of what the office did under each power: cases, opinions, audits, vetoes | Core, if such offices |  |  |
| R3 | Whether that list is complete, or only what the office chose to announce | Core, if such offices |  |  |
| R4 | The names the office holder goes by, and relatives in public life with the same name | Extra |  |  |

### Committees

| ID | Data we want | Type | Status | Source, years, date checked |
| --- | --- | --- | --- | --- |
| C1 | Every committee and who sits on it, with dates | Core, if committees |  |  |
| C2 | Which bills went to each committee | Core, if committees |  |  |
| C3 | How each member voted in committee, by name | Core, if committees |  |  |
| C4 | How each member voted in subcommittee, by name | Core, if subcommittees |  |  |

### Ballot questions

| ID | Data we want | Type | Status | Source, years, date checked |
| --- | --- | --- | --- | --- |
| Q1 | The text and date of each question | Core, if ballot questions |  |  |
| Q2 | The result | Core, if ballot questions |  |  |
| Q3 | Money given for and against | Core, if ballot questions |  |  |

### Money

| ID | Data we want | Type | Status | Source, years, date checked |
| --- | --- | --- | --- | --- |
| M1 | Each campaign committee, and which politician it belongs to. Money goes to “Friends of Jane Smith”, so we need the link to Jane Smith | Core |  |  |
| M2 | Each gift to a candidate: donor, amount, date | Core |  |  |
| M3 | Each gift to a PAC or party: donor, amount, date | Core |  |  |
| M4 | A list of registered PACs and parties | Core |  |  |
| M5 | Each payment a committee made: to whom, how much, what for | Core |  |  |
| M6 | Which report replaces which, so a corrected report is not counted twice | Core |  |  |
| M7 | Who the donor is: an id, employer or occupation. Without one, the same donor appears under many spellings | Core |  |  |
| M8 | The smallest gift that must be reported, and the total of gifts below it | Extra |  |  |
| M9 | Donated goods or services, and loans | Extra |  |  |

### Around the record

| ID | Data we want | Type | Status | Source, years, date checked |
| --- | --- | --- | --- | --- |
| N1 | News outlets that cover this government and that programs can read | Extra |  |  |
| N2 | Public pages that say who a group is: its own site or its registration | Core |  |  |
| N3 | Lobbying filings that name the client and the bill | Extra |  |  |
| N4 | Budget requests, by member | Extra |  |  |
| N5 | The terms, limits and update schedule of every source above | Core |  |  |

## Step 3: Which views can we show?

Look up each view’s data in step 2 and fill in the last column. This follows from step 2; it is not a new judgment.

- **Full:** all the data it must have is published, including data we need to scrape.
- **Partly:** that data exists only for some years, bodies or kinds of bill. Say which.
- **No:** any of that data is missing.
- **Does not apply:** step 1 ruled it out.

### Politicians

| View | Must have | Better with | If it is missing, still show | Result here |
| --- | --- | --- | --- | --- |
| Who is in office | P1 | P3, P5, P7 | Nothing: every other view starts here |  |
| Who ran and lost | P2 | P3 | Office holders only |  |
| Elections on a profile | P2 |  | The office they hold now |  |
| Votes cast, day by day | B5 | C3, C4 | Bills they introduced, from B3 |  |
| How often they broke with their party | B5, P3 |  | Their votes, with no party comparison |  |
| Which way they lean, by topic | B5, B6 |  | Bills they introduced on each topic |  |
| Bills they introduced | B1, B3 | B2 | Nothing |  |
| Money raised, and largest donors | M1, M2, M6 | M7, M8, M9 | The gap, and who holds the filings |  |
| How the campaign spent its money | M1, M5, M6 |  | Money raised only |  |
| What they did in office, for offices that do more than vote | R1, R2 | R3, B9 | The office’s powers, and a line saying its work is not tracked yet |  |
| News about them | N1 |  | A list of outlets that could not be read |  |
| Money raised in each quarter | M1, M2, Y3 | Y2, Y4 | The total, with its dates |  |

### Bills and topics

| View | Must have | Better with | If it is missing, still show | Result here |
| --- | --- | --- | --- | --- |
| List of bills, with outcome | B1, B2 | B3 | The list without outcomes, from B1 |  |
| Bill timeline | B8 | C2, B9 | The outcome only, from B2 |  |
| Final vote, member by member | B5 | P3 | The vote count only, from B4 |  |
| Committee vote, member by member | C3 or C4 | C1 | Which committee had the bill, from C2 |  |
| What the bill does | B6 |  | The title only |  |
| Which law it changes | B7 |  | The summary only |  |
| What the executive did | B9 |  | The outcome only |  |
| Topic page: its bills and two ends | B1, B6 | B2 | Nothing: a title is too little to judge |  |
| Topic page: where each member stands | B5, B6 | C3 | The topic’s bills, without members |  |

### Money web

| View | Must have | Better with | If it is missing, still show | Result here |
| --- | --- | --- | --- | --- |
| Wall of politicians | P1 | P3, P5 | Nothing |  |
| Donor bubbles: money to politicians | M1, M2, M6 | M7 | Money to groups only, from M3 |  |
| Donor bubbles: money to groups | M3, M4, M6 | M7 | Money to politicians only, from M2 |  |
| Donor bubbles: money received by groups | M3, M4, M6 |  | The gifts that groups gave |  |
| Donors sorted by industry | M2 or M3, and N2 | M7 | People, groups and committees only |  |
| Donor profile: every payment | M2 or M3 | M7 | Nothing |  |
| Donor profile: who is behind it and what it wants | N2 | N1, N3 | Its payments only |  |
| Donor profile: who funds this group | M3, M4 |  | Say that who funds it is not reported |  |
| Donor profile: how the politicians it funded voted | M1, M2, B5, B6 |  | The payments, without votes |  |
| Money for and against a ballot question | Q1, Q3 | Q2 | The question and its result |  |
| Money given in one year | M2 or M3, and Y3 | Y1, Y4 | The whole period, with its dates |  |

### Not built yet, but the data would allow it

| View | Must have | Better with | Could we build it here? |
| --- | --- | --- | --- |
| Donors to the members of each committee | C1, M1, M2, N2 | C2 |  |
| What a donor’s politicians did, topic by topic | M1, M2, B5, B6 | N3 |  |
| Page for each ballot question | Q1, Q2 | Q3 |  |
| Who lobbied on a bill | N3, B1 |  |  |
| What each member asked for in the budget | N4 |  |  |

## Step 4: What have we built?

Step 3 says what the data allows. This step says what the site shows today. Fill in one row for every view in step 3, by looking at the site and counting what is loaded, never from memory. Update it whenever a view is built or data is loaded.

- **Complete:** the view works, and everything published is in it.
- **Built, part of the data:** the view works, but years, bills, people or names are missing. Say which, with a count.
- **Not built:** the data is published, but there is no such view yet, or it is empty.
- **Cannot be built yet:** a record it must have is missing in step 2.

| View | Built? | Loaded | Published | What is missing |
| --- | --- | --- | --- | --- |
|  |  |  |  |  |

“Loaded” and “Published” are years. If a year is loaded only in part, say “part of”. Then write one sentence with the four totals, and name the few gaps that explain most of the list.

## Conclusion: what is missing

This is the part people read. Fill one row for each core data item, and each extra that applies, whose status is anything but “published as data”. Worst for a voter first.

| Missing dataset | Status | Office that holds it | What a voter cannot find out | Views lost or cut down | The one change that would fix it |
| --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |

Then answer these four in one or two sentences each:

1. What is the most important thing a voter here cannot find out?
2. Which gaps are the government’s, and which are ours because we did not find the source?
3. Does another body in this government, or its parent, already publish what is missing?
4. Which gap could we close with more work, and what would it take?

## Verdict

Use the highest level whose needs are met. This is the short summary; step 3 decides each view on its own.2

| Verdict | Needs | What we build |
| --- | --- | --- |
| Full | Every core item that applies | Every view that applies |
| Votes and money, with gaps | P1, B1, B5, M1, M2 and M6 | Both sides; each missing view says why |
| Votes only | P1 and B5, and B1 at least for the measures voted on | Politicians, bills and topics; money pages show the gap |
| Money only | P1, M1, M2 and M6 | Politicians and money web; bill pages show the gap |
| Record page only | Less than either | Who holds office, plus this conclusion as the page |

**Verdict for this government:**

**Views we can still show in full:**

**Views we can show in part, and what is cut:**

**Views we cannot show, and which data is missing:**

## Checks before it counts as done

- Every status has a link that was opened, and a date.
- Every “published as data” has a sample of at least one file, with its columns listed.
- A second agent, not shown the first one’s answers, answers P1, B5, C3, M1 and M2 again. Differences are settled by the source.
- Every “not recorded” quotes the source that proves it.
- The conclusion lists every gap from the tables. None is dropped for being awkward.
