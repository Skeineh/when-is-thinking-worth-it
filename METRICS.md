# Metrics: what is reported, and where each one is logged

The metric list is the one on slide 18 of the deck (agreed 2026-11-08, see
the project notes), plus extras. Principle: **every response is stored raw, and every
metric is computed afterwards** from `runs\main-...\results.jsonl` (one line
per question) and the other files in each run folder. Nothing needs to be
re-run to compute a metric later.

Field names below are keys of each line in `results.jsonl` unless noted.

## Accuracy
| Metric | Logged as | Computed |
|---|---|---|
| Correct or not, per question | `status` (`correct` / `wrong` / `unparseable` / `grader_error`), `extracted`, `gold` | as logged |
| pass@1 = A(b), one answer per question | `status` per `qid` | share of `correct` per run |
| pass@2, pass@3 (AIME 2025) | the pass@1 run + the `-s2` and `-s3` runs, matched by `qid` | "first k": correct if any of the first k samples is correct; "unbiased": Chen et al. 2021 estimator over all samples (as in Ma). Both in `results/aime25/summary.md` |

Grader detail kept for checking: GPQA `parser` (official or the Final Answer
fallback); LiveCodeBench `lcb_results` (every test's result code),
`lcb_meta` (error message), `lcb_n_tests`, `code` (the extracted program).

## Cost
| Metric | Logged as |
|---|---|
| Thinking, answer, total tokens | `thinking_tokens`, `answer_tokens`, `total_tokens` (llama-server's exact counts); also `prompt_tokens` |
| Wall-clock time (both steps of Limited combined) | `wall_s`; split into `thinking_wall_s`, `answer_wall_s` |
| Tokens per second | `tok_per_s` = total tokens ÷ llama-server generation time (`gen_s`); `prompt_eval_s` separately |
| Peak GPU memory | `peak_vram_mib` (= `gpu.vram_peak_mib`, nvidia-smi, whole GPU, 1 s polling); every sample in `gpu.csv` |

## Efficiency (computed from the above)
| Metric | Computed |
|---|---|
| Accuracy gained per extra 1,000 tokens | (accuracy A − accuracy B) ÷ ((mean total tokens A − B) / 1000), per dataset × precision |
| Accuracy gained per extra second | the same with mean `wall_s` |

## Rigor
| Metric | Logged as / computed |
|---|---|
| Results by MATH level | `meta.level` (and `meta.subject`) on every MATH-500 line |
| McNemar's test | paired by `qid` (the same questions in all 8 configurations): n₁₀, n₀₁ from `status` |
| Bootstrap confidence intervals | resampling questions from `status` / tokens / time per run |

## Why answers fail
| Failure type | What makes it detectable |
|---|---|
| Cut off | `cap_hit` (thinking reached the budget or the 12,288 cap), `answer_cap_hit` (answer reached 4,096), `thinking_stop_type`, `answer_stop_type`, `ended_inside_thinking`, `appended` (what budget forcing added) |
| Answer flip (right, then changed) | `thinking_text` and `answer_text` in full: find candidate answers in order and compare with `gold` |
| Loops | full text: repeated n-grams / repeated lines; loops usually also show as `cap_hit` |
| Wasted tokens after a correct answer | `thinking_pieces` / `answer_pieces`: for every streamed piece (≈ 1 token) the time and the character where it ends, so "first time the correct answer appears in the text" → token position → tokens spent after it |
| Plain errors | `wrong` with none of the above |
| (+ 50-60 labelled by hand) | the full text of every question is there to read |

## Extras logged (for the paper, if useful)
| What | Logged as |
|---|---|
| Time to first token (dropped from the reported metrics by the user, but logged raw) | `first_piece_s` |
| Energy per question (estimate: mean GPU power × duration) | `gpu.gpu_energy_j_est`; power every second in `gpu.csv` |
| KV-cache size per question (for computed KV memory: tokens × 144 KiB) | `kv_tokens_used` |
| GPU temperature, power, clocks, utilisation, throttling, P-state | `gpu.*` per question; every second in `gpu.csv` |
| RAM free, power source, battery, CPU use | `system_start`, `system_end`, `cpu_pct` |
| Exact prompt, thinking, answer, and what was appended | `prompt`, `thinking_text`, `answer_text`, `appended` |
| llama-server's own final report per call (timings, settings actually applied, stop reason) | `thinking_final`, `answer_final` |
| Every setting, per configuration | `configs\<dataset>.json`; per run `run_config.json` (with each session's environment: model SHA-256, power plan, GPU state, package versions) |
| llama-server log and reported settings, per session | `server-<time>.log`, `props-<time>.json` |

## Where each computed result is (as of 2026-12-02)

Every number below is computed from the logged runs; nothing was rerun. Decisions behind each one are
in the project notes.

| Metric | Result file | Script | How (short) |
|---|---|---|---|
| Accuracy, tokens, time, tok/s, energy, cut / cap counts | `results/<ds>/summary.md`, `results/OVERVIEW.md` | `summarize_study.py`, `build_overview.py` | per run |
| pass@2, pass@3 (AIME) | `results/aime25/summary.md` | `summarize_study.py` | both "first k" and unbiased (Chen et al. 2021) |
| McNemar | `results/<ds>/mcnemar.csv`, summaries | `summarize_study.py` | χ² (1 df) for MATH-500 / GPQA / LCB; exact for AMC / AIME; no correction |
| Every comparison on every dataset | `results/cross_dataset.md` | `cross_dataset.py` | McNemar verdict + accuracy difference + token ratio |
| Bootstrap 95% CIs | `results/bootstrap.md` | `bootstrap_ci.py` | percentile, 10,000 resamples of questions, seed 1617633429; also paired differences |
| Accuracy per extra 1k tokens / per second | `results/efficiency.md` | `extra_metrics.py` | formula above, all 6 mode pairs |
| Peak GPU memory (measured) and KV cache (computed) | `results/memory.md` | `extra_metrics.py` | measured = nvidia-smi; computed = `kv_tokens_used` × 144 KiB |
| Answer-diversity entropy (AIME) | `results/aime25/entropy.md` | `extra_metrics.py` | Ma Sec. 3, bits, 3 samples |
| MATH-500 by level; LCB by difficulty | `results/math500/summary.md`, `results/lcb/summary.md` | `summarize_study.py` | per group |
| Failure types; tokens after the first correct answer | `results/failures/failure_types.md` | `failure_types.py` | rules in the script header |
| Accuracy-vs-token figures | `results/figures/` | `make_figures.py` | A (accuracy vs cost), B (solved within T tokens), D (by difficulty) |
