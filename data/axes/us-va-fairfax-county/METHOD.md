# How Fairfax County's measures were filed (stage 8), 2026-12-25

3,844 measures of the Board of Supervisors, 2020 to 2026. Two raters (Haiku) judged each one apart, from its heading and the Clerk's summary, with movers, votes and names of members taken out (`blind()` in `raters/bill_tags.py`). A third chose where two named an issue and differed. The steps are in `raters/file_bills.py` and `raters/bill_tags.py`.

## Weak points, worst first

- **Nobody has checked these.** Two raters agreeing is not an accuracy rate. `unplaced/handcheck.csv`, `unplaced_2/handcheck.csv` and `bill_subjects/handcheck.csv` hold a sample with an empty column.
- **Almost every land-use decision is on end A**, "allows", because the Board almost never votes a request down: it is changed, put off or withdrawn first. The issue pages show what was approved, not how hard it was fought.
- **260 measures are on no issue.** Most have a summary that says only "adopt the recommendation". The staff report would say what was decided; we do not read those. Among them are 23 plan amendments the raters had placed by guess and the agent took off, bus service changes, and changes to the County Code named only by chapter.
- **A tax rate that went down is on "lowers the rate" though its heading says "effective tax rate increase".** The heading is the state's term for a rate that brings in more than last year's; the motion gives the rate itself, and that is what was filed.
- **A hearing notice is routine** ("procedure"); the decision is its own measure.
- **Which agreements count as police work with other agencies** was decided by the agent from the headings.

## What was run

| Folder | What | Agreed |
| --- | --- | --- |
| `trial/` | 60 measures, first instructions | 42 of 60 |
| `trial2/` | The same 60 bill names, after the fixes. A fault in the names made 135 measures of them; it was found here and fixed before the full run | 122 of 135 |
| `unplaced/issues_law_only/` | Missing issues, asked as questions of law: 58 readings, nothing proposed | - |
| `unplaced/issues/` | The same, asked also about the cases a local body decides: 80 proposals, merged to 16 issues | - |
| `unplaced/` | All 3,844 | 88.5% of 3,823 items |
| `unplaced_2/` | The 332 still open, with two more issues in the list | 67% of 330 items |
| `bill_subjects/` | Subjects of 1,928 on no issue; 91 more by rule | 1,770 of 1,910 items; 10 measures have none |

"Agreed" counts the same issue and end, the same kind of routine, or both finding nothing.

**What the trial changed.** Summaries cut short or starting mid-sentence were mended in the loader; route, case and resolution numbers were no longer taken for street addresses; the shared instructions now say what a hearing notice, a whole budget and a one-person matter are; and 20 issues were added (`new_topics/proposed.json`; four were the agent's, not the raters').

**What the agent decided** is in the two `decided.csv` files, each line with its reason: families the raters had filed unevenly (notices, land rights, blight, speeding signs, cable franchises, police agreements), guesses taken back, and the Trust Policy, from the full minutes of 2021-01-26.

Read by Claude on 2026-12-25, a random 30 placements, not a person's check: 27 fit; three are a stretch (a school bond's explanatory statement under what the ballot shows, a petition for a special election under how vacancies are filled, a bond extension under money for police).
