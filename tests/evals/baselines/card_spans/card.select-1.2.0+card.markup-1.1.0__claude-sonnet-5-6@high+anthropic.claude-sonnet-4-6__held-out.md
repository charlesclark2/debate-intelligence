# Card span evaluation

card.select 1.2.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort high). Split `held-out`, mode `replay`, 2026-12-22, commit `25f1b455dba8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 10 cards with evidence; 0 of 29095 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.782 | 0.553 | 0.569 | 0.433 | 0.315 | 0.451 | 0.500 | 0.506 | 0.187 | 0.302 |
| held-out | 10 | 0 | 0 | 0.782 | 0.553 | 0.569 | 0.433 | 0.315 | 0.451 | 0.500 | 0.506 | 0.187 | 0.302 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.714 | 0.315 | 0.437 | 0.369 | 0.297 | 0.402 | 0.500 | 0.477 | 0.181 | 0.280 |
| held-out | 10 | 0 | 0 | 0.714 | 0.315 | 0.437 | 0.369 | 0.297 | 0.402 | 0.500 | 0.477 | 0.181 | 0.280 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.697 | 0.783 | 0.512 | 0.299 | 0.286 | 0.500 | 0.341 | 0.231 | 0.202 |
| LD | 3 | 0 | 0 | 0.479 | 0.526 | 0.421 | 0.207 | 0.221 | 0.310 | 0.667 | 0.503 | 0.188 | 0.371 |
| PF | 5 | 0 | 0 | 0.876 | 0.511 | 0.572 | 0.536 | 0.379 | 0.574 | 0.400 | 0.574 | 0.169 | 0.315 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.548 | 0.713 | 0.536 | 0.175 | 0.432 | 0.667 | 1.000 | 0.613 | 0.198 | 0.452 |
| think tank | 4 | 0 | 0 | 1.000 | 0.491 | 0.596 | 0.503 | 0.311 | 0.422 | 0.500 | 0.486 | 0.202 | 0.234 |
| government | 1 | 0 | 0 | 0.072 | 0.102 | 0.084 | 0.155 | 0.127 | 0.286 | 0.000 | 0.618 | 0.148 | 0.349 |
| journal | 1 | 0 | 0 | 0.647 | 0.109 | 0.186 | 0.377 | 0.244 | 0.512 | 0.000 | 0.601 | 0.115 | 0.272 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.717 | 0.337 | 0.333 | 0.500 | 0.337 | 0.210 | 0.247 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.697 | 0.783 | 0.512 | 0.299 | 0.286 | 0.500 | 0.341 | 0.231 | 0.202 |
| LD | 3 | 0 | 0 | 0.479 | 0.526 | 0.421 | 0.207 | 0.221 | 0.310 | 0.667 | 0.503 | 0.188 | 0.371 |
| PF | 5 | 0 | 0 | 0.876 | 0.511 | 0.572 | 0.536 | 0.379 | 0.574 | 0.400 | 0.574 | 0.169 | 0.315 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.548 | 0.713 | 0.536 | 0.175 | 0.432 | 0.667 | 1.000 | 0.613 | 0.198 | 0.452 |
| think tank | 4 | 0 | 0 | 1.000 | 0.491 | 0.596 | 0.503 | 0.311 | 0.422 | 0.500 | 0.486 | 0.202 | 0.234 |
| government | 1 | 0 | 0 | 0.072 | 0.102 | 0.084 | 0.155 | 0.127 | 0.286 | 0.000 | 0.618 | 0.148 | 0.349 |
| journal | 1 | 0 | 0 | 0.647 | 0.109 | 0.186 | 0.377 | 0.244 | 0.512 | 0.000 | 0.601 | 0.115 | 0.272 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.717 | 0.337 | 0.333 | 0.500 | 0.337 | 0.210 | 0.247 |

## Cards

10 cards (11 cases), 21 calls, 1 repairs, tokens 229186 in and 23632 out, cost 0.766582 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-007 | LD | think tank | held-out | 1.000 | 0.477 | 0.646 | 0.341 | 0.129 | n/a | direct | - | - |
| ld-011 | LD | government | held-out | 0.072 | 0.102 | 0.084 | 0.155 | 0.127 | 0.286 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.127 | 0.406 | 0.333 | direct | - | - |
| pf-001 | PF | news | held-out | 0.731 | 0.426 | 0.538 | 0.223 | 0.458 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.783 | 0.369 | 0.588 | tangential | - | - |
| pf-014 | PF | think tank | held-out | 1.000 | 1.000 | 1.000 | 0.622 | 0.432 | 0.378 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.647 | 0.109 | 0.186 | 0.377 | 0.244 | 0.512 | partial | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.678 | 0.390 | 0.393 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.395 | 0.566 | 0.266 | 0.314 | 0.300 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.757 | 0.284 | 0.273 | partial | - | - |
