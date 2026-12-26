# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `held-out`, mode `replay`, 2026-12-26, commit `f4d7bc227db9`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 10 cards with evidence; 0 of 33245 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.793 | 0.668 | 0.643 | 0.573 | 0.535 | 0.628 | 0.700 | 0.754 | 0.293 | 0.284 |
| held-out | 10 | 0 | 0 | 0.793 | 0.668 | 0.643 | 0.573 | 0.535 | 0.628 | 0.700 | 0.754 | 0.293 | 0.284 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.611 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.567 | 0.459 | 0.507 | 0.448 | 0.479 | 0.452 | 0.700 | 0.687 | 0.252 | 0.185 |
| held-out | 10 | 0 | 0 | 0.567 | 0.459 | 0.507 | 0.448 | 0.479 | 0.452 | 0.700 | 0.687 | 0.252 | 0.185 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.523 | 0.329 | 0.414 | 0.000 | 0.781 | 0.461 | 0.326 |
| LD | 3 | 0 | 0 | 0.727 | 0.954 | 0.787 | 0.617 | 0.777 | 1.000 | 1.000 | 0.777 | 0.256 | 0.220 |
| PF | 5 | 0 | 0 | 0.749 | 0.522 | 0.545 | 0.566 | 0.473 | 0.639 | 0.800 | 0.724 | 0.233 | 0.281 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.788 | 0.818 | 0.734 | 0.454 | 0.793 | 1.000 | 1.000 | 0.887 | 0.239 | 0.282 |
| think tank | 4 | 0 | 0 | 0.704 | 0.324 | 0.352 | 0.428 | 0.282 | 0.229 | 0.500 | 0.760 | 0.171 | 0.115 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.869 | 0.655 | 1.000 | 1.000 | 0.655 | 0.338 | 0.497 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.893 | 0.596 | 0.667 | 0.500 | 0.596 | 0.508 | 0.436 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.523 | 0.329 | 0.414 | 0.000 | 0.781 | 0.461 | 0.326 |
| LD | 3 | 0 | 0 | 0.727 | 0.954 | 0.787 | 0.617 | 0.777 | 1.000 | 1.000 | 0.777 | 0.256 | 0.220 |
| PF | 5 | 0 | 0 | 0.749 | 0.522 | 0.545 | 0.566 | 0.473 | 0.639 | 0.800 | 0.724 | 0.233 | 0.281 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.788 | 0.818 | 0.734 | 0.454 | 0.793 | 1.000 | 1.000 | 0.887 | 0.239 | 0.282 |
| think tank | 4 | 0 | 0 | 0.704 | 0.324 | 0.352 | 0.428 | 0.282 | 0.229 | 0.500 | 0.760 | 0.171 | 0.115 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.869 | 0.655 | 1.000 | 1.000 | 0.655 | 0.338 | 0.497 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.893 | 0.596 | 0.667 | 0.500 | 0.596 | 0.508 | 0.436 |

## Cards

10 cards (11 cases), 20 calls, 0 repairs, tokens 224085 in and 27406 out, cost 0.72223 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-007 | LD | think tank | held-out | 0.817 | 1.000 | 0.899 | 0.860 | 0.672 | n/a | direct | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.179 | 1.000 | 1.000 | direct | - | - |
| ld-019 | LD | news | held-out | 1.000 | 0.863 | 0.927 | 0.810 | 0.660 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.591 | 0.742 | 0.372 | 0.720 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.090 | 0.165 | 0.778 | 0.358 | 0.588 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.746 | 1.000 | 0.854 | 0.869 | 0.655 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.811 | 0.632 | 0.607 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.206 | 0.342 | 0.073 | 0.097 | 0.100 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.974 | 0.561 | 0.727 | tangential | - | - |
