# Card span evaluation

card.select 1.0.0, card.markup 1.0.0 on `anthropic.claude-haiku-4-5-20251001-v1:0` (route `complex_reasoning`, max_tokens 8192, temperature the route's default). Split `all`, mode `replay`, 2026-12-03, commit `75e0399d3204`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 29 cards with evidence; 0 of 14162 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 1 | 0 | 0.807 | 0.141 | 0.210 | 0.513 | 0.131 | 0.141 | 0.700 | 0.785 | 0.298 | 0.088 |
| dev | 20 | 0 | 0 | 0.944 | 0.189 | 0.283 | 0.617 | 0.158 | 0.169 | 0.700 | 0.797 | 0.359 | 0.110 |
| held-out | 10 | 1 | 0 | 0.533 | 0.045 | 0.064 | 0.305 | 0.077 | 0.082 | 0.700 | 0.741 | 0.172 | 0.043 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 1 | 0 | 0.747 | 0.075 | 0.137 | 0.478 | 0.098 | 0.135 | 0.700 | 0.743 | 0.284 | 0.080 |
| dev | 20 | 0 | 0 | 0.899 | 0.122 | 0.215 | 0.527 | 0.123 | 0.156 | 0.700 | 0.717 | 0.314 | 0.097 |
| held-out | 10 | 1 | 0 | 0.367 | 0.022 | 0.042 | 0.352 | 0.055 | 0.093 | 0.700 | 0.863 | 0.202 | 0.047 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 1 | 0 | 0.857 | 0.128 | 0.210 | 0.686 | 0.131 | 0.104 | 0.714 | 0.718 | 0.572 | 0.092 |
| LD | 9 | 0 | 0 | 0.814 | 0.142 | 0.211 | 0.415 | 0.134 | 0.151 | 0.667 | 0.721 | 0.251 | 0.087 |
| PF | 14 | 0 | 0 | 0.777 | 0.146 | 0.209 | 0.489 | 0.130 | 0.155 | 0.714 | 0.886 | 0.181 | 0.087 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 0 | 0 | 0.722 | 0.096 | 0.144 | 0.494 | 0.157 | 0.143 | 1.000 | 0.929 | 0.260 | 0.086 |
| think tank | 13 | 0 | 0 | 0.914 | 0.159 | 0.229 | 0.431 | 0.107 | 0.102 | 0.692 | 0.866 | 0.287 | 0.056 |
| government | 2 | 0 | 0 | 0.500 | 0.096 | 0.161 | 0.380 | 0.036 | 0.000 | 0.500 | 0.250 | 0.000 | 0.000 |
| journal | 2 | 0 | 0 | 1.000 | 0.141 | 0.225 | 0.972 | 0.148 | 0.245 | 0.500 | 0.852 | 0.568 | 0.177 |
| unknown | 7 | 1 | 0 | 0.714 | 0.159 | 0.240 | 0.588 | 0.176 | 0.217 | 0.571 | 0.608 | 0.354 | 0.145 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 1.000 | 0.176 | 0.290 | 0.801 | 0.170 | 0.146 | 0.800 | 0.805 | 0.641 | 0.122 |
| LD | 6 | 0 | 0 | 1.000 | 0.153 | 0.236 | 0.579 | 0.112 | 0.135 | 0.500 | 0.675 | 0.303 | 0.086 |
| PF | 9 | 0 | 0 | 0.876 | 0.220 | 0.310 | 0.540 | 0.183 | 0.209 | 0.778 | 0.895 | 0.223 | 0.120 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 1.000 | 0.080 | 0.144 | 0.675 | 0.102 | 0.104 | 1.000 | 0.912 | 0.372 | 0.083 |
| think tank | 9 | 0 | 0 | 0.987 | 0.215 | 0.304 | 0.534 | 0.148 | 0.136 | 0.667 | 0.850 | 0.294 | 0.070 |
| government | 1 | 0 | 0 | 1.000 | 0.192 | 0.323 | 0.760 | 0.073 | 0.000 | 0.000 | 0.250 | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 1.000 | 0.266 | 0.421 | 0.948 | 0.206 | 0.294 | 1.000 | 1.000 | 0.859 | 0.267 |
| unknown | 5 | 0 | 0 | 0.800 | 0.214 | 0.320 | 0.625 | 0.230 | 0.275 | 0.600 | 0.662 | 0.438 | 0.187 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 1 | 0 | 0.500 | 0.006 | 0.011 | 0.398 | 0.032 | 0.000 | 0.500 | 0.500 | 0.397 | 0.017 |
| LD | 3 | 0 | 0 | 0.443 | 0.121 | 0.161 | 0.088 | 0.178 | 0.200 | 1.000 | 1.000 | 0.093 | 0.090 |
| PF | 5 | 0 | 0 | 0.600 | 0.014 | 0.028 | 0.398 | 0.034 | 0.068 | 0.600 | 0.852 | 0.113 | 0.034 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 0 | 0 | 0.165 | 0.128 | 0.144 | 0.132 | 0.267 | 0.200 | 1.000 | 1.000 | 0.093 | 0.090 |
| think tank | 4 | 0 | 0 | 0.750 | 0.033 | 0.061 | 0.199 | 0.016 | 0.000 | 0.750 | 1.000 | 0.265 | 0.012 |
| government | 1 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | n/a | 0.000 | 0.000 |
| journal | 1 | 0 | 0 | 1.000 | 0.015 | 0.030 | 0.996 | 0.090 | 0.195 | 0.000 | 0.704 | 0.277 | 0.088 |
| unknown | 2 | 1 | 0 | 0.500 | 0.021 | 0.040 | 0.497 | 0.041 | 0.071 | 0.500 | 0.500 | 0.144 | 0.042 |

## Cards

30 cards (31 cases), 67 calls, 8 repairs, tokens 412698 in and 23321 out, cost 0.5293030000000001 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.015 | 0.029 | 0.422 | 0.014 | 0.067 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.120 | 0.215 | 0.438 | 0.117 | 0.174 | direct | - | - |
| ld-007 | LD | think tank | held-out | 1.000 | 0.108 | 0.195 | 0.000 | 0.000 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 1.000 | 0.192 | 0.323 | 0.760 | 0.073 | 0.000 | partial | - | - |
| ld-011 | LD | government | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 0.487 | 0.655 | 0.854 | 0.365 | 0.438 | partial | - | - |
| ld-015 | LD | news | held-out | 0.330 | 0.255 | 0.288 | 0.264 | 0.533 | 0.400 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.033 | 0.064 | 0.405 | 0.031 | 0.019 | direct | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.071 | 0.132 | 0.593 | 0.071 | 0.111 | direct | - | - |
| pf-001 | PF | news | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.014 | 0.028 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.880 | 0.167 | 0.281 | 0.440 | 0.202 | 0.237 | direct | - | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.188 | 0.316 | 0.356 | 0.391 | 0.600 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.090 | 0.165 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-011 | PF | think tank | dev | 1.000 | 0.178 | 0.302 | 0.597 | 0.162 | 0.143 | direct | - | - |
| pf-014 | PF | think tank | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.015 | 0.030 | 0.996 | 0.090 | 0.195 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.032 | 0.063 | 1.000 | 0.070 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 1.000 | 0.874 | 0.933 | 0.839 | 0.430 | 0.400 | partial | - | - |
| pf-027 | PF | journal | dev | 1.000 | 0.266 | 0.421 | 0.948 | 0.206 | 0.294 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.184 | 0.311 | 0.682 | 0.188 | 0.000 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.042 | 0.081 | 0.993 | 0.082 | 0.143 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.011 | 0.022 | 0.795 | 0.065 | 0.000 | direct | - | - |
| policy-003 | Policy | think tank | dev | 1.000 | 0.263 | 0.416 | 0.236 | 0.106 | 0.125 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | MODEL_OUTPUT_INVALID | - |
| policy-006 | Policy | unknown | dev | 1.000 | 0.310 | 0.473 | 0.991 | 0.238 | 0.240 | direct | - | - |
| policy-011 | Policy | news | dev | 1.000 | 0.133 | 0.235 | 0.856 | 0.190 | 0.120 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.086 | 0.158 | 0.925 | 0.157 | 0.100 | direct | - | - |
| policy-015 | Policy | think tank | dev | 1.000 | 0.091 | 0.167 | 1.000 | 0.160 | 0.143 | direct | - | - |
