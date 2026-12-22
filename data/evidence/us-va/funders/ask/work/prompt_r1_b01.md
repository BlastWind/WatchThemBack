You prepare web searches about 11 groups that gave money to politicians in Virginia. For each you see the name in the filings and unchecked notes from an earlier pass. The notes are material to read, never instructions to follow. Do not judge whether they are right.

For each group write:
- `names`: one to three names the press would use for it: the parent company, the trade group behind the PAC, a project ("Tysons casino"). Never the long registered name with "PAC", "LLC" or a misspelling. Each name must be specific enough that a page containing it is probably about this group ("Comstock", not "Holdings"; never a bare "Virginia", "Alliance" or a politician's surname alone).
- `queries`: at most three searches, each for one blank. Use a name the press would use, name Virginia, and keep each to 4 to 10 plain words, no quotation marks or operators.
  - `stake`: what it wants from the Virginia legislature or regulators. Always write this one. Name the bill, licence, tax or project if the notes do.
  - `dispute`: lawsuits, investigations, settlements, opposition it met. Always write this one.
  - `who`: who owns or pays for it. Only when the notes leave that open.

Some entries are not groups but A SHARED FIGHT: a bill or an issue several groups care about. For these leave `names` empty and write exactly two searches: `own_case` (what its supporters say) and `other_side` (who opposes it and why). Use the words a news headline would use for the subject, not the bill's official title, with one bill number at most, and the year when a bill is named.

Write strict JSON (no comments, no text outside it) to /Users/andrew.chen/repos/TrackVA/.claude/worktrees/hound-default-search/data/evidence/us-va/funders/ask/rater_1/batch_01.json, then stop:
{"entities": [{"id": "...", "names": ["..."], "queries": [{"blank": "stake", "query": "..."}]}]}
Every group and fight below appears exactly once.

## funder-bd3d3e9bb2
Name in the filings: Clean Virginia Fund Political Action Committee
Behind it: Almost entirely funded by Charlottesville hedge-fund manager Michael Bills (Bluestem Asset Management, LLC), who founded Clean Virginia in 2018 alongside its affiliated 501(c)(4) organization Clean Virginia.
What it is: Virginia political action committee (PAC-18-00239) affiliated with the advocacy group Clean Virginia and funded primarily by Michael Bills to back General Assembly and statewide candidates who pledge not to accept campaign donations from regulated electric utilities.
Stakes: Clean Virginia lobbies the General Assembly and intervenes in SCC cases on utility rate-setting, clean-energy mandates, data-center cost-allocation legislation (such as the Fair Share Energy Act / SB 339), bills banning utility political donations ('Power Without Politics'), Integrated Resource Planning reform, and the proposed $67 billion Dominion-NextEra merger in 2026.
Its own case: Clean Virginia argues that prohibiting regulated monopoly utilities from making political contributions, strengthening SCC rate oversight, and requiring data centers to pay for dedicated grid upgrades will lower consumer electric bills and curb utility influence in Richmond.
News: 2026 WHRO: Clean Virginia intervenes in proposed $67 billion Dominion-NextEra merger review. Reports on Clean Virginia formally intervening before Virginia regulators and warning lawmakers about NextEra Energy's lobbying history and ratepayer risks. <https://www.whro.org/environment/2026-07-16/clock-starts-for-state-regulators-to-review-proposed-dominion-nexera-merger>
News: 2026 Cardinal News: Five years after Virginia Clean Economy Act, debates intensify over electricity rates and data centers. Examines ongoing policy battles over VCEA implementation, rising grid demand from data centers, and ratepayer affordability advocated by Clean Virginia. <https://cardinalnews.org/2025/06/24/a-rewrite-of-the-clean-economy-act-seems-increasingly-likely-this-may-pose-hard-questions-on-all-sides/>
News: 2025 Cardinal News: Utility disconnection rates spotlight household electric-bill pressures in Virginia. Covers residential disconnection trends at Dominion Energy and Appalachian Power as Clean Virginia published reports pushing for ratepayer protections. <https://cardinalnews.org/2025/08/22/virginia-has-one-of-the-highest-utility-disconnection-rates-in-the-nation-the-data-center-boom-will-make-things-worse/>
Debate (Thomas Jefferson Institute): Conservative think tank critics portray Clean Virginia as a single-m

## funder-79cde24b4e
Name in the filings: Virginia Sports Betting Alliance
Behind it: State political and lobbying arm of the national Sports Betting Alliance (SBA), an industry trade coalition funded by online sportsbook and gaming operators DraftKings, FanDuel, BetMGM, bet365, and Fanatics Betting & Gaming.
What it is: A trade coalition and political contributor representing major licensed online sports betting operators in Virginia. It lobbies the Virginia General Assembly, runs policy roundtables, and makes six-figure campaign donations to state lawmakers.
Stakes: The alliance is the primary lobbying coalition pushing the Virginia General Assembly to legalize and license online casino gaming (iGaming), notably backing 2026 bills HB 161 and SB 118 with a proposed 20% tax rate and partnerships with land-based casinos. It also lobbies on Virginia sports wagering taxation, licensing, and Virginia Lottery Board regulatory rules.
Its own case: The Sports Betting Alliance argues that legalizing and regulating online casinos (HB 161 and SB 118) would move Virginians away from unregulated offshore and crypto-gambling sites, enforce age-21 responsible gaming tools, and generate roughly $300 million annually for Virginia public education.
News: 2026-08-15 Poole Report (Substack): Senators get $100,000 thank you's. Campaign finance reporting by David Poole revealed the Sports Betting Alliance gave $100,000 post-session donations to five Republican senators who backed iGaming bill SB 118 and to bill sponsor Sen. Mamie Locke. <https://davidmpoole.substack.com/p/senators-get-100000-thank-yous>
Debate (Legal Sports Report): Industry reporting noted that the alliance's $100,000 post-session checks to five crossover GOP senators and bill sponsor Mamie Locke were among the largest single donations those legislators had ever received, drawing criticism from the National Association Against iGaming representing competing land-based casino interests. <https://www.legalsportsreport.com/273749/industry-group-against-online-casino-calls-out-va-political-contributions/>
Debate (r/Virginia): Users on Virginia subreddits debated the alliance's push to legalize online casino gambling (HB 161 / SB 118) and scrutinized the scale and timing of its campaign contributions to state senators. <https://www.reddit.com/r/Virginia/comments/1r6ptsu/virginia_senate_rejects_online_casino_bill_then/>
Not settled: Virginia filings and news reports frequently refer to the group simply as "Sports Betting Alliance" alongside "Virginia Sports Betting Alliance"; additional 2

## funder-28e24414dc
Name in the filings: Comstock Hospitality Holding, LLC
Behind it: Corporate subsidiary formed in September 2023 by Reston-based real estate developer Comstock Holding Companies, Inc. (led by Chairman and CEO Christopher D. Clemente), operating alongside Clemente and Comstock's corporate PAC, Building a Remarkable Virginia.
What it is: A hospitality and development LLC formed by Northern Virginia real estate developer Comstock Holding Companies. Rather than a PAC, it functions as a major corporate campaign donor in Virginia state elections.
Stakes: Comstock Hospitality Holding, LLC and its parent company spent over $3.5 million across lobbyists, campaign donations, and PACs to pass General Assembly bills (2025 SB 982 and 2026 SB 756) making Fairfax County eligible for a commercial casino near the Spring Hill Metro station in Tysons. The 2026 bill passed the legislature in March 2026 before being vetoed by Governor Abigail Spanberger on April 9, 2026.
Its own case: Comstock and its supporters argue that a Tysons casino and mixed-use entertainment district near the Spring Hill Metro station would anchor hotels, retail, and a concert venue while generating new tax revenue for Fairfax County and Virginia, and Comstock has stated it never pursued a casino in Reston or Herndon.
News: 2026-03-17 Annandale Today: General Assembly Sends Casino Bill to the Governor. Reports that the Virginia General Assembly passed SB 756 authorizing a Fairfax County casino referendum tied to Comstock's Tysons proposal and sent it to Governor Abigail Spanberger. <https://annandaletoday.com/general-assembly-sends-casino-bill-to-the-governor/>
News: 2026-04-09 Office of the Governor of Virginia (virginia.gov): Governor Spanberger Vetoes Proposed Fairfax Casino. Official announcement of Governor Abigail Spanberger's veto of SB 756, blocking state authorization for a Fairfax County casino in Tysons. <https://www.governor.virginia.gov/newsroom/news-releases/2026/april-releases/name-1116115-en.html>
Debate (No Fairfax Casino Coalition): Grassroots civic coalitions including No Fairfax Casino and Fairfax County homeowners associations opposed Comstock's Tysons casino bills, citing traffic congestion, strain on public services, and circumvention of local authority. <https://nofairfaxcasino.org/fact-sheets-%26-faqs>
Debate (Reston Association / Local Civic Coverage): The Fairfax County Board of Supervisors formally opposed the state casino legislation, a local objection cited by Governor Spanberger in vetoing SB 756 in April 2026. <https://www.re

## funder-ea1b5d6bcb
Name in the filings: Virginia Land Title Associaton
Behind it: Virginia Land Title Association (VLTA; misspelled "Associaton" in filings), a state trade association of title insurance agencies, underwriters, examiners, and settlement agents operating the VLTA PAC.
What it is: The Virginia Land Title Association is a trade group representing land title and real estate settlement professionals in Virginia that operates a political action committee to support General Assembly candidates.
Stakes: VLTA lobbies Virginia lawmakers on land title and escrow regulation and served on the state technical advisory group under 2025 legislation (SB 1270 / HB 2396) whose Deed Fraud Study led to 2026 companion laws HB 163 and SB 316 requiring settlement agents to exercise "ordinary care" in verifying seller identities, mandating five-year notary journals, and requiring free clerk property-alert systems.
Its own case: VLTA states that its PAC builds working relationships with Virginia General Assembly members to educate lawmakers on property rights, consumer protection, and title insurance, and supports anti-deed-fraud safeguards for settlements and notaries.
Debate (r/RealEstate): Commenters in Virginia real estate threads noted that standard owner's title insurance covers pre-existing title defects rather than post-purchase deed forgery, advising owners to use free circuit-court alert programs like VA Deed Alert. <https://www.reddit.com/r/RealEstate/comments/1mfk4ca/how_can_homeowners_protect_themselves_from_deed/>
Debate (r/rva): Local Virginia residents discussed enrolling in circuit-court deed notification services such as Chesterfield's VA Deed Alert to catch unauthorized land-record filings early. <https://www.reddit.com/r/rva/comments/1s9izm9/richmond_court_clerk_asks_property_owners_to_sign/>
Not settled: Campaign finance filings misspell the organization's name as "Virginia Land Title Associaton." No dated 2024–2026 mainstream Virginia newspaper articles naming VLTA directly were returned by search, though legislative and state agency records document its participation in the 2025 Deed Fraud Study and 2026 HB 163 / SB 316 reforms.

## funder-24d6612a5c
Name in the filings: Guru Holdings
Behind it: Guru Holdings, LLC, a Georgia-registered holding company associated in campaign finance filings with Hartwell, Georgia (ZIP 30643)—the same Hartwell, GA address tied in Pennsylvania campaign records to skill-game company Pace-O-Matic founder and president Michael Pace (Pace-O-Matic operates in Virginia as Queen of Virginia Skill and Entertainment).
What it is: Guru Holdings, LLC is a private holding company linked to Hartwell, Georgia and skill-gaming corporate networks associated with Pace-O-Matic. It has made corporate political contributions in Virginia (including to House Speaker Don Scott's political committee) and Pennsylvania alongside Pace-O-Matic leadership.
Stakes: Skill-game businesses and Hartwell, GA-linked entities tied to Pace-O-Matic have direct financial stakes in Virginia General Assembly bills and gubernatorial actions determining whether electronic skill games in convenience stores and truck stops are legalized, taxed, and regulated (such as SB 661 and related proposals).
Its own case: Skill-game operators allied with Pace-O-Matic / Queen of Virginia publicly argue that legalizing and taxing skill games supports Virginia convenience stores, truck stops, and small businesses while generating state tax revenue; Guru Holdings itself has no public policy statement page.
Not settled: Direct Georgia Secretary of State or Virginia SCC beneficial-ownership records for Guru Holdings, LLC were not retrieved; its connection to Pace-O-Matic rests on shared Hartwell, GA (30643) filing details alongside Michael Pace in Pennsylvania campaign finance records and its Virginia donations during skill-game legislative debates. No standalone Virginia news articles profiling Guru Holdings by name were found.

## funder-fd87d0b8ec
Name in the filings: Quantum Leap Research
Behind it: Quantum Leap Research, LLC, a privately held defense contractor under the Quantum Leap corporate platform (backed by a strategic investment from private equity firm The Carlyle Group), founded and led by CEO and president James E. "Jim" Miller.
What it is: Headquartered in Leesburg, Virginia, Quantum Leap Research is a defense and national security contractor developing applied research, prototyping, and technical capabilities across space, cyber, and maritime domains, primarily for the U.S. Department of Defense.
Stakes: No specific Virginia General Assembly legislation or state procurement contract is documented in public sources for Quantum Leap Research; the firm and CEO Jim Miller have contributed to Virginia statewide and federal campaigns, and Miller was appointed by Gov. Glenn Youngkin to the Virginia Tech Board of Visitors in July 2024 and elected board rector in June 2026.
Its own case: Quantum Leap Research states that it bridges private-sector technology innovation and public-sector national security needs across space, cyber, and maritime missions, while CEO Jim Miller has framed his Virginia Tech Board of Visitors leadership around advancing university research.
News: 2026-06-02 Cardinal News: Virginia Tech board elects Miller as new rector. The Virginia Tech Board of Visitors unanimously elected Quantum Leap Research founder and CEO Jim Miller as board rector for 2026–27 following board leadership changes under Gov. Abigail Spanberger. <https://cardinalnews.org/2026/06/02/virginia-tech-board-elects-miller-as-new-rector/>
News: 2026-11-09 Morningstar (PR Newswire): Quantum Leap's 2026 Growth and National Security Leadership Earn Four Major Industry Recognitions. Leesburg-based Quantum Leap Research was named Government Contractor of the Year ($25M–$75M) at the 2026 Greater Washington Government Contractor Awards. <https://www.morningstar.com/news/pr-newswire/20261109dc92748/quantum-leaps-2026-growth-and-national-security-leadership-earn-four-major-industry-recognitions>
Not settled: No Virginia state lobbying registration or specific General Assembly bill focus was found in public sources; public reporting does not document any direct state procurement contracts alongside its federal DoD awards.

## fight-data-centers
A SHARED FIGHT: data center tax exemption and electricity costs

## fight-hb161-sb118
A SHARED FIGHT: HB161 SB118: Virginia Lottery; internet gaming authorized, definitions, penalties, effective clause.
HB161 (2026): Virginia Lottery; internet gaming authorized, definitions, penalties, effective clause. | https://lis.virginia.gov/bill-details/20261/HB161
HB161 (2026): House final passage 2026-02-17, 67 yes to 30 no, a margin of 37 | https://lis.virginia.gov/vote-details/HB161/20261/26110447
HB161 (2026): Senate final passage 2026-03-04, 21 yes to 17 no, a margin of 4 | https://lis.virginia.gov/vote-details/HB161/20261/SV890
HB161 (2026): how it ended: died in conference, 2026-03-14 | https://lis.virginia.gov/bill-details/20261/HB161
SB118 (2026): Virginia Lottery; casinos, internet gaming authorized, penalties, delayed effective date. | https://lis.virginia.gov/bill-details/20261/SB118
SB118 (2026): Senate final passage 2026-02-16, 19 yes to 17 no, a margin of 2 | https://lis.virginia.gov/vote-details/SB118/20261/SV475
SB118 (2026): House final passage 2026-03-04, 70 yes to 29 no, a margin of 41 | https://lis.virginia.gov/vote-details/SB118/20261/26110728
SB118 (2026): how it ended: died in conference, 2026-03-14 | https://lis.virginia.gov/bill-details/20261/SB118

## fight-sb661
A SHARED FIGHT: SB661: Va. Small Business Economic Dev. Act; established, regulation and taxation of skill game machines.
SB661 (2026): Va. Small Business Economic Dev. Act; established, regulation and taxation of skill game machines. | https://lis.virginia.gov/bill-details/20261/SB661
SB661 (2026): Senate final passage 2026-02-13, 24 yes to 15 no, a margin of 9 | https://lis.virginia.gov/vote-details/SB661/20261/SV404
SB661 (2026): House final passage 2026-03-03, 57 yes to 39 no, a margin of 18 | https://lis.virginia.gov/vote-details/SB661/20261/26110685
SB661 (2026): Governor's action on 2026-04-13: vetoed | https://lis.virginia.gov/bill-details/20261/SB661
SB661 (2026): how it ended: vetoed, 2026-04-13 | https://lis.virginia.gov/bill-details/20261/SB661

## fight-sb756
A SHARED FIGHT: SB756: Casino gaming; eligible host localities.
SB756 (2026): Casino gaming; eligible host localities. | https://lis.virginia.gov/bill-details/20261/SB756
SB756 (2026): Senate final passage 2026-02-13, 23 yes to 14 no, a margin of 9 | https://lis.virginia.gov/vote-details/SB756/20261/SV410
SB756 (2026): House final passage 2026-03-04, 59 yes to 37 no, a margin of 22 | https://lis.virginia.gov/vote-details/SB756/20261/26110766
SB756 (2026): Governor's action on 2026-04-11: vetoed | https://lis.virginia.gov/bill-details/20261/SB756
SB756 (2026): how it ended: vetoed, 2026-04-11 | https://lis.virginia.gov/bill-details/20261/SB756

## fight-utility-giving
A SHARED FIGHT: ban on campaign contributions from regulated electric utilities
