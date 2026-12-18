# Card span evaluation

card.select 1.1.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (route `complex_reasoning`, max_tokens 16384, temperature the route's default). Split `all`, mode `replay`, 2026-12-11, commit `731a12b357d2`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 71134 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.730 | 0.532 | 0.521 | 0.401 | 0.413 | 0.469 | 0.733 | 0.640 | 0.175 | 0.240 |
| dev | 20 | 0 | 0 | 0.729 | 0.531 | 0.515 | 0.383 | 0.407 | 0.452 | 0.750 | 0.662 | 0.179 | 0.221 |
| held-out | 10 | 0 | 0 | 0.731 | 0.534 | 0.535 | 0.435 | 0.424 | 0.504 | 0.700 | 0.600 | 0.166 | 0.280 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.674 | 0.341 | 0.453 | 0.383 | 0.336 | 0.405 | 0.733 | 0.612 | 0.153 | 0.203 |
| dev | 20 | 0 | 0 | 0.646 | 0.387 | 0.484 | 0.354 | 0.316 | 0.415 | 0.750 | 0.648 | 0.148 | 0.189 |
| held-out | 10 | 0 | 0 | 0.719 | 0.290 | 0.413 | 0.436 | 0.369 | 0.387 | 0.700 | 0.564 | 0.162 | 0.233 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.777 | 0.571 | 0.570 | 0.457 | 0.396 | 0.367 | 0.857 | 0.600 | 0.204 | 0.198 |
| LD | 9 | 0 | 0 | 0.778 | 0.554 | 0.580 | 0.374 | 0.328 | 0.405 | 0.556 | 0.528 | 0.259 | 0.233 |
| PF | 14 | 0 | 0 | 0.675 | 0.498 | 0.459 | 0.389 | 0.475 | 0.563 | 0.786 | 0.746 | 0.108 | 0.267 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.812 | 0.397 | 0.481 | 0.404 | 0.377 | 0.436 | 0.833 | 0.724 | 0.192 | 0.277 |
| think tank | 13 | 0 | 0 | 0.743 | 0.588 | 0.561 | 0.357 | 0.397 | 0.433 | 0.769 | 0.578 | 0.147 | 0.205 |
| government | 2 | 0 | 0 | 0.665 | 0.685 | 0.675 | 0.364 | 0.346 | 0.601 | 0.500 | 0.396 | 0.215 | 0.161 |
| journal | 2 | 0 | 0 | 0.386 | 0.547 | 0.203 | 0.383 | 0.627 | 0.622 | 1.000 | 0.851 | 0.069 | 0.174 |
| unknown | 7 | 0 | 0 | 0.750 | 0.495 | 0.529 | 0.494 | 0.429 | 0.471 | 0.571 | 0.689 | 0.229 | 0.315 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.791 | 0.546 | 0.582 | 0.518 | 0.410 | 0.362 | 1.000 | 0.660 | 0.213 | 0.175 |
| LD | 6 | 0 | 0 | 0.921 | 0.515 | 0.594 | 0.433 | 0.332 | 0.436 | 0.500 | 0.577 | 0.280 | 0.207 |
| PF | 9 | 0 | 0 | 0.566 | 0.533 | 0.424 | 0.276 | 0.455 | 0.521 | 0.778 | 0.737 | 0.082 | 0.260 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.930 | 0.327 | 0.452 | 0.448 | 0.240 | 0.283 | 0.750 | 0.640 | 0.171 | 0.144 |
| think tank | 9 | 0 | 0 | 0.663 | 0.594 | 0.541 | 0.314 | 0.422 | 0.434 | 0.778 | 0.626 | 0.142 | 0.222 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.625 | 0.578 | 0.917 | 1.000 | 0.578 | 0.320 | 0.142 |
| journal | 1 | 0 | 0 | 0.139 | 1.000 | 0.244 | 0.195 | 1.000 | 1.000 | 1.000 | 1.000 | 0.077 | 0.240 |
| unknown | 5 | 0 | 0 | 0.753 | 0.393 | 0.475 | 0.446 | 0.360 | 0.386 | 0.600 | 0.692 | 0.242 | 0.277 |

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

30 cards (31 cases), 72 calls, 12 repairs, tokens 470828 in and 41589 out, cost 2.036319 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.430 | 0.101 | 0.178 | tangential | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.530 | 0.693 | 0.346 | 0.383 | 0.391 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.758 | 1.000 | 0.863 | 0.314 | 0.204 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.625 | 0.578 | 0.917 | direct | - | - |
| ld-011 | LD | government | held-out | 0.339 | 0.370 | 0.354 | 0.103 | 0.115 | 0.286 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.583 | 0.643 | 0.688 | partial | - | - |
| ld-015 | LD | news | held-out | 0.372 | 0.528 | 0.437 | 0.346 | 0.645 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 0.722 | 0.057 | 0.106 | 0.291 | 0.038 | 0.057 | direct | - | - |
| ld-017 | LD | think tank | dev | 0.815 | 0.322 | 0.461 | 0.325 | 0.247 | 0.389 | direct | - | - |
| pf-001 | PF | news | held-out | 0.778 | 0.548 | 0.643 | 0.288 | 0.657 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.124 | 0.221 | 0.714 | 0.651 | 0.941 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.550 | 0.455 | 0.579 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.765 | 0.188 | 0.301 | 0.283 | 0.227 | 0.400 | direct | - | - |
| pf-010 | PF | think tank | dev | 0.467 | 0.090 | 0.151 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.371 | 0.650 | 0.286 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.942 | 0.902 | 0.922 | 0.658 | 0.416 | 0.324 | direct | - | - |
| pf-021 | PF | journal | held-out | 0.632 | 0.093 | 0.163 | 0.570 | 0.253 | 0.244 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.187 | 0.316 | 0.588 | 0.135 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.356 | 1.000 | 0.525 | 0.260 | 0.783 | 0.900 | partial | - | - |
| pf-027 | PF | journal | dev | 0.139 | 1.000 | 0.244 | 0.195 | 1.000 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.510 | 0.735 | 0.602 | 0.233 | 0.841 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.504 | 0.670 | 0.741 | 0.578 | 0.643 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.268 | 0.423 | 0.131 | 0.098 | 0.033 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.260 | 0.420 | 0.321 | 0.294 | 0.527 | 0.500 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 0.487 | 1.000 | 0.655 | 0.483 | 0.627 | 0.727 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.603 | 0.599 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.569 | 0.402 | 0.400 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.221 | 0.362 | 0.763 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.694 | 1.000 | 0.820 | 0.360 | 0.193 | 0.071 | direct | - | - |
