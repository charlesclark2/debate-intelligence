# Card span evaluation

card.select 1.4.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort high). Split `held-out`, mode `replay`, 2026-12-22, commit `25f1b455dba8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 10 cards with evidence; 0 of 31192 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.748 | 0.567 | 0.549 | 0.451 | 0.280 | 0.426 | 0.300 | 0.416 | 0.181 | 0.247 |
| held-out | 10 | 0 | 0 | 0.748 | 0.567 | 0.549 | 0.451 | 0.280 | 0.426 | 0.300 | 0.416 | 0.181 | 0.247 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 10 | 0 | 0 | 0.656 | 0.310 | 0.421 | 0.417 | 0.243 | 0.304 | 0.300 | 0.378 | 0.158 | 0.182 |
| held-out | 10 | 0 | 0 | 0.656 | 0.310 | 0.421 | 0.417 | 0.243 | 0.304 | 0.300 | 0.378 | 0.158 | 0.182 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.678 | 0.763 | 0.261 | 0.135 | 0.203 | 0.000 | 0.165 | 0.131 | 0.132 |
| LD | 3 | 0 | 0 | 0.711 | 0.876 | 0.725 | 0.488 | 0.409 | 0.595 | 0.667 | 0.431 | 0.319 | 0.378 |
| PF | 5 | 0 | 0 | 0.669 | 0.338 | 0.358 | 0.505 | 0.260 | 0.448 | 0.200 | 0.531 | 0.145 | 0.241 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.354 | 0.734 | 0.465 | 0.329 | 0.520 | 0.667 | 0.500 | 0.690 | 0.273 | 0.442 |
| think tank | 4 | 0 | 0 | 0.692 | 0.363 | 0.392 | 0.322 | 0.147 | 0.221 | 0.250 | 0.294 | 0.079 | 0.124 |
| government | 1 | 0 | 0 | 1.000 | 0.628 | 0.772 | 0.668 | 0.428 | 0.857 | 0.000 | 0.494 | 0.300 | 0.363 |
| journal | 1 | 0 | 0 | 1.000 | 0.125 | 0.222 | 0.655 | 0.181 | 0.390 | 0.000 | 0.429 | 0.149 | 0.173 |
| unknown | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0.622 | 0.279 | 0.297 | 0.500 | 0.279 | 0.197 | 0.217 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.678 | 0.763 | 0.261 | 0.135 | 0.203 | 0.000 | 0.165 | 0.131 | 0.132 |
| LD | 3 | 0 | 0 | 0.711 | 0.876 | 0.725 | 0.488 | 0.409 | 0.595 | 0.667 | 0.431 | 0.319 | 0.378 |
| PF | 5 | 0 | 0 | 0.669 | 0.338 | 0.358 | 0.505 | 0.260 | 0.448 | 0.200 | 0.531 | 0.145 | 0.241 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.354 | 0.734 | 0.465 | 0.329 | 0.520 | 0.667 | 0.500 | 0.690 | 0.273 | 0.442 |
| think tank | 4 | 0 | 0 | 0.692 | 0.363 | 0.392 | 0.322 | 0.147 | 0.221 | 0.250 | 0.294 | 0.079 | 0.124 |
| government | 1 | 0 | 0 | 1.000 | 0.628 | 0.772 | 0.668 | 0.428 | 0.857 | 0.000 | 0.494 | 0.300 | 0.363 |
| journal | 1 | 0 | 0 | 1.000 | 0.125 | 0.222 | 0.655 | 0.181 | 0.390 | 0.000 | 0.429 | 0.149 | 0.173 |
| unknown | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0.622 | 0.279 | 0.297 | 0.500 | 0.279 | 0.197 | 0.217 |

## Cards

10 cards (11 cases), 21 calls, 1 repairs, tokens 231450 in and 21957 out, cost 0.74461 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-007 | LD | think tank | held-out | 0.770 | 1.000 | 0.870 | 0.454 | 0.187 | n/a | direct | - | - |
| ld-011 | LD | government | held-out | 1.000 | 0.628 | 0.772 | 0.668 | 0.428 | 0.857 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.342 | 0.610 | 0.333 | direct | - | - |
| pf-001 | PF | news | held-out | 0.343 | 0.469 | 0.396 | 0.317 | 0.429 | 1.000 | partial | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 0.766 | 0.335 | 0.529 | tangential | - | - |
| pf-014 | PF | think tank | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | tangential | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.125 | 0.222 | 0.655 | 0.181 | 0.390 | partial | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.789 | 0.355 | 0.321 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.356 | 0.525 | 0.067 | 0.067 | 0.133 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.455 | 0.203 | 0.273 | partial | - | - |
