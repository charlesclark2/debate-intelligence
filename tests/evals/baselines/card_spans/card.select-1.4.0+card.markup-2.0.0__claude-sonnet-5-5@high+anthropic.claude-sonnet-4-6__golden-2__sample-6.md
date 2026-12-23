# Card span evaluation

card.select 1.4.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-23, commit `54bf4ad6132d`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 80819 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 1 | 0 | 0.820 | 0.691 | 0.665 | 0.482 | 0.567 | 0.637 | 0.500 | 0.753 | 0.276 | 0.472 |
| dev | 20 | 1 | 0 | 0.844 | 0.702 | 0.679 | 0.467 | 0.582 | 0.659 | 0.400 | 0.755 | 0.300 | 0.469 |
| held-out | 10 | 0 | 0 | 0.772 | 0.668 | 0.636 | 0.512 | 0.538 | 0.585 | 0.700 | 0.750 | 0.219 | 0.479 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.604 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 1 | 0 | 0.717 | 0.480 | 0.575 | 0.475 | 0.467 | 0.565 | 0.500 | 0.762 | 0.257 | 0.376 |
| dev | 20 | 1 | 0 | 0.841 | 0.491 | 0.620 | 0.469 | 0.444 | 0.617 | 0.400 | 0.771 | 0.276 | 0.396 |
| held-out | 10 | 0 | 0 | 0.558 | 0.459 | 0.503 | 0.486 | 0.518 | 0.439 | 0.700 | 0.744 | 0.214 | 0.326 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.940 | 0.785 | 0.790 | 0.575 | 0.592 | 0.598 | 0.571 | 0.769 | 0.382 | 0.429 |
| LD | 9 | 0 | 0 | 0.908 | 0.707 | 0.706 | 0.543 | 0.610 | 0.581 | 0.444 | 0.810 | 0.315 | 0.385 |
| PF | 14 | 1 | 0 | 0.704 | 0.633 | 0.575 | 0.396 | 0.527 | 0.688 | 0.500 | 0.701 | 0.198 | 0.543 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 7 | 1 | 0 | 0.735 | 0.667 | 0.662 | 0.428 | 0.599 | 0.735 | 0.714 | 0.698 | 0.307 | 0.574 |
| think tank | 13 | 0 | 0 | 0.803 | 0.589 | 0.559 | 0.397 | 0.432 | 0.487 | 0.385 | 0.736 | 0.207 | 0.319 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.542 | 0.901 | 1.000 | 0.000 | 0.901 | 0.275 | 0.438 |
| journal | 2 | 0 | 0 | 0.512 | 1.000 | 0.645 | 0.512 | 0.749 | 1.000 | 1.000 | 0.749 | 0.244 | 0.687 |
| unknown | 7 | 0 | 0 | 1.000 | 0.771 | 0.822 | 0.678 | 0.687 | 0.669 | 0.429 | 0.817 | 0.382 | 0.606 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.916 | 0.858 | 0.838 | 0.610 | 0.696 | 0.671 | 0.800 | 0.765 | 0.422 | 0.431 |
| LD | 6 | 0 | 0 | 0.999 | 0.584 | 0.666 | 0.541 | 0.525 | 0.601 | 0.167 | 0.825 | 0.328 | 0.378 |
| PF | 9 | 1 | 0 | 0.701 | 0.695 | 0.599 | 0.338 | 0.556 | 0.695 | 0.333 | 0.696 | 0.204 | 0.562 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 1 | 0 | 0.748 | 0.554 | 0.624 | 0.411 | 0.480 | 0.736 | 0.500 | 0.600 | 0.323 | 0.481 |
| think tank | 9 | 0 | 0 | 0.847 | 0.707 | 0.651 | 0.415 | 0.504 | 0.579 | 0.333 | 0.733 | 0.250 | 0.389 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.542 | 0.901 | 1.000 | 0.000 | 0.901 | 0.275 | 0.438 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.344 | 0.843 | 1.000 | 1.000 | 0.843 | 0.291 | 0.682 |
| unknown | 5 | 0 | 0 | 1.000 | 0.694 | 0.759 | 0.615 | 0.686 | 0.620 | 0.400 | 0.868 | 0.385 | 0.571 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.486 | 0.329 | 0.414 | 0.000 | 0.781 | 0.281 | 0.423 |
| LD | 3 | 0 | 0 | 0.727 | 0.954 | 0.787 | 0.548 | 0.781 | 0.467 | 1.000 | 0.781 | 0.237 | 0.429 |
| PF | 5 | 0 | 0 | 0.708 | 0.522 | 0.532 | 0.501 | 0.476 | 0.677 | 0.800 | 0.712 | 0.190 | 0.512 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.719 | 0.818 | 0.713 | 0.450 | 0.758 | 0.733 | 1.000 | 0.828 | 0.282 | 0.714 |
| think tank | 4 | 0 | 0 | 0.704 | 0.324 | 0.352 | 0.355 | 0.269 | 0.210 | 0.500 | 0.745 | 0.079 | 0.109 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.681 | 0.655 | 1.000 | 1.000 | 0.655 | 0.197 | 0.691 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.835 | 0.690 | 0.792 | 0.500 | 0.690 | 0.375 | 0.694 |

## Cards

30 cards (31 cases), 65 calls, 5 repairs, tokens 479607 in and 50019 out, cost 1.76824 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.744 | 0.154 | 0.200 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.495 | 0.662 | 0.518 | 0.628 | 0.870 | direct | - | - |
| ld-007 | LD | think tank | held-out | 0.817 | 1.000 | 0.899 | 0.556 | 0.615 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.542 | 0.901 | 1.000 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.583 | 0.950 | 1.000 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.225 | 0.833 | 0.467 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.491 | 0.370 | 0.340 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.370 | 0.144 | 0.194 | partial | - | - |
| ld-019 | LD | news | held-out | 1.000 | 0.863 | 0.927 | 0.862 | 0.896 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.793 | 0.591 | 0.677 | 0.263 | 0.544 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.090 | 0.165 | 0.783 | 0.366 | 0.529 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.487 | 0.585 | 0.763 | partial | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.223 | 0.365 | 0.369 | 0.433 | 0.600 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.337 | 0.504 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.346 | 1.000 | 1.000 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.746 | 1.000 | 0.854 | 0.681 | 0.655 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.758 | 0.759 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | direct | MODEL_OUTPUT_INVALID | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.189 | 0.497 | 0.700 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.344 | 0.843 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.552 | 0.884 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.779 | 0.818 | 0.857 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.206 | 0.342 | 0.080 | 0.097 | 0.100 | partial | - | - |
| policy-003 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.433 | 0.549 | 0.500 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.892 | 0.561 | 0.727 | tangential | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.601 | 0.893 | 0.800 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.636 | 0.920 | 1.000 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.763 | 0.395 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.591 | 1.000 | 0.743 | 0.618 | 0.725 | 0.857 | partial | - | - |
