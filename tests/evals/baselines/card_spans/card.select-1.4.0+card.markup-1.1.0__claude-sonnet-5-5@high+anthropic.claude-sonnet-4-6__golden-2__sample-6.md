# Card span evaluation

card.select 1.4.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-23, commit `54bf4ad6132d`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 80819 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 1 | 0 | 0.820 | 0.672 | 0.652 | 0.500 | 0.378 | 0.419 | 0.533 | 0.496 | 0.214 | 0.301 |
| dev | 20 | 1 | 0 | 0.845 | 0.674 | 0.659 | 0.469 | 0.393 | 0.422 | 0.450 | 0.527 | 0.220 | 0.312 |
| held-out | 10 | 0 | 0 | 0.772 | 0.668 | 0.636 | 0.563 | 0.348 | 0.413 | 0.700 | 0.430 | 0.202 | 0.278 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.604 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 1 | 0 | 0.722 | 0.491 | 0.584 | 0.501 | 0.307 | 0.361 | 0.533 | 0.479 | 0.215 | 0.232 |
| dev | 20 | 1 | 0 | 0.845 | 0.508 | 0.635 | 0.485 | 0.302 | 0.402 | 0.450 | 0.491 | 0.222 | 0.254 |
| held-out | 10 | 0 | 0 | 0.558 | 0.459 | 0.503 | 0.540 | 0.317 | 0.265 | 0.700 | 0.455 | 0.192 | 0.177 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.940 | 0.785 | 0.790 | 0.514 | 0.370 | 0.329 | 0.571 | 0.419 | 0.196 | 0.196 |
| LD | 9 | 1 | 0 | 0.798 | 0.596 | 0.596 | 0.524 | 0.370 | 0.327 | 0.444 | 0.505 | 0.240 | 0.248 |
| PF | 14 | 0 | 0 | 0.775 | 0.663 | 0.618 | 0.478 | 0.387 | 0.517 | 0.571 | 0.533 | 0.210 | 0.387 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 7 | 0 | 0 | 0.878 | 0.728 | 0.747 | 0.556 | 0.398 | 0.542 | 0.857 | 0.482 | 0.250 | 0.316 |
| think tank | 13 | 0 | 0 | 0.803 | 0.589 | 0.559 | 0.398 | 0.304 | 0.293 | 0.385 | 0.462 | 0.156 | 0.230 |
| government | 1 | 1 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| journal | 2 | 0 | 0 | 0.512 | 1.000 | 0.645 | 0.666 | 0.462 | 0.757 | 1.000 | 0.462 | 0.311 | 0.543 |
| unknown | 7 | 0 | 0 | 1.000 | 0.771 | 0.822 | 0.657 | 0.525 | 0.509 | 0.429 | 0.642 | 0.292 | 0.387 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.916 | 0.858 | 0.838 | 0.615 | 0.444 | 0.388 | 0.800 | 0.512 | 0.250 | 0.236 |
| LD | 6 | 1 | 0 | 0.833 | 0.417 | 0.500 | 0.412 | 0.281 | 0.337 | 0.167 | 0.484 | 0.240 | 0.227 |
| PF | 9 | 0 | 0 | 0.812 | 0.742 | 0.666 | 0.425 | 0.439 | 0.506 | 0.444 | 0.568 | 0.186 | 0.422 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.661 | 0.773 | 0.535 | 0.328 | 0.482 | 0.750 | 0.440 | 0.218 | 0.263 |
| think tank | 9 | 0 | 0 | 0.847 | 0.707 | 0.651 | 0.388 | 0.340 | 0.332 | 0.333 | 0.494 | 0.175 | 0.263 |
| government | 1 | 1 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.358 | 0.591 | 0.765 | 1.000 | 0.591 | 0.230 | 0.463 |
| unknown | 5 | 0 | 0 | 1.000 | 0.694 | 0.759 | 0.675 | 0.579 | 0.562 | 0.400 | 0.742 | 0.343 | 0.461 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.260 | 0.186 | 0.182 | 0.000 | 0.186 | 0.062 | 0.097 |
| LD | 3 | 0 | 0 | 0.727 | 0.954 | 0.787 | 0.747 | 0.548 | 0.267 | 1.000 | 0.548 | 0.245 | 0.370 |
| PF | 5 | 0 | 0 | 0.708 | 0.522 | 0.532 | 0.573 | 0.292 | 0.534 | 0.800 | 0.463 | 0.249 | 0.331 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.719 | 0.818 | 0.713 | 0.584 | 0.492 | 0.633 | 1.000 | 0.539 | 0.297 | 0.394 |
| think tank | 4 | 0 | 0 | 0.704 | 0.324 | 0.352 | 0.419 | 0.222 | 0.176 | 0.500 | 0.377 | 0.099 | 0.134 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.973 | 0.334 | 0.750 | 1.000 | 0.334 | 0.392 | 0.624 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.612 | 0.391 | 0.378 | 0.500 | 0.391 | 0.165 | 0.203 |

## Cards

30 cards (31 cases), 68 calls, 8 repairs, tokens 433633 in and 59125 out, cost 1.766908 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.588 | 0.110 | 0.222 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.495 | 0.662 | 0.551 | 0.559 | 0.739 | direct | - | - |
| ld-007 | LD | think tank | held-out | 0.817 | 1.000 | 0.899 | 0.902 | 0.535 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | MODEL_OUTPUT_INVALID | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.521 | 0.764 | 0.750 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.338 | 0.594 | 0.267 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.411 | 0.163 | 0.226 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.401 | 0.092 | 0.083 | partial | - | - |
| ld-019 | LD | news | held-out | 1.000 | 0.863 | 0.927 | 1.000 | 0.514 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.793 | 0.591 | 0.677 | 0.413 | 0.367 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.090 | 0.165 | 0.775 | 0.352 | 0.529 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.518 | 0.464 | 0.526 | partial | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.223 | 0.365 | 0.408 | 0.360 | 0.600 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.337 | 0.504 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.308 | 0.333 | 0.357 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.746 | 1.000 | 0.854 | 0.973 | 0.334 | 0.750 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.979 | 0.673 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.428 | 0.600 | 0.493 | 0.128 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.261 | 0.401 | 0.300 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.358 | 0.591 | 0.765 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.498 | 1.000 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.704 | 0.410 | 0.393 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.206 | 0.342 | 0.000 | 0.000 | 0.000 | partial | - | - |
| policy-003 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.685 | 0.603 | 0.500 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.521 | 0.373 | 0.364 | tangential | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.614 | 0.701 | 0.760 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.686 | 0.460 | 0.480 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.854 | 0.395 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.591 | 1.000 | 0.743 | 0.236 | 0.058 | 0.000 | partial | - | - |
