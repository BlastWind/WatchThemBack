# Code of Virginia (raw files git-ignored under raw/)

Retrieved 2026-12-21 from https://law.lis.virginia.gov/law-library/ (the "Virginia Law Online Library"): one CSV per
title, https://law.lis.virginia.gov/CSV/CoVTitle_<n>.csv, 69 files. Client name "research-client"; robots.txt read first
(Crawl-delay 10, honoured: one file every 10 seconds). Columns: TitleNum, TitleName, SubTitleNum, SubTitleName,
PartNum, PartName, ChapterNum, ChapterName, ArticleNum, ArticleName, SubPartNum, SubPartName, Section, Title, Body.
The last paragraph of Body is the section's history ("2024, cc. 12, 340."). On that date no section cited a 2026
Acts chapter: the Code online had not yet been updated with the 2026 session's laws.

Also checked that day: https://lis.blob.core.windows.net/lisfiles/20261/SECTION.CSV and other spellings, 404 (LIS's
2026 bill-to-section file); the legacy full-text page for a 2026 chapter said the database was unavailable.

Fetched by governments/us-va/fetch/law_fetch.py (written 2026-12-24; before that by hand).

Fed: governments/us-va/normalize/load_law.py (tables law, law_change, bill_law). Only section numbers and headings
are kept, never the text of the Code.
