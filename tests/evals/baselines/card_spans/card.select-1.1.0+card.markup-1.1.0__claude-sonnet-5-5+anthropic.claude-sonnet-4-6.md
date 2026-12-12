# Card span evaluation

card.select 1.1.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `all`, mode `replay`, 2026-12-12, commit `8becf006ce30`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 56160 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.809 | 0.469 | 0.543 | 0.418 | 0.333 | 0.386 | 0.500 | 0.592 | 0.212 | 0.245 |
| dev | 20 | 0 | 0 | 0.804 | 0.443 | 0.530 | 0.391 | 0.324 | 0.339 | 0.550 | 0.632 | 0.212 | 0.219 |
| held-out | 10 | 0 | 0 | 0.819 | 0.519 | 0.569 | 0.471 | 0.350 | 0.484 | 0.400 | 0.523 | 0.213 | 0.299 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.783 | 0.313 | 0.448 | 0.407 | 0.285 | 0.342 | 0.500 | 0.579 | 0.179 | 0.213 |
| dev | 20 | 0 | 0 | 0.771 | 0.363 | 0.494 | 0.385 | 0.280 | 0.323 | 0.550 | 0.637 | 0.179 | 0.205 |
| held-out | 10 | 0 | 0 | 0.803 | 0.257 | 0.390 | 0.450 | 0.294 | 0.376 | 0.400 | 0.504 | 0.181 | 0.229 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 1.000 | 0.665 | 0.763 | 0.534 | 0.450 | 0.437 | 0.571 | 0.560 | 0.306 | 0.262 |
| LD | 9 | 0 | 0 | 0.866 | 0.515 | 0.573 | 0.412 | 0.349 | 0.416 | 0.222 | 0.638 | 0.266 | 0.249 |
| PF | 14 | 0 | 0 | 0.678 | 0.340 | 0.414 | 0.363 | 0.264 | 0.340 | 0.643 | 0.573 | 0.129 | 0.233 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.895 | 0.404 | 0.518 | 0.442 | 0.330 | 0.458 | 0.667 | 0.751 | 0.255 | 0.309 |
| think tank | 13 | 0 | 0 | 0.848 | 0.498 | 0.558 | 0.344 | 0.269 | 0.272 | 0.462 | 0.426 | 0.178 | 0.185 |
| government | 2 | 0 | 0 | 0.787 | 0.597 | 0.676 | 0.417 | 0.465 | 0.673 | 0.000 | 0.579 | 0.153 | 0.301 |
| journal | 2 | 0 | 0 | 0.249 | 0.024 | 0.043 | 0.244 | 0.089 | 0.195 | 0.500 | 1.000 | 0.074 | 0.119 |
| unknown | 7 | 0 | 0 | 0.830 | 0.559 | 0.643 | 0.583 | 0.485 | 0.502 | 0.571 | 0.700 | 0.298 | 0.321 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 1.000 | 0.690 | 0.800 | 0.591 | 0.474 | 0.430 | 0.800 | 0.629 | 0.361 | 0.289 |
| LD | 6 | 0 | 0 | 1.000 | 0.457 | 0.559 | 0.477 | 0.361 | 0.427 | 0.000 | 0.730 | 0.290 | 0.231 |
| PF | 9 | 0 | 0 | 0.566 | 0.297 | 0.361 | 0.223 | 0.216 | 0.217 | 0.778 | 0.537 | 0.061 | 0.166 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 1.000 | 0.336 | 0.490 | 0.495 | 0.258 | 0.319 | 0.500 | 0.803 | 0.183 | 0.156 |
| think tank | 9 | 0 | 0 | 0.809 | 0.479 | 0.549 | 0.305 | 0.290 | 0.263 | 0.556 | 0.496 | 0.196 | 0.198 |
| government | 1 | 0 | 0 | 0.999 | 0.824 | 0.903 | 0.584 | 0.737 | 0.917 | 0.000 | 0.798 | 0.169 | 0.373 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.762 | 0.477 | 0.561 | 0.503 | 0.422 | 0.442 | 0.600 | 0.693 | 0.310 | 0.308 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.601 | 0.669 | 0.393 | 0.389 | 0.455 | 0.000 | 0.389 | 0.171 | 0.193 |
| LD | 3 | 0 | 0 | 0.597 | 0.633 | 0.601 | 0.282 | 0.325 | 0.381 | 0.667 | 0.453 | 0.195 | 0.305 |
| PF | 5 | 0 | 0 | 0.880 | 0.419 | 0.510 | 0.616 | 0.350 | 0.537 | 0.400 | 0.618 | 0.238 | 0.339 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.685 | 0.538 | 0.572 | 0.336 | 0.475 | 0.667 | 1.000 | 0.648 | 0.363 | 0.539 |
| think tank | 4 | 0 | 0 | 0.937 | 0.542 | 0.578 | 0.433 | 0.224 | 0.301 | 0.250 | 0.285 | 0.123 | 0.145 |
| government | 1 | 0 | 0 | 0.575 | 0.370 | 0.450 | 0.251 | 0.194 | 0.429 | 0.000 | 0.361 | 0.136 | 0.228 |
| journal | 1 | 0 | 0 | 0.498 | 0.047 | 0.086 | 0.488 | 0.178 | 0.390 | 0.000 | 1.000 | 0.149 | 0.238 |
| unknown | 2 | 0 | 0 | 1.000 | 0.766 | 0.848 | 0.785 | 0.642 | 0.651 | 0.500 | 0.713 | 0.269 | 0.355 |

## Cards

30 cards (31 cases), 65 calls, 5 repairs, tokens 434656 in and 43395 out, cost 1.563572 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.446 | 0.101 | 0.178 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.349 | 0.517 | 0.439 | 0.266 | 0.391 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.844 | 1.000 | 0.916 | 0.348 | 0.172 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.999 | 0.824 | 0.903 | 0.584 | 0.737 | 0.917 | partial | - | - |
| ld-011 | LD | government | held-out | 0.575 | 0.370 | 0.450 | 0.251 | 0.194 | 0.429 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.680 | 0.680 | 0.750 | partial | - | - |
| ld-015 | LD | news | held-out | 0.372 | 0.528 | 0.437 | 0.248 | 0.610 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.277 | 0.433 | 0.381 | 0.280 | 0.245 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.329 | 0.104 | 0.083 | partial | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.548 | 0.708 | 0.425 | 0.340 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.809 | 0.299 | 0.471 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.582 | 0.343 | 0.342 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.809 | 0.244 | 0.375 | 0.302 | 0.246 | 0.400 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.400 | 0.571 | 0.036 | 0.156 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.792 | 0.610 | 0.689 | 0.266 | 0.263 | 0.214 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.905 | 0.871 | 0.888 | 0.576 | 0.424 | 0.432 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.498 | 0.047 | 0.086 | 0.488 | 0.178 | 0.390 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.187 | 0.316 | 0.576 | 0.172 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.489 | 0.634 | 0.552 | 0.245 | 0.764 | 0.778 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.533 | 0.695 | 0.783 | 0.507 | 0.393 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.203 | 0.337 | 0.000 | 0.000 | 0.000 | partial | - | - |
| policy-003 | Policy | think tank | dev | 1.000 | 0.778 | 0.875 | 0.472 | 0.690 | 0.625 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.786 | 0.778 | 0.909 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.707 | 0.828 | 0.716 | 0.773 | 0.760 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.584 | 0.313 | 0.320 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.433 | 0.604 | 0.815 | 0.410 | 0.300 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.367 | 0.186 | 0.143 | direct | - | - |
