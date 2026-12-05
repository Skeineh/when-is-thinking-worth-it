# Bootstrap 95% confidence intervals (pass@1)

Built by `scripts/bootstrap_ci.py`. Percentile bootstrap: 10,000 resamples of each dataset's questions with replacement, seed 1617633429. A CI is the range that holds the middle 95% of the resampled values: how much the number could move with a different set of questions of the same kind.

## Per configuration

| Dataset | Precision | Mode | Accuracy (95% CI) | Avg total tokens (95% CI) | Avg s / question (95% CI) |
|---|---|---|---|---|---|
| AMC 2023 | Q8_0 | Off | 70.0% (55.0-82.5) | 1,101 (841-1,384) | 21.7 (16.5-27.4) |
| AMC 2023 | Q8_0 | NoThinking | 57.5% (42.5-72.5) | 1,144 (915-1,400) | 22.6 (17.9-27.7) |
| AMC 2023 | Q8_0 | Limited | 70.0% (55.0-85.0) | 2,615 (2,124-3,129) | 53.0 (42.8-63.8) |
| AMC 2023 | Q8_0 | Extended | 92.5% (82.5-100.0) | 7,703 (6,441-8,974) | 170.4 (140.3-200.8) |
| AMC 2023 | Q4_K_M | Off | 62.5% (47.5-77.5) | 1,033 (805-1,286) | 13.5 (10.5-16.9) |
| AMC 2023 | Q4_K_M | NoThinking | 60.0% (45.0-75.0) | 1,461 (1,078-1,879) | 19.5 (14.3-25.3) |
| AMC 2023 | Q4_K_M | Limited | 60.0% (45.0-75.0) | 2,568 (2,108-3,072) | 35.0 (28.3-42.3) |
| AMC 2023 | Q4_K_M | Extended | 85.0% (72.5-95.0) | 7,125 (5,957-8,335) | 109.3 (89.4-130.0) |
| AIME 2025 | Q8_0 | Off | 20.0% (6.7-36.7) | 1,629 (1,350-1,954) | 32.4 (26.7-39.1) |
| AIME 2025 | Q8_0 | NoThinking | 26.7% (13.3-43.3) | 1,994 (1,622-2,396) | 40.1 (32.3-48.4) |
| AIME 2025 | Q8_0 | Limited | 13.3% (3.3-26.7) | 3,837 (3,290-4,391) | 79.0 (67.3-90.9) |
| AIME 2025 | Q8_0 | Extended | 40.0% (23.3-56.7) | 11,570 (10,424-12,575) | 265.2 (236.7-290.5) |
| AIME 2025 | Q4_K_M | Off | 13.3% (3.3-26.7) | 1,658 (1,338-2,023) | 22.2 (17.7-27.3) |
| AIME 2025 | Q4_K_M | NoThinking | 13.3% (3.3-26.7) | 2,208 (1,823-2,610) | 29.8 (24.4-35.5) |
| AIME 2025 | Q4_K_M | Limited | 23.3% (10.0-40.0) | 3,974 (3,358-4,586) | 55.9 (46.6-65.1) |
| AIME 2025 | Q4_K_M | Extended | 43.3% (26.7-60.0) | 11,364 (10,125-12,460) | 185.1 (162.6-205.4) |
| MATH-500 | Q8_0 | Off | 82.0% (78.6-85.2) | 562 (506-621) | 11.0 (9.9-12.2) |
| MATH-500 | Q8_0 | NoThinking | 83.6% (80.2-86.6) | 676 (618-739) | 13.3 (12.1-14.6) |
| MATH-500 | Q8_0 | Limited | 71.6% (67.6-75.4) | 1,415 (1,312-1,520) | 28.2 (26.1-30.4) |
| MATH-500 | Q8_0 | Extended | 95.4% (93.4-97.2) | 4,763 (4,464-5,078) | 101.9 (95.0-109.2) |
| MATH-500 | Q4_K_M | Off | 77.8% (74.0-81.4) | 535 (482-590) | 7.0 (6.3-7.7) |
| MATH-500 | Q4_K_M | NoThinking | 80.8% (77.2-84.2) | 697 (630-769) | 9.2 (8.3-10.2) |
| MATH-500 | Q4_K_M | Limited | 70.2% (66.0-74.0) | 1,452 (1,341-1,571) | 19.5 (17.9-21.1) |
| MATH-500 | Q4_K_M | Extended | 94.0% (91.8-96.0) | 4,690 (4,389-5,010) | 69.2 (64.2-74.5) |
| GPQA-Diamond | Q8_0 | Off | 38.9% (32.3-45.5) | 70 (42-108) | 1.4 (0.9-2.2) |
| GPQA-Diamond | Q8_0 | NoThinking | 38.9% (32.3-45.5) | 138 (79-210) | 2.8 (1.6-4.3) |
| GPQA-Diamond | Q8_0 | Limited | 38.4% (31.8-45.5) | 454 (370-550) | 9.0 (7.3-11.0) |
| GPQA-Diamond | Q8_0 | Extended | 57.6% (50.5-64.6) | 6,777 (6,302-7,254) | 147.9 (136.8-159.1) |
| GPQA-Diamond | Q4_K_M | Off | 33.8% (27.3-40.4) | 28 (24-32) | 0.4 (0.4-0.5) |
| GPQA-Diamond | Q4_K_M | NoThinking | 34.8% (28.3-41.4) | 73 (51-99) | 1.0 (0.7-1.4) |
| GPQA-Diamond | Q4_K_M | Limited | 33.8% (27.3-40.4) | 243 (196-301) | 3.2 (2.6-4.0) |
| GPQA-Diamond | Q4_K_M | Extended | 52.0% (44.9-58.6) | 6,843 (6,384-7,295) | 104.3 (96.5-112.0) |
| LiveCodeBench | Q8_0 | Off | 45.3% (39.5-51.1) | 315 (275-361) | 6.4 (5.6-7.4) |
| LiveCodeBench | Q8_0 | NoThinking | 46.4% (40.6-52.2) | 735 (603-871) | 15.2 (12.4-18.0) |
| LiveCodeBench | Q8_0 | Limited | 61.2% (55.4-67.0) | 2,219 (2,012-2,423) | 45.8 (41.4-50.2) |
| LiveCodeBench | Q8_0 | Extended | 79.3% (74.6-84.1) | 7,267 (6,773-7,769) | 163.2 (151.4-175.3) |
| LiveCodeBench | Q4_K_M | Off | 42.0% (36.2-47.8) | 618 (510-731) | 8.6 (7.0-10.2) |
| LiveCodeBench | Q4_K_M | NoThinking | 49.3% (43.5-55.1) | 1,421 (1,222-1,619) | 20.0 (17.2-22.8) |
| LiveCodeBench | Q4_K_M | Limited | 55.4% (49.6-61.6) | 2,846 (2,644-3,048) | 40.1 (37.1-43.2) |
| LiveCodeBench | Q4_K_M | Extended | 69.2% (63.8-74.6) | 7,951 (7,433-8,460) | 127.2 (118.1-136.2) |

## Differences in accuracy (A − B, percentage points), same questions

If the CI does not contain 0, the difference holds up under resampling.

| Dataset | A | B | A − B | 95% CI | Excludes 0? |
|---|---|---|---|---|---|
| AMC 2023 | Q8_0 Off | Q8_0 NoThinking | +12.5 | -2.5 to +27.5 | no |
| AMC 2023 | Q8_0 Off | Q8_0 Limited | +0.0 | -15.0 to +12.5 | no |
| AMC 2023 | Q8_0 Off | Q8_0 Extended | -22.5 | -35.0 to -10.0 | yes |
| AMC 2023 | Q8_0 NoThinking | Q8_0 Limited | -12.5 | -27.5 to +0.0 | no |
| AMC 2023 | Q8_0 NoThinking | Q8_0 Extended | -35.0 | -50.0 to -20.0 | yes |
| AMC 2023 | Q8_0 Limited | Q8_0 Extended | -22.5 | -37.5 to -10.0 | yes |
| AMC 2023 | Q4_K_M Off | Q4_K_M NoThinking | +2.5 | -12.5 to +17.5 | no |
| AMC 2023 | Q4_K_M Off | Q4_K_M Limited | +2.5 | -12.5 to +17.5 | no |
| AMC 2023 | Q4_K_M Off | Q4_K_M Extended | -22.5 | -35.0 to -10.0 | yes |
| AMC 2023 | Q4_K_M NoThinking | Q4_K_M Limited | +0.0 | -15.0 to +15.0 | no |
| AMC 2023 | Q4_K_M NoThinking | Q4_K_M Extended | -25.0 | -40.0 to -10.0 | yes |
| AMC 2023 | Q4_K_M Limited | Q4_K_M Extended | -25.0 | -40.0 to -10.0 | yes |
| AMC 2023 | Q8_0 Off | Q4_K_M Off | +7.5 | -7.5 to +22.5 | no |
| AMC 2023 | Q8_0 NoThinking | Q4_K_M NoThinking | -2.5 | -15.0 to +10.0 | no |
| AMC 2023 | Q8_0 Limited | Q4_K_M Limited | +10.0 | -5.0 to +25.0 | no |
| AMC 2023 | Q8_0 Extended | Q4_K_M Extended | +7.5 | +0.0 to +17.5 | no |
| AIME 2025 | Q8_0 Off | Q8_0 NoThinking | -6.7 | -23.3 to +10.0 | no |
| AIME 2025 | Q8_0 Off | Q8_0 Limited | +6.7 | -10.0 to +23.3 | no |
| AIME 2025 | Q8_0 Off | Q8_0 Extended | -20.0 | -36.7 to -3.3 | yes |
| AIME 2025 | Q8_0 NoThinking | Q8_0 Limited | +13.3 | -3.3 to +33.3 | no |
| AIME 2025 | Q8_0 NoThinking | Q8_0 Extended | -13.3 | -30.0 to +3.3 | no |
| AIME 2025 | Q8_0 Limited | Q8_0 Extended | -26.7 | -43.3 to -10.0 | yes |
| AIME 2025 | Q4_K_M Off | Q4_K_M NoThinking | +0.0 | -10.0 to +10.0 | no |
| AIME 2025 | Q4_K_M Off | Q4_K_M Limited | -10.0 | -23.3 to +0.0 | no |
| AIME 2025 | Q4_K_M Off | Q4_K_M Extended | -30.0 | -46.7 to -13.3 | yes |
| AIME 2025 | Q4_K_M NoThinking | Q4_K_M Limited | -10.0 | -23.3 to +0.0 | no |
| AIME 2025 | Q4_K_M NoThinking | Q4_K_M Extended | -30.0 | -46.7 to -13.3 | yes |
| AIME 2025 | Q4_K_M Limited | Q4_K_M Extended | -20.0 | -33.3 to -6.7 | yes |
| AIME 2025 | Q8_0 Off | Q4_K_M Off | +6.7 | -6.7 to +20.0 | no |
| AIME 2025 | Q8_0 NoThinking | Q4_K_M NoThinking | +13.3 | +3.3 to +26.7 | yes |
| AIME 2025 | Q8_0 Limited | Q4_K_M Limited | -10.0 | -30.0 to +10.0 | no |
| AIME 2025 | Q8_0 Extended | Q4_K_M Extended | -3.3 | -16.7 to +6.7 | no |
| MATH-500 | Q8_0 Off | Q8_0 NoThinking | -1.6 | -4.8 to +1.6 | no |
| MATH-500 | Q8_0 Off | Q8_0 Limited | +10.4 | +6.4 to +14.6 | yes |
| MATH-500 | Q8_0 Off | Q8_0 Extended | -13.4 | -16.8 to -10.2 | yes |
| MATH-500 | Q8_0 NoThinking | Q8_0 Limited | +12.0 | +8.2 to +15.8 | yes |
| MATH-500 | Q8_0 NoThinking | Q8_0 Extended | -11.8 | -15.0 to -8.8 | yes |
| MATH-500 | Q8_0 Limited | Q8_0 Extended | -23.8 | -27.6 to -20.2 | yes |
| MATH-500 | Q4_K_M Off | Q4_K_M NoThinking | -3.0 | -6.4 to +0.4 | no |
| MATH-500 | Q4_K_M Off | Q4_K_M Limited | +7.6 | +3.6 to +11.6 | yes |
| MATH-500 | Q4_K_M Off | Q4_K_M Extended | -16.2 | -19.8 to -12.8 | yes |
| MATH-500 | Q4_K_M NoThinking | Q4_K_M Limited | +10.6 | +6.6 to +14.8 | yes |
| MATH-500 | Q4_K_M NoThinking | Q4_K_M Extended | -13.2 | -16.6 to -10.0 | yes |
| MATH-500 | Q4_K_M Limited | Q4_K_M Extended | -23.8 | -28.0 to -20.0 | yes |
| MATH-500 | Q8_0 Off | Q4_K_M Off | +4.2 | +0.8 to +7.6 | yes |
| MATH-500 | Q8_0 NoThinking | Q4_K_M NoThinking | +2.8 | -0.4 to +6.0 | no |
| MATH-500 | Q8_0 Limited | Q4_K_M Limited | +1.4 | -2.4 to +5.2 | no |
| MATH-500 | Q8_0 Extended | Q4_K_M Extended | +1.4 | -0.4 to +3.4 | no |
| GPQA-Diamond | Q8_0 Off | Q8_0 NoThinking | +0.0 | -3.0 to +2.5 | no |
| GPQA-Diamond | Q8_0 Off | Q8_0 Limited | +0.5 | -2.5 to +3.5 | no |
| GPQA-Diamond | Q8_0 Off | Q8_0 Extended | -18.7 | -26.3 to -10.6 | yes |
| GPQA-Diamond | Q8_0 NoThinking | Q8_0 Limited | +0.5 | -2.5 to +3.5 | no |
| GPQA-Diamond | Q8_0 NoThinking | Q8_0 Extended | -18.7 | -26.8 to -10.6 | yes |
| GPQA-Diamond | Q8_0 Limited | Q8_0 Extended | -19.2 | -26.8 to -11.1 | yes |
| GPQA-Diamond | Q4_K_M Off | Q4_K_M NoThinking | -1.0 | -3.5 to +1.5 | no |
| GPQA-Diamond | Q4_K_M Off | Q4_K_M Limited | +0.0 | -3.0 to +3.0 | no |
| GPQA-Diamond | Q4_K_M Off | Q4_K_M Extended | -18.2 | -25.3 to -11.1 | yes |
| GPQA-Diamond | Q4_K_M NoThinking | Q4_K_M Limited | +1.0 | -2.0 to +4.0 | no |
| GPQA-Diamond | Q4_K_M NoThinking | Q4_K_M Extended | -17.2 | -24.2 to -10.1 | yes |
| GPQA-Diamond | Q4_K_M Limited | Q4_K_M Extended | -18.2 | -25.3 to -11.1 | yes |
| GPQA-Diamond | Q8_0 Off | Q4_K_M Off | +5.1 | -0.5 to +11.1 | no |
| GPQA-Diamond | Q8_0 NoThinking | Q4_K_M NoThinking | +4.0 | -2.0 to +10.1 | no |
| GPQA-Diamond | Q8_0 Limited | Q4_K_M Limited | +4.5 | -1.0 to +10.1 | no |
| GPQA-Diamond | Q8_0 Extended | Q4_K_M Extended | +5.6 | -0.5 to +11.6 | no |
| LiveCodeBench | Q8_0 Off | Q8_0 NoThinking | -1.1 | -5.4 to +3.3 | no |
| LiveCodeBench | Q8_0 Off | Q8_0 Limited | -15.9 | -21.0 to -10.9 | yes |
| LiveCodeBench | Q8_0 Off | Q8_0 Extended | -34.1 | -40.9 to -27.2 | yes |
| LiveCodeBench | Q8_0 NoThinking | Q8_0 Limited | -14.9 | -19.9 to -9.8 | yes |
| LiveCodeBench | Q8_0 NoThinking | Q8_0 Extended | -33.0 | -39.5 to -26.1 | yes |
| LiveCodeBench | Q8_0 Limited | Q8_0 Extended | -18.1 | -24.3 to -12.0 | yes |
| LiveCodeBench | Q4_K_M Off | Q4_K_M NoThinking | -7.2 | -12.0 to -2.5 | yes |
| LiveCodeBench | Q4_K_M Off | Q4_K_M Limited | -13.4 | -18.5 to -8.3 | yes |
| LiveCodeBench | Q4_K_M Off | Q4_K_M Extended | -27.2 | -33.3 to -21.0 | yes |
| LiveCodeBench | Q4_K_M NoThinking | Q4_K_M Limited | -6.2 | -10.9 to -1.4 | yes |
| LiveCodeBench | Q4_K_M NoThinking | Q4_K_M Extended | -19.9 | -25.7 to -13.8 | yes |
| LiveCodeBench | Q4_K_M Limited | Q4_K_M Extended | -13.8 | -18.8 to -8.7 | yes |
| LiveCodeBench | Q8_0 Off | Q4_K_M Off | +3.3 | -1.1 to +8.0 | no |
| LiveCodeBench | Q8_0 NoThinking | Q4_K_M NoThinking | -2.9 | -7.2 to +1.5 | no |
| LiveCodeBench | Q8_0 Limited | Q4_K_M Limited | +5.8 | +1.1 to +10.5 | yes |
| LiveCodeBench | Q8_0 Extended | Q4_K_M Extended | +10.1 | +5.1 to +15.6 | yes |
