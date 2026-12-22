# ADR-0022: The model marks a card up by sentence and word ids, not character offsets

- Status: Accepted
- Date: 2026-12-22
- Deciders: PM and Charlie Clark (coach, operator); ruled by the PM 2026-12-22
- Architecture references:
  - [§8 Evidence Integrity and Provenance](../architecture/architecture_proposal.md#8-evidence-integrity-and-provenance)
  - [§10 LLM and Retrieval Model Strategy](../architecture/architecture_proposal.md#10-llm-and-retrieval-model-strategy)

## Context

[ADR-0006](0006-exact-source-evidence-verification.md) lets a model answer with paragraph ids or
character offsets, never with evidence text. `card.markup` uses offsets: a paragraph number, then two
counts of characters into it.

Sonnet 4.6, which marks cards up in dev and prod, cannot count them. Measured offline on 2026-12-22 over
310 recorded first answers to `card.markup` 1.1.0:

| Underline edge the model wrote | On a word edge |
|---|---|
| Start offset 0 (nothing to count) | 894 of 894 |
| Any other start offset | 353 of 951 (0.37) |
| An end offset past character 0 and before the paragraph's end | 536 of 1,687 (0.32) |
| A position picked at random in the same articles | 0.34 |

Since `v1-e09-t10` code widens each span to whole words. That hides the broken word and keeps the wrong
place. After it, 0.85 of the tool's underlined stretches of 15 words or more end partway through a
sentence (three recordings of dev's typed configuration), against 0.29 of the coach's.

The coach also underlines phrases on purpose: 385 of the 477 underlined stretches on the golden cards are
a phrase inside one sentence. A format that can only name whole sentences cannot say that.

## Decision

From `card.markup` 2.0.0, the model names places by labels it can read, and code turns them into offsets.

1. **Sentence ids.** Code splits each paragraph into sentences and shows each with its label, `[P7.S3]`.
   A sentence never crosses a paragraph break. When the rule is unsure, it does not split.
2. **Word ids.** Each word in a sentence is shown after its number in that sentence, such as `4|treaty`.
   A word is a run of characters with no white space. Every word the model can name has its number printed
   beside it, so it never counts.
3. **The answer** names a paragraph, a first and a last sentence, and, for a phrase, a first and a last
   word. With no words given, whole sentences are marked. It has no field for the words themselves.
4. **Code resolves ids to offsets first, then the existing checks run unchanged.** An id that was not shown
   goes to the one repair and then a refusal. It is never moved to the nearest one. The result is today's
   `MarkupSuggestion`, so the merge, the guard, the card mapping and the verifier do not change. Only
   offsets are stored.
5. **Ids are never stored, and the splitter's version is part of the prompt contract.** Each `card.markup`
   version from 2.0.0 names the splitting rule it is shown with. A changed rule is a new rule version and a
   new prompt version, and no stored card changes.
6. **`card.select` keeps its paragraph numbers.** Its cuts already start and end at paragraph edges
   (`v1-e09-t25`).
7. **Released versions do not change.** Offsets stay the contract of `card.markup` 1.x.

This extends ADR-0006 and supersedes nothing: a sentence or word number is a place, as a paragraph id is.

## Consequences

- A wrong id is still possible, but it lands on a whole word or sentence. An id out of range is caught.
- A wrong sentence split cannot misquote. At worst, a mark on that sentence runs too long or stops short.
- A mark inside a word cannot be expressed. The tool has not kept one since `v1-e09-t10`. The coach does
  it at 29 of 954 underline edges.
- Each word costs a few more input tokens, estimated at $0.004 a card on Sonnet 4.6.
- Numbered text may read worse to the model. The comparison is what tests that.
- The project owns a sentence splitter, with hand-written expected output.

## Alternatives considered

- **The passage returned with inline tags, aligned in code.** This breaks ADR-0006. The answer would be
  the evidence text, and an exact match afterwards does not change what the model was asked to write. It
  would need a text field on a model-facing schema, and an exemption from the guard's 12-word quotation
  check. It also refuses a card whenever the model changes one quote mark or dash.
- **Sentence ids only.** Whole sentences reproduce the coach's underlining at F1 0.85 at best. Word ids
  reach 0.99.
- **Keeping offsets and running each mark on to its sentence's end in code.** Free, and it raises
  underline F1 from 0.359 to 0.410 on recorded answers. It cannot recover a sentence the model never
  marked, and it ends the short phrases. It is the reference the new format must beat.
- **Keeping offsets on a model that counts better.** Sonnet 5.5 on 1.3.0 puts 0.76 of its counted end
  offsets on a word edge, at a median 4,092 output tokens an answer against 646.
- **Word numbers running through the whole passage.** One number instead of two, but a wrong number is
  almost always a valid one, so fewer mistakes are caught.

## References

- [ADR-0006](0006-exact-source-evidence-verification.md), which this extends, and
  [ADR-0018](0018-card-evidence-omissions.md), whose offsets are unchanged.
- [`v1-e09-t18` session report](../session-reports/v1-e09-t18-spans-by-sentence-and-word-ids.md): the
  measurements, the prompt text, the comparison and the questions for the PM.
- [Paragraph edges](../data/card-span-paragraph-edges.md) (`v1-e09-t25`).
