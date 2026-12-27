# Card span evaluation

card.select 1.4.0, card.markup 2.3.0, card.mark_again 1.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-27, commit `23090eab7c1c`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

Explanations shortened: 0 answers whose only fault was a too-long explanation, kept with no repair (rule revision 1).

Every word underlined: asked about again 0, whole sentences left off 0, delivered with every word underlined 0.

unsupported_text_rate: 0 (0 of 27 cards with evidence; 0 of 72120 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.855 | 0.818 | 0.767 | 0.586 | 0.417 | 0.487 | 0.630 | 0.483 | 0.409 | 0.364 |
| dev | 27 | 0 | 0 | 0.855 | 0.818 | 0.767 | 0.586 | 0.417 | 0.487 | 0.630 | 0.483 | 0.409 | 0.364 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.820 | 0.642 | 0.720 | 0.569 | 0.348 | 0.458 | 0.630 | 0.450 | 0.405 | 0.335 |
| dev | 27 | 0 | 0 | 0.820 | 0.642 | 0.720 | 0.569 | 0.348 | 0.458 | 0.630 | 0.450 | 0.405 | 0.335 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.794 | 1.000 | 0.867 | 0.585 | 0.429 | 0.393 | 0.750 | 0.429 | 0.432 | 0.276 |
| LD | 10 | 0 | 0 | 0.958 | 0.674 | 0.722 | 0.618 | 0.382 | 0.481 | 0.500 | 0.542 | 0.445 | 0.324 |
| PF | 9 | 0 | 0 | 0.796 | 0.815 | 0.729 | 0.551 | 0.444 | 0.589 | 0.667 | 0.466 | 0.340 | 0.502 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.932 | 0.800 | 0.831 | 0.575 | 0.379 | 0.429 | 0.333 | 0.416 | 0.421 | 0.323 |
| think tank | 14 | 0 | 0 | 0.811 | 0.790 | 0.702 | 0.579 | 0.395 | 0.511 | 0.714 | 0.492 | 0.404 | 0.382 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.424 | 0.598 | 0.750 | 0.000 | 0.598 | 0.186 | 0.160 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.562 | 0.638 | 0.706 | 1.000 | 0.638 | 0.487 | 0.679 |
| unknown | 5 | 0 | 0 | 0.975 | 0.845 | 0.894 | 0.653 | 0.443 | 0.382 | 0.800 | 0.487 | 0.438 | 0.332 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.794 | 1.000 | 0.867 | 0.585 | 0.429 | 0.393 | 0.750 | 0.429 | 0.432 | 0.276 |
| LD | 10 | 0 | 0 | 0.958 | 0.674 | 0.722 | 0.618 | 0.382 | 0.481 | 0.500 | 0.542 | 0.445 | 0.324 |
| PF | 9 | 0 | 0 | 0.796 | 0.815 | 0.729 | 0.551 | 0.444 | 0.589 | 0.667 | 0.466 | 0.340 | 0.502 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.932 | 0.800 | 0.831 | 0.575 | 0.379 | 0.429 | 0.333 | 0.416 | 0.421 | 0.323 |
| think tank | 14 | 0 | 0 | 0.811 | 0.790 | 0.702 | 0.579 | 0.395 | 0.511 | 0.714 | 0.492 | 0.404 | 0.382 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.424 | 0.598 | 0.750 | 0.000 | 0.598 | 0.186 | 0.160 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.562 | 0.638 | 0.706 | 1.000 | 0.638 | 0.487 | 0.679 |
| unknown | 5 | 0 | 0 | 0.975 | 0.845 | 0.894 | 0.653 | 0.443 | 0.382 | 0.800 | 0.487 | 0.438 | 0.332 |

## Cards

27 cards (27 cases), 55 calls, 1 repairs, tokens 346006 in and 32093 out, cost 1.012942 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 0.586 | 1.000 | 0.739 | 0.994 | 0.802 | 0.857 | direct | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.552 | 0.711 | 0.598 | 0.331 | 0.435 | partial | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.424 | 0.598 | 0.750 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.757 | 0.862 | 0.614 | 0.440 | 0.438 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.920 | 0.958 | 0.690 | 0.308 | 0.265 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.088 | 0.161 | 0.520 | 0.121 | 0.194 | partial | - | - |
| ld-020 | LD | think tank | dev | 1.000 | 0.427 | 0.598 | 0.676 | 0.218 | 0.538 | direct | - | - |
| ld-021 | LD | think tank | dev | 1.000 | 0.170 | 0.290 | 0.838 | 0.171 | 0.350 | direct | - | - |
| ld-023 | LD | news | dev | 1.000 | 0.836 | 0.911 | 0.388 | 0.490 | 0.625 | partial | - | - |
| ld-024 | LD | think tank | dev | 1.000 | 0.996 | 0.998 | 0.436 | 0.343 | 0.357 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.584 | 0.316 | 0.421 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.878 | 0.466 | 0.609 | 0.493 | 0.382 | 0.500 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.645 | 0.784 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.811 | 0.695 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 1.000 | 1.000 | 0.655 | 0.584 | 0.333 | direct | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.820 | 0.175 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.196 | 1.000 | 0.327 | 0.235 | 0.397 | 0.750 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.562 | 0.638 | 0.706 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.800 | 0.809 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.578 | 1.000 | 0.732 | 0.652 | 0.464 | 0.375 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.600 | 0.478 | 0.440 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.633 | 0.535 | 0.520 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 1.000 | 1.000 | 0.905 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.437 | 0.331 | 0.286 | partial | - | - |
| policy-018 | Policy | think tank | dev | 0.894 | 1.000 | 0.944 | 0.832 | 0.723 | 0.667 | direct | - | - |
| policy-019 | Policy | news | dev | 0.600 | 1.000 | 0.750 | 0.324 | 0.434 | 0.300 | partial | - | - |
| policy-021 | Policy | think tank | dev | 0.898 | 1.000 | 0.946 | 0.297 | 0.140 | 0.357 | direct | - | - |
