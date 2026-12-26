# Card span evaluation

card.select 1.1.1, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). Split `all`, mode `replay`, 2026-12-26, commit `3a322655c31c`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 92549 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.751 | 0.568 | 0.572 | 0.442 | 0.507 | 0.569 | 0.867 | 0.783 | 0.238 | 0.373 |
| dev | 20 | 0 | 0 | 0.790 | 0.503 | 0.557 | 0.419 | 0.471 | 0.544 | 0.850 | 0.809 | 0.244 | 0.378 |
| held-out | 10 | 0 | 0 | 0.673 | 0.699 | 0.600 | 0.489 | 0.580 | 0.630 | 0.900 | 0.737 | 0.221 | 0.361 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.572 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.618 | 0.496 | 0.550 | 0.428 | 0.454 | 0.553 | 0.867 | 0.757 | 0.231 | 0.354 |
| dev | 20 | 0 | 0 | 0.671 | 0.420 | 0.517 | 0.394 | 0.392 | 0.509 | 0.850 | 0.792 | 0.228 | 0.342 |
| held-out | 10 | 0 | 0 | 0.564 | 0.633 | 0.596 | 0.491 | 0.593 | 0.658 | 0.900 | 0.711 | 0.237 | 0.384 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.834 | 0.729 | 0.723 | 0.527 | 0.665 | 0.715 | 0.857 | 0.834 | 0.321 | 0.358 |
| LD | 9 | 0 | 0 | 0.894 | 0.620 | 0.653 | 0.553 | 0.559 | 0.508 | 0.778 | 0.801 | 0.339 | 0.358 |
| PF | 14 | 0 | 0 | 0.618 | 0.455 | 0.444 | 0.328 | 0.395 | 0.523 | 0.929 | 0.726 | 0.138 | 0.390 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 7 | 0 | 0 | 0.748 | 0.495 | 0.551 | 0.453 | 0.467 | 0.441 | 1.000 | 0.760 | 0.165 | 0.293 |
| think tank | 13 | 0 | 0 | 0.823 | 0.574 | 0.599 | 0.444 | 0.488 | 0.559 | 0.923 | 0.767 | 0.262 | 0.390 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.509 | 0.707 | 0.833 | 1.000 | 0.707 | 0.371 | 0.373 |
| journal | 2 | 0 | 0 | 0.070 | 0.500 | 0.123 | 0.180 | 0.361 | 0.500 | 1.000 | 0.721 | 0.048 | 0.225 |
| unknown | 7 | 0 | 0 | 0.782 | 0.588 | 0.609 | 0.492 | 0.596 | 0.660 | 0.571 | 0.858 | 0.282 | 0.445 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.873 | 0.621 | 0.684 | 0.569 | 0.698 | 0.701 | 1.000 | 0.934 | 0.315 | 0.336 |
| LD | 6 | 0 | 0 | 0.976 | 0.551 | 0.615 | 0.543 | 0.462 | 0.526 | 0.667 | 0.769 | 0.371 | 0.364 |
| PF | 9 | 0 | 0 | 0.621 | 0.405 | 0.449 | 0.252 | 0.351 | 0.459 | 0.889 | 0.734 | 0.105 | 0.415 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.966 | 0.549 | 0.642 | 0.483 | 0.468 | 0.602 | 1.000 | 0.707 | 0.227 | 0.380 |
| think tank | 9 | 0 | 0 | 0.773 | 0.520 | 0.548 | 0.402 | 0.457 | 0.543 | 0.889 | 0.817 | 0.234 | 0.396 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.509 | 0.707 | 0.833 | 1.000 | 0.707 | 0.371 | 0.373 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.800 | 0.437 | 0.531 | 0.462 | 0.545 | 0.560 | 0.600 | 0.924 | 0.298 | 0.423 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 0.736 | 1.000 | 0.821 | 0.421 | 0.584 | 0.750 | 0.500 | 0.584 | 0.337 | 0.411 |
| LD | 3 | 0 | 0 | 0.730 | 0.757 | 0.730 | 0.573 | 0.753 | 0.400 | 1.000 | 0.865 | 0.144 | 0.322 |
| PF | 5 | 0 | 0 | 0.613 | 0.543 | 0.434 | 0.466 | 0.475 | 0.627 | 1.000 | 0.717 | 0.190 | 0.349 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.457 | 0.424 | 0.430 | 0.414 | 0.466 | 0.200 | 1.000 | 0.867 | 0.072 | 0.161 |
| think tank | 4 | 0 | 0 | 0.936 | 0.696 | 0.715 | 0.538 | 0.558 | 0.605 | 1.000 | 0.681 | 0.348 | 0.372 |
| journal | 1 | 0 | 0 | 0.141 | 1.000 | 0.246 | 0.359 | 0.721 | 1.000 | 1.000 | 0.721 | 0.097 | 0.450 |
| unknown | 2 | 0 | 0 | 0.736 | 0.964 | 0.802 | 0.567 | 0.725 | 0.911 | 0.500 | 0.725 | 0.241 | 0.500 |

## Cards

30 cards (31 cases), 69 calls, 9 repairs, tokens 472794 in and 44446 out, cost 2.085072 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.980 | 0.154 | 0.200 | partial | - | - |
| ld-006 | LD | news | dev | 0.863 | 0.794 | 0.827 | 0.384 | 0.729 | 0.870 | direct | - | - |
| ld-007 | LD | think tank | held-out | 0.817 | 1.000 | 0.899 | 0.477 | 0.862 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.509 | 0.707 | 0.833 | direct | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.583 | 0.950 | 1.000 | partial | - | - |
| ld-015 | LD | news | held-out | 0.372 | 0.528 | 0.437 | 0.281 | 0.737 | 0.400 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.222 | 0.363 | 0.433 | 0.085 | 0.057 | direct | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.370 | 0.144 | 0.194 | direct | - | - |
| ld-019 | LD | news | held-out | 1.000 | 0.744 | 0.853 | 0.960 | 0.660 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.090 | 0.165 | 0.827 | 0.489 | 0.882 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.486 | 0.714 | 0.868 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.410 | 0.581 | 0.502 | 0.605 | 0.800 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.235 | 0.380 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.350 | 0.695 | 1.000 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.926 | 0.695 | 0.794 | 0.485 | 0.397 | 0.432 | direct | - | - |
| pf-021 | PF | journal | held-out | 0.141 | 1.000 | 0.246 | 0.359 | 0.721 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.269 | 0.424 | 0.458 | 0.145 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.782 | 0.735 | 0.758 | 0.471 | 1.000 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.657 | 0.769 | 0.821 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 1.000 | 1.000 | 0.364 | 0.485 | 0.500 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.365 | 0.420 | 0.390 | 0.321 | 0.520 | 0.625 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 0.473 | 1.000 | 0.642 | 0.477 | 0.682 | 1.000 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.599 | 0.698 | 0.600 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.910 | 0.953 | 0.657 | 0.914 | 0.880 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.221 | 0.362 | 0.627 | 0.470 | 0.400 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.644 | 0.886 | 1.000 | direct | - | - |
