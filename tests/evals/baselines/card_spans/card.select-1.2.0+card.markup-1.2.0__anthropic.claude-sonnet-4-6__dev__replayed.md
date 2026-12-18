# Card span evaluation

card.select 1.2.0, card.markup 1.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (route `complex_reasoning`, max_tokens 16384, temperature the route's default). Split `dev`, mode `replay`, 2026-12-11, commit `b86a46bb1df6`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

A replay by this checkout of the recorded report `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev.json`: the answers its cassettes hold, cut as this checkout cuts them, the card.markup answers snapped to whole words and merged (markup snap and merge revision 1); no model was called. The recorded report stands beside it as the record of what was recorded.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 41103 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.771 | 0.464 | 0.511 | 0.422 | 0.343 | 0.432 | 0.800 | 0.622 | 0.233 | 0.239 |
| dev | 20 | 0 | 0 | 0.771 | 0.464 | 0.511 | 0.422 | 0.343 | 0.432 | 0.800 | 0.622 | 0.233 | 0.239 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.697 | 0.385 | 0.496 | 0.378 | 0.292 | 0.399 | 0.800 | 0.643 | 0.174 | 0.195 |
| dev | 20 | 0 | 0 | 0.697 | 0.385 | 0.496 | 0.378 | 0.292 | 0.399 | 0.800 | 0.643 | 0.174 | 0.195 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.828 | 0.393 | 0.505 | 0.631 | 0.416 | 0.416 | 1.000 | 0.781 | 0.364 | 0.192 |
| LD | 6 | 0 | 0 | 0.973 | 0.570 | 0.653 | 0.463 | 0.365 | 0.468 | 0.500 | 0.553 | 0.283 | 0.248 |
| PF | 9 | 0 | 0 | 0.606 | 0.433 | 0.420 | 0.278 | 0.287 | 0.415 | 0.889 | 0.568 | 0.114 | 0.262 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.961 | 0.407 | 0.533 | 0.430 | 0.238 | 0.268 | 1.000 | 0.593 | 0.169 | 0.170 |
| think tank | 9 | 0 | 0 | 0.757 | 0.521 | 0.524 | 0.428 | 0.352 | 0.470 | 0.889 | 0.551 | 0.286 | 0.271 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.441 | 0.744 | 0.917 | 0.000 | 0.744 | 0.226 | 0.325 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.755 | 0.393 | 0.475 | 0.484 | 0.399 | 0.451 | 0.600 | 0.783 | 0.224 | 0.254 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.828 | 0.393 | 0.505 | 0.631 | 0.416 | 0.416 | 1.000 | 0.781 | 0.364 | 0.192 |
| LD | 6 | 0 | 0 | 0.973 | 0.570 | 0.653 | 0.463 | 0.365 | 0.468 | 0.500 | 0.553 | 0.283 | 0.248 |
| PF | 9 | 0 | 0 | 0.606 | 0.433 | 0.420 | 0.278 | 0.287 | 0.415 | 0.889 | 0.568 | 0.114 | 0.262 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.961 | 0.407 | 0.533 | 0.430 | 0.238 | 0.268 | 1.000 | 0.593 | 0.169 | 0.170 |
| think tank | 9 | 0 | 0 | 0.757 | 0.521 | 0.524 | 0.428 | 0.352 | 0.470 | 0.889 | 0.551 | 0.286 | 0.271 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.441 | 0.744 | 0.917 | 0.000 | 0.744 | 0.226 | 0.325 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.755 | 0.393 | 0.475 | 0.484 | 0.399 | 0.451 | 0.600 | 0.783 | 0.224 | 0.254 |

## Cards

20 cards (20 cases), 49 calls, 9 repairs, tokens 208315 in and 29833 out, cost 1.07244 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.679 | 0.110 | 0.200 | partial | - | - |
| ld-006 | LD | news | dev | 0.846 | 0.689 | 0.759 | 0.219 | 0.301 | 0.348 | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.441 | 0.744 | 0.917 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.564 | 0.736 | 0.812 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.222 | 0.363 | 0.435 | 0.053 | 0.057 | direct | - | - |
| ld-017 | LD | think tank | dev | 0.999 | 0.324 | 0.489 | 0.444 | 0.247 | 0.472 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.528 | 0.451 | 0.579 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.188 | 0.316 | 0.611 | 0.339 | 0.600 | direct | - | - |
| pf-010 | PF | think tank | dev | 0.648 | 0.189 | 0.293 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.316 | 0.419 | 0.571 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.187 | 0.316 | 0.525 | 0.175 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.356 | 1.000 | 0.525 | 0.265 | 0.653 | 0.900 | direct | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.586 | 0.735 | 0.652 | 0.253 | 0.550 | 0.667 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.365 | 0.420 | 0.390 | 0.383 | 0.520 | 0.625 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.661 | 0.589 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.542 | 0.423 | 0.400 | direct | - | - |
| policy-014 | Policy | unknown | dev | 0.774 | 0.221 | 0.343 | 0.583 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 0.238 | 0.385 | 0.985 | 0.221 | 0.214 | direct | - | - |
