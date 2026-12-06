"""Full-study runner: one dataset x one precision x one mode per run.

For each question:
  1. builds the prompt (Ma et al.'s prompts; GPQA's official zero-shot prompt;
     Qwen's chat template)
  2. streams Qwen's reply from llama-server (the dashboard shows it live)
  3. Limited / Extended: thinking is capped; at the cap, Ma's budget forcing
     closes the thinking block and appends "Final Answer:" (math, GPQA) or
     ``` (code)
  4. grades it with the dataset's official grader
  5. saves everything raw to runs/<run_id>/results.jsonl

A stopped run RESUMES: run the same command again and it continues with the
next unanswered question, using the exact settings saved the first time.

Order inside each dataset and precision (Ma): NoThinking first, because
Limited's budget = 0.9 x NoThinking's average total tokens on that dataset.
    .venv\\Scripts\\python.exe scripts\\run_study.py --dataset amc23 --precision Q8_0 --mode NoThinking
    ... --mode Off,  --mode Extended,  --mode Limited

pass@k (AIME 2025, samples 2 and 3, after all pass@1 runs; the same 30 questions, order
and settings as pass@1, only the seed differs):
    .venv\\Scripts\\python.exe scripts\\run_study.py --dataset aime25 --precision Q8_0 --mode Off --sample 2

Checks without the model:   --dry-run
A short test run (not data): --test N   (first N questions, saved as runs/test-...)

Every setting was decided by the author.
"""

import argparse
import ctypes
import datetime as dt
import hashlib
import importlib.metadata as md
import json
import math
import platform
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gpqa_grader                     # noqa: E402  official GPQA code (+ the decided fallback)
import lcb_grader                      # noqa: E402  official LiveCodeBench logic, Windows timer
from math_grader import MathGrader     # noqa: E402  Math-Verify

ROOT = Path(__file__).resolve().parent.parent
LLAMA = ROOT / "tools" / "llama.cpp-b12110" / "llama-server.exe"
MODELS = {"Q8_0": ROOT / "models" / "Qwen3-4B-Q8_0.gguf",
          "Q4_K_M": ROOT / "models" / "Qwen3-4B-Q4_K_M.gguf"}
MODEL_SHA256 = {   # ENVIRONMENT.md (matched the official values)
    "Q8_0": "8c2f07f26af9747e41988551106f149b03eb9b5cb6df636027b6bf6278473300",
    "Q4_K_M": "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5"}
RUNS = ROOT / "runs"
DATASETS = ("amc23", "aime25", "math500", "gpqa", "lcb")   # GSM8K dropped (user + professor, 2026-11-25)
MODES = ("Off", "NoThinking", "Limited", "Extended")

# ---- settings decided by the author ----
SEEDS = {1: 539780188,                     # pass@1, every configuration
         2: 378828556,                     # pass@k sample 2 (AIME 2025)
         3: 470842607}                     # pass@k sample 3 (AIME 2025)
PASSK_DATASET = "aime25"                   # pass@k samples 2-3 (user, 2026-11-21; replaces MATH-500 L5 pass@2)
PRESENCE_PENALTY = 1.5                     # llama.cpp default window: last 64 tokens
SAMPLING = {                               # Qwen3-4B-GGUF model card
    "thinking":     {"temperature": 0.6, "top_p": 0.95, "top_k": 20, "min_p": 0.0},
    "non_thinking": {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0},
}
MODE_SAMPLING = {"Off": "non_thinking", "NoThinking": "non_thinking",
                 "Limited": "thinking", "Extended": "thinking"}
EXTENDED_CAP = 12_288                      # thinking safety cap, whole study
ANSWER_CAP = 4_096                         # answer safety cap, every mode
BUDGET_MARGIN = 0.9                        # Limited budget = 0.9 x NoThinking average total tokens
CTX = 1_024 + EXTENDED_CAP + ANSWER_CAP    # same server context for every run (as in the pilot)

# Prompts. Math: Ma App. C. GPQA: official zero_shot_prompt + Ma's ending.
# Code: Ma App. C.2 (the same text as SkyThought's stdin_template, which puts a
# single space before the problem). Mode endings follow the problem after one space.
MATH_THINKING = ("Return your final response within \\boxed{{}}. {problem} "
                 "You should carefully think about the problem and reason step by step.")
MATH_NO_THINKING = ("Return your final response within \\boxed{{}}. {problem} "
                    "Please write the answer for this math problem directly without any thinking process.")
END_THINKING = "You should carefully think about the problem and reason step by step."
END_NO_THINKING = "Please solve the above problem without the thinking process."
CODE_INSTRUCTION = ("Generate an executable Python function generated from the given prompt. "
                    "The function should take stdin as input and print the output. "
                    "Simply call the function after the definition.")
GPQA_SEP = " "          # between GPQA's format line and Ma's ending (user, 2026-11-15)
NOTHINKING_PREFILL = "<think>\nOkay, I think I have finished thinking.\n</think>\n\n"   # Ma Sec. 3.1
FORCE = {"math": "\n</think>\n\nFinal Answer:",                                     # Ma App. A.1
         "gpqa": "\n</think>\n\nFinal Answer:",
         "code": "\n</think>\n\n```"}
STOP = ["<|im_end|>", "<|im_start|>"]                                               # Qwen GGUF params
TASK = {"amc23": "math", "aime25": "math", "math500": "math",
        "gpqa": "gpqa", "lcb": "code"}


# ---------------------------------------------------------------- small helpers

def now() -> float:
    return time.time()


def jdump(f, obj) -> None:
    f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    f.flush()


def left_str(seconds: float) -> str:
    """Time-left estimate: hours from 1 h up, minutes below (user, 2026-11-24)."""
    return f"{seconds / 3600:.1f} h" if seconds >= 3600 else f"{seconds / 60:.0f} min"


def read_jsonl(path: Path):
    if not path.exists():
        return []
    # split on "\n" only: str.splitlines() also splits on U+2028 etc., which GPQA text contains
    # unescaped (ensure_ascii=False), and would cut a JSON line in two (found 2026-11-24)
    return [json.loads(x) for x in path.read_text(encoding="utf-8").split("\n") if x.strip()]


def chat(user_text: str, enable_thinking: bool) -> str:
    """Qwen's own chat template, as rendered by its tokenizer (checked 2026-11-10)."""
    base = f"<|im_start|>user\n{user_text}<|im_end|>\n<|im_start|>assistant\n"
    return base if enable_thinking else base + "<think>\n\n</think>\n\n"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- datasets

def load_questions(dataset: str):
    """Returns a list of dicts: qid, text (problem / question), gold, meta, and
    whatever the grader needs. Order is fixed (file order)."""
    if dataset == "math500":
        rows = read_jsonl(ROOT / "data" / "math500" / "test.jsonl")
        return [{"qid": r["unique_id"], "text": r["problem"], "gold": r["answer"],
                 "meta": {"level": r["level"], "subject": r["subject"]}} for r in rows]
    if dataset == "amc23":
        rows = pq.read_table(ROOT / "data" / "amc23" / "test-00000-of-00001.parquet").to_pylist()
        return [{"qid": f"amc23-{r['id']}", "text": r["question"], "gold": str(r["answer"]),
                 "meta": {"id": r["id"], "url": r["url"]}} for r in rows]
    if dataset == "aime25":
        rows = pq.read_table(ROOT / "data" / "aime25" / "data" / "train-00000-of-00001.parquet").to_pylist()
        return [{"qid": f"aime25-{r['problem_idx']}", "text": r["problem"], "gold": str(r["answer"]),
                 "meta": {"problem_idx": r["problem_idx"], "problem_type": r["problem_type"]}} for r in rows]
    if dataset == "gpqa":
        import pandas as pd
        ex = gpqa_grader.load()                                      # official load_examples, seed 0
        df = pd.read_csv(gpqa_grader.GPQA_CSV)
        return [{"qid": f"gpqa-{i}", "text": gpqa_grader.zero_shot_prompt(e), "gold": "ABCD"[e.correct_index],
                 "example": e,
                 "meta": {"row": i, "record_id": df["Record ID"][i], "domain": df["High-level domain"][i],
                          "subdomain": df["Subdomain"][i]}} for i, e in enumerate(ex)]
    if dataset == "lcb":
        idx = lcb_grader.load_stdin_index()
        return [{"qid": p["question_id"], "text": p["question_content"], "gold": "all tests pass", "lcb": p,
                 "meta": {"platform": p["platform"], "difficulty": p["difficulty"],
                          "contest_date": p["contest_date"], "n_public_tests": p["n_public"]}} for p in idx]
    raise ValueError(dataset)


def user_text(dataset: str, mode: str, q: dict) -> str:
    thinking = MODE_SAMPLING[mode] == "thinking"
    task = TASK[dataset]
    if task == "math":
        return (MATH_THINKING if thinking else MATH_NO_THINKING).format(problem=q["text"])
    end = END_THINKING if thinking else END_NO_THINKING
    if task == "gpqa":
        return q["text"] + GPQA_SEP + end
    return CODE_INSTRUCTION + " " + q["text"] + " " + end


def build_prompt(dataset: str, mode: str, q: dict) -> str:
    u = user_text(dataset, mode, q)
    if mode == "Off":
        return chat(u, enable_thinking=False)
    if mode == "NoThinking":
        return chat(u, enable_thinking=True) + NOTHINKING_PREFILL
    return chat(u, enable_thinking=True)


# ---------------------------------------------------------------- per-dataset config files
# configs/<dataset>.json: every setting for that dataset, both precisions x all 4
# modes (+ pass@k samples 2-3 for AIME 2025). Generated from THIS code, so it can't drift from
# what runs; the runner refuses to start if a file no longer matches.

CONFIGS = ROOT / "configs"
RUN_ORDER = {"NoThinking": 1, "Off": 2, "Extended": 3, "Limited": 4}   # Ma: NoThinking first
DATASET_INFO = {
    "amc23": {"name": "AMC 2023", "manifest": ["amc23/test-00000-of-00001.parquet"],
              "selection": "all 40, file order"},
    "aime25": {"name": "AIME 2025", "manifest": ["aime25/data/train-00000-of-00001.parquet"],
               "selection": "all 30, file order"},
    "math500": {"name": "MATH-500", "manifest": ["math500/test.jsonl"],
                "selection": "all 500, file order (Levels 1-5: 43/90/105/128/134)"},
    "gpqa": {"name": "GPQA-Diamond", "manifest": ["gpqa/gpqa_diamond.csv"],
             "selection": "all 198, file order; choices shuffled into A-D by the official load_examples "
                          "with random.seed(0); main Question / Correct / Incorrect 1-3 columns"},
    "lcb": {"name": "LiveCodeBench release_v2", "manifest": ["livecodebench_v2/test.jsonl", "livecodebench_v2/test2.jsonl"],
            "selection": "the 276 stdin problems (no func_name in metadata: AtCoder 267, Codeforces 9), file order"},
}
GRADER_INFO = {
    "math": {"name": "Math-Verify 0.9.0", "file": "scripts/math_grader.py",
             "rule": "parse the gold as $gold$ and the answer text; verify(gold, answer); separate process, 20 s limit"},
    "gpqa": {"name": "GPQA official parser (idavidrein/gpqa @56686c06, MIT)", "file": "scripts/gpqa_grader.py",
             "rule": "official regexes in order, first A-D match; only if none: 'Final Answer: X' fallback "
                     "(user decision); only if still none: 'Final Answer: \\boxed{X}' (user decision, "
                     "2026-11-25); correct = letter index == shuffled correct index; none = wrong"},
    "code": {"name": "LiveCodeBench official logic (@28fef95e, MIT), Windows timer", "file": "scripts/lcb_grader.py + lcb_child.py",
             "rule": "last ``` block; public + private tests; 6 s per test; correct only if ALL pass; "
                     "lines stripped, exact or Decimal-equal"},
}


def mode_spec(ds: str, prec: str, mode: str, sample: int = 1) -> dict:
    """Every setting of one configuration, exactly as the runner uses it."""
    thinking = MODE_SAMPLING[mode] == "thinking"
    task = TASK[ds]
    placeholder = {"text": "{GPQA official zero_shot_prompt(question, shuffled choices)}" if task == "gpqa"
                   else "{problem}"}
    sfx = f"-s{sample}" if sample > 1 else ""
    cap = {"Extended": {"rule": "safety cap (whole study)", "value": EXTENDED_CAP},
           "Limited": {"rule": (f"floor({BUDGET_MARGIN} x average total tokens of runs/main-{ds}-{prec}-NoThinking)"
                                if sample == 1 else
                                f"the exact budget of runs/main-{ds}-{prec}-Limited (pass@1)"),
                       "value": None, "source_run": None}}.get(mode)
    return {
        "run_order": RUN_ORDER[mode],
        "run_folder": f"runs/main-{ds}-{prec}-{mode}{sfx}",
        "command": (f".venv\\Scripts\\python.exe scripts\\run_study.py --dataset {ds} --precision {prec} "
                    f"--mode {mode}" + (f" --sample {sample}" if sample > 1 else "")),
        "how_thinking_is_set": {"Off": "Qwen enable_thinking=False (empty <think></think> block)",
                                "NoThinking": "Ma's NoThinking: thinking template + pre-filled, closed thinking block",
                                "Limited": "thinking on, capped at the budget (Ma's budget forcing)",
                                "Extended": "thinking on, capped only by the safety cap"}[mode],
        "user_prompt": user_text(ds, mode, placeholder),
        "full_prompt": build_prompt(ds, mode, placeholder),
        "nothinking_prefill": NOTHINKING_PREFILL if mode == "NoThinking" else None,
        "sampling_set": MODE_SAMPLING[mode], "sampling": SAMPLING[MODE_SAMPLING[mode]],
        "presence_penalty": PRESENCE_PENALTY, "repeat_last_n": 64, "seed": SEEDS[sample],
        "thinking_cap": cap,
        "answer_cap": ANSWER_CAP,
        "stop_strings": {"thinking_call": (["</think>"] + STOP) if thinking else None, "answer_call": STOP},
        "budget_forcing_appended": FORCE[task] if thinking else None,
        "model_file": f"models/{MODELS[prec].name}",
    }


def dataset_config(ds: str, n_questions: int, qids: list) -> dict:
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    info = DATASET_INFO[ds]
    task = TASK[ds]
    cfg = {
        "_note": "Generated by scripts/run_study.py from its own settings. Do not edit by hand; "
                 "the runner refuses to start if this file and its settings differ.",
        "dataset": ds, "name": info["name"], "task": task,
        "source_files": [{k: manifest[m][k] for k in ("repo", "revision", "file", "sha256")} for m in info["manifest"]],
        "n_questions": n_questions, "selection": info["selection"], "qids": qids,
        "grader": GRADER_INFO[task],
        "common": {
            "llama_cpp": "b12110 (tools/llama.cpp-b12110/llama-server.exe)",
            "server_args": ["-ngl", "99", "-np", "1", "-c", str(CTX), "--host", "127.0.0.1"],
            "server_context": CTX, "batch_size": 1,
            "seeds": {"sample1_pass@1": SEEDS[1], "sample2": SEEDS[2], "sample3": SEEDS[3]},
            "chat_template": "Qwen3 template, hand-built (checked equal to apply_chat_template)",
            "limited_budget_margin": BUDGET_MARGIN,
        },
        "precisions": {p: {"model_file": f"models/{MODELS[p].name}", "model_sha256": MODEL_SHA256[p],
                           "modes": {m: mode_spec(ds, p, m) for m in sorted(MODES, key=RUN_ORDER.get)}}
                       for p in MODELS},
    }
    if ds == PASSK_DATASET:
        cfg["pass@k"] = {"questions": "all 30, same order and settings as pass@1; sample 1 = the pass@1 answer "
                                      "(reused); samples 2 and 3 differ only in the seed",
                         "samples": {str(k): {p: {m: mode_spec(ds, p, m, k) for m in sorted(MODES, key=RUN_ORDER.get)}
                                              for p in MODELS} for k in (2, 3)}}
    fill_budgets(cfg)
    return cfg


def _spec_slots(cfg: dict):
    for p, pv in cfg["precisions"].items():
        for m, spec in pv["modes"].items():
            yield p, m, 1, spec
    for k, ks in cfg.get("pass@k", {}).get("samples", {}).items():
        for p, pv in ks.items():
            for m, spec in pv.items():
                yield p, m, int(k), spec


def fill_budgets(cfg: dict) -> None:
    """Fill in Limited budgets that are known (from finished runs)."""
    for p, m, s, spec in _spec_slots(cfg):
        if m == "Limited":
            value, source, _ = limited_budget(cfg["dataset"], p, s)
            spec["thinking_cap"]["value"], spec["thinking_cap"]["source_run"] = value, source


def write_dataset_config(ds: str, questions=None) -> Path:
    qs = questions if questions is not None else load_questions(ds)
    CONFIGS.mkdir(exist_ok=True)
    path = CONFIGS / f"{ds}.json"
    path.write_text(json.dumps(dataset_config(ds, len(qs), [q["qid"] for q in qs]), indent=2,
                               ensure_ascii=False), encoding="utf-8")
    return path


def config_mismatch(ds: str, prec: str, mode: str, sample: int):
    """None if configs/<ds>.json matches the runner for this configuration, else a reason."""
    path = CONFIGS / f"{ds}.json"
    if not path.exists():
        return f"{path.name} is missing"
    saved = json.loads(path.read_text(encoding="utf-8"))
    try:
        spec = (saved["precisions"][prec]["modes"][mode] if sample == 1
                else saved["pass@k"]["samples"][str(sample)][prec][mode])
    except KeyError:
        return f"{path.name} has no entry for {prec} {mode} sample {sample}"
    now_spec = mode_spec(ds, prec, mode, sample)
    strip = lambda d: {k: v for k, v in d.items() if k != "thinking_cap"}  # noqa: E731
    if strip(spec) != strip(now_spec) or (spec["thinking_cap"] or {}).get("rule") != (now_spec["thinking_cap"] or {}).get("rule"):
        diff = [k for k in now_spec if k != "thinking_cap" and spec.get(k) != now_spec[k]]
        return f"{path.name} differs from the runner's settings in: {diff or ['thinking_cap rule']}"
    return None


# ---------------------------------------------------------------- system monitors

class GpuPoller(threading.Thread):
    """nvidia-smi once a second (the plan): memory, temperature, power, clocks,
    utilisation, throttle reasons, P-state. Everything goes to gpu.csv; stats per
    question come from the samples inside that question's time window."""
    FIELDS = ["memory.used", "temperature.gpu", "power.draw", "clocks.sm", "clocks.mem",
              "utilization.gpu", "clocks_event_reasons.active", "pstate"]

    def __init__(self, csv_path: Path):
        super().__init__(daemon=True)
        new = not csv_path.exists()
        self.csv = csv_path.open("a", encoding="utf-8")
        if new:
            self.csv.write("unix_time," + ",".join(self.FIELDS) + "\n")
        self.samples, self.last, self.lock = [], None, threading.Lock()
        self.stop_flag = threading.Event()

    def read(self):
        try:
            out = subprocess.run(["nvidia-smi", f"--query-gpu={','.join(self.FIELDS)}",
                                  "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=3,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
            parts = [x.strip() for x in out.strip().splitlines()[0].split(",")]
            return parts if len(parts) == len(self.FIELDS) else None
        except Exception:
            return None

    def run(self):
        while not self.stop_flag.is_set():
            parts = self.read()
            if parts:
                t = now()
                self.csv.write(f"{t:.3f}," + ",".join(parts) + "\n")
                self.csv.flush()
                with self.lock:
                    self.samples.append((t, parts))
                    self.samples = self.samples[-20000:]
                    self.last = parts
            self.stop_flag.wait(1.0)

    def window(self, t0: float, t1: float) -> dict:
        nearest = False
        with self.lock:
            rows = [p for t, p in self.samples if t0 <= t <= t1]
            if not rows and self.samples:
                # question shorter than the 1 s polling interval: use the closest reading
                # within 2 s instead, and say so
                t, p = min(self.samples, key=lambda tp: abs(tp[0] - (t0 + t1) / 2))
                if abs(t - (t0 + t1) / 2) <= 2.0:
                    rows, nearest = [p], True
        if not rows:
            return {"n_samples": 0}

        def col(i):
            v = []
            for r in rows:
                try:
                    v.append(float(r[i]))
                except ValueError:
                    pass
            return v
        mem, temp, power, sm, memclk, util = (col(i) for i in range(6))
        # energy estimate: mean GPU board power x question duration (1 s sampling; an estimate)
        energy = (sum(power) / len(power)) * (t1 - t0) if power else None
        stat = lambda v, f: (round(f(v), 1) if v else None)  # noqa: E731
        return {"n_samples": len(rows), "nearest_sample_only": nearest,
                "vram_peak_mib": stat(mem, max), "vram_mean_mib": stat(mem, lambda v: sum(v) / len(v)),
                "temp_max_c": stat(temp, max), "temp_mean_c": stat(temp, lambda v: sum(v) / len(v)),
                "power_max_w": stat(power, max), "power_mean_w": stat(power, lambda v: sum(v) / len(v)),
                "sm_clock_min_mhz": stat(sm, min), "sm_clock_mean_mhz": stat(sm, lambda v: sum(v) / len(v)),
                "mem_clock_mean_mhz": stat(memclk, lambda v: sum(v) / len(v)),
                "util_mean_pct": stat(util, lambda v: sum(v) / len(v)),
                "gpu_energy_j_est": round(energy, 1) if energy is not None else None,
                "throttle_reasons_seen": sorted({r[6] for r in rows}),
                "pstates_seen": sorted({r[7] for r in rows})}

    def stop(self):
        self.stop_flag.set()
        if self.is_alive():
            self.join(timeout=5)
        self.csv.close()


class _MEMSTAT(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


class _POWERSTAT(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]


class _FILETIME(ctypes.Structure):
    _fields_ = [("lo", ctypes.c_ulong), ("hi", ctypes.c_ulong)]


def system_snapshot() -> dict:
    """RAM, power source and CPU times (Windows API; no extra packages)."""
    out = {}
    try:
        m = _MEMSTAT()
        m.dwLength = ctypes.sizeof(_MEMSTAT)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        out["ram_total_mib"] = m.ullTotalPhys // 2**20
        out["ram_avail_mib"] = m.ullAvailPhys // 2**20
        out["ram_load_pct"] = m.dwMemoryLoad
        p = _POWERSTAT()
        ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p))
        out["on_ac_power"] = {0: False, 1: True}.get(p.ACLineStatus)
        out["battery_pct"] = None if p.BatteryLifePercent == 255 else p.BatteryLifePercent
        idle, kern, user = _FILETIME(), _FILETIME(), _FILETIME()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))
        ft = lambda f: (f.hi << 32) | f.lo  # noqa: E731
        out["_cpu_times"] = (ft(idle), ft(kern), ft(user))
    except Exception as e:
        out["error"] = repr(e)
    return out


def cpu_pct(a: dict, b: dict):
    try:
        i0, k0, u0 = a["_cpu_times"]
        i1, k1, u1 = b["_cpu_times"]
        busy = (k1 - k0) + (u1 - u0)          # kernel time includes idle time
        return round(100.0 * (busy - (i1 - i0)) / busy, 1) if busy else None
    except Exception:
        return None


def clean_snapshot(s: dict) -> dict:
    return {k: v for k, v in s.items() if not k.startswith("_")}


def environment_record(prec: str) -> dict:
    def run(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=30,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
        except Exception as e:
            return f"ERROR {e!r}"
    pkgs = {}
    for name in ("math-verify", "latex2sympy2_extended", "sympy", "pandas", "pyarrow", "numpy", "antlr4-python3-runtime"):
        try:
            pkgs[name] = md.version(name)
        except md.PackageNotFoundError:
            pkgs[name] = None
    print("  hashing the model file (a few seconds) ...")
    sha = sha256_file(MODELS[prec])
    return {"python": sys.version, "platform": platform.platform(), "machine": platform.machine(),
            "packages": pkgs, "model_sha256": sha, "model_sha256_matches_environment_md": sha == MODEL_SHA256[prec],
            "power_plan": run(["powercfg", "/getactivescheme"]),
            "gpu": run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total,power.limit,clocks.max.sm",
                        "--format=csv,noheader"]),
            "system": clean_snapshot(system_snapshot())}


# ---------------------------------------------------------------- llama-server

class Server:
    def __init__(self, precision: str, port: int, log_path: Path):
        self.port, self.log_path, self.precision = port, log_path, precision
        self.proc = None
        self.cmd = [str(LLAMA), "-m", str(MODELS[precision]), "-ngl", "99", "-np", "1",
                    "-c", str(CTX), "--port", str(port), "--host", "127.0.0.1"]

    def start(self):
        self.log = self.log_path.open("w", encoding="utf-8")
        self.proc = subprocess.Popen(self.cmd, stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(180):
            time.sleep(1)
            if self.proc.poll() is not None:
                raise RuntimeError(f"llama-server exited early; see {self.log_path}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=2) as r:
                    if json.loads(r.read()).get("status") == "ok":
                        return
            except Exception:
                pass
        raise RuntimeError("llama-server did not become ready in 180 s")

    def props(self) -> dict:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/props", timeout=5) as r:
                return json.loads(r.read())
        except Exception as e:
            return {"error": repr(e)}

    def fit_warning(self) -> bool:
        return "failed to fit" in self.log_path.read_text(encoding="utf-8", errors="replace")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if getattr(self, "log", None):
            self.log.close()

    def generate(self, prompt: str, n_predict: int, sampling: dict, stop: list, seed: int, on_text):
        """Stream one completion. Returns (text, final_chunk, pieces): for each streamed
        piece (about one token), [seconds since the request, end character in text]."""
        body = {"prompt": prompt, "n_predict": n_predict, "stream": True, "stop": stop,
                "seed": seed, "presence_penalty": PRESENCE_PENALTY, **sampling}
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/completion",
                                     data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        pieces, times, final = [], [], None
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=3600) as r:
            for raw in r:
                line = raw.decode("utf-8").strip()
                if not line.startswith("data: "):
                    continue
                chunk = json.loads(line[6:])
                piece = chunk.get("content", "")
                if piece:
                    pieces.append(piece)
                    # [seconds since the request was sent, character position where this piece ends]
                    times.append([round(time.perf_counter() - t0, 4), sum(map(len, pieces))])
                    on_text(piece)
                if chunk.get("stop"):
                    final = chunk
        if final is None:
            raise RuntimeError("stream ended without a final chunk")
        final = {k: v for k, v in final.items() if k not in ("content", "prompt")}
        return "".join(pieces), final, times


# ---------------------------------------------------------------- budget

def completed(run_dir: Path):
    cfg = run_dir / "run_config.json"
    if not cfg.exists():
        return None
    c = json.loads(cfg.read_text(encoding="utf-8"))
    rows = read_jsonl(run_dir / "results.jsonl")
    return rows if len(rows) == c["n_questions"] else None


def limited_budget(dataset: str, prec: str, sample: int):
    """pass@1: 0.9 x the full NoThinking run's average total tokens (same dataset,
    same precision). Samples 2-3 (pass@k): the exact budget of the pass@1 Limited run."""
    if sample > 1:
        cfg = RUNS / f"main-{dataset}-{prec}-Limited" / "run_config.json"
        if not cfg.exists():
            return None, None, "pass@k Limited needs the pass@1 Limited run first"
        return json.loads(cfg.read_text(encoding="utf-8"))["thinking_cap"], cfg.parent.name, None
    nt = RUNS / f"main-{dataset}-{prec}-NoThinking"
    rows = completed(nt)
    if rows is None:
        return None, None, (f"Limited needs the finished NoThinking run first ({nt.name}). "
                            f"Ma's order: NoThinking, then Limited.")
    avg = sum(r["total_tokens"] for r in rows) / len(rows)
    return int(math.floor(BUDGET_MARGIN * avg)), nt.name, None


# ---------------------------------------------------------------- grading

def grade(dataset: str, q: dict, answer_text: str, appended, grader: MathGrader) -> dict:
    task = TASK[dataset]
    if task == "math":
        status, extracted = grader.grade(q["gold"], answer_text)
        return {"status": status, "extracted": extracted, "grader": "math-verify"}
    graded_text = (appended or "") + answer_text     # includes Ma's appended "Final Answer:" / ```
    if task == "gpqa":
        g = gpqa_grader.grade(graded_text, q["example"])
        return {"status": g["status"], "extracted": g["extracted"], "grader": "gpqa-official",
                "parser": g["parser"]}
    p = lcb_grader.load_tests(q["lcb"])
    g = lcb_grader.grade(graded_text, p)
    n_pass = sum(1 for r in g["results"] if r is True)
    return {"status": g["status"], "extracted": f"{n_pass}/{g['n_tests']} tests",
            "grader": "livecodebench-official-windows", "lcb_results": g["results"], "lcb_meta": g["meta"],
            "lcb_n_tests": g["n_tests"], "lcb_reason": g.get("reason"), "lcb_grade_s": g.get("grade_s"),
            "lcb_code": g["code"]}


# ---------------------------------------------------------------- dry run

def dry_run(dataset, prec, mode, sample, questions, think_cap):
    """No model. Checks the question list, prompts and grader plumbing."""
    print(f"\nDRY RUN  {dataset} {prec} {mode} sample {sample}: {len(questions)} questions, "
          f"seed {SEEDS[sample]}, thinking cap {think_cap}, answer cap {ANSWER_CAP}")
    q = questions[0]
    p = build_prompt(dataset, mode, q)
    if dataset == "gpqa":
        print(f"  first prompt: {len(p)} characters (GPQA text is never printed)")
        print(f"  ends with: ...{p[-170:]!r}")
    else:
        print(f"  first prompt:\n{p}\n  ----")
    grader = MathGrader()
    try:
        task = TASK[dataset]
        ok = 0
        sample_qs = questions[:5]
        for q in sample_qs:
            if task == "math":
                good = grade(dataset, q, f"So the answer is \\boxed{{{q['gold']}}}.", None, grader)
                bad = grade(dataset, q, "So the answer is \\boxed{\\text{nope}}.", None, grader)
            elif task == "gpqa":
                good = grade(dataset, q, f"The correct answer is ({q['gold']})", None, grader)
                wrong = "ABCD".replace(q["gold"], "")[0]
                bad = grade(dataset, q, f"The correct answer is ({wrong})", None, grader)
            else:
                good = {"status": "correct"}    # no reference solutions exist for LiveCodeBench
                bad = grade(dataset, q, "python\nprint('surely wrong')\n```", FORCE["code"], grader)
                print(f"    {q['qid']}: wrong program -> {bad['status']}, {bad['extracted']}, "
                      f"{bad['lcb_meta'].get('error_message', '')[:50]}")
            ok += good["status"] == "correct" and bad["status"] != "correct"
        print(f"  grader plumbing on {len(sample_qs)} questions (gold answer -> correct, "
              f"wrong answer -> not correct): {ok}/{len(sample_qs)} ok")
    finally:
        grader.close()


class _Tee:
    """Everything printed during a run also goes to runs/<run>/console.log (appended
    across sessions), so the console output is kept without screenshots."""

    def __init__(self, stream, path: Path):
        self.stream, self.file = stream, path.open("a", encoding="utf-8")

    def write(self, text):
        self.stream.write(text)
        self.file.write(text)
        self.file.flush()

    def flush(self):
        self.stream.flush()
        self.file.flush()

    def close(self):
        self.file.close()


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description="Full-study runner (one dataset x precision x mode).")
    ap.add_argument("--dataset", choices=DATASETS)
    ap.add_argument("--precision", choices=list(MODELS))
    ap.add_argument("--mode", choices=MODES)
    ap.add_argument("--sample", type=int, choices=(1, 2, 3), default=1,
                    help="2 or 3 = pass@k extra samples (AIME 2025 only)")
    ap.add_argument("--test", type=int, metavar="N", help="short test run on the first N questions (not data)")
    ap.add_argument("--dry-run", action="store_true", help="no model: check questions, prompts and graders")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--write-configs", action="store_true",
                    help="(re)write configs/<dataset>.json for all 6 datasets and exit")
    args = ap.parse_args()
    ds, prec, mode, sample = args.dataset, args.precision, args.mode, args.sample

    if args.write_configs:
        for d in DATASETS:
            print(f"  wrote {write_dataset_config(d).relative_to(ROOT)}")
        return 0
    if not (ds and prec and mode):
        ap.error("--dataset, --precision and --mode are required")
    if sample > 1 and ds != PASSK_DATASET:
        print("--sample 2/3 is only for AIME 2025 (pass@k, decided 2026-11-21).")
        return 1
    questions = load_questions(ds)
    if not (CONFIGS / f"{ds}.json").exists():
        print(f"  wrote {write_dataset_config(ds, questions).relative_to(ROOT)} (all settings for {ds})")
    why = config_mismatch(ds, prec, mode, sample)
    if why:
        print(f"Refusing to start: {why}.\nThe saved config and the runner must agree. If the change is "
              f"intended, regenerate with:  .venv\\Scripts\\python.exe scripts\\run_study.py --write-configs")
        return 1
    if args.test:
        questions = questions[:args.test]

    suffix = f"-s{sample}" if sample > 1 else ""
    run_id = (f"test-{ds}-{prec}-{mode}{suffix}-n{args.test}" if args.test
              else f"main-{ds}-{prec}-{mode}{suffix}")
    run_dir = RUNS / run_id
    cfg_path = run_dir / "run_config.json"
    old_cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else None

    # thinking cap: Extended = safety cap; Limited = budget (kept from the first session on resume)
    budget, budget_source = None, None
    if mode == "Limited":
        if old_cfg:
            budget, budget_source = old_cfg["thinking_cap"], old_cfg["limited_budget_source_run"]
        elif args.test:
            budget, budget_source = 500, "TEST RUN: fixed 500, not a real budget"
        else:
            budget, budget_source, err = limited_budget(ds, prec, sample)
            if err:
                print(err)
                return 1
        print(f"Limited thinking budget = {budget} tokens  (from {budget_source})")
    think_cap = {"Limited": budget, "Extended": EXTENDED_CAP}.get(mode)

    if args.dry_run:
        dry_run(ds, prec, mode, sample, questions, think_cap)
        return 0

    sampling = SAMPLING[MODE_SAMPLING[mode]]
    task = TASK[ds]
    settings = {   # anything here differing on resume = refuse (a run must not mix settings)
        "dataset": ds, "precision": prec, "mode": mode, "sample": sample, "seed": SEEDS[sample],
        "model_file": MODELS[prec].name, "n_questions": len(questions), "qids": [q["qid"] for q in questions],
        "sampling": sampling, "sampling_set": MODE_SAMPLING[mode], "presence_penalty": PRESENCE_PENALTY,
        "repeat_last_n": "llama.cpp default (64)", "thinking_cap": think_cap, "answer_cap": ANSWER_CAP,
        "server_ctx": CTX, "limited_budget_margin": BUDGET_MARGIN if mode == "Limited" else None,
        "limited_budget_source_run": budget_source,
        "prompt_template": {"math": MATH_THINKING if MODE_SAMPLING[mode] == "thinking" else MATH_NO_THINKING,
                            "gpqa": "official zero_shot_prompt" + repr(GPQA_SEP) + "+ " +
                                    (END_THINKING if MODE_SAMPLING[mode] == "thinking" else END_NO_THINKING),
                            "code": CODE_INSTRUCTION + " {problem} " +
                                    (END_THINKING if MODE_SAMPLING[mode] == "thinking" else END_NO_THINKING)}[task],
        "nothinking_prefill": NOTHINKING_PREFILL if mode == "NoThinking" else None,
        "force_answer_text": FORCE[task] if think_cap else None, "stop_strings": STOP,
        "grader": {"math": "math-verify (separate process, 20 s limit)", "gpqa": "gpqa official @56686c06 + Final Answer fallback",
                   "code": "livecodebench official @28fef95e, Windows timer, 6 s/test"}[task],
        "llama_cpp_build": "b12110", "test_run": bool(args.test),
    }
    if old_cfg:
        diff = [k for k in settings if old_cfg.get(k) != settings[k]]
        if diff:
            print(f"Refusing to resume {run_id}: settings changed since it started: {diff}")
            return 1
    run_dir.mkdir(parents=True, exist_ok=True)
    tee = _Tee(sys.stdout, run_dir / "console.log")
    sys.stdout = tee
    print(f"===== session {dt.datetime.now().isoformat(timespec='seconds')}: " + " ".join(sys.argv[1:]))
    (run_dir / "live").mkdir(exist_ok=True)
    done = {r["qid"] for r in read_jsonl(run_dir / "results.jsonl")}
    todo = [(i, q) for i, q in enumerate(questions) if q["qid"] not in done]
    if not todo:
        print(f"{run_id} is already complete ({len(questions)} questions).")
        return 0

    session_start = dt.datetime.now().isoformat(timespec="seconds")
    print(f"[{run_id}] {len(done)} done, {len(todo)} to go. Recording the environment ...")
    env = environment_record(prec)
    server = Server(prec, args.port, run_dir / f"server-{dt.datetime.now():%Y%m%d-%H%M%S}.log")
    gpu = GpuPoller(run_dir / "gpu.csv")
    grader = MathGrader()
    has_start = any(e.get("type") == "run_start" for e in read_jsonl(run_dir / "events.jsonl"))
    events = (run_dir / "events.jsonl").open("a", encoding="utf-8")
    results = (run_dir / "results.jsonl").open("a", encoding="utf-8")
    try:
        print(f"  starting llama-server ({prec}, ctx {CTX}) ...")
        server.start()
        gpu.start()
        time.sleep(1.5)
        session = {"started": session_start, "n_done_before": len(done), "server_cmd": server.cmd,
                   "server_log": server.log_path.name, "server_fit_warning": server.fit_warning(),
                   "gpu_after_load": dict(zip(GpuPoller.FIELDS, gpu.last or [])), "environment": env}
        (run_dir / f"props-{dt.datetime.now():%Y%m%d-%H%M%S}.json").write_text(
            json.dumps(server.props(), indent=2, ensure_ascii=False), encoding="utf-8")
        if session["server_fit_warning"]:
            print("Note: llama.cpp says it has less than its preferred 1 GB of spare GPU memory. "
                  "Fine as long as tokens/s stays steady; close other GPU apps if speed drops.")
        if not env["system"].get("on_ac_power", True):
            print("WARNING: the laptop is on battery. Plug it in (plan: same power mode for every run).")
        server.generate(chat("Hello", False), 8, SAMPLING["non_thinking"], STOP, SEEDS[1], lambda _: None)
        session["warmup"] = "one 8-token request before the first question (not recorded)"
        cfg = old_cfg or {**settings, "run_id": run_id, "created": session_start, "sessions": []}
        cfg["sessions"].append(session)
        cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False, default=str), encoding="utf-8")

        if not has_start:
            jdump(events, {"type": "run_start", "run_id": run_id, "dataset": ds, "precision": prec, "mode": mode,
                           "n_questions": len(questions), "ts": now(),
                           "settings": {"budget": think_cap, "answer_cap": ANSWER_CAP, "penalty": PRESENCE_PENALTY,
                                        "seed": SEEDS[sample], "sample": sample, "T": sampling["temperature"],
                                        "top_p": sampling["top_p"]}})
        else:
            jdump(events, {"type": "run_resume", "n_done": len(done), "ts": now()})

        walls, seed = [], SEEDS[sample]
        for k, (i, q) in enumerate(todo):
            jdump(events, {"type": "question_start", "idx": i, "qid": q["qid"],
                           "question_text": q["text"], "meta": q["meta"], "ts": now()})
            live = (run_dir / "live" / f"q{i}.jsonl").open("w", encoding="utf-8")
            prompt = build_prompt(ds, mode, q)
            sys0, t_start = system_snapshot(), now()
            t0 = time.perf_counter()

            think_text, think_final, think_times, appended, cap_hit = "", None, [], "", False
            if think_cap:
                think_text, think_final, think_times = server.generate(
                    prompt, think_cap, sampling, ["</think>"] + STOP, seed,
                    lambda s: jdump(live, {"p": "thinking", "t": s}))
                if think_final.get("stop_type") == "limit":
                    cap_hit, appended = True, FORCE[task]
                    jdump(live, {"cut": True, "at_tokens": think_final["tokens_predicted"], "appended": appended})
                elif think_final.get("stopping_word") == "</think>":
                    appended = "</think>\n\n"
                else:   # the whole reply ended inside thinking (rare): no answer phase
                    appended = None
            t_think_end = time.perf_counter()
            if appended is None:
                ans_text, ans_final, ans_times = "", None, []
            else:
                ans_prompt = prompt + think_text + appended if think_cap else prompt
                ans_text, ans_final, ans_times = server.generate(
                    ans_prompt, ANSWER_CAP, sampling, STOP, seed,
                    lambda s: jdump(live, {"p": "answer", "t": s}))
            wall = time.perf_counter() - t0
            t_end, sys1 = now(), system_snapshot()
            live.close()

            finals = [f for f in (think_final, ans_final) if f]
            think_tokens = think_final["tokens_predicted"] if think_final else 0
            ans_tokens = ans_final["tokens_predicted"] if ans_final else 0
            total = think_tokens + ans_tokens
            gen_ms = sum(f["timings"]["predicted_ms"] for f in finals)
            prompt_ms = sum(f["timings"]["prompt_ms"] for f in finals)
            try:
                g = grade(ds, q, ans_text, appended or None, grader)
            except Exception as e:   # never lose a generation to a grader problem; regrade later from the raw text
                g = {"status": "grader_error", "extracted": None, "grader_error": repr(e)}
            gwin = gpu.window(t_start, t_end)
            row = {
                "run_id": run_id, "dataset": ds, "idx": i, "qid": q["qid"], "meta": q["meta"],
                "precision": prec, "mode": mode, "sample": sample, "seed": seed, "gold": q["gold"],
                **{k: v for k, v in g.items() if k != "lcb_code"},
                "thinking_tokens": think_tokens, "answer_tokens": ans_tokens, "total_tokens": total,
                "prompt_tokens": (finals[0]["timings"].get("prompt_n") if finals else None),
                "thinking_cap": think_cap, "cap_hit": cap_hit,
                "thinking_stop_type": think_final.get("stop_type") if think_final else None,
                "answer_stop_type": ans_final.get("stop_type") if ans_final else None,
                "answer_cap_hit": bool(ans_final and ans_final.get("stop_type") == "limit"),
                "ended_inside_thinking": appended is None,
                "wall_s": wall, "thinking_wall_s": t_think_end - t0 if think_cap else 0.0,
                "answer_wall_s": time.perf_counter() - t_think_end if appended is not None else 0.0,
                "gen_s": gen_ms / 1000, "prompt_eval_s": prompt_ms / 1000,
                "tok_per_s": (total / (gen_ms / 1000)) if gen_ms else None,
                "first_piece_s": (think_times or ans_times or [[None]])[0][0],
                # per streamed piece (~1 token): [s since request, end char in the text]; maps text
                # positions to token positions (e.g. tokens spent after the first correct answer)
                "thinking_pieces": think_times, "answer_pieces": ans_times,
                "gpu": gwin, "peak_vram_mib": gwin.get("vram_peak_mib"),
                "system_start": clean_snapshot(sys0), "system_end": clean_snapshot(sys1),
                "cpu_pct": cpu_pct(sys0, sys1),
                "kv_tokens_used": (ans_final or think_final or {}).get("tokens_cached"),
                "prompt": prompt, "appended": appended, "thinking_text": think_text, "answer_text": ans_text,
                "code": g.get("lcb_code"),
                "thinking_final": think_final, "answer_final": ans_final, "ts_start": t_start, "ts_end": t_end,
            }
            jdump(results, row)
            jdump(events, {"type": "question_end", "idx": i, "status": g["status"], "extracted": g["extracted"],
                           "gold": q["gold"], "thinking_tokens": think_tokens, "answer_tokens": ans_tokens,
                           "total_tokens": total, "truncated": cap_hit, "wall_s": wall,
                           "tok_per_s": row["tok_per_s"], "peak_vram_mib": row["peak_vram_mib"],
                           "thinking_text": think_text, "answer_text": ans_text, "ts": now()})
            walls.append(wall)
            left = (len(todo) - k - 1) * (sum(walls) / len(walls))
            print(f"  {len(done) + k + 1}/{len(questions)} {q['qid'][:22]:<22} {g['status']:<11} "
                  f"think {think_tokens:>5} + answer {ans_tokens:>4} = {total:>5} tok  {wall:6.1f}s  "
                  f"{row['tok_per_s'] or 0:5.1f} tok/s  GPU {gwin.get('temp_max_c')}C"
                  f"{'  [CUT]' if cap_hit else ''}{'  [ANSWER CAP]' if row['answer_cap_hit'] else ''}"
                  f"   ~{left_str(left)} left")
        jdump(events, {"type": "run_end", "ts": now()})
        print(f"Done. {run_dir / 'results.jsonl'}")
        if not args.test:   # refresh configs/<ds>.json, e.g. to record the Limited budget once NoThinking is done
            print(f"  updated {write_dataset_config(ds).relative_to(ROOT)}")
        return 0
    except KeyboardInterrupt:
        print("Stopped by you. Finished questions are kept; run the same command to resume.")
        return 130
    except Exception as e:
        jdump(events, {"type": "run_error", "error": repr(e), "ts": now()})
        print(f"ERROR: {e!r}\nFinished questions are kept; run the same command to resume.")
        return 1
    finally:
        events.close()
        results.close()
        gpu.stop()
        grader.close()
        server.stop()
        sys.stdout = tee.stream
        tee.close()


if __name__ == "__main__":
    sys.exit(main())
