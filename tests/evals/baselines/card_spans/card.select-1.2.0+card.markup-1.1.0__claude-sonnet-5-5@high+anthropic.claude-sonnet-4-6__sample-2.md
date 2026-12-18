# Card span evaluation

card.select 1.2.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-17, commit `dea5582d6195`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 66418 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 2 | 0 | 0.795 | 0.473 | 0.524 | 0.446 | 0.322 | 0.359 | 0.500 | 0.498 | 0.218 | 0.238 |
| dev | 20 | 2 | 0 | 0.725 | 0.434 | 0.485 | 0.412 | 0.319 | 0.291 | 0.550 | 0.529 | 0.214 | 0.223 |
| held-out | 10 | 0 | 0 | 0.936 | 0.552 | 0.603 | 0.512 | 0.329 | 0.501 | 0.400 | 0.442 | 0.228 | 0.271 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 2 | 0 | 0.756 | 0.336 | 0.465 | 0.430 | 0.283 | 0.358 | 0.500 | 0.544 | 0.213 | 0.218 |
| dev | 20 | 2 | 0 | 0.674 | 0.357 | 0.467 | 0.411 | 0.276 | 0.326 | 0.550 | 0.597 | 0.215 | 0.219 |
| held-out | 10 | 0 | 0 | 0.896 | 0.313 | 0.464 | 0.465 | 0.295 | 0.418 | 0.400 | 0.476 | 0.210 | 0.217 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.838 | 0.570 | 0.605 | 0.526 | 0.410 | 0.358 | 0.571 | 0.533 | 0.190 | 0.172 |
| LD | 9 | 1 | 0 | 0.818 | 0.482 | 0.525 | 0.419 | 0.279 | 0.348 | 0.222 | 0.465 | 0.252 | 0.227 |
| PF | 14 | 1 | 0 | 0.760 | 0.420 | 0.484 | 0.423 | 0.306 | 0.366 | 0.643 | 0.502 | 0.214 | 0.281 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.891 | 0.554 | 0.609 | 0.455 | 0.315 | 0.483 | 0.667 | 0.502 | 0.292 | 0.309 |
| think tank | 13 | 1 | 0 | 0.749 | 0.417 | 0.444 | 0.347 | 0.276 | 0.236 | 0.462 | 0.475 | 0.168 | 0.159 |
| government | 2 | 1 | 0 | 0.500 | 0.314 | 0.386 | 0.336 | 0.216 | 0.357 | 0.000 | 0.250 | 0.125 | 0.168 |
| journal | 2 | 0 | 0 | 0.500 | 0.063 | 0.111 | 0.320 | 0.086 | 0.195 | 0.500 | 0.410 | 0.146 | 0.133 |
| unknown | 7 | 0 | 0 | 0.968 | 0.672 | 0.759 | 0.688 | 0.513 | 0.529 | 0.571 | 0.618 | 0.300 | 0.373 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.773 | 0.638 | 0.630 | 0.552 | 0.484 | 0.393 | 0.800 | 0.633 | 0.208 | 0.202 |
| LD | 6 | 1 | 0 | 0.833 | 0.372 | 0.462 | 0.453 | 0.239 | 0.300 | 0.000 | 0.463 | 0.266 | 0.196 |
| PF | 9 | 1 | 0 | 0.626 | 0.363 | 0.419 | 0.308 | 0.280 | 0.222 | 0.778 | 0.511 | 0.178 | 0.255 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.996 | 0.463 | 0.621 | 0.546 | 0.266 | 0.382 | 0.500 | 0.491 | 0.294 | 0.214 |
| think tank | 9 | 1 | 0 | 0.638 | 0.406 | 0.401 | 0.326 | 0.292 | 0.205 | 0.556 | 0.531 | 0.181 | 0.164 |
| government | 1 | 1 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.955 | 0.635 | 0.721 | 0.626 | 0.538 | 0.509 | 0.600 | 0.663 | 0.310 | 0.422 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.400 | 0.542 | 0.461 | 0.227 | 0.273 | 0.000 | 0.282 | 0.145 | 0.097 |
| LD | 3 | 0 | 0 | 0.788 | 0.702 | 0.651 | 0.352 | 0.359 | 0.490 | 0.667 | 0.469 | 0.209 | 0.322 |
| PF | 5 | 0 | 0 | 0.999 | 0.523 | 0.599 | 0.629 | 0.352 | 0.596 | 0.400 | 0.490 | 0.270 | 0.321 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.681 | 0.734 | 0.586 | 0.272 | 0.414 | 0.633 | 1.000 | 0.525 | 0.289 | 0.452 |
| think tank | 4 | 0 | 0 | 1.000 | 0.443 | 0.539 | 0.396 | 0.240 | 0.328 | 0.250 | 0.363 | 0.128 | 0.145 |
| government | 1 | 0 | 0 | 1.000 | 0.628 | 0.772 | 0.672 | 0.433 | 0.714 | 0.000 | 0.499 | 0.249 | 0.336 |
| journal | 1 | 0 | 0 | 1.000 | 0.125 | 0.222 | 0.639 | 0.173 | 0.390 | 0.000 | 0.410 | 0.292 | 0.265 |
| unknown | 2 | 0 | 0 | 1.000 | 0.763 | 0.855 | 0.842 | 0.450 | 0.576 | 0.500 | 0.506 | 0.276 | 0.251 |

## Cards

30 cards (31 cases), 67 calls, 7 repairs, tokens 449894 in and 46058 out, cost 1.583131 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.785 | 0.133 | 0.244 | tangential | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.552 | 0.711 | 0.620 | 0.322 | 0.522 | partial | - | - |
| ld-007 | LD | think tank | held-out | 1.000 | 0.477 | 0.646 | 0.182 | 0.096 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | MODEL_OUTPUT_INVALID | - |
| ld-011 | LD | government | held-out | 1.000 | 0.628 | 0.772 | 0.672 | 0.433 | 0.714 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.513 | 0.665 | 0.688 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.200 | 0.549 | 0.267 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.390 | 0.561 | 0.462 | 0.227 | 0.264 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.335 | 0.089 | 0.083 | partial | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.469 | 0.638 | 0.345 | 0.279 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.810 | 0.328 | 0.471 | tangential | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.526 | 0.580 | 0.658 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.775 | 0.223 | 0.347 | 0.370 | 0.178 | 0.400 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.195 | 0.327 | 0.165 | 0.291 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.407 | 0.549 | 0.214 | direct | - | - |
| pf-014 | PF | think tank | held-out | 1.000 | 1.000 | 1.000 | 0.591 | 0.535 | 0.514 | partial | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.125 | 0.222 | 0.639 | 0.173 | 0.390 | partial | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.838 | 0.772 | 0.500 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.290 | 0.450 | 0.465 | 0.153 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | MODEL_OUTPUT_INVALID | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.762 | 0.447 | 0.607 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.203 | 0.337 | 0.000 | 0.000 | 0.000 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.364 | 0.570 | 0.500 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 0.597 | 0.748 | 0.922 | 0.453 | 0.545 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.707 | 0.828 | 0.628 | 0.726 | 0.760 | direct | - | - |
| policy-011 | Policy | news | dev | 0.985 | 0.622 | 0.762 | 0.638 | 0.362 | 0.360 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.783 | 0.349 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.445 | 1.000 | 0.616 | 0.348 | 0.413 | 0.143 | direct | - | - |
