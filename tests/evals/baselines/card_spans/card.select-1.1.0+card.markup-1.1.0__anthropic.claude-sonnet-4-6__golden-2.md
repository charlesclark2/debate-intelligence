# Card span evaluation

card.select 1.1.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). Split `all`, mode `replay`, 2026-12-25, commit `57764de64b15`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 129921 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.744 | 0.652 | 0.588 | 0.467 | 0.356 | 0.405 | 0.767 | 0.521 | 0.230 | 0.291 |
| dev | 20 | 0 | 0 | 0.733 | 0.597 | 0.538 | 0.424 | 0.321 | 0.342 | 0.700 | 0.526 | 0.233 | 0.265 |
| held-out | 10 | 0 | 0 | 0.767 | 0.763 | 0.688 | 0.553 | 0.425 | 0.553 | 0.900 | 0.510 | 0.225 | 0.353 |

For information only, read by no rule: held-out selection F1 without ld-019, whose selection is a tool's own cut, is 0.669 (macro, 9 cards).

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.546 | 0.613 | 0.578 | 0.427 | 0.319 | 0.361 | 0.767 | 0.463 | 0.205 | 0.270 |
| dev | 20 | 0 | 0 | 0.536 | 0.585 | 0.559 | 0.396 | 0.272 | 0.321 | 0.700 | 0.443 | 0.211 | 0.259 |
| held-out | 10 | 0 | 0 | 0.565 | 0.666 | 0.611 | 0.481 | 0.423 | 0.458 | 0.900 | 0.495 | 0.194 | 0.296 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.909 | 0.570 | 0.667 | 0.633 | 0.414 | 0.412 | 0.857 | 0.683 | 0.346 | 0.296 |
| LD | 9 | 0 | 0 | 0.889 | 0.705 | 0.718 | 0.482 | 0.364 | 0.334 | 0.556 | 0.489 | 0.288 | 0.275 |
| PF | 14 | 0 | 0 | 0.569 | 0.659 | 0.465 | 0.375 | 0.321 | 0.440 | 0.857 | 0.450 | 0.137 | 0.298 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 7 | 0 | 0 | 0.824 | 0.589 | 0.633 | 0.534 | 0.351 | 0.462 | 0.857 | 0.563 | 0.287 | 0.371 |
| think tank | 13 | 0 | 0 | 0.740 | 0.658 | 0.577 | 0.389 | 0.304 | 0.282 | 0.846 | 0.457 | 0.216 | 0.231 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.445 | 0.326 | 0.333 | 0.000 | 0.326 | 0.129 | 0.201 |
| journal | 2 | 0 | 0 | 0.103 | 1.000 | 0.185 | 0.365 | 0.551 | 0.882 | 1.000 | 0.551 | 0.106 | 0.412 |
| unknown | 7 | 0 | 0 | 0.820 | 0.556 | 0.620 | 0.578 | 0.405 | 0.448 | 0.571 | 0.621 | 0.264 | 0.315 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.873 | 0.429 | 0.550 | 0.647 | 0.423 | 0.434 | 1.000 | 0.753 | 0.382 | 0.336 |
| LD | 6 | 0 | 0 | 0.969 | 0.680 | 0.713 | 0.452 | 0.326 | 0.334 | 0.333 | 0.480 | 0.269 | 0.252 |
| PF | 9 | 0 | 0 | 0.498 | 0.634 | 0.416 | 0.281 | 0.260 | 0.292 | 0.778 | 0.404 | 0.112 | 0.230 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 1.000 | 0.564 | 0.667 | 0.550 | 0.262 | 0.326 | 0.750 | 0.536 | 0.289 | 0.233 |
| think tank | 9 | 0 | 0 | 0.652 | 0.634 | 0.512 | 0.356 | 0.282 | 0.264 | 0.778 | 0.452 | 0.219 | 0.241 |
| government | 1 | 0 | 0 | 0.991 | 1.000 | 0.995 | 0.445 | 0.326 | 0.333 | 0.000 | 0.326 | 0.129 | 0.201 |
| journal | 1 | 0 | 0 | 0.066 | 1.000 | 0.123 | 0.237 | 0.591 | 0.765 | 1.000 | 0.591 | 0.111 | 0.321 |
| unknown | 5 | 0 | 0 | 0.748 | 0.393 | 0.475 | 0.478 | 0.381 | 0.411 | 0.600 | 0.700 | 0.268 | 0.329 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.923 | 0.958 | 0.598 | 0.391 | 0.356 | 0.500 | 0.508 | 0.255 | 0.196 |
| LD | 3 | 0 | 0 | 0.730 | 0.757 | 0.730 | 0.542 | 0.438 | 0.333 | 1.000 | 0.507 | 0.403 | 0.410 |
| PF | 5 | 0 | 0 | 0.696 | 0.702 | 0.554 | 0.542 | 0.431 | 0.676 | 1.000 | 0.513 | 0.178 | 0.405 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 3 | 0 | 0 | 0.590 | 0.621 | 0.588 | 0.512 | 0.469 | 0.667 | 1.000 | 0.599 | 0.286 | 0.577 |
| think tank | 4 | 0 | 0 | 0.940 | 0.710 | 0.726 | 0.463 | 0.353 | 0.337 | 1.000 | 0.468 | 0.208 | 0.202 |
| journal | 1 | 0 | 0 | 0.141 | 1.000 | 0.246 | 0.493 | 0.510 | 1.000 | 1.000 | 0.510 | 0.101 | 0.503 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.827 | 0.462 | 0.541 | 0.500 | 0.462 | 0.253 | 0.281 |

## Cards

30 cards (31 cases), 73 calls, 13 repairs, tokens 392737 in and 40022 out, cost 1.778541 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.483 | 0.070 | 0.111 | tangential | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.354 | 0.436 | 0.522 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.817 | 1.000 | 0.899 | 0.307 | 0.374 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.991 | 1.000 | 0.995 | 0.445 | 0.326 | 0.333 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.539 | 0.800 | 0.812 | partial | - | - |
| ld-015 | LD | news | held-out | 0.372 | 0.528 | 0.437 | 0.318 | 0.419 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.099 | 0.181 | 0.465 | 0.058 | 0.057 | direct | - | - |
| ld-017 | LD | think tank | dev | 0.825 | 1.000 | 0.904 | 0.428 | 0.269 | 0.167 | direct | - | - |
| ld-019 | LD | news | held-out | 1.000 | 0.744 | 0.853 | 1.000 | 0.521 | n/a | direct | - | - |
| pf-001 | PF | news | held-out | 0.397 | 0.591 | 0.475 | 0.217 | 0.468 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.090 | 0.165 | 0.722 | 0.265 | 0.412 | direct | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.590 | 0.285 | 0.342 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.743 | 0.188 | 0.300 | 0.307 | 0.178 | 0.400 | direct | - | - |
| pf-010 | PF | think tank | dev | 0.467 | 0.090 | 0.151 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.283 | 0.412 | 0.071 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.942 | 0.902 | 0.922 | 0.553 | 0.465 | 0.432 | direct | - | - |
| pf-021 | PF | journal | held-out | 0.141 | 1.000 | 0.246 | 0.493 | 0.510 | 1.000 | direct | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | tangential | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.831 | 0.908 | 0.757 | 0.182 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.135 | 0.152 | 0.200 | partial | - | - |
| pf-027 | PF | journal | dev | 0.066 | 1.000 | 0.123 | 0.237 | 0.591 | 0.765 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.122 | 1.000 | 0.218 | 0.223 | 0.541 | 0.556 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.728 | 0.448 | 0.536 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.846 | 0.917 | 0.269 | 0.306 | 0.167 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.365 | 0.420 | 0.390 | 0.276 | 0.531 | 0.500 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.926 | 0.477 | 0.545 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.636 | 0.599 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.626 | 0.373 | 0.400 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.221 | 0.362 | 0.909 | 0.329 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 0.418 | 0.589 | 0.789 | 0.282 | 0.429 | direct | - | - |
