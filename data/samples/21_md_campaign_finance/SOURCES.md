# Maryland State Board of Elections: campaign finance (MD CRIS)

Retrieved 2026-12-25 as `research-client`, one request a second, by POST with a JSON body, with no login or key. The site and its API have no robots.txt (the site answers with its home page, the API with 401 to any GET). No terms of use were found on the public pages. **Rows hold home addresses, phones, emails and birth dates: raw/ stays private and git-ignored.** The bulk files were only opened, never downloaded whole.

| File in raw/ | Address | What | sha256 (first 16) |
| --- | --- | --- | --- |
| `bulk_TCON_2026_head.csv` | https://api-campaignfinance.maryland.gov/api/ExportPublicData/GetExportPublicDownloadData | First 600 KB of the 2026 contributions file: body `{"filingYear":"2026","transactionTypeCode":"TCON","type":"CSV","fileName":"x"}` | `e56a68461d2de834` |
| `bulk_TEXP_2026_head.csv` | https://api-campaignfinance.maryland.gov/api/ExportPublicData/GetExportPublicDownloadData | The same with `TEXP`: expenditures | `9c0a5e26d519d1c3` |
| `bulk_TCMD_head.csv` | https://api-campaignfinance.maryland.gov/api/ExportPublicData/GetExportPublicDownloadData | The same with `TCMD` and year `0`: committees, first 300 KB | `27ee288b69704a70` |
| `grid_export.csv` | https://api-campaignfinance.maryland.gov/api/PublicGrid/DownloadPublicGridData | The search page's own CSV button, for one committee | `55e31fe296bfc1fa` |
| `contrib1.json` | https://api-campaignfinance.maryland.gov/api/PublicGrid/GetContributionList | Five contributions with every field | `d61410672cd9ba21` |
| `expend1.json` | https://api-campaignfinance.maryland.gov/api/PublicGrid/GetExpenditureList | Five payments | `b1fd6db4498ed548` |
| `ferguson_gifts.json` | https://api-campaignfinance.maryland.gov/api/PublicGrid/GetContributionList | One committee, 2026-08-19 to 11-30, used to check a report total | `358b8a54477546c0` |
| `ferguson_reports.json` | https://api-campaignfinance.maryland.gov/api/PublicGrid/GetFilingReportList | That committee's 21 reports, with versions | `fc70d0f543b19992` |
| `committees_min.json` | https://api-campaignfinance.maryland.gov/api/PublicGrid/GetCommitteeList | All 7,412 committees, address fields dropped | `a16e0a4086ba5527` |
| `years.json` | https://api-campaignfinance.maryland.gov/api/PublicHomeScreen/GetAdditionalYears | The filing years the site names | `a548952b4e29b760` |
| `schedule.html` | https://elections.maryland.gov/campaign_finance/reporting_schedule.html | When reports are due | `dc5783e6a3d51492` |

Other files in raw/ are pages opened to look for a link, or answers of 404.
