# Environment record

Everything here was set up or measured on 2026-11-07. Each line says where it
comes from.

## Hardware (from the research plan; GPU confirmed by llama.cpp)

- GPU: NVIDIA GeForce RTX 4060 Laptop GPU, 8187 MiB. llama.cpp reported
  7106 MiB free before loading anything (the rest is used by Windows/desktop).
- Driver 617.42, CUDA UMD 13.4 (from nvidia-smi).
- 16 GB RAM, Intel Core i7-13650HX (from the plan).

## Software

| Item | Version / source | Location |
|---|---|---|
| llama.cpp | build b12110 (= GitHub release v0.9.0), commit cd959bae9, Windows CUDA 13.4 x64 | `tools/llama.cpp-b12110/` |
| CUDA runtime DLLs | `cudart-llama-bin-win-cuda-13.4-x64.zip` from the same release | same folder |
| Python | 3.14.4 (the only Python on the laptop) | system |

## Model files (official Qwen repo `Qwen/Qwen3-4B-GGUF`, commit bc640142c66e1fdd12af0bd68f40445458f3869b)

| File | SHA-256 (matched the official value) |
|---|---|
| `models/Qwen3-4B-Q8_0.gguf` | 8c2f07f26af9747e41988551106f149b03eb9b5cb6df636027b6bf6278473300 |
| `models/Qwen3-4B-Q4_K_M.gguf` | 7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5 |

The zips were also verified: llama `dc910a96…`, cudart `738f8c25…`. The
original zips are kept in `downloads/`.

## What llama.cpp reports when loading each file (logs in `logs/`)

| | Q8_0 | Q4_K_M |
|---|---|---|
| Tensor types | 253 x q8_0, 145 x f32 | 216 x q4_K, 37 x q6_K, 145 x f32 |
| Bits per weight | 8.50 | 4.95 |
| File size | 3.98 GiB | 2.32 GiB |
| Layers on GPU | 37/37 | 37/37 |
| Weights on GPU (CUDA0 model buffer) | 4076 MiB | 2376 MiB |
| Weights in CPU memory (CPU_Mapped) | 394 MiB | 304 MiB |
| KV cache at 4096-token context | 576 MiB | 576 MiB |
| GPU compute buffer | 81 MiB | 81 MiB |
| Total GPU memory in use (nvidia-smi, includes the desktop) | 5826 MiB | 4115 MiB |

So Q4_K_M is not "all 4-bit": 37 tensors are stored as 6-bit (q6_K), and the
145 f32 tensors stay at full precision. That's why it averages 4.95 bits per
weight rather than 4.

Model metadata: trained context 40,960 tokens, 36 layers.

## Things found during setup that affect the study

- **llama-server opens 4 parallel slots by default** (`n_slots = 4`). The plan
  says batch size 1, so the server must be started with `-np 1`. With `-np 1`
  the log confirms `n_slots = 1`.
- **KV cache size per token, worked out from the log above:** 576 MiB / 4096
  tokens = 0.14 MiB per token at the default KV precision. This is arithmetic
  from one measurement, not a measurement at other lengths. By that rate, a
  16k context would need about 2.3 GB of KV cache. The plan's "about 16k" cap
  should be confirmed by the pilot, which measures peak VRAM.
- The test used `-c 4096 -ngl 99`. These were only for the load test, not
  study settings.

## Python environment

- `.venv/` on Python 3.14.4. openai 3.46.0, transformers 5.22.2 (tokenizer
  only, no PyTorch), huggingface_hub 2.4.0, pandas 3.1.1, pyarrow 26.0.1.
  Exact versions of everything are in `requirements.lock.txt`.
- Datasets: see `DATASETS.md`.

## Not done yet

- No text has been generated yet. The sampling settings and the open items in
  the project notes come first.
