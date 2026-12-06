# When Is Thinking Worth It?

Does a small reasoning model gain enough accuracy to justify the extra tokens it spends thinking? This COE549 final project compares four reasoning settings in **Qwen3-4B** across five benchmarks, using both 8-bit and 4-bit quantization on a single **RTX 4060 laptop GPU with 8 GB of VRAM**.

**Ali Skeineh · Lebanese American University · Advanced Large Language Models**

[Read the final paper](docs/Final%20Paper%20ADV%20LLM.pdf) · [Explore the results](results/OVERVIEW.md) · [Reproduce the study](STUDY_HOWTO.md)

## What the study found

- **Extended thinking reached the highest accuracy in all ten benchmark and precision combinations.** It improved on NoThinking by 11.8 to 35.0 percentage points. Nine of the ten paired comparisons reached `p < 0.05` without a multiple-comparison correction.
- **Limited thinking used 1.8 to 3.3 times as many tokens as NoThinking.** Qwen could continue reasoning after the budget-forcing prompt. Limited significantly improved accuracy on LiveCodeBench and reduced accuracy on MATH-500 at both precisions.
- **The token cap affected the hardest math problems.** Extended hit its 12,288-token thinking limit on roughly two-thirds of AIME 2025 questions. The results describe this model and setup under that cap.

The table shows the 8-bit results. Each cell reports accuracy and average generated tokens per question from one answer per question.

| Benchmark | Questions | NoThinking | Extended |
|---|---:|---:|---:|
| AMC 2023 | 40 | 57.5% · 1,144 tokens | 92.5% · 7,703 tokens |
| AIME 2025 | 30 | 26.7% · 1,994 tokens | 40.0% · 11,570 tokens |
| MATH-500 | 500 | 83.6% · 676 tokens | 95.4% · 4,763 tokens |
| GPQA-Diamond | 198 | 38.9% · 138 tokens | 57.6% · 6,777 tokens |
| LiveCodeBench v2 | 276 | 46.4% · 735 tokens | 79.3% · 7,267 tokens |

The [results overview](results/OVERVIEW.md) includes all four settings at both precisions, plus timing, estimated GPU energy, cap hits, and paired tests.

## What we compared

The study adapts the NoThinking and budget-forcing methods of [Ma et al.](https://arxiv.org/abs/2504.09858) to Qwen3-4B, using `Q8_0` and `Q4_K_M` weights with llama.cpp.

| Setting | How the runner controls reasoning |
|---|---|
| **Off** | Uses Qwen3's built-in non-thinking mode. |
| **NoThinking** | Uses the thinking template with a prefilled and closed thinking block. |
| **Limited** | Sets the thinking budget to 90% of the average total tokens in the matching NoThinking run and uses a forced answer cue if it reaches that budget. |
| **Extended** | Lets the model finish thinking or stops the thinking phase at 12,288 tokens. |

## Try the dashboard in your browser

In a GitHub Codespace for this repository, run these commands in the terminal. The demo runs on Python's standard library and uses synthetic output and placeholder questions.

```bash
python3 dashboard/demo.py --gpqa --questions 3 --rate 200
python3 dashboard/server.py
```

Open port **8765** from the Codespaces **Ports** panel and select the DEMO run. The `--gpqa` flag picks the built-in placeholder demo. For a local preview, use `python` in place of `python3` if needed and open <http://127.0.0.1:8765>. [GitHub port-forwarding guide](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace)

## Run the benchmark

The benchmark runner was tested on **Windows, Python 3.14.4, and an NVIDIA GPU**. The [study guide](STUDY_HOWTO.md) walks through environment setup, downloads, an AMC three-question smoke test, and the full experiment order. [Environment and checksums](ENVIRONMENT.md)

You can regenerate the Markdown results overview from the published CSVs with `python scripts/build_overview.py`. Running the model and rebuilding analyses that read raw generations requires generating your own `runs/` output. The repository includes the [dataset manifest](data/manifest.json), with pinned revisions and hashes. Download the dataset files and model weights using the study guide. GPQA-Diamond requires access through its dataset provider.

## Repository map

| Path | What to look for |
|---|---|
| [`docs/`](docs/) | Final paper, literature survey, and analysis of the reference study |
| [`results/`](results/) | Per-question CSVs, benchmark summaries, and statistical analyses |
| [`configs/`](configs/) | Run order, prompts, sampling settings, and benchmark configurations |
| [`scripts/`](scripts/) | Dataset downloads, experiment runner, graders, and analysis scripts |
| [`dashboard/`](dashboard/) | Live view and local replay of runs |
| [`presentation/`](presentation/) | Project presentation |

See [dataset notes](DATASETS.md) for benchmark sources and [metrics](METRICS.md) for the definitions used in the results.
