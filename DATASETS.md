# Datasets

Downloaded 2026-11-07 by `scripts/download_datasets.py`, each pinned to an exact
Hugging Face commit. Each file's SHA-256 is in `data/manifest.json`. Contents
were checked with `scripts/check_datasets.py`.

Ma et al. do not publish code or name their dataset sources, so these copies
were chosen by us; the paper should say so.

| Dataset | Source @ commit | Rows | Fields | Notes |
|---|---|---|---|---|
| MATH-500 | `HuggingFaceH4/MATH-500` @ 6e4ed1a2 | 500 | problem, solution, answer, subject, level, unique_id | The OpenAI "Let's Verify Step by Step" subset. Levels: 1=43, 2=90, 3=105, 4=128, 5=134 |
| AMC 2023 | `math-ai/amc23` @ 80815d37 | 40 | id, question, answer, url | Answers are stored as floats (e.g. 27.0), so grading must compare numbers, not text |
| AIME 2025 | `MathArena/aime_2025` @ c94da77e | 30 | problem_idx, problem, answer, problem_type | Answers are integers |
| LiveCodeBench release_v2 | `livecodebench/code_generation_lite` @ 0fe84c39, test.jsonl + test2.jsonl | 511 | question_title, question_content, platform, question_id, contest_id, contest_date, starter_code, difficulty, public_test_cases, private_test_cases, metadata | Matches the README's "511 problems" for v2. Difficulty: easy 182, medium 206, hard 123. Platforms: AtCoder 267, LeetCode 235, Codeforces 9. Subset size and grading method decided later |
| GPQA-Diamond | `Idavidrein/gpqa` @ 83022cef, gpqa_diamond.csv | 198 | 78 columns, including Question, Correct Answer, Incorrect Answer 1-3, and separate "Pre-Revision" and "Extra Revised" versions | Downloaded after the user accepted the terms and logged in. Domains: Chemistry 93, Physics 86, Biology 19. **Decided (2026-11-07):** use the main `Question`, `Correct Answer` and `Incorrect Answer 1-3` columns for all 198 questions, as GPQA's official code does (`baselines/utils.py`). "Extra Revised" exists for only 9 of 198, so it is not used. The choices are shuffled into A-D exactly as the official `load_examples` does it: `random.seed(0)`, then for each row in file order shuffle `[Incorrect 1, Incorrect 2, Incorrect 3, Correct]`. Seed 0 is the official default in `run_baseline.py`. The same order is used in all 8 configurations. **The terms forbid revealing examples online:** never put questions in slides, the paper, or published pages |
| Qwen3-4B tokenizer | `Qwen/Qwen3-4B` @ 1cfa9a72 | — | tokenizer.json, tokenizer_config.json, vocab.json, merges.txt | In `models/tokenizer/`, for counting tokens as in Qwen's thinking-budget example |

## AIME 2025 cross-check

The three independent copies (MathArena, opencompass/AIME2025, math-ai/aime25)
all have 30 problems in the same order, and their answers agree on all 30.
The only text difference is row 19, where opencompass writes `336^\circ` and
the other two write `336`: the same answer, formatted differently. The copies
used only for this check are in `data/aime25_check_*` and are not test sets.
