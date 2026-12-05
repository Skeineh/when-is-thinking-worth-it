# GPU memory: measured vs. computed KV cache

Built by `scripts/extra_metrics.py`. Two different numbers, both reported:

- **Measured** (nvidia-smi, whole GPU, polled every second; per question the highest reading, then the median and the highest over the run). llama-server reserves its full 17,408-token KV cache when it starts, so this is the memory the configuration NEEDS, and it hardly changes between modes. It is whole-GPU memory, so other programs can add to it (e.g. the 7,084 MiB brief spike in 8-bit GPQA Extended).
- **Computed KV** (calculated, not measured): the part of that cache one question actually fills = `kv_tokens_used` (prompt + generated + appended tokens) × 144 KiB per token (576 MiB / 4,096 tokens, ENVIRONMENT.md load test). This is what differs between modes.

21 very short MATH-500 answers (under 1 s; 19 in 8-bit Off, 2 in 8-bit NoThinking) ended before the first 1-second memory reading, so they have no measured value and are left out of the measured columns (`n_with_reading` in memory.csv).

| Dataset | Precision | Mode | Measured, median (MiB) | Measured, max (MiB) | Computed KV, mean (MiB) | Computed KV, median | Computed KV, max |
|---|---|---|---|---|---|---|---|
| AMC 2023 | Q8_0 | Off | 6,729 | 6,729 | 171 | 111 | 480 |
| AMC 2023 | Q8_0 | NoThinking | 6,729 | 6,733 | 179 | 142 | 544 |
| AMC 2023 | Q8_0 | Limited | 6,729 | 6,729 | 384 | 259 | 756 |
| AMC 2023 | Q8_0 | Extended | 6,729 | 6,729 | 1,099 | 1,013 | 2,214 |
| AMC 2023 | Q4_K_M | Off | 5,027 | 5,027 | 162 | 134 | 533 |
| AMC 2023 | Q4_K_M | NoThinking | 5,029 | 5,029 | 223 | 157 | 612 |
| AMC 2023 | Q4_K_M | Limited | 5,031 | 5,031 | 378 | 294 | 796 |
| AMC 2023 | Q4_K_M | Extended | 5,031 | 5,031 | 1,018 | 963 | 1,878 |
| AIME 2025 | Q8_0 | Off | 6,731 | 6,731 | 260 | 228 | 600 |
| AIME 2025 | Q8_0 | NoThinking | 6,731 | 6,731 | 313 | 284 | 690 |
| AIME 2025 | Q8_0 | Limited | 6,733 | 6,733 | 571 | 546 | 869 |
| AIME 2025 | Q8_0 | Extended | 6,733 | 6,733 | 1,658 | 1,818 | 2,318 |
| AIME 2025 | Q4_K_M | Off | 5,031 | 5,039 | 264 | 217 | 617 |
| AIME 2025 | Q4_K_M | NoThinking | 5,031 | 5,031 | 343 | 316 | 690 |
| AIME 2025 | Q4_K_M | Limited | 5,031 | 5,031 | 590 | 512 | 968 |
| AIME 2025 | Q4_K_M | Extended | 5,031 | 5,031 | 1,629 | 1,751 | 2,346 |
| MATH-500 | Q8_0 | Off | 6,733 | 6,733 | 94 | 61 | 615 |
| MATH-500 | Q8_0 | NoThinking | 6,731 | 6,738 | 111 | 79 | 609 |
| MATH-500 | Q8_0 | Limited | 6,733 | 6,733 | 214 | 136 | 731 |
| MATH-500 | Q8_0 | Extended | 6,733 | 6,739 | 684 | 502 | 2,324 |
| MATH-500 | Q4_K_M | Off | 5,031 | 5,031 | 90 | 59 | 620 |
| MATH-500 | Q4_K_M | NoThinking | 5,031 | 5,031 | 114 | 73 | 621 |
| MATH-500 | Q4_K_M | Limited | 5,031 | 5,035 | 219 | 110 | 734 |
| MATH-500 | Q4_K_M | Extended | 5,031 | 5,036 | 674 | 493 | 2,318 |
| GPQA-Diamond | Q8_0 | Off | 6,739 | 6,739 | 47 | 35 | 430 |
| GPQA-Diamond | Q8_0 | NoThinking | 6,741 | 6,741 | 57 | 38 | 602 |
| GPQA-Diamond | Q8_0 | Limited | 6,741 | 6,741 | 101 | 70 | 616 |
| GPQA-Diamond | Q8_0 | Extended | 6,733 | 7,084 | 990 | 986 | 1,867 |
| GPQA-Diamond | Q4_K_M | Off | 5,039 | 5,039 | 41 | 35 | 397 |
| GPQA-Diamond | Q4_K_M | NoThinking | 5,039 | 5,039 | 48 | 37 | 398 |
| GPQA-Diamond | Q4_K_M | Limited | 5,039 | 5,039 | 72 | 53 | 575 |
| GPQA-Diamond | Q4_K_M | Extended | 5,031 | 5,031 | 999 | 961 | 2,135 |
| LiveCodeBench | Q8_0 | Off | 6,741 | 6,741 | 126 | 116 | 686 |
| LiveCodeBench | Q8_0 | NoThinking | 6,741 | 6,741 | 187 | 125 | 780 |
| LiveCodeBench | Q8_0 | Limited | 6,733 | 6,733 | 394 | 245 | 872 |
| LiveCodeBench | Q8_0 | Extended | 6,733 | 6,740 | 1,104 | 1,049 | 2,448 |
| LiveCodeBench | Q4_K_M | Off | 5,039 | 5,041 | 169 | 125 | 729 |
| LiveCodeBench | Q4_K_M | NoThinking | 5,039 | 5,041 | 283 | 150 | 840 |
| LiveCodeBench | Q4_K_M | Limited | 5,031 | 5,033 | 482 | 358 | 1,019 |
| LiveCodeBench | Q4_K_M | Extended | 5,031 | 5,039 | 1,200 | 1,248 | 2,448 |
