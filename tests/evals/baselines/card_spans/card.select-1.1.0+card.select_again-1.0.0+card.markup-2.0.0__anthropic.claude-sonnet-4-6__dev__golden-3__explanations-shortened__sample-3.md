# Card span evaluation

card.select 1.1.0, card.select_again 1.0.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). Split `dev`, mode `replay`, 2026-12-27, commit `ebd6fd551778`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

Explanations shortened: 3 answers whose only fault was a too-long explanation, kept with no repair (rule revision 1).

Passages far apart: asked for one passage 1 (kept 1) (rule revision 1).

unsupported_text_rate: 0 (0 of 27 cards with evidence; 0 of 80667 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.848 | 0.644 | 0.682 | 0.467 | 0.524 | 0.585 | 0.889 | 0.770 | 0.296 | 0.424 |
| dev | 27 | 0 | 0 | 0.848 | 0.644 | 0.682 | 0.467 | 0.524 | 0.585 | 0.889 | 0.770 | 0.296 | 0.424 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.783 | 0.687 | 0.732 | 0.406 | 0.485 | 0.600 | 0.889 | 0.677 | 0.244 | 0.390 |
| dev | 27 | 0 | 0 | 0.783 | 0.687 | 0.732 | 0.406 | 0.485 | 0.600 | 0.889 | 0.677 | 0.244 | 0.390 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.902 | 0.592 | 0.683 | 0.569 | 0.565 | 0.522 | 1.000 | 0.840 | 0.364 | 0.383 |
| LD | 10 | 0 | 0 | 0.940 | 0.760 | 0.797 | 0.434 | 0.529 | 0.679 | 0.800 | 0.718 | 0.301 | 0.422 |
| PF | 9 | 0 | 0 | 0.696 | 0.561 | 0.554 | 0.412 | 0.482 | 0.530 | 0.889 | 0.764 | 0.221 | 0.468 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 1.000 | 0.657 | 0.754 | 0.431 | 0.489 | 0.561 | 0.833 | 0.760 | 0.290 | 0.370 |
| think tank | 14 | 0 | 0 | 0.797 | 0.745 | 0.724 | 0.453 | 0.580 | 0.655 | 0.929 | 0.752 | 0.279 | 0.494 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | 0.000 | 0.655 | 0.292 | 0.296 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.948 | 0.404 | 0.551 | 0.602 | 0.486 | 0.480 | 1.000 | 0.854 | 0.410 | 0.393 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.902 | 0.592 | 0.683 | 0.569 | 0.565 | 0.522 | 1.000 | 0.840 | 0.364 | 0.383 |
| LD | 10 | 0 | 0 | 0.940 | 0.760 | 0.797 | 0.434 | 0.529 | 0.679 | 0.800 | 0.718 | 0.301 | 0.422 |
| PF | 9 | 0 | 0 | 0.696 | 0.561 | 0.554 | 0.412 | 0.482 | 0.530 | 0.889 | 0.764 | 0.221 | 0.468 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 1.000 | 0.657 | 0.754 | 0.431 | 0.489 | 0.561 | 0.833 | 0.760 | 0.290 | 0.370 |
| think tank | 14 | 0 | 0 | 0.797 | 0.745 | 0.724 | 0.453 | 0.580 | 0.655 | 0.929 | 0.752 | 0.279 | 0.494 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | 0.000 | 0.655 | 0.292 | 0.296 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.948 | 0.404 | 0.551 | 0.602 | 0.486 | 0.480 | 1.000 | 0.854 | 0.410 | 0.393 |

## Cards

27 cards (27 cases), 58 calls, 3 repairs, tokens 282397 in and 36669 out, cost 1.397226 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 0.586 | 1.000 | 0.739 | 0.486 | 0.802 | 0.857 | direct | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.411 | 0.729 | 0.870 | partial | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.665 | 0.655 | 0.833 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.487 | 0.655 | 0.559 | 0.504 | 0.625 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.127 | 0.225 | 0.409 | 0.124 | 0.088 | direct | - | - |
| ld-017 | LD | think tank | dev | 0.998 | 1.000 | 0.999 | 0.322 | 0.490 | 0.694 | direct | - | - |
| ld-020 | LD | think tank | dev | 1.000 | 0.770 | 0.870 | 0.416 | 0.493 | 1.000 | direct | - | - |
| ld-021 | LD | think tank | dev | 1.000 | 0.791 | 0.883 | 0.531 | 0.548 | 0.700 | direct | - | - |
| ld-023 | LD | news | dev | 1.000 | 0.782 | 0.878 | 0.200 | 0.490 | 0.625 | direct | - | - |
| ld-024 | LD | think tank | dev | 0.827 | 0.851 | 0.839 | 0.344 | 0.454 | 0.500 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.663 | 0.623 | 0.842 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.743 | 0.188 | 0.300 | 0.340 | 0.391 | 0.600 | direct | - | - |
| pf-010 | PF | think tank | dev | 0.467 | 0.129 | 0.202 | 0.193 | 0.325 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.364 | 0.466 | 0.714 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 0.571 | 0.727 | 0.826 | 0.584 | 0.333 | direct | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.831 | 0.908 | 0.550 | 0.241 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.196 | 1.000 | 0.327 | 0.185 | 0.705 | 0.750 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.589 | 1.000 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.365 | 0.420 | 0.390 | 0.340 | 0.582 | 0.375 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.557 | 0.622 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.505 | 0.535 | 0.520 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.221 | 0.362 | 0.729 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 0.418 | 0.589 | 0.545 | 0.399 | 0.429 | direct | - | - |
| policy-018 | Policy | think tank | dev | 0.969 | 0.830 | 0.894 | 0.709 | 0.753 | 0.667 | direct | - | - |
| policy-019 | Policy | news | dev | 1.000 | 0.877 | 0.934 | 0.513 | 0.817 | 0.700 | direct | - | - |
| policy-021 | Policy | think tank | dev | 0.886 | 0.887 | 0.887 | 0.652 | 0.479 | 0.643 | direct | - | - |
