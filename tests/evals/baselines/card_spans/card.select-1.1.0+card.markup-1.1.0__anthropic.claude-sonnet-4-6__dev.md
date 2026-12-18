# Card span evaluation

card.select 1.1.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (route `complex_reasoning`, max_tokens 16384, temperature the route's default). Split `dev`, mode `replay`, 2026-12-04, commit `d76ed13063d2`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 44495 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.729 | 0.531 | 0.515 | 0.383 | 0.401 | 0.447 | 0.750 | 0.652 | 0.181 | 0.209 |
| dev | 20 | 0 | 0 | 0.729 | 0.531 | 0.515 | 0.383 | 0.401 | 0.447 | 0.750 | 0.652 | 0.181 | 0.209 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.646 | 0.387 | 0.484 | 0.354 | 0.312 | 0.410 | 0.750 | 0.638 | 0.148 | 0.178 |
| dev | 20 | 0 | 0 | 0.646 | 0.387 | 0.484 | 0.354 | 0.312 | 0.410 | 0.750 | 0.638 | 0.148 | 0.178 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.791 | 0.546 | 0.582 | 0.517 | 0.404 | 0.362 | 1.000 | 0.651 | 0.214 | 0.160 |
| LD | 6 | 0 | 0 | 0.921 | 0.515 | 0.594 | 0.431 | 0.322 | 0.432 | 0.500 | 0.563 | 0.284 | 0.193 |
| PF | 9 | 0 | 0 | 0.566 | 0.533 | 0.424 | 0.276 | 0.451 | 0.512 | 0.778 | 0.729 | 0.084 | 0.251 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.930 | 0.327 | 0.452 | 0.452 | 0.238 | 0.283 | 0.750 | 0.636 | 0.174 | 0.139 |
| think tank | 9 | 0 | 0 | 0.663 | 0.594 | 0.541 | 0.312 | 0.417 | 0.423 | 0.778 | 0.616 | 0.141 | 0.211 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.623 | 0.571 | 0.917 | 1.000 | 0.571 | 0.356 | 0.124 |
| journal | 1 | 0 | 0 | 0.139 | 1.000 | 0.244 | 0.195 | 1.000 | 1.000 | 1.000 | 1.000 | 0.080 | 0.240 |
| unknown | 5 | 0 | 0 | 0.753 | 0.393 | 0.475 | 0.445 | 0.348 | 0.386 | 0.600 | 0.672 | 0.244 | 0.256 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.791 | 0.546 | 0.582 | 0.517 | 0.404 | 0.362 | 1.000 | 0.651 | 0.214 | 0.160 |
| LD | 6 | 0 | 0 | 0.921 | 0.515 | 0.594 | 0.431 | 0.322 | 0.432 | 0.500 | 0.563 | 0.284 | 0.193 |
| PF | 9 | 0 | 0 | 0.566 | 0.533 | 0.424 | 0.276 | 0.451 | 0.512 | 0.778 | 0.729 | 0.084 | 0.251 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.930 | 0.327 | 0.452 | 0.452 | 0.238 | 0.283 | 0.750 | 0.636 | 0.174 | 0.139 |
| think tank | 9 | 0 | 0 | 0.663 | 0.594 | 0.541 | 0.312 | 0.417 | 0.423 | 0.778 | 0.616 | 0.141 | 0.211 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.623 | 0.571 | 0.917 | 1.000 | 0.571 | 0.356 | 0.124 |
| journal | 1 | 0 | 0 | 0.139 | 1.000 | 0.244 | 0.195 | 1.000 | 1.000 | 1.000 | 1.000 | 0.080 | 0.240 |
| unknown | 5 | 0 | 0 | 0.753 | 0.393 | 0.475 | 0.445 | 0.348 | 0.386 | 0.600 | 0.672 | 0.244 | 0.256 |

## Cards

20 cards (20 cases), 46 calls, 6 repairs, tokens 192256 in and 27697 out, cost 0.992223 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.419 | 0.096 | 0.178 | tangential | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.530 | 0.693 | 0.355 | 0.381 | 0.391 | partial | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.623 | 0.571 | 0.917 | direct | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.572 | 0.607 | 0.688 | partial | - | - |
| ld-016 | LD | news | dev | 0.722 | 0.057 | 0.106 | 0.295 | 0.038 | 0.057 | direct | - | - |
| ld-017 | LD | think tank | dev | 0.815 | 0.322 | 0.461 | 0.323 | 0.241 | 0.361 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.556 | 0.455 | 0.579 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.765 | 0.188 | 0.301 | 0.279 | 0.216 | 0.400 | direct | - | - |
| pf-010 | PF | think tank | dev | 0.467 | 0.090 | 0.151 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.371 | 0.642 | 0.214 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.187 | 0.316 | 0.592 | 0.134 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.356 | 1.000 | 0.525 | 0.257 | 0.772 | 0.900 | partial | - | - |
| pf-027 | PF | journal | dev | 0.139 | 1.000 | 0.244 | 0.195 | 1.000 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.510 | 0.735 | 0.602 | 0.237 | 0.841 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.260 | 0.420 | 0.321 | 0.298 | 0.521 | 0.500 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.609 | 0.590 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.565 | 0.397 | 0.400 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.221 | 0.362 | 0.766 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.694 | 1.000 | 0.820 | 0.347 | 0.182 | 0.071 | direct | - | - |
