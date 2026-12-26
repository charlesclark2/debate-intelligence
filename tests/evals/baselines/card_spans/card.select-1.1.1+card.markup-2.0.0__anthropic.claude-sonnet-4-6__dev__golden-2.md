# Card span evaluation

card.select 1.1.1, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). Split `dev`, mode `replay`, 2026-12-26, commit `6cf4d46fc3bb`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 46474 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.790 | 0.503 | 0.557 | 0.419 | 0.471 | 0.544 | 0.850 | 0.809 | 0.244 | 0.378 |
| dev | 20 | 0 | 0 | 0.790 | 0.503 | 0.557 | 0.419 | 0.471 | 0.544 | 0.850 | 0.809 | 0.244 | 0.378 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.671 | 0.420 | 0.517 | 0.394 | 0.392 | 0.509 | 0.850 | 0.792 | 0.228 | 0.342 |
| dev | 20 | 0 | 0 | 0.671 | 0.420 | 0.517 | 0.394 | 0.392 | 0.509 | 0.850 | 0.792 | 0.228 | 0.342 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.873 | 0.621 | 0.684 | 0.569 | 0.698 | 0.701 | 1.000 | 0.934 | 0.315 | 0.336 |
| LD | 6 | 0 | 0 | 0.976 | 0.551 | 0.615 | 0.543 | 0.462 | 0.526 | 0.667 | 0.769 | 0.371 | 0.364 |
| PF | 9 | 0 | 0 | 0.621 | 0.405 | 0.449 | 0.252 | 0.351 | 0.459 | 0.889 | 0.734 | 0.105 | 0.415 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.966 | 0.549 | 0.642 | 0.483 | 0.468 | 0.602 | 1.000 | 0.707 | 0.227 | 0.380 |
| think tank | 9 | 0 | 0 | 0.773 | 0.520 | 0.548 | 0.402 | 0.457 | 0.543 | 0.889 | 0.817 | 0.234 | 0.396 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.509 | 0.707 | 0.833 | 1.000 | 0.707 | 0.371 | 0.373 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.800 | 0.437 | 0.531 | 0.462 | 0.545 | 0.560 | 0.600 | 0.924 | 0.298 | 0.423 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.873 | 0.621 | 0.684 | 0.569 | 0.698 | 0.701 | 1.000 | 0.934 | 0.315 | 0.336 |
| LD | 6 | 0 | 0 | 0.976 | 0.551 | 0.615 | 0.543 | 0.462 | 0.526 | 0.667 | 0.769 | 0.371 | 0.364 |
| PF | 9 | 0 | 0 | 0.621 | 0.405 | 0.449 | 0.252 | 0.351 | 0.459 | 0.889 | 0.734 | 0.105 | 0.415 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.966 | 0.549 | 0.642 | 0.483 | 0.468 | 0.602 | 1.000 | 0.707 | 0.227 | 0.380 |
| think tank | 9 | 0 | 0 | 0.773 | 0.520 | 0.548 | 0.402 | 0.457 | 0.543 | 0.889 | 0.817 | 0.234 | 0.396 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.509 | 0.707 | 0.833 | 1.000 | 0.707 | 0.371 | 0.373 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.800 | 0.437 | 0.531 | 0.462 | 0.545 | 0.560 | 0.600 | 0.924 | 0.298 | 0.423 |

## Cards

20 cards (20 cases), 43 calls, 3 repairs, tokens 205511 in and 27374 out, cost 1.027143 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.980 | 0.154 | 0.200 | partial | - | - |
| ld-006 | LD | news | dev | 0.863 | 0.794 | 0.827 | 0.384 | 0.729 | 0.870 | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.509 | 0.707 | 0.833 | direct | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.583 | 0.950 | 1.000 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.222 | 0.363 | 0.433 | 0.085 | 0.057 | direct | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.370 | 0.144 | 0.194 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.486 | 0.714 | 0.868 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.410 | 0.581 | 0.502 | 0.605 | 0.800 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.235 | 0.380 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.350 | 0.695 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.269 | 0.424 | 0.458 | 0.145 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.782 | 0.735 | 0.758 | 0.471 | 1.000 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.365 | 0.420 | 0.390 | 0.321 | 0.520 | 0.625 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.599 | 0.698 | 0.600 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.910 | 0.953 | 0.657 | 0.914 | 0.880 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.221 | 0.362 | 0.627 | 0.470 | 0.400 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.644 | 0.886 | 1.000 | direct | - | - |
