# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `dev`, mode `replay`, 2026-12-25, commit `d579b512f0b8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 51706 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.838 | 0.708 | 0.673 | 0.484 | 0.564 | 0.644 | 0.400 | 0.687 | 0.304 | 0.487 |
| dev | 20 | 0 | 0 | 0.838 | 0.708 | 0.673 | 0.484 | 0.564 | 0.644 | 0.400 | 0.687 | 0.304 | 0.487 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.779 | 0.541 | 0.638 | 0.454 | 0.448 | 0.588 | 0.400 | 0.662 | 0.288 | 0.415 |
| dev | 20 | 0 | 0 | 0.779 | 0.541 | 0.638 | 0.454 | 0.448 | 0.588 | 0.400 | 0.662 | 0.288 | 0.415 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.764 | 0.772 | 0.701 | 0.586 | 0.717 | 0.696 | 0.600 | 0.804 | 0.340 | 0.464 |
| LD | 6 | 0 | 0 | 1.000 | 0.573 | 0.666 | 0.517 | 0.455 | 0.531 | 0.000 | 0.759 | 0.332 | 0.325 |
| PF | 9 | 0 | 0 | 0.770 | 0.763 | 0.661 | 0.405 | 0.552 | 0.697 | 0.556 | 0.575 | 0.261 | 0.624 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.751 | 0.844 | 0.552 | 0.514 | 0.624 | 0.500 | 0.605 | 0.274 | 0.464 |
| think tank | 9 | 0 | 0 | 0.763 | 0.645 | 0.559 | 0.407 | 0.524 | 0.595 | 0.222 | 0.674 | 0.263 | 0.456 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.420 | 0.634 | 0.917 | 0.000 | 1.000 | 0.202 | 0.402 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.353 | 0.843 | 1.000 | 1.000 | 0.843 | 0.415 | 0.804 |
| unknown | 5 | 0 | 0 | 0.924 | 0.743 | 0.768 | 0.606 | 0.606 | 0.620 | 0.600 | 0.683 | 0.395 | 0.512 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.764 | 0.772 | 0.701 | 0.586 | 0.717 | 0.696 | 0.600 | 0.804 | 0.340 | 0.464 |
| LD | 6 | 0 | 0 | 1.000 | 0.573 | 0.666 | 0.517 | 0.455 | 0.531 | 0.000 | 0.759 | 0.332 | 0.325 |
| PF | 9 | 0 | 0 | 0.770 | 0.763 | 0.661 | 0.405 | 0.552 | 0.697 | 0.556 | 0.575 | 0.261 | 0.624 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.751 | 0.844 | 0.552 | 0.514 | 0.624 | 0.500 | 0.605 | 0.274 | 0.464 |
| think tank | 9 | 0 | 0 | 0.763 | 0.645 | 0.559 | 0.407 | 0.524 | 0.595 | 0.222 | 0.674 | 0.263 | 0.456 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.420 | 0.634 | 0.917 | 0.000 | 1.000 | 0.202 | 0.402 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.353 | 0.843 | 1.000 | 1.000 | 0.843 | 0.415 | 0.804 |
| unknown | 5 | 0 | 0 | 0.924 | 0.743 | 0.768 | 0.606 | 0.606 | 0.620 | 0.600 | 0.683 | 0.395 | 0.512 |

## Cards

20 cards (20 cases), 40 calls, 0 repairs, tokens 245930 in and 28005 out, cost 0.935051 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.744 | 0.154 | 0.200 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.328 | 0.512 | 0.609 | partial | - | - |
| ld-009 | LD | government | dev | 0.998 | 0.632 | 0.774 | 0.420 | 0.634 | 0.917 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.583 | 0.950 | 1.000 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.509 | 0.356 | 0.264 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.520 | 0.121 | 0.194 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.459 | 0.601 | 0.763 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.466 | 0.636 | 0.450 | 0.391 | 0.600 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.216 | 0.355 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.467 | 0.466 | 0.714 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.623 | 0.956 | 0.754 | 0.490 | 0.465 | 0.500 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.675 | 0.199 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.319 | 1.000 | 1.000 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.353 | 0.843 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.430 | 1.000 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.382 | 0.650 | 0.625 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.601 | 0.893 | 0.800 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.698 | 0.988 | 1.000 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.905 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.346 | 0.723 | 0.857 | partial | - | - |
