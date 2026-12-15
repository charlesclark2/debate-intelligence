# Card span evaluation

card.select 1.3.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-15, commit `b1fe944d3d8a`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 85593 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.777 | 0.671 | 0.636 | 0.413 | 0.356 | 0.436 | 0.533 | 0.457 | 0.201 | 0.294 |
| dev | 20 | 0 | 0 | 0.765 | 0.674 | 0.642 | 0.393 | 0.341 | 0.362 | 0.550 | 0.438 | 0.204 | 0.260 |
| held-out | 10 | 0 | 0 | 0.801 | 0.666 | 0.625 | 0.453 | 0.385 | 0.593 | 0.500 | 0.493 | 0.192 | 0.366 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.747 | 0.455 | 0.566 | 0.402 | 0.303 | 0.398 | 0.533 | 0.448 | 0.188 | 0.257 |
| dev | 20 | 0 | 0 | 0.723 | 0.527 | 0.609 | 0.378 | 0.283 | 0.353 | 0.550 | 0.452 | 0.188 | 0.248 |
| held-out | 10 | 0 | 0 | 0.789 | 0.375 | 0.508 | 0.444 | 0.337 | 0.485 | 0.500 | 0.443 | 0.187 | 0.277 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.794 | 0.826 | 0.742 | 0.468 | 0.448 | 0.490 | 0.571 | 0.496 | 0.242 | 0.272 |
| LD | 9 | 0 | 0 | 0.746 | 0.662 | 0.608 | 0.393 | 0.308 | 0.451 | 0.222 | 0.435 | 0.246 | 0.290 |
| PF | 14 | 0 | 0 | 0.788 | 0.600 | 0.601 | 0.399 | 0.340 | 0.398 | 0.714 | 0.450 | 0.150 | 0.308 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.856 | 0.652 | 0.686 | 0.450 | 0.326 | 0.502 | 0.667 | 0.423 | 0.223 | 0.325 |
| think tank | 13 | 0 | 0 | 0.822 | 0.669 | 0.631 | 0.387 | 0.348 | 0.385 | 0.538 | 0.465 | 0.203 | 0.286 |
| government | 2 | 0 | 0 | 0.583 | 0.814 | 0.679 | 0.338 | 0.383 | 0.589 | 0.000 | 0.399 | 0.133 | 0.336 |
| journal | 2 | 0 | 0 | 0.500 | 0.063 | 0.111 | 0.388 | 0.130 | 0.195 | 0.500 | 0.616 | 0.073 | 0.091 |
| unknown | 7 | 0 | 0 | 0.760 | 0.825 | 0.741 | 0.458 | 0.452 | 0.502 | 0.571 | 0.463 | 0.235 | 0.330 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.821 | 0.898 | 0.825 | 0.544 | 0.478 | 0.487 | 0.800 | 0.492 | 0.299 | 0.304 |
| LD | 6 | 0 | 0 | 0.858 | 0.577 | 0.598 | 0.433 | 0.301 | 0.419 | 0.000 | 0.487 | 0.256 | 0.263 |
| PF | 9 | 0 | 0 | 0.671 | 0.614 | 0.569 | 0.283 | 0.292 | 0.240 | 0.778 | 0.367 | 0.107 | 0.229 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.951 | 0.614 | 0.722 | 0.538 | 0.228 | 0.281 | 0.500 | 0.327 | 0.185 | 0.146 |
| think tank | 9 | 0 | 0 | 0.769 | 0.686 | 0.613 | 0.372 | 0.343 | 0.324 | 0.556 | 0.456 | 0.213 | 0.265 |
| government | 1 | 0 | 0 | 0.706 | 1.000 | 0.828 | 0.379 | 0.560 | 0.750 | 0.000 | 0.560 | 0.137 | 0.444 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.773 | 0.770 | 0.720 | 0.398 | 0.453 | 0.472 | 0.600 | 0.469 | 0.256 | 0.334 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 0.727 | 0.644 | 0.536 | 0.277 | 0.371 | 0.497 | 0.000 | 0.507 | 0.099 | 0.192 |
| LD | 3 | 0 | 0 | 0.520 | 0.832 | 0.627 | 0.314 | 0.322 | 0.548 | 0.667 | 0.333 | 0.218 | 0.369 |
| PF | 5 | 0 | 0 | 0.999 | 0.575 | 0.659 | 0.606 | 0.428 | 0.650 | 0.600 | 0.583 | 0.220 | 0.434 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.665 | 0.730 | 0.612 | 0.275 | 0.522 | 0.833 | 1.000 | 0.615 | 0.281 | 0.594 |
| think tank | 4 | 0 | 0 | 0.941 | 0.629 | 0.672 | 0.422 | 0.360 | 0.566 | 0.500 | 0.487 | 0.176 | 0.351 |
| government | 1 | 0 | 0 | 0.459 | 0.628 | 0.531 | 0.297 | 0.206 | 0.429 | 0.000 | 0.238 | 0.128 | 0.228 |
| journal | 1 | 0 | 0 | 1.000 | 0.125 | 0.222 | 0.776 | 0.259 | 0.390 | 0.000 | 0.616 | 0.146 | 0.182 |
| unknown | 2 | 0 | 0 | 0.727 | 0.964 | 0.794 | 0.608 | 0.449 | 0.578 | 0.500 | 0.449 | 0.183 | 0.320 |

## Cards

30 cards (31 cases), 66 calls, 6 repairs, tokens 458247 in and 47590 out, cost 1.617625 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.173 | 0.294 | 0.737 | 0.090 | 0.178 | partial | - | - |
| ld-006 | LD | news | dev | 0.814 | 0.552 | 0.658 | 0.268 | 0.141 | 0.174 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.770 | 1.000 | 0.870 | 0.410 | 0.206 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.706 | 1.000 | 0.828 | 0.379 | 0.560 | 0.750 | partial | - | - |
| ld-011 | LD | government | held-out | 0.459 | 0.628 | 0.531 | 0.297 | 0.206 | 0.429 | partial | - | - |
| ld-013 | LD | unknown | dev | 0.629 | 1.000 | 0.772 | 0.401 | 0.635 | 0.750 | partial | - | - |
| ld-015 | LD | news | held-out | 0.333 | 0.869 | 0.481 | 0.234 | 0.554 | 0.667 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.528 | 0.691 | 0.391 | 0.172 | 0.189 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.209 | 0.346 | 0.422 | 0.208 | 0.472 | partial | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.591 | 0.742 | 0.315 | 0.489 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.228 | 0.372 | 0.540 | 0.593 | 1.000 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.565 | 0.350 | 0.395 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.861 | 0.403 | 0.549 | 0.009 | 0.009 | 0.100 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.459 | 0.629 | 0.060 | 0.084 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.222 | 0.247 | 0.143 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.994 | 1.000 | 0.997 | 0.580 | 0.458 | 0.432 | direct | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.125 | 0.222 | 0.776 | 0.259 | 0.390 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.492 | 0.956 | 0.650 | 0.327 | 0.584 | 0.250 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.375 | 0.545 | 0.817 | 0.172 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.298 | 1.000 | 0.459 | 0.315 | 0.547 | 0.700 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.526 | 0.735 | 0.613 | 0.236 | 0.634 | 0.333 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.820 | 0.338 | 0.429 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.289 | 0.448 | 0.158 | 0.183 | 0.267 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.788 | 1.000 | 0.881 | 0.452 | 0.746 | 0.625 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 0.453 | 1.000 | 0.624 | 0.396 | 0.559 | 0.727 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.659 | 0.656 | 0.760 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.675 | 0.426 | 0.480 | direct | - | - |
| policy-014 | Policy | unknown | dev | 0.884 | 0.490 | 0.631 | 0.597 | 0.382 | 0.500 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.445 | 1.000 | 0.616 | 0.338 | 0.181 | 0.071 | direct | - | - |
