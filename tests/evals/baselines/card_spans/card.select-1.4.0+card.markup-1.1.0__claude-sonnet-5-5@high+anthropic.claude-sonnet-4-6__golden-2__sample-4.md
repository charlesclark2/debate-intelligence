# Card span evaluation

card.select 1.4.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-23, commit `54bf4ad6132d`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 84951 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 2 | 0 | 0.758 | 0.642 | 0.606 | 0.426 | 0.365 | 0.405 | 0.433 | 0.450 | 0.175 | 0.274 |
| dev | 20 | 1 | 0 | 0.790 | 0.658 | 0.624 | 0.414 | 0.365 | 0.410 | 0.350 | 0.457 | 0.196 | 0.293 |
| held-out | 10 | 1 | 0 | 0.693 | 0.609 | 0.569 | 0.449 | 0.366 | 0.394 | 0.600 | 0.434 | 0.125 | 0.226 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.529 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 2 | 0 | 0.674 | 0.459 | 0.546 | 0.435 | 0.293 | 0.350 | 0.433 | 0.470 | 0.179 | 0.213 |
| dev | 20 | 1 | 0 | 0.763 | 0.486 | 0.594 | 0.420 | 0.273 | 0.353 | 0.350 | 0.448 | 0.194 | 0.230 |
| held-out | 10 | 1 | 0 | 0.539 | 0.410 | 0.465 | 0.465 | 0.337 | 0.342 | 0.600 | 0.516 | 0.143 | 0.170 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.831 | 0.724 | 0.692 | 0.514 | 0.476 | 0.464 | 0.429 | 0.536 | 0.234 | 0.238 |
| LD | 9 | 0 | 0 | 0.909 | 0.700 | 0.707 | 0.509 | 0.351 | 0.387 | 0.333 | 0.500 | 0.230 | 0.230 |
| PF | 14 | 2 | 0 | 0.624 | 0.563 | 0.497 | 0.328 | 0.319 | 0.383 | 0.500 | 0.369 | 0.113 | 0.316 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 7 | 1 | 0 | 0.765 | 0.695 | 0.691 | 0.456 | 0.320 | 0.301 | 0.571 | 0.343 | 0.166 | 0.209 |
| think tank | 13 | 1 | 0 | 0.672 | 0.470 | 0.420 | 0.324 | 0.282 | 0.290 | 0.231 | 0.424 | 0.132 | 0.217 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.376 | 0.303 | 0.750 | 0.000 | 0.478 | 0.111 | 0.213 |
| journal | 2 | 0 | 0 | 0.512 | 1.000 | 0.645 | 0.503 | 0.706 | 0.910 | 1.000 | 0.706 | 0.146 | 0.352 |
| unknown | 7 | 0 | 0 | 0.946 | 0.806 | 0.829 | 0.570 | 0.478 | 0.484 | 0.571 | 0.524 | 0.271 | 0.403 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.764 | 0.772 | 0.701 | 0.586 | 0.536 | 0.486 | 0.600 | 0.621 | 0.273 | 0.288 |
| LD | 6 | 0 | 0 | 1.000 | 0.573 | 0.666 | 0.470 | 0.263 | 0.396 | 0.000 | 0.486 | 0.239 | 0.203 |
| PF | 9 | 1 | 0 | 0.665 | 0.652 | 0.553 | 0.281 | 0.338 | 0.373 | 0.444 | 0.347 | 0.115 | 0.365 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.751 | 0.844 | 0.501 | 0.274 | 0.390 | 0.500 | 0.314 | 0.219 | 0.218 |
| think tank | 9 | 1 | 0 | 0.657 | 0.534 | 0.451 | 0.317 | 0.319 | 0.328 | 0.111 | 0.451 | 0.157 | 0.259 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.376 | 0.303 | 0.750 | 0.000 | 0.478 | 0.111 | 0.213 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.424 | 0.742 | 0.882 | 1.000 | 0.742 | 0.192 | 0.314 |
| unknown | 5 | 0 | 0 | 0.924 | 0.743 | 0.768 | 0.525 | 0.458 | 0.408 | 0.600 | 0.523 | 0.270 | 0.412 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.332 | 0.324 | 0.409 | 0.000 | 0.324 | 0.137 | 0.113 |
| LD | 3 | 0 | 0 | 0.727 | 0.954 | 0.787 | 0.589 | 0.527 | 0.333 | 1.000 | 0.527 | 0.175 | 0.392 |
| PF | 5 | 1 | 0 | 0.549 | 0.404 | 0.397 | 0.412 | 0.286 | 0.401 | 0.600 | 0.418 | 0.110 | 0.239 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 1 | 0 | 0.455 | 0.621 | 0.487 | 0.397 | 0.381 | 0.167 | 0.667 | 0.381 | 0.087 | 0.196 |
| think tank | 4 | 0 | 0 | 0.704 | 0.324 | 0.352 | 0.338 | 0.197 | 0.176 | 0.500 | 0.344 | 0.059 | 0.089 |
| journal | 1 | 0 | 0 | 0.746 | 1.000 | 0.854 | 0.583 | 0.670 | 0.938 | 1.000 | 0.670 | 0.100 | 0.389 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.684 | 0.527 | 0.677 | 0.500 | 0.527 | 0.274 | 0.382 |

## Cards

30 cards (31 cases), 64 calls, 4 repairs, tokens 421278 in and 72631 out, cost 1.934693 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.790 | 0.137 | 0.244 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.408 | 0.310 | 0.478 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.817 | 1.000 | 0.899 | 0.577 | 0.436 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.998 | 0.632 | 0.774 | 0.376 | 0.303 | 0.750 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.594 | 0.588 | 0.688 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.190 | 0.610 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.326 | 0.139 | 0.132 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.324 | 0.104 | 0.083 | partial | - | - |
| ld-019 | LD | news | held-out | 1.000 | 0.863 | 0.927 | 1.000 | 0.534 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | MODEL_OUTPUT_INVALID | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.090 | 0.165 | 0.775 | 0.352 | 0.529 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | MODEL_OUTPUT_INVALID | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.466 | 0.636 | 0.161 | 0.124 | 0.300 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.216 | 0.355 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.357 | 0.450 | 0.571 | partial | - | - |
| pf-014 | PF | think tank | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.746 | 1.000 | 0.854 | 0.583 | 0.670 | 0.938 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.623 | 0.956 | 0.754 | 0.439 | 0.635 | 0.250 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.540 | 0.091 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.149 | 0.182 | 0.200 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.424 | 0.742 | 0.882 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.462 | 0.818 | 0.778 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.703 | 0.407 | 0.536 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.206 | 0.342 | 0.000 | 0.000 | 0.000 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.408 | 0.575 | 0.500 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.664 | 0.648 | 0.818 | tangential | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.587 | 0.612 | 0.600 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.730 | 0.555 | 0.560 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.843 | 0.333 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.365 | 0.608 | 0.571 | partial | - | - |
