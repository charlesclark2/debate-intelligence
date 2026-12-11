# Card span evaluation

card.select 1.1.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (route `complex_reasoning`, max_tokens 16384, temperature the route's default). Split `all`, mode `replay`, 2026-12-11, commit `10550bcf2e67`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 71134 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.730 | 0.532 | 0.521 | 0.401 | 0.407 | 0.465 | 0.733 | 0.631 | 0.176 | 0.228 |
| dev | 20 | 0 | 0 | 0.729 | 0.531 | 0.515 | 0.383 | 0.401 | 0.447 | 0.750 | 0.652 | 0.181 | 0.209 |
| held-out | 10 | 0 | 0 | 0.731 | 0.534 | 0.535 | 0.436 | 0.421 | 0.504 | 0.700 | 0.594 | 0.165 | 0.268 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.674 | 0.341 | 0.453 | 0.384 | 0.332 | 0.402 | 0.733 | 0.604 | 0.152 | 0.192 |
| dev | 20 | 0 | 0 | 0.646 | 0.387 | 0.484 | 0.354 | 0.312 | 0.410 | 0.750 | 0.638 | 0.148 | 0.178 |
| held-out | 10 | 0 | 0 | 0.719 | 0.290 | 0.413 | 0.438 | 0.366 | 0.387 | 0.700 | 0.560 | 0.160 | 0.222 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.777 | 0.571 | 0.570 | 0.457 | 0.391 | 0.367 | 0.857 | 0.593 | 0.202 | 0.184 |
| LD | 9 | 0 | 0 | 0.778 | 0.554 | 0.580 | 0.372 | 0.320 | 0.401 | 0.556 | 0.515 | 0.261 | 0.218 |
| PF | 14 | 0 | 0 | 0.675 | 0.498 | 0.459 | 0.391 | 0.472 | 0.557 | 0.786 | 0.741 | 0.109 | 0.257 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.812 | 0.397 | 0.481 | 0.407 | 0.374 | 0.436 | 0.833 | 0.718 | 0.194 | 0.267 |
| think tank | 13 | 0 | 0 | 0.743 | 0.588 | 0.561 | 0.356 | 0.393 | 0.425 | 0.769 | 0.571 | 0.146 | 0.196 |
| government | 2 | 0 | 0 | 0.665 | 0.685 | 0.675 | 0.361 | 0.340 | 0.601 | 0.500 | 0.387 | 0.228 | 0.142 |
| journal | 2 | 0 | 0 | 0.386 | 0.547 | 0.203 | 0.389 | 0.625 | 0.622 | 1.000 | 0.848 | 0.073 | 0.174 |
| unknown | 7 | 0 | 0 | 0.750 | 0.495 | 0.529 | 0.492 | 0.420 | 0.471 | 0.571 | 0.674 | 0.229 | 0.294 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.791 | 0.546 | 0.582 | 0.517 | 0.404 | 0.362 | 1.000 | 0.651 | 0.214 | 0.160 |
| LD | 6 | 0 | 0 | 0.921 | 0.515 | 0.594 | 0.431 | 0.322 | 0.432 | 0.500 | 0.563 | 0.284 | 0.193 |
| PF | 9 | 0 | 0 | 0.566 | 0.533 | 0.424 | 0.276 | 0.451 | 0.512 | 0.778 | 0.729 | 0.084 | 0.251 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.930 | 0.327 | 0.452 | 0.452 | 0.238 | 0.283 | 0.750 | 0.636 | 0.174 | 0.139 |
| think tank | 9 | 0 | 0 | 0.663 | 0.594 | 0.541 | 0.312 | 0.417 | 0.423 | 0.778 | 0.616 | 0.141 | 0.211 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.623 | 0.571 | 0.917 | 1.000 | 0.571 | 0.356 | 0.124 |
| journal | 1 | 0 | 0 | 0.139 | 1.000 | 0.244 | 0.195 | 1.000 | 1.000 | 1.000 | 1.000 | 0.080 | 0.240 |
| unknown | 5 | 0 | 0 | 0.753 | 0.393 | 0.475 | 0.445 | 0.348 | 0.386 | 0.600 | 0.672 | 0.244 | 0.256 |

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

30 cards (31 cases), 72 calls, 12 repairs, tokens 470828 in and 41589 out, cost 2.036319 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.419 | 0.096 | 0.178 | tangential | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.530 | 0.693 | 0.355 | 0.381 | 0.391 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.758 | 1.000 | 0.863 | 0.313 | 0.201 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.623 | 0.571 | 0.917 | direct | - | - |
| ld-011 | LD | government | held-out | 0.339 | 0.370 | 0.354 | 0.100 | 0.109 | 0.286 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.572 | 0.607 | 0.688 | partial | - | - |
| ld-015 | LD | news | held-out | 0.372 | 0.528 | 0.437 | 0.347 | 0.634 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 0.722 | 0.057 | 0.106 | 0.295 | 0.038 | 0.057 | direct | - | - |
| ld-017 | LD | think tank | dev | 0.815 | 0.322 | 0.461 | 0.323 | 0.241 | 0.361 | direct | - | - |
| pf-001 | PF | news | held-out | 0.778 | 0.548 | 0.643 | 0.289 | 0.657 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.124 | 0.221 | 0.714 | 0.651 | 0.941 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.556 | 0.455 | 0.579 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.765 | 0.188 | 0.301 | 0.279 | 0.216 | 0.400 | direct | - | - |
| pf-010 | PF | think tank | dev | 0.467 | 0.090 | 0.151 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.371 | 0.642 | 0.214 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.942 | 0.902 | 0.922 | 0.661 | 0.415 | 0.324 | direct | - | - |
| pf-021 | PF | journal | held-out | 0.632 | 0.093 | 0.163 | 0.582 | 0.251 | 0.244 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.187 | 0.316 | 0.592 | 0.134 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.356 | 1.000 | 0.525 | 0.257 | 0.772 | 0.900 | partial | - | - |
| pf-027 | PF | journal | dev | 0.139 | 1.000 | 0.244 | 0.195 | 1.000 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.510 | 0.735 | 0.602 | 0.237 | 0.841 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.504 | 0.670 | 0.739 | 0.572 | 0.643 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.268 | 0.423 | 0.130 | 0.096 | 0.033 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.260 | 0.420 | 0.321 | 0.298 | 0.521 | 0.500 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 0.487 | 1.000 | 0.655 | 0.481 | 0.623 | 0.727 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.609 | 0.590 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.565 | 0.397 | 0.400 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.221 | 0.362 | 0.766 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.694 | 1.000 | 0.820 | 0.347 | 0.182 | 0.071 | direct | - | - |
