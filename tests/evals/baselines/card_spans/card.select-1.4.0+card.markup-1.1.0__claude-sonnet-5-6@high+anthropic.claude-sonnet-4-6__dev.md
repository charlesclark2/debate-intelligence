# Card span evaluation

card.select 1.4.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort high). Split `dev`, mode `replay`, 2026-12-22, commit `25f1b455dba8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 91322 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.661 | 0.812 | 0.670 | 0.403 | 0.362 | 0.366 | 0.450 | 0.413 | 0.217 | 0.271 |
| dev | 20 | 0 | 0 | 0.661 | 0.812 | 0.670 | 0.403 | 0.362 | 0.366 | 0.450 | 0.413 | 0.217 | 0.271 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.669 | 0.820 | 0.737 | 0.390 | 0.294 | 0.356 | 0.450 | 0.340 | 0.203 | 0.270 |
| dev | 20 | 0 | 0 | 0.669 | 0.820 | 0.737 | 0.390 | 0.294 | 0.356 | 0.450 | 0.340 | 0.203 | 0.270 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.648 | 1.000 | 0.751 | 0.517 | 0.529 | 0.502 | 0.800 | 0.529 | 0.362 | 0.387 |
| LD | 6 | 0 | 0 | 0.722 | 0.732 | 0.708 | 0.358 | 0.209 | 0.239 | 0.167 | 0.270 | 0.193 | 0.155 |
| PF | 9 | 0 | 0 | 0.627 | 0.761 | 0.600 | 0.369 | 0.371 | 0.375 | 0.444 | 0.429 | 0.145 | 0.285 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.967 | 0.930 | 0.942 | 0.576 | 0.295 | 0.350 | 0.750 | 0.309 | 0.234 | 0.293 |
| think tank | 9 | 0 | 0 | 0.631 | 0.766 | 0.607 | 0.309 | 0.281 | 0.232 | 0.333 | 0.321 | 0.159 | 0.211 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.415 | 0.718 | 0.882 | 0.000 | 0.718 | 0.295 | 0.622 |
| unknown | 5 | 0 | 0 | 0.679 | 0.927 | 0.747 | 0.510 | 0.562 | 0.586 | 0.600 | 0.582 | 0.338 | 0.349 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.648 | 1.000 | 0.751 | 0.517 | 0.529 | 0.502 | 0.800 | 0.529 | 0.362 | 0.387 |
| LD | 6 | 0 | 0 | 0.722 | 0.732 | 0.708 | 0.358 | 0.209 | 0.239 | 0.167 | 0.270 | 0.193 | 0.155 |
| PF | 9 | 0 | 0 | 0.627 | 0.761 | 0.600 | 0.369 | 0.371 | 0.375 | 0.444 | 0.429 | 0.145 | 0.285 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.967 | 0.930 | 0.942 | 0.576 | 0.295 | 0.350 | 0.750 | 0.309 | 0.234 | 0.293 |
| think tank | 9 | 0 | 0 | 0.631 | 0.766 | 0.607 | 0.309 | 0.281 | 0.232 | 0.333 | 0.321 | 0.159 | 0.211 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.415 | 0.718 | 0.882 | 0.000 | 0.718 | 0.295 | 0.622 |
| unknown | 5 | 0 | 0 | 0.679 | 0.927 | 0.747 | 0.510 | 0.562 | 0.586 | 0.600 | 0.582 | 0.338 | 0.349 |

## Cards

20 cards (20 cases), 44 calls, 4 repairs, tokens 238573 in and 45297 out, cost 1.097235 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.674 | 0.805 | 0.758 | 0.125 | 0.222 | tangential | - | - |
| ld-006 | LD | news | dev | 0.888 | 1.000 | 0.941 | 0.173 | 0.183 | 0.174 | direct | - | - |
| ld-009 | LD | government | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| ld-013 | LD | unknown | dev | 0.618 | 1.000 | 0.764 | 0.520 | 0.579 | 0.688 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.342 | 0.099 | 0.075 | partial | - | - |
| ld-017 | LD | think tank | dev | 0.825 | 1.000 | 0.904 | 0.355 | 0.269 | 0.278 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 1.000 | 1.000 | 0.510 | 0.467 | 0.474 | partial | - | - |
| pf-008 | PF | unknown | dev | 0.913 | 0.677 | 0.777 | 0.398 | 0.381 | 0.600 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.216 | 0.355 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.251 | 0.301 | 0.143 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.382 | 0.956 | 0.546 | 0.405 | 0.801 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 0.989 | 1.000 | 0.995 | 1.000 | 0.119 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.342 | 0.549 | 0.400 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.415 | 0.718 | 0.882 | partial | - | - |
| pf-033 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.374 | 1.000 | 0.544 | 0.380 | 0.626 | 0.500 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.482 | 1.000 | 0.651 | 0.503 | 0.578 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.791 | 0.777 | 0.800 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 1.000 | 1.000 | 0.727 | 0.472 | 0.500 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.184 | 0.195 | 0.071 | direct | - | - |
