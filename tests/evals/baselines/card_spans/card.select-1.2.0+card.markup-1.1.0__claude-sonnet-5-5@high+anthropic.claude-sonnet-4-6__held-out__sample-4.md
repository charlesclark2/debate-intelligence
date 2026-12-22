# Card span evaluation

card.select 1.2.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `held-out`, mode `replay`, 2026-12-22, commit `25f1b455dba8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 10 cards with evidence; 0 of 23586 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.833 | 0.560 | 0.570 | 0.460 | 0.351 | 0.465 | 0.500 | 0.559 | 0.191 | 0.276 |
| held-out | 10 | 0 | 0 | 0.833 | 0.560 | 0.570 | 0.460 | 0.351 | 0.465 | 0.500 | 0.559 | 0.191 | 0.276 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.761 | 0.272 | 0.401 | 0.395 | 0.296 | 0.387 | 0.500 | 0.526 | 0.170 | 0.200 |
| held-out | 10 | 0 | 0 | 0.761 | 0.272 | 0.401 | 0.395 | 0.296 | 0.387 | 0.500 | 0.526 | 0.170 | 0.200 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.601 | 0.669 | 0.389 | 0.331 | 0.409 | 0.000 | 0.331 | 0.129 | 0.230 |
| LD | 3 | 0 | 0 | 0.462 | 0.667 | 0.538 | 0.203 | 0.266 | 0.167 | 0.667 | 0.399 | 0.113 | 0.196 |
| PF | 5 | 0 | 0 | 0.988 | 0.480 | 0.549 | 0.643 | 0.411 | 0.606 | 0.600 | 0.715 | 0.247 | 0.327 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.763 | 0.713 | 0.644 | 0.452 | 0.566 | 0.667 | 1.000 | 0.773 | 0.338 | 0.468 |
| think tank | 4 | 0 | 0 | 0.950 | 0.550 | 0.589 | 0.428 | 0.249 | 0.321 | 0.500 | 0.321 | 0.146 | 0.192 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 1.000 | 0.047 | 0.090 | 0.520 | 0.178 | 0.390 | 0.000 | 1.000 | 0.108 | 0.119 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.734 | 0.603 | 0.748 | 0.500 | 0.603 | 0.249 | 0.428 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.601 | 0.669 | 0.389 | 0.331 | 0.409 | 0.000 | 0.331 | 0.129 | 0.230 |
| LD | 3 | 0 | 0 | 0.462 | 0.667 | 0.538 | 0.203 | 0.266 | 0.167 | 0.667 | 0.399 | 0.113 | 0.196 |
| PF | 5 | 0 | 0 | 0.988 | 0.480 | 0.549 | 0.643 | 0.411 | 0.606 | 0.600 | 0.715 | 0.247 | 0.327 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.763 | 0.713 | 0.644 | 0.452 | 0.566 | 0.667 | 1.000 | 0.773 | 0.338 | 0.468 |
| think tank | 4 | 0 | 0 | 0.950 | 0.550 | 0.589 | 0.428 | 0.249 | 0.321 | 0.500 | 0.321 | 0.146 | 0.192 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 1.000 | 0.047 | 0.090 | 0.520 | 0.178 | 0.390 | 0.000 | 1.000 | 0.108 | 0.119 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.734 | 0.603 | 0.748 | 0.500 | 0.603 | 0.249 | 0.428 |

## Cards

10 cards (11 cases), 21 calls, 1 repairs, tokens 224908 in and 24908 out, cost 0.8131780000000001 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-007 | LD | think tank | held-out | 0.858 | 1.000 | 0.924 | 0.228 | 0.187 | n/a | direct | - | - |
| ld-011 | LD | government | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| ld-015 | LD | news | held-out | 0.529 | 1.000 | 0.692 | 0.382 | 0.610 | 0.333 | direct | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.426 | 0.597 | 0.522 | 0.521 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.833 | 0.352 | 0.529 | tangential | - | - |
| pf-014 | PF | think tank | held-out | 0.942 | 0.902 | 0.922 | 0.651 | 0.457 | 0.432 | direct | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.047 | 0.090 | 0.520 | 0.178 | 0.390 | partial | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.689 | 0.545 | 0.679 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.203 | 0.337 | 0.000 | 0.000 | 0.000 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.778 | 0.661 | 0.818 | tangential | - | - |
