# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-25, commit `ed9fc745e4a5`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 47045 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.894 | 0.724 | 0.709 | 0.592 | 0.509 | 0.624 | 0.450 | 0.665 | 0.470 | 0.336 |
| dev | 20 | 0 | 0 | 0.894 | 0.724 | 0.709 | 0.592 | 0.509 | 0.624 | 0.450 | 0.665 | 0.470 | 0.336 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.852 | 0.538 | 0.660 | 0.564 | 0.405 | 0.563 | 0.450 | 0.620 | 0.455 | 0.296 |
| dev | 20 | 0 | 0 | 0.852 | 0.538 | 0.660 | 0.564 | 0.405 | 0.563 | 0.450 | 0.620 | 0.455 | 0.296 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.916 | 0.858 | 0.838 | 0.672 | 0.654 | 0.610 | 0.800 | 0.711 | 0.601 | 0.341 |
| LD | 6 | 0 | 0 | 0.999 | 0.584 | 0.666 | 0.631 | 0.382 | 0.529 | 0.167 | 0.627 | 0.449 | 0.265 |
| PF | 9 | 0 | 0 | 0.812 | 0.742 | 0.666 | 0.521 | 0.513 | 0.703 | 0.444 | 0.665 | 0.404 | 0.385 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.661 | 0.773 | 0.577 | 0.389 | 0.548 | 0.750 | 0.527 | 0.332 | 0.223 |
| think tank | 9 | 0 | 0 | 0.847 | 0.707 | 0.651 | 0.532 | 0.481 | 0.597 | 0.333 | 0.680 | 0.439 | 0.314 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.543 | 0.623 | 0.917 | 0.000 | 0.623 | 0.298 | 0.538 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.442 | 0.843 | 1.000 | 1.000 | 0.843 | 0.504 | 0.571 |
| unknown | 5 | 0 | 0 | 1.000 | 0.694 | 0.759 | 0.751 | 0.565 | 0.583 | 0.400 | 0.725 | 0.636 | 0.355 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.916 | 0.858 | 0.838 | 0.672 | 0.654 | 0.610 | 0.800 | 0.711 | 0.601 | 0.341 |
| LD | 6 | 0 | 0 | 0.999 | 0.584 | 0.666 | 0.631 | 0.382 | 0.529 | 0.167 | 0.627 | 0.449 | 0.265 |
| PF | 9 | 0 | 0 | 0.812 | 0.742 | 0.666 | 0.521 | 0.513 | 0.703 | 0.444 | 0.665 | 0.404 | 0.385 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.661 | 0.773 | 0.577 | 0.389 | 0.548 | 0.750 | 0.527 | 0.332 | 0.223 |
| think tank | 9 | 0 | 0 | 0.847 | 0.707 | 0.651 | 0.532 | 0.481 | 0.597 | 0.333 | 0.680 | 0.439 | 0.314 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.543 | 0.623 | 0.917 | 0.000 | 0.623 | 0.298 | 0.538 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.442 | 0.843 | 1.000 | 1.000 | 0.843 | 0.504 | 0.571 |
| unknown | 5 | 0 | 0 | 1.000 | 0.694 | 0.759 | 0.751 | 0.565 | 0.583 | 0.400 | 0.725 | 0.636 | 0.355 |

## Cards

20 cards (20 cases), 40 calls, 0 repairs, tokens 257613 in and 51171 out, cost 1.026936 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.885 | 0.144 | 0.244 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.495 | 0.662 | 0.543 | 0.434 | 0.609 | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.543 | 0.623 | 0.917 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.631 | 0.680 | 0.812 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.594 | 0.299 | 0.396 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.592 | 0.112 | 0.194 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.690 | 0.406 | 0.526 | partial | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.223 | 0.365 | 0.475 | 0.391 | 0.600 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.337 | 0.504 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.585 | 0.691 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 1.000 | 0.624 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.428 | 0.600 | 0.612 | 0.208 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.301 | 0.649 | 1.000 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.442 | 0.843 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.588 | 0.807 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.533 | 0.769 | 0.625 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.697 | 0.802 | 0.800 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.560 | 0.614 | 0.640 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.952 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.591 | 1.000 | 0.743 | 0.616 | 0.755 | 0.786 | partial | - | - |
