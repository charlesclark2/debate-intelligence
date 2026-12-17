# Card span evaluation

card.select 1.4.0, card.markup 1.1.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-17, commit `dea5582d6195`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 30 cards with evidence; 0 of 86575 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 2 | 0 | 0.764 | 0.612 | 0.588 | 0.398 | 0.339 | 0.393 | 0.333 | 0.431 | 0.181 | 0.278 |
| dev | 20 | 1 | 0 | 0.790 | 0.658 | 0.624 | 0.414 | 0.365 | 0.410 | 0.350 | 0.457 | 0.196 | 0.293 |
| held-out | 10 | 1 | 0 | 0.712 | 0.520 | 0.517 | 0.367 | 0.287 | 0.358 | 0.300 | 0.371 | 0.149 | 0.247 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 30 | 2 | 0 | 0.689 | 0.394 | 0.501 | 0.415 | 0.262 | 0.343 | 0.333 | 0.436 | 0.186 | 0.218 |
| dev | 20 | 1 | 0 | 0.763 | 0.486 | 0.594 | 0.420 | 0.273 | 0.353 | 0.350 | 0.448 | 0.194 | 0.230 |
| held-out | 10 | 1 | 0 | 0.583 | 0.290 | 0.387 | 0.405 | 0.243 | 0.325 | 0.300 | 0.414 | 0.170 | 0.195 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 7 | 0 | 0 | 0.831 | 0.724 | 0.692 | 0.514 | 0.476 | 0.464 | 0.429 | 0.536 | 0.234 | 0.238 |
| LD | 9 | 0 | 0 | 0.902 | 0.674 | 0.685 | 0.455 | 0.310 | 0.401 | 0.222 | 0.465 | 0.226 | 0.233 |
| PF | 14 | 2 | 0 | 0.642 | 0.516 | 0.474 | 0.304 | 0.290 | 0.350 | 0.357 | 0.349 | 0.124 | 0.328 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 6 | 1 | 0 | 0.726 | 0.667 | 0.652 | 0.366 | 0.284 | 0.301 | 0.500 | 0.311 | 0.166 | 0.209 |
| think tank | 13 | 1 | 0 | 0.667 | 0.487 | 0.441 | 0.297 | 0.270 | 0.300 | 0.154 | 0.406 | 0.132 | 0.242 |
| government | 2 | 0 | 0 | 0.999 | 0.630 | 0.773 | 0.515 | 0.358 | 0.625 | 0.000 | 0.477 | 0.155 | 0.233 |
| journal | 2 | 0 | 0 | 0.639 | 0.563 | 0.329 | 0.439 | 0.452 | 0.636 | 0.500 | 0.564 | 0.218 | 0.278 |
| unknown | 7 | 0 | 0 | 0.946 | 0.806 | 0.829 | 0.570 | 0.478 | 0.484 | 0.571 | 0.524 | 0.271 | 0.403 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 5 | 0 | 0 | 0.764 | 0.772 | 0.701 | 0.586 | 0.536 | 0.486 | 0.600 | 0.621 | 0.273 | 0.288 |
| LD | 6 | 0 | 0 | 1.000 | 0.573 | 0.666 | 0.470 | 0.263 | 0.396 | 0.000 | 0.486 | 0.239 | 0.203 |
| PF | 9 | 1 | 0 | 0.665 | 0.652 | 0.553 | 0.281 | 0.338 | 0.373 | 0.444 | 0.347 | 0.115 | 0.365 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 4 | 0 | 0 | 0.998 | 0.751 | 0.844 | 0.501 | 0.274 | 0.390 | 0.500 | 0.314 | 0.219 | 0.218 |
| think tank | 9 | 1 | 0 | 0.657 | 0.534 | 0.451 | 0.317 | 0.319 | 0.328 | 0.111 | 0.451 | 0.157 | 0.259 |
| government | 1 | 0 | 0 | 0.998 | 0.632 | 0.774 | 0.376 | 0.303 | 0.750 | 0.000 | 0.478 | 0.111 | 0.213 |
| journal | 1 | 0 | 0 | 0.278 | 1.000 | 0.436 | 0.424 | 0.742 | 0.882 | 1.000 | 0.742 | 0.192 | 0.314 |
| unknown | 5 | 0 | 0 | 0.924 | 0.743 | 0.768 | 0.525 | 0.458 | 0.408 | 0.600 | 0.523 | 0.270 | 0.412 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 2 | 0 | 0 | 1.000 | 0.603 | 0.671 | 0.332 | 0.324 | 0.409 | 0.000 | 0.324 | 0.137 | 0.113 |
| LD | 3 | 0 | 0 | 0.708 | 0.876 | 0.723 | 0.426 | 0.403 | 0.417 | 0.667 | 0.424 | 0.187 | 0.322 |
| PF | 5 | 1 | 0 | 0.600 | 0.273 | 0.332 | 0.345 | 0.203 | 0.315 | 0.200 | 0.354 | 0.138 | 0.270 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| news | 2 | 1 | 0 | 0.182 | 0.500 | 0.267 | 0.095 | 0.305 | 0.167 | 0.500 | 0.305 | 0.087 | 0.196 |
| think tank | 4 | 0 | 0 | 0.690 | 0.379 | 0.420 | 0.250 | 0.158 | 0.216 | 0.250 | 0.271 | 0.057 | 0.190 |
| government | 1 | 0 | 0 | 1.000 | 0.628 | 0.772 | 0.654 | 0.412 | 0.500 | 0.000 | 0.476 | 0.199 | 0.253 |
| journal | 1 | 0 | 0 | 1.000 | 0.125 | 0.222 | 0.454 | 0.162 | 0.390 | 0.000 | 0.386 | 0.244 | 0.243 |
| unknown | 2 | 0 | 0 | 1.000 | 0.964 | 0.982 | 0.684 | 0.527 | 0.677 | 0.500 | 0.527 | 0.274 | 0.382 |

## Cards

30 cards (31 cases), 63 calls, 3 repairs, tokens 450450 in and 71979 out, cost 1.9793560000000001 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-003 | LD | think tank | dev | 1.000 | 0.184 | 0.310 | 0.790 | 0.137 | 0.244 | partial | - | - |
| ld-006 | LD | news | dev | 1.000 | 0.794 | 0.885 | 0.408 | 0.310 | 0.478 | partial | - | - |
| ld-007 | LD | think tank | held-out | 0.758 | 1.000 | 0.863 | 0.433 | 0.187 | n/a | direct | - | - |
| ld-009 | LD | government | dev | 0.998 | 0.632 | 0.774 | 0.376 | 0.303 | 0.750 | partial | - | - |
| ld-011 | LD | government | held-out | 1.000 | 0.628 | 0.772 | 0.654 | 0.412 | 0.500 | partial | - | - |
| ld-013 | LD | unknown | dev | 1.000 | 1.000 | 1.000 | 0.594 | 0.588 | 0.688 | partial | - | - |
| ld-015 | LD | news | held-out | 0.365 | 1.000 | 0.534 | 0.190 | 0.610 | 0.333 | direct | - | - |
| ld-016 | LD | news | dev | 1.000 | 0.719 | 0.837 | 0.326 | 0.139 | 0.132 | partial | - | - |
| ld-017 | LD | think tank | dev | 1.000 | 0.106 | 0.192 | 0.324 | 0.104 | 0.083 | partial | - | - |
| pf-001 | PF | news | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | MODEL_OUTPUT_INVALID | - |
| pf-003 | PF | think tank | held-out | 1.000 | 0.310 | 0.474 | 0.567 | 0.447 | 0.647 | partial | - | - |
| pf-004 | PF | think tank | dev | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | direct | MODEL_OUTPUT_INVALID | - |
| pf-008 | PF | unknown | dev | 1.000 | 0.466 | 0.636 | 0.161 | 0.124 | 0.300 | direct | - | - |
| pf-010 | PF | think tank | dev | 1.000 | 0.216 | 0.355 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-011 | PF | think tank | dev | 0.862 | 1.000 | 0.926 | 0.357 | 0.450 | 0.571 | partial | - | - |
| pf-014 | PF | think tank | held-out | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | partial | - | - |
| pf-021 | PF | journal | held-out | 1.000 | 0.125 | 0.222 | 0.454 | 0.162 | 0.390 | partial | - | - |
| pf-022 | PF | unknown | dev | 0.623 | 0.956 | 0.754 | 0.439 | 0.635 | 0.250 | partial | - | - |
| pf-024 | PF | news | dev | 1.000 | 0.491 | 0.659 | 0.540 | 0.091 | n/a | direct | - | - |
| pf-026 | PF | think tank | dev | 0.224 | 1.000 | 0.366 | 0.149 | 0.182 | 0.200 | partial | - | - |
| pf-027 | PF | journal | dev | 0.278 | 1.000 | 0.436 | 0.424 | 0.742 | 0.882 | direct | - | - |
| pf-033 | PF | think tank | dev | 1.000 | 0.735 | 0.847 | 0.462 | 0.818 | 0.778 | direct | - | - |
| pf-035 | PF | unknown | held-out | 1.000 | 0.929 | 0.963 | 0.703 | 0.407 | 0.536 | direct | - | - |
| policy-002, policy-016 | Policy | think tank | held-out | 1.000 | 0.206 | 0.342 | 0.000 | 0.000 | 0.000 | partial | - | - |
| policy-003 | Policy | think tank | dev | 0.437 | 0.568 | 0.494 | 0.408 | 0.575 | 0.500 | partial | - | - |
| policy-005 | Policy | unknown | held-out | 1.000 | 1.000 | 1.000 | 0.664 | 0.648 | 0.818 | tangential | - | - |
| policy-006 | Policy | unknown | dev | 0.999 | 1.000 | 1.000 | 0.587 | 0.612 | 0.600 | direct | - | - |
| policy-011 | Policy | news | dev | 0.991 | 1.000 | 0.995 | 0.730 | 0.555 | 0.560 | direct | - | - |
| policy-014 | Policy | unknown | dev | 1.000 | 0.291 | 0.451 | 0.843 | 0.333 | 0.200 | direct | - | - |
| policy-015 | Policy | think tank | dev | 0.393 | 1.000 | 0.564 | 0.365 | 0.608 | 0.571 | partial | - | - |
