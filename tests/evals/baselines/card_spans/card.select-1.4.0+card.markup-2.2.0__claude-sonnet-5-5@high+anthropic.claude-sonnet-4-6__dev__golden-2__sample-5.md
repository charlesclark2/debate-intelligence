# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `dev`, mode `replay`, 2026-12-25, commit `d579b512f0b8`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 55380 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.857 | 0.783 | 0.738 | 0.515 | 0.589 | 0.653 | 0.450 | 0.695 | 0.329 | 0.471 |
| dev | 20 | 0 | 0 | 0.857 | 0.783 | 0.738 | 0.515 | 0.589 | 0.653 | 0.450 | 0.695 | 0.329 | 0.471 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.800 | 0.594 | 0.682 | 0.475 | 0.456 | 0.566 | 0.450 | 0.649 | 0.308 | 0.414 |
| dev | 20 | 0 | 0 | 0.800 | 0.594 | 0.682 | 0.475 | 0.456 | 0.566 | 0.450 | 0.649 | 0.308 | 0.414 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.792 | 1.000 | 0.858 | 0.518 | 0.694 | 0.742 | 0.800 | 0.694 | 0.363 | 0.446 |
| LD | 6 | 0 | 0 | 0.999 | 0.593 | 0.674 | 0.569 | 0.441 | 0.477 | 0.000 | 0.669 | 0.367 | 0.344 |
| PF | 9 | 0 | 0 | 0.799 | 0.789 | 0.713 | 0.478 | 0.629 | 0.728 | 0.556 | 0.712 | 0.279 | 0.583 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.691 | 0.800 | 0.598 | 0.488 | 0.607 | 0.500 | 0.619 | 0.319 | 0.388 |
| think tank | 9 | 0 | 0 | 0.778 | 0.720 | 0.615 | 0.428 | 0.551 | 0.644 | 0.444 | 0.716 | 0.290 | 0.456 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.535 | 0.552 | 0.583 | 0.000 | 0.552 | 0.185 | 0.367 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.382 | 0.843 | 1.000 | 1.000 | 0.843 | 0.438 | 0.804 |
| unknown | 5 | 0 | 0 | 0.975 | 0.884 | 0.917 | 0.629 | 0.695 | 0.640 | 0.400 | 0.715 | 0.414 | 0.504 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.792 | 1.000 | 0.858 | 0.518 | 0.694 | 0.742 | 0.800 | 0.694 | 0.363 | 0.446 |
| LD | 6 | 0 | 0 | 0.999 | 0.593 | 0.674 | 0.569 | 0.441 | 0.477 | 0.000 | 0.669 | 0.367 | 0.344 |
| PF | 9 | 0 | 0 | 0.799 | 0.789 | 0.713 | 0.478 | 0.629 | 0.728 | 0.556 | 0.712 | 0.279 | 0.583 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.691 | 0.800 | 0.598 | 0.488 | 0.607 | 0.500 | 0.619 | 0.319 | 0.388 |
| think tank | 9 | 0 | 0 | 0.778 | 0.720 | 0.615 | 0.428 | 0.551 | 0.644 | 0.444 | 0.716 | 0.290 | 0.456 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.535 | 0.552 | 0.583 | 0.000 | 0.552 | 0.185 | 0.367 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.382 | 0.843 | 1.000 | 1.000 | 0.843 | 0.438 | 0.804 |
| unknown | 5 | 0 | 0 | 0.975 | 0.884 | 0.917 | 0.629 | 0.695 | 0.640 | 0.400 | 0.715 | 0.414 | 0.504 |

## Cards

20 cards (20 cases), 40 calls, 0 repairs, tokens 248885 in and 28516 out, cost 0.949436 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.744 | 0.154 | 0.200 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.552 | 0.711 | 0.501 | 0.548 | 0.696 | partial | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.535 | 0.552 | 0.583 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.583 | 0.950 | 1.000 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.473 | 0.357 | 0.245 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.579 | 0.083 | 0.139 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.559 | 0.587 | 0.711 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.878 | 0.466 | 0.609 | 0.293 | 0.391 | 0.600 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.451 | 0.622 | 0.090 | 0.508 | 0.500 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.404 | 0.466 | 0.714 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.981 | 0.759 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.747 | 0.284 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.278 | 0.824 | 0.800 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.382 | 0.843 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.562 | 1.000 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.578 | 1.000 | 0.732 | 0.328 | 0.711 | 0.875 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.601 | 0.893 | 0.800 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.669 | 0.761 | 0.880 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 1.000 | 1.000 | 0.687 | 0.481 | 0.300 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.304 | 0.624 | 0.857 | partial | - | - |
