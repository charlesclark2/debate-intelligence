# Card span evaluation

card.select 1.2.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-17, commit `dea5582d6195`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 67384 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.805 | 0.527 | 0.561 | 0.424 | 0.318 | 0.380 | 0.500 | 0.522 | 0.224 | 0.257 |
| dev | 20 | 0 | 0 | 0.802 | 0.527 | 0.567 | 0.419 | 0.335 | 0.371 | 0.550 | 0.525 | 0.235 | 0.257 |
| held-out | 10 | 0 | 0 | 0.811 | 0.527 | 0.550 | 0.434 | 0.283 | 0.401 | 0.400 | 0.514 | 0.202 | 0.256 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.715 | 0.343 | 0.463 | 0.375 | 0.263 | 0.350 | 0.500 | 0.485 | 0.192 | 0.226 |
| dev | 20 | 0 | 0 | 0.694 | 0.392 | 0.501 | 0.378 | 0.268 | 0.356 | 0.550 | 0.530 | 0.204 | 0.235 |
| held-out | 10 | 0 | 0 | 0.749 | 0.287 | 0.415 | 0.370 | 0.255 | 0.340 | 0.400 | 0.421 | 0.169 | 0.206 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.859 | 0.627 | 0.659 | 0.496 | 0.343 | 0.352 | 0.571 | 0.562 | 0.259 | 0.235 |
| LD | 9 | 0 | 0 | 0.789 | 0.520 | 0.546 | 0.379 | 0.303 | 0.339 | 0.222 | 0.499 | 0.265 | 0.229 |
| PF | 14 | 0 | 0 | 0.788 | 0.482 | 0.522 | 0.417 | 0.314 | 0.421 | 0.643 | 0.513 | 0.180 | 0.285 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.872 | 0.464 | 0.566 | 0.444 | 0.257 | 0.446 | 0.667 | 0.437 | 0.311 | 0.294 |
| think tank | 13 | 0 | 0 | 0.780 | 0.526 | 0.517 | 0.344 | 0.281 | 0.301 | 0.462 | 0.521 | 0.183 | 0.216 |
| government | 2 | 0 | 0 | 0.496 | 0.500 | 0.498 | 0.245 | 0.443 | 0.417 | 0.000 | 0.885 | 0.094 | 0.251 |
| journal | 2 | 0 | 0 | 0.500 | 0.047 | 0.085 | 0.262 | 0.089 | 0.195 | 0.500 | 0.492 | 0.076 | 0.126 |
| unknown | 7 | 0 | 0 | 0.968 | 0.729 | 0.795 | 0.653 | 0.466 | 0.512 | 0.571 | 0.548 | 0.312 | 0.339 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.802 | 0.638 | 0.656 | 0.533 | 0.370 | 0.364 | 0.800 | 0.496 | 0.322 | 0.269 |
| LD | 6 | 0 | 0 | 0.999 | 0.526 | 0.609 | 0.482 | 0.346 | 0.397 | 0.000 | 0.532 | 0.310 | 0.239 |
| PF | 9 | 0 | 0 | 0.670 | 0.467 | 0.490 | 0.315 | 0.308 | 0.355 | 0.778 | 0.541 | 0.124 | 0.263 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.996 | 0.458 | 0.615 | 0.478 | 0.200 | 0.299 | 0.500 | 0.368 | 0.202 | 0.143 |
| think tank | 9 | 0 | 0 | 0.698 | 0.504 | 0.476 | 0.308 | 0.283 | 0.300 | 0.556 | 0.507 | 0.206 | 0.234 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.490 | 0.885 | 0.833 | 0.000 | 0.885 | 0.188 | 0.503 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.955 | 0.635 | 0.721 | 0.643 | 0.493 | 0.522 | 0.600 | 0.608 | 0.363 | 0.371 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.601 | 0.669 | 0.405 | 0.275 | 0.323 | 0.000 | 0.727 | 0.102 | 0.150 |
| LD | 3 | 0 | 0 | 0.370 | 0.509 | 0.422 | 0.172 | 0.217 | 0.167 | 0.667 | 0.400 | 0.128 | 0.200 |
| PF | 5 | 0 | 0 | 0.999 | 0.508 | 0.580 | 0.603 | 0.326 | 0.526 | 0.400 | 0.475 | 0.271 | 0.320 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.625 | 0.477 | 0.469 | 0.377 | 0.372 | 0.667 | 1.000 | 0.576 | 0.475 | 0.521 |
| think tank | 4 | 0 | 0 | 0.964 | 0.574 | 0.608 | 0.426 | 0.279 | 0.304 | 0.250 | 0.547 | 0.115 | 0.163 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 1.000 | 0.093 | 0.171 | 0.524 | 0.178 | 0.390 | 0.000 | 0.492 | 0.153 | 0.252 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.677 | 0.399 | 0.487 | 0.500 | 0.399 | 0.185 | 0.260 |

## Cards

30 cards (31 cases), 67 calls, 7 repairs, tokens 450127 in and 45867 out, cost 1.585915 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.108 | 0.194 | 0.754 | 0.101 | 0.178 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.552 | 0.711 | 0.510 | 0.219 | 0.348 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.858 | 1.000 | 0.924 | 0.299 | 0.232 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.490 | 0.885 | 0.833 | partial | - | - |
| ld-011 | LD | government | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.456 | 0.646 | 0.750 | partial | - | - |
| ld-015 | LD | news | held-out | 0.252 | 0.528 | 0.341 | 0.216 | 0.419 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.390 | 0.561 | 0.373 | 0.147 | 0.189 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.309 | 0.077 | 0.083 | partial | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.426 | 0.597 | 0.539 | 0.325 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.707 | 0.245 | 0.353 | tangential | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.507 | 0.610 | 0.711 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.775 | 0.223 | 0.347 | 0.275 | 0.227 | 0.400 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.285 | 0.444 | 0.058 | 0.156 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.254 | 0.346 | 0.429 | direct | - | - |
| pf-014 | PF | think tank | held-out | 1.000 | 1.000 | 1.000 | 0.582 | 0.541 | 0.459 | partial | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.093 | 0.171 | 0.524 | 0.178 | 0.390 | partial | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.983 | 0.827 | 0.500 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.269 | 0.424 | 0.508 | 0.085 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.392 | 0.874 | 0.541 | 0.245 | 0.516 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.662 | 0.344 | 0.429 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.203 | 0.337 | 0.118 | 0.097 | 0.100 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.394 | 0.580 | 0.500 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.693 | 0.453 | 0.545 | tangential | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.707 | 0.828 | 0.615 | 0.512 | 0.760 | direct | - | - |
| policy-011 | Policy | news | dev | 0.985 | 0.622 | 0.762 | 0.521 | 0.348 | 0.360 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.885 | 0.252 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.591 | 1.000 | 0.743 | 0.249 | 0.157 | 0.000 | direct | - | - |
