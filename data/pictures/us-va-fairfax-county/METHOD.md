# Pictures: Fairfax County (2026-12-25)

## Weak points first

- Most of the 87 people have no picture. The School Board's own site (fcps.edu) refuses AI agents by name, so its members' portraits are a gap; no page
  with a portrait was found for the clerk of the circuit court or the soil and water directors. Candidates who lost rarely have a Wikipedia page.
- Mount Vernon's supervisor, Daniel Storck, has none: the only official picture found shows a swearing-in with several people.
- The county's pages state no licence for the portraits. They are credited to Fairfax County, with the page. Two others are CC BY 2.0, one is public domain.
- One rater picked the logos, unchecked by a second (the user's choice). SEIU Virginia 512 shows the national union's logo, its parent's.

## People

`raters/pictures.py us-va-fairfax-county people`. A sitting supervisor, the chairman, the sheriff and the Commonwealth's Attorney: the portrait on their own official
page. An agent looked at each picture on its page before its address went into `build.json` (`portraits`); the script uses it only while the page still
shows it. Everyone else: a Wikipedia page whose infobox name fits and whose text names the office here, and only a freely licensed picture. That
turned down 12 pages of namesakes or of people the page does not tie to the office, among them a footballer named Meg McLaughlin.

## Logos

`logos`, `sheets`, one Haiku rater on `method/spec.json`, `apply`. Only groups whose industry label is published and rests on an opened page. The rater first says
whose site it is. Four sites were directories or another local's, one had no logo: none of those is used.
Every picture used was then looked at by the agent beside its name and site.

`people.csv` and `logos.csv` say for every person and group what was found, or why there is nothing.
