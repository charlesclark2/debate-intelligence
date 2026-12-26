---
prompt_id: card.mark_again
version: 1.0.0
status: released
task_class: complex_reasoning
output_schema: debate_core.application.structured_output.RepeatedSchema
owner: v1-e05-model-router
changelog:
  - version: 1.0.0
    date: 2026-12-26
    summary: >-
      First version (v1-e09-t58). Asked once, when an accepted card.markup answer underlined every
      word of the cut. It carries that request, rendered unchanged at whichever card.markup version
      asked it, then a note that every word was underlined and that a card has to choose what is
      read. It names no share, and nothing from the first answer. Answers in that version's schema.
---
<!-- system -->
{{ first_system }}
<!-- user -->
{{ first_user }}

A previous answer to this request underlined every word of the card. A card has to choose what is read. Mark the card up again.
