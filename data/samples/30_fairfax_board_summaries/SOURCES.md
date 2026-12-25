# Sources - 30_fairfax_board_summaries

A test sample of the Clerk's Board Summaries (the Board's minutes), fetched 2026-12-25, client name "research-client", one request a second.
Index: https://www.fairfaxcounty.gov/boardofsupervisors/board-meeting-summaries (1990 to 14 July 2026; later ones are only on each meeting's own page, such as https://www.fairfaxcounty.gov/boardofsupervisors/dec-08-2026-meeting).

Terms: the site's policy page (https://www.fairfaxcounty.gov/topics/copyright-privacy) states a county copyright and no rule on reuse or on programs. robots.txt (kept in raw/) does not disallow these paths. Raw files are not republished.

| File | Address |
| --- | --- |
| 2000_BOS_2000-05-08.pdf | https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/Assets/meeting-materials/2000/BOS_2000-05-08.pdf |
| 2008_dec08-board-summary.pdf | https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/Assets/meeting%20materials/board/2008/dec08-board-summary.pdf |
| 2012_april24-board-summary.pdf | https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/Assets/meeting%20materials/board/2012/april24-board-summary.pdf |
| 2016_april19-board-summary.pdf | https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/Assets/meeting%20materials/board/2016/april19-board-summary.pdf |
| 2021_Feb23-board-summary.pdf | https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/Assets/meeting-materials/2021/board/Feb23-board-summary.pdf |
| 2024_Jan23-Board-Summary.pdf | https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/Assets/meeting-materials/2024/Jan23-Board-Summary.pdf |
| 2025_November_18_BOS_Summary.pdf | https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/Assets/meeting-materials/2025/November%2018%20BOS%20Summary.pdf |
| 2026_03-17-26_Final_Summary.pdf | https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/Assets/meeting-materials/2026/03-17-26%20Final%20Summary.pdf |
| 2026_05-05-26_FINAL_Summary.pdf | https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/Assets/meeting-materials/2026/05-05-26%20FINAL%20Summary.pdf |
| 2026_12-08_Final_Summary.pdf | https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/Assets/meeting-materials/2026/12-08-26%20FINAL%20Summary.pdf |

| File in raw/ | SHA-256 |
| --- | --- |
| 2000_BOS_2000-05-08.pdf | `36be7002474b1cdfc17a00eb83926e193253c943bffea06c83ec18a677c6c859` |
| 2008_dec08-board-summary.pdf | `9b933ae9bcaa75c3a0b2e7bfbf0c97427bebacca2c201ec3663ddfa5c6800342` |
| 2012_april24-board-summary.pdf | `41692d25540bde9468108307afe4c8aea887663c336fe91a1d91c34146126bfa` |
| 2016_april19-board-summary.pdf | `92a497d2fa76ddc945f426a447dcb4f021fc7f831089627dee059f5cbbbc2bac` |
| 2021_Feb23-board-summary.pdf | `fd1a3e017884d1090bcd7692a59d80e920c226af9eca475cd1b93c57c31d1f67` |
| 2024_Jan23-Board-Summary.pdf | `96f89798abd2757757b6db790e6dbd08f73a89de0861a7694610280c8ff4578d` |
| 2025_November_18_BOS_Summary.pdf | `21ffad45e49a6ad877ef933022a86bdbd5db072e5d69bdebfd109be628038f8c` |
| 2026_03-17-26_Final_Summary.pdf | `4f27ed2f8c4519b51f1260d68725fcce1200f3c869c924959d3f00be948ed5ea` |
| 2026_05-05-26_FINAL_Summary.pdf | `bdec3cdd1500964a78995f0302c4b4f85a963aa5bf5dfb69c4882fbb1a3342e4` |
| 2026_12-08_Final_Summary.pdf | `2763de9e4b3e460ec9e5fe882729dd87bd50569141c41c1cbba8b440ec8dda0d` |
| robots.txt | `206e0ddaea169e130cfd56e61c619457c0791492ed1c97d2e264ad9641cd5486` |
| summaries_index.html | `2f0f8044d8488777baabbdd4e5375c4f0a083521d2a72d4cfca2df12531d2dd8` |

## The loaded meetings

`meetings.csv` lists the 154 summaries of January 2020 to 8 December 2026: date, address, SHA-256. Fetched 2026-12-25 by `governments/us-va-fairfax-county/fetch/board.py`, client name "research-client", at one request a second (the script now allows five; robots.txt sets no delay). No slowdown, no refusal.
