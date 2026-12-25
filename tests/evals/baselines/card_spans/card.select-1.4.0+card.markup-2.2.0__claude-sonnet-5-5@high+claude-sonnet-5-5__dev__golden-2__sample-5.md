# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-25, commit `62c6db0f27e5`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 55380 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.857 | 0.783 | 0.738 | 0.576 | 0.464 | 0.526 | 0.450 | 0.543 | 0.384 | 0.285 |
| dev | 20 | 0 | 0 | 0.857 | 0.783 | 0.738 | 0.576 | 0.464 | 0.526 | 0.450 | 0.543 | 0.384 | 0.285 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.800 | 0.594 | 0.682 | 0.557 | 0.383 | 0.488 | 0.450 | 0.545 | 0.380 | 0.239 |
| dev | 20 | 0 | 0 | 0.800 | 0.594 | 0.682 | 0.557 | 0.383 | 0.488 | 0.450 | 0.545 | 0.380 | 0.239 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.792 | 1.000 | 0.858 | 0.568 | 0.576 | 0.556 | 0.800 | 0.576 | 0.385 | 0.207 |
| LD | 6 | 0 | 0 | 0.999 | 0.593 | 0.674 | 0.633 | 0.305 | 0.328 | 0.000 | 0.527 | 0.405 | 0.193 |
| PF | 9 | 0 | 0 | 0.799 | 0.789 | 0.713 | 0.543 | 0.508 | 0.655 | 0.556 | 0.536 | 0.369 | 0.402 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.691 | 0.800 | 0.663 | 0.397 | 0.507 | 0.500 | 0.497 | 0.339 | 0.200 |
| think tank | 9 | 0 | 0 | 0.778 | 0.720 | 0.615 | 0.501 | 0.409 | 0.510 | 0.444 | 0.528 | 0.367 | 0.279 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.569 | 0.440 | 0.417 | 0.000 | 0.440 | 0.251 | 0.249 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.502 | 0.769 | 0.941 | 1.000 | 0.769 | 0.435 | 0.561 |
| unknown | 5 | 0 | 0 | 0.975 | 0.884 | 0.917 | 0.658 | 0.563 | 0.504 | 0.400 | 0.583 | 0.459 | 0.298 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.792 | 1.000 | 0.858 | 0.568 | 0.576 | 0.556 | 0.800 | 0.576 | 0.385 | 0.207 |
| LD | 6 | 0 | 0 | 0.999 | 0.593 | 0.674 | 0.633 | 0.305 | 0.328 | 0.000 | 0.527 | 0.405 | 0.193 |
| PF | 9 | 0 | 0 | 0.799 | 0.789 | 0.713 | 0.543 | 0.508 | 0.655 | 0.556 | 0.536 | 0.369 | 0.402 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.691 | 0.800 | 0.663 | 0.397 | 0.507 | 0.500 | 0.497 | 0.339 | 0.200 |
| think tank | 9 | 0 | 0 | 0.778 | 0.720 | 0.615 | 0.501 | 0.409 | 0.510 | 0.444 | 0.528 | 0.367 | 0.279 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.569 | 0.440 | 0.417 | 0.000 | 0.440 | 0.251 | 0.249 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.502 | 0.769 | 0.941 | 1.000 | 0.769 | 0.435 | 0.561 |
| unknown | 5 | 0 | 0 | 0.975 | 0.884 | 0.917 | 0.658 | 0.563 | 0.504 | 0.400 | 0.583 | 0.459 | 0.298 |

## Cards

20 cards (20 cases), 41 calls, 1 repairs, tokens 270319 in and 28662 out, cost 0.827258 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.977 | 0.132 | 0.178 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.552 | 0.711 | 0.446 | 0.331 | 0.435 | partial | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.569 | 0.440 | 0.417 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.622 | 0.548 | 0.500 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.674 | 0.268 | 0.245 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.510 | 0.112 | 0.194 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.644 | 0.537 | 0.684 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.878 | 0.466 | 0.609 | 0.363 | 0.391 | 0.600 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.451 | 0.622 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.466 | 0.632 | 0.714 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 1.000 | 0.721 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.832 | 0.274 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.291 | 0.518 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.502 | 0.769 | 0.941 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.787 | 0.732 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.578 | 1.000 | 0.732 | 0.407 | 0.464 | 0.375 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.667 | 0.810 | 0.720 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.699 | 0.713 | 0.840 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 1.000 | 1.000 | 0.639 | 0.344 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.428 | 0.551 | 0.643 | partial | - | - |
