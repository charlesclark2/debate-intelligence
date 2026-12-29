# Card span evaluation

card.select 1.1.0, card.markup 2.0.0, card.mark_again 1.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). Split `all`, mode `replay`, 2026-12-28, commit `aa2edb657ae2`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

Explanations shortened: 6 answers whose only fault was a too-long explanation, kept with no repair (rule revision 1).

Every word underlined: asked about again 3 (kept 3), whole sentences left off 0, delivered with every word underlined 0.

unsupported_text_rate: 0 (0 of 40 cards with evidence; 0 of 156828 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 40 | 0 | 0 | 0.801 | 0.704 | 0.680 | 0.493 | 0.557 | 0.617 | 0.875 | 0.741 | 0.294 | 0.443 |
| dev | 27 | 0 | 0 | 0.814 | 0.650 | 0.657 | 0.475 | 0.510 | 0.577 | 0.889 | 0.745 | 0.299 | 0.410 |
| held-out | 13 | 0 | 0 | 0.774 | 0.814 | 0.728 | 0.530 | 0.655 | 0.713 | 0.846 | 0.733 | 0.282 | 0.523 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.717 (macro, 12 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 40 | 0 | 0 | 0.644 | 0.708 | 0.675 | 0.425 | 0.525 | 0.612 | 0.875 | 0.683 | 0.237 | 0.411 |
| dev | 27 | 0 | 0 | 0.657 | 0.690 | 0.673 | 0.390 | 0.477 | 0.592 | 0.889 | 0.668 | 0.228 | 0.387 |
| held-out | 13 | 0 | 0 | 0.622 | 0.743 | 0.677 | 0.492 | 0.620 | 0.649 | 0.846 | 0.708 | 0.254 | 0.458 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 12 | 0 | 0 | 0.885 | 0.691 | 0.731 | 0.566 | 0.545 | 0.549 | 0.917 | 0.736 | 0.348 | 0.403 |
| LD | 14 | 0 | 0 | 0.898 | 0.724 | 0.760 | 0.524 | 0.584 | 0.656 | 0.786 | 0.764 | 0.340 | 0.442 |
| PF | 14 | 0 | 0 | 0.633 | 0.694 | 0.555 | 0.400 | 0.539 | 0.645 | 0.929 | 0.721 | 0.200 | 0.482 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 11 | 0 | 0 | 0.833 | 0.689 | 0.681 | 0.445 | 0.589 | 0.648 | 0.818 | 0.793 | 0.290 | 0.464 |
| think tank | 18 | 0 | 0 | 0.778 | 0.773 | 0.717 | 0.449 | 0.572 | 0.619 | 0.944 | 0.707 | 0.269 | 0.456 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | 0.000 | 0.655 | 0.292 | 0.296 |
| journal | 2 | 0 | 0 | 0.070 | 0.500 | 0.123 | 0.207 | 0.327 | 0.500 | 1.000 | 0.655 | 0.055 | 0.305 |
| unknown | 8 | 0 | 0 | 0.968 | 0.582 | 0.693 | 0.708 | 0.524 | 0.582 | 0.875 | 0.766 | 0.410 | 0.446 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.902 | 0.592 | 0.683 | 0.575 | 0.520 | 0.502 | 1.000 | 0.766 | 0.335 | 0.345 |
| LD | 10 | 0 | 0 | 0.938 | 0.750 | 0.791 | 0.503 | 0.534 | 0.674 | 0.800 | 0.721 | 0.338 | 0.443 |
| PF | 9 | 0 | 0 | 0.599 | 0.591 | 0.484 | 0.356 | 0.473 | 0.530 | 0.889 | 0.754 | 0.214 | 0.433 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 1.000 | 0.657 | 0.754 | 0.420 | 0.457 | 0.541 | 0.833 | 0.724 | 0.251 | 0.334 |
| think tank | 14 | 0 | 0 | 0.733 | 0.757 | 0.675 | 0.455 | 0.572 | 0.647 | 0.929 | 0.732 | 0.282 | 0.481 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | 0.000 | 0.655 | 0.292 | 0.296 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.948 | 0.404 | 0.551 | 0.656 | 0.472 | 0.480 | 1.000 | 0.826 | 0.454 | 0.392 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 4 | 0 | 0 | 0.849 | 0.888 | 0.828 | 0.546 | 0.596 | 0.642 | 0.750 | 0.676 | 0.376 | 0.520 |
| LD | 4 | 0 | 0 | 0.797 | 0.660 | 0.682 | 0.577 | 0.711 | 0.564 | 0.750 | 0.872 | 0.352 | 0.436 |
| PF | 5 | 0 | 0 | 0.694 | 0.879 | 0.684 | 0.479 | 0.657 | 0.830 | 1.000 | 0.667 | 0.179 | 0.560 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 5 | 0 | 0 | 0.633 | 0.728 | 0.593 | 0.475 | 0.747 | 0.782 | 0.800 | 0.876 | 0.338 | 0.626 |
| think tank | 4 | 0 | 0 | 0.937 | 0.829 | 0.865 | 0.428 | 0.572 | 0.487 | 1.000 | 0.623 | 0.211 | 0.342 |
| journal | 1 | 0 | 0 | 0.141 | 1.000 | 0.246 | 0.413 | 0.655 | 1.000 | 1.000 | 0.655 | 0.109 | 0.611 |
| unknown | 3 | 0 | 0 | 1.000 | 0.878 | 0.930 | 0.794 | 0.612 | 0.752 | 0.667 | 0.667 | 0.336 | 0.537 |

## Cards

40 cards (41 cases), 89 calls, 6 repairs, tokens 512395 in and 59011 out, cost 2.42235 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 0.586 | 1.000 | 0.739 | 0.744 | 0.802 | 0.857 | direct | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.411 | 0.729 | 0.870 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.817 | 1.000 | 0.899 | 0.477 | 0.862 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.487 | 0.655 | 1.000 | 0.433 | 0.625 | direct | - | - |
| ld-015 | LD | news | held-out | 0.372 | 0.528 | 0.437 | 0.281 | 0.737 | 0.400 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.127 | 0.225 | 0.409 | 0.124 | 0.088 | direct | - | - |
| ld-017 | LD | think tank | dev | 0.998 | 1.000 | 0.999 | 0.322 | 0.490 | 0.694 | direct | - | - |
| ld-019 | LD | news | held-out | 1.000 | 0.744 | 0.853 | 0.960 | 0.660 | n/a | direct | - | - |
| ld-020 | LD | think tank | dev | 1.000 | 0.770 | 0.870 | 0.416 | 0.493 | 1.000 | direct | - | - |
| ld-021 | LD | think tank | dev | 1.000 | 0.791 | 0.883 | 0.489 | 0.561 | 0.650 | direct | - | - |
| ld-022 | LD | news | held-out | 1.000 | 0.367 | 0.537 | 0.591 | 0.583 | 0.727 | partial | - | - |
| ld-023 | LD | news | dev | 1.000 | 0.782 | 0.878 | 0.200 | 0.490 | 0.625 | direct | - | - |
| ld-024 | LD | think tank | dev | 0.808 | 0.749 | 0.778 | 0.369 | 0.563 | 0.500 | direct | - | - |
| pf-001 | PF | news | held-out | 0.397 | 1.000 | 0.568 | 0.236 | 0.756 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 0.990 | 0.566 | 0.720 | 0.503 | 0.667 | 0.706 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.663 | 0.623 | 0.842 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.743 | 0.188 | 0.300 | 0.340 | 0.391 | 0.600 | direct | - | - |
| pf-010 | PF | think tank | dev | 0.467 | 0.129 | 0.202 | 0.193 | 0.325 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.364 | 0.466 | 0.714 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.942 | 0.902 | 0.922 | 0.555 | 0.555 | 0.622 | direct | - | - |
| pf-021 | PF | journal | held-out | 0.141 | 1.000 | 0.246 | 0.413 | 0.655 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.571 | 0.727 | 0.655 | 0.584 | 0.333 | direct | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.831 | 0.908 | 0.550 | 0.241 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.196 | 1.000 | 0.327 | 0.185 | 0.705 | 0.750 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.122 | 1.000 | 0.218 | 0.251 | 0.925 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.687 | 0.654 | 0.821 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.846 | 0.917 | 0.178 | 0.202 | 0.133 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.365 | 0.420 | 0.390 | 0.340 | 0.582 | 0.375 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.974 | 0.561 | 0.727 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.557 | 0.622 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.505 | 0.535 | 0.520 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.221 | 0.362 | 0.729 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 0.418 | 0.589 | 0.848 | 0.242 | 0.429 | direct | - | - |
| policy-018 | Policy | think tank | dev | 0.969 | 0.830 | 0.894 | 0.735 | 0.857 | 0.750 | direct | - | - |
| policy-019 | Policy | news | dev | 1.000 | 0.877 | 0.934 | 0.444 | 0.623 | 0.600 | direct | - | - |
| policy-020 | Policy | news | held-out | 0.397 | 1.000 | 0.568 | 0.309 | 1.000 | 1.000 | direct | - | - |
| policy-021 | Policy | think tank | dev | 0.886 | 0.887 | 0.887 | 0.446 | 0.371 | 0.500 | direct | - | - |
| policy-022 | Policy | unknown | held-out | 1.000 | 0.705 | 0.827 | 0.722 | 0.620 | 0.708 | direct | - | - |
