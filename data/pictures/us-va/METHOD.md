# Pictures of politicians and logos of organisations

Asked for by the user on 2026-12-22, who decided: logos yes, campaign photos no, one rater. Script: `governments/us-va/fetch/pictures.py`.

**Politicians.** The legislature's own photos come first (`data/samples/08_rosters/`). For everyone else with a face on the site:
1. whoever holds a statewide office: the portrait on that office's own page;
2. the picture on the person's Wikipedia page, only when the page names the office they held or ran for in Virginia, and only
   when Wikimedia Commons states a free licence (public domain, CC0, CC BY, CC BY-SA). Author and licence are shown on the profile;
3. otherwise initials. Campaign websites are not used.

**Organisations.** The site is one that already settled the group's industry label and carries the group's name in its address. From its home page:
the square icon, the logo it declares, and up to two pictures it calls a logo. One Haiku rater sees a numbered sheet of them and says whether the
site is the group's own (or its parent's) and which picture is the logo. Anything else keeps its initials. Private donors never get a picture.
Logos are drawn on a small square (dark behind a white logo) and saved as PNG; an SVG is never served.

**Rights.** Logos belong to their owners and are shown small, to identify them. No permission was asked. The image files are not in git
(`files/`); `people.csv` and `logos.csv` record where each came from. Write `wrong` in `your_judgment` and rebuild to take one off the site.

**Order.** With Hound's Python: `people`, `logos`, `sheets`; then `raters/raters.py prep`, `raters/run_claude.py ... 8 haiku`, `raters/raters.py final`
on `method/spec.json`; then `apply` and `build/build_v3.py`.

## Result, 2026-12-22

- Politicians: 28 of the 134 without a legislature photo (12 of the 13 in office, 16 of 121 others). Claude read the first lines of every page used. Short first
  names can lead to a relative or a stranger ("John Reid" led to a "Jack Reid"), so read them again after any new run.
- Logos: 298 of 368 groups rated (two rounds, `rate/` and `rate_2/`). Claude looked at every picture chosen and took off two (`TAKEN_OFF`).
- Weak points: most of the largest givers have no site on file, so no logo; a chapter or subsidiary may carry its parent's logo; one rater, no accuracy figure until
  the `your_judgment` columns are used. Contact details in what sites say about themselves were removed before saving to git.
