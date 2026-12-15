# Card span evaluation

card.select 1.2.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `all`, mode `replay`, 2026-12-15, commit `b1fe944d3d8a`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 73245 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.769 | 0.507 | 0.533 | 0.414 | 0.294 | 0.350 | 0.500 | 0.495 | 0.218 | 0.251 |
| dev | 20 | 0 | 0 | 0.748 | 0.507 | 0.539 | 0.406 | 0.310 | 0.341 | 0.550 | 0.539 | 0.228 | 0.249 |
| held-out | 10 | 0 | 0 | 0.810 | 0.509 | 0.523 | 0.428 | 0.261 | 0.370 | 0.400 | 0.414 | 0.196 | 0.254 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.705 | 0.368 | 0.483 | 0.382 | 0.268 | 0.340 | 0.500 | 0.493 | 0.180 | 0.214 |
| dev | 20 | 0 | 0 | 0.695 | 0.447 | 0.544 | 0.391 | 0.286 | 0.358 | 0.550 | 0.520 | 0.185 | 0.222 |
| held-out | 10 | 0 | 0 | 0.725 | 0.279 | 0.403 | 0.365 | 0.237 | 0.304 | 0.400 | 0.445 | 0.168 | 0.196 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.827 | 0.614 | 0.619 | 0.464 | 0.315 | 0.305 | 0.571 | 0.425 | 0.279 | 0.191 |
| LD | 9 | 0 | 0 | 0.817 | 0.569 | 0.603 | 0.423 | 0.295 | 0.379 | 0.333 | 0.498 | 0.238 | 0.223 |
| PF | 14 | 0 | 0 | 0.708 | 0.414 | 0.446 | 0.382 | 0.283 | 0.357 | 0.571 | 0.538 | 0.172 | 0.300 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.894 | 0.576 | 0.633 | 0.451 | 0.319 | 0.431 | 0.833 | 0.491 | 0.252 | 0.259 |
| think tank | 13 | 0 | 0 | 0.747 | 0.507 | 0.492 | 0.372 | 0.297 | 0.312 | 0.385 | 0.495 | 0.178 | 0.253 |
| government | 2 | 0 | 0 | 0.496 | 0.500 | 0.498 | 0.271 | 0.225 | 0.333 | 0.000 | 0.450 | 0.122 | 0.189 |
| journal | 2 | 0 | 0 | 0.500 | 0.063 | 0.111 | 0.335 | 0.114 | 0.195 | 0.500 | 0.543 | 0.065 | 0.091 |
| unknown | 7 | 0 | 0 | 0.857 | 0.577 | 0.655 | 0.522 | 0.338 | 0.405 | 0.571 | 0.500 | 0.333 | 0.304 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.758 | 0.620 | 0.599 | 0.506 | 0.397 | 0.372 | 0.800 | 0.550 | 0.350 | 0.237 |
| LD | 6 | 0 | 0 | 0.999 | 0.608 | 0.707 | 0.540 | 0.326 | 0.449 | 0.167 | 0.507 | 0.285 | 0.263 |
| PF | 9 | 0 | 0 | 0.575 | 0.376 | 0.393 | 0.262 | 0.252 | 0.239 | 0.667 | 0.561 | 0.109 | 0.246 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 1.000 | 0.507 | 0.667 | 0.498 | 0.242 | 0.274 | 0.750 | 0.435 | 0.217 | 0.153 |
| think tank | 9 | 0 | 0 | 0.663 | 0.536 | 0.488 | 0.369 | 0.332 | 0.312 | 0.444 | 0.571 | 0.175 | 0.251 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.543 | 0.450 | 0.667 | 0.000 | 0.450 | 0.243 | 0.379 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.800 | 0.456 | 0.543 | 0.454 | 0.360 | 0.434 | 0.600 | 0.599 | 0.371 | 0.327 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.601 | 0.669 | 0.360 | 0.111 | 0.136 | 0.000 | 0.111 | 0.102 | 0.077 |
| LD | 3 | 0 | 0 | 0.455 | 0.492 | 0.393 | 0.189 | 0.233 | 0.167 | 0.667 | 0.473 | 0.100 | 0.104 |
| PF | 5 | 0 | 0 | 0.948 | 0.482 | 0.542 | 0.599 | 0.338 | 0.545 | 0.400 | 0.511 | 0.273 | 0.385 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.681 | 0.713 | 0.566 | 0.358 | 0.471 | 0.667 | 1.000 | 0.603 | 0.304 | 0.418 |
| think tank | 4 | 0 | 0 | 0.936 | 0.443 | 0.502 | 0.378 | 0.217 | 0.313 | 0.250 | 0.343 | 0.184 | 0.259 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 1.000 | 0.125 | 0.222 | 0.669 | 0.228 | 0.390 | 0.000 | 0.543 | 0.130 | 0.182 |
| unknown | 2 | 0 | 0 | 1.000 | 0.882 | 0.933 | 0.691 | 0.285 | 0.333 | 0.500 | 0.301 | 0.239 | 0.245 |

## Cards

30 cards (31 cases), 64 calls, 4 repairs, tokens 466656 in and 32736 out, cost 1.457692 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.797 | 0.143 | 0.267 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.552 | 0.711 | 0.501 | 0.214 | 0.348 | partial | - | - |
| ld-007 | LD | think tank | held-out | 1.000 | 0.477 | 0.646 | 0.156 | 0.089 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.543 | 0.450 | 0.667 | partial | - | - |
| ld-011 | LD | government | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.555 | 0.711 | 0.812 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.412 | 0.610 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.599 | 0.749 | 0.410 | 0.126 | 0.075 | direct | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.314 | 0.478 | 0.435 | 0.309 | 0.528 | partial | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.426 | 0.597 | 0.303 | 0.332 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.783 | 0.368 | 0.588 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.615 | 0.463 | 0.500 | partial | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.279 | 0.437 | 0.320 | 0.246 | 0.400 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.285 | 0.444 | 0.051 | 0.156 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.417 | 0.355 | 0.214 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.743 | 1.000 | 0.852 | 0.574 | 0.411 | 0.351 | partial | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.125 | 0.222 | 0.669 | 0.228 | 0.390 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.347 | 0.515 | 0.591 | 0.226 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.315 | 0.874 | 0.463 | 0.361 | 0.822 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.763 | 0.866 | 0.663 | 0.348 | 0.393 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.203 | 0.337 | 0.000 | 0.000 | 0.000 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.401 | 0.584 | 0.500 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.719 | 0.222 | 0.273 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.707 | 0.828 | 0.643 | 0.605 | 0.760 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.490 | 0.404 | 0.400 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.754 | 0.236 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.356 | 1.000 | 0.525 | 0.243 | 0.157 | 0.000 | direct | - | - |
