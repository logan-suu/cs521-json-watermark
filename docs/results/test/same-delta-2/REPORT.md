# Results

Splits: test. Records 4050, independent inputs 150, seeds 101, 202, 303. Target FPR 0.05; thresholds frozen on calibration data. Intervals are 95% percentile bootstraps over inputs.

## 1. Constraint strength vs detection

![](fig1_constraint_vs_detection.svg)

| Method | Level | Threshold | TPR | FPR | Mean z | Mean green fraction | Mean scored pairs |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: |
| entropy_kgw | weak | 0.891 | 0.071 [0.033, 0.116] | 0.064 [0.029, 0.107] | 0.026 | 0.249 | 34.9 |
| entropy_kgw | medium | 1.202 | 0.038 [0.013, 0.069] | 0.027 [0.007, 0.053] | 0.027 | 0.248 | 34.6 |
| entropy_kgw | strong | 1.202 | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.080 | 0.252 | 33.3 |
| kgw | weak | 0.891 | 0.071 [0.033, 0.116] | 0.064 [0.029, 0.107] | 0.037 | 0.249 | 34.9 |
| kgw | medium | 1.202 | 0.038 [0.013, 0.069] | 0.027 [0.007, 0.053] | 0.030 | 0.248 | 34.6 |
| kgw | strong | 1.202 | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.086 | 0.252 | 33.3 |

## 2. Detection vs correctness

![](fig2_detection_vs_correctness.svg)

| Method | Level | TPR | Accuracy | Baseline accuracy | Paired difference (method − baseline) |
| --- | --- | --- | --- | --- | --- |
| entropy_kgw | weak | 0.071 [0.033, 0.116] | 0.791 [0.733, 0.849] | 0.798 [0.738, 0.853] | -0.007 [-0.027, 0.013] |
| kgw | weak | 0.071 [0.033, 0.116] | 0.782 [0.724, 0.840] | 0.798 [0.738, 0.853] | -0.016 [-0.033, 0.002] |
| entropy_kgw | medium | 0.038 [0.013, 0.069] | 0.800 [0.740, 0.858] | 0.791 [0.731, 0.849] | 0.009 [-0.013, 0.033] |
| kgw | medium | 0.038 [0.013, 0.069] | 0.793 [0.731, 0.851] | 0.791 [0.731, 0.849] | 0.002 [-0.016, 0.022] |
| entropy_kgw | strong | 0.042 [0.013, 0.076] | 0.851 [0.800, 0.898] | 0.856 [0.804, 0.900] | -0.004 [-0.033, 0.024] |
| kgw | strong | 0.042 [0.013, 0.076] | 0.853 [0.804, 0.900] | 0.856 [0.804, 0.900] | -0.002 [-0.031, 0.029] |

## 3. Entropy and output length vs detection

![](fig3_length_vs_detection.svg)

Length tertile edges: 34 and 42 text tokens.

| Tertile | Method | TPR | FPR |
| --- | --- | --- | --- |
| T1 short | entropy_kgw | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| T1 short | kgw | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| T2 middle | entropy_kgw | 0.099 [0.041, 0.168] | 0.082 [0.035, 0.137] |
| T2 middle | kgw | 0.099 [0.043, 0.164] | 0.082 [0.035, 0.137] |
| T3 long | entropy_kgw | 0.052 [0.010, 0.110] | 0.048 [0.008, 0.103] |
| T3 long | kgw | 0.052 [0.010, 0.110] | 0.048 [0.008, 0.103] |

| Level | Method | Mean pre-bias entropy (nats) | Forced-step fraction | Gate open | Effective bias fraction | Median tokens |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| weak | entropy_kgw | 0.0245 | 0.061 | 0.053 | 0.046 | 36.0 |
| weak | kgw | 0.0243 | 0.061 | 1.000 | 0.663 | 36.0 |
| weak | no_watermark | 0.0242 | 0.061 | — | — | 36.0 |
| medium | entropy_kgw | 0.0235 | 0.064 | 0.056 | 0.044 | 36.0 |
| medium | kgw | 0.0235 | 0.064 | 1.000 | 0.664 | 36.0 |
| medium | no_watermark | 0.0225 | 0.064 | — | — | 36.0 |
| strong | entropy_kgw | 0.0125 | 0.061 | 0.031 | 0.019 | 35.0 |
| strong | kgw | 0.0125 | 0.061 | 1.000 | 0.658 | 35.0 |
| strong | no_watermark | 0.0128 | 0.061 | — | — | 35.0 |

Spearman correlation of mean entropy with z (watermarked rows): entropy_kgw -0.298 (n=1350); kgw -0.290 (n=1350)

## 4. Detection before and after reserialization

![](fig4_reserialization.svg)

Thresholds stay frozen; watermarked and no-watermark outputs are transformed identically.

| Variant | Level | Method | TPR | FPR | Mean token change | Parse failures |
| --- | --- | --- | --- | --- | ---: | ---: |
| original | medium | entropy_kgw | 0.038 [0.013, 0.069] | 0.027 [0.007, 0.053] | 0.000 | 0 |
| original | medium | kgw | 0.038 [0.013, 0.069] | 0.027 [0.007, 0.053] | 0.000 | 0 |
| original | strong | entropy_kgw | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.000 | 0 |
| original | strong | kgw | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.000 | 0 |
| original | weak | entropy_kgw | 0.071 [0.033, 0.116] | 0.064 [0.029, 0.107] | 0.000 | 0 |
| original | weak | kgw | 0.071 [0.033, 0.116] | 0.064 [0.029, 0.107] | 0.000 | 0 |
| compact | medium | entropy_kgw | 0.038 [0.013, 0.069] | 0.027 [0.007, 0.053] | 0.000 | 0 |
| compact | medium | kgw | 0.038 [0.013, 0.069] | 0.027 [0.007, 0.053] | 0.000 | 0 |
| compact | strong | entropy_kgw | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.000 | 0 |
| compact | strong | kgw | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.000 | 0 |
| compact | weak | entropy_kgw | 0.071 [0.033, 0.116] | 0.064 [0.029, 0.107] | 0.000 | 0 |
| compact | weak | kgw | 0.071 [0.033, 0.116] | 0.064 [0.029, 0.107] | 0.000 | 0 |
| indent2 | medium | entropy_kgw | 0.058 [0.027, 0.093] | 0.040 [0.013, 0.071] | 0.331 | 0 |
| indent2 | medium | kgw | 0.058 [0.027, 0.093] | 0.040 [0.013, 0.071] | 0.331 | 0 |
| indent2 | strong | entropy_kgw | 0.096 [0.053, 0.144] | 0.091 [0.049, 0.140] | 0.337 | 0 |
| indent2 | strong | kgw | 0.102 [0.058, 0.153] | 0.091 [0.049, 0.140] | 0.337 | 0 |
| indent2 | weak | entropy_kgw | 0.153 [0.102, 0.209] | 0.176 [0.122, 0.233] | 0.327 | 0 |
| indent2 | weak | kgw | 0.158 [0.104, 0.213] | 0.176 [0.122, 0.233] | 0.327 | 0 |
| sort_keys | medium | entropy_kgw | 0.062 [0.029, 0.100] | 0.062 [0.029, 0.100] | 0.336 | 0 |
| sort_keys | medium | kgw | 0.062 [0.029, 0.100] | 0.062 [0.029, 0.100] | 0.336 | 0 |
| sort_keys | strong | entropy_kgw | 0.056 [0.022, 0.093] | 0.056 [0.022, 0.093] | 0.338 | 0 |
| sort_keys | strong | kgw | 0.056 [0.022, 0.093] | 0.056 [0.022, 0.093] | 0.338 | 0 |
| sort_keys | weak | entropy_kgw | 0.091 [0.051, 0.136] | 0.069 [0.033, 0.107] | 0.337 | 0 |
| sort_keys | weak | kgw | 0.091 [0.051, 0.136] | 0.069 [0.033, 0.107] | 0.337 | 0 |

## Per family

| Family | Level | Method | TPR | FPR | Accuracy | Baseline accuracy |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| account_mixed | medium | entropy_kgw | 0.133 | 0.133 | 0.667 | 0.667 |
| account_mixed | medium | kgw | 0.133 | 0.133 | 0.667 | 0.667 |
| account_mixed | strong | entropy_kgw | 0.144 | 0.144 | 0.744 | 0.744 |
| account_mixed | strong | kgw | 0.144 | 0.144 | 0.744 | 0.744 |
| account_mixed | weak | entropy_kgw | 0.067 | 0.067 | 0.656 | 0.656 |
| account_mixed | weak | kgw | 0.067 | 0.067 | 0.656 | 0.656 |
| incident_multi | medium | entropy_kgw | 0.000 | 0.000 | 0.767 | 0.678 |
| incident_multi | medium | kgw | 0.000 | 0.000 | 0.733 | 0.678 |
| incident_multi | strong | entropy_kgw | 0.000 | 0.000 | 0.789 | 0.700 |
| incident_multi | strong | kgw | 0.000 | 0.000 | 0.811 | 0.700 |
| incident_multi | weak | entropy_kgw | 0.000 | 0.000 | 0.756 | 0.722 |
| incident_multi | weak | kgw | 0.000 | 0.000 | 0.711 | 0.722 |
| order_flat | medium | entropy_kgw | 0.000 | 0.000 | 0.689 | 0.689 |
| order_flat | medium | kgw | 0.000 | 0.000 | 0.689 | 0.689 |
| order_flat | strong | entropy_kgw | 0.000 | 0.000 | 0.800 | 0.889 |
| order_flat | strong | kgw | 0.000 | 0.000 | 0.800 | 0.889 |
| order_flat | weak | entropy_kgw | 0.000 | 0.000 | 0.656 | 0.667 |
| order_flat | weak | kgw | 0.000 | 0.000 | 0.656 | 0.667 |
| shipment_items | medium | entropy_kgw | 0.022 | 0.000 | 0.956 | 0.967 |
| shipment_items | medium | kgw | 0.022 | 0.000 | 0.956 | 0.967 |
| shipment_items | strong | entropy_kgw | 0.000 | 0.000 | 0.967 | 0.967 |
| shipment_items | strong | kgw | 0.000 | 0.000 | 0.967 | 0.967 |
| shipment_items | weak | entropy_kgw | 0.078 | 0.078 | 0.967 | 0.978 |
| shipment_items | weak | kgw | 0.078 | 0.078 | 0.967 | 0.978 |
| ticket_nested | medium | entropy_kgw | 0.033 | 0.000 | 0.922 | 0.956 |
| ticket_nested | medium | kgw | 0.033 | 0.000 | 0.922 | 0.956 |
| ticket_nested | strong | entropy_kgw | 0.067 | 0.067 | 0.956 | 0.978 |
| ticket_nested | strong | kgw | 0.067 | 0.067 | 0.944 | 0.978 |
| ticket_nested | weak | entropy_kgw | 0.211 | 0.178 | 0.922 | 0.967 |
| ticket_nested | weak | kgw | 0.211 | 0.178 | 0.922 | 0.967 |

## Supporting metrics

| Method | Records | JSON valid | Schema valid | Truncated | Mean generated tokens | Median latency ratio vs no watermark | Effective bias fraction |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| entropy_kgw | 1350 | 1.000 | 1.000 | 0.000 | 43.8 | 1.00 | 0.036 |
| kgw | 1350 | 1.000 | 1.000 | 0.000 | 43.8 | 1.00 | 0.662 |
| no_watermark | 1350 | 1.000 | 1.000 | 0.000 | 43.9 | 1.00 | — |
