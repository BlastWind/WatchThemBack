# Sources: 08_rosters (retrieved 2026-12-17)

| File | Source | Notes |
|---|---|---|
| 2024_csv/Members.csv | https://legacylis.virginia.gov/SiteInformation/csv/241/Members.csv | MBR_HOU, MBR_MBRNO (H0173), MBR_NAME, MBR_MBRID (H173) |
| 2024_csv/Committees.csv | https://legacylis.virginia.gov/SiteInformation/csv/241/Committees.csv | CHAMBER, COM_NAME, COM_COMNO |
| 2024_csv/CommitteeMembers.csv | https://legacylis.virginia.gov/SiteInformation/csv/241/CommitteeMembers.csv | Committee id, member id. No role (chair) and no dates |
| 2024_csv/SubCommitteeMembers.csv | https://legacylis.virginia.gov/SiteInformation/csv/241/SubCommitteeMembers.csv | Chamber, committee id, subcommittee number, member id. No subcommittee names |
| 2024_csv/Sponsors.csv | https://legacylis.virginia.gov/SiteInformation/csv/241/Sponsors.csv | Member name and id per bill with patron type. Rows carry an unquoted trailing label after the last quoted field |
| 2016_html/members_161.html | https://legacylis.virginia.gov/cgi-bin/legp604.exe?161+mbr+MBR (redirects to /161/mbr/MBR.HTM) | 2016 member list with ids |
| 2016_html/committees_161.html | https://legacylis.virginia.gov/cgi-bin/legp604.exe?161+com+COM | 2016 committee list |
| 2016_html/committee_H08_161.html | https://legacylis.virginia.gov/cgi-bin/legp604.exe?161+com+H08 | House Courts of Justice roster, chair marked |
| 2016_html/committee_S04_161.html | https://legacylis.virginia.gov/cgi-bin/legp604.exe?161+com+S04 | Senate Education and Health roster |
| 2016_html/subcommittee_H08007_161.html | https://legacylis.virginia.gov/cgi-bin/legp604.exe?161+sub+H08007 | Subcommittee roster with name |
| 2016_html/member_H264_161.html | https://legacylis.virginia.gov/cgi-bin/legp604.exe?161+mbr+H264 | Member page with committee assignments |

LIS asks that original CSV files not be redistributed; keep these copies private and link to the source.

## 2026 regular session (added 2026-12-17, retrieved 2026-12-17)

| File | Source | Notes |
|---|---|---|
| 2026_csv/Members.csv | https://lis.blob.core.windows.net/lisfiles/20261/Members.csv | MBR_HOU, MBR_MBRNO, MBR_NAME. The MBR_MBRID column is gone; names are now "First Last" |
| 2026_csv/Committees.csv | https://lis.blob.core.windows.net/lisfiles/20261/Committees.csv | Same columns and same 25 ids and names as 2024 |
| 2026_csv/CommitteeMembers.csv | https://lis.blob.core.windows.net/lisfiles/20261/CommitteeMembers.csv | Committee id, member id. Still no role and no dates |
| 2026_csv/SubCommitteeMembers.csv | https://lis.blob.core.windows.net/lisfiles/20261/SubCommitteeMembers.csv | Header typo fixed (COMMITTEE_NUMBER). Still no role and no dates |
| 2026_csv/SubCommittees.csv | https://lis.blob.core.windows.net/lisfiles/20261/SubCommittees.csv | New: subcommittee names (71 rows, 18 of them Senate) |
| 2026_csv/Sponsors.csv | https://lis.blob.core.windows.net/lisfiles/20261/Sponsors.csv | PATRON_TYPE is now a running number per bill (1 = chief patron) with the label after it; bill numbers no longer zero-padded |

Comparison with 2024 is in ../06_bill_text/2026_checks_output.txt (scripts/lis_2026_checks.py). The 2026_csv folder is git-ignored.

## Official member lists: district and party (retrieved 2026-12-19)

| File | Source | Notes |
|---|---|---|
| raw/house_members.html (git-ignored: phones, emails) | https://house.vga.virginia.gov/members | Members serving now; card links /members/H0nnn (the LIS id) and "District: n" |
| raw/senate_members.html (git-ignored: phones, emails) | https://apps.senate.virginia.gov/Senator/index.php | Members serving now; memberpage.php?id=S100 is LIS S0100 (accepted only when the last names also match) |
| official_districts.csv | parsed from the two pages by `governments/us-va/fetch/roster_fetch.py parse` | lis_id, body, name on roster, district, party, source, date. 139 members: 99 House, 40 Senate |

Why: LIS's Members.csv has no district, and campaign filings gave wrong or blank ones (H0206 Knight filed under 81,
McQuinn's district; H0345 Tata and H0348 Williams left it blank). The lists hold only members serving now:
- H0408 Sonia Vásquez Luna (District 20) is on today's House list but not in the 2026 session's LIS members (seated later).
- Nine 2026 members are not on today's lists (Sickles, D. Bulova, Knight, Mundon King, Bennett-Parker and Jones as
  delegates, Maldonado, Ebbin, Hashmi). `governments/us-va/normalize/build_db.py` gives them their filings' district unless a listed member
  holds it and sat beside them on a roll call; Knight's is then blank, "not found by us" (the House list puts Andrew
  Rice in 98, and Knight and Rice never appear on the same roll call, but that is not proof Knight held 98).
In LIS's Vote.csv Knight (H0206) is on House roll calls from 2026-01-20 to 2026-02-09, "not voting" (X) on all of
them; neither he nor Rice appears from then until the reconvened session of 2026-04-22, where Rice (H0407) votes.

## Member photos (added 2026-12-19, retrieved 2026-12-19)

| File | Source | Notes |
|---|---|---|
| photos.csv | https://house.vga.virginia.gov/members and https://apps.senate.virginia.gov/Senator/index.php | One row per photo: LIS member id, file name, size, the photo's own URL, retrieval date. 100 House, 38 Senate |
| raw/photos/ | the URLs in photos.csv | The image files (git-ignored). `python3 -I governments/us-va/fetch/roster_fetch.py photos` re-downloads them |

Only members on today's lists have a photo; a member who left during the session has none. Neither chamber's site states reuse terms for the photos; ask before publishing them.
