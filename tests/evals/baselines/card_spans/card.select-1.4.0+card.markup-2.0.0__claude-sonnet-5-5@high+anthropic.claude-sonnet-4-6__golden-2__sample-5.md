# Card span evaluation

card.select 1.4.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-23, commit `54bf4ad6132d`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 81024 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.861 | 0.765 | 0.727 | 0.495 | 0.597 | 0.678 | 0.533 | 0.739 | 0.299 | 0.489 |
| dev | 20 | 0 | 0 | 0.857 | 0.783 | 0.738 | 0.490 | 0.620 | 0.672 | 0.450 | 0.720 | 0.309 | 0.506 |
| held-out | 10 | 0 | 0 | 0.868 | 0.728 | 0.706 | 0.507 | 0.552 | 0.690 | 0.700 | 0.777 | 0.276 | 0.448 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.673 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.806 | 0.564 | 0.664 | 0.444 | 0.516 | 0.612 | 0.533 | 0.721 | 0.265 | 0.411 |
| dev | 20 | 0 | 0 | 0.800 | 0.594 | 0.682 | 0.449 | 0.505 | 0.623 | 0.450 | 0.718 | 0.274 | 0.439 |
| held-out | 10 | 0 | 0 | 0.819 | 0.511 | 0.629 | 0.436 | 0.540 | 0.587 | 0.700 | 0.728 | 0.240 | 0.340 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.852 | 0.887 | 0.805 | 0.514 | 0.666 | 0.700 | 0.571 | 0.795 | 0.344 | 0.464 |
| LD | 9 | 0 | 0 | 0.909 | 0.729 | 0.721 | 0.551 | 0.527 | 0.495 | 0.333 | 0.720 | 0.330 | 0.372 |
| PF | 14 | 0 | 0 | 0.834 | 0.727 | 0.692 | 0.451 | 0.609 | 0.764 | 0.643 | 0.723 | 0.258 | 0.565 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 7 | 0 | 0 | 0.908 | 0.747 | 0.768 | 0.552 | 0.572 | 0.690 | 0.714 | 0.714 | 0.276 | 0.476 |
| think tank | 13 | 0 | 0 | 0.814 | 0.643 | 0.585 | 0.401 | 0.532 | 0.615 | 0.462 | 0.774 | 0.240 | 0.423 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.612 | 0.543 | 0.500 | 0.000 | 0.543 | 0.224 | 0.402 |
| journal | 2 | 0 | 0 | 0.512 | 1.000 | 0.645 | 0.421 | 0.820 | 1.000 | 1.000 | 0.820 | 0.292 | 0.566 |
| unknown | 7 | 0 | 0 | 0.982 | 0.907 | 0.936 | 0.618 | 0.688 | 0.710 | 0.429 | 0.703 | 0.429 | 0.602 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.792 | 1.000 | 0.858 | 0.525 | 0.800 | 0.815 | 0.800 | 0.800 | 0.365 | 0.481 |
| LD | 6 | 0 | 0 | 0.999 | 0.593 | 0.674 | 0.571 | 0.456 | 0.488 | 0.000 | 0.747 | 0.342 | 0.357 |
| PF | 9 | 0 | 0 | 0.799 | 0.789 | 0.713 | 0.415 | 0.629 | 0.721 | 0.556 | 0.657 | 0.249 | 0.634 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.691 | 0.800 | 0.605 | 0.531 | 0.638 | 0.500 | 0.667 | 0.300 | 0.440 |
| think tank | 9 | 0 | 0 | 0.778 | 0.720 | 0.615 | 0.394 | 0.588 | 0.660 | 0.444 | 0.738 | 0.247 | 0.479 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.612 | 0.543 | 0.500 | 0.000 | 0.543 | 0.224 | 0.402 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.415 | 0.843 | 1.000 | 1.000 | 0.843 | 0.338 | 0.682 |
| unknown | 5 | 0 | 0 | 0.975 | 0.884 | 0.917 | 0.559 | 0.720 | 0.684 | 0.400 | 0.741 | 0.438 | 0.582 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.484 | 0.329 | 0.414 | 0.000 | 0.781 | 0.290 | 0.423 |
| LD | 3 | 0 | 0 | 0.731 | 1.000 | 0.814 | 0.511 | 0.668 | 0.533 | 1.000 | 0.668 | 0.263 | 0.465 |
| PF | 5 | 0 | 0 | 0.898 | 0.615 | 0.655 | 0.514 | 0.571 | 0.833 | 0.800 | 0.840 | 0.272 | 0.454 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.787 | 0.823 | 0.724 | 0.482 | 0.626 | 0.767 | 1.000 | 0.778 | 0.242 | 0.530 |
| think tank | 4 | 0 | 0 | 0.894 | 0.471 | 0.518 | 0.417 | 0.407 | 0.481 | 0.500 | 0.855 | 0.221 | 0.256 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.427 | 0.797 | 1.000 | 1.000 | 0.797 | 0.246 | 0.450 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.765 | 0.608 | 0.774 | 0.500 | 0.608 | 0.406 | 0.652 |

## Cards

30 cards (31 cases), 64 calls, 4 repairs, tokens 471278 in and 50825 out, cost 1.7547380000000001 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.980 | 0.154 | 0.200 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.552 | 0.711 | 0.501 | 0.548 | 0.696 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.829 | 1.000 | 0.907 | 0.384 | 0.672 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.612 | 0.543 | 0.500 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.583 | 0.950 | 1.000 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.188 | 0.674 | 0.533 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.418 | 0.393 | 0.340 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.334 | 0.148 | 0.194 | partial | - | - |
| ld-019 | LD | news | held-out | 1.000 | 1.000 | 1.000 | 0.960 | 0.660 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.469 | 0.638 | 0.297 | 0.544 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.090 | 0.165 | 0.827 | 0.489 | 0.882 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.486 | 0.714 | 0.868 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.878 | 0.466 | 0.609 | 0.318 | 0.391 | 0.600 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.451 | 0.622 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.445 | 1.000 | 1.000 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.745 | 0.586 | 0.656 | 0.380 | 0.371 | 0.459 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.746 | 1.000 | 0.854 | 0.427 | 0.797 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.651 | 0.759 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.692 | 0.280 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.241 | 0.677 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.415 | 0.843 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.491 | 1.000 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.638 | 0.654 | 0.821 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.206 | 0.342 | 0.077 | 0.097 | 0.100 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.578 | 1.000 | 0.732 | 0.263 | 0.711 | 0.875 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.892 | 0.561 | 0.727 | tangential | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.611 | 0.974 | 0.920 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.810 | 0.902 | 0.880 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 1.000 | 1.000 | 0.631 | 0.528 | 0.400 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.310 | 0.886 | 1.000 | partial | - | - |
