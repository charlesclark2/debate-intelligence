# CRS fixtures

Hand-written, not recorded (v1-e07-t12, the PM's ruling of 2026-12-11): no request was sent to
Congress.gov. The bodies follow the Congress.gov API's own description of `/crsreport`
(`LibraryOfCongress/api.congress.gov`, its `openapi.yaml` and README, read 2026-12-11). The list
answers `CRSReports` items carrying `id`, `title`, `publishDate`, `updateDate`, `status`,
`contentType`, `version` and `url`, plus `pagination`. The detail (`/crsreport/{id}`) adds
`authors`, `topics`, `summary` and `formats`, whose PDF URL has the form
`https://www.congress.gov/crs_external_products/<type>/PDF/<id>/<id>.<version>.pdf`. Ids follow
CRS's prefixes (`R`, `IF`, `LSB`, `IN`, `RL`). Every number, title, author, summary and date is
invented. IF11150's title is the one real one: the Defense Primer on lethal autonomous weapon
systems, which the coach's search is meant to find.

A recording names only the method and URL. The API key travels in the `X-Api-Key` header, which no
recording holds; `test_crs_reports.py` tests the header. Each expected result was written by hand
from the bodies beside it (working agreement 6).

| File | What it holds |
|---|---|
| `catalog.json` | The local catalog a search starts from, updated through 2026-12-01, with six entries. IF11150 v12, LSB11000 v3 and IF12000 v1 match "autonomous weapon". RL31111 matches but is from 2001 (Archived). IN12345 says "Weapons", which a whole-word term does not match. R40000 is about health insurance. |
| `details.json` | The cached details: IF11150 at v12, now stale because the update brings v13, and LSB11000 at v3, current. Each has topics and a PDF URL. |
| `update_page.body.json` | The one page of updates since 2026-12-01, four items: a new R48999, IF11150 moved to v13, an item with no id (skipped), and R48998 with a blank title (skipped). |
| `detail_R48999.body.json` | R48999's detail, wrapped in `CRSReport` as the API documents it, with an HTML format and a PDF format. |
| `detail_R48999_live_shape.body.json` | The same report with the keys the live detail had on 2026-12-22 (`v1-e07-t36`): `currentVersion`, and no `version`. Only the keys come from the live answer, as the operator listed them; every value is invented. |
| `detail_IF11150.body.json` | IF11150 v13's detail as the object itself, unwrapped, so both forms are read. |
| `search_results.json` | "autonomous weapon" since 2024-01-01, three results asked for. The update page, then a detail call for R48999 (new) and one for IF11150 (stale). LSB11000's detail is cached at its version, so it is not asked. IF12000 is the fourth match and falls outside the three. |
| `search_results.expected.json` | R48999, IF11150 v13 and LSB11000, newest first, each linking to its PDF. |
| `search_empty.json` | "hypersonic glide": the update page holds nothing new and nothing in the catalog matches, so no detail is asked. |
| `search_empty.expected.json` | The empty list. |
