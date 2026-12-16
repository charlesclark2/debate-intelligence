# Card span evaluation

card.select 1.1.0, card.markup 1.3.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort medium). card.markup on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `all`, mode `replay`, 2026-12-16, commit `b52086248875`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 60937 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.836 | 0.524 | 0.576 | 0.522 | 0.330 | 0.355 | 0.467 | 0.524 | 0.327 | 0.235 |
| dev | 20 | 0 | 0 | 0.811 | 0.510 | 0.561 | 0.482 | 0.330 | 0.355 | 0.450 | 0.546 | 0.334 | 0.232 |
| held-out | 10 | 0 | 0 | 0.885 | 0.550 | 0.608 | 0.602 | 0.329 | 0.355 | 0.500 | 0.485 | 0.310 | 0.242 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.805 | 0.350 | 0.488 | 0.480 | 0.259 | 0.326 | 0.467 | 0.478 | 0.289 | 0.185 |
| dev | 20 | 0 | 0 | 0.752 | 0.389 | 0.513 | 0.446 | 0.247 | 0.305 | 0.450 | 0.523 | 0.305 | 0.183 |
| held-out | 10 | 0 | 0 | 0.895 | 0.305 | 0.455 | 0.543 | 0.279 | 0.366 | 0.500 | 0.423 | 0.262 | 0.189 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.928 | 0.675 | 0.741 | 0.576 | 0.344 | 0.336 | 0.571 | 0.506 | 0.436 | 0.201 |
| LD | 9 | 0 | 0 | 0.883 | 0.491 | 0.552 | 0.560 | 0.228 | 0.246 | 0.222 | 0.469 | 0.365 | 0.169 |
| PF | 14 | 0 | 0 | 0.759 | 0.469 | 0.510 | 0.471 | 0.388 | 0.432 | 0.571 | 0.576 | 0.244 | 0.295 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.895 | 0.378 | 0.485 | 0.460 | 0.261 | 0.137 | 0.667 | 0.584 | 0.310 | 0.175 |
| think tank | 13 | 0 | 0 | 0.856 | 0.587 | 0.597 | 0.523 | 0.390 | 0.442 | 0.385 | 0.546 | 0.354 | 0.276 |
| government | 2 | 0 | 0 | 0.787 | 0.597 | 0.676 | 0.629 | 0.221 | 0.292 | 0.000 | 0.343 | 0.286 | 0.240 |
| journal | 2 | 0 | 0 | 0.500 | 0.063 | 0.111 | 0.432 | 0.072 | 0.122 | 0.500 | 0.344 | 0.110 | 0.061 |
| unknown | 7 | 0 | 0 | 0.857 | 0.643 | 0.720 | 0.569 | 0.380 | 0.446 | 0.571 | 0.508 | 0.365 | 0.258 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.900 | 0.704 | 0.769 | 0.591 | 0.352 | 0.275 | 0.600 | 0.466 | 0.444 | 0.189 |
| LD | 6 | 0 | 0 | 1.000 | 0.421 | 0.513 | 0.608 | 0.204 | 0.222 | 0.000 | 0.507 | 0.386 | 0.142 |
| PF | 9 | 0 | 0 | 0.636 | 0.463 | 0.476 | 0.338 | 0.402 | 0.504 | 0.667 | 0.637 | 0.228 | 0.327 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 1.000 | 0.298 | 0.441 | 0.499 | 0.162 | 0.184 | 0.500 | 0.562 | 0.345 | 0.124 |
| think tank | 9 | 0 | 0 | 0.803 | 0.607 | 0.596 | 0.501 | 0.445 | 0.480 | 0.333 | 0.584 | 0.383 | 0.303 |
| government | 1 | 0 | 0 | 0.999 | 0.824 | 0.903 | 0.768 | 0.177 | 0.083 | 0.000 | 0.191 | 0.275 | 0.148 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.800 | 0.547 | 0.636 | 0.475 | 0.356 | 0.358 | 0.600 | 0.534 | 0.320 | 0.233 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.601 | 0.669 | 0.537 | 0.324 | 0.488 | 0.500 | 0.608 | 0.418 | 0.230 |
| LD | 3 | 0 | 0 | 0.649 | 0.633 | 0.629 | 0.464 | 0.276 | 0.317 | 0.667 | 0.393 | 0.302 | 0.250 |
| PF | 5 | 0 | 0 | 0.981 | 0.480 | 0.571 | 0.710 | 0.363 | 0.318 | 0.400 | 0.491 | 0.270 | 0.244 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.685 | 0.538 | 0.572 | 0.381 | 0.459 | 0.067 | 1.000 | 0.629 | 0.256 | 0.252 |
| think tank | 4 | 0 | 0 | 0.976 | 0.542 | 0.599 | 0.572 | 0.268 | 0.327 | 0.500 | 0.461 | 0.269 | 0.194 |
| government | 1 | 0 | 0 | 0.575 | 0.370 | 0.450 | 0.491 | 0.265 | 0.500 | 0.000 | 0.494 | 0.297 | 0.332 |
| journal | 1 | 0 | 0 | 1.000 | 0.125 | 0.222 | 0.864 | 0.145 | 0.244 | 0.000 | 0.344 | 0.220 | 0.121 |
| unknown | 2 | 0 | 0 | 1.000 | 0.882 | 0.933 | 0.805 | 0.443 | 0.669 | 0.500 | 0.456 | 0.476 | 0.322 |

## Cards

30 cards (31 cases), 77 calls, 4 repairs, tokens 501373 in and 246556 out, cost 3.468306 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.682 | 0.084 | 0.111 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.264 | 0.417 | 0.435 | 0.154 | 0.217 | partial | - | - |
| ld-007 | LD | think tank | held-out | 1.000 | 1.000 | 1.000 | 0.585 | 0.214 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.999 | 0.824 | 0.903 | 0.768 | 0.177 | 0.083 | partial | - | - |
| ld-011 | LD | government | held-out | 0.575 | 0.370 | 0.450 | 0.491 | 0.265 | 0.500 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.693 | 0.616 | 0.688 | partial | - | - |
| ld-015 | LD | news | held-out | 0.372 | 0.528 | 0.437 | 0.316 | 0.347 | 0.133 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.147 | 0.256 | 0.499 | 0.088 | 0.094 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.574 | 0.103 | 0.139 | partial | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.548 | 0.708 | 0.447 | 0.571 | 0.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 1.000 | 0.214 | 0.294 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.739 | 0.485 | 0.658 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.430 | 0.602 | 0.462 | 0.331 | 0.500 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.400 | 0.571 | 0.318 | 0.894 | 0.500 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.860 | 0.982 | 0.917 | 0.386 | 0.683 | 0.786 | partial | - | - |
| pf-014 | PF | think tank | held-out | 0.905 | 0.871 | 0.888 | 0.618 | 0.584 | 0.622 | partial | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.125 | 0.222 | 0.864 | 0.145 | 0.244 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.247 | 0.397 | 0.610 | 0.165 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.315 | 0.874 | 0.463 | 0.208 | 0.447 | 0.700 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.549 | 0.634 | 0.589 | 0.319 | 0.616 | 0.889 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.763 | 0.866 | 0.622 | 0.299 | 0.429 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.203 | 0.337 | 0.085 | 0.061 | 0.067 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.499 | 0.683 | 0.577 | 0.474 | 0.338 | 0.250 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.989 | 0.587 | 0.909 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.707 | 0.828 | 0.747 | 0.389 | 0.400 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.452 | 0.241 | 0.240 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.597 | 0.748 | 0.473 | 0.441 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.809 | 0.352 | 0.286 | partial | - | - |
