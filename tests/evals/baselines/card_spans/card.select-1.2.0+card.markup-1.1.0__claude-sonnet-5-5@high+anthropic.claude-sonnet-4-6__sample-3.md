# Card span evaluation

card.select 1.2.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-17, commit `dea5582d6195`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 64694 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.877 | 0.579 | 0.619 | 0.496 | 0.389 | 0.431 | 0.433 | 0.549 | 0.241 | 0.284 |
| dev | 20 | 0 | 0 | 0.857 | 0.569 | 0.618 | 0.492 | 0.415 | 0.416 | 0.500 | 0.609 | 0.255 | 0.275 |
| held-out | 10 | 0 | 0 | 0.916 | 0.601 | 0.623 | 0.502 | 0.337 | 0.461 | 0.300 | 0.436 | 0.212 | 0.304 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.817 | 0.376 | 0.515 | 0.471 | 0.322 | 0.377 | 0.433 | 0.528 | 0.209 | 0.235 |
| dev | 20 | 0 | 0 | 0.782 | 0.426 | 0.551 | 0.471 | 0.339 | 0.385 | 0.500 | 0.603 | 0.208 | 0.231 |
| held-out | 10 | 0 | 0 | 0.874 | 0.320 | 0.468 | 0.472 | 0.291 | 0.361 | 0.300 | 0.421 | 0.211 | 0.242 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.874 | 0.559 | 0.620 | 0.512 | 0.409 | 0.389 | 0.429 | 0.549 | 0.282 | 0.212 |
| LD | 9 | 0 | 0 | 0.913 | 0.643 | 0.654 | 0.499 | 0.381 | 0.448 | 0.222 | 0.544 | 0.282 | 0.244 |
| PF | 14 | 0 | 0 | 0.855 | 0.549 | 0.597 | 0.485 | 0.384 | 0.442 | 0.571 | 0.552 | 0.194 | 0.348 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.891 | 0.568 | 0.625 | 0.499 | 0.351 | 0.454 | 0.500 | 0.537 | 0.266 | 0.329 |
| think tank | 13 | 0 | 0 | 0.860 | 0.587 | 0.591 | 0.425 | 0.379 | 0.382 | 0.385 | 0.530 | 0.171 | 0.249 |
| government | 2 | 0 | 0 | 0.996 | 0.814 | 0.884 | 0.653 | 0.627 | 0.810 | 0.000 | 0.663 | 0.223 | 0.359 |
| journal | 2 | 0 | 0 | 0.500 | 0.047 | 0.085 | 0.353 | 0.089 | 0.195 | 0.500 | 0.493 | 0.136 | 0.167 |
| unknown | 7 | 0 | 0 | 0.968 | 0.661 | 0.745 | 0.619 | 0.459 | 0.457 | 0.571 | 0.570 | 0.378 | 0.323 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.823 | 0.622 | 0.651 | 0.568 | 0.479 | 0.435 | 0.600 | 0.653 | 0.344 | 0.258 |
| LD | 6 | 0 | 0 | 0.999 | 0.526 | 0.609 | 0.543 | 0.359 | 0.411 | 0.000 | 0.592 | 0.302 | 0.204 |
| PF | 9 | 0 | 0 | 0.781 | 0.567 | 0.605 | 0.417 | 0.416 | 0.408 | 0.778 | 0.593 | 0.163 | 0.338 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.996 | 0.484 | 0.645 | 0.597 | 0.266 | 0.311 | 0.500 | 0.461 | 0.265 | 0.192 |
| think tank | 9 | 0 | 0 | 0.820 | 0.593 | 0.586 | 0.435 | 0.455 | 0.431 | 0.444 | 0.657 | 0.188 | 0.289 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.622 | 0.779 | 0.833 | 0.000 | 0.779 | 0.166 | 0.237 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.955 | 0.620 | 0.701 | 0.585 | 0.473 | 0.452 | 0.600 | 0.606 | 0.436 | 0.362 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.400 | 0.542 | 0.374 | 0.233 | 0.273 | 0.000 | 0.290 | 0.127 | 0.097 |
| LD | 3 | 0 | 0 | 0.741 | 0.876 | 0.743 | 0.412 | 0.425 | 0.560 | 0.667 | 0.449 | 0.219 | 0.363 |
| PF | 5 | 0 | 0 | 0.988 | 0.517 | 0.583 | 0.607 | 0.327 | 0.497 | 0.200 | 0.486 | 0.244 | 0.363 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.681 | 0.734 | 0.586 | 0.303 | 0.520 | 0.667 | 0.500 | 0.690 | 0.267 | 0.534 |
| think tank | 4 | 0 | 0 | 0.950 | 0.574 | 0.601 | 0.404 | 0.209 | 0.233 | 0.250 | 0.243 | 0.119 | 0.132 |
| government | 1 | 0 | 0 | 1.000 | 0.628 | 0.772 | 0.684 | 0.475 | 0.786 | 0.000 | 0.548 | 0.281 | 0.481 |
| journal | 1 | 0 | 0 | 1.000 | 0.093 | 0.171 | 0.706 | 0.178 | 0.390 | 0.000 | 0.493 | 0.272 | 0.335 |
| unknown | 2 | 0 | 0 | 1.000 | 0.763 | 0.855 | 0.705 | 0.424 | 0.469 | 0.500 | 0.481 | 0.233 | 0.227 |

## Cards

30 cards (31 cases), 68 calls, 8 repairs, tokens 452428 in and 58928 out, cost 1.775653 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.108 | 0.194 | 0.734 | 0.119 | 0.222 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.552 | 0.711 | 0.641 | 0.291 | 0.348 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.858 | 1.000 | 0.924 | 0.306 | 0.189 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.622 | 0.779 | 0.833 | partial | - | - |
| ld-011 | LD | government | held-out | 1.000 | 0.628 | 0.772 | 0.684 | 0.475 | 0.786 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.536 | 0.658 | 0.750 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.247 | 0.610 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.390 | 0.561 | 0.372 | 0.215 | 0.226 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.350 | 0.093 | 0.083 | partial | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.469 | 0.638 | 0.359 | 0.429 | 1.000 | partial | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.767 | 0.199 | 0.294 | tangential | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.527 | 0.545 | 0.632 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.775 | 0.223 | 0.347 | 0.173 | 0.106 | 0.300 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.344 | 0.512 | 0.130 | 0.307 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.496 | 0.558 | 0.286 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.942 | 1.000 | 0.970 | 0.542 | 0.447 | 0.405 | partial | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.093 | 0.171 | 0.706 | 0.178 | 0.390 | partial | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.796 | 0.584 | 0.250 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.375 | 0.545 | 0.859 | 0.234 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.392 | 0.874 | 0.541 | 0.300 | 0.516 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.473 | 0.898 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.662 | 0.381 | 0.393 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.203 | 0.337 | 0.000 | 0.000 | 0.000 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.390 | 0.607 | 0.500 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 0.597 | 0.748 | 0.748 | 0.466 | 0.545 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.707 | 0.828 | 0.628 | 0.728 | 0.760 | direct | - | - |
| policy-011 | Policy | news | dev | 0.985 | 0.622 | 0.762 | 0.516 | 0.326 | 0.360 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.214 | 0.352 | 0.789 | 0.287 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.694 | 1.000 | 0.820 | 0.514 | 0.449 | 0.357 | partial | - | - |
