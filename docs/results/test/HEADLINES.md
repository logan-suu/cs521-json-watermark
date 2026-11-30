# Test results: headline numbers

Frozen thresholds (5% target FPR, set on calibration): weak z > 0.891, medium/strong z > 1.202. Intervals: 95% bootstrap over 150 test inputs.

## primary (4050 records)

| Method | Level | TPR | FPR | Accuracy | Baseline accuracy | Paired accuracy difference |
| --- | --- | --- | --- | --- | --- | --- |
| entropy_kgw | weak | 0.087 [0.047, 0.133] | 0.064 [0.029, 0.107] | 0.784 [0.722, 0.847] | 0.798 [0.738, 0.853] | -0.013 [-0.044, 0.018] |
| kgw | weak | 0.071 [0.033, 0.116] | 0.064 [0.029, 0.107] | 0.782 [0.724, 0.840] | 0.798 [0.738, 0.853] | -0.016 [-0.033, 0.002] |
| entropy_kgw | medium | 0.044 [0.016, 0.080] | 0.027 [0.007, 0.053] | 0.813 [0.753, 0.871] | 0.791 [0.731, 0.849] | 0.022 [-0.009, 0.056] |
| kgw | medium | 0.038 [0.013, 0.069] | 0.027 [0.007, 0.053] | 0.793 [0.731, 0.851] | 0.791 [0.731, 0.849] | 0.002 [-0.016, 0.022] |
| entropy_kgw | strong | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.849 [0.798, 0.900] | 0.856 [0.804, 0.900] | -0.007 [-0.040, 0.029] |
| kgw | strong | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.853 [0.804, 0.900] | 0.856 [0.804, 0.900] | -0.002 [-0.031, 0.029] |

Reserialization (mean over levels, thresholds frozen): compact entropy_kgw TPR 0.058 / FPR 0.044; compact kgw TPR 0.050 / FPR 0.044; indent2 entropy_kgw TPR 0.101 / FPR 0.102; indent2 kgw TPR 0.106 / FPR 0.102; original entropy_kgw TPR 0.058 / FPR 0.044; original kgw TPR 0.050 / FPR 0.044; sort_keys entropy_kgw TPR 0.076 / FPR 0.062; sort_keys kgw TPR 0.070 / FPR 0.062

## same-delta-2 (4050 records)

| Method | Level | TPR | FPR | Accuracy | Baseline accuracy | Paired accuracy difference |
| --- | --- | --- | --- | --- | --- | --- |
| entropy_kgw | weak | 0.071 [0.033, 0.116] | 0.064 [0.029, 0.107] | 0.791 [0.733, 0.849] | 0.798 [0.738, 0.853] | -0.007 [-0.027, 0.013] |
| kgw | weak | 0.071 [0.033, 0.116] | 0.064 [0.029, 0.107] | 0.782 [0.724, 0.840] | 0.798 [0.738, 0.853] | -0.016 [-0.033, 0.002] |
| entropy_kgw | medium | 0.038 [0.013, 0.069] | 0.027 [0.007, 0.053] | 0.800 [0.740, 0.858] | 0.791 [0.731, 0.849] | 0.009 [-0.013, 0.033] |
| kgw | medium | 0.038 [0.013, 0.069] | 0.027 [0.007, 0.053] | 0.793 [0.731, 0.851] | 0.791 [0.731, 0.849] | 0.002 [-0.016, 0.022] |
| entropy_kgw | strong | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.851 [0.800, 0.898] | 0.856 [0.804, 0.900] | -0.004 [-0.033, 0.024] |
| kgw | strong | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.853 [0.804, 0.900] | 0.856 [0.804, 0.900] | -0.002 [-0.031, 0.029] |

Reserialization (mean over levels, thresholds frozen): compact entropy_kgw TPR 0.050 / FPR 0.044; compact kgw TPR 0.050 / FPR 0.044; indent2 entropy_kgw TPR 0.102 / FPR 0.102; indent2 kgw TPR 0.106 / FPR 0.102; original entropy_kgw TPR 0.050 / FPR 0.044; original kgw TPR 0.050 / FPR 0.044; sort_keys entropy_kgw TPR 0.070 / FPR 0.062; sort_keys kgw TPR 0.070 / FPR 0.062

## same-delta-4 (4050 records)

| Method | Level | TPR | FPR | Accuracy | Baseline accuracy | Paired accuracy difference |
| --- | --- | --- | --- | --- | --- | --- |
| entropy_kgw | weak | 0.087 [0.047, 0.133] | 0.064 [0.029, 0.107] | 0.784 [0.722, 0.847] | 0.798 [0.738, 0.853] | -0.013 [-0.044, 0.018] |
| kgw | weak | 0.104 [0.062, 0.151] | 0.064 [0.029, 0.107] | 0.751 [0.687, 0.813] | 0.798 [0.738, 0.853] | -0.047 [-0.080, -0.013] |
| entropy_kgw | medium | 0.044 [0.016, 0.080] | 0.027 [0.007, 0.053] | 0.813 [0.753, 0.871] | 0.791 [0.731, 0.849] | 0.022 [-0.009, 0.056] |
| kgw | medium | 0.042 [0.013, 0.078] | 0.027 [0.007, 0.053] | 0.811 [0.751, 0.867] | 0.791 [0.731, 0.849] | 0.020 [-0.009, 0.051] |
| entropy_kgw | strong | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.849 [0.798, 0.900] | 0.856 [0.804, 0.900] | -0.007 [-0.040, 0.029] |
| kgw | strong | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.824 [0.769, 0.878] | 0.856 [0.804, 0.900] | -0.031 [-0.069, 0.011] |

Reserialization (mean over levels, thresholds frozen): compact entropy_kgw TPR 0.058 / FPR 0.044; compact kgw TPR 0.063 / FPR 0.044; indent2 entropy_kgw TPR 0.101 / FPR 0.102; indent2 kgw TPR 0.107 / FPR 0.102; original entropy_kgw TPR 0.058 / FPR 0.044; original kgw TPR 0.063 / FPR 0.044; sort_keys entropy_kgw TPR 0.076 / FPR 0.062; sort_keys kgw TPR 0.081 / FPR 0.062

## Second key (30 inputs, seed 101)

See `second-key/detection/REPORT.md`.

## Mechanism (all test conditions)

| Condition | Level | Text identical to no-watermark (same sample, seed) | Mean text z | Generator-trace green fraction | Steps biased | Mean pre-bias entropy (nats/step) | Median tokens |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| entropy-kgw-d2-tauq95 | weak | 0.784 | 0.026 | 0.248 | 0.046 | 0.0245 | 36.0 |
| entropy-kgw-d2-tauq95 | medium | 0.740 | 0.027 | 0.247 | 0.044 | 0.0235 | 36.0 |
| entropy-kgw-d2-tauq95 | strong | 0.933 | 0.080 | 0.255 | 0.019 | 0.0125 | 35.0 |
| entropy-kgw-d4-tauq95 | weak | 0.598 | 0.101 | 0.254 | 0.047 | 0.0258 | 36.0 |
| entropy-kgw-d4-tauq95 | medium | 0.536 | 0.111 | 0.255 | 0.044 | 0.0235 | 35.0 |
| entropy-kgw-d4-tauq95 | strong | 0.916 | 0.096 | 0.257 | 0.018 | 0.0121 | 35.0 |
| kgw-d2 | weak | 0.776 | 0.037 | 0.250 | 0.663 | 0.0243 | 36.0 |
| kgw-d2 | medium | 0.740 | 0.030 | 0.248 | 0.664 | 0.0235 | 36.0 |
| kgw-d2 | strong | 0.924 | 0.086 | 0.255 | 0.658 | 0.0125 | 35.0 |
| kgw-d4 | weak | 0.527 | 0.141 | 0.258 | 0.663 | 0.0257 | 36.0 |
| kgw-d4 | medium | 0.498 | 0.117 | 0.256 | 0.663 | 0.0235 | 35.0 |
| kgw-d4 | strong | 0.878 | 0.123 | 0.257 | 0.659 | 0.0116 | 35.0 |
| no-watermark | weak | 1.000 | -0.032 | 0.242 | 0.000 | 0.0242 | 36.0 |
| no-watermark | medium | 1.000 | -0.059 | 0.240 | 0.000 | 0.0225 | 36.0 |
| no-watermark | strong | 1.000 | 0.048 | 0.248 | 0.000 | 0.0128 | 35.0 |
