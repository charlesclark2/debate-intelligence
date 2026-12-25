# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-25, commit `62c6db0f27e5`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 51706 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.838 | 0.708 | 0.673 | 0.568 | 0.493 | 0.558 | 0.400 | 0.611 | 0.370 | 0.298 |
| dev | 20 | 0 | 0 | 0.838 | 0.708 | 0.673 | 0.568 | 0.493 | 0.558 | 0.400 | 0.611 | 0.370 | 0.298 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.779 | 0.541 | 0.638 | 0.554 | 0.391 | 0.491 | 0.400 | 0.577 | 0.356 | 0.233 |
| dev | 20 | 0 | 0 | 0.779 | 0.541 | 0.638 | 0.554 | 0.391 | 0.491 | 0.400 | 0.577 | 0.356 | 0.233 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.764 | 0.772 | 0.701 | 0.651 | 0.594 | 0.534 | 0.600 | 0.698 | 0.480 | 0.251 |
| LD | 6 | 0 | 0 | 1.000 | 0.573 | 0.666 | 0.578 | 0.315 | 0.403 | 0.000 | 0.572 | 0.353 | 0.156 |
| PF | 9 | 0 | 0 | 0.770 | 0.763 | 0.661 | 0.514 | 0.556 | 0.689 | 0.556 | 0.589 | 0.315 | 0.434 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.751 | 0.844 | 0.631 | 0.369 | 0.453 | 0.500 | 0.446 | 0.323 | 0.178 |
| think tank | 9 | 0 | 0 | 0.763 | 0.645 | 0.559 | 0.483 | 0.434 | 0.498 | 0.222 | 0.572 | 0.303 | 0.257 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.534 | 0.448 | 0.750 | 0.000 | 0.707 | 0.125 | 0.118 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.580 | 0.771 | 0.941 | 1.000 | 0.771 | 0.675 | 0.561 |
| unknown | 5 | 0 | 0 | 0.924 | 0.743 | 0.768 | 0.674 | 0.652 | 0.613 | 0.600 | 0.764 | 0.508 | 0.427 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.764 | 0.772 | 0.701 | 0.651 | 0.594 | 0.534 | 0.600 | 0.698 | 0.480 | 0.251 |
| LD | 6 | 0 | 0 | 1.000 | 0.573 | 0.666 | 0.578 | 0.315 | 0.403 | 0.000 | 0.572 | 0.353 | 0.156 |
| PF | 9 | 0 | 0 | 0.770 | 0.763 | 0.661 | 0.514 | 0.556 | 0.689 | 0.556 | 0.589 | 0.315 | 0.434 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.751 | 0.844 | 0.631 | 0.369 | 0.453 | 0.500 | 0.446 | 0.323 | 0.178 |
| think tank | 9 | 0 | 0 | 0.763 | 0.645 | 0.559 | 0.483 | 0.434 | 0.498 | 0.222 | 0.572 | 0.303 | 0.257 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.534 | 0.448 | 0.750 | 0.000 | 0.707 | 0.125 | 0.118 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.580 | 0.771 | 0.941 | 1.000 | 0.771 | 0.675 | 0.561 |
| unknown | 5 | 0 | 0 | 0.924 | 0.743 | 0.768 | 0.674 | 0.652 | 0.613 | 0.600 | 0.764 | 0.508 | 0.427 |

## Cards

20 cards (20 cases), 42 calls, 2 repairs, tokens 269859 in and 27986 out, cost 0.819578 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.725 | 0.146 | 0.267 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.304 | 0.222 | 0.348 | partial | - | - |
| ld-009 | LD | government | dev | 0.998 | 0.632 | 0.774 | 0.534 | 0.448 | 0.750 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.661 | 0.724 | 0.688 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.650 | 0.239 | 0.170 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.592 | 0.112 | 0.194 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.821 | 0.377 | 0.474 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.466 | 0.636 | 0.635 | 0.572 | 0.800 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.216 | 0.355 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.517 | 0.695 | 1.000 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.623 | 0.956 | 0.754 | 0.529 | 0.726 | 0.500 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.763 | 0.275 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.237 | 0.666 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.580 | 0.771 | 0.941 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.549 | 0.925 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.473 | 0.488 | 0.250 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.676 | 0.771 | 0.680 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.807 | 0.741 | 0.840 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.868 | 0.470 | 0.400 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.431 | 0.501 | 0.500 | partial | - | - |
