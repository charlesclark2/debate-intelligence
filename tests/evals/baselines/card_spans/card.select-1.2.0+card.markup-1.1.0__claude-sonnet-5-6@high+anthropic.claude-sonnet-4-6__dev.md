# Card span evaluation

card.select 1.2.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort high). Split `dev`, mode `replay`, 2026-12-22, commit `25f1b455dba8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 59623 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.763 | 0.701 | 0.668 | 0.389 | 0.373 | 0.392 | 0.400 | 0.481 | 0.202 | 0.275 |
| dev | 20 | 0 | 0 | 0.763 | 0.701 | 0.668 | 0.389 | 0.373 | 0.392 | 0.400 | 0.481 | 0.202 | 0.275 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.718 | 0.575 | 0.638 | 0.333 | 0.307 | 0.375 | 0.400 | 0.477 | 0.153 | 0.235 |
| dev | 20 | 0 | 0 | 0.718 | 0.575 | 0.638 | 0.333 | 0.307 | 0.375 | 0.400 | 0.477 | 0.153 | 0.235 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.777 | 0.868 | 0.774 | 0.519 | 0.515 | 0.520 | 0.600 | 0.560 | 0.343 | 0.299 |
| LD | 6 | 0 | 0 | 0.962 | 0.645 | 0.716 | 0.465 | 0.380 | 0.435 | 0.000 | 0.518 | 0.241 | 0.284 |
| PF | 9 | 0 | 0 | 0.623 | 0.646 | 0.577 | 0.265 | 0.290 | 0.279 | 0.556 | 0.403 | 0.084 | 0.252 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.688 | 0.786 | 0.590 | 0.381 | 0.488 | 0.500 | 0.486 | 0.233 | 0.254 |
| think tank | 9 | 0 | 0 | 0.695 | 0.704 | 0.612 | 0.310 | 0.323 | 0.280 | 0.333 | 0.427 | 0.159 | 0.248 |
| government | 1 | 0 | 0 | 0.848 | 1.000 | 0.918 | 0.517 | 0.547 | 0.750 | 0.000 | 0.547 | 0.306 | 0.627 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.832 | 0.787 | 0.758 | 0.421 | 0.497 | 0.540 | 0.600 | 0.560 | 0.280 | 0.319 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.777 | 0.868 | 0.774 | 0.519 | 0.515 | 0.520 | 0.600 | 0.560 | 0.343 | 0.299 |
| LD | 6 | 0 | 0 | 0.962 | 0.645 | 0.716 | 0.465 | 0.380 | 0.435 | 0.000 | 0.518 | 0.241 | 0.284 |
| PF | 9 | 0 | 0 | 0.623 | 0.646 | 0.577 | 0.265 | 0.290 | 0.279 | 0.556 | 0.403 | 0.084 | 0.252 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.688 | 0.786 | 0.590 | 0.381 | 0.488 | 0.500 | 0.486 | 0.233 | 0.254 |
| think tank | 9 | 0 | 0 | 0.695 | 0.704 | 0.612 | 0.310 | 0.323 | 0.280 | 0.333 | 0.427 | 0.159 | 0.248 |
| government | 1 | 0 | 0 | 0.848 | 1.000 | 0.918 | 0.517 | 0.547 | 0.750 | 0.000 | 0.547 | 0.306 | 0.627 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.832 | 0.787 | 0.758 | 0.421 | 0.497 | 0.540 | 0.600 | 0.560 | 0.280 | 0.319 |

## Cards

20 cards (20 cases), 48 calls, 8 repairs, tokens 240800 in and 59192 out, cost 1.312675 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.613 | 0.095 | 0.178 | tangential | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.855 | 0.922 | 0.360 | 0.453 | 0.478 | partial | - | - |
| ld-009 | LD | government | dev | 0.848 | 1.000 | 0.918 | 0.517 | 0.547 | 0.750 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.531 | 0.794 | 0.812 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.546 | 0.707 | 0.398 | 0.230 | 0.226 | partial | - | - |
| ld-017 | LD | think tank | dev | 0.922 | 0.287 | 0.437 | 0.369 | 0.163 | 0.167 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.755 | 0.860 | 0.576 | 0.471 | 0.474 | partial | - | - |
| pf-008 | PF | unknown | dev | 0.883 | 0.491 | 0.631 | 0.109 | 0.152 | 0.300 | direct | - | - |
| pf-010 | PF | think tank | dev | 0.770 | 0.651 | 0.705 | 0.027 | 0.156 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.700 | 1.000 | 0.824 | 0.203 | 0.219 | 0.071 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.411 | 0.956 | 0.575 | 0.180 | 0.389 | 0.250 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.351 | 0.520 | 0.823 | 0.177 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.315 | 0.874 | 0.463 | 0.300 | 0.662 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-033 | PF | think tank | dev | 0.526 | 0.735 | 0.613 | 0.168 | 0.384 | 0.333 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.633 | 0.852 | 0.727 | 0.346 | 0.599 | 0.500 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.866 | 1.000 | 0.928 | 0.431 | 0.511 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.779 | 0.664 | 0.760 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.490 | 0.658 | 0.852 | 0.642 | 0.700 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.189 | 0.157 | 0.000 | partial | - | - |
