# Card span evaluation

card.select 1.2.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-15, commit `b1fe944d3d8a`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 65703 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.874 | 0.593 | 0.626 | 0.478 | 0.360 | 0.435 | 0.533 | 0.520 | 0.245 | 0.287 |
| dev | 20 | 0 | 0 | 0.844 | 0.571 | 0.609 | 0.452 | 0.366 | 0.414 | 0.550 | 0.562 | 0.248 | 0.293 |
| held-out | 10 | 0 | 0 | 0.933 | 0.637 | 0.658 | 0.528 | 0.349 | 0.480 | 0.500 | 0.439 | 0.240 | 0.274 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.814 | 0.381 | 0.519 | 0.465 | 0.290 | 0.370 | 0.533 | 0.475 | 0.204 | 0.214 |
| dev | 20 | 0 | 0 | 0.757 | 0.431 | 0.549 | 0.442 | 0.282 | 0.358 | 0.550 | 0.504 | 0.202 | 0.212 |
| held-out | 10 | 0 | 0 | 0.917 | 0.324 | 0.479 | 0.507 | 0.303 | 0.392 | 0.500 | 0.434 | 0.208 | 0.219 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.838 | 0.616 | 0.627 | 0.435 | 0.301 | 0.309 | 0.571 | 0.419 | 0.210 | 0.151 |
| LD | 9 | 0 | 0 | 0.925 | 0.641 | 0.664 | 0.514 | 0.369 | 0.414 | 0.222 | 0.573 | 0.342 | 0.270 |
| PF | 14 | 0 | 0 | 0.859 | 0.550 | 0.600 | 0.475 | 0.384 | 0.516 | 0.714 | 0.537 | 0.205 | 0.371 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.910 | 0.570 | 0.647 | 0.412 | 0.261 | 0.425 | 0.667 | 0.379 | 0.278 | 0.261 |
| think tank | 13 | 0 | 0 | 0.846 | 0.586 | 0.576 | 0.406 | 0.353 | 0.406 | 0.538 | 0.534 | 0.207 | 0.242 |
| government | 2 | 0 | 0 | 0.996 | 0.814 | 0.884 | 0.641 | 0.562 | 0.708 | 0.000 | 0.591 | 0.245 | 0.484 |
| journal | 2 | 0 | 0 | 0.500 | 0.047 | 0.085 | 0.311 | 0.079 | 0.195 | 0.500 | 0.436 | 0.094 | 0.088 |
| unknown | 7 | 0 | 0 | 0.968 | 0.718 | 0.781 | 0.668 | 0.482 | 0.483 | 0.571 | 0.605 | 0.330 | 0.384 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.773 | 0.622 | 0.610 | 0.477 | 0.326 | 0.324 | 0.800 | 0.491 | 0.221 | 0.146 |
| LD | 6 | 0 | 0 | 0.999 | 0.524 | 0.606 | 0.534 | 0.352 | 0.425 | 0.000 | 0.648 | 0.378 | 0.266 |
| PF | 9 | 0 | 0 | 0.781 | 0.574 | 0.611 | 0.384 | 0.397 | 0.463 | 0.778 | 0.542 | 0.167 | 0.406 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.996 | 0.499 | 0.659 | 0.445 | 0.166 | 0.286 | 0.500 | 0.278 | 0.215 | 0.133 |
| think tank | 9 | 0 | 0 | 0.793 | 0.591 | 0.561 | 0.375 | 0.371 | 0.409 | 0.556 | 0.599 | 0.229 | 0.264 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.607 | 0.744 | 0.917 | 0.000 | 0.744 | 0.295 | 0.740 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.955 | 0.620 | 0.701 | 0.655 | 0.513 | 0.482 | 0.600 | 0.686 | 0.340 | 0.411 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.601 | 0.669 | 0.332 | 0.238 | 0.273 | 0.000 | 0.238 | 0.181 | 0.163 |
| LD | 3 | 0 | 0 | 0.778 | 0.876 | 0.780 | 0.472 | 0.403 | 0.383 | 0.667 | 0.423 | 0.235 | 0.281 |
| PF | 5 | 0 | 0 | 0.999 | 0.508 | 0.580 | 0.640 | 0.360 | 0.602 | 0.600 | 0.529 | 0.266 | 0.316 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.737 | 0.713 | 0.621 | 0.347 | 0.450 | 0.633 | 1.000 | 0.582 | 0.372 | 0.453 |
| think tank | 4 | 0 | 0 | 0.964 | 0.574 | 0.608 | 0.474 | 0.312 | 0.397 | 0.500 | 0.387 | 0.141 | 0.174 |
| government | 1 | 0 | 0 | 1.000 | 0.628 | 0.772 | 0.674 | 0.379 | 0.500 | 0.000 | 0.437 | 0.195 | 0.228 |
| journal | 1 | 0 | 0 | 1.000 | 0.093 | 0.171 | 0.623 | 0.157 | 0.390 | 0.000 | 0.436 | 0.188 | 0.175 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.699 | 0.402 | 0.487 | 0.500 | 0.402 | 0.306 | 0.318 |

## Cards

30 cards (31 cases), 65 calls, 5 repairs, tokens 441402 in and 59017 out, cost 1.750555 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.096 | 0.176 | 0.770 | 0.162 | 0.244 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.552 | 0.711 | 0.519 | 0.213 | 0.348 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.858 | 1.000 | 0.924 | 0.348 | 0.263 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.607 | 0.744 | 0.917 | partial | - | - |
| ld-011 | LD | government | held-out | 1.000 | 0.628 | 0.772 | 0.674 | 0.379 | 0.500 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.632 | 0.724 | 0.750 | partial | - | - |
| ld-015 | LD | news | held-out | 0.476 | 1.000 | 0.645 | 0.393 | 0.568 | 0.267 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.390 | 0.561 | 0.339 | 0.135 | 0.151 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.338 | 0.131 | 0.139 | partial | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.426 | 0.597 | 0.300 | 0.332 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.809 | 0.433 | 0.706 | tangential | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.588 | 0.471 | 0.500 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.775 | 0.223 | 0.347 | 0.378 | 0.246 | 0.400 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.344 | 0.512 | 0.069 | 0.084 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.334 | 0.378 | 0.500 | direct | - | - |
| pf-014 | PF | think tank | held-out | 1.000 | 1.000 | 1.000 | 0.737 | 0.551 | 0.486 | direct | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.093 | 0.171 | 0.623 | 0.157 | 0.390 | partial | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.863 | 0.827 | 0.500 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.432 | 0.603 | 0.484 | 0.062 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.392 | 0.874 | 0.541 | 0.234 | 0.510 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.505 | 1.000 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.734 | 0.328 | 0.429 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.203 | 0.337 | 0.000 | 0.000 | 0.000 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.370 | 0.547 | 0.500 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.664 | 0.477 | 0.545 | tangential | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.707 | 0.828 | 0.602 | 0.449 | 0.560 | direct | - | - |
| policy-011 | Policy | news | dev | 0.985 | 0.622 | 0.762 | 0.438 | 0.254 | 0.360 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.214 | 0.352 | 0.803 | 0.320 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.445 | 1.000 | 0.616 | 0.171 | 0.058 | 0.000 | direct | - | - |
