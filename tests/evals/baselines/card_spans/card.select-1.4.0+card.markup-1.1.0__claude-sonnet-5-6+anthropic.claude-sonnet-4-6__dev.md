# Card span evaluation

card.select 1.4.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-22, commit `25f1b455dba8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 87465 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.639 | 0.753 | 0.633 | 0.361 | 0.283 | 0.324 | 0.400 | 0.347 | 0.200 | 0.216 |
| dev | 20 | 0 | 0 | 0.639 | 0.753 | 0.633 | 0.361 | 0.283 | 0.324 | 0.400 | 0.347 | 0.200 | 0.216 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.672 | 0.788 | 0.725 | 0.355 | 0.251 | 0.353 | 0.400 | 0.302 | 0.190 | 0.227 |
| dev | 20 | 0 | 0 | 0.672 | 0.788 | 0.725 | 0.355 | 0.251 | 0.353 | 0.400 | 0.302 | 0.190 | 0.227 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.643 | 1.000 | 0.746 | 0.511 | 0.390 | 0.404 | 0.800 | 0.390 | 0.311 | 0.295 |
| LD | 6 | 0 | 0 | 0.722 | 0.732 | 0.708 | 0.393 | 0.242 | 0.264 | 0.000 | 0.314 | 0.226 | 0.154 |
| PF | 9 | 0 | 0 | 0.581 | 0.629 | 0.519 | 0.255 | 0.252 | 0.319 | 0.444 | 0.340 | 0.111 | 0.212 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.967 | 0.924 | 0.939 | 0.499 | 0.246 | 0.349 | 0.500 | 0.265 | 0.217 | 0.240 |
| think tank | 9 | 0 | 0 | 0.631 | 0.766 | 0.607 | 0.315 | 0.271 | 0.292 | 0.333 | 0.325 | 0.190 | 0.227 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.502 | 0.695 | 0.824 | 0.000 | 0.695 | 0.239 | 0.307 |
| unknown | 5 | 0 | 0 | 0.591 | 0.693 | 0.600 | 0.376 | 0.309 | 0.333 | 0.600 | 0.386 | 0.239 | 0.205 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.643 | 1.000 | 0.746 | 0.511 | 0.390 | 0.404 | 0.800 | 0.390 | 0.311 | 0.295 |
| LD | 6 | 0 | 0 | 0.722 | 0.732 | 0.708 | 0.393 | 0.242 | 0.264 | 0.000 | 0.314 | 0.226 | 0.154 |
| PF | 9 | 0 | 0 | 0.581 | 0.629 | 0.519 | 0.255 | 0.252 | 0.319 | 0.444 | 0.340 | 0.111 | 0.212 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.967 | 0.924 | 0.939 | 0.499 | 0.246 | 0.349 | 0.500 | 0.265 | 0.217 | 0.240 |
| think tank | 9 | 0 | 0 | 0.631 | 0.766 | 0.607 | 0.315 | 0.271 | 0.292 | 0.333 | 0.325 | 0.190 | 0.227 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.502 | 0.695 | 0.824 | 0.000 | 0.695 | 0.239 | 0.307 |
| unknown | 5 | 0 | 0 | 0.591 | 0.693 | 0.600 | 0.376 | 0.309 | 0.333 | 0.600 | 0.386 | 0.239 | 0.205 |

## Cards

20 cards (20 cases), 43 calls, 3 repairs, tokens 233756 in and 30190 out, cost 0.915764 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.674 | 0.805 | 0.778 | 0.183 | 0.311 | tangential | - | - |
| ld-006 | LD | news | dev | 0.888 | 1.000 | 0.941 | 0.255 | 0.368 | 0.435 | partial | - | - |
| ld-009 | LD | government | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| ld-013 | LD | unknown | dev | 0.618 | 1.000 | 0.764 | 0.538 | 0.608 | 0.625 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.360 | 0.115 | 0.132 | partial | - | - |
| ld-017 | LD | think tank | dev | 0.825 | 1.000 | 0.904 | 0.428 | 0.177 | 0.083 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 1.000 | 1.000 | 0.533 | 0.545 | 0.632 | partial | - | - |
| pf-008 | PF | unknown | dev | 0.878 | 0.466 | 0.609 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.216 | 0.355 | 0.056 | 0.112 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.320 | 0.485 | 0.500 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | tangential | - | - |
| pf-024 | PF | news | dev | 0.989 | 0.977 | 0.983 | 0.689 | 0.130 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.198 | 0.302 | 0.600 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.502 | 0.695 | 0.824 | partial | - | - |
| pf-033 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.374 | 1.000 | 0.544 | 0.343 | 0.509 | 0.500 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.457 | 1.000 | 0.627 | 0.515 | 0.574 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.692 | 0.373 | 0.480 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 1.000 | 1.000 | 0.825 | 0.362 | 0.400 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.182 | 0.130 | 0.000 | direct | - | - |
