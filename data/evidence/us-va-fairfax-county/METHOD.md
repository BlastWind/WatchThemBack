# Research on Fairfax County's main donors, 2026-12-25

`raters/funder_inputs.py us-va-fairfax-county write 40`, then `run_evidence.sh` and `verify.py`. The 40 largest donors that are not people, parties or campaigns: about 64% of such dollars. One Haiku writer, one blind Haiku checker, every quote found by code in a page we opened.

**Weak points first**

- 110 claims are published, but only 51 of them, on 21 donors, rest on a web page. The rest restate gifts. For 18 or so small companies we found nothing else.
- Main Street Virginia PAC, the second largest, has gifts only: nothing we could open says who runs it.
- `decide/queues/3-evidence-handcheck.json` holds 30 claims for a person to check. Until then there is no measured error rate.
- Gifts are counted only to this county's politicians. A first try gave each donor's total over the committees loaded here as if it were all its giving in Virginia; it was set aside, unpublished, in `funders/first_wrong_totals/`.
- One claim is held for the user (`decide/queues/2-held-claims.json`).
- What a national group says about itself says little about what it wants from the county.
