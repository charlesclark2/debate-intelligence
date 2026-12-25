# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `dev`, mode `replay`, 2026-12-25, commit `d579b512f0b8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 47045 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.894 | 0.724 | 0.709 | 0.510 | 0.554 | 0.619 | 0.450 | 0.738 | 0.331 | 0.504 |
| dev | 20 | 0 | 0 | 0.894 | 0.724 | 0.709 | 0.510 | 0.554 | 0.619 | 0.450 | 0.738 | 0.331 | 0.504 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.852 | 0.538 | 0.660 | 0.488 | 0.446 | 0.582 | 0.450 | 0.683 | 0.335 | 0.440 |
| dev | 20 | 0 | 0 | 0.852 | 0.538 | 0.660 | 0.488 | 0.446 | 0.582 | 0.450 | 0.683 | 0.335 | 0.440 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.916 | 0.858 | 0.838 | 0.598 | 0.630 | 0.586 | 0.800 | 0.698 | 0.399 | 0.431 |
| LD | 6 | 0 | 0 | 0.999 | 0.584 | 0.666 | 0.512 | 0.490 | 0.586 | 0.167 | 0.801 | 0.365 | 0.408 |
| PF | 9 | 0 | 0 | 0.812 | 0.742 | 0.666 | 0.459 | 0.554 | 0.666 | 0.444 | 0.715 | 0.262 | 0.622 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.661 | 0.773 | 0.592 | 0.548 | 0.705 | 0.750 | 0.726 | 0.342 | 0.518 |
| think tank | 9 | 0 | 0 | 0.847 | 0.707 | 0.651 | 0.401 | 0.447 | 0.515 | 0.333 | 0.674 | 0.286 | 0.447 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.432 | 0.634 | 0.917 | 0.000 | 0.634 | 0.277 | 0.473 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.382 | 0.843 | 1.000 | 1.000 | 0.843 | 0.348 | 0.804 |
| unknown | 5 | 0 | 0 | 1.000 | 0.694 | 0.759 | 0.681 | 0.678 | 0.620 | 0.400 | 0.849 | 0.411 | 0.545 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.916 | 0.858 | 0.838 | 0.598 | 0.630 | 0.586 | 0.800 | 0.698 | 0.399 | 0.431 |
| LD | 6 | 0 | 0 | 0.999 | 0.584 | 0.666 | 0.512 | 0.490 | 0.586 | 0.167 | 0.801 | 0.365 | 0.408 |
| PF | 9 | 0 | 0 | 0.812 | 0.742 | 0.666 | 0.459 | 0.554 | 0.666 | 0.444 | 0.715 | 0.262 | 0.622 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.661 | 0.773 | 0.592 | 0.548 | 0.705 | 0.750 | 0.726 | 0.342 | 0.518 |
| think tank | 9 | 0 | 0 | 0.847 | 0.707 | 0.651 | 0.401 | 0.447 | 0.515 | 0.333 | 0.674 | 0.286 | 0.447 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.432 | 0.634 | 0.917 | 0.000 | 0.634 | 0.277 | 0.473 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.382 | 0.843 | 1.000 | 1.000 | 0.843 | 0.348 | 0.804 |
| unknown | 5 | 0 | 0 | 1.000 | 0.694 | 0.759 | 0.681 | 0.678 | 0.620 | 0.400 | 0.849 | 0.411 | 0.545 |

## Cards

20 cards (20 cases), 42 calls, 2 repairs, tokens 255607 in and 29419 out, cost 0.984317 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.678 | 0.168 | 0.289 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.495 | 0.662 | 0.506 | 0.704 | 0.870 | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.432 | 0.634 | 0.917 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.638 | 0.950 | 1.000 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.450 | 0.339 | 0.245 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.370 | 0.144 | 0.194 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.489 | 0.587 | 0.711 | partial | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.223 | 0.365 | 0.356 | 0.391 | 0.600 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.337 | 0.504 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.387 | 0.466 | 0.714 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.981 | 0.759 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.428 | 0.600 | 0.709 | 0.234 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.278 | 0.824 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.382 | 0.843 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.552 | 0.884 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.451 | 0.549 | 0.500 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.657 | 0.893 | 0.800 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.703 | 0.913 | 1.000 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.771 | 0.395 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.591 | 1.000 | 0.743 | 0.408 | 0.399 | 0.429 | partial | - | - |
