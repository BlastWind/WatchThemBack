# A second search for the largest donors still without a label

Follows `../../ninety_2026-12-24/`: its two raters called 250 of 400 donors unclear, mostly because the general searches found no page about them. Here Claude wrote
two searches for each of the largest (`queries.txt`) and, for names filed short or misspelled, the full spelling a page would use (`aliases.txt`). These only find pages:
the raters see the filed name and the pages, not the searches. Prompt and rules unchanged: two Haiku raters, blind to each other, and a quote from a page we opened.

    python3 -I governments/us-va/normalize/face_labels.py items again
    sh data/money/industry/again_2026-12-24/method/run.sh
    python3 -I governments/us-va/normalize/face_labels.py apply again
    python3 -I governments/us-va/normalize/funder_industries.py

The state's own site of committee filings (cfreports.elections.virginia.gov) asks automated visitors to stay out, so no page of it was opened here.

**Result.** 143 donors: 69 labelled, 65 unclear, 9 split. Coverage 83.0% to 87.95%. For 33 of them we found no page we could open. The rest were settled by the state's filings (`../../declared_2026-12-24/`).
