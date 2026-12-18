# Card span evaluation

card.select 1.4.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-17, commit `dea5582d6195`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 80268 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.867 | 0.723 | 0.697 | 0.463 | 0.372 | 0.438 | 0.433 | 0.491 | 0.223 | 0.303 |
| dev | 20 | 0 | 0 | 0.857 | 0.783 | 0.738 | 0.442 | 0.396 | 0.441 | 0.450 | 0.453 | 0.238 | 0.310 |
| held-out | 10 | 0 | 0 | 0.888 | 0.604 | 0.617 | 0.506 | 0.326 | 0.432 | 0.400 | 0.566 | 0.193 | 0.288 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.813 | 0.464 | 0.590 | 0.459 | 0.313 | 0.384 | 0.433 | 0.458 | 0.209 | 0.251 |
| dev | 20 | 0 | 0 | 0.800 | 0.594 | 0.682 | 0.429 | 0.309 | 0.410 | 0.450 | 0.440 | 0.216 | 0.265 |
| held-out | 10 | 0 | 0 | 0.842 | 0.317 | 0.460 | 0.519 | 0.319 | 0.335 | 0.400 | 0.491 | 0.193 | 0.222 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.852 | 0.887 | 0.805 | 0.494 | 0.397 | 0.360 | 0.571 | 0.526 | 0.251 | 0.262 |
| LD | 9 | 0 | 0 | 0.903 | 0.688 | 0.691 | 0.488 | 0.348 | 0.415 | 0.222 | 0.474 | 0.274 | 0.286 |
| PF | 14 | 0 | 0 | 0.852 | 0.664 | 0.648 | 0.433 | 0.376 | 0.494 | 0.500 | 0.483 | 0.177 | 0.335 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.892 | 0.705 | 0.729 | 0.457 | 0.310 | 0.452 | 0.667 | 0.402 | 0.257 | 0.319 |
| think tank | 13 | 0 | 0 | 0.809 | 0.643 | 0.582 | 0.364 | 0.317 | 0.358 | 0.385 | 0.499 | 0.149 | 0.231 |
| government | 2 | 0 | 0 | 0.996 | 0.814 | 0.884 | 0.644 | 0.489 | 0.625 | 0.000 | 0.522 | 0.284 | 0.533 |
| journal | 2 | 0 | 0 | 0.639 | 0.563 | 0.329 | 0.639 | 0.523 | 0.607 | 0.500 | 0.796 | 0.223 | 0.375 |
| unknown | 7 | 0 | 0 | 0.982 | 0.907 | 0.936 | 0.551 | 0.453 | 0.464 | 0.429 | 0.455 | 0.309 | 0.328 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.792 | 1.000 | 0.858 | 0.580 | 0.486 | 0.411 | 0.800 | 0.486 | 0.319 | 0.329 |
| LD | 6 | 0 | 0 | 0.999 | 0.593 | 0.674 | 0.481 | 0.317 | 0.414 | 0.000 | 0.496 | 0.286 | 0.266 |
| PF | 9 | 0 | 0 | 0.799 | 0.789 | 0.713 | 0.339 | 0.398 | 0.479 | 0.556 | 0.406 | 0.150 | 0.331 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.691 | 0.800 | 0.527 | 0.229 | 0.308 | 0.500 | 0.301 | 0.226 | 0.171 |
| think tank | 9 | 0 | 0 | 0.778 | 0.720 | 0.615 | 0.342 | 0.358 | 0.376 | 0.444 | 0.451 | 0.173 | 0.277 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.518 | 0.541 | 0.750 | 0.000 | 0.541 | 0.274 | 0.586 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.474 | 0.648 | 0.824 | 1.000 | 0.648 | 0.297 | 0.493 |
| unknown | 5 | 0 | 0 | 0.975 | 0.884 | 0.917 | 0.532 | 0.518 | 0.498 | 0.400 | 0.521 | 0.342 | 0.360 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.278 | 0.175 | 0.232 | 0.000 | 0.626 | 0.082 | 0.097 |
| LD | 3 | 0 | 0 | 0.711 | 0.876 | 0.725 | 0.501 | 0.409 | 0.417 | 0.667 | 0.431 | 0.238 | 0.345 |
| PF | 5 | 0 | 0 | 0.949 | 0.441 | 0.530 | 0.601 | 0.336 | 0.518 | 0.400 | 0.623 | 0.220 | 0.341 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.681 | 0.734 | 0.586 | 0.318 | 0.471 | 0.667 | 1.000 | 0.603 | 0.304 | 0.542 |
| think tank | 4 | 0 | 0 | 0.879 | 0.472 | 0.510 | 0.415 | 0.224 | 0.301 | 0.250 | 0.606 | 0.079 | 0.091 |
| government | 1 | 0 | 0 | 1.000 | 0.628 | 0.772 | 0.771 | 0.437 | 0.500 | 0.000 | 0.504 | 0.294 | 0.481 |
| journal | 1 | 0 | 0 | 1.000 | 0.125 | 0.222 | 0.805 | 0.398 | 0.390 | 0.000 | 0.945 | 0.148 | 0.256 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.596 | 0.291 | 0.378 | 0.500 | 0.291 | 0.226 | 0.249 |

## Cards

30 cards (31 cases), 67 calls, 7 repairs, tokens 463796 in and 46599 out, cost 1.634774 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.635 | 0.101 | 0.178 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.552 | 0.711 | 0.415 | 0.214 | 0.348 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.770 | 1.000 | 0.870 | 0.382 | 0.180 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.518 | 0.541 | 0.750 | partial | - | - |
| ld-011 | LD | government | held-out | 1.000 | 0.628 | 0.772 | 0.771 | 0.437 | 0.500 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.539 | 0.666 | 0.750 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.352 | 0.610 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.459 | 0.290 | 0.377 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.320 | 0.089 | 0.083 | partial | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.469 | 0.638 | 0.285 | 0.332 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.785 | 0.373 | 0.588 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.465 | 0.408 | 0.526 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.878 | 0.466 | 0.609 | 0.056 | 0.065 | 0.100 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.451 | 0.622 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.281 | 0.342 | 0.286 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.745 | 0.586 | 0.656 | 0.377 | 0.248 | 0.216 | partial | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.125 | 0.222 | 0.805 | 0.398 | 0.390 | partial | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.514 | 0.693 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.565 | 0.101 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.217 | 0.323 | 0.600 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.474 | 0.648 | 0.824 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.481 | 1.000 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.751 | 0.330 | 0.393 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.206 | 0.342 | 0.115 | 0.097 | 0.100 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.578 | 1.000 | 0.732 | 0.420 | 0.679 | 0.500 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.442 | 0.252 | 0.364 | tangential | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.638 | 0.813 | 0.840 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.669 | 0.311 | 0.200 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 1.000 | 1.000 | 0.914 | 0.351 | 0.300 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.257 | 0.276 | 0.214 | partial | - | - |
