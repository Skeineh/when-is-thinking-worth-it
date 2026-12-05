# AIME 2025: answer-diversity entropy (3 samples per question)

Built by `scripts/extra_metrics.py`. Definition from Ma et al. (2025, Sec. 3): per question, H = −Σ pᵢ log pᵢ over the unique final answers of its samples; then mean (± SD) over the 30 questions. Higher = more diverse answers. Unique answer = the extracted answer string. Ma does not state the log base, so both are shown. With 3 samples, H per question can only be 0 (all 3 the same), 0.918 bits (two the same) or 1.585 bits (all different), so these values are not comparable to Ma's, which use many more samples. Reported in bits (log base 2; decided 2026-12-02); `entropy.csv` also has nats.

| Precision | Mode | Mean H, bits (± SD) | All 3 same | Two same | All different |
|---|---|---|---|---|---|
| Q8_0 | Off | 1.240 (± 0.562) | 4 | 6 | 20 |
| Q8_0 | NoThinking | 1.157 (± 0.638) | 6 | 5 | 19 |
| Q8_0 | Limited | 1.232 (± 0.605) | 5 | 4 | 21 |
| Q8_0 | Extended | 0.901 (± 0.700) | 10 | 7 | 13 |
| Q4_K_M | Off | 1.249 (± 0.515) | 3 | 8 | 19 |
| Q4_K_M | NoThinking | 1.302 (± 0.461) | 2 | 8 | 20 |
| Q4_K_M | Limited | 1.129 (± 0.548) | 4 | 11 | 15 |
| Q4_K_M | Extended | 0.818 (± 0.723) | 12 | 6 | 12 |
