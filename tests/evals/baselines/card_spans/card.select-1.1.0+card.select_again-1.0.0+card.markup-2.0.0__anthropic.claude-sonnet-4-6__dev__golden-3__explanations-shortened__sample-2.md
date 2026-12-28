# Card span evaluation

card.select 1.1.0, card.select_again 1.0.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). Split `dev`, mode `replay`, 2026-12-27, commit `ebd6fd551778`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

Explanations shortened: 2 answers whose only fault was a too-long explanation, kept with no repair (rule revision 1).

Passages far apart: asked for one passage 1 (kept 1) (rule revision 1).

unsupported_text_rate: 0 (0 of 27 cards with evidence; 0 of 80287 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.847 | 0.640 | 0.680 | 0.460 | 0.523 | 0.574 | 0.889 | 0.768 | 0.283 | 0.415 |
| dev | 27 | 0 | 0 | 0.847 | 0.640 | 0.680 | 0.460 | 0.523 | 0.574 | 0.889 | 0.768 | 0.283 | 0.415 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.782 | 0.683 | 0.729 | 0.400 | 0.485 | 0.587 | 0.889 | 0.679 | 0.236 | 0.383 |
| dev | 27 | 0 | 0 | 0.782 | 0.683 | 0.729 | 0.400 | 0.485 | 0.587 | 0.889 | 0.679 | 0.236 | 0.383 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.902 | 0.592 | 0.683 | 0.545 | 0.527 | 0.491 | 1.000 | 0.800 | 0.331 | 0.330 |
| LD | 10 | 0 | 0 | 0.938 | 0.750 | 0.791 | 0.445 | 0.557 | 0.675 | 0.800 | 0.746 | 0.292 | 0.435 |
| PF | 9 | 0 | 0 | 0.696 | 0.561 | 0.554 | 0.401 | 0.482 | 0.530 | 0.889 | 0.764 | 0.224 | 0.476 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 1.000 | 0.657 | 0.754 | 0.434 | 0.457 | 0.541 | 0.833 | 0.724 | 0.251 | 0.334 |
| think tank | 14 | 0 | 0 | 0.795 | 0.738 | 0.720 | 0.435 | 0.597 | 0.655 | 0.929 | 0.773 | 0.270 | 0.492 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | 0.000 | 0.655 | 0.292 | 0.296 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.948 | 0.404 | 0.551 | 0.613 | 0.473 | 0.442 | 1.000 | 0.829 | 0.407 | 0.388 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.902 | 0.592 | 0.683 | 0.545 | 0.527 | 0.491 | 1.000 | 0.800 | 0.331 | 0.330 |
| LD | 10 | 0 | 0 | 0.938 | 0.750 | 0.791 | 0.445 | 0.557 | 0.675 | 0.800 | 0.746 | 0.292 | 0.435 |
| PF | 9 | 0 | 0 | 0.696 | 0.561 | 0.554 | 0.401 | 0.482 | 0.530 | 0.889 | 0.764 | 0.224 | 0.476 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 1.000 | 0.657 | 0.754 | 0.434 | 0.457 | 0.541 | 0.833 | 0.724 | 0.251 | 0.334 |
| think tank | 14 | 0 | 0 | 0.795 | 0.738 | 0.720 | 0.435 | 0.597 | 0.655 | 0.929 | 0.773 | 0.270 | 0.492 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | 0.000 | 0.655 | 0.292 | 0.296 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.948 | 0.404 | 0.551 | 0.613 | 0.473 | 0.442 | 1.000 | 0.829 | 0.407 | 0.388 |

## Cards

27 cards (27 cases), 57 calls, 2 repairs, tokens 278053 in and 36318 out, cost 1.378929 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 0.586 | 1.000 | 0.739 | 0.507 | 1.000 | 1.000 | direct | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.411 | 0.729 | 0.870 | partial | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.487 | 0.655 | 0.614 | 0.440 | 0.438 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.127 | 0.225 | 0.409 | 0.124 | 0.088 | direct | - | - |
| ld-017 | LD | think tank | dev | 0.998 | 1.000 | 0.999 | 0.322 | 0.490 | 0.694 | direct | - | - |
| ld-020 | LD | think tank | dev | 1.000 | 0.770 | 0.870 | 0.462 | 0.493 | 1.000 | direct | - | - |
| ld-021 | LD | think tank | dev | 1.000 | 0.791 | 0.883 | 0.512 | 0.587 | 0.700 | direct | - | - |
| ld-023 | LD | news | dev | 1.000 | 0.782 | 0.878 | 0.200 | 0.490 | 0.625 | direct | - | - |
| ld-024 | LD | think tank | dev | 0.808 | 0.749 | 0.778 | 0.350 | 0.563 | 0.500 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.663 | 0.623 | 0.842 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.743 | 0.188 | 0.300 | 0.340 | 0.391 | 0.600 | direct | - | - |
| pf-010 | PF | think tank | dev | 0.467 | 0.129 | 0.202 | 0.193 | 0.325 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.364 | 0.466 | 0.714 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.571 | 0.727 | 0.826 | 0.584 | 0.333 | direct | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.831 | 0.908 | 0.550 | 0.241 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.196 | 1.000 | 0.327 | 0.185 | 0.705 | 0.750 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.491 | 1.000 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.365 | 0.420 | 0.390 | 0.340 | 0.582 | 0.375 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.557 | 0.622 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.505 | 0.535 | 0.520 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.221 | 0.362 | 0.729 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 0.418 | 0.589 | 0.545 | 0.399 | 0.429 | direct | - | - |
| policy-018 | Policy | think tank | dev | 0.969 | 0.830 | 0.894 | 0.609 | 0.753 | 0.667 | direct | - | - |
| policy-019 | Policy | news | dev | 1.000 | 0.877 | 0.934 | 0.529 | 0.623 | 0.600 | direct | - | - |
| policy-021 | Policy | think tank | dev | 0.886 | 0.887 | 0.887 | 0.544 | 0.371 | 0.500 | direct | - | - |
