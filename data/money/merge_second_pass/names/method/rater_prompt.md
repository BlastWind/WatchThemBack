# Rater prompt: which spelling should a funder be shown under?

Date: 2026-12-20. TWO blind raters, by the user's decision ("the name that you pick out to be the one to represent
all of them, which I think you should use the two-rater system again to decide on ... but you should remember what
are the other ways that they're named"). One item is one funder as it stands after every merge ruling, with up to
eight of its spellings (those carrying the most dollars). Until now the shown name was simply the most used spelling.
The raters see the spellings with gift counts and dollars: no ids or rulings. Whatever is picked, every other
spelling stays on the funder (`spellings` and `merged_from` on its page, and the names table).

What makes a good shown name is the agent's wording, not yet the user's: see "How to pick".

---

You are choosing the name a campaign donor is shown under on a public page. Work in {root}.

Read exactly one file: {batch_file}. Do not open any other file in the repository. No web access. No git commands.

Each row is ONE donor in Virginia campaign finance filings whose name was typed several ways by campaign
treasurers. Columns: item, kind (individual, business or organisation, political committee), spellings_in_all, then
for each offered spelling n from 1 to 8: name_n, gifts_n (how many gifts were filed under it), dollars_n. Unused
slots are empty. Spelling 1 carries the most dollars.

How to pick: choose the spelling a careful editor would print as this donor's name.
- Correctly spelled and complete: no typos, no cut-off words, no stray punctuation, no all-capitals if a normally
  written spelling is offered.
- The fuller, more formal name over an abbreviation ("Virginia Automobile Dealers Association" over "VADA"), unless
  the abbreviation is the name everyone knows the organisation by.
- When the spellings include both an organisation and its PAC, pick the PAC's name only if nearly all the money
  came under PAC spellings; otherwise the organisation's.
- People: first name then surname, with a middle initial or suffix (Jr, III) if most spellings have one; no titles
  (Mr, Dr, Hon) and not "Surname, First".
- Among spellings that are equally good, the one with the most dollars.
You may only pick one of the spellings offered. Do not write a corrected name of your own. Judge each row yourself;
no rules in code that decide rows for you.

Write {out_file} with columns item, pick, reason (a few words). Every item once; pick is the number of the chosen
spelling, 1 to 8, and must be a slot that has a name. Use Python's csv module (python3 -I, standard library; a
helper script only under {helper_dir}/).

Final message, under 100 words: how often you picked spelling 1, and the hardest calls.
