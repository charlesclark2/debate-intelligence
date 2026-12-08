# Card span evaluation

card.select 1.2.0, card.markup 1.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (route `complex_reasoning`, max_tokens 16384, temperature the route's default). Split `dev`, mode `replay`, 2026-12-04, commit `405ee1af83b6`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 41103 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 2 | 0 | 0.671 | 0.425 | 0.458 | 0.365 | 0.297 | 0.351 | 0.700 | 0.528 | 0.204 | 0.184 |
| dev | 20 | 2 | 0 | 0.671 | 0.425 | 0.458 | 0.365 | 0.297 | 0.351 | 0.700 | 0.528 | 0.204 | 0.184 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 2 | 0 | 0.670 | 0.340 | 0.451 | 0.359 | 0.246 | 0.313 | 0.700 | 0.625 | 0.163 | 0.155 |
| dev | 20 | 2 | 0 | 0.670 | 0.340 | 0.451 | 0.359 | 0.246 | 0.313 | 0.700 | 0.625 | 0.163 | 0.155 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.828 | 0.393 | 0.505 | 0.634 | 0.409 | 0.416 | 1.000 | 0.765 | 0.361 | 0.173 |
| LD | 6 | 0 | 0 | 0.973 | 0.570 | 0.653 | 0.462 | 0.355 | 0.457 | 0.500 | 0.539 | 0.276 | 0.206 |
| PF | 9 | 2 | 0 | 0.384 | 0.346 | 0.301 | 0.151 | 0.196 | 0.232 | 0.667 | 0.350 | 0.052 | 0.175 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.961 | 0.407 | 0.533 | 0.431 | 0.236 | 0.268 | 1.000 | 0.588 | 0.177 | 0.158 |
| think tank | 9 | 1 | 0 | 0.646 | 0.454 | 0.441 | 0.371 | 0.296 | 0.374 | 0.778 | 0.469 | 0.259 | 0.232 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.441 | 0.744 | 0.917 | 0.000 | 0.744 | 0.145 | 0.154 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 1 | 0 | 0.555 | 0.355 | 0.411 | 0.360 | 0.317 | 0.318 | 0.400 | 0.546 | 0.174 | 0.156 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.828 | 0.393 | 0.505 | 0.634 | 0.409 | 0.416 | 1.000 | 0.765 | 0.361 | 0.173 |
| LD | 6 | 0 | 0 | 0.973 | 0.570 | 0.653 | 0.462 | 0.355 | 0.457 | 0.500 | 0.539 | 0.276 | 0.206 |
| PF | 9 | 2 | 0 | 0.384 | 0.346 | 0.301 | 0.151 | 0.196 | 0.232 | 0.667 | 0.350 | 0.052 | 0.175 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.961 | 0.407 | 0.533 | 0.431 | 0.236 | 0.268 | 1.000 | 0.588 | 0.177 | 0.158 |
| think tank | 9 | 1 | 0 | 0.646 | 0.454 | 0.441 | 0.371 | 0.296 | 0.374 | 0.778 | 0.469 | 0.259 | 0.232 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.441 | 0.744 | 0.917 | 0.000 | 0.744 | 0.145 | 0.154 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 1 | 0 | 0.555 | 0.355 | 0.411 | 0.360 | 0.317 | 0.318 | 0.400 | 0.546 | 0.174 | 0.156 |

## Cards

20 cards (20 cases), 49 calls, 9 repairs, tokens 208315 in and 29833 out, cost 1.07244 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.692 | 0.107 | 0.200 | partial | - | - |
| ld-006 | LD | news | dev | 0.846 | 0.689 | 0.759 | 0.221 | 0.299 | 0.348 | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.441 | 0.744 | 0.917 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.547 | 0.686 | 0.750 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.222 | 0.363 | 0.430 | 0.052 | 0.057 | direct | - | - |
| ld-017 | LD | think tank | dev | 0.999 | 0.324 | 0.489 | 0.445 | 0.241 | 0.472 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | MODEL_OUTPUT_INVALID | - |
| pf-008 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | MODEL_OUTPUT_INVALID | - |
| pf-010 | PF | think tank | dev | 0.648 | 0.189 | 0.293 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.313 | 0.407 | 0.500 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.187 | 0.316 | 0.526 | 0.174 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.356 | 1.000 | 0.525 | 0.263 | 0.642 | 0.800 | direct | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.586 | 0.735 | 0.652 | 0.253 | 0.543 | 0.556 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.365 | 0.420 | 0.390 | 0.387 | 0.516 | 0.625 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.661 | 0.574 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.548 | 0.420 | 0.400 | direct | - | - |
| policy-014 | Policy | unknown | dev | 0.774 | 0.221 | 0.343 | 0.590 | 0.324 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 0.238 | 0.385 | 0.984 | 0.211 | 0.214 | direct | - | - |
