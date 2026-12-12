# Card span evaluation

card.select 1.1.0, card.markup 1.1.0, model.repair 1.0.0 on `claude-sonnet-5-5` (provider `anthropic_api`, route `complex_reasoning`, max_tokens 16384, effort medium, temperature the route's default). Split `dev`, mode `replay`, 2026-12-12, commit `3af421d8bae5`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 33722 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.823 | 0.460 | 0.534 | 0.635 | 0.157 | 0.220 | 0.450 | 0.301 | 0.520 | 0.120 |
| dev | 20 | 0 | 0 | 0.823 | 0.460 | 0.534 | 0.635 | 0.157 | 0.220 | 0.450 | 0.301 | 0.520 | 0.120 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.772 | 0.350 | 0.482 | 0.585 | 0.116 | 0.167 | 0.450 | 0.256 | 0.455 | 0.093 |
| dev | 20 | 0 | 0 | 0.772 | 0.350 | 0.482 | 0.585 | 0.116 | 0.167 | 0.450 | 0.256 | 0.455 | 0.093 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 1.000 | 0.670 | 0.790 | 0.787 | 0.159 | 0.184 | 0.600 | 0.201 | 0.690 | 0.098 |
| LD | 6 | 0 | 0 | 1.000 | 0.417 | 0.538 | 0.692 | 0.118 | 0.164 | 0.000 | 0.265 | 0.551 | 0.100 |
| PF | 9 | 0 | 0 | 0.607 | 0.371 | 0.390 | 0.513 | 0.182 | 0.285 | 0.667 | 0.403 | 0.391 | 0.149 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 1.000 | 0.338 | 0.493 | 0.749 | 0.089 | 0.117 | 0.500 | 0.265 | 0.421 | 0.070 |
| think tank | 9 | 0 | 0 | 0.851 | 0.524 | 0.555 | 0.664 | 0.199 | 0.275 | 0.333 | 0.326 | 0.611 | 0.118 |
| government | 1 | 0 | 0 | 0.999 | 0.824 | 0.903 | 0.635 | 0.111 | 0.167 | 0.000 | 0.120 | 0.379 | 0.148 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.762 | 0.461 | 0.562 | 0.620 | 0.176 | 0.239 | 0.600 | 0.324 | 0.549 | 0.172 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 1.000 | 0.670 | 0.790 | 0.787 | 0.159 | 0.184 | 0.600 | 0.201 | 0.690 | 0.098 |
| LD | 6 | 0 | 0 | 1.000 | 0.417 | 0.538 | 0.692 | 0.118 | 0.164 | 0.000 | 0.265 | 0.551 | 0.100 |
| PF | 9 | 0 | 0 | 0.607 | 0.371 | 0.390 | 0.513 | 0.182 | 0.285 | 0.667 | 0.403 | 0.391 | 0.149 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 1.000 | 0.338 | 0.493 | 0.749 | 0.089 | 0.117 | 0.500 | 0.265 | 0.421 | 0.070 |
| think tank | 9 | 0 | 0 | 0.851 | 0.524 | 0.555 | 0.664 | 0.199 | 0.275 | 0.333 | 0.326 | 0.611 | 0.118 |
| government | 1 | 0 | 0 | 0.999 | 0.824 | 0.903 | 0.635 | 0.111 | 0.167 | 0.000 | 0.120 | 0.379 | 0.148 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.762 | 0.461 | 0.562 | 0.620 | 0.176 | 0.239 | 0.600 | 0.324 | 0.549 | 0.172 |

## Cards

20 cards (20 cases), 40 calls, 0 repairs, tokens 205281 in and 45638 out, cost 0.866942 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.969 | 0.072 | 0.067 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.349 | 0.517 | 0.761 | 0.105 | 0.174 | partial | - | - |
| ld-009 | LD | government | dev | 0.999 | 0.824 | 0.903 | 0.635 | 0.111 | 0.167 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.757 | 0.862 | 0.574 | 0.292 | 0.438 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.285 | 0.443 | 0.659 | 0.091 | 0.057 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.556 | 0.035 | 0.083 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.797 | 0.101 | 0.132 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.809 | 0.244 | 0.375 | 0.617 | 0.175 | 0.300 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.195 | 0.327 | 0.248 | 0.486 | 0.500 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.792 | 0.610 | 0.689 | 0.406 | 0.253 | 0.286 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.187 | 0.316 | 1.000 | 0.062 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.315 | 0.874 | 0.463 | 1.000 | 0.230 | 0.400 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.549 | 0.634 | 0.589 | 0.551 | 0.329 | 0.667 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.999 | 0.515 | 0.680 | 0.891 | 0.066 | 0.125 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.707 | 0.828 | 0.992 | 0.288 | 0.360 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.577 | 0.098 | 0.120 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.597 | 0.748 | 0.918 | 0.122 | 0.100 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.558 | 0.218 | 0.214 | partial | - | - |
