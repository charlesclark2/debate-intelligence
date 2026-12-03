# Golden DOCX regression tests

These tests lock the DOCX output format on the golden corpus, `tests/fixtures/golden_cards/`
(`v1-e09-t02-docx-golden-tests`, the PM's ruling of 2026-12-02). The rest of this folder tests
`v1-e09-t01`'s corpus tooling: import, record, label, scrub and structure.

The comparison is never byte for byte. Zip timestamps and python-docx's own choices change bytes
that no reader sees, so both documents are reduced to a structure and the structures are compared.
`docx_structure.py` does the reducing. It keeps:

* each paragraph's style, style name, outline level and text;
* each paragraph's formatted ranges: `[start, end)` in characters, each range one look (character
  style, bold, underline, highlight, size, colour, font), every property as Word would show it;
* the package's part names and the embedded card manifest.

## What CI runs, with no snapshot

The repository is public, so no source snapshot is in it, and CI has none. CI runs three things:

| Test | What it catches | What it cannot catch |
|---|---|---|
| `test_docx_structure.py`: the extractor on invented documents written by hand | The extractor misreading or dropping a property. The golden test compares the extractor's reading of two documents, so a property it stopped reading would vanish from both sides and pass there | Anything about the corpus |
| `test_docx_goldens.py`, the replay, one test per case. Each `expected.docx` embeds the manifest of the card it shows. That card is rendered again by today's renderer, with `expected.json`'s cite and `CITATION_UNVERIFIED`, and its structure compared with `expected.docx`'s | Any renderer change, on every real card: styles, outline levels, how the evidence is split into runs, underline and highlight ranges, sizes, omission markers, the banner, the cite, the manifest part | A change upstream of the renderer (the evidence cut from the snapshot, `place_evidence_on_card`, the verifier's verdict), because the card comes from the recording |
| `test_docx_goldens.py`, the consistency check, one test per case. The recorded card agrees with `expected.json` and `case.json`: envelope, omitted ranges, evidence length, every span, ids and digests | A hand edit to `expected.json` or to a render, a relabel left unrendered, a render copied from another case | Whether the offsets reproduce the card from the snapshot: that is the operator's `import_golden_card.py check --snapshots` |

The whole suite takes a few seconds.

### What the golden suite does not cover

The corpus has no VERIFIED card (so no card without a banner), no interpolation, no pocket, hat or
block heading, no UNVERIFIED section and no card in the `plain` profile. The golden suite therefore
says nothing about any of them. They are covered by
`packages/debate_core/tests/evidence/test_docx_renderer.py`, and stay there.

## What runs on the operator's machine

`scripts/label_golden_card.py --render-expected --check` renders every case from its local snapshot
and compares the result with `expected.docx` through the same `docx_structure.py`. It is the one
check of the whole chain from snapshot to render, and it takes about 2 seconds:

```bash
uv run scripts/label_golden_card.py --snapshots ~/.debate-intelligence/golden-snapshots --render-expected --check
```

Success looks like `rendered and compared 31, differ 0, not rendered 0`.

## Reading a failure

A failure names the case, then where its structure parts from `expected.docx`, at most 20 places in
reading order, the first being the first divergence. For example (invented offsets):

```text
ld-003: paragraph 3, run 12 [418, 431): range expected [418, 431), got [418, 432)
ld-003: paragraph 3, run 7 [210, 254): highlight expected 'cyan', got None
ld-003: manifest cards[0].spans[4].start_offset: value expected 87, got 88
```

* **Paragraph indexes count from 0.** In a golden render, 0 is the tag, 1 the UNVERIFIED banner,
  2 the cite and 3 the evidence.
* **A run is a formatted range.** It has a number and its `[start, end)` in the paragraph's text.
  After a range that moved, every later range moves with it, so only the first is listed.
* **No message prints text.** The cases' text is evidence, and CI's log is public. Where two texts
  differ, the message gives both lengths and the first character at which they part. Where two
  manifest strings differ, it does the same.

## Rewriting the goldens

Nothing rewrites a golden in CI. A rewrite is a reviewed change.

**After an intended change to the renderer**, run this on your machine:

```bash
uv run pytest tests/golden --update-goldens
```

It rewrites every `expected.docx` whose replay differs, by replay, with no snapshot. Then it runs
the suite against what it wrote. The section `golden DOCX rewrites` lists each rewritten case with
its differences, without text. A render that still matches is left untouched. It is refused with a
usage error, writing nothing, when `CI` is set to anything but empty, `0`, `false` or `no`.

After the rewrite:

1. Run the operator's check above, to confirm that rendering from the snapshots gives the same
   documents.
2. Commit the rewritten files. The pull request names the rewritten cases.
3. **The coach reviews every rewritten `expected.docx`** in the pull request, opening each beside
   its `team-card.docx`. The rewrite merges only once the coach accepts it.

**After a change upstream of the renderer** (the labels, the card model, the verdict, citations
harvested from the snapshots), the recorded cards are out of date. Replay cannot fix them. The
operator regenerates the renders from the snapshots, then checks them:

```bash
uv run scripts/label_golden_card.py --snapshots ~/.debate-intelligence/golden-snapshots --render-expected
```

```bash
uv run scripts/label_golden_card.py --snapshots ~/.debate-intelligence/golden-snapshots --render-expected --check
```

The coach reviews those rewrites the same way.
