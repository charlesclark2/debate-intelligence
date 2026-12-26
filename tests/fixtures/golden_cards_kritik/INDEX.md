# The kritik set

A small golden set apart from the corpus, for `card.select`'s kritik guidance alone (`v1-e09-t24`). Each
folder holds one card the coach cut or re-cut and reviewed for names: `team-card.docx`, the card's
own paragraphs copied out of the team file and scrubbed (document metadata, comments,
tracked-change authors and cutter marks), and `case.json`, what the table below says about it and
the source snapshot's digests, URL, fetch date and access status (the snapshot itself stays outside
the repository). Once labelled, a case also holds `expected.json`, the card's segments and spans as
offsets into that snapshot, and `expected.docx`, the card as the renderer draws it. What the corpus
keeps, and what it never does, is in `README.md`.

Written by `scripts/import_golden_card.py`, which rewrites this file after every import; do not
edit it by hand. The research need is the card's tag, which says what the card is for.

| Case | Event | Season | Source type | Length | Omission cut | Research need |
|---|---|---|---|---|---|---|
| `ld-101` | LD | 2026-27 | journal | multi-paragraph | no | AI is an alibi for mass killing reducing people to data, populations as expendable, and outsources moral responsibility making violence inevitable |
| `ld-102` | LD | 2026-27 | journal | short | no | And, this form of algorithmic targeting is biopolitical surveillance where whole populations are observed, sorted, and killed on the basis of a pattern |
| `ld-103` | LD | 2026-27 | journal | short | no | Additionally, the rhetoric of precision and accuracy through algorithmic targeting is a technology of power obfuscating the politics of killing |
| `ld-104` | LD | 2026-27 | journal | multi-paragraph | no | Further, algorithmic war strips humanity from everyone involved. Targets are reduced to statistical objects, soldiers to button-pushers, culminating in dehumanization on both ends of the kill chain and endless violence |
| `ld-105` | LD | 2026-27 | journal | multi-paragraph | yes | The biopolitical logic of treating populations as targets for extermination is the root cause of nuclear war |
| `ld-106` | LD | 2026-27 | unknown | short | yes | Refusal is a practice of freedom - questioning who counts as a "threat" and a "target" exposes the illegitimacy of a system that decides in advance who can be killed |

6 cases.
By event: Policy 0, LD 6, PF 0.
By source type: news 0, think tank 0, government 0, journal 5, unknown 1.
Retired: none.
