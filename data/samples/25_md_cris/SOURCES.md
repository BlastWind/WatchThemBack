# Maryland campaign finance (MD CRIS): every contribution, payment, report and committee

Fetched 2026-12-25 by `governments/us-md/fetch/cris.py`, as `research-client`, from the public search of https://campaignfinance.maryland.gov/ (its service: https://api-campaignfinance.maryland.gov/api/PublicGrid/) and its CSV button. No login or key. No robots.txt and no terms of use found.
One request a second until 12:46, then up to five (the user, 2026-12-25); reached up to 5.0 a second, usually 1 to 4, since a CSV takes the site up to a minute; slowdowns logged: 0. Nothing was refused.

**`raw/` holds home addresses, emails and birth dates. It is git-ignored and never leaves this computer.**

A CSV was kept only when it had exactly the rows its search counted. TCON: contributions. TEXP: payments. The letters after are the State's own codes for kinds of committee.

| Kind | Rows the search counts | Different transactions held | sha256 (first 16) |
| --- | --- | --- | --- |
| TCON CC | 844,175 | 844,175 | `68cfe3581bdf31da` |
| TCON PFC | 65,918 | 65,918 | `1c73c590b7a11a6b` |
| TCON SLATE | 10,569 | 10,569 | `ff543530b4b15f24` |
| TCON PCC | 83,904 | 83,904 | `0753f85d5ab2d9f2` |
| TCON LCC | 3,665 | 3,665 | `4ff22801ebb5c80f` |
| TCON PO | 15,681 | 15,681 | `ea10a58cdc8287d2` |
| TCON SPAC | 4,683 | 4,683 | `894181520c4d6c1a` |
| TCON IEC | 1,801 | 1,801 | `8697387cca7b0067` |
| TCON ECC | 0 | 0 | `28bf1d5bfa9d010c` |
| TCON BIC | 5,358 | 5,358 | `a69683bcbc4f3088` |
| TCON NFC | 125 | 125 | `4176bceaf8a82d66` |
| TCON IC | 1,115 | 1,115 | `d338c4dc2b114f9e` |
| TCON PAC | 3,176,577 | 3,176,577 | `4d26cdc2c3e50809` |
| TEXP CC | 282,081 | 282,081 | `54f9caca117670b4` |
| TEXP PFC | 15,840 | 15,840 | `723b3019410dad5e` |
| TEXP SLATE | 9,276 | 9,276 | `4d5d08af43344acf` |
| TEXP PCC | 26,310 | 26,310 | `236b6affea30619c` |
| TEXP LCC | 3,880 | 3,880 | `fd94168c7df6b99a` |
| TEXP PO | 3,582 | 3,582 | `d1955d66c8987ef2` |
| TEXP SPAC | 6,378 | 6,378 | `4d84f3fa60605f4d` |
| TEXP IEC | 534 | 534 | `a5a1a8880826a5e3` |
| TEXP ECC | 6 | 6 | `720c40bae51e6474` |
| TEXP BIC | 2,709 | 2,709 | `1b08849a8905d247` |
| TEXP NFC | 3,357 | 3,357 | `bd212215ee7c7b72` |
| TEXP IC | 178 | 178 | `79c6cc37561e6596` |
| TEXP PAC | 41,146 | 41,146 | `b989e1178f69ee9c` |

`TCON_CC_between.csv.gz` holds 44 contributions that no part had: they carry a time of day, and a search that ends on their day leaves them out.
`committees_*.json.gz`: 7,412 committees. `reports_*.json.gz`: 48,018 reports.

`registration_*.pdf`: the registration forms of the ballot issue committees this report loads (six of seven; the one of 2008 has none online), by the public list's own button, https://api-campaignfinance.maryland.gov/api/PublicFilerDetails/PublicDownloadFile/, 2026-12-25. They hold addresses and phones. `bulk_TCMD.csv` (`4f5a17fe45805f7e`): the State's file of committees, 2,271 of them; it names the issue of active ballot committees only.
