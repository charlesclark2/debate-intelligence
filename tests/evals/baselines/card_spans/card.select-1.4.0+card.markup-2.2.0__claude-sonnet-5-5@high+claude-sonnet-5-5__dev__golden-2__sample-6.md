# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-25, commit `62c6db0f27e5`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 47045 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.894 | 0.724 | 0.709 | 0.608 | 0.478 | 0.585 | 0.450 | 0.635 | 0.452 | 0.324 |
| dev | 20 | 0 | 0 | 0.894 | 0.724 | 0.709 | 0.608 | 0.478 | 0.585 | 0.450 | 0.635 | 0.452 | 0.324 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.852 | 0.538 | 0.660 | 0.587 | 0.374 | 0.526 | 0.450 | 0.573 | 0.434 | 0.275 |
| dev | 20 | 0 | 0 | 0.852 | 0.538 | 0.660 | 0.587 | 0.374 | 0.526 | 0.450 | 0.573 | 0.434 | 0.275 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.916 | 0.858 | 0.838 | 0.724 | 0.550 | 0.590 | 0.800 | 0.631 | 0.552 | 0.255 |
| LD | 6 | 0 | 0 | 0.999 | 0.584 | 0.666 | 0.581 | 0.407 | 0.449 | 0.167 | 0.650 | 0.398 | 0.220 |
| PF | 9 | 0 | 0 | 0.812 | 0.742 | 0.666 | 0.561 | 0.484 | 0.684 | 0.444 | 0.626 | 0.430 | 0.444 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.661 | 0.773 | 0.598 | 0.394 | 0.531 | 0.750 | 0.513 | 0.338 | 0.262 |
| think tank | 9 | 0 | 0 | 0.847 | 0.707 | 0.651 | 0.514 | 0.408 | 0.552 | 0.333 | 0.599 | 0.416 | 0.306 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.545 | 0.609 | 0.667 | 0.000 | 0.609 | 0.286 | 0.296 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.662 | 0.769 | 0.941 | 1.000 | 0.769 | 0.675 | 0.605 |
| unknown | 5 | 0 | 0 | 1.000 | 0.694 | 0.759 | 0.786 | 0.585 | 0.591 | 0.400 | 0.769 | 0.575 | 0.341 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.916 | 0.858 | 0.838 | 0.724 | 0.550 | 0.590 | 0.800 | 0.631 | 0.552 | 0.255 |
| LD | 6 | 0 | 0 | 0.999 | 0.584 | 0.666 | 0.581 | 0.407 | 0.449 | 0.167 | 0.650 | 0.398 | 0.220 |
| PF | 9 | 0 | 0 | 0.812 | 0.742 | 0.666 | 0.561 | 0.484 | 0.684 | 0.444 | 0.626 | 0.430 | 0.444 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.661 | 0.773 | 0.598 | 0.394 | 0.531 | 0.750 | 0.513 | 0.338 | 0.262 |
| think tank | 9 | 0 | 0 | 0.847 | 0.707 | 0.651 | 0.514 | 0.408 | 0.552 | 0.333 | 0.599 | 0.416 | 0.306 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.545 | 0.609 | 0.667 | 0.000 | 0.609 | 0.286 | 0.296 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.662 | 0.769 | 0.941 | 1.000 | 0.769 | 0.675 | 0.605 |
| unknown | 5 | 0 | 0 | 1.000 | 0.694 | 0.759 | 0.786 | 0.585 | 0.591 | 0.400 | 0.769 | 0.575 | 0.341 |

## Cards

20 cards (20 cases), 42 calls, 2 repairs, tokens 266397 in and 27537 out, cost 0.808164 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.731 | 0.146 | 0.267 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.495 | 0.662 | 0.513 | 0.454 | 0.565 | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.545 | 0.609 | 0.667 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.680 | 0.875 | 0.812 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.507 | 0.246 | 0.189 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.510 | 0.112 | 0.194 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.741 | 0.505 | 0.632 | partial | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.223 | 0.365 | 0.662 | 0.391 | 0.600 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.337 | 0.504 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.459 | 0.691 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 1.000 | 0.531 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.428 | 0.600 | 0.640 | 0.148 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.265 | 0.518 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.662 | 0.769 | 0.941 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.622 | 0.807 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.784 | 0.549 | 0.500 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.703 | 0.657 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.732 | 0.728 | 0.840 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.883 | 0.470 | 0.400 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.591 | 1.000 | 0.743 | 0.516 | 0.343 | 0.571 | partial | - | - |
