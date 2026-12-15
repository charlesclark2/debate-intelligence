# Card span evaluation

card.select 1.3.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `all`, mode `replay`, 2026-12-15, commit `b1fe944d3d8a`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 89091 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.770 | 0.601 | 0.598 | 0.426 | 0.344 | 0.392 | 0.533 | 0.506 | 0.188 | 0.237 |
| dev | 20 | 0 | 0 | 0.768 | 0.603 | 0.611 | 0.404 | 0.338 | 0.348 | 0.550 | 0.487 | 0.184 | 0.218 |
| held-out | 10 | 0 | 0 | 0.774 | 0.598 | 0.571 | 0.470 | 0.356 | 0.484 | 0.500 | 0.545 | 0.197 | 0.276 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.642 | 0.407 | 0.498 | 0.327 | 0.284 | 0.363 | 0.533 | 0.471 | 0.155 | 0.218 |
| dev | 20 | 0 | 0 | 0.660 | 0.489 | 0.562 | 0.346 | 0.275 | 0.345 | 0.550 | 0.475 | 0.162 | 0.210 |
| held-out | 10 | 0 | 0 | 0.612 | 0.315 | 0.416 | 0.300 | 0.300 | 0.397 | 0.500 | 0.465 | 0.143 | 0.234 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.859 | 0.749 | 0.738 | 0.568 | 0.439 | 0.458 | 0.714 | 0.552 | 0.289 | 0.293 |
| LD | 9 | 0 | 0 | 0.779 | 0.586 | 0.579 | 0.371 | 0.275 | 0.331 | 0.222 | 0.447 | 0.182 | 0.151 |
| PF | 14 | 0 | 0 | 0.720 | 0.536 | 0.540 | 0.390 | 0.342 | 0.394 | 0.643 | 0.519 | 0.138 | 0.259 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.827 | 0.657 | 0.668 | 0.433 | 0.353 | 0.458 | 0.667 | 0.467 | 0.207 | 0.321 |
| think tank | 13 | 0 | 0 | 0.788 | 0.630 | 0.580 | 0.400 | 0.391 | 0.376 | 0.538 | 0.561 | 0.191 | 0.255 |
| government | 2 | 0 | 0 | 0.496 | 0.500 | 0.498 | 0.284 | 0.134 | 0.292 | 0.000 | 0.268 | 0.000 | 0.000 |
| journal | 2 | 0 | 0 | 0.500 | 0.047 | 0.085 | 0.412 | 0.089 | 0.195 | 0.500 | 0.493 | 0.104 | 0.104 |
| unknown | 7 | 0 | 0 | 0.845 | 0.686 | 0.747 | 0.511 | 0.383 | 0.456 | 0.571 | 0.470 | 0.248 | 0.251 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.803 | 0.795 | 0.748 | 0.586 | 0.453 | 0.443 | 0.800 | 0.521 | 0.331 | 0.339 |
| LD | 6 | 0 | 0 | 0.968 | 0.546 | 0.626 | 0.462 | 0.280 | 0.386 | 0.000 | 0.464 | 0.201 | 0.136 |
| PF | 9 | 0 | 0 | 0.616 | 0.534 | 0.525 | 0.263 | 0.314 | 0.261 | 0.778 | 0.483 | 0.079 | 0.206 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.951 | 0.588 | 0.699 | 0.549 | 0.264 | 0.319 | 0.500 | 0.372 | 0.195 | 0.203 |
| think tank | 9 | 0 | 0 | 0.740 | 0.647 | 0.575 | 0.354 | 0.405 | 0.338 | 0.556 | 0.563 | 0.182 | 0.252 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.569 | 0.268 | 0.583 | 0.000 | 0.268 | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.782 | 0.575 | 0.653 | 0.424 | 0.360 | 0.407 | 0.600 | 0.485 | 0.254 | 0.255 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.634 | 0.712 | 0.523 | 0.403 | 0.497 | 0.500 | 0.630 | 0.186 | 0.181 |
| LD | 3 | 0 | 0 | 0.403 | 0.667 | 0.483 | 0.189 | 0.263 | 0.167 | 0.667 | 0.395 | 0.122 | 0.196 |
| PF | 5 | 0 | 0 | 0.907 | 0.541 | 0.567 | 0.617 | 0.392 | 0.605 | 0.400 | 0.571 | 0.232 | 0.345 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.578 | 0.795 | 0.605 | 0.200 | 0.531 | 0.667 | 1.000 | 0.656 | 0.225 | 0.498 |
| think tank | 4 | 0 | 0 | 0.897 | 0.591 | 0.591 | 0.504 | 0.359 | 0.491 | 0.500 | 0.555 | 0.217 | 0.264 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 1.000 | 0.093 | 0.171 | 0.824 | 0.178 | 0.390 | 0.000 | 0.493 | 0.208 | 0.209 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.730 | 0.440 | 0.578 | 0.500 | 0.440 | 0.234 | 0.241 |

## Cards

30 cards (31 cases), 67 calls, 7 repairs, tokens 462768 in and 40083 out, cost 1.5749630000000001 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.660 | 0.107 | 0.200 | partial | - | - |
| ld-006 | LD | news | dev | 0.814 | 0.552 | 0.658 | 0.342 | 0.277 | 0.348 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.844 | 1.000 | 0.916 | 0.437 | 0.384 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.569 | 0.268 | 0.583 | partial | - | - |
| ld-011 | LD | government | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.555 | 0.816 | 0.875 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.131 | 0.406 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.432 | 0.603 | 0.327 | 0.126 | 0.170 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.321 | 0.088 | 0.139 | partial | - | - |
| pf-001 | PF | news | held-out | 0.791 | 0.591 | 0.676 | 0.269 | 0.657 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.822 | 0.473 | 0.882 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.605 | 0.478 | 0.500 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.913 | 0.677 | 0.777 | 0.011 | 0.009 | 0.100 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.549 | 0.709 | 0.052 | 0.201 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.320 | 0.410 | 0.357 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.743 | 1.000 | 0.852 | 0.569 | 0.349 | 0.324 | partial | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.093 | 0.171 | 0.824 | 0.178 | 0.390 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.370 | 0.540 | 0.841 | 0.203 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.315 | 0.874 | 0.463 | 0.306 | 0.822 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.459 | 0.735 | 0.565 | 0.234 | 0.698 | 0.333 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.602 | 0.302 | 0.429 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.268 | 0.423 | 0.188 | 0.228 | 0.267 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.630 | 0.778 | 0.696 | 0.365 | 0.627 | 0.500 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.858 | 0.578 | 0.727 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.707 | 0.828 | 0.635 | 0.616 | 0.760 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.686 | 0.449 | 0.440 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.490 | 0.658 | 0.916 | 0.360 | 0.300 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.325 | 0.211 | 0.214 | partial | - | - |
