# Why answers fail, and tokens spent after the right answer

Built by `scripts/failure_types.py` from the pass@1 runs (definitions in the script's header). Each wrong answer has ONE main label, checked in the order cut off → loop → flip → plain error. Per-answer labels and flags: `failure_per_answer.csv` (question ids only).

## Main label of each wrong answer

| Dataset | Precision | Mode | Wrong | Cut off | Loop | Flip | Plain error |
|---|---|---|---|---|---|---|---|
| AMC 2023 | Q8_0 | Off | 12 | 0 | 0 | 1 | 11 |
| AMC 2023 | Q8_0 | NoThinking | 17 | 0 | 0 | 0 | 17 |
| AMC 2023 | Q8_0 | Limited | 12 | 9 | 0 | 0 | 3 |
| AMC 2023 | Q8_0 | Extended | 3 | 3 | 0 | 0 | 0 |
| AMC 2023 | Q4_K_M | Off | 15 | 0 | 0 | 0 | 15 |
| AMC 2023 | Q4_K_M | NoThinking | 16 | 4 | 1 | 1 | 10 |
| AMC 2023 | Q4_K_M | Limited | 16 | 12 | 0 | 1 | 3 |
| AMC 2023 | Q4_K_M | Extended | 6 | 6 | 0 | 0 | 0 |
| AIME 2025 | Q8_0 | Off | 24 | 1 | 0 | 0 | 23 |
| AIME 2025 | Q8_0 | NoThinking | 22 | 4 | 0 | 0 | 18 |
| AIME 2025 | Q8_0 | Limited | 26 | 11 | 0 | 0 | 15 |
| AIME 2025 | Q8_0 | Extended | 18 | 18 | 0 | 0 | 0 |
| AIME 2025 | Q4_K_M | Off | 26 | 2 | 1 | 0 | 23 |
| AIME 2025 | Q4_K_M | NoThinking | 26 | 4 | 2 | 0 | 20 |
| AIME 2025 | Q4_K_M | Limited | 23 | 15 | 0 | 0 | 8 |
| AIME 2025 | Q4_K_M | Extended | 17 | 17 | 0 | 0 | 0 |
| MATH-500 | Q8_0 | Off | 90 | 4 | 3 | 1 | 82 |
| MATH-500 | Q8_0 | NoThinking | 82 | 6 | 1 | 1 | 74 |
| MATH-500 | Q8_0 | Limited | 142 | 49 | 1 | 3 | 89 |
| MATH-500 | Q8_0 | Extended | 23 | 20 | 1 | 0 | 2 |
| MATH-500 | Q4_K_M | Off | 111 | 3 | 3 | 0 | 105 |
| MATH-500 | Q4_K_M | NoThinking | 96 | 7 | 2 | 0 | 87 |
| MATH-500 | Q4_K_M | Limited | 149 | 83 | 0 | 0 | 66 |
| MATH-500 | Q4_K_M | Extended | 30 | 22 | 1 | 1 | 6 |
| GPQA-Diamond | Q8_0 | Off | 121 | 0 | 0 | 0 | 121 |
| GPQA-Diamond | Q8_0 | NoThinking | 121 | 2 | 0 | 1 | 118 |
| GPQA-Diamond | Q8_0 | Limited | 122 | 7 | 0 | 1 | 114 |
| GPQA-Diamond | Q8_0 | Extended | 84 | 7 | 1 | 7 | 69 |
| GPQA-Diamond | Q4_K_M | Off | 131 | 0 | 0 | 0 | 131 |
| GPQA-Diamond | Q4_K_M | NoThinking | 129 | 0 | 0 | 0 | 129 |
| GPQA-Diamond | Q4_K_M | Limited | 131 | 20 | 0 | 2 | 109 |
| GPQA-Diamond | Q4_K_M | Extended | 95 | 7 | 3 | 8 | 77 |
| LiveCodeBench | Q8_0 | Off | 151 | 1 | 0 | n/a | 150 |
| LiveCodeBench | Q8_0 | NoThinking | 148 | 21 | 0 | n/a | 127 |
| LiveCodeBench | Q8_0 | Limited | 107 | 72 | 0 | n/a | 35 |
| LiveCodeBench | Q8_0 | Extended | 57 | 29 | 6 | n/a | 22 |
| LiveCodeBench | Q4_K_M | Off | 160 | 12 | 1 | n/a | 147 |
| LiveCodeBench | Q4_K_M | NoThinking | 140 | 64 | 0 | n/a | 76 |
| LiveCodeBench | Q4_K_M | Limited | 123 | 79 | 0 | n/a | 44 |
| LiveCodeBench | Q4_K_M | Extended | 85 | 51 | 3 | n/a | 31 |

## Overlaps and checks

Flags counted on their own, not only as the main label. 'Loop in correct answers' is a false-alarm check for the loop rule: a correct answer should rarely look like a loop.

| Dataset | Precision | Mode | Wrong & cut off | ... of which also loop | ... of which also flip | Loop in correct answers |
|---|---|---|---|---|---|---|
| AMC 2023 | Q8_0 | Off | 0 | 0 | 0 | 0 of 28 |
| AMC 2023 | Q8_0 | NoThinking | 0 | 0 | 0 | 0 of 23 |
| AMC 2023 | Q8_0 | Limited | 9 | 0 | 1 | 0 of 28 |
| AMC 2023 | Q8_0 | Extended | 3 | 0 | 0 | 0 of 37 |
| AMC 2023 | Q4_K_M | Off | 0 | 0 | 0 | 0 of 25 |
| AMC 2023 | Q4_K_M | NoThinking | 4 | 0 | 0 | 0 of 24 |
| AMC 2023 | Q4_K_M | Limited | 12 | 1 | 0 | 0 of 24 |
| AMC 2023 | Q4_K_M | Extended | 6 | 1 | 1 | 0 of 34 |
| AIME 2025 | Q8_0 | Off | 1 | 0 | 0 | 0 of 6 |
| AIME 2025 | Q8_0 | NoThinking | 4 | 0 | 0 | 0 of 8 |
| AIME 2025 | Q8_0 | Limited | 11 | 0 | 1 | 0 of 4 |
| AIME 2025 | Q8_0 | Extended | 18 | 1 | 0 | 0 of 12 |
| AIME 2025 | Q4_K_M | Off | 2 | 0 | 0 | 0 of 4 |
| AIME 2025 | Q4_K_M | NoThinking | 4 | 0 | 0 | 0 of 4 |
| AIME 2025 | Q4_K_M | Limited | 15 | 0 | 1 | 0 of 7 |
| AIME 2025 | Q4_K_M | Extended | 17 | 1 | 0 | 0 of 13 |
| MATH-500 | Q8_0 | Off | 4 | 1 | 0 | 0 of 410 |
| MATH-500 | Q8_0 | NoThinking | 6 | 0 | 0 | 1 of 418 |
| MATH-500 | Q8_0 | Limited | 49 | 1 | 6 | 1 of 358 |
| MATH-500 | Q8_0 | Extended | 20 | 0 | 0 | 2 of 477 |
| MATH-500 | Q4_K_M | Off | 3 | 1 | 0 | 0 of 389 |
| MATH-500 | Q4_K_M | NoThinking | 7 | 2 | 0 | 0 of 404 |
| MATH-500 | Q4_K_M | Limited | 83 | 3 | 10 | 1 of 351 |
| MATH-500 | Q4_K_M | Extended | 22 | 0 | 2 | 1 of 470 |
| GPQA-Diamond | Q8_0 | Off | 0 | 0 | 0 | 0 of 77 |
| GPQA-Diamond | Q8_0 | NoThinking | 2 | 1 | 0 | 0 of 77 |
| GPQA-Diamond | Q8_0 | Limited | 7 | 1 | 0 | 0 of 76 |
| GPQA-Diamond | Q8_0 | Extended | 7 | 1 | 0 | 0 of 114 |
| GPQA-Diamond | Q4_K_M | Off | 0 | 0 | 0 | 0 of 67 |
| GPQA-Diamond | Q4_K_M | NoThinking | 0 | 0 | 0 | 0 of 69 |
| GPQA-Diamond | Q4_K_M | Limited | 20 | 0 | 0 | 0 of 67 |
| GPQA-Diamond | Q4_K_M | Extended | 7 | 2 | 1 | 2 of 103 |
| LiveCodeBench | Q8_0 | Off | 1 | 1 | n/a | 0 of 125 |
| LiveCodeBench | Q8_0 | NoThinking | 21 | 2 | n/a | 0 of 128 |
| LiveCodeBench | Q8_0 | Limited | 72 | 2 | n/a | 0 of 169 |
| LiveCodeBench | Q8_0 | Extended | 29 | 2 | n/a | 30 of 219 |
| LiveCodeBench | Q4_K_M | Off | 12 | 9 | n/a | 0 of 116 |
| LiveCodeBench | Q4_K_M | NoThinking | 64 | 2 | n/a | 0 of 136 |
| LiveCodeBench | Q4_K_M | Limited | 79 | 1 | n/a | 2 of 153 |
| LiveCodeBench | Q4_K_M | Extended | 51 | 8 | n/a | 25 of 191 |

## Tokens spent after the first correct answer (correct answers, math datasets)

For each correct answer: where the right answer first appears in the text (a \boxed{} or 'answer is ...' that the grader accepts), and how many tokens came after it. Share = wasted tokens ÷ total tokens of that answer, averaged. 'Still thinking' = the part of the wasted tokens before the end of thinking (`</think>`): the model had the answer but kept thinking. The rest is the written-out final answer, which every mode has to produce.

| Dataset | Precision | Mode | Correct | Found | Mean tokens after first correct answer | Median | Mean share of the answer | Mean still thinking | Median still thinking |
|---|---|---|---|---|---|---|---|---|---|
| AMC 2023 | Q8_0 | Off | 28 | 28 | 5 | 2 | 1% | 0 | 0 |
| AMC 2023 | Q8_0 | NoThinking | 23 | 23 | 7 | 2 | 1% | 0 | 0 |
| AMC 2023 | Q8_0 | Limited | 28 | 28 | 536 | 140 | 19% | 1 | 0 |
| AMC 2023 | Q8_0 | Extended | 37 | 37 | 2,060 | 1,643 | 33% | 1,315 | 938 |
| AMC 2023 | Q4_K_M | Off | 25 | 25 | 4 | 2 | 1% | 0 | 0 |
| AMC 2023 | Q4_K_M | NoThinking | 24 | 24 | 6 | 2 | 1% | 0 | 0 |
| AMC 2023 | Q4_K_M | Limited | 24 | 24 | 438 | 124 | 17% | 44 | 0 |
| AMC 2023 | Q4_K_M | Extended | 34 | 34 | 1,525 | 1,034 | 30% | 846 | 523 |
| AIME 2025 | Q8_0 | Off | 6 | 6 | 10 | 10 | 1% | 0 | 0 |
| AIME 2025 | Q8_0 | NoThinking | 8 | 8 | 9 | 6 | 1% | 0 | 0 |
| AIME 2025 | Q8_0 | Limited | 4 | 4 | 642 | 518 | 17% | 26 | 0 |
| AIME 2025 | Q8_0 | Extended | 12 | 12 | 2,431 | 2,385 | 30% | 1,460 | 1,418 |
| AIME 2025 | Q4_K_M | Off | 4 | 4 | 6 | 2 | 1% | 0 | 0 |
| AIME 2025 | Q4_K_M | NoThinking | 4 | 4 | 7 | 4 | 1% | 0 | 0 |
| AIME 2025 | Q4_K_M | Limited | 7 | 7 | 639 | 699 | 15% | 58 | 0 |
| AIME 2025 | Q4_K_M | Extended | 13 | 13 | 2,547 | 2,391 | 31% | 1,695 | 1,390 |
| MATH-500 | Q8_0 | Off | 410 | 409 | 6 | 2 | 2% | 0 | 0 |
| MATH-500 | Q8_0 | NoThinking | 418 | 418 | 5 | 2 | 1% | 0 | 0 |
| MATH-500 | Q8_0 | Limited | 358 | 355 | 274 | 2 | 14% | 1 | 0 |
| MATH-500 | Q8_0 | Extended | 477 | 475 | 1,414 | 970 | 34% | 823 | 334 |
| MATH-500 | Q4_K_M | Off | 389 | 389 | 3 | 2 | 1% | 0 | 0 |
| MATH-500 | Q4_K_M | NoThinking | 404 | 404 | 4 | 2 | 1% | 0 | 0 |
| MATH-500 | Q4_K_M | Limited | 351 | 350 | 318 | 2 | 13% | 2 | 0 |
| MATH-500 | Q4_K_M | Extended | 470 | 470 | 1,437 | 1,016 | 35% | 870 | 422 |
