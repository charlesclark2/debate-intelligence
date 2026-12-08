# Card span evaluation

card.select 1.1.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (route `complex_reasoning`, max_tokens 16384, temperature the route's default). Split `held-out`, mode `replay`, 2026-12-08, commit `094735ff95d8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 10 cards with evidence; 0 of 26639 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.731 | 0.534 | 0.535 | 0.436 | 0.421 | 0.504 | 0.700 | 0.594 | 0.165 | 0.268 |
| held-out | 10 | 0 | 0 | 0.731 | 0.534 | 0.535 | 0.436 | 0.421 | 0.504 | 0.700 | 0.594 | 0.165 | 0.268 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.719 | 0.290 | 0.413 | 0.438 | 0.366 | 0.387 | 0.700 | 0.560 | 0.160 | 0.222 |
| held-out | 10 | 0 | 0 | 0.719 | 0.290 | 0.413 | 0.438 | 0.366 | 0.387 | 0.700 | 0.560 | 0.160 | 0.222 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 0.743 | 0.634 | 0.539 | 0.305 | 0.359 | 0.380 | 0.500 | 0.447 | 0.174 | 0.244 |
| LD | 3 | 0 | 0 | 0.490 | 0.633 | 0.551 | 0.254 | 0.315 | 0.310 | 0.667 | 0.421 | 0.193 | 0.292 |
| PF | 5 | 0 | 0 | 0.870 | 0.434 | 0.524 | 0.597 | 0.509 | 0.630 | 0.800 | 0.757 | 0.149 | 0.267 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.575 | 0.538 | 0.540 | 0.318 | 0.646 | 0.667 | 1.000 | 0.883 | 0.224 | 0.459 |
| think tank | 4 | 0 | 0 | 0.925 | 0.574 | 0.607 | 0.455 | 0.341 | 0.433 | 0.750 | 0.481 | 0.162 | 0.149 |
| government | 1 | 0 | 0 | 0.339 | 0.370 | 0.354 | 0.100 | 0.109 | 0.286 | 0.000 | 0.203 | 0.100 | 0.159 |
| journal | 1 | 0 | 0 | 0.632 | 0.093 | 0.163 | 0.582 | 0.251 | 0.244 | 1.000 | 0.696 | 0.065 | 0.108 |
| unknown | 2 | 0 | 0 | 0.743 | 0.752 | 0.662 | 0.610 | 0.597 | 0.685 | 0.500 | 0.677 | 0.191 | 0.388 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 0.743 | 0.634 | 0.539 | 0.305 | 0.359 | 0.380 | 0.500 | 0.447 | 0.174 | 0.244 |
| LD | 3 | 0 | 0 | 0.490 | 0.633 | 0.551 | 0.254 | 0.315 | 0.310 | 0.667 | 0.421 | 0.193 | 0.292 |
| PF | 5 | 0 | 0 | 0.870 | 0.434 | 0.524 | 0.597 | 0.509 | 0.630 | 0.800 | 0.757 | 0.149 | 0.267 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.575 | 0.538 | 0.540 | 0.318 | 0.646 | 0.667 | 1.000 | 0.883 | 0.224 | 0.459 |
| think tank | 4 | 0 | 0 | 0.925 | 0.574 | 0.607 | 0.455 | 0.341 | 0.433 | 0.750 | 0.481 | 0.162 | 0.149 |
| government | 1 | 0 | 0 | 0.339 | 0.370 | 0.354 | 0.100 | 0.109 | 0.286 | 0.000 | 0.203 | 0.100 | 0.159 |
| journal | 1 | 0 | 0 | 0.632 | 0.093 | 0.163 | 0.582 | 0.251 | 0.244 | 1.000 | 0.696 | 0.065 | 0.108 |
| unknown | 2 | 0 | 0 | 0.743 | 0.752 | 0.662 | 0.610 | 0.597 | 0.685 | 0.500 | 0.677 | 0.191 | 0.388 |

## Cards

10 cards (11 cases), 26 calls, 6 repairs, tokens 278572 in and 13892 out, cost 1.044096 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-007 | LD | think tank | held-out | 0.758 | 1.000 | 0.863 | 0.313 | 0.201 | n/a | direct | - | - |
| ld-011 | LD | government | held-out | 0.339 | 0.370 | 0.354 | 0.100 | 0.109 | 0.286 | partial | - | - |
| ld-015 | LD | news | held-out | 0.372 | 0.528 | 0.437 | 0.347 | 0.634 | 0.333 | direct | - | - |
| pf-001 | PF | news | held-out | 0.778 | 0.548 | 0.643 | 0.289 | 0.657 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.124 | 0.221 | 0.714 | 0.651 | 0.941 | partial | - | - |
| pf-014 | PF | think tank | held-out | 0.942 | 0.902 | 0.922 | 0.661 | 0.415 | 0.324 | direct | - | - |
| pf-021 | PF | journal | held-out | 0.632 | 0.093 | 0.163 | 0.582 | 0.251 | 0.244 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.504 | 0.670 | 0.739 | 0.572 | 0.643 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.268 | 0.423 | 0.130 | 0.096 | 0.033 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 0.487 | 1.000 | 0.655 | 0.481 | 0.623 | 0.727 | partial | - | - |
