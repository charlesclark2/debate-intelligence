# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `held-out`, mode `replay`, 2026-12-26, commit `f4d7bc227db9`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 10 cards with evidence; 0 of 33774 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.772 | 0.668 | 0.636 | 0.552 | 0.475 | 0.589 | 0.700 | 0.679 | 0.360 | 0.353 |
| held-out | 10 | 0 | 0 | 0.772 | 0.668 | 0.636 | 0.552 | 0.475 | 0.589 | 0.700 | 0.679 | 0.360 | 0.353 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.604 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.558 | 0.459 | 0.503 | 0.419 | 0.441 | 0.445 | 0.700 | 0.633 | 0.318 | 0.238 |
| held-out | 10 | 0 | 0 | 0.558 | 0.459 | 0.503 | 0.419 | 0.441 | 0.445 | 0.700 | 0.633 | 0.318 | 0.238 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.529 | 0.329 | 0.414 | 0.000 | 0.781 | 0.447 | 0.326 |
| LD | 3 | 0 | 0 | 0.727 | 0.954 | 0.787 | 0.568 | 0.630 | 0.400 | 1.000 | 0.630 | 0.298 | 0.227 |
| PF | 5 | 0 | 0 | 0.708 | 0.522 | 0.532 | 0.551 | 0.440 | 0.696 | 0.800 | 0.665 | 0.337 | 0.388 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.719 | 0.818 | 0.713 | 0.408 | 0.606 | 0.700 | 1.000 | 0.677 | 0.424 | 0.407 |
| think tank | 4 | 0 | 0 | 0.704 | 0.324 | 0.352 | 0.399 | 0.267 | 0.229 | 0.500 | 0.741 | 0.166 | 0.118 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.869 | 0.655 | 1.000 | 1.000 | 0.655 | 0.348 | 0.591 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.915 | 0.601 | 0.810 | 0.500 | 0.601 | 0.593 | 0.531 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.529 | 0.329 | 0.414 | 0.000 | 0.781 | 0.447 | 0.326 |
| LD | 3 | 0 | 0 | 0.727 | 0.954 | 0.787 | 0.568 | 0.630 | 0.400 | 1.000 | 0.630 | 0.298 | 0.227 |
| PF | 5 | 0 | 0 | 0.708 | 0.522 | 0.532 | 0.551 | 0.440 | 0.696 | 0.800 | 0.665 | 0.337 | 0.388 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.719 | 0.818 | 0.713 | 0.408 | 0.606 | 0.700 | 1.000 | 0.677 | 0.424 | 0.407 |
| think tank | 4 | 0 | 0 | 0.704 | 0.324 | 0.352 | 0.399 | 0.267 | 0.229 | 0.500 | 0.741 | 0.166 | 0.118 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.869 | 0.655 | 1.000 | 1.000 | 0.655 | 0.348 | 0.591 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.915 | 0.601 | 0.810 | 0.500 | 0.601 | 0.593 | 0.531 |

## Cards

10 cards (11 cases), 20 calls, 0 repairs, tokens 224525 in and 25826 out, cost 0.70731 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-007 | LD | think tank | held-out | 0.817 | 1.000 | 0.899 | 0.736 | 0.615 | n/a | direct | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.177 | 0.737 | 0.400 | direct | - | - |
| ld-019 | LD | news | held-out | 1.000 | 0.863 | 0.927 | 0.792 | 0.537 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.793 | 0.591 | 0.677 | 0.255 | 0.544 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.090 | 0.165 | 0.778 | 0.358 | 0.588 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.746 | 1.000 | 0.854 | 0.869 | 0.655 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.855 | 0.641 | 0.893 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.206 | 0.342 | 0.083 | 0.097 | 0.100 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.974 | 0.561 | 0.727 | tangential | - | - |
