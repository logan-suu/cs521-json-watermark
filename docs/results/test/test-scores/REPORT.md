# Text-side KGW detector — development scores

Detector `kgw-text-zscore-v1`; tokenizer `Qwen/Qwen2.5-3B-Instruct` @ `aa8e72537993ba99e69dfaafa59ed015b17504d1`; key_id `58d032cddca0…`; gamma 0.25.

Uncalibrated development diagnostics: no threshold was selected and no TPR/FPR is claimed.

| Run | Level | n | mean z | max z | p<0.05 | mean green | retok≠trace | compact z | indent2 z (Δtok) | sort_keys z (Δtok) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 | all | 450 | 0.031 | 1.941 | 4 | 0.248 | 450 | 0.031 | 0.281 (0.33) | 0.072 (0.34) |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 | medium | 150 | -0.013 | 1.941 | 2 | 0.245 | 150 | -0.013 | 0.293 (0.33) | 0.081 (0.34) |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 | strong | 150 | 0.067 | 1.941 | 2 | 0.250 | 150 | 0.067 | 0.282 (0.34) | 0.064 (0.34) |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 | weak | 150 | 0.039 | 1.633 | 0 | 0.250 | 150 | 0.039 | 0.268 (0.33) | 0.070 (0.34) |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 | all | 450 | 0.053 | 1.941 | 2 | 0.250 | 450 | 0.053 | 0.250 (0.33) | 0.077 (0.34) |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 | medium | 150 | 0.048 | 1.941 | 1 | 0.249 | 150 | 0.048 | 0.235 (0.33) | 0.092 (0.34) |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 | strong | 150 | 0.096 | 1.941 | 1 | 0.253 | 150 | 0.096 | 0.271 (0.34) | 0.092 (0.34) |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 | weak | 150 | 0.015 | 1.633 | 0 | 0.248 | 150 | 0.015 | 0.245 (0.33) | 0.047 (0.34) |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 | all | 450 | 0.049 | 1.941 | 2 | 0.250 | 450 | 0.049 | 0.267 (0.33) | 0.073 (0.34) |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 | medium | 150 | 0.047 | 1.941 | 1 | 0.249 | 150 | 0.047 | 0.266 (0.33) | 0.075 (0.33) |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 | strong | 150 | 0.077 | 1.941 | 1 | 0.251 | 150 | 0.077 | 0.267 (0.34) | 0.075 (0.34) |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 | weak | 150 | 0.023 | 1.633 | 0 | 0.248 | 150 | 0.023 | 0.270 (0.33) | 0.069 (0.33) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 | all | 450 | 0.099 | 1.941 | 3 | 0.254 | 450 | 0.099 | 0.258 (0.33) | 0.140 (0.34) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 | medium | 150 | 0.082 | 1.941 | 1 | 0.253 | 150 | 0.082 | 0.233 (0.33) | 0.160 (0.34) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 | strong | 150 | 0.095 | 1.941 | 2 | 0.253 | 150 | 0.095 | 0.275 (0.34) | 0.092 (0.34) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 | weak | 150 | 0.122 | 1.668 | 0 | 0.256 | 150 | 0.122 | 0.265 (0.33) | 0.167 (0.34) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 | all | 450 | 0.101 | 1.941 | 1 | 0.254 | 450 | 0.101 | 0.238 (0.33) | 0.124 (0.34) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 | medium | 150 | 0.122 | 1.713 | 0 | 0.255 | 150 | 0.122 | 0.233 (0.33) | 0.140 (0.34) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 | strong | 150 | 0.098 | 1.941 | 1 | 0.253 | 150 | 0.098 | 0.268 (0.34) | 0.095 (0.34) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 | weak | 150 | 0.082 | 1.633 | 0 | 0.253 | 150 | 0.082 | 0.213 (0.33) | 0.137 (0.33) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 | all | 450 | 0.108 | 1.941 | 1 | 0.254 | 450 | 0.108 | 0.251 (0.33) | 0.122 (0.34) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 | medium | 150 | 0.130 | 1.713 | 0 | 0.256 | 150 | 0.130 | 0.240 (0.33) | 0.139 (0.33) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 | strong | 150 | 0.095 | 1.941 | 1 | 0.253 | 150 | 0.095 | 0.280 (0.34) | 0.093 (0.34) |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 | weak | 150 | 0.098 | 1.633 | 0 | 0.254 | 150 | 0.098 | 0.233 (0.33) | 0.133 (0.34) |
| formal-v2-3b-test-kgw-d2-s101 | all | 450 | 0.047 | 1.941 | 4 | 0.250 | 450 | 0.047 | 0.287 (0.33) | 0.087 (0.34) |
| formal-v2-3b-test-kgw-d2-s101 | medium | 150 | -0.002 | 1.941 | 2 | 0.246 | 150 | -0.002 | 0.298 (0.33) | 0.092 (0.34) |
| formal-v2-3b-test-kgw-d2-s101 | strong | 150 | 0.079 | 1.941 | 2 | 0.252 | 150 | 0.079 | 0.287 (0.34) | 0.076 (0.34) |
| formal-v2-3b-test-kgw-d2-s101 | weak | 150 | 0.063 | 1.633 | 0 | 0.252 | 150 | 0.063 | 0.276 (0.33) | 0.093 (0.34) |
| formal-v2-3b-test-kgw-d2-s202 | all | 450 | 0.057 | 1.941 | 2 | 0.250 | 450 | 0.057 | 0.254 (0.33) | 0.083 (0.34) |
| formal-v2-3b-test-kgw-d2-s202 | medium | 150 | 0.045 | 1.941 | 1 | 0.249 | 150 | 0.045 | 0.242 (0.33) | 0.096 (0.34) |
| formal-v2-3b-test-kgw-d2-s202 | strong | 150 | 0.099 | 1.941 | 1 | 0.253 | 150 | 0.099 | 0.274 (0.34) | 0.095 (0.34) |
| formal-v2-3b-test-kgw-d2-s202 | weak | 150 | 0.026 | 1.633 | 0 | 0.249 | 150 | 0.026 | 0.247 (0.33) | 0.058 (0.34) |
| formal-v2-3b-test-kgw-d2-s303 | all | 450 | 0.049 | 1.941 | 2 | 0.250 | 450 | 0.049 | 0.267 (0.33) | 0.072 (0.34) |
| formal-v2-3b-test-kgw-d2-s303 | medium | 150 | 0.047 | 1.941 | 1 | 0.249 | 150 | 0.047 | 0.266 (0.33) | 0.075 (0.33) |
| formal-v2-3b-test-kgw-d2-s303 | strong | 150 | 0.078 | 1.941 | 1 | 0.252 | 150 | 0.078 | 0.268 (0.34) | 0.077 (0.34) |
| formal-v2-3b-test-kgw-d2-s303 | weak | 150 | 0.022 | 1.633 | 0 | 0.248 | 150 | 0.022 | 0.268 (0.33) | 0.066 (0.33) |
| formal-v2-3b-test-kgw-d4-s101 | all | 450 | 0.129 | 1.941 | 3 | 0.256 | 450 | 0.129 | 0.269 (0.33) | 0.175 (0.34) |
| formal-v2-3b-test-kgw-d4-s101 | medium | 150 | 0.073 | 1.941 | 1 | 0.252 | 150 | 0.073 | 0.235 (0.33) | 0.159 (0.34) |
| formal-v2-3b-test-kgw-d4-s101 | strong | 150 | 0.137 | 1.941 | 2 | 0.257 | 150 | 0.137 | 0.290 (0.34) | 0.138 (0.34) |
| formal-v2-3b-test-kgw-d4-s101 | weak | 150 | 0.176 | 1.668 | 0 | 0.260 | 150 | 0.176 | 0.282 (0.33) | 0.229 (0.34) |
| formal-v2-3b-test-kgw-d4-s202 | all | 450 | 0.126 | 1.941 | 1 | 0.256 | 450 | 0.126 | 0.235 (0.33) | 0.144 (0.34) |
| formal-v2-3b-test-kgw-d4-s202 | medium | 150 | 0.131 | 1.713 | 0 | 0.256 | 150 | 0.131 | 0.236 (0.33) | 0.151 (0.34) |
| formal-v2-3b-test-kgw-d4-s202 | strong | 150 | 0.112 | 1.941 | 1 | 0.254 | 150 | 0.112 | 0.271 (0.34) | 0.110 (0.34) |
| formal-v2-3b-test-kgw-d4-s202 | weak | 150 | 0.134 | 1.713 | 0 | 0.257 | 150 | 0.134 | 0.198 (0.33) | 0.170 (0.34) |
| formal-v2-3b-test-kgw-d4-s303 | all | 450 | 0.126 | 1.941 | 1 | 0.256 | 450 | 0.126 | 0.248 (0.33) | 0.132 (0.34) |
| formal-v2-3b-test-kgw-d4-s303 | medium | 150 | 0.147 | 1.713 | 0 | 0.257 | 150 | 0.147 | 0.233 (0.33) | 0.141 (0.34) |
| formal-v2-3b-test-kgw-d4-s303 | strong | 150 | 0.118 | 1.941 | 1 | 0.255 | 150 | 0.118 | 0.283 (0.34) | 0.119 (0.34) |
| formal-v2-3b-test-kgw-d4-s303 | weak | 150 | 0.114 | 1.713 | 0 | 0.255 | 150 | 0.114 | 0.227 (0.33) | 0.136 (0.34) |
| formal-v2-3b-test-no-watermark-s101 | all | 450 | -0.019 | 1.941 | 4 | 0.244 | 450 | -0.019 | 0.294 (0.33) | 0.027 (0.34) |
| formal-v2-3b-test-no-watermark-s101 | medium | 150 | -0.082 | 1.941 | 2 | 0.239 | 150 | -0.082 | 0.296 (0.33) | 0.025 (0.34) |
| formal-v2-3b-test-no-watermark-s101 | strong | 150 | 0.051 | 1.941 | 2 | 0.249 | 150 | 0.051 | 0.283 (0.34) | 0.048 (0.34) |
| formal-v2-3b-test-no-watermark-s101 | weak | 150 | -0.026 | 1.633 | 0 | 0.245 | 150 | -0.026 | 0.304 (0.33) | 0.007 (0.34) |
| formal-v2-3b-test-no-watermark-s202 | all | 450 | 0.004 | 1.941 | 2 | 0.246 | 450 | 0.004 | 0.270 (0.33) | 0.024 (0.34) |
| formal-v2-3b-test-no-watermark-s202 | medium | 150 | -0.030 | 1.941 | 1 | 0.243 | 150 | -0.030 | 0.272 (0.33) | 0.050 (0.34) |
| formal-v2-3b-test-no-watermark-s202 | strong | 150 | 0.069 | 1.941 | 1 | 0.251 | 150 | 0.069 | 0.270 (0.34) | 0.065 (0.34) |
| formal-v2-3b-test-no-watermark-s202 | weak | 150 | -0.025 | 1.633 | 0 | 0.244 | 150 | -0.025 | 0.268 (0.33) | -0.042 (0.34) |
| formal-v2-3b-test-no-watermark-s303 | all | 450 | -0.029 | 1.941 | 2 | 0.243 | 450 | -0.029 | 0.284 (0.33) | 0.023 (0.34) |
| formal-v2-3b-test-no-watermark-s303 | medium | 150 | -0.065 | 1.941 | 1 | 0.240 | 150 | -0.065 | 0.290 (0.33) | 0.047 (0.33) |
| formal-v2-3b-test-no-watermark-s303 | strong | 150 | 0.024 | 1.941 | 1 | 0.247 | 150 | 0.024 | 0.271 (0.34) | 0.021 (0.34) |
| formal-v2-3b-test-no-watermark-s303 | weak | 150 | -0.045 | 1.633 | 0 | 0.243 | 150 | -0.045 | 0.291 (0.33) | -0.001 (0.33) |

| Pair | Paired | Identical texts | …with equal scores |
| --- | ---: | ---: | ---: |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 | 450 | 321 | 321 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 | 450 | 310 | 310 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 | 450 | 349 | 349 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 | 450 | 298 | 298 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 | 450 | 284 | 284 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-kgw-d2-s101 | 450 | 442 | 442 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-kgw-d2-s202 | 450 | 315 | 315 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-kgw-d2-s303 | 450 | 309 | 309 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-kgw-d4-s101 | 450 | 319 | 319 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-kgw-d4-s202 | 450 | 275 | 275 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-kgw-d4-s303 | 450 | 264 | 264 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-no-watermark-s101 | 450 | 369 | 369 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-no-watermark-s202 | 450 | 339 | 339 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s101 vs formal-v2-3b-test-no-watermark-s303 | 450 | 320 | 320 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 | 450 | 326 | 326 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 | 450 | 315 | 315 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 | 450 | 389 | 389 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 | 450 | 326 | 326 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-kgw-d2-s101 | 450 | 314 | 314 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-kgw-d2-s202 | 450 | 437 | 437 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-kgw-d2-s303 | 450 | 325 | 325 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-kgw-d4-s101 | 450 | 285 | 285 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-kgw-d4-s202 | 450 | 357 | 357 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-kgw-d4-s303 | 450 | 310 | 310 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-no-watermark-s101 | 450 | 309 | 309 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-no-watermark-s202 | 450 | 376 | 376 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s202 vs formal-v2-3b-test-no-watermark-s303 | 450 | 299 | 299 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 | 450 | 288 | 288 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 | 450 | 319 | 319 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 | 450 | 368 | 368 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-kgw-d2-s101 | 450 | 306 | 306 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-kgw-d2-s202 | 450 | 325 | 325 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-kgw-d2-s303 | 450 | 448 | 448 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-kgw-d4-s101 | 450 | 265 | 265 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-kgw-d4-s202 | 450 | 299 | 299 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-kgw-d4-s303 | 450 | 350 | 350 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-no-watermark-s101 | 450 | 288 | 288 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-no-watermark-s202 | 450 | 304 | 304 |
| formal-v2-3b-test-entropy-kgw-d2-tauq95-s303 vs formal-v2-3b-test-no-watermark-s303 | 450 | 361 | 361 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 | 450 | 337 | 337 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 | 450 | 326 | 326 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-kgw-d2-s101 | 450 | 343 | 343 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-kgw-d2-s202 | 450 | 307 | 307 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-kgw-d2-s303 | 450 | 287 | 287 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-kgw-d4-s101 | 450 | 411 | 411 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-kgw-d4-s202 | 450 | 313 | 313 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-kgw-d4-s303 | 450 | 304 | 304 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-no-watermark-s101 | 450 | 292 | 292 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-no-watermark-s202 | 450 | 293 | 293 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-no-watermark-s303 | 450 | 256 | 256 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 vs formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 | 450 | 353 | 353 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 vs formal-v2-3b-test-kgw-d2-s101 | 450 | 292 | 292 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 vs formal-v2-3b-test-kgw-d2-s202 | 450 | 376 | 376 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 vs formal-v2-3b-test-kgw-d2-s303 | 450 | 318 | 318 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 vs formal-v2-3b-test-kgw-d4-s101 | 450 | 306 | 306 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 vs formal-v2-3b-test-kgw-d4-s202 | 450 | 409 | 409 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 vs formal-v2-3b-test-kgw-d4-s303 | 450 | 336 | 336 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 vs formal-v2-3b-test-no-watermark-s101 | 450 | 273 | 273 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 vs formal-v2-3b-test-no-watermark-s202 | 450 | 330 | 330 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s202 vs formal-v2-3b-test-no-watermark-s303 | 450 | 272 | 272 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 vs formal-v2-3b-test-kgw-d2-s101 | 450 | 280 | 280 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 vs formal-v2-3b-test-kgw-d2-s202 | 450 | 324 | 324 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 vs formal-v2-3b-test-kgw-d2-s303 | 450 | 367 | 367 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 vs formal-v2-3b-test-kgw-d4-s101 | 450 | 302 | 302 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 vs formal-v2-3b-test-kgw-d4-s202 | 450 | 335 | 335 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 vs formal-v2-3b-test-kgw-d4-s303 | 450 | 427 | 427 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 vs formal-v2-3b-test-no-watermark-s101 | 450 | 259 | 259 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 vs formal-v2-3b-test-no-watermark-s202 | 450 | 284 | 284 |
| formal-v2-3b-test-entropy-kgw-d4-tauq95-s303 vs formal-v2-3b-test-no-watermark-s303 | 450 | 300 | 300 |
| formal-v2-3b-test-kgw-d2-s101 vs formal-v2-3b-test-kgw-d2-s202 | 450 | 309 | 309 |
| formal-v2-3b-test-kgw-d2-s101 vs formal-v2-3b-test-kgw-d2-s303 | 450 | 306 | 306 |
| formal-v2-3b-test-kgw-d2-s101 vs formal-v2-3b-test-kgw-d4-s101 | 450 | 320 | 320 |
| formal-v2-3b-test-kgw-d2-s101 vs formal-v2-3b-test-kgw-d4-s202 | 450 | 272 | 272 |
| formal-v2-3b-test-kgw-d2-s101 vs formal-v2-3b-test-kgw-d4-s303 | 450 | 261 | 261 |
| formal-v2-3b-test-kgw-d2-s101 vs formal-v2-3b-test-no-watermark-s101 | 450 | 366 | 366 |
| formal-v2-3b-test-kgw-d2-s101 vs formal-v2-3b-test-no-watermark-s202 | 450 | 333 | 333 |
| formal-v2-3b-test-kgw-d2-s101 vs formal-v2-3b-test-no-watermark-s303 | 450 | 317 | 317 |
| formal-v2-3b-test-kgw-d2-s202 vs formal-v2-3b-test-kgw-d2-s303 | 450 | 324 | 324 |
| formal-v2-3b-test-kgw-d2-s202 vs formal-v2-3b-test-kgw-d4-s101 | 450 | 289 | 289 |
| formal-v2-3b-test-kgw-d2-s202 vs formal-v2-3b-test-kgw-d4-s202 | 450 | 360 | 360 |
| formal-v2-3b-test-kgw-d2-s202 vs formal-v2-3b-test-kgw-d4-s303 | 450 | 309 | 309 |
| formal-v2-3b-test-kgw-d2-s202 vs formal-v2-3b-test-no-watermark-s101 | 450 | 306 | 306 |
| formal-v2-3b-test-kgw-d2-s202 vs formal-v2-3b-test-no-watermark-s202 | 450 | 372 | 372 |
| formal-v2-3b-test-kgw-d2-s202 vs formal-v2-3b-test-no-watermark-s303 | 450 | 299 | 299 |
| formal-v2-3b-test-kgw-d2-s303 vs formal-v2-3b-test-kgw-d4-s101 | 450 | 265 | 265 |
| formal-v2-3b-test-kgw-d2-s303 vs formal-v2-3b-test-kgw-d4-s202 | 450 | 300 | 300 |
| formal-v2-3b-test-kgw-d2-s303 vs formal-v2-3b-test-kgw-d4-s303 | 450 | 351 | 351 |
| formal-v2-3b-test-kgw-d2-s303 vs formal-v2-3b-test-no-watermark-s101 | 450 | 287 | 287 |
| formal-v2-3b-test-kgw-d2-s303 vs formal-v2-3b-test-no-watermark-s202 | 450 | 303 | 303 |
| formal-v2-3b-test-kgw-d2-s303 vs formal-v2-3b-test-no-watermark-s303 | 450 | 360 | 360 |
| formal-v2-3b-test-kgw-d4-s101 vs formal-v2-3b-test-kgw-d4-s202 | 450 | 299 | 299 |
| formal-v2-3b-test-kgw-d4-s101 vs formal-v2-3b-test-kgw-d4-s303 | 450 | 287 | 287 |
| formal-v2-3b-test-kgw-d4-s101 vs formal-v2-3b-test-no-watermark-s101 | 450 | 265 | 265 |
| formal-v2-3b-test-kgw-d4-s101 vs formal-v2-3b-test-no-watermark-s202 | 450 | 269 | 269 |
| formal-v2-3b-test-kgw-d4-s101 vs formal-v2-3b-test-no-watermark-s303 | 450 | 238 | 238 |
| formal-v2-3b-test-kgw-d4-s202 vs formal-v2-3b-test-kgw-d4-s303 | 450 | 328 | 328 |
| formal-v2-3b-test-kgw-d4-s202 vs formal-v2-3b-test-no-watermark-s101 | 450 | 258 | 258 |
| formal-v2-3b-test-kgw-d4-s202 vs formal-v2-3b-test-no-watermark-s202 | 450 | 310 | 310 |
| formal-v2-3b-test-kgw-d4-s202 vs formal-v2-3b-test-no-watermark-s303 | 450 | 257 | 257 |
| formal-v2-3b-test-kgw-d4-s303 vs formal-v2-3b-test-no-watermark-s101 | 450 | 239 | 239 |
| formal-v2-3b-test-kgw-d4-s303 vs formal-v2-3b-test-no-watermark-s202 | 450 | 270 | 270 |
| formal-v2-3b-test-kgw-d4-s303 vs formal-v2-3b-test-no-watermark-s303 | 450 | 281 | 281 |
| formal-v2-3b-test-no-watermark-s101 vs formal-v2-3b-test-no-watermark-s202 | 450 | 339 | 339 |
| formal-v2-3b-test-no-watermark-s101 vs formal-v2-3b-test-no-watermark-s303 | 450 | 346 | 346 |
| formal-v2-3b-test-no-watermark-s202 vs formal-v2-3b-test-no-watermark-s303 | 450 | 322 | 322 |
