# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-26, commit `f4d7bc227db9`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 55380 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.857 | 0.783 | 0.738 | 0.525 | 0.598 | 0.679 | 0.450 | 0.697 | 0.422 | 0.345 |
| dev | 20 | 0 | 0 | 0.857 | 0.783 | 0.738 | 0.525 | 0.598 | 0.679 | 0.450 | 0.697 | 0.422 | 0.345 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.800 | 0.594 | 0.682 | 0.505 | 0.483 | 0.639 | 0.450 | 0.687 | 0.423 | 0.307 |
| dev | 20 | 0 | 0 | 0.800 | 0.594 | 0.682 | 0.505 | 0.483 | 0.639 | 0.450 | 0.687 | 0.423 | 0.307 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.792 | 1.000 | 0.858 | 0.537 | 0.684 | 0.657 | 0.800 | 0.684 | 0.463 | 0.384 |
| LD | 6 | 0 | 0 | 0.999 | 0.593 | 0.674 | 0.571 | 0.488 | 0.600 | 0.000 | 0.766 | 0.443 | 0.240 |
| PF | 9 | 0 | 0 | 0.799 | 0.789 | 0.713 | 0.488 | 0.623 | 0.751 | 0.556 | 0.657 | 0.381 | 0.400 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.691 | 0.800 | 0.582 | 0.520 | 0.728 | 0.500 | 0.662 | 0.430 | 0.324 |
| think tank | 9 | 0 | 0 | 0.778 | 0.720 | 0.615 | 0.456 | 0.539 | 0.609 | 0.444 | 0.678 | 0.389 | 0.291 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.458 | 0.851 | 1.000 | 0.000 | 0.851 | 0.189 | 0.379 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.416 | 0.843 | 1.000 | 1.000 | 0.843 | 0.549 | 0.507 |
| unknown | 5 | 0 | 0 | 0.975 | 0.884 | 0.917 | 0.641 | 0.665 | 0.646 | 0.400 | 0.697 | 0.499 | 0.416 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.792 | 1.000 | 0.858 | 0.537 | 0.684 | 0.657 | 0.800 | 0.684 | 0.463 | 0.384 |
| LD | 6 | 0 | 0 | 0.999 | 0.593 | 0.674 | 0.571 | 0.488 | 0.600 | 0.000 | 0.766 | 0.443 | 0.240 |
| PF | 9 | 0 | 0 | 0.799 | 0.789 | 0.713 | 0.488 | 0.623 | 0.751 | 0.556 | 0.657 | 0.381 | 0.400 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.691 | 0.800 | 0.582 | 0.520 | 0.728 | 0.500 | 0.662 | 0.430 | 0.324 |
| think tank | 9 | 0 | 0 | 0.778 | 0.720 | 0.615 | 0.456 | 0.539 | 0.609 | 0.444 | 0.678 | 0.389 | 0.291 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.458 | 0.851 | 1.000 | 0.000 | 0.851 | 0.189 | 0.379 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.416 | 0.843 | 1.000 | 1.000 | 0.843 | 0.549 | 0.507 |
| unknown | 5 | 0 | 0 | 0.975 | 0.884 | 0.917 | 0.641 | 0.665 | 0.646 | 0.400 | 0.697 | 0.499 | 0.416 |

## Cards

20 cards (20 cases), 40 calls, 0 repairs, tokens 264659 in and 54957 out, cost 1.078888 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.849 | 0.168 | 0.289 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.552 | 0.711 | 0.571 | 0.665 | 0.870 | partial | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.458 | 0.851 | 1.000 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.568 | 0.749 | 0.812 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.462 | 0.373 | 0.434 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.520 | 0.121 | 0.194 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.602 | 0.573 | 0.711 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.878 | 0.466 | 0.609 | 0.403 | 0.605 | 0.800 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.451 | 0.622 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.444 | 0.695 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.981 | 0.759 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.679 | 0.279 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.306 | 0.852 | 1.000 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.416 | 0.843 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.562 | 1.000 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.578 | 1.000 | 0.732 | 0.419 | 0.679 | 0.500 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.676 | 0.885 | 0.920 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.615 | 0.761 | 0.880 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 1.000 | 1.000 | 0.577 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.398 | 0.767 | 0.786 | partial | - | - |
