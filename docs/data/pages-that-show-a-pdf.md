<!-- docs-index: The web pages stored on the coach's Mac under the rule for an article that is inside a PDF: how many show or declare one, how many are refused or change, and where the abstract note's cut-off comes from -->
# Pages that show their article as a PDF

Some journal pages hold no article text. A frame shows the article's PDF, and beside it the site says how
to open one. `v1-e09-t70` refuses such a page before a model is asked. This is what its rule does to every
web page already stored on the coach's Mac, measured on 2026-12-27 with the code that ships
(`html-4`, [page_pdf.py](../../packages/debate_core/src/debate_core/integrations/page_pdf.py)).

The pages were read offline. Ids and counts only: no title, link or text. On held-out golden pages only the
rule was run, and no answer or score was opened.

## No stored page is refused, and no text changes

| Pages | Stored | PDFs | Web pages | Show or declare a PDF | Refused as a PDF | Text differs from `html-3` | Noted as short |
|---|---|---|---|---|---|---|---|
| Golden, dev | 27 | 1 | 26 | 0 | 0 | 0 | 0 |
| Golden, held-out | 14 | 2 | 12 | 0 | 0 | 0 | 0 |
| Golden folder, not in version 3 | 19 | 3 | 16 | 3 | 0 | 0 | 0 |
| Cite eval's second set | 13 | 2 | 11 | 3 | 0 | 0 | 2 |
| Dev store | 244 | 38 | 206 | 35 | 0 | 0 | 14 |
| **Total** | **317** | **46** | **271** | **41** | **0** | **0** | **16** |

* Every one of the 271 pages is ACCESSIBLE, before and after.
* Some dev store pages are copies of one another or of golden pages.
* Two golden entries, `ld-102` and `ld-103`, are pasted text. The rule is never applied to those.
* **So no stored page shows the rule catching anything.** The page that caused the task is not stored here.
  Only the made-up pages in the tests are refused.

## The cut-off for "may be only its abstract"

A card is noted when its page shows or declares a PDF and the text kept from the page is at most 2,500
characters, or is an abstract by the page's own markup.

The 41 pages that show or declare a PDF fall into two groups with nothing between them:

| Text kept from the page | Pages | What it is |
|---|---|---|
| 907 to 5,515 characters | 17 | An abstract, some with the page's furniture or its reference list |
| 14,825 characters or more | 24 | The whole article |

| Result at 2,500 characters | Count | Ids |
|---|---|---|
| Abstract pages noted | 16 | `1NG7G7`, `DFBZG8`, `7ENYB9`, `VGDYW6`, `KZ0VG4`, `Y02BBG`, `WMM2V5`, `J0DGEG`, `RP93C2`, `X5Q5Z5`, `VPR5J1`, `PDHF5N`, `PM3WDW`, `NZW3R2`, `case-06`, `case-09` |
| Abstract pages missed | 1 | `961MKK`: 5,515 characters, an abstract with its reference list |
| Whole articles noted wrongly | 0 | |

* **The markup adds no stored page** to the 16. It is for an abstract of 2,500 to 5,000 characters.
* **A longer cut-off would catch `961MKK`,** but a real article of 5,500 characters beside its PDF would then be
  noted too. The rule against a wrong note is the stronger one.
* Two dev store pages, `JKXJ2H` and `F5YD1T`, hold only an abstract and neither show nor declare a PDF. They
  get no note, because the note says the whole article is in one.

Ids from the dev store are the last six characters of the snapshot's id.
