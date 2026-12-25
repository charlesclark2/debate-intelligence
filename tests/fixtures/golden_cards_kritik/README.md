# The kritik set: a small separate golden set, and its one written exception

These are the coach's kritik cards, kept apart from the golden corpus in `../golden_cards/`
(`v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in`, the PM's rulings of 2026-12-24).
They exist to test one thing: whether `card.select`'s kritik paragraph cuts kritik cards worse than
no paragraph does.

**Every term of `../golden_cards/README.md` holds here, except where this file says otherwise.** Only
cards the coach cut or re-cut and reviewed for names, scrubbed on import; no source page and no
snapshot in the repository; labels as offsets, never evidence text; every render UNVERIFIED; case IDs
never reused. The scripts know this set by its folder's name, `golden_cards_kritik`, and apply nothing
below to any other folder.

## What a result here can and cannot say

* The set is small, and **in-sample**: the coach wrote the kritik guidance from cards like these. A good
  result here is not evidence that it works on other kritik cards.
* **No kritik version reaches prod from this set's result alone** (the PM's ruling of 2026-12-24).
* The set is not a version of the golden corpus and is not listed in
  `tests/evals/card_spans/golden_sets/versions.json`. No score here is compared with a score there.
* It needs at least five cards. Under five, nothing is recorded.

## The exception: one source is copied by hand

The golden corpus drops a source that robots.txt disallows. Here **one** source is kept although
its site's robots.txt disallows the fetch: the accepted manuscript of Suchman 2020 on Lancaster
University's repository, which two of the coach's cards are cut from (the PM's ruling Q1 A). No program
fetches it, and the robots rule is not worked around: the coach opens the PDF in a browser and copies
its text by hand, and `debate-research fetch --paste` stores it. The terms:

* the whole PDF is copied, first page to last, and only blank lines are added, between paragraphs.
  Nothing is removed or corrected, and the copy is not compared with the cards;
* `case.json` says so: `provenance_mode` is `USER_SUPPLIED` and `access_status` is `UNKNOWN`. The
  script takes that pair for this one link, in this folder, and refuses it everywhere else;
* the link is the PDF's, not the one in the cite, because the PDF is what was copied.

What that costs, and every report on this set says it: the digests prove the text has not changed
since it was pasted, **not** that it is what the publisher printed; the paragraph breaks are the
coach's, and an answer is whole paragraphs; and the coach who pasted the text also cut the cards. So
**every result is reported twice, with these two cards and without them.**

## Breaks: small differences a label runs through

A coach copies a card from a page as it was that day, and the saved article can differ by a footnote
number or a publisher's symbol. In this set a label runs through such a break, as one passage, when

* it is at most 12 compared characters on each side (the card's and the article's), and
* it holds no letter, except in the word "Footnote". So a dropped "not" is never accepted.

Anything larger, or with any other letter, refuses the card. The evidence is still the article's own
characters. `expected.json` lists every accepted break under `breaks`, as offsets into the article and
the number of card characters, never text, and `import_golden_card.py check --snapshots` accepts exactly
the breaks listed there. In the golden corpus nothing changed: a break of any size still refuses.

A card here is always one passage, except where the card itself prints an ellipsis. The labeller cannot
tell the author's ellipsis from the cutter's, so it leaves those few characters out of the selection.

## What is here

Each case holds the same four files as in the golden corpus. `INDEX.md` lists the cases. Case IDs start
at `ld-101`, so that an ID names one card across both sets and both can share the operator's snapshot
folder. `split.json` and `card_types.json` are this set's own; the split follows the golden corpus's
rule (`v1-e09-t03`), so two cards from one article are always on the same side.
