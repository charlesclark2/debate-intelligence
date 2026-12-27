# Card span evaluation

card.select 1.4.0, card.markup 2.3.0, card.mark_again 1.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-27, commit `23090eab7c1c`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

Explanations shortened: 0 answers whose only fault was a too-long explanation, kept with no repair (rule revision 1).

Every word underlined: asked about again 0, whole sentences left off 0, delivered with every word underlined 0.

unsupported_text_rate: 0 (0 of 27 cards with evidence; 0 of 69013 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.848 | 0.756 | 0.720 | 0.535 | 0.441 | 0.543 | 0.593 | 0.540 | 0.444 | 0.318 |
| dev | 27 | 0 | 0 | 0.848 | 0.756 | 0.720 | 0.535 | 0.441 | 0.543 | 0.593 | 0.540 | 0.444 | 0.318 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.804 | 0.603 | 0.689 | 0.513 | 0.369 | 0.530 | 0.593 | 0.488 | 0.419 | 0.284 |
| dev | 27 | 0 | 0 | 0.804 | 0.603 | 0.689 | 0.513 | 0.369 | 0.530 | 0.593 | 0.488 | 0.419 | 0.284 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.777 | 0.857 | 0.768 | 0.598 | 0.510 | 0.489 | 0.625 | 0.560 | 0.425 | 0.307 |
| LD | 10 | 0 | 0 | 0.939 | 0.656 | 0.702 | 0.568 | 0.401 | 0.539 | 0.500 | 0.613 | 0.499 | 0.280 |
| PF | 9 | 0 | 0 | 0.809 | 0.778 | 0.697 | 0.442 | 0.425 | 0.603 | 0.667 | 0.441 | 0.394 | 0.378 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.932 | 0.840 | 0.860 | 0.458 | 0.441 | 0.636 | 0.333 | 0.458 | 0.501 | 0.393 |
| think tank | 14 | 0 | 0 | 0.787 | 0.731 | 0.652 | 0.529 | 0.427 | 0.512 | 0.571 | 0.548 | 0.395 | 0.284 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.437 | 0.578 | 0.917 | 0.000 | 0.912 | 0.167 | 0.243 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.451 | 0.515 | 0.588 | 1.000 | 0.515 | 0.573 | 0.436 |
| unknown | 5 | 0 | 0 | 1.000 | 0.703 | 0.790 | 0.681 | 0.441 | 0.456 | 1.000 | 0.546 | 0.553 | 0.332 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.777 | 0.857 | 0.768 | 0.598 | 0.510 | 0.489 | 0.625 | 0.560 | 0.425 | 0.307 |
| LD | 10 | 0 | 0 | 0.939 | 0.656 | 0.702 | 0.568 | 0.401 | 0.539 | 0.500 | 0.613 | 0.499 | 0.280 |
| PF | 9 | 0 | 0 | 0.809 | 0.778 | 0.697 | 0.442 | 0.425 | 0.603 | 0.667 | 0.441 | 0.394 | 0.378 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.932 | 0.840 | 0.860 | 0.458 | 0.441 | 0.636 | 0.333 | 0.458 | 0.501 | 0.393 |
| think tank | 14 | 0 | 0 | 0.787 | 0.731 | 0.652 | 0.529 | 0.427 | 0.512 | 0.571 | 0.548 | 0.395 | 0.284 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.437 | 0.578 | 0.917 | 0.000 | 0.912 | 0.167 | 0.243 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.451 | 0.515 | 0.588 | 1.000 | 0.515 | 0.573 | 0.436 |
| unknown | 5 | 0 | 0 | 1.000 | 0.703 | 0.790 | 0.681 | 0.441 | 0.456 | 1.000 | 0.546 | 0.553 | 0.332 |

## Cards

27 cards (27 cases), 54 calls, 0 repairs, tokens 339532 in and 62245 out, cost 1.301514 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 0.586 | 1.000 | 0.739 | 0.744 | 0.802 | 0.857 | direct | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.554 | 0.373 | 0.609 | partial | - | - |
| ld-009 | LD | government | dev | 0.998 | 0.632 | 0.774 | 0.437 | 0.578 | 0.917 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.757 | 0.862 | 0.646 | 0.504 | 0.625 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.920 | 0.958 | 0.418 | 0.268 | 0.265 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.088 | 0.161 | 0.520 | 0.121 | 0.194 | partial | - | - |
| ld-020 | LD | think tank | dev | 1.000 | 0.197 | 0.329 | 0.814 | 0.189 | 0.538 | direct | - | - |
| ld-021 | LD | think tank | dev | 1.000 | 0.339 | 0.507 | 0.881 | 0.348 | 0.400 | direct | - | - |
| ld-023 | LD | news | dev | 1.000 | 0.836 | 0.911 | 0.252 | 0.490 | 0.625 | partial | - | - |
| ld-024 | LD | think tank | dev | 0.810 | 1.000 | 0.895 | 0.417 | 0.343 | 0.357 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.590 | 0.446 | 0.553 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.466 | 0.636 | 0.528 | 0.391 | 0.600 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.309 | 0.472 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.630 | 0.695 | 1.000 | partial | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 1.000 | 1.000 | 0.573 | 0.413 | 0.333 | direct | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.429 | 0.083 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.196 | 1.000 | 0.327 | 0.194 | 0.397 | 0.750 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.451 | 0.515 | 0.588 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.583 | 0.884 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.453 | 0.488 | 0.250 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.754 | 0.568 | 0.520 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.710 | 0.761 | 0.880 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.905 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.510 | 0.552 | 0.429 | partial | - | - |
| policy-018 | Policy | think tank | dev | 0.894 | 1.000 | 0.944 | 0.580 | 0.338 | 0.333 | direct | - | - |
| policy-019 | Policy | news | dev | 0.600 | 1.000 | 0.750 | 0.385 | 0.671 | 0.800 | partial | - | - |
| policy-021 | Policy | think tank | dev | 0.898 | 1.000 | 0.946 | 0.490 | 0.371 | 0.500 | direct | - | - |
