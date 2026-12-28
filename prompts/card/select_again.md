---
prompt_id: card.select_again
version: 1.0.0
status: released
task_class: complex_reasoning
output_schema: debate_core.application.structured_output.RepeatedSchema
owner: v1-e05-model-router
changelog:
  - version: 1.0.0
    date: 2026-12-27
    summary: >-
      First version (v1-e09-t73). Asked once, when an accepted card.select answer named passages with
      more than 5,000 characters between two neighbouring ones. It carries that request, rendered
      unchanged at whichever card.select version asked it, then a note that asks for the one passage
      that best supports the need. It names nothing from the first answer, and no length. Answers in
      that version's schema.
---
<!-- system -->
{{ first_system }}
<!-- user -->
{{ first_user }}

A previous answer to this request named passages that lie far apart in the source. A card is one unbroken run of the source, so that card would also hold everything between them. Answer the request again with exactly one passage: the one run of whole paragraphs that best supports the research need, with the reasons and the context the instructions ask for. When the source makes the argument in two places far apart, choose the place that makes the need's claim most directly and fully, and leave the other out. When the argument truly runs on through the text between them, name that whole run as the one passage.
