# Card span evaluation

card.select 1.0.0, card.markup 1.0.0 on `anthropic.claude-sonnet-4-6` (route `deep_audit`, max_tokens 16384, temperature the route's default). Split `all`, mode `replay`, 2026-12-03, commit `75e0399d3204`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 36360 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.766 | 0.267 | 0.348 | 0.431 | 0.294 | 0.364 | 0.767 | 0.825 | 0.254 | 0.280 |
| dev | 20 | 0 | 0 | 0.760 | 0.279 | 0.362 | 0.381 | 0.298 | 0.356 | 0.800 | 0.833 | 0.252 | 0.268 |
| held-out | 10 | 0 | 0 | 0.779 | 0.241 | 0.321 | 0.531 | 0.286 | 0.379 | 0.700 | 0.812 | 0.257 | 0.306 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.766 | 0.199 | 0.315 | 0.415 | 0.271 | 0.343 | 0.767 | 0.806 | 0.224 | 0.219 |
| dev | 20 | 0 | 0 | 0.759 | 0.251 | 0.378 | 0.377 | 0.274 | 0.358 | 0.800 | 0.829 | 0.212 | 0.216 |
| held-out | 10 | 0 | 0 | 0.781 | 0.139 | 0.237 | 0.504 | 0.266 | 0.314 | 0.700 | 0.767 | 0.253 | 0.227 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.929 | 0.265 | 0.371 | 0.615 | 0.361 | 0.378 | 0.857 | 0.825 | 0.399 | 0.241 |
| LD | 9 | 0 | 0 | 0.676 | 0.272 | 0.348 | 0.325 | 0.232 | 0.251 | 0.667 | 0.761 | 0.277 | 0.192 |
| PF | 14 | 0 | 0 | 0.743 | 0.264 | 0.337 | 0.407 | 0.300 | 0.425 | 0.786 | 0.867 | 0.161 | 0.356 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.798 | 0.251 | 0.352 | 0.397 | 0.317 | 0.478 | 1.000 | 0.916 | 0.265 | 0.389 |
| think tank | 13 | 0 | 0 | 0.861 | 0.344 | 0.425 | 0.415 | 0.321 | 0.366 | 0.846 | 0.744 | 0.258 | 0.266 |
| government | 2 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.500 | n/a | 0.000 | 0.000 |
| journal | 2 | 0 | 0 | 0.500 | 0.024 | 0.045 | 0.433 | 0.085 | 0.195 | 0.500 | 0.958 | 0.085 | 0.057 |
| unknown | 7 | 0 | 0 | 0.857 | 0.282 | 0.389 | 0.612 | 0.367 | 0.430 | 0.571 | 0.875 | 0.358 | 0.370 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.901 | 0.312 | 0.417 | 0.599 | 0.412 | 0.407 | 1.000 | 0.889 | 0.368 | 0.195 |
| LD | 6 | 0 | 0 | 0.810 | 0.258 | 0.351 | 0.368 | 0.215 | 0.279 | 0.500 | 0.768 | 0.332 | 0.215 |
| PF | 9 | 0 | 0 | 0.648 | 0.276 | 0.339 | 0.268 | 0.290 | 0.383 | 0.889 | 0.840 | 0.120 | 0.352 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 1.000 | 0.262 | 0.393 | 0.469 | 0.280 | 0.353 | 1.000 | 0.924 | 0.267 | 0.233 |
| think tank | 9 | 0 | 0 | 0.799 | 0.334 | 0.408 | 0.370 | 0.338 | 0.412 | 0.889 | 0.786 | 0.247 | 0.297 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.800 | 0.306 | 0.398 | 0.481 | 0.360 | 0.400 | 0.600 | 0.835 | 0.354 | 0.343 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.148 | 0.255 | 0.654 | 0.234 | 0.306 | 0.500 | 0.664 | 0.474 | 0.354 |
| LD | 3 | 0 | 0 | 0.408 | 0.302 | 0.342 | 0.237 | 0.265 | 0.167 | 1.000 | 0.741 | 0.112 | 0.123 |
| PF | 5 | 0 | 0 | 0.914 | 0.242 | 0.335 | 0.659 | 0.319 | 0.494 | 0.600 | 0.899 | 0.228 | 0.361 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.395 | 0.230 | 0.269 | 0.253 | 0.390 | 0.667 | 1.000 | 0.900 | 0.264 | 0.623 |
| think tank | 4 | 0 | 0 | 1.000 | 0.365 | 0.464 | 0.516 | 0.285 | 0.227 | 0.750 | 0.660 | 0.293 | 0.175 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 1.000 | 0.047 | 0.090 | 0.866 | 0.170 | 0.390 | 0.000 | 0.958 | 0.170 | 0.115 |
| unknown | 2 | 0 | 0 | 1.000 | 0.223 | 0.364 | 0.939 | 0.384 | 0.505 | 0.500 | 0.955 | 0.367 | 0.436 |

## Cards

30 cards (31 cases), 70 calls, 10 repairs, tokens 386801 in and 33358 out, cost 1.660773 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.108 | 0.194 | 0.763 | 0.077 | 0.089 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.415 | 0.587 | 0.387 | 0.374 | 0.522 | direct | - | - |
| ld-007 | LD | think tank | held-out | 1.000 | 0.651 | 0.789 | 0.432 | 0.368 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| ld-011 | LD | government | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.730 | 0.844 | 0.486 | 0.487 | 0.562 | partial | - | - |
| ld-015 | LD | news | held-out | 0.223 | 0.255 | 0.238 | 0.280 | 0.427 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.059 | 0.111 | 0.285 | 0.046 | 0.057 | direct | - | - |
| ld-017 | LD | think tank | dev | 0.861 | 0.233 | 0.367 | 0.287 | 0.307 | 0.444 | direct | - | - |
| pf-001 | PF | news | held-out | 0.568 | 0.204 | 0.300 | 0.226 | 0.353 | 1.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.048 | 0.091 | 0.564 | 0.197 | 0.235 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.545 | 0.638 | 0.789 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.149 | 0.259 | 0.449 | 0.391 | 0.600 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.090 | 0.165 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 1.000 | 0.500 | 0.667 | 0.249 | 0.152 | 0.071 | direct | - | - |
| pf-014 | PF | think tank | held-out | 1.000 | 0.664 | 0.798 | 0.703 | 0.456 | 0.378 | direct | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.047 | 0.090 | 0.866 | 0.170 | 0.390 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.187 | 0.316 | 0.589 | 0.203 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.282 | 0.327 | 0.303 | 0.202 | 0.328 | 0.600 | direct | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.549 | 0.634 | 0.589 | 0.376 | 0.895 | 1.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.249 | 0.398 | 0.935 | 0.417 | 0.464 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.099 | 0.179 | 0.365 | 0.116 | 0.067 | direct | - | - |
| policy-003 | Policy | think tank | dev | 0.505 | 0.420 | 0.458 | 0.322 | 0.539 | 0.500 | direct | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 0.198 | 0.330 | 0.943 | 0.352 | 0.545 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.555 | 0.714 | 0.589 | 0.680 | 0.640 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.388 | 0.559 | 0.615 | 0.497 | 0.480 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.096 | 0.175 | 0.880 | 0.241 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 0.100 | 0.181 | 0.588 | 0.103 | 0.214 | direct | - | - |
