# Card span evaluation

card.select 1.1.0, card.markup 1.1.0, model.repair 1.0.0 on `claude-sonnet-5-5` (provider `anthropic_api`, route `complex_reasoning`, max_tokens 16384, effort medium, temperature the route's default). Split `all`, mode `replay`, 2026-12-12, commit `8becf006ce30`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 55032 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.821 | 0.480 | 0.546 | 0.635 | 0.158 | 0.215 | 0.433 | 0.282 | 0.510 | 0.129 |
| dev | 20 | 0 | 0 | 0.823 | 0.460 | 0.534 | 0.635 | 0.157 | 0.220 | 0.450 | 0.301 | 0.520 | 0.120 |
| held-out | 10 | 0 | 0 | 0.816 | 0.519 | 0.569 | 0.634 | 0.162 | 0.204 | 0.400 | 0.248 | 0.488 | 0.147 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 0 | 0 | 0.781 | 0.306 | 0.440 | 0.601 | 0.119 | 0.181 | 0.433 | 0.239 | 0.442 | 0.098 |
| dev | 20 | 0 | 0 | 0.772 | 0.350 | 0.482 | 0.585 | 0.116 | 0.167 | 0.450 | 0.256 | 0.455 | 0.093 |
| held-out | 10 | 0 | 0 | 0.796 | 0.257 | 0.389 | 0.628 | 0.126 | 0.206 | 0.400 | 0.216 | 0.420 | 0.107 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 1.000 | 0.651 | 0.755 | 0.705 | 0.142 | 0.170 | 0.429 | 0.172 | 0.581 | 0.103 |
| LD | 9 | 0 | 0 | 0.866 | 0.489 | 0.559 | 0.611 | 0.125 | 0.202 | 0.222 | 0.248 | 0.601 | 0.116 |
| PF | 14 | 0 | 0 | 0.702 | 0.388 | 0.432 | 0.615 | 0.188 | 0.248 | 0.571 | 0.372 | 0.415 | 0.151 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.895 | 0.405 | 0.519 | 0.785 | 0.175 | 0.110 | 0.667 | 0.335 | 0.549 | 0.127 |
| think tank | 13 | 0 | 0 | 0.877 | 0.529 | 0.562 | 0.586 | 0.168 | 0.260 | 0.308 | 0.266 | 0.553 | 0.121 |
| government | 2 | 0 | 0 | 0.787 | 0.597 | 0.676 | 0.632 | 0.126 | 0.298 | 0.000 | 0.191 | 0.504 | 0.150 |
| journal | 2 | 0 | 0 | 0.232 | 0.024 | 0.043 | 0.355 | 0.037 | 0.073 | 0.500 | 0.411 | 0.142 | 0.033 |
| unknown | 7 | 0 | 0 | 0.830 | 0.548 | 0.644 | 0.677 | 0.170 | 0.230 | 0.571 | 0.273 | 0.515 | 0.165 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 1.000 | 0.670 | 0.790 | 0.787 | 0.159 | 0.184 | 0.600 | 0.201 | 0.690 | 0.098 |
| LD | 6 | 0 | 0 | 1.000 | 0.417 | 0.538 | 0.692 | 0.118 | 0.164 | 0.000 | 0.265 | 0.551 | 0.100 |
| PF | 9 | 0 | 0 | 0.607 | 0.371 | 0.390 | 0.513 | 0.182 | 0.285 | 0.667 | 0.403 | 0.391 | 0.149 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 1.000 | 0.338 | 0.493 | 0.749 | 0.089 | 0.117 | 0.500 | 0.265 | 0.421 | 0.070 |
| think tank | 9 | 0 | 0 | 0.851 | 0.524 | 0.555 | 0.664 | 0.199 | 0.275 | 0.333 | 0.326 | 0.611 | 0.118 |
| government | 1 | 0 | 0 | 0.999 | 0.824 | 0.903 | 0.635 | 0.111 | 0.167 | 0.000 | 0.120 | 0.379 | 0.148 |
| journal | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| unknown | 5 | 0 | 0 | 0.762 | 0.461 | 0.562 | 0.620 | 0.176 | 0.239 | 0.600 | 0.324 | 0.549 | 0.172 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.601 | 0.669 | 0.500 | 0.100 | 0.136 | 0.000 | 0.100 | 0.307 | 0.117 |
| LD | 3 | 0 | 0 | 0.597 | 0.633 | 0.601 | 0.448 | 0.140 | 0.314 | 0.667 | 0.213 | 0.751 | 0.164 |
| PF | 5 | 0 | 0 | 0.873 | 0.419 | 0.510 | 0.798 | 0.200 | 0.187 | 0.400 | 0.328 | 0.455 | 0.153 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.685 | 0.538 | 0.572 | 0.857 | 0.346 | 0.100 | 1.000 | 0.474 | 0.740 | 0.213 |
| think tank | 4 | 0 | 0 | 0.937 | 0.542 | 0.578 | 0.411 | 0.100 | 0.215 | 0.250 | 0.130 | 0.380 | 0.128 |
| government | 1 | 0 | 0 | 0.575 | 0.370 | 0.450 | 0.629 | 0.141 | 0.429 | 0.000 | 0.263 | 0.629 | 0.152 |
| journal | 1 | 0 | 0 | 0.464 | 0.047 | 0.085 | 0.710 | 0.073 | 0.146 | 0.000 | 0.411 | 0.284 | 0.065 |
| unknown | 2 | 0 | 0 | 1.000 | 0.766 | 0.848 | 0.819 | 0.155 | 0.208 | 0.500 | 0.171 | 0.428 | 0.148 |

## Cards

30 cards (31 cases), 60 calls, 0 repairs, tokens 429217 in and 68977 out, cost 1.548204 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.969 | 0.072 | 0.067 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.349 | 0.517 | 0.761 | 0.105 | 0.174 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.844 | 1.000 | 0.916 | 0.000 | 0.000 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.999 | 0.824 | 0.903 | 0.635 | 0.111 | 0.167 | partial | - | - |
| ld-011 | LD | government | held-out | 0.575 | 0.370 | 0.450 | 0.629 | 0.141 | 0.429 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.757 | 0.862 | 0.574 | 0.292 | 0.438 | partial | - | - |
| ld-015 | LD | news | held-out | 0.372 | 0.528 | 0.437 | 0.714 | 0.279 | 0.200 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.285 | 0.443 | 0.659 | 0.091 | 0.057 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.556 | 0.035 | 0.083 | partial | - | - |
| pf-001 | PF | news | held-out | 0.998 | 0.548 | 0.708 | 1.000 | 0.414 | 0.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.094 | 0.172 | 1.000 | 0.134 | 0.294 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.999 | 0.598 | 0.748 | 0.797 | 0.101 | 0.132 | direct | - | - |
| pf-008 | PF | unknown | dev | 0.809 | 0.244 | 0.375 | 0.617 | 0.175 | 0.300 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.195 | 0.327 | 0.248 | 0.486 | 0.500 | direct | - | - |
| pf-011 | PF | think tank | dev | 0.792 | 0.610 | 0.689 | 0.406 | 0.253 | 0.286 | partial | - | - |
| pf-014 | PF | think tank | held-out | 0.905 | 0.871 | 0.888 | 0.643 | 0.267 | 0.351 | partial | - | - |
| pf-021 | PF | journal | held-out | 0.464 | 0.047 | 0.085 | 0.710 | 0.073 | 0.146 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.187 | 0.316 | 1.000 | 0.062 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.315 | 0.874 | 0.463 | 1.000 | 0.230 | 0.400 | partial | - | - |
| pf-027 | PF | journal | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-033 | PF | think tank | dev | 0.549 | 0.634 | 0.589 | 0.551 | 0.329 | 0.667 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.533 | 0.695 | 0.638 | 0.111 | 0.143 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.203 | 0.337 | 0.000 | 0.000 | 0.000 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.999 | 0.515 | 0.680 | 0.891 | 0.066 | 0.125 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 1.000 | 0.199 | 0.273 | partial | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 0.707 | 0.828 | 0.992 | 0.288 | 0.360 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.532 | 0.695 | 0.577 | 0.098 | 0.120 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.597 | 0.748 | 0.918 | 0.122 | 0.100 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 1.000 | 1.000 | 0.558 | 0.218 | 0.214 | partial | - | - |
