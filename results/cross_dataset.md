# Every comparison on every dataset

Built by `scripts/cross_dataset.py` from each dataset's `mcnemar.csv` and `summary.csv`. Each cell: **verdict**, then X − Y in accuracy points, then (in brackets) how many times more tokens X used than Y. Verdict from McNemar at p < 0.05 (χ² for MATH-500 / GPQA / LiveCodeBench, exact for AMC / AIME; no correction): **better** / **worse** = X is significantly more / less accurate than Y; same = no significant difference.

| Comparison (X vs Y) | AMC 2023 | AIME 2025 | MATH-500 | GPQA | LiveCodeBench | Better / same / worse |
|---|---|---|---|---|---|---|
| Extended vs NoThinking (8-bit) | **better** +35.0 (6.7×) | same +13.3 (5.8×) | **better** +11.8 (7.0×) | **better** +18.7 (49.1×) | **better** +33.0 (9.9×) | 4 / 1 / 0 |
| Extended vs Off (8-bit) | **better** +22.5 (7.0×) | same +20.0 (7.1×) | **better** +13.4 (8.5×) | **better** +18.7 (96.6×) | **better** +34.1 (23.1×) | 4 / 1 / 0 |
| Extended vs Limited (8-bit) | **better** +22.5 (2.9×) | **better** +26.7 (3.0×) | **better** +23.8 (3.4×) | **better** +19.2 (14.9×) | **better** +18.1 (3.3×) | 5 / 0 / 0 |
| Limited vs NoThinking (8-bit) | same +12.5 (2.3×) | same -13.3 (1.9×) | **worse** -12.0 (2.1×) | same -0.5 (3.3×) | **better** +14.9 (3.0×) | 1 / 3 / 1 |
| Limited vs Off (8-bit) | same +0.0 (2.4×) | same -6.7 (2.4×) | **worse** -10.4 (2.5×) | same -0.5 (6.5×) | **better** +15.9 (7.0×) | 1 / 3 / 1 |
| NoThinking vs Off (8-bit) | same -12.5 (1.0×) | same +6.7 (1.2×) | same +1.6 (1.2×) | same +0.0 (2.0×) | same +1.1 (2.3×) | 0 / 5 / 0 |
| Extended vs NoThinking (4-bit) | **better** +25.0 (4.9×) | **better** +30.0 (5.1×) | **better** +13.2 (6.7×) | **better** +17.2 (93.5×) | **better** +19.9 (5.6×) | 5 / 0 / 0 |
| Extended vs Off (4-bit) | **better** +22.5 (6.9×) | **better** +30.0 (6.9×) | **better** +16.2 (8.8×) | **better** +18.2 (245.4×) | **better** +27.2 (12.9×) | 5 / 0 / 0 |
| Extended vs Limited (4-bit) | **better** +25.0 (2.8×) | **better** +20.0 (2.9×) | **better** +23.8 (3.2×) | **better** +18.2 (28.2×) | **better** +13.8 (2.8×) | 5 / 0 / 0 |
| Limited vs NoThinking (4-bit) | same +0.0 (1.8×) | same +10.0 (1.8×) | **worse** -10.6 (2.1×) | same -1.0 (3.3×) | **better** +6.2 (2.0×) | 1 / 3 / 1 |
| Limited vs Off (4-bit) | same -2.5 (2.5×) | same +10.0 (2.4×) | **worse** -7.6 (2.7×) | same +0.0 (8.7×) | **better** +13.4 (4.6×) | 1 / 3 / 1 |
| NoThinking vs Off (4-bit) | same -2.5 (1.4×) | same +0.0 (1.3×) | same +3.0 (1.3×) | same +1.0 (2.6×) | **better** +7.2 (2.3×) | 1 / 4 / 0 |
| Off: 4-bit vs 8-bit | same -7.5 (0.9×) | same -6.7 (1.0×) | **worse** -4.2 (1.0×) | same -5.1 (0.4×) | same -3.3 (2.0×) | 0 / 4 / 1 |
| NoThinking: 4-bit vs 8-bit | same +2.5 (1.3×) | same -13.3 (1.1×) | same -2.8 (1.0×) | same -4.0 (0.5×) | same +2.9 (1.9×) | 0 / 5 / 0 |
| Limited: 4-bit vs 8-bit | same -10.0 (1.0×) | same +10.0 (1.0×) | same -1.4 (1.0×) | same -4.5 (0.5×) | **worse** -5.8 (1.3×) | 0 / 4 / 1 |
| Extended: 4-bit vs 8-bit | same -7.5 (0.9×) | same +3.3 (1.0×) | same -1.4 (1.0×) | same -5.6 (1.0×) | **worse** -10.1 (1.1×) | 0 / 4 / 1 |
