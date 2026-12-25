# Card span evaluation

card.select 1.4.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-25, commit `c176ea43755d`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 6 cards with evidence; 0 of 30022 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.942 | 0.734 | 0.793 | 0.519 | 0.376 | 0.545 | 0.333 | 0.558 | 0.133 | 0.315 |
| dev | 4 | 0 | 0 | 0.914 | 0.678 | 0.735 | 0.460 | 0.338 | 0.511 | 0.250 | 0.555 | 0.107 | 0.303 |
| held-out | 2 | 0 | 0 | 0.998 | 0.847 | 0.909 | 0.637 | 0.451 | 0.614 | 0.500 | 0.564 | 0.184 | 0.340 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.936 | 0.634 | 0.756 | 0.505 | 0.341 | 0.482 | 0.333 | 0.572 | 0.136 | 0.266 |
| dev | 4 | 0 | 0 | 0.915 | 0.594 | 0.721 | 0.469 | 0.314 | 0.447 | 0.250 | 0.575 | 0.117 | 0.235 |
| held-out | 2 | 0 | 0 | 0.997 | 0.773 | 0.871 | 0.613 | 0.426 | 0.593 | 0.500 | 0.565 | 0.185 | 0.341 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 6 | 0 | 0 | 0.942 | 0.734 | 0.793 | 0.519 | 0.376 | 0.545 | 0.333 | 0.558 | 0.133 | 0.315 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 5 | 0 | 0 | 0.931 | 0.728 | 0.778 | 0.522 | 0.379 | 0.481 | 0.400 | 0.575 | 0.131 | 0.289 |
| unknown | 1 | 0 | 0 | 0.997 | 0.768 | 0.868 | 0.501 | 0.362 | 0.867 | 0.000 | 0.474 | 0.144 | 0.447 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 4 | 0 | 0 | 0.914 | 0.678 | 0.735 | 0.460 | 0.338 | 0.511 | 0.250 | 0.555 | 0.107 | 0.303 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 3 | 0 | 0 | 0.886 | 0.648 | 0.691 | 0.446 | 0.330 | 0.393 | 0.333 | 0.582 | 0.095 | 0.255 |
| unknown | 1 | 0 | 0 | 0.997 | 0.768 | 0.868 | 0.501 | 0.362 | 0.867 | 0.000 | 0.474 | 0.144 | 0.447 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 2 | 0 | 0 | 0.998 | 0.847 | 0.909 | 0.637 | 0.451 | 0.614 | 0.500 | 0.564 | 0.184 | 0.340 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 2 | 0 | 0 | 0.998 | 0.847 | 0.909 | 0.637 | 0.451 | 0.614 | 0.500 | 0.564 | 0.184 | 0.340 |

## Cards

6 cards (6 cases), 15 calls, 3 repairs, tokens 212494 in and 17302 out, cost 0.710449 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-101 | LD | journal | dev | 1.000 | 0.421 | 0.593 | 0.514 | 0.207 | 0.194 | partial | - | - |
| ld-102 | LD | journal | held-out | 0.995 | 0.693 | 0.817 | 0.540 | 0.363 | 0.727 | partial | - | - |
| ld-103 | LD | journal | held-out | 1.000 | 1.000 | 1.000 | 0.734 | 0.539 | 0.500 | direct | - | - |
| ld-104 | LD | journal | dev | 1.000 | 0.524 | 0.687 | 0.494 | 0.357 | 0.583 | direct | - | - |
| ld-105 | LD | journal | dev | 0.658 | 1.000 | 0.794 | 0.329 | 0.428 | 0.400 | partial | - | - |
| ld-106 | LD | unknown | dev | 0.997 | 0.768 | 0.868 | 0.501 | 0.362 | 0.867 | partial | - | - |
