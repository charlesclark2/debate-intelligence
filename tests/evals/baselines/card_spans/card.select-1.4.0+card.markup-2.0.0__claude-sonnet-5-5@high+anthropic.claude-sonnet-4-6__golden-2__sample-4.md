# Card span evaluation

card.select 1.4.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-23, commit `54bf4ad6132d`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 84951 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.823 | 0.695 | 0.663 | 0.476 | 0.590 | 0.679 | 0.500 | 0.778 | 0.264 | 0.479 |
| dev | 20 | 0 | 0 | 0.838 | 0.708 | 0.673 | 0.461 | 0.615 | 0.692 | 0.400 | 0.786 | 0.292 | 0.514 |
| held-out | 10 | 0 | 0 | 0.793 | 0.668 | 0.643 | 0.506 | 0.539 | 0.649 | 0.700 | 0.761 | 0.200 | 0.394 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.611 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.696 | 0.512 | 0.590 | 0.443 | 0.489 | 0.587 | 0.500 | 0.717 | 0.244 | 0.395 |
| dev | 20 | 0 | 0 | 0.779 | 0.541 | 0.638 | 0.446 | 0.493 | 0.636 | 0.400 | 0.729 | 0.270 | 0.445 |
| held-out | 10 | 0 | 0 | 0.567 | 0.459 | 0.507 | 0.437 | 0.481 | 0.471 | 0.700 | 0.690 | 0.175 | 0.268 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.831 | 0.724 | 0.692 | 0.480 | 0.660 | 0.692 | 0.429 | 0.874 | 0.299 | 0.423 |
| LD | 9 | 0 | 0 | 0.909 | 0.700 | 0.707 | 0.527 | 0.576 | 0.551 | 0.333 | 0.798 | 0.317 | 0.413 |
| PF | 14 | 0 | 0 | 0.763 | 0.677 | 0.620 | 0.441 | 0.565 | 0.742 | 0.643 | 0.714 | 0.217 | 0.544 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 7 | 0 | 0 | 0.908 | 0.780 | 0.797 | 0.523 | 0.629 | 0.741 | 0.714 | 0.721 | 0.272 | 0.558 |
| think tank | 13 | 0 | 0 | 0.745 | 0.547 | 0.495 | 0.358 | 0.487 | 0.561 | 0.308 | 0.805 | 0.189 | 0.346 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.569 | 0.496 | 0.667 | 0.000 | 0.783 | 0.218 | 0.402 |
| journal | 2 | 0 | 0 | 0.512 | 1.000 | 0.645 | 0.532 | 0.749 | 1.000 | 1.000 | 0.749 | 0.279 | 0.667 |
| unknown | 7 | 0 | 0 | 0.946 | 0.806 | 0.829 | 0.618 | 0.711 | 0.748 | 0.571 | 0.798 | 0.390 | 0.607 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.764 | 0.772 | 0.701 | 0.479 | 0.768 | 0.748 | 0.600 | 0.887 | 0.323 | 0.507 |
| LD | 6 | 0 | 0 | 1.000 | 0.573 | 0.666 | 0.511 | 0.462 | 0.554 | 0.000 | 0.795 | 0.334 | 0.406 |
| PF | 9 | 0 | 0 | 0.770 | 0.763 | 0.661 | 0.417 | 0.634 | 0.760 | 0.556 | 0.724 | 0.240 | 0.600 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.751 | 0.844 | 0.542 | 0.577 | 0.724 | 0.500 | 0.685 | 0.284 | 0.550 |
| think tank | 9 | 0 | 0 | 0.763 | 0.645 | 0.559 | 0.358 | 0.543 | 0.639 | 0.222 | 0.775 | 0.218 | 0.406 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.569 | 0.496 | 0.667 | 0.000 | 0.783 | 0.218 | 0.402 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.456 | 0.843 | 1.000 | 1.000 | 0.843 | 0.390 | 0.662 |
| unknown | 5 | 0 | 0 | 0.924 | 0.743 | 0.768 | 0.561 | 0.756 | 0.712 | 0.600 | 0.877 | 0.423 | 0.680 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.482 | 0.390 | 0.550 | 0.000 | 0.841 | 0.238 | 0.214 |
| LD | 3 | 0 | 0 | 0.727 | 0.954 | 0.787 | 0.559 | 0.803 | 0.533 | 1.000 | 0.803 | 0.219 | 0.451 |
| PF | 5 | 0 | 0 | 0.749 | 0.522 | 0.545 | 0.483 | 0.441 | 0.712 | 0.800 | 0.690 | 0.181 | 0.454 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.788 | 0.818 | 0.734 | 0.496 | 0.697 | 0.767 | 1.000 | 0.768 | 0.254 | 0.569 |
| think tank | 4 | 0 | 0 | 0.704 | 0.324 | 0.352 | 0.360 | 0.362 | 0.327 | 0.500 | 0.898 | 0.102 | 0.163 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.607 | 0.655 | 1.000 | 1.000 | 0.655 | 0.169 | 0.671 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.761 | 0.600 | 0.839 | 0.500 | 0.600 | 0.308 | 0.424 |

## Cards

30 cards (31 cases), 62 calls, 2 repairs, tokens 461775 in and 49011 out, cost 1.701884 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.678 | 0.168 | 0.289 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.399 | 0.653 | 0.870 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.817 | 1.000 | 0.899 | 0.541 | 0.862 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.998 | 0.632 | 0.774 | 0.569 | 0.496 | 0.667 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.583 | 0.950 | 1.000 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.273 | 0.849 | 0.533 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.497 | 0.345 | 0.302 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.341 | 0.157 | 0.194 | partial | - | - |
| ld-019 | LD | news | held-out | 1.000 | 0.863 | 0.927 | 0.864 | 0.699 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.591 | 0.742 | 0.351 | 0.544 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.090 | 0.165 | 0.827 | 0.489 | 0.882 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.511 | 0.714 | 0.868 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.466 | 0.636 | 0.521 | 0.605 | 0.800 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.216 | 0.355 | 0.113 | 0.508 | 0.500 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.387 | 0.466 | 0.714 | partial | - | - |
| pf-014 | PF | think tank | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.746 | 1.000 | 0.854 | 0.607 | 0.655 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.623 | 0.956 | 0.754 | 0.524 | 0.759 | 0.500 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.611 | 0.310 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.205 | 0.497 | 0.700 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.456 | 0.843 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.430 | 1.000 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.630 | 0.517 | 0.679 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.206 | 0.342 | 0.071 | 0.097 | 0.100 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.291 | 0.650 | 0.625 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.892 | 0.682 | 1.000 | tangential | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.600 | 0.951 | 0.960 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.663 | 1.000 | 1.000 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.579 | 0.514 | 0.300 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.264 | 0.723 | 0.857 | partial | - | - |
