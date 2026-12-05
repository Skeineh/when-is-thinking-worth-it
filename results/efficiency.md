# Efficiency: accuracy gained per extra 1,000 tokens and per extra second

Built by `scripts/extra_metrics.py` from `results/<dataset>/summary.csv`. For each pair of modes (same dataset and precision): extra accuracy of the more expensive mode, in percentage points, divided by its extra average tokens (per 1,000) or extra average seconds per question. Negative = the more expensive mode is LESS accurate. When the extra cost is small, the ratio can be large, so read it together with the two differences.

| Dataset | Precision | More expensive | Cheaper | Acc | Extra accuracy (points) | Extra tokens | Extra s / q | Points per 1k tokens | Points per second |
|---|---|---|---|---|---|---|---|---|---|
| AMC 2023 | Q8_0 | NoThinking | Off | 57.5 vs 70.0% | -12.5 | 43 | 0.9 | -289.18 | -14.668 |
| AMC 2023 | Q8_0 | Limited | Off | 70.0 vs 70.0% | +0.0 | 1,515 | 31.3 | +0.00 | +0.000 |
| AMC 2023 | Q8_0 | Extended | Off | 92.5 vs 70.0% | +22.5 | 6,603 | 148.7 | +3.41 | +0.151 |
| AMC 2023 | Q8_0 | Limited | NoThinking | 70.0 vs 57.5% | +12.5 | 1,472 | 30.5 | +8.49 | +0.410 |
| AMC 2023 | Q8_0 | Extended | NoThinking | 92.5 vs 57.5% | +35.0 | 6,559 | 147.9 | +5.34 | +0.237 |
| AMC 2023 | Q8_0 | Extended | Limited | 92.5 vs 70.0% | +22.5 | 5,088 | 117.4 | +4.42 | +0.192 |
| AMC 2023 | Q4_K_M | NoThinking | Off | 60.0 vs 62.5% | -2.5 | 428 | 6.0 | -5.84 | -0.415 |
| AMC 2023 | Q4_K_M | Limited | Off | 60.0 vs 62.5% | -2.5 | 1,535 | 21.5 | -1.63 | -0.116 |
| AMC 2023 | Q4_K_M | Extended | Off | 85.0 vs 62.5% | +22.5 | 6,092 | 95.8 | +3.69 | +0.235 |
| AMC 2023 | Q4_K_M | Limited | NoThinking | 60.0 vs 60.0% | +0.0 | 1,107 | 15.4 | +0.00 | +0.000 |
| AMC 2023 | Q4_K_M | Extended | NoThinking | 85.0 vs 60.0% | +25.0 | 5,665 | 89.8 | +4.41 | +0.278 |
| AMC 2023 | Q4_K_M | Extended | Limited | 85.0 vs 60.0% | +25.0 | 4,557 | 74.3 | +5.49 | +0.336 |
| AIME 2025 | Q8_0 | NoThinking | Off | 26.7 vs 20.0% | +6.7 | 364 | 7.7 | +18.29 | +0.868 |
| AIME 2025 | Q8_0 | Limited | Off | 13.3 vs 20.0% | -6.7 | 2,208 | 46.6 | -3.02 | -0.143 |
| AIME 2025 | Q8_0 | Extended | Off | 40.0 vs 20.0% | +20.0 | 9,941 | 232.8 | +2.01 | +0.086 |
| AIME 2025 | Q8_0 | Limited | NoThinking | 13.3 vs 26.7% | -13.3 | 1,844 | 38.9 | -7.23 | -0.342 |
| AIME 2025 | Q8_0 | Extended | NoThinking | 40.0 vs 26.7% | +13.3 | 9,577 | 225.1 | +1.39 | +0.059 |
| AIME 2025 | Q8_0 | Extended | Limited | 40.0 vs 13.3% | +26.7 | 7,733 | 186.2 | +3.45 | +0.143 |
| AIME 2025 | Q4_K_M | NoThinking | Off | 13.3 vs 13.3% | +0.0 | 550 | 7.6 | +0.00 | +0.000 |
| AIME 2025 | Q4_K_M | Limited | Off | 23.3 vs 13.3% | +10.0 | 2,316 | 33.7 | +4.32 | +0.297 |
| AIME 2025 | Q4_K_M | Extended | Off | 43.3 vs 13.3% | +30.0 | 9,706 | 163.0 | +3.09 | +0.184 |
| AIME 2025 | Q4_K_M | Limited | NoThinking | 23.3 vs 13.3% | +10.0 | 1,766 | 26.1 | +5.66 | +0.384 |
| AIME 2025 | Q4_K_M | Extended | NoThinking | 43.3 vs 13.3% | +30.0 | 9,156 | 155.4 | +3.28 | +0.193 |
| AIME 2025 | Q4_K_M | Extended | Limited | 43.3 vs 23.3% | +20.0 | 7,390 | 129.3 | +2.71 | +0.155 |
| MATH-500 | Q8_0 | NoThinking | Off | 83.6 vs 82.0% | +1.6 | 114 | 2.3 | +14.05 | +0.706 |
| MATH-500 | Q8_0 | Limited | Off | 71.6 vs 82.0% | -10.4 | 853 | 17.2 | -12.20 | -0.606 |
| MATH-500 | Q8_0 | Extended | Off | 95.4 vs 82.0% | +13.4 | 4,201 | 90.9 | +3.19 | +0.147 |
| MATH-500 | Q8_0 | Limited | NoThinking | 71.6 vs 83.6% | -12.0 | 739 | 14.9 | -16.24 | -0.805 |
| MATH-500 | Q8_0 | Extended | NoThinking | 95.4 vs 83.6% | +11.8 | 4,087 | 88.6 | +2.89 | +0.133 |
| MATH-500 | Q8_0 | Extended | Limited | 95.4 vs 71.6% | +23.8 | 3,348 | 73.7 | +7.11 | +0.323 |
| MATH-500 | Q4_K_M | NoThinking | Off | 80.8 vs 77.8% | +3.0 | 162 | 2.2 | +18.54 | +1.356 |
| MATH-500 | Q4_K_M | Limited | Off | 70.2 vs 77.8% | -7.6 | 917 | 12.5 | -8.29 | -0.608 |
| MATH-500 | Q4_K_M | Extended | Off | 94.0 vs 77.8% | +16.2 | 4,155 | 62.2 | +3.90 | +0.260 |
| MATH-500 | Q4_K_M | Limited | NoThinking | 70.2 vs 80.8% | -10.6 | 755 | 10.3 | -14.03 | -1.030 |
| MATH-500 | Q4_K_M | Extended | NoThinking | 94.0 vs 80.8% | +13.2 | 3,993 | 60.0 | +3.31 | +0.220 |
| MATH-500 | Q4_K_M | Extended | Limited | 94.0 vs 70.2% | +23.8 | 3,238 | 49.7 | +7.35 | +0.479 |
| GPQA-Diamond | Q8_0 | NoThinking | Off | 38.9 vs 38.9% | +0.0 | 68 | 1.4 | +0.00 | +0.000 |
| GPQA-Diamond | Q8_0 | Limited | Off | 38.4 vs 38.9% | -0.5 | 384 | 7.6 | -1.31 | -0.066 |
| GPQA-Diamond | Q8_0 | Extended | Off | 57.6 vs 38.9% | +18.7 | 6,707 | 146.4 | +2.79 | +0.128 |
| GPQA-Diamond | Q8_0 | Limited | NoThinking | 38.4 vs 38.9% | -0.5 | 317 | 6.2 | -1.60 | -0.081 |
| GPQA-Diamond | Q8_0 | Extended | NoThinking | 57.6 vs 38.9% | +18.7 | 6,639 | 145.1 | +2.81 | +0.129 |
| GPQA-Diamond | Q8_0 | Extended | Limited | 57.6 vs 38.4% | +19.2 | 6,323 | 138.8 | +3.04 | +0.138 |
| GPQA-Diamond | Q4_K_M | NoThinking | Off | 34.8 vs 33.8% | +1.0 | 45 | 0.6 | +22.29 | +1.712 |
| GPQA-Diamond | Q4_K_M | Limited | Off | 33.8 vs 33.8% | +0.0 | 215 | 2.8 | +0.00 | +0.000 |
| GPQA-Diamond | Q4_K_M | Extended | Off | 52.0 vs 33.8% | +18.2 | 6,816 | 103.8 | +2.67 | +0.175 |
| GPQA-Diamond | Q4_K_M | Limited | NoThinking | 33.8 vs 34.8% | -1.0 | 170 | 2.2 | -5.95 | -0.456 |
| GPQA-Diamond | Q4_K_M | Extended | NoThinking | 52.0 vs 34.8% | +17.2 | 6,770 | 103.2 | +2.54 | +0.166 |
| GPQA-Diamond | Q4_K_M | Extended | Limited | 52.0 vs 33.8% | +18.2 | 6,600 | 101.0 | +2.75 | +0.180 |
| LiveCodeBench | Q8_0 | NoThinking | Off | 46.4 vs 45.3% | +1.1 | 420 | 8.8 | +2.59 | +0.124 |
| LiveCodeBench | Q8_0 | Limited | Off | 61.2 vs 45.3% | +15.9 | 1,904 | 39.4 | +8.38 | +0.404 |
| LiveCodeBench | Q8_0 | Extended | Off | 79.3 vs 45.3% | +34.1 | 6,952 | 156.8 | +4.90 | +0.217 |
| LiveCodeBench | Q8_0 | Limited | NoThinking | 61.2 vs 46.4% | +14.9 | 1,483 | 30.7 | +10.01 | +0.485 |
| LiveCodeBench | Q8_0 | Extended | NoThinking | 79.3 vs 46.4% | +33.0 | 6,532 | 148.0 | +5.05 | +0.223 |
| LiveCodeBench | Q8_0 | Extended | Limited | 79.3 vs 61.2% | +18.1 | 5,048 | 117.4 | +3.59 | +0.154 |
| LiveCodeBench | Q4_K_M | NoThinking | Off | 49.3 vs 42.0% | +7.2 | 803 | 11.4 | +9.03 | +0.634 |
| LiveCodeBench | Q4_K_M | Limited | Off | 55.4 vs 42.0% | +13.4 | 2,227 | 31.6 | +6.02 | +0.424 |
| LiveCodeBench | Q4_K_M | Extended | Off | 69.2 vs 42.0% | +27.2 | 7,333 | 118.6 | +3.71 | +0.229 |
| LiveCodeBench | Q4_K_M | Limited | NoThinking | 55.4 vs 49.3% | +6.2 | 1,425 | 20.2 | +4.32 | +0.306 |
| LiveCodeBench | Q4_K_M | Extended | NoThinking | 69.2 vs 49.3% | +19.9 | 6,530 | 107.2 | +3.05 | +0.186 |
| LiveCodeBench | Q4_K_M | Extended | Limited | 69.2 vs 55.4% | +13.8 | 5,105 | 87.0 | +2.70 | +0.158 |
