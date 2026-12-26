# Card span evaluation

card.select 1.1.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). Split `all`, mode `replay`, 2026-12-26, commit `0ea43951b217`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

Explanations shortened: 4 answers whose only fault was a too-long explanation, kept with no repair (rule revision 1).

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 130522 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.742 | 0.635 | 0.602 | 0.456 | 0.497 | 0.558 | 0.767 | 0.748 | 0.250 | 0.359 |
| dev | 20 | 0 | 0 | 0.730 | 0.547 | 0.532 | 0.421 | 0.441 | 0.508 | 0.700 | 0.785 | 0.259 | 0.308 |
| held-out | 10 | 0 | 0 | 0.766 | 0.811 | 0.743 | 0.526 | 0.610 | 0.676 | 0.900 | 0.685 | 0.230 | 0.480 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.731 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.573 | 0.646 | 0.607 | 0.400 | 0.460 | 0.530 | 0.767 | 0.671 | 0.196 | 0.305 |
| dev | 20 | 0 | 0 | 0.552 | 0.572 | 0.562 | 0.361 | 0.397 | 0.501 | 0.700 | 0.674 | 0.197 | 0.271 |
| held-out | 10 | 0 | 0 | 0.602 | 0.779 | 0.679 | 0.476 | 0.601 | 0.600 | 0.900 | 0.667 | 0.193 | 0.390 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.909 | 0.570 | 0.667 | 0.547 | 0.462 | 0.432 | 0.857 | 0.770 | 0.369 | 0.268 |
| LD | 9 | 0 | 0 | 0.889 | 0.705 | 0.718 | 0.563 | 0.582 | 0.561 | 0.556 | 0.791 | 0.299 | 0.314 |
| PF | 14 | 0 | 0 | 0.563 | 0.621 | 0.496 | 0.342 | 0.460 | 0.623 | 0.857 | 0.699 | 0.161 | 0.431 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 7 | 0 | 0 | 0.824 | 0.589 | 0.633 | 0.479 | 0.505 | 0.569 | 0.857 | 0.809 | 0.236 | 0.395 |
| think tank | 13 | 0 | 0 | 0.739 | 0.694 | 0.620 | 0.416 | 0.511 | 0.543 | 0.846 | 0.714 | 0.257 | 0.355 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | 0.000 | 0.655 | 0.292 | 0.296 |
| journal | 2 | 0 | 0 | 0.070 | 0.500 | 0.123 | 0.207 | 0.327 | 0.500 | 1.000 | 0.655 | 0.055 | 0.305 |
| unknown | 7 | 0 | 0 | 0.820 | 0.556 | 0.620 | 0.550 | 0.489 | 0.552 | 0.571 | 0.777 | 0.300 | 0.362 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.873 | 0.429 | 0.550 | 0.535 | 0.493 | 0.433 | 1.000 | 0.894 | 0.356 | 0.232 |
| LD | 6 | 0 | 0 | 0.969 | 0.680 | 0.713 | 0.558 | 0.497 | 0.588 | 0.333 | 0.754 | 0.324 | 0.313 |
| PF | 9 | 0 | 0 | 0.491 | 0.523 | 0.402 | 0.266 | 0.374 | 0.495 | 0.778 | 0.725 | 0.149 | 0.351 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 1.000 | 0.564 | 0.667 | 0.469 | 0.398 | 0.482 | 0.750 | 0.793 | 0.276 | 0.286 |
| think tank | 9 | 0 | 0 | 0.652 | 0.634 | 0.512 | 0.410 | 0.484 | 0.562 | 0.778 | 0.759 | 0.272 | 0.360 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | 0.000 | 0.655 | 0.292 | 0.296 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.748 | 0.393 | 0.475 | 0.437 | 0.442 | 0.463 | 0.600 | 0.861 | 0.270 | 0.290 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.923 | 0.958 | 0.576 | 0.382 | 0.430 | 0.500 | 0.459 | 0.402 | 0.358 |
| LD | 3 | 0 | 0 | 0.730 | 0.757 | 0.730 | 0.573 | 0.753 | 0.400 | 1.000 | 0.865 | 0.144 | 0.322 |
| PF | 5 | 0 | 0 | 0.694 | 0.798 | 0.665 | 0.479 | 0.615 | 0.830 | 1.000 | 0.667 | 0.179 | 0.560 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.590 | 0.621 | 0.588 | 0.492 | 0.647 | 0.700 | 1.000 | 0.830 | 0.175 | 0.559 |
| think tank | 4 | 0 | 0 | 0.937 | 0.829 | 0.865 | 0.428 | 0.572 | 0.487 | 1.000 | 0.623 | 0.211 | 0.342 |
| journal | 1 | 0 | 0 | 0.141 | 1.000 | 0.246 | 0.413 | 0.655 | 1.000 | 1.000 | 0.655 | 0.109 | 0.611 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.830 | 0.608 | 0.774 | 0.500 | 0.608 | 0.375 | 0.542 |

## Cards

30 cards (31 cases), 64 calls, 4 repairs, tokens 414268 in and 44372 out, cost 1.908384 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.980 | 0.154 | 0.200 | tangential | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.411 | 0.729 | 0.870 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.817 | 1.000 | 0.899 | 0.477 | 0.862 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.561 | 0.869 | 0.875 | partial | - | - |
| ld-015 | LD | news | held-out | 0.372 | 0.528 | 0.437 | 0.281 | 0.737 | 0.400 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.099 | 0.181 | 0.409 | 0.085 | 0.057 | direct | - | - |
| ld-017 | LD | think tank | dev | 0.825 | 1.000 | 0.904 | 0.322 | 0.490 | 0.694 | direct | - | - |
| ld-019 | LD | news | held-out | 1.000 | 0.744 | 0.853 | 0.960 | 0.660 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.397 | 0.591 | 0.475 | 0.236 | 0.544 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 0.990 | 0.566 | 0.720 | 0.503 | 0.667 | 0.706 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.663 | 0.623 | 0.842 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.743 | 0.188 | 0.300 | 0.340 | 0.391 | 0.600 | direct | - | - |
| pf-010 | PF | think tank | dev | 0.467 | 0.090 | 0.151 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.364 | 0.466 | 0.714 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.942 | 0.902 | 0.922 | 0.555 | 0.555 | 0.622 | direct | - | - |
| pf-021 | PF | journal | held-out | 0.141 | 1.000 | 0.246 | 0.413 | 0.655 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.831 | 0.908 | 0.550 | 0.241 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.228 | 0.718 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.122 | 1.000 | 0.218 | 0.251 | 0.925 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.687 | 0.654 | 0.821 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.846 | 0.917 | 0.178 | 0.202 | 0.133 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.365 | 0.420 | 0.390 | 0.340 | 0.582 | 0.375 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.974 | 0.561 | 0.727 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.557 | 0.622 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.505 | 0.535 | 0.520 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.221 | 0.362 | 0.729 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 0.418 | 0.589 | 0.545 | 0.399 | 0.429 | direct | - | - |
