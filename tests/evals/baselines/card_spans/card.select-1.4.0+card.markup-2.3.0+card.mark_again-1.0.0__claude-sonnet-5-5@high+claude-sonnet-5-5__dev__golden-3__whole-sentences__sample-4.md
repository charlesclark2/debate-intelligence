# Card span evaluation

card.select 1.4.0, card.markup 2.3.0, card.mark_again 1.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-27, commit `23090eab7c1c`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

Explanations shortened: 0 answers whose only fault was a too-long explanation, kept with no repair (rule revision 1).

Every word underlined: asked about again 0, whole sentences left off 0, delivered with every word underlined 0.

unsupported_text_rate: 0 (0 of 27 cards with evidence; 0 of 69013 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.848 | 0.756 | 0.720 | 0.551 | 0.397 | 0.464 | 0.593 | 0.487 | 0.380 | 0.344 |
| dev | 27 | 0 | 0 | 0.848 | 0.756 | 0.720 | 0.551 | 0.397 | 0.464 | 0.593 | 0.487 | 0.380 | 0.344 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.804 | 0.603 | 0.689 | 0.530 | 0.327 | 0.408 | 0.593 | 0.433 | 0.369 | 0.304 |
| dev | 27 | 0 | 0 | 0.804 | 0.603 | 0.689 | 0.530 | 0.327 | 0.408 | 0.593 | 0.433 | 0.369 | 0.304 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.777 | 0.857 | 0.768 | 0.550 | 0.395 | 0.392 | 0.625 | 0.442 | 0.437 | 0.303 |
| LD | 10 | 0 | 0 | 0.939 | 0.656 | 0.702 | 0.567 | 0.360 | 0.420 | 0.500 | 0.544 | 0.371 | 0.282 |
| PF | 9 | 0 | 0 | 0.809 | 0.778 | 0.697 | 0.533 | 0.440 | 0.590 | 0.667 | 0.463 | 0.336 | 0.463 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.932 | 0.840 | 0.860 | 0.463 | 0.356 | 0.397 | 0.333 | 0.378 | 0.303 | 0.331 |
| think tank | 14 | 0 | 0 | 0.787 | 0.731 | 0.652 | 0.563 | 0.367 | 0.472 | 0.571 | 0.468 | 0.358 | 0.308 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.453 | 0.598 | 0.750 | 0.000 | 0.944 | 0.400 | 0.296 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.562 | 0.638 | 0.706 | 1.000 | 0.638 | 0.502 | 0.723 |
| unknown | 5 | 0 | 0 | 1.000 | 0.703 | 0.790 | 0.638 | 0.444 | 0.402 | 1.000 | 0.546 | 0.491 | 0.392 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.777 | 0.857 | 0.768 | 0.550 | 0.395 | 0.392 | 0.625 | 0.442 | 0.437 | 0.303 |
| LD | 10 | 0 | 0 | 0.939 | 0.656 | 0.702 | 0.567 | 0.360 | 0.420 | 0.500 | 0.544 | 0.371 | 0.282 |
| PF | 9 | 0 | 0 | 0.809 | 0.778 | 0.697 | 0.533 | 0.440 | 0.590 | 0.667 | 0.463 | 0.336 | 0.463 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.932 | 0.840 | 0.860 | 0.463 | 0.356 | 0.397 | 0.333 | 0.378 | 0.303 | 0.331 |
| think tank | 14 | 0 | 0 | 0.787 | 0.731 | 0.652 | 0.563 | 0.367 | 0.472 | 0.571 | 0.468 | 0.358 | 0.308 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.453 | 0.598 | 0.750 | 0.000 | 0.944 | 0.400 | 0.296 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.562 | 0.638 | 0.706 | 1.000 | 0.638 | 0.502 | 0.723 |
| unknown | 5 | 0 | 0 | 1.000 | 0.703 | 0.790 | 0.638 | 0.444 | 0.402 | 1.000 | 0.546 | 0.491 | 0.392 |

## Cards

27 cards (27 cases), 54 calls, 0 repairs, tokens 336616 in and 30546 out, cost 0.978692 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 0.586 | 1.000 | 0.739 | 0.994 | 0.802 | 0.857 | direct | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.157 | 0.105 | 0.174 | partial | - | - |
| ld-009 | LD | government | dev | 0.998 | 0.632 | 0.774 | 0.453 | 0.598 | 0.750 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.757 | 0.862 | 0.614 | 0.440 | 0.438 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.920 | 0.958 | 0.632 | 0.255 | 0.147 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.088 | 0.161 | 0.520 | 0.121 | 0.194 | partial | - | - |
| ld-020 | LD | think tank | dev | 1.000 | 0.197 | 0.329 | 0.667 | 0.127 | 0.308 | direct | - | - |
| ld-021 | LD | think tank | dev | 1.000 | 0.339 | 0.507 | 0.873 | 0.318 | 0.350 | direct | - | - |
| ld-023 | LD | news | dev | 1.000 | 0.836 | 0.911 | 0.252 | 0.490 | 0.625 | partial | - | - |
| ld-024 | LD | think tank | dev | 0.810 | 1.000 | 0.895 | 0.506 | 0.343 | 0.357 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.609 | 0.315 | 0.368 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.466 | 0.636 | 0.528 | 0.391 | 0.600 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.309 | 0.472 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.651 | 0.466 | 0.714 | partial | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 1.000 | 1.000 | 0.655 | 0.584 | 0.333 | direct | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.834 | 0.194 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.196 | 1.000 | 0.327 | 0.389 | 0.821 | 1.000 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.562 | 0.638 | 0.706 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.571 | 0.554 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.442 | 0.358 | 0.250 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.486 | 0.478 | 0.440 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.432 | 0.420 | 0.240 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.905 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.655 | 0.306 | 0.429 | partial | - | - |
| policy-018 | Policy | think tank | dev | 0.894 | 1.000 | 0.944 | 0.711 | 0.461 | 0.417 | direct | - | - |
| policy-019 | Policy | news | dev | 0.600 | 1.000 | 0.750 | 0.471 | 0.671 | 0.800 | partial | - | - |
| policy-021 | Policy | think tank | dev | 0.898 | 1.000 | 0.946 | 0.297 | 0.140 | 0.357 | direct | - | - |
