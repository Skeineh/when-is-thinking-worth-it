# Reproduce the benchmark

Each run covers one benchmark, one quantization, and one reasoning setting.
The dashboard can show progress while the runner writes results.

## 1. Set up a fresh clone

The runner uses Windows executables and was tested with Python 3.14.4 and an
NVIDIA RTX 4060 laptop GPU. Run the commands below from PowerShell.

```powershell
git clone https://github.com/Skeineh/when-is-thinking-worth-it.git
cd when-is-thinking-worth-it
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
```

1. Download `llama-b12110-bin-win-cuda-13.4-x64.zip` and
   `cudart-llama-bin-win-cuda-13.4-x64.zip`. Extract both archives into
   `tools/llama.cpp-b12110/` so `llama-server.exe` and the CUDA runtime DLLs
   are in that directory. [llama.cpp b12110 release](https://github.com/ggml-org/llama.cpp/releases/tag/b12110)
2. Download `Qwen3-4B-Q8_0.gguf` into `models/`. The full study also uses
   `Qwen3-4B-Q4_K_M.gguf` in the same directory. [Pinned model files](https://huggingface.co/Qwen/Qwen3-4B-GGUF/tree/bc640142c66e1fdd12af0bd68f40445458f3869b) · [Environment and checksums](ENVIRONMENT.md)
3. For the three-question smoke test, download only AMC 2023. The published
   [manifest](data/manifest.json) records its revision and checksum.

```powershell
.\.venv\Scripts\hf.exe download math-ai/amc23 test-00000-of-00001.parquet --repo-type dataset --revision 80815d37005feb82cd7f8fbc6901d5d3eff43057 --local-dir data/amc23
```

For all benchmarks and the tokenizer, run
`.\.venv\Scripts\python.exe scripts/download_datasets.py`. This also downloads
LiveCodeBench (about 2 GB). For GPQA-Diamond, request access on
[Hugging Face](https://huggingface.co/datasets/Idavidrein/gpqa) and run
`.\.venv\Scripts\hf.exe auth login` before the downloader.

## 2. Run a three-question smoke test

Check the dataset, prompts, and grader first. The second command loads
Qwen3-4B and generates answers. Test output goes under `runs/test-*/`.

```powershell
.\.venv\Scripts\python.exe scripts/run_study.py --dataset amc23 --precision Q8_0 --mode NoThinking --test 3 --dry-run
.\.venv\Scripts\python.exe scripts/run_study.py --dataset amc23 --precision Q8_0 --mode NoThinking --test 3
```

To watch the run, start the dashboard in a second PowerShell window at the
repository root and open <http://127.0.0.1:8765>.

```powershell
.\.venv\Scripts\python.exe dashboard/server.py
```

## 3. Run the full study

On a laptop, keep the system plugged in and use a consistent power mode.
For each benchmark and precision, run **NoThinking first**, followed by Off,
Extended, and Limited. Limited derives its budget from the matching
NoThinking run.

```powershell
.\.venv\Scripts\python.exe scripts/run_study.py --dataset amc23 --precision Q8_0 --mode NoThinking
.\.venv\Scripts\python.exe scripts/run_study.py --dataset amc23 --precision Q8_0 --mode Off
.\.venv\Scripts\python.exe scripts/run_study.py --dataset amc23 --precision Q8_0 --mode Extended
.\.venv\Scripts\python.exe scripts/run_study.py --dataset amc23 --precision Q8_0 --mode Limited
```

Repeat for `Q4_K_M` and each benchmark. Exact settings and model checksums are
recorded in [`configs/`](configs/).

| Runner argument | Benchmark | Questions |
|---|---|---:|
| `amc23` | AMC 2023 | 40 |
| `aime25` | AIME 2025 | 30 |
| `math500` | MATH-500 | 500 |
| `gpqa` | GPQA-Diamond | 198 |
| `lcb` | LiveCodeBench v2 subset | 276 |

For the AIME pass@k analysis, repeat the AIME runs at each precision with
`--sample 2` and `--sample 3`. Only the seed changes. Limited reuses the
budget from the first sample.

```powershell
.\.venv\Scripts\python.exe scripts/run_study.py --dataset aime25 --precision Q8_0 --mode NoThinking --sample 2
```

Press Ctrl+C to interrupt a run. Repeat the same command to resume from the
next unanswered question. The runner checks saved settings before it resumes.

## 4. Read and summarize the output

Runs are written to `runs/main-<dataset>-<precision>-<mode>/`, with a
`-s2` or `-s3` suffix for the extra AIME samples.

| File | Contents |
|---|---|
| `results.jsonl` | Per-question grades, generated text, tokens, timings, and cap hits |
| `run_config.json` | Run settings, model checksum, and session details |
| `gpu.csv` | GPU memory, temperature, power, clocks, and utilization |
| `events.jsonl` and `live/` | Dashboard events and streamed output |
| `console.log`, `server-*.log`, and `props-*.json` | Runner output and llama-server diagnostics |

Summarize a benchmark after its full runs finish. The overview builder reads
the summary and paired-test CSVs, which are already available in this
repository.

```powershell
.\.venv\Scripts\python.exe scripts/summarize_study.py amc23
.\.venv\Scripts\python.exe scripts/build_overview.py
```

Read the [published overview](results/OVERVIEW.md) or see [METRICS.md](METRICS.md)
for definitions. Keep raw outputs local. They can contain benchmark questions
and model responses, including content from gated datasets.
