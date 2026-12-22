# Card span evaluation

card.select 1.2.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `dev`, mode `replay`, 2026-12-22, commit `25f1b455dba8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 42382 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 1 | 0 | 0.789 | 0.544 | 0.573 | 0.463 | 0.383 | 0.375 | 0.550 | 0.585 | 0.220 | 0.250 |
| dev | 20 | 1 | 0 | 0.789 | 0.544 | 0.573 | 0.463 | 0.383 | 0.375 | 0.550 | 0.585 | 0.220 | 0.250 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 1 | 0 | 0.723 | 0.385 | 0.503 | 0.458 | 0.299 | 0.334 | 0.550 | 0.586 | 0.186 | 0.208 |
| dev | 20 | 1 | 0 | 0.723 | 0.385 | 0.503 | 0.458 | 0.299 | 0.334 | 0.550 | 0.586 | 0.186 | 0.208 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.768 | 0.627 | 0.623 | 0.523 | 0.437 | 0.386 | 0.800 | 0.621 | 0.244 | 0.232 |
| LD | 6 | 1 | 0 | 0.832 | 0.439 | 0.496 | 0.462 | 0.273 | 0.338 | 0.000 | 0.510 | 0.293 | 0.187 |
| PF | 9 | 0 | 0 | 0.772 | 0.567 | 0.596 | 0.430 | 0.427 | 0.396 | 0.778 | 0.619 | 0.149 | 0.309 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 1 | 0 | 0.746 | 0.354 | 0.475 | 0.454 | 0.186 | 0.249 | 0.500 | 0.325 | 0.217 | 0.163 |
| think tank | 9 | 0 | 0 | 0.782 | 0.587 | 0.551 | 0.423 | 0.420 | 0.366 | 0.556 | 0.652 | 0.200 | 0.231 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.502 | 0.579 | 0.750 | 0.000 | 0.579 | 0.217 | 0.367 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.955 | 0.635 | 0.721 | 0.626 | 0.512 | 0.467 | 0.600 | 0.675 | 0.301 | 0.363 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.768 | 0.627 | 0.623 | 0.523 | 0.437 | 0.386 | 0.800 | 0.621 | 0.244 | 0.232 |
| LD | 6 | 1 | 0 | 0.832 | 0.439 | 0.496 | 0.462 | 0.273 | 0.338 | 0.000 | 0.510 | 0.293 | 0.187 |
| PF | 9 | 0 | 0 | 0.772 | 0.567 | 0.596 | 0.430 | 0.427 | 0.396 | 0.778 | 0.619 | 0.149 | 0.309 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 1 | 0 | 0.746 | 0.354 | 0.475 | 0.454 | 0.186 | 0.249 | 0.500 | 0.325 | 0.217 | 0.163 |
| think tank | 9 | 0 | 0 | 0.782 | 0.587 | 0.551 | 0.423 | 0.420 | 0.366 | 0.556 | 0.652 | 0.200 | 0.231 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.502 | 0.579 | 0.750 | 0.000 | 0.579 | 0.217 | 0.367 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.955 | 0.635 | 0.721 | 0.626 | 0.512 | 0.467 | 0.600 | 0.675 | 0.301 | 0.363 |

## Cards

20 cards (20 cases), 46 calls, 6 repairs, tokens 224605 in and 32246 out, cost 0.93099 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.108 | 0.194 | 0.763 | 0.156 | 0.222 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.423 | 0.594 | 0.590 | 0.218 | 0.348 | partial | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.502 | 0.579 | 0.750 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.559 | 0.587 | 0.625 | partial | - | - |
| ld-016 | LD | news | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | MODEL_OUTPUT_INVALID | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.356 | 0.101 | 0.083 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.534 | 0.549 | 0.632 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.775 | 0.223 | 0.347 | 0.526 | 0.324 | 0.500 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.344 | 0.512 | 0.091 | 0.156 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.457 | 0.415 | 0.286 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.590 | 0.584 | 0.250 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.373 | 0.543 | 0.687 | 0.170 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.315 | 0.874 | 0.463 | 0.322 | 0.696 | 0.500 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.664 | 0.945 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.413 | 0.515 | 0.459 | 0.427 | 0.584 | 0.500 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.707 | 0.828 | 0.625 | 0.717 | 0.760 | direct | - | - |
| policy-011 | Policy | news | dev | 0.985 | 0.622 | 0.762 | 0.539 | 0.356 | 0.400 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.830 | 0.349 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.445 | 1.000 | 0.616 | 0.192 | 0.179 | 0.071 | direct | - | - |
