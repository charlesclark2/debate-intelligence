# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-25, commit `ed9fc745e4a5`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 51706 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.838 | 0.708 | 0.673 | 0.529 | 0.493 | 0.619 | 0.400 | 0.604 | 0.425 | 0.341 |
| dev | 20 | 0 | 0 | 0.838 | 0.708 | 0.673 | 0.529 | 0.493 | 0.619 | 0.400 | 0.604 | 0.425 | 0.341 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.779 | 0.541 | 0.638 | 0.496 | 0.380 | 0.555 | 0.400 | 0.562 | 0.425 | 0.275 |
| dev | 20 | 0 | 0 | 0.779 | 0.541 | 0.638 | 0.496 | 0.380 | 0.555 | 0.400 | 0.562 | 0.425 | 0.275 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.764 | 0.772 | 0.701 | 0.613 | 0.653 | 0.640 | 0.600 | 0.738 | 0.511 | 0.339 |
| LD | 6 | 0 | 0 | 1.000 | 0.573 | 0.666 | 0.611 | 0.349 | 0.460 | 0.000 | 0.616 | 0.431 | 0.196 |
| PF | 9 | 0 | 0 | 0.770 | 0.763 | 0.661 | 0.428 | 0.501 | 0.724 | 0.556 | 0.522 | 0.367 | 0.450 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.751 | 0.844 | 0.518 | 0.312 | 0.483 | 0.500 | 0.370 | 0.382 | 0.236 |
| think tank | 9 | 0 | 0 | 0.763 | 0.645 | 0.559 | 0.462 | 0.467 | 0.572 | 0.222 | 0.606 | 0.407 | 0.328 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.528 | 0.536 | 0.750 | 0.000 | 0.845 | 0.300 | 0.367 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.465 | 0.775 | 0.941 | 1.000 | 0.775 | 0.517 | 0.507 |
| unknown | 5 | 0 | 0 | 0.924 | 0.743 | 0.768 | 0.672 | 0.622 | 0.692 | 0.600 | 0.705 | 0.491 | 0.388 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.764 | 0.772 | 0.701 | 0.613 | 0.653 | 0.640 | 0.600 | 0.738 | 0.511 | 0.339 |
| LD | 6 | 0 | 0 | 1.000 | 0.573 | 0.666 | 0.611 | 0.349 | 0.460 | 0.000 | 0.616 | 0.431 | 0.196 |
| PF | 9 | 0 | 0 | 0.770 | 0.763 | 0.661 | 0.428 | 0.501 | 0.724 | 0.556 | 0.522 | 0.367 | 0.450 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.751 | 0.844 | 0.518 | 0.312 | 0.483 | 0.500 | 0.370 | 0.382 | 0.236 |
| think tank | 9 | 0 | 0 | 0.763 | 0.645 | 0.559 | 0.462 | 0.467 | 0.572 | 0.222 | 0.606 | 0.407 | 0.328 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.528 | 0.536 | 0.750 | 0.000 | 0.845 | 0.300 | 0.367 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.465 | 0.775 | 0.941 | 1.000 | 0.775 | 0.517 | 0.507 |
| unknown | 5 | 0 | 0 | 0.924 | 0.743 | 0.768 | 0.672 | 0.622 | 0.692 | 0.600 | 0.705 | 0.491 | 0.388 |

## Cards

20 cards (20 cases), 40 calls, 0 repairs, tokens 261410 in and 54142 out, cost 1.06424 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.886 | 0.145 | 0.244 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.272 | 0.169 | 0.304 | partial | - | - |
| ld-009 | LD | government | dev | 0.998 | 0.632 | 0.774 | 0.528 | 0.536 | 0.750 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.678 | 0.866 | 1.000 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.704 | 0.268 | 0.264 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.597 | 0.112 | 0.194 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.642 | 0.399 | 0.553 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.466 | 0.636 | 0.493 | 0.491 | 0.800 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.216 | 0.355 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.502 | 0.695 | 1.000 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.623 | 0.956 | 0.754 | 0.546 | 0.531 | 0.500 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.399 | 0.113 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.293 | 0.655 | 1.000 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.465 | 0.775 | 0.941 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.513 | 0.848 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.345 | 0.582 | 0.375 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.691 | 0.892 | 0.960 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.695 | 0.696 | 0.880 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.952 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.383 | 0.767 | 0.786 | partial | - | - |
