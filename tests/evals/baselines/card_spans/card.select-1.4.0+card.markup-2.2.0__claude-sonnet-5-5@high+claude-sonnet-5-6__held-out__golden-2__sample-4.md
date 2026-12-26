# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `held-out`, mode `replay`, 2026-12-26, commit `f4d7bc227db9`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 10 cards with evidence; 0 of 33245 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.793 | 0.668 | 0.643 | 0.590 | 0.478 | 0.579 | 0.700 | 0.649 | 0.293 | 0.284 |
| held-out | 10 | 0 | 0 | 0.793 | 0.668 | 0.643 | 0.590 | 0.478 | 0.579 | 0.700 | 0.649 | 0.293 | 0.284 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.611 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.567 | 0.459 | 0.507 | 0.492 | 0.416 | 0.400 | 0.700 | 0.597 | 0.252 | 0.185 |
| held-out | 10 | 0 | 0 | 0.567 | 0.459 | 0.507 | 0.492 | 0.416 | 0.400 | 0.700 | 0.597 | 0.252 | 0.185 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.528 | 0.312 | 0.397 | 0.000 | 0.600 | 0.461 | 0.326 |
| LD | 3 | 0 | 0 | 0.727 | 0.954 | 0.787 | 0.631 | 0.686 | 0.933 | 1.000 | 0.686 | 0.256 | 0.220 |
| PF | 5 | 0 | 0 | 0.749 | 0.522 | 0.545 | 0.591 | 0.419 | 0.580 | 0.800 | 0.647 | 0.233 | 0.281 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.788 | 0.818 | 0.734 | 0.497 | 0.740 | 0.967 | 1.000 | 0.833 | 0.239 | 0.282 |
| think tank | 4 | 0 | 0 | 0.704 | 0.324 | 0.352 | 0.414 | 0.231 | 0.218 | 0.500 | 0.571 | 0.171 | 0.115 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.991 | 0.566 | 0.812 | 1.000 | 0.566 | 0.338 | 0.497 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.882 | 0.534 | 0.614 | 0.500 | 0.534 | 0.508 | 0.436 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.528 | 0.312 | 0.397 | 0.000 | 0.600 | 0.461 | 0.326 |
| LD | 3 | 0 | 0 | 0.727 | 0.954 | 0.787 | 0.631 | 0.686 | 0.933 | 1.000 | 0.686 | 0.256 | 0.220 |
| PF | 5 | 0 | 0 | 0.749 | 0.522 | 0.545 | 0.591 | 0.419 | 0.580 | 0.800 | 0.647 | 0.233 | 0.281 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.788 | 0.818 | 0.734 | 0.497 | 0.740 | 0.967 | 1.000 | 0.833 | 0.239 | 0.282 |
| think tank | 4 | 0 | 0 | 0.704 | 0.324 | 0.352 | 0.414 | 0.231 | 0.218 | 0.500 | 0.571 | 0.171 | 0.115 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.991 | 0.566 | 0.812 | 1.000 | 0.566 | 0.338 | 0.497 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.882 | 0.534 | 0.614 | 0.500 | 0.534 | 0.508 | 0.436 |

## Cards

10 cards (11 cases), 20 calls, 0 repairs, tokens 224085 in and 27406 out, cost 0.72223 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-007 | LD | think tank | held-out | 0.817 | 1.000 | 0.899 | 0.840 | 0.553 | n/a | direct | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.227 | 0.894 | 0.933 | direct | - | - |
| ld-019 | LD | news | held-out | 1.000 | 0.863 | 0.927 | 0.827 | 0.611 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.591 | 0.742 | 0.437 | 0.715 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.090 | 0.165 | 0.751 | 0.308 | 0.588 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.746 | 1.000 | 0.854 | 0.991 | 0.566 | 0.812 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.774 | 0.506 | 0.500 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.206 | 0.342 | 0.067 | 0.062 | 0.067 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.989 | 0.561 | 0.727 | tangential | - | - |
