# Text-side KGW detector — development scores

Detector `kgw-text-zscore-v1`; tokenizer `Qwen/Qwen2.5-3B-Instruct` @ `aa8e72537993ba99e69dfaafa59ed015b17504d1`; key_id `5fb2ba90a461…`; gamma 0.25.

Uncalibrated development diagnostics: no threshold was selected and no TPR/FPR is claimed.

| Run | Level | n | mean z | max z | p<0.05 | mean green | retok≠trace | compact z | indent2 z (Δtok) | sort_keys z (Δtok) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| formal-v2-3b-test-no-watermark-s101 | all | 450 | -0.077 | 3.200 | 18 | 0.248 | 450 | -0.077 | -0.406 (0.33) | -0.167 (0.34) |
| formal-v2-3b-test-no-watermark-s101 | medium | 150 | -0.050 | 2.828 | 5 | 0.250 | 150 | -0.050 | -0.398 (0.33) | -0.161 (0.34) |
| formal-v2-3b-test-no-watermark-s101 | strong | 150 | -0.089 | 3.200 | 8 | 0.247 | 150 | -0.089 | -0.400 (0.34) | -0.148 (0.34) |
| formal-v2-3b-test-no-watermark-s101 | weak | 150 | -0.092 | 2.828 | 5 | 0.247 | 150 | -0.092 | -0.420 (0.33) | -0.191 (0.34) |
| formal-v2-3b-test-secondkey-entropy-kgw-d4-tauq95-s101 | all | 90 | -0.116 | 2.708 | 3 | 0.245 | 90 | -0.116 | -0.337 (0.33) | -0.239 (0.34) |
| formal-v2-3b-test-secondkey-entropy-kgw-d4-tauq95-s101 | medium | 30 | -0.072 | 2.708 | 1 | 0.249 | 30 | -0.072 | -0.324 (0.33) | -0.225 (0.34) |
| formal-v2-3b-test-secondkey-entropy-kgw-d4-tauq95-s101 | strong | 30 | -0.161 | 2.708 | 1 | 0.241 | 30 | -0.161 | -0.350 (0.34) | -0.238 (0.34) |
| formal-v2-3b-test-secondkey-entropy-kgw-d4-tauq95-s101 | weak | 30 | -0.114 | 2.708 | 1 | 0.245 | 30 | -0.114 | -0.337 (0.32) | -0.255 (0.34) |
| formal-v2-3b-test-secondkey-kgw-d2-s101 | all | 90 | -0.121 | 2.708 | 3 | 0.244 | 90 | -0.121 | -0.342 (0.33) | -0.236 (0.34) |
| formal-v2-3b-test-secondkey-kgw-d2-s101 | medium | 30 | -0.064 | 2.708 | 1 | 0.249 | 30 | -0.064 | -0.330 (0.33) | -0.218 (0.34) |
| formal-v2-3b-test-secondkey-kgw-d2-s101 | strong | 30 | -0.161 | 2.708 | 1 | 0.241 | 30 | -0.161 | -0.350 (0.34) | -0.238 (0.34) |
| formal-v2-3b-test-secondkey-kgw-d2-s101 | weak | 30 | -0.138 | 2.708 | 1 | 0.243 | 30 | -0.138 | -0.347 (0.32) | -0.253 (0.34) |

| Pair | Paired | Identical texts | …with equal scores |
| --- | ---: | ---: | ---: |
| formal-v2-3b-test-secondkey-entropy-kgw-d4-tauq95-s101 vs formal-v2-3b-test-secondkey-kgw-d2-s101 | 90 | 86 | 86 |
