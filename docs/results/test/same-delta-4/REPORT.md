# Results

Splits: test. Records 4050, independent inputs 150, seeds 101, 202, 303. Target FPR 0.05; thresholds frozen on calibration data. Intervals are 95% percentile bootstraps over inputs.

## 1. Constraint strength vs detection

![](fig1_constraint_vs_detection.svg)

| Method | Level | Threshold | TPR | FPR | Mean z | Mean green fraction | Mean scored pairs |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: |
| entropy_kgw | weak | 0.891 | 0.087 [0.047, 0.133] | 0.064 [0.029, 0.107] | 0.101 | 0.254 | 35.2 |
| entropy_kgw | medium | 1.202 | 0.044 [0.016, 0.080] | 0.027 [0.007, 0.053] | 0.111 | 0.255 | 34.6 |
| entropy_kgw | strong | 1.202 | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.096 | 0.253 | 33.3 |
| kgw | weak | 0.891 | 0.104 [0.062, 0.151] | 0.064 [0.029, 0.107] | 0.141 | 0.257 | 35.3 |
| kgw | medium | 1.202 | 0.042 [0.013, 0.078] | 0.027 [0.007, 0.053] | 0.117 | 0.255 | 34.7 |
| kgw | strong | 1.202 | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.123 | 0.255 | 33.3 |

## 2. Detection vs correctness

![](fig2_detection_vs_correctness.svg)

| Method | Level | TPR | Accuracy | Baseline accuracy | Paired difference (method − baseline) |
| --- | --- | --- | --- | --- | --- |
| entropy_kgw | weak | 0.087 [0.047, 0.133] | 0.784 [0.722, 0.847] | 0.798 [0.738, 0.853] | -0.013 [-0.044, 0.018] |
| kgw | weak | 0.104 [0.062, 0.151] | 0.751 [0.687, 0.813] | 0.798 [0.738, 0.853] | -0.047 [-0.080, -0.013] |
| entropy_kgw | medium | 0.044 [0.016, 0.080] | 0.813 [0.753, 0.871] | 0.791 [0.731, 0.849] | 0.022 [-0.009, 0.056] |
| kgw | medium | 0.042 [0.013, 0.078] | 0.811 [0.751, 0.867] | 0.791 [0.731, 0.849] | 0.020 [-0.009, 0.051] |
| entropy_kgw | strong | 0.042 [0.013, 0.076] | 0.849 [0.798, 0.900] | 0.856 [0.804, 0.900] | -0.007 [-0.040, 0.029] |
| kgw | strong | 0.042 [0.013, 0.076] | 0.824 [0.769, 0.878] | 0.856 [0.804, 0.900] | -0.031 [-0.069, 0.011] |

## 3. Entropy and output length vs detection

![](fig3_length_vs_detection.svg)

Length tertile edges: 34 and 42 text tokens.

| Tertile | Method | TPR | FPR |
| --- | --- | --- | --- |
| T1 short | entropy_kgw | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| T1 short | kgw | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| T2 middle | entropy_kgw | 0.101 [0.045, 0.168] | 0.082 [0.035, 0.137] |
| T2 middle | kgw | 0.111 [0.051, 0.182] | 0.082 [0.035, 0.137] |
| T3 long | entropy_kgw | 0.074 [0.026, 0.135] | 0.048 [0.008, 0.103] |
| T3 long | kgw | 0.080 [0.030, 0.142] | 0.048 [0.008, 0.103] |

| Level | Method | Mean pre-bias entropy (nats) | Forced-step fraction | Gate open | Effective bias fraction | Median tokens |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| weak | entropy_kgw | 0.0258 | 0.061 | 0.054 | 0.047 | 36.0 |
| weak | kgw | 0.0257 | 0.061 | 1.000 | 0.663 | 36.0 |
| weak | no_watermark | 0.0242 | 0.061 | — | — | 36.0 |
| medium | entropy_kgw | 0.0235 | 0.064 | 0.053 | 0.044 | 35.0 |
| medium | kgw | 0.0235 | 0.064 | 1.000 | 0.663 | 35.0 |
| medium | no_watermark | 0.0225 | 0.064 | — | — | 36.0 |
| strong | entropy_kgw | 0.0121 | 0.061 | 0.030 | 0.018 | 35.0 |
| strong | kgw | 0.0116 | 0.061 | 1.000 | 0.659 | 35.0 |
| strong | no_watermark | 0.0128 | 0.061 | — | — | 35.0 |

Spearman correlation of mean entropy with z (watermarked rows): entropy_kgw -0.227 (n=1350); kgw -0.209 (n=1350)

## 4. Detection before and after reserialization

![](fig4_reserialization.svg)

Thresholds stay frozen; watermarked and no-watermark outputs are transformed identically.

| Variant | Level | Method | TPR | FPR | Mean token change | Parse failures |
| --- | --- | --- | --- | --- | ---: | ---: |
| original | medium | entropy_kgw | 0.044 [0.016, 0.080] | 0.027 [0.007, 0.053] | 0.000 | 0 |
| original | medium | kgw | 0.042 [0.013, 0.078] | 0.027 [0.007, 0.053] | 0.000 | 0 |
| original | strong | entropy_kgw | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.000 | 0 |
| original | strong | kgw | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.000 | 0 |
| original | weak | entropy_kgw | 0.087 [0.047, 0.133] | 0.064 [0.029, 0.107] | 0.000 | 0 |
| original | weak | kgw | 0.104 [0.062, 0.151] | 0.064 [0.029, 0.107] | 0.000 | 0 |
| compact | medium | entropy_kgw | 0.044 [0.016, 0.080] | 0.027 [0.007, 0.053] | 0.000 | 0 |
| compact | medium | kgw | 0.042 [0.013, 0.078] | 0.027 [0.007, 0.053] | 0.000 | 0 |
| compact | strong | entropy_kgw | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.000 | 0 |
| compact | strong | kgw | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.000 | 0 |
| compact | weak | entropy_kgw | 0.087 [0.047, 0.133] | 0.064 [0.029, 0.107] | 0.000 | 0 |
| compact | weak | kgw | 0.104 [0.062, 0.151] | 0.064 [0.029, 0.107] | 0.000 | 0 |
| indent2 | medium | entropy_kgw | 0.058 [0.027, 0.096] | 0.040 [0.013, 0.071] | 0.331 | 0 |
| indent2 | medium | kgw | 0.060 [0.029, 0.098] | 0.040 [0.013, 0.071] | 0.331 | 0 |
| indent2 | strong | entropy_kgw | 0.098 [0.053, 0.151] | 0.091 [0.049, 0.140] | 0.337 | 0 |
| indent2 | strong | kgw | 0.107 [0.060, 0.158] | 0.091 [0.049, 0.140] | 0.337 | 0 |
| indent2 | weak | entropy_kgw | 0.149 [0.098, 0.204] | 0.176 [0.122, 0.233] | 0.328 | 0 |
| indent2 | weak | kgw | 0.153 [0.102, 0.209] | 0.176 [0.122, 0.233] | 0.328 | 0 |
| sort_keys | medium | entropy_kgw | 0.060 [0.027, 0.100] | 0.062 [0.029, 0.100] | 0.337 | 0 |
| sort_keys | medium | kgw | 0.058 [0.024, 0.096] | 0.062 [0.029, 0.100] | 0.337 | 0 |
| sort_keys | strong | entropy_kgw | 0.056 [0.022, 0.093] | 0.056 [0.022, 0.093] | 0.338 | 0 |
| sort_keys | strong | kgw | 0.056 [0.022, 0.093] | 0.056 [0.022, 0.093] | 0.338 | 0 |
| sort_keys | weak | entropy_kgw | 0.113 [0.069, 0.164] | 0.069 [0.033, 0.107] | 0.337 | 0 |
| sort_keys | weak | kgw | 0.129 [0.082, 0.180] | 0.069 [0.033, 0.107] | 0.337 | 0 |

## Per family

| Family | Level | Method | TPR | FPR | Accuracy | Baseline accuracy |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| account_mixed | medium | entropy_kgw | 0.133 | 0.133 | 0.667 | 0.667 |
| account_mixed | medium | kgw | 0.122 | 0.133 | 0.667 | 0.667 |
| account_mixed | strong | entropy_kgw | 0.144 | 0.144 | 0.744 | 0.744 |
| account_mixed | strong | kgw | 0.144 | 0.144 | 0.744 | 0.744 |
| account_mixed | weak | entropy_kgw | 0.067 | 0.067 | 0.656 | 0.656 |
| account_mixed | weak | kgw | 0.133 | 0.067 | 0.656 | 0.656 |
| incident_multi | medium | entropy_kgw | 0.000 | 0.000 | 0.867 | 0.678 |
| incident_multi | medium | kgw | 0.000 | 0.000 | 0.878 | 0.678 |
| incident_multi | strong | entropy_kgw | 0.000 | 0.000 | 0.822 | 0.700 |
| incident_multi | strong | kgw | 0.000 | 0.000 | 0.744 | 0.700 |
| incident_multi | weak | entropy_kgw | 0.000 | 0.000 | 0.811 | 0.722 |
| incident_multi | weak | kgw | 0.000 | 0.000 | 0.700 | 0.722 |
| order_flat | medium | entropy_kgw | 0.000 | 0.000 | 0.656 | 0.689 |
| order_flat | medium | kgw | 0.000 | 0.000 | 0.656 | 0.689 |
| order_flat | strong | entropy_kgw | 0.000 | 0.000 | 0.767 | 0.889 |
| order_flat | strong | kgw | 0.000 | 0.000 | 0.744 | 0.889 |
| order_flat | weak | entropy_kgw | 0.000 | 0.000 | 0.589 | 0.667 |
| order_flat | weak | kgw | 0.000 | 0.000 | 0.589 | 0.667 |
| shipment_items | medium | entropy_kgw | 0.033 | 0.000 | 0.967 | 0.967 |
| shipment_items | medium | kgw | 0.033 | 0.000 | 0.956 | 0.967 |
| shipment_items | strong | entropy_kgw | 0.000 | 0.000 | 0.967 | 0.967 |
| shipment_items | strong | kgw | 0.000 | 0.000 | 0.967 | 0.967 |
| shipment_items | weak | entropy_kgw | 0.156 | 0.078 | 0.967 | 0.978 |
| shipment_items | weak | kgw | 0.178 | 0.078 | 0.911 | 0.978 |
| ticket_nested | medium | entropy_kgw | 0.056 | 0.000 | 0.911 | 0.956 |
| ticket_nested | medium | kgw | 0.056 | 0.000 | 0.900 | 0.956 |
| ticket_nested | strong | entropy_kgw | 0.067 | 0.067 | 0.944 | 0.978 |
| ticket_nested | strong | kgw | 0.067 | 0.067 | 0.922 | 0.978 |
| ticket_nested | weak | entropy_kgw | 0.211 | 0.178 | 0.900 | 0.967 |
| ticket_nested | weak | kgw | 0.211 | 0.178 | 0.900 | 0.967 |

## Supporting metrics

| Method | Records | JSON valid | Schema valid | Truncated | Mean generated tokens | Median latency ratio vs no watermark | Effective bias fraction |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| entropy_kgw | 1350 | 1.000 | 1.000 | 0.000 | 43.8 | 1.00 | 0.037 |
| kgw | 1350 | 1.000 | 1.000 | 0.000 | 44.0 | 1.00 | 0.662 |
| no_watermark | 1350 | 1.000 | 1.000 | 0.000 | 43.9 | 1.00 | — |
