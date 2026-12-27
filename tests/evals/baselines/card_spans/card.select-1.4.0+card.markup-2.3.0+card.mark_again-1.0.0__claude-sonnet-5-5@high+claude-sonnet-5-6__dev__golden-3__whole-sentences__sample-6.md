# Card span evaluation

card.select 1.4.0, card.markup 2.3.0, card.mark_again 1.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). card.markup on a route of its own: `claude-sonnet-5-6` (provider `anthropic_api`, max_tokens 16384, effort medium). Split `dev`, mode `replay`, 2026-12-27, commit `23090eab7c1c`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

Explanations shortened: 0 answers whose only fault was a too-long explanation, kept with no repair (rule revision 1).

Every word underlined: asked about again 0, whole sentences left off 0, delivered with every word underlined 0.

unsupported_text_rate: 0 (0 of 27 cards with evidence; 0 of 65761 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.876 | 0.779 | 0.750 | 0.522 | 0.445 | 0.550 | 0.630 | 0.548 | 0.456 | 0.333 |
| dev | 27 | 0 | 0 | 0.876 | 0.779 | 0.750 | 0.522 | 0.445 | 0.550 | 0.630 | 0.548 | 0.456 | 0.333 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 27 | 0 | 0 | 0.852 | 0.608 | 0.710 | 0.512 | 0.362 | 0.522 | 0.630 | 0.483 | 0.455 | 0.322 |
| dev | 27 | 0 | 0 | 0.852 | 0.608 | 0.710 | 0.512 | 0.362 | 0.522 | 0.630 | 0.483 | 0.455 | 0.322 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.872 | 0.911 | 0.854 | 0.613 | 0.505 | 0.565 | 0.750 | 0.541 | 0.541 | 0.356 |
| LD | 10 | 0 | 0 | 0.939 | 0.686 | 0.729 | 0.505 | 0.385 | 0.491 | 0.600 | 0.506 | 0.441 | 0.266 |
| PF | 9 | 0 | 0 | 0.809 | 0.763 | 0.680 | 0.460 | 0.456 | 0.608 | 0.556 | 0.600 | 0.390 | 0.392 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.932 | 0.780 | 0.813 | 0.472 | 0.415 | 0.530 | 0.500 | 0.463 | 0.412 | 0.288 |
| think tank | 14 | 0 | 0 | 0.842 | 0.791 | 0.733 | 0.504 | 0.436 | 0.555 | 0.643 | 0.549 | 0.440 | 0.330 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.420 | 0.634 | 0.917 | 0.000 | 0.634 | 0.188 | 0.266 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.504 | 0.638 | 0.706 | 1.000 | 0.638 | 0.602 | 0.527 |
| unknown | 5 | 0 | 0 | 1.000 | 0.654 | 0.736 | 0.657 | 0.427 | 0.450 | 0.800 | 0.611 | 0.572 | 0.360 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 8 | 0 | 0 | 0.872 | 0.911 | 0.854 | 0.613 | 0.505 | 0.565 | 0.750 | 0.541 | 0.541 | 0.356 |
| LD | 10 | 0 | 0 | 0.939 | 0.686 | 0.729 | 0.505 | 0.385 | 0.491 | 0.600 | 0.506 | 0.441 | 0.266 |
| PF | 9 | 0 | 0 | 0.809 | 0.763 | 0.680 | 0.460 | 0.456 | 0.608 | 0.556 | 0.600 | 0.390 | 0.392 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.932 | 0.780 | 0.813 | 0.472 | 0.415 | 0.530 | 0.500 | 0.463 | 0.412 | 0.288 |
| think tank | 14 | 0 | 0 | 0.842 | 0.791 | 0.733 | 0.504 | 0.436 | 0.555 | 0.643 | 0.549 | 0.440 | 0.330 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.420 | 0.634 | 0.917 | 0.000 | 0.634 | 0.188 | 0.266 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.504 | 0.638 | 0.706 | 1.000 | 0.638 | 0.602 | 0.527 |
| unknown | 5 | 0 | 0 | 1.000 | 0.654 | 0.736 | 0.657 | 0.427 | 0.450 | 0.800 | 0.611 | 0.572 | 0.360 |

## Cards

27 cards (27 cases), 54 calls, 0 repairs, tokens 336857 in and 62120 out, cost 1.2949140000000001 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 0.586 | 1.000 | 0.739 | 0.704 | 0.802 | 0.857 | direct | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.495 | 0.662 | 0.511 | 0.373 | 0.609 | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.420 | 0.634 | 0.917 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.757 | 0.862 | 0.614 | 0.440 | 0.438 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.920 | 0.958 | 0.416 | 0.327 | 0.235 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.088 | 0.161 | 0.584 | 0.103 | 0.139 | partial | - | - |
| ld-020 | LD | think tank | dev | 1.000 | 0.427 | 0.598 | 0.442 | 0.189 | 0.538 | direct | - | - |
| ld-021 | LD | think tank | dev | 1.000 | 0.339 | 0.507 | 0.539 | 0.152 | 0.200 | direct | - | - |
| ld-023 | LD | news | dev | 1.000 | 0.836 | 0.911 | 0.388 | 0.490 | 0.625 | partial | - | - |
| ld-024 | LD | think tank | dev | 0.810 | 1.000 | 0.895 | 0.436 | 0.343 | 0.357 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.947 | 1.000 | 0.973 | 0.562 | 0.394 | 0.474 | partial | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.223 | 0.365 | 0.438 | 0.391 | 0.600 | partial | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.481 | 0.650 | 0.181 | 0.325 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.630 | 0.695 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 1.000 | 1.000 | 1.000 | 0.573 | 0.413 | 0.333 | direct | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.428 | 0.600 | 0.483 | 0.107 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.196 | 1.000 | 0.327 | 0.194 | 0.397 | 0.750 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.504 | 0.638 | 0.706 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.577 | 0.748 | 1.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.503 | 0.711 | 0.875 | direct | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.756 | 0.564 | 0.680 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.710 | 0.761 | 0.880 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.905 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.591 | 1.000 | 0.743 | 0.617 | 0.548 | 0.643 | partial | - | - |
| policy-018 | Policy | think tank | dev | 0.894 | 1.000 | 0.944 | 0.795 | 0.556 | 0.583 | direct | - | - |
| policy-019 | Policy | news | dev | 0.600 | 1.000 | 0.750 | 0.324 | 0.434 | 0.300 | partial | - | - |
| policy-021 | Policy | think tank | dev | 0.898 | 1.000 | 0.946 | 0.297 | 0.140 | 0.357 | direct | - | - |
