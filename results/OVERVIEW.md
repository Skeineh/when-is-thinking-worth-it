# Results overview

The tables summarize pass@1 (one answer per question) for five benchmarks and
both model precisions. They use the published benchmark summaries and paired
McNemar tables. [Final paper](../docs/Final%20Paper%20ADV%20LLM.pdf)

## Accuracy

| Dataset | n | Precision | Off | NoThinking | Limited | Extended |
|---|---|---|---|---|---|---|
| AMC 2023 | 40 | Q8_0 | 70.0% | 57.5% | 70.0% | 92.5% |
| AMC 2023 | 40 | Q4_K_M | 62.5% | 60.0% | 60.0% | 85.0% |
| AIME 2025 | 30 | Q8_0 | 20.0% | 26.7% | 13.3% | 40.0% |
| AIME 2025 | 30 | Q4_K_M | 13.3% | 13.3% | 23.3% | 43.3% |
| MATH-500 | 500 | Q8_0 | 82.0% | 83.6% | 71.6% | 95.4% |
| MATH-500 | 500 | Q4_K_M | 77.8% | 80.8% | 70.2% | 94.0% |
| GPQA-Diamond | 198 | Q8_0 | 38.9% | 38.9% | 38.4% | 57.6% |
| GPQA-Diamond | 198 | Q4_K_M | 33.8% | 34.8% | 33.8% | 52.0% |
| LiveCodeBench | 276 | Q8_0 | 45.3% | 46.4% | 61.2% | 79.3% |
| LiveCodeBench | 276 | Q4_K_M | 42.0% | 49.3% | 55.4% | 69.2% |

## Average total tokens per question

| Dataset | Precision | Off | NoThinking | Limited | Extended |
|---|---|---|---|---|---|
| AMC 2023 | Q8_0 | 1,101 | 1,144 | 2,615 | 7,703 |
| AMC 2023 | Q4_K_M | 1,033 | 1,461 | 2,568 | 7,125 |
| AIME 2025 | Q8_0 | 1,629 | 1,994 | 3,837 | 11,570 |
| AIME 2025 | Q4_K_M | 1,658 | 2,208 | 3,974 | 11,364 |
| MATH-500 | Q8_0 | 562 | 676 | 1,415 | 4,763 |
| MATH-500 | Q4_K_M | 535 | 697 | 1,452 | 4,690 |
| GPQA-Diamond | Q8_0 | 70 | 138 | 454 | 6,777 |
| GPQA-Diamond | Q4_K_M | 28 | 73 | 243 | 6,843 |
| LiveCodeBench | Q8_0 | 315 | 735 | 2,219 | 7,267 |
| LiveCodeBench | Q4_K_M | 618 | 1,421 | 2,846 | 7,951 |

## Cost of each mode (average per question)

| Dataset | Precision | Mode | Time | Energy (kJ, est.) | Thinking cut | Answer hit 4,096 |
|---|---|---|---|---|---|---|
| AMC 2023 | Q8_0 | Off | 22 s | 1.8 | 0 | 0 |
| AMC 2023 | Q8_0 | NoThinking | 23 s | 1.9 | 0 | 0 |
| AMC 2023 | Q8_0 | Limited | 53 s | 4.6 | 39 | 8 |
| AMC 2023 | Q8_0 | Extended | 170 s | 14.9 | 7 | 0 |
| AMC 2023 | Q4_K_M | Off | 14 s | 1.3 | 0 | 0 |
| AMC 2023 | Q4_K_M | NoThinking | 20 s | 1.9 | 0 | 4 |
| AMC 2023 | Q4_K_M | Limited | 35 s | 3.3 | 38 | 7 |
| AMC 2023 | Q4_K_M | Extended | 109 s | 10.6 | 9 | 0 |
| AIME 2025 | Q8_0 | Off | 32 s | 2.8 | 0 | 1 |
| AIME 2025 | Q8_0 | NoThinking | 40 s | 3.4 | 0 | 4 |
| AIME 2025 | Q8_0 | Limited | 79 s | 6.7 | 30 | 7 |
| AIME 2025 | Q8_0 | Extended | 265 s | 23.7 | 19 | 1 |
| AIME 2025 | Q4_K_M | Off | 22 s | 2.1 | 0 | 2 |
| AIME 2025 | Q4_K_M | NoThinking | 30 s | 2.8 | 0 | 4 |
| AIME 2025 | Q4_K_M | Limited | 56 s | 5.4 | 30 | 10 |
| AIME 2025 | Q4_K_M | Extended | 185 s | 18.0 | 20 | 1 |
| MATH-500 | Q8_0 | Off | 11 s | 1.0 | 0 | 4 |
| MATH-500 | Q8_0 | NoThinking | 13 s | 1.2 | 0 | 6 |
| MATH-500 | Q8_0 | Limited | 28 s | 2.4 | 500 | 30 |
| MATH-500 | Q8_0 | Extended | 102 s | 9.0 | 34 | 1 |
| MATH-500 | Q4_K_M | Off | 7 s | 0.7 | 0 | 3 |
| MATH-500 | Q4_K_M | NoThinking | 9 s | 0.9 | 0 | 7 |
| MATH-500 | Q4_K_M | Limited | 19 s | 1.9 | 496 | 42 |
| MATH-500 | Q4_K_M | Extended | 69 s | 6.8 | 34 | 1 |
| GPQA-Diamond | Q8_0 | Off | 1 s | 0.1 | 0 | 0 |
| GPQA-Diamond | Q8_0 | NoThinking | 3 s | 0.2 | 0 | 2 |
| GPQA-Diamond | Q8_0 | Limited | 9 s | 0.8 | 198 | 2 |
| GPQA-Diamond | Q8_0 | Extended | 148 s | 13.0 | 15 | 0 |
| GPQA-Diamond | Q4_K_M | Off | 0 s | 0.0 | 0 | 0 |
| GPQA-Diamond | Q4_K_M | NoThinking | 1 s | 0.1 | 0 | 0 |
| GPQA-Diamond | Q4_K_M | Limited | 3 s | 0.3 | 198 | 0 |
| GPQA-Diamond | Q4_K_M | Extended | 104 s | 10.2 | 16 | 0 |
| LiveCodeBench | Q8_0 | Off | 6 s | 0.5 | 0 | 1 |
| LiveCodeBench | Q8_0 | NoThinking | 15 s | 1.3 | 0 | 21 |
| LiveCodeBench | Q8_0 | Limited | 46 s | 4.0 | 276 | 77 |
| LiveCodeBench | Q8_0 | Extended | 163 s | 14.3 | 52 | 2 |
| LiveCodeBench | Q4_K_M | Off | 9 s | 0.8 | 0 | 12 |
| LiveCodeBench | Q4_K_M | NoThinking | 20 s | 1.9 | 0 | 64 |
| LiveCodeBench | Q4_K_M | Limited | 40 s | 3.8 | 260 | 80 |
| LiveCodeBench | Q4_K_M | Extended | 127 s | 12.4 | 63 | 9 |

## Key paired comparisons (McNemar, no multiple-comparison correction)

χ² version (1 df) for MATH-500, GPQA and LiveCodeBench; exact binomial version for the small sets (AMC 2023, AIME 2025), as on the deck's McNemar slide.

| Dataset | A | B | Acc A | Acc B | A right, B wrong | A wrong, B right | Test | p |
|---|---|---|---|---|---|---|---|---|
| AMC 2023 | Q8_0 NoThinking | Q8_0 Limited | 57.5% | 70.0% | 2 | 7 | exact | 0.1797 |
| AMC 2023 | Q8_0 NoThinking | Q8_0 Extended | 57.5% | 92.5% | 0 | 14 | exact | 0.0001 |
| AMC 2023 | Q8_0 Off | Q8_0 NoThinking | 70.0% | 57.5% | 7 | 2 | exact | 0.1797 |
| AMC 2023 | Q4_K_M NoThinking | Q4_K_M Limited | 60.0% | 60.0% | 5 | 5 | exact | 1.0000 |
| AMC 2023 | Q4_K_M NoThinking | Q4_K_M Extended | 60.0% | 85.0% | 1 | 11 | exact | 0.0063 |
| AMC 2023 | Q4_K_M Off | Q4_K_M NoThinking | 62.5% | 60.0% | 5 | 4 | exact | 1.0000 |
| AMC 2023 | Q8_0 Off | Q4_K_M Off | 70.0% | 62.5% | 6 | 3 | exact | 0.5078 |
| AMC 2023 | Q8_0 NoThinking | Q4_K_M NoThinking | 57.5% | 60.0% | 3 | 4 | exact | 1.0000 |
| AMC 2023 | Q8_0 Limited | Q4_K_M Limited | 70.0% | 60.0% | 7 | 3 | exact | 0.3438 |
| AMC 2023 | Q8_0 Extended | Q4_K_M Extended | 92.5% | 85.0% | 3 | 0 | exact | 0.2500 |
| AIME 2025 | Q8_0 NoThinking | Q8_0 Limited | 26.7% | 13.3% | 6 | 2 | exact | 0.2891 |
| AIME 2025 | Q8_0 NoThinking | Q8_0 Extended | 26.7% | 40.0% | 2 | 6 | exact | 0.2891 |
| AIME 2025 | Q8_0 Off | Q8_0 NoThinking | 20.0% | 26.7% | 2 | 4 | exact | 0.6875 |
| AIME 2025 | Q4_K_M NoThinking | Q4_K_M Limited | 13.3% | 23.3% | 0 | 3 | exact | 0.2500 |
| AIME 2025 | Q4_K_M NoThinking | Q4_K_M Extended | 13.3% | 43.3% | 0 | 9 | exact | 0.0039 |
| AIME 2025 | Q4_K_M Off | Q4_K_M NoThinking | 13.3% | 13.3% | 1 | 1 | exact | 1.0000 |
| AIME 2025 | Q8_0 Off | Q4_K_M Off | 20.0% | 13.3% | 3 | 1 | exact | 0.6250 |
| AIME 2025 | Q8_0 NoThinking | Q4_K_M NoThinking | 26.7% | 13.3% | 4 | 0 | exact | 0.1250 |
| AIME 2025 | Q8_0 Limited | Q4_K_M Limited | 13.3% | 23.3% | 3 | 6 | exact | 0.5078 |
| AIME 2025 | Q8_0 Extended | Q4_K_M Extended | 40.0% | 43.3% | 1 | 2 | exact | 1.0000 |
| MATH-500 | Q8_0 NoThinking | Q8_0 Limited | 83.6% | 71.6% | 80 | 20 | χ² | 0.0000 |
| MATH-500 | Q8_0 NoThinking | Q8_0 Extended | 83.6% | 95.4% | 5 | 64 | χ² | 0.0000 |
| MATH-500 | Q8_0 Off | Q8_0 NoThinking | 82.0% | 83.6% | 29 | 37 | χ² | 0.3248 |
| MATH-500 | Q4_K_M NoThinking | Q4_K_M Limited | 80.8% | 70.2% | 83 | 30 | χ² | 0.0000 |
| MATH-500 | Q4_K_M NoThinking | Q4_K_M Extended | 80.8% | 94.0% | 8 | 74 | χ² | 0.0000 |
| MATH-500 | Q4_K_M Off | Q4_K_M NoThinking | 77.8% | 80.8% | 31 | 46 | χ² | 0.0874 |
| MATH-500 | Q8_0 Off | Q4_K_M Off | 82.0% | 77.8% | 48 | 27 | χ² | 0.0153 |
| MATH-500 | Q8_0 NoThinking | Q4_K_M NoThinking | 83.6% | 80.8% | 41 | 27 | χ² | 0.0896 |
| MATH-500 | Q8_0 Limited | Q4_K_M Limited | 71.6% | 70.2% | 51 | 44 | χ² | 0.4726 |
| MATH-500 | Q8_0 Extended | Q4_K_M Extended | 95.4% | 94.0% | 15 | 8 | χ² | 0.1444 |
| GPQA-Diamond | Q8_0 NoThinking | Q8_0 Limited | 38.9% | 38.4% | 6 | 5 | χ² | 0.7630 |
| GPQA-Diamond | Q8_0 NoThinking | Q8_0 Extended | 38.9% | 57.6% | 17 | 54 | χ² | 0.0000 |
| GPQA-Diamond | Q8_0 Off | Q8_0 NoThinking | 38.9% | 38.9% | 4 | 4 | χ² | 1.0000 |
| GPQA-Diamond | Q4_K_M NoThinking | Q4_K_M Limited | 34.8% | 33.8% | 6 | 4 | χ² | 0.5271 |
| GPQA-Diamond | Q4_K_M NoThinking | Q4_K_M Extended | 34.8% | 52.0% | 12 | 46 | χ² | 0.0000 |
| GPQA-Diamond | Q4_K_M Off | Q4_K_M NoThinking | 33.8% | 34.8% | 2 | 4 | χ² | 0.4142 |
| GPQA-Diamond | Q8_0 Off | Q4_K_M Off | 38.9% | 33.8% | 22 | 12 | χ² | 0.0863 |
| GPQA-Diamond | Q8_0 NoThinking | Q4_K_M NoThinking | 38.9% | 34.8% | 22 | 14 | χ² | 0.1824 |
| GPQA-Diamond | Q8_0 Limited | Q4_K_M Limited | 38.4% | 33.8% | 21 | 12 | χ² | 0.1172 |
| GPQA-Diamond | Q8_0 Extended | Q4_K_M Extended | 57.6% | 52.0% | 25 | 14 | χ² | 0.0782 |
| LiveCodeBench | Q8_0 NoThinking | Q8_0 Limited | 46.4% | 61.2% | 9 | 50 | χ² | 0.0000 |
| LiveCodeBench | Q8_0 NoThinking | Q8_0 Extended | 46.4% | 79.3% | 15 | 106 | χ² | 0.0000 |
| LiveCodeBench | Q8_0 Off | Q8_0 NoThinking | 45.3% | 46.4% | 17 | 20 | χ² | 0.6219 |
| LiveCodeBench | Q4_K_M NoThinking | Q4_K_M Limited | 49.3% | 55.4% | 15 | 32 | χ² | 0.0131 |
| LiveCodeBench | Q4_K_M NoThinking | Q4_K_M Extended | 49.3% | 69.2% | 14 | 69 | χ² | 0.0000 |
| LiveCodeBench | Q4_K_M Off | Q4_K_M NoThinking | 42.0% | 49.3% | 15 | 35 | χ² | 0.0047 |
| LiveCodeBench | Q8_0 Off | Q4_K_M Off | 45.3% | 42.0% | 25 | 16 | χ² | 0.1599 |
| LiveCodeBench | Q8_0 NoThinking | Q4_K_M NoThinking | 46.4% | 49.3% | 17 | 25 | χ² | 0.2170 |
| LiveCodeBench | Q8_0 Limited | Q4_K_M Limited | 61.2% | 55.4% | 30 | 14 | χ² | 0.0159 |
| LiveCodeBench | Q8_0 Extended | Q4_K_M Extended | 79.3% | 69.2% | 43 | 15 | χ² | 0.0002 |

AIME 2025 pass@k uses three samples per question. [AIME 2025 summary](aime25/summary.md)

## More analyses

| What | File | Made by |
|---|---|---|
| Pairwise accuracy and token comparisons | [Cross-dataset comparisons](cross_dataset.md) | `scripts/cross_dataset.py` |
| Bootstrap 95% confidence intervals | [Bootstrap results](bootstrap.md) | `scripts/bootstrap_ci.py` |
| Accuracy per extra 1,000 tokens and per second | [Efficiency](efficiency.md) | `scripts/extra_metrics.py` |
| GPU memory and estimated KV cache use | [Memory](memory.md) | `scripts/extra_metrics.py` |
| AIME answer-diversity entropy (bits) | [AIME entropy](aime25/entropy.md) | `scripts/extra_metrics.py` |
| Failure types and tokens after the first correct answer | [Failure analysis](failures/failure_types.md) | `scripts/failure_types.py` |
| Accuracy by level or difficulty | [MATH-500](math500/summary.md) · [LiveCodeBench](lcb/summary.md) | `scripts/summarize_study.py` |
