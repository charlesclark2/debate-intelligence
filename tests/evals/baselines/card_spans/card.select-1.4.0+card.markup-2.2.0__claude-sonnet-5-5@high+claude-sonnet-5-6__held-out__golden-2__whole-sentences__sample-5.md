# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `held-out`, mode `replay`, 2026-12-26, commit `f4d7bc227db9`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 10 cards with evidence; 0 of 25644 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.868 | 0.728 | 0.706 | 0.636 | 0.546 | 0.703 | 0.700 | 0.761 | 0.298 | 0.289 |
| held-out | 10 | 0 | 0 | 0.868 | 0.728 | 0.706 | 0.636 | 0.546 | 0.703 | 0.700 | 0.761 | 0.298 | 0.289 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.673 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.819 | 0.511 | 0.629 | 0.524 | 0.507 | 0.587 | 0.700 | 0.684 | 0.275 | 0.201 |
| held-out | 10 | 0 | 0 | 0.819 | 0.511 | 0.629 | 0.524 | 0.507 | 0.587 | 0.700 | 0.684 | 0.275 | 0.201 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.522 | 0.329 | 0.414 | 0.000 | 0.781 | 0.299 | 0.293 |
| LD | 3 | 0 | 0 | 0.731 | 1.000 | 0.814 | 0.622 | 0.758 | 1.000 | 1.000 | 0.758 | 0.217 | 0.227 |
| PF | 5 | 0 | 0 | 0.898 | 0.615 | 0.655 | 0.691 | 0.505 | 0.760 | 0.800 | 0.755 | 0.314 | 0.299 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.787 | 0.823 | 0.724 | 0.460 | 0.735 | 1.000 | 1.000 | 0.887 | 0.205 | 0.237 |
| think tank | 4 | 0 | 0 | 0.894 | 0.471 | 0.518 | 0.573 | 0.360 | 0.383 | 0.500 | 0.785 | 0.263 | 0.163 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.869 | 0.655 | 1.000 | 1.000 | 0.655 | 0.484 | 0.597 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.912 | 0.579 | 0.739 | 0.500 | 0.579 | 0.351 | 0.374 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.522 | 0.329 | 0.414 | 0.000 | 0.781 | 0.299 | 0.293 |
| LD | 3 | 0 | 0 | 0.731 | 1.000 | 0.814 | 0.622 | 0.758 | 1.000 | 1.000 | 0.758 | 0.217 | 0.227 |
| PF | 5 | 0 | 0 | 0.898 | 0.615 | 0.655 | 0.691 | 0.505 | 0.760 | 0.800 | 0.755 | 0.314 | 0.299 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.787 | 0.823 | 0.724 | 0.460 | 0.735 | 1.000 | 1.000 | 0.887 | 0.205 | 0.237 |
| think tank | 4 | 0 | 0 | 0.894 | 0.471 | 0.518 | 0.573 | 0.360 | 0.383 | 0.500 | 0.785 | 0.263 | 0.163 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.869 | 0.655 | 1.000 | 1.000 | 0.655 | 0.484 | 0.597 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.912 | 0.579 | 0.739 | 0.500 | 0.579 | 0.351 | 0.374 |

## Cards

10 cards (11 cases), 20 calls, 0 repairs, tokens 218003 in and 26135 out, cost 0.697356 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-007 | LD | think tank | held-out | 0.829 | 1.000 | 0.907 | 0.849 | 0.615 | n/a | direct | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.208 | 1.000 | 1.000 | direct | - | - |
| ld-019 | LD | news | held-out | 1.000 | 1.000 | 1.000 | 0.810 | 0.660 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.469 | 0.638 | 0.361 | 0.544 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.090 | 0.165 | 0.778 | 0.358 | 0.588 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.745 | 0.586 | 0.656 | 0.595 | 0.371 | 0.459 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.746 | 1.000 | 0.854 | 0.869 | 0.655 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.851 | 0.597 | 0.750 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.206 | 0.342 | 0.069 | 0.097 | 0.100 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.974 | 0.561 | 0.727 | tangential | - | - |
