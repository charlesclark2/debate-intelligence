# Card span evaluation

card.select 1.2.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-22, commit `25f1b455dba8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 57407 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 2 | 0 | 0.685 | 0.603 | 0.584 | 0.366 | 0.338 | 0.340 | 0.350 | 0.474 | 0.178 | 0.254 |
| dev | 20 | 2 | 0 | 0.685 | 0.603 | 0.584 | 0.366 | 0.338 | 0.340 | 0.350 | 0.474 | 0.178 | 0.254 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 2 | 0 | 0.724 | 0.498 | 0.590 | 0.374 | 0.309 | 0.358 | 0.350 | 0.547 | 0.160 | 0.239 |
| dev | 20 | 2 | 0 | 0.724 | 0.498 | 0.590 | 0.374 | 0.309 | 0.358 | 0.350 | 0.547 | 0.160 | 0.239 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.791 | 0.868 | 0.784 | 0.521 | 0.485 | 0.429 | 0.600 | 0.520 | 0.276 | 0.253 |
| LD | 6 | 1 | 0 | 0.822 | 0.474 | 0.564 | 0.397 | 0.266 | 0.341 | 0.000 | 0.442 | 0.238 | 0.274 |
| PF | 9 | 1 | 0 | 0.535 | 0.542 | 0.486 | 0.260 | 0.304 | 0.283 | 0.444 | 0.469 | 0.071 | 0.240 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.691 | 0.796 | 0.500 | 0.337 | 0.410 | 0.500 | 0.501 | 0.213 | 0.311 |
| think tank | 9 | 0 | 0 | 0.692 | 0.651 | 0.572 | 0.328 | 0.354 | 0.372 | 0.333 | 0.523 | 0.141 | 0.274 |
| government | 1 | 1 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 1 | 0 | 0.698 | 0.689 | 0.668 | 0.474 | 0.444 | 0.376 | 0.400 | 0.459 | 0.294 | 0.285 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.791 | 0.868 | 0.784 | 0.521 | 0.485 | 0.429 | 0.600 | 0.520 | 0.276 | 0.253 |
| LD | 6 | 1 | 0 | 0.822 | 0.474 | 0.564 | 0.397 | 0.266 | 0.341 | 0.000 | 0.442 | 0.238 | 0.274 |
| PF | 9 | 1 | 0 | 0.535 | 0.542 | 0.486 | 0.260 | 0.304 | 0.283 | 0.444 | 0.469 | 0.071 | 0.240 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.691 | 0.796 | 0.500 | 0.337 | 0.410 | 0.500 | 0.501 | 0.213 | 0.311 |
| think tank | 9 | 0 | 0 | 0.692 | 0.651 | 0.572 | 0.328 | 0.354 | 0.372 | 0.333 | 0.523 | 0.141 | 0.274 |
| government | 1 | 1 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 1 | 0 | 0.698 | 0.689 | 0.668 | 0.474 | 0.444 | 0.376 | 0.400 | 0.459 | 0.294 | 0.285 |

## Cards

20 cards (20 cases), 45 calls, 5 repairs, tokens 228896 in and 50790 out, cost 1.215883 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.645 | 0.106 | 0.200 | tangential | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.329 | 0.433 | 0.478 | partial | - | - |
| ld-009 | LD | government | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | MODEL_OUTPUT_INVALID | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.606 | 0.594 | 0.688 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.528 | 0.691 | 0.456 | 0.164 | 0.151 | partial | - | - |
| ld-017 | LD | think tank | dev | 0.933 | 0.337 | 0.495 | 0.345 | 0.300 | 0.528 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.580 | 0.446 | 0.474 | partial | - | - |
| pf-008 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | MODEL_OUTPUT_INVALID | - |
| pf-010 | PF | think tank | dev | 0.808 | 0.435 | 0.565 | 0.039 | 0.156 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.700 | 1.000 | 0.824 | 0.205 | 0.207 | 0.143 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.623 | 0.956 | 0.754 | 0.446 | 0.584 | 0.250 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.440 | 0.611 | 0.633 | 0.302 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.284 | 1.000 | 0.442 | 0.210 | 0.289 | 0.400 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-033 | PF | think tank | dev | 0.405 | 0.450 | 0.426 | 0.227 | 0.748 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.707 | 0.852 | 0.773 | 0.372 | 0.547 | 0.250 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.866 | 1.000 | 0.928 | 0.485 | 0.630 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.583 | 0.448 | 0.600 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.490 | 0.658 | 0.833 | 0.411 | 0.300 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.332 | 0.387 | 0.357 | partial | - | - |
