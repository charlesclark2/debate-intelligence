# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, card.mark_again 1.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-27, commit `11a29ebeab41`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

Explanations shortened: 0 answers whose only fault was a too-long explanation, kept with no repair (rule revision 1).

Every word underlined: asked about again 0, whole sentences left off 1, delivered with every word underlined 0.

unsupported_text_rate: 0 (0 of 27 cards with evidence; 0 of 69013 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.848 | 0.756 | 0.720 | 0.482 | 0.542 | 0.641 | 0.593 | 0.645 | 0.436 | 0.337 |
| dev | 27 | 0 | 0 | 0.848 | 0.756 | 0.720 | 0.482 | 0.542 | 0.641 | 0.593 | 0.645 | 0.436 | 0.337 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.804 | 0.603 | 0.689 | 0.449 | 0.463 | 0.632 | 0.593 | 0.611 | 0.423 | 0.302 |
| dev | 27 | 0 | 0 | 0.804 | 0.603 | 0.689 | 0.449 | 0.463 | 0.632 | 0.593 | 0.611 | 0.423 | 0.302 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.777 | 0.857 | 0.768 | 0.537 | 0.666 | 0.705 | 0.625 | 0.720 | 0.471 | 0.330 |
| LD | 10 | 0 | 0 | 0.939 | 0.656 | 0.702 | 0.483 | 0.419 | 0.522 | 0.500 | 0.629 | 0.435 | 0.256 |
| PF | 9 | 0 | 0 | 0.809 | 0.778 | 0.697 | 0.432 | 0.568 | 0.724 | 0.667 | 0.596 | 0.401 | 0.446 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.932 | 0.840 | 0.860 | 0.387 | 0.469 | 0.636 | 0.333 | 0.495 | 0.368 | 0.273 |
| think tank | 14 | 0 | 0 | 0.787 | 0.731 | 0.652 | 0.460 | 0.537 | 0.629 | 0.571 | 0.661 | 0.415 | 0.337 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.528 | 0.536 | 0.750 | 0.000 | 0.845 | 0.300 | 0.367 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.416 | 0.843 | 1.000 | 1.000 | 0.843 | 0.517 | 0.507 |
| unknown | 5 | 0 | 0 | 1.000 | 0.703 | 0.790 | 0.662 | 0.584 | 0.584 | 1.000 | 0.701 | 0.572 | 0.362 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.777 | 0.857 | 0.768 | 0.537 | 0.666 | 0.705 | 0.625 | 0.720 | 0.471 | 0.330 |
| LD | 10 | 0 | 0 | 0.939 | 0.656 | 0.702 | 0.483 | 0.419 | 0.522 | 0.500 | 0.629 | 0.435 | 0.256 |
| PF | 9 | 0 | 0 | 0.809 | 0.778 | 0.697 | 0.432 | 0.568 | 0.724 | 0.667 | 0.596 | 0.401 | 0.446 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.932 | 0.840 | 0.860 | 0.387 | 0.469 | 0.636 | 0.333 | 0.495 | 0.368 | 0.273 |
| think tank | 14 | 0 | 0 | 0.787 | 0.731 | 0.652 | 0.460 | 0.537 | 0.629 | 0.571 | 0.661 | 0.415 | 0.337 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.528 | 0.536 | 0.750 | 0.000 | 0.845 | 0.300 | 0.367 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.416 | 0.843 | 1.000 | 1.000 | 0.843 | 0.517 | 0.507 |
| unknown | 5 | 0 | 0 | 1.000 | 0.703 | 0.790 | 0.662 | 0.584 | 0.584 | 1.000 | 0.701 | 0.572 | 0.362 |

## Cards

27 cards (27 cases), 54 calls, 0 repairs, tokens 336346 in and 70416 out, cost 1.376852 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 0.586 | 1.000 | 0.739 | 0.486 | 0.802 | 0.857 | direct | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.239 | 0.256 | 0.435 | partial | - | - |
| ld-009 | LD | government | dev | 0.998 | 0.632 | 0.774 | 0.528 | 0.536 | 0.750 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.757 | 0.862 | 0.559 | 0.504 | 0.625 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.920 | 0.958 | 0.507 | 0.462 | 0.441 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.088 | 0.161 | 0.520 | 0.121 | 0.194 | partial | - | - |
| ld-020 | LD | think tank | dev | 1.000 | 0.197 | 0.329 | 0.814 | 0.189 | 0.538 | direct | - | - |
| ld-021 | LD | think tank | dev | 1.000 | 0.339 | 0.507 | 0.643 | 0.348 | 0.400 | direct | - | - |
| ld-023 | LD | news | dev | 1.000 | 0.836 | 0.911 | 0.152 | 0.490 | 0.625 | partial | - | - |
| ld-024 | LD | think tank | dev | 0.810 | 1.000 | 0.895 | 0.386 | 0.484 | 0.357 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.582 | 0.511 | 0.658 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.466 | 0.636 | 0.534 | 0.605 | 0.800 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.309 | 0.472 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.502 | 0.695 | 1.000 | partial | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 1.000 | 1.000 | 0.655 | 0.584 | 0.333 | direct | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.479 | 0.172 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.196 | 1.000 | 0.327 | 0.243 | 0.821 | 1.000 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.416 | 0.843 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.476 | 0.884 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.287 | 0.650 | 0.625 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.657 | 0.899 | 0.960 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.615 | 0.761 | 0.880 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.905 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.383 | 0.767 | 0.786 | partial | - | - |
| policy-018 | Policy | think tank | dev | 0.894 | 1.000 | 0.944 | 0.575 | 0.768 | 0.750 | direct | - | - |
| policy-019 | Policy | news | dev | 0.600 | 1.000 | 0.750 | 0.330 | 0.671 | 0.800 | partial | - | - |
| policy-021 | Policy | think tank | dev | 0.898 | 1.000 | 0.946 | 0.541 | 0.479 | 0.643 | direct | - | - |
