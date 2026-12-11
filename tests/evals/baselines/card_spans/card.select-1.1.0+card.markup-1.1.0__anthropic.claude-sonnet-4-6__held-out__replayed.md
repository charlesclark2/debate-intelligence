# Card span evaluation

card.select 1.1.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (route `complex_reasoning`, max_tokens 16384, temperature the route's default). Split `held-out`, mode `replay`, 2026-12-11, commit `b86a46bb1df6`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

A replay by this checkout of the recorded report `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out.json`: the answers its cassettes hold, cut as this checkout cuts them, the card.markup answers snapped to whole words and merged (markup snap and merge revision 1); no model was called. The recorded report stands beside it as the record of what was recorded.

unsupported_text_rate: 0 (0 of 10 cards with evidence; 0 of 26639 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.731 | 0.534 | 0.535 | 0.435 | 0.424 | 0.504 | 0.700 | 0.600 | 0.166 | 0.280 |
| held-out | 10 | 0 | 0 | 0.731 | 0.534 | 0.535 | 0.435 | 0.424 | 0.504 | 0.700 | 0.600 | 0.166 | 0.280 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.719 | 0.290 | 0.413 | 0.436 | 0.369 | 0.387 | 0.700 | 0.564 | 0.162 | 0.233 |
| held-out | 10 | 0 | 0 | 0.719 | 0.290 | 0.413 | 0.436 | 0.369 | 0.387 | 0.700 | 0.564 | 0.162 | 0.233 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 0.743 | 0.634 | 0.539 | 0.307 | 0.363 | 0.380 | 0.500 | 0.452 | 0.180 | 0.255 |
| LD | 3 | 0 | 0 | 0.490 | 0.633 | 0.551 | 0.254 | 0.321 | 0.310 | 0.667 | 0.431 | 0.197 | 0.310 |
| PF | 5 | 0 | 0 | 0.870 | 0.434 | 0.524 | 0.594 | 0.511 | 0.630 | 0.800 | 0.760 | 0.148 | 0.279 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.575 | 0.538 | 0.540 | 0.317 | 0.651 | 0.667 | 1.000 | 0.890 | 0.222 | 0.476 |
| think tank | 4 | 0 | 0 | 0.925 | 0.574 | 0.607 | 0.454 | 0.342 | 0.433 | 0.750 | 0.483 | 0.163 | 0.154 |
| government | 1 | 0 | 0 | 0.339 | 0.370 | 0.354 | 0.103 | 0.115 | 0.286 | 0.000 | 0.214 | 0.110 | 0.180 |
| journal | 1 | 0 | 0 | 0.632 | 0.093 | 0.163 | 0.570 | 0.253 | 0.244 | 1.000 | 0.702 | 0.061 | 0.108 |
| unknown | 2 | 0 | 0 | 0.743 | 0.752 | 0.662 | 0.612 | 0.603 | 0.685 | 0.500 | 0.683 | 0.196 | 0.410 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 0.743 | 0.634 | 0.539 | 0.307 | 0.363 | 0.380 | 0.500 | 0.452 | 0.180 | 0.255 |
| LD | 3 | 0 | 0 | 0.490 | 0.633 | 0.551 | 0.254 | 0.321 | 0.310 | 0.667 | 0.431 | 0.197 | 0.310 |
| PF | 5 | 0 | 0 | 0.870 | 0.434 | 0.524 | 0.594 | 0.511 | 0.630 | 0.800 | 0.760 | 0.148 | 0.279 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.575 | 0.538 | 0.540 | 0.317 | 0.651 | 0.667 | 1.000 | 0.890 | 0.222 | 0.476 |
| think tank | 4 | 0 | 0 | 0.925 | 0.574 | 0.607 | 0.454 | 0.342 | 0.433 | 0.750 | 0.483 | 0.163 | 0.154 |
| government | 1 | 0 | 0 | 0.339 | 0.370 | 0.354 | 0.103 | 0.115 | 0.286 | 0.000 | 0.214 | 0.110 | 0.180 |
| journal | 1 | 0 | 0 | 0.632 | 0.093 | 0.163 | 0.570 | 0.253 | 0.244 | 1.000 | 0.702 | 0.061 | 0.108 |
| unknown | 2 | 0 | 0 | 0.743 | 0.752 | 0.662 | 0.612 | 0.603 | 0.685 | 0.500 | 0.683 | 0.196 | 0.410 |

## Cards

10 cards (11 cases), 26 calls, 6 repairs, tokens 278572 in and 13892 out, cost 1.044096 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-007 | LD | think tank | held-out | 0.758 | 1.000 | 0.863 | 0.314 | 0.204 | n/a | direct | - | - |
| ld-011 | LD | government | held-out | 0.339 | 0.370 | 0.354 | 0.103 | 0.115 | 0.286 | partial | - | - |
| ld-015 | LD | news | held-out | 0.372 | 0.528 | 0.437 | 0.346 | 0.645 | 0.333 | direct | - | - |
| pf-001 | PF | news | held-out | 0.778 | 0.548 | 0.643 | 0.288 | 0.657 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.124 | 0.221 | 0.714 | 0.651 | 0.941 | partial | - | - |
| pf-014 | PF | think tank | held-out | 0.942 | 0.902 | 0.922 | 0.658 | 0.416 | 0.324 | direct | - | - |
| pf-021 | PF | journal | held-out | 0.632 | 0.093 | 0.163 | 0.570 | 0.253 | 0.244 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.504 | 0.670 | 0.741 | 0.578 | 0.643 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.268 | 0.423 | 0.131 | 0.098 | 0.033 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 0.487 | 1.000 | 0.655 | 0.483 | 0.627 | 0.727 | partial | - | - |
