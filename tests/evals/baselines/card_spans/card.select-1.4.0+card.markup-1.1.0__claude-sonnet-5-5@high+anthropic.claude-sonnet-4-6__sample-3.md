# Card span evaluation

card.select 1.4.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-17, commit `dea5582d6195`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 80418 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 1 | 0 | 0.827 | 0.635 | 0.624 | 0.457 | 0.353 | 0.407 | 0.433 | 0.482 | 0.201 | 0.286 |
| dev | 20 | 1 | 0 | 0.845 | 0.674 | 0.659 | 0.469 | 0.393 | 0.422 | 0.450 | 0.527 | 0.220 | 0.312 |
| held-out | 10 | 0 | 0 | 0.792 | 0.557 | 0.555 | 0.433 | 0.275 | 0.376 | 0.400 | 0.387 | 0.161 | 0.231 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 1 | 0 | 0.729 | 0.405 | 0.521 | 0.476 | 0.281 | 0.354 | 0.433 | 0.457 | 0.205 | 0.231 |
| dev | 20 | 1 | 0 | 0.845 | 0.508 | 0.635 | 0.485 | 0.302 | 0.402 | 0.450 | 0.491 | 0.222 | 0.254 |
| held-out | 10 | 0 | 0 | 0.574 | 0.290 | 0.385 | 0.457 | 0.245 | 0.263 | 0.400 | 0.398 | 0.169 | 0.182 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.940 | 0.785 | 0.790 | 0.514 | 0.370 | 0.329 | 0.571 | 0.419 | 0.196 | 0.196 |
| LD | 9 | 1 | 0 | 0.791 | 0.570 | 0.574 | 0.420 | 0.308 | 0.348 | 0.333 | 0.450 | 0.237 | 0.264 |
| PF | 14 | 0 | 0 | 0.793 | 0.601 | 0.573 | 0.451 | 0.374 | 0.485 | 0.429 | 0.543 | 0.181 | 0.347 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.858 | 0.706 | 0.718 | 0.482 | 0.372 | 0.542 | 0.833 | 0.467 | 0.250 | 0.316 |
| think tank | 13 | 0 | 0 | 0.799 | 0.589 | 0.557 | 0.353 | 0.267 | 0.288 | 0.308 | 0.416 | 0.141 | 0.211 |
| government | 2 | 1 | 0 | 0.500 | 0.314 | 0.386 | 0.340 | 0.195 | 0.250 | 0.000 | 0.225 | 0.105 | 0.187 |
| journal | 2 | 0 | 0 | 0.639 | 0.563 | 0.329 | 0.469 | 0.418 | 0.577 | 0.500 | 0.586 | 0.211 | 0.399 |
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
| LD | 3 | 0 | 0 | 0.708 | 0.876 | 0.723 | 0.436 | 0.361 | 0.383 | 0.667 | 0.381 | 0.227 | 0.372 |
| PF | 5 | 0 | 0 | 0.759 | 0.348 | 0.407 | 0.499 | 0.258 | 0.451 | 0.400 | 0.492 | 0.175 | 0.228 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.579 | 0.795 | 0.606 | 0.376 | 0.459 | 0.633 | 1.000 | 0.521 | 0.297 | 0.394 |
| think tank | 4 | 0 | 0 | 0.690 | 0.325 | 0.344 | 0.273 | 0.102 | 0.157 | 0.250 | 0.209 | 0.042 | 0.058 |
| government | 1 | 0 | 0 | 1.000 | 0.628 | 0.772 | 0.680 | 0.391 | 0.500 | 0.000 | 0.451 | 0.210 | 0.374 |
| journal | 1 | 0 | 0 | 1.000 | 0.125 | 0.222 | 0.579 | 0.245 | 0.390 | 0.000 | 0.581 | 0.193 | 0.335 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.612 | 0.391 | 0.378 | 0.500 | 0.391 | 0.165 | 0.203 |

## Cards

30 cards (31 cases), 66 calls, 6 repairs, tokens 458939 in and 57939 out, cost 1.790973 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.588 | 0.110 | 0.222 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.495 | 0.662 | 0.551 | 0.559 | 0.739 | direct | - | - |
| ld-007 | LD | think tank | held-out | 0.758 | 1.000 | 0.863 | 0.290 | 0.099 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | MODEL_OUTPUT_INVALID | - |
| ld-011 | LD | government | held-out | 1.000 | 0.628 | 0.772 | 0.680 | 0.391 | 0.500 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.521 | 0.764 | 0.750 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.338 | 0.594 | 0.267 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.411 | 0.163 | 0.226 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.401 | 0.092 | 0.083 | partial | - | - |
| pf-001 | PF | news | held-out | 0.793 | 0.591 | 0.677 | 0.413 | 0.325 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.801 | 0.311 | 0.471 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.518 | 0.464 | 0.526 | partial | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.223 | 0.365 | 0.408 | 0.360 | 0.600 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.337 | 0.504 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.308 | 0.333 | 0.357 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.125 | 0.222 | 0.579 | 0.245 | 0.390 | partial | - | - |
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
