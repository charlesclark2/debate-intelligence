# Card span evaluation

card.select 1.4.0, card.markup 2.2.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-26, commit `f4d7bc227db9`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 20 cards with evidence; 0 of 47045 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.894 | 0.724 | 0.709 | 0.543 | 0.554 | 0.647 | 0.450 | 0.726 | 0.470 | 0.336 |
| dev | 20 | 0 | 0 | 0.894 | 0.724 | 0.709 | 0.543 | 0.554 | 0.647 | 0.450 | 0.726 | 0.470 | 0.336 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 20 | 0 | 0 | 0.852 | 0.538 | 0.660 | 0.516 | 0.451 | 0.590 | 0.450 | 0.691 | 0.455 | 0.296 |
| dev | 20 | 0 | 0 | 0.852 | 0.538 | 0.660 | 0.516 | 0.451 | 0.590 | 0.450 | 0.691 | 0.455 | 0.296 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.916 | 0.858 | 0.838 | 0.613 | 0.673 | 0.660 | 0.800 | 0.730 | 0.601 | 0.341 |
| LD | 6 | 0 | 0 | 0.999 | 0.584 | 0.666 | 0.546 | 0.413 | 0.539 | 0.167 | 0.687 | 0.449 | 0.265 |
| PF | 9 | 0 | 0 | 0.812 | 0.742 | 0.666 | 0.501 | 0.581 | 0.720 | 0.444 | 0.752 | 0.404 | 0.385 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.661 | 0.773 | 0.516 | 0.430 | 0.555 | 0.750 | 0.599 | 0.332 | 0.223 |
| think tank | 9 | 0 | 0 | 0.847 | 0.707 | 0.651 | 0.496 | 0.538 | 0.645 | 0.333 | 0.761 | 0.439 | 0.314 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.420 | 0.634 | 0.917 | 0.000 | 0.634 | 0.298 | 0.538 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.383 | 0.843 | 1.000 | 1.000 | 0.843 | 0.504 | 0.571 |
| unknown | 5 | 0 | 0 | 1.000 | 0.694 | 0.759 | 0.704 | 0.607 | 0.583 | 0.400 | 0.766 | 0.636 | 0.355 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.916 | 0.858 | 0.838 | 0.613 | 0.673 | 0.660 | 0.800 | 0.730 | 0.601 | 0.341 |
| LD | 6 | 0 | 0 | 0.999 | 0.584 | 0.666 | 0.546 | 0.413 | 0.539 | 0.167 | 0.687 | 0.449 | 0.265 |
| PF | 9 | 0 | 0 | 0.812 | 0.742 | 0.666 | 0.501 | 0.581 | 0.720 | 0.444 | 0.752 | 0.404 | 0.385 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.661 | 0.773 | 0.516 | 0.430 | 0.555 | 0.750 | 0.599 | 0.332 | 0.223 |
| think tank | 9 | 0 | 0 | 0.847 | 0.707 | 0.651 | 0.496 | 0.538 | 0.645 | 0.333 | 0.761 | 0.439 | 0.314 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.420 | 0.634 | 0.917 | 0.000 | 0.634 | 0.298 | 0.538 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.383 | 0.843 | 1.000 | 1.000 | 0.843 | 0.504 | 0.571 |
| unknown | 5 | 0 | 0 | 1.000 | 0.694 | 0.759 | 0.704 | 0.607 | 0.583 | 0.400 | 0.766 | 0.636 | 0.355 |

## Cards

20 cards (20 cases), 40 calls, 0 repairs, tokens 257613 in and 51171 out, cost 1.026936 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.849 | 0.168 | 0.289 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.495 | 0.662 | 0.468 | 0.449 | 0.609 | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.420 | 0.634 | 0.917 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.568 | 0.749 | 0.812 | partial | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.454 | 0.357 | 0.415 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.520 | 0.121 | 0.194 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.582 | 0.511 | 0.658 | partial | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.223 | 0.365 | 0.405 | 0.391 | 0.600 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.337 | 0.504 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.570 | 0.695 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.956 | 0.977 | 0.981 | 0.759 | 0.500 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.428 | 0.600 | 0.692 | 0.295 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.344 | 0.852 | 1.000 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.383 | 0.843 | 1.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.552 | 0.884 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.437 | 0.841 | 0.875 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.661 | 0.806 | 0.800 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.451 | 0.621 | 0.640 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.905 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.591 | 1.000 | 0.743 | 0.611 | 0.767 | 0.786 | partial | - | - |
