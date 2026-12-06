"""Mini pilot runner: MATH-500 through one thinking mode at one precision.

What it does, for each question:
  1. builds the prompt for the mode (Ma et al.'s prompts; Qwen's chat template)
  2. sends it to llama-server and streams Qwen's text (the dashboard shows it live)
  3. Limited / Extended: thinking is capped; if the cap is reached, Ma's budget
     forcing is applied (close the thinking block, append "Final Answer:")
  4. grades the \\boxed{} answer with Math-Verify
  5. saves everything raw to runs/<run_id>/results.jsonl

Run (in Ma's order; Limited needs NoThinking's average from the same precision):
  .venv\\Scripts\\python.exe scripts\\run_pilot.py --precision Q8_0 --mode NoThinking
  .venv\\Scripts\\python.exe scripts\\run_pilot.py --precision Q8_0 --mode Off
  .venv\\Scripts\\python.exe scripts\\run_pilot.py --precision Q8_0 --mode Extended
  .venv\\Scripts\\python.exe scripts\\run_pilot.py --precision Q8_0 --mode Limited

Every setting here was decided by the user and is recorded in the project notes.
"""

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import math
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LLAMA = ROOT / "tools" / "llama.cpp-b12110" / "llama-server.exe"
MODELS = {"Q8_0": ROOT / "models" / "Qwen3-4B-Q8_0.gguf",
          "Q4_K_M": ROOT / "models" / "Qwen3-4B-Q4_K_M.gguf"}
MATH500 = ROOT / "data" / "math500" / "test.jsonl"
RUNS = ROOT / "runs"
MODES = ("Off", "NoThinking", "Limited", "Extended")

# ---- settings decided by the user  ----
SEED = 539780188
PRESENCE_PENALTY = 1.5                     # llama.cpp default window: last 64 tokens
SAMPLING = {                               # Qwen3-4B-GGUF model card
    "thinking":     {"temperature": 0.6, "top_p": 0.95, "top_k": 20, "min_p": 0.0},
    "non_thinking": {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0},
}
MODE_SAMPLING = {"Off": "non_thinking", "NoThinking": "non_thinking",
                 "Limited": "thinking", "Extended": "thinking"}
EXTENDED_CAP = 12_288                      # thinking safety cap (memory fit)
ANSWER_CAP = 4_096                         # answer safety cap, every mode
BUDGET_MARGIN = 0.9                        # Limited budget = 0.9 x NoThinking average total tokens
CTX = 1_024 + EXTENDED_CAP + ANSWER_CAP    # same server context for every mode
PER_LEVEL = 2                              # mini pilot: first 2 questions of each level, file order

PROMPT_THINKING = ("Return your final response within \\boxed{{}}. {problem} "
                   "You should carefully think about the problem and reason step by step.")
PROMPT_NO_THINKING = ("Return your final response within \\boxed{{}}. {problem} "
                      "Please write the answer for this math problem directly without any thinking process.")
NOTHINKING_PREFILL = "<think>\nOkay, I think I have finished thinking.\n</think>\n\n"   # Ma Sec. 3.1
FORCE_ANSWER = "\n</think>\n\nFinal Answer:"                                          # Ma App. A.1
STOP = ["<|im_end|>", "<|im_start|>"]                                                  # Qwen GGUF params


# ---------------------------------------------------------------- helpers

def now() -> float:
    return time.time()


def jdump(f, obj) -> None:
    f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    f.flush()


def chat(user_text: str, enable_thinking: bool) -> str:
    """Qwen's own chat template, as rendered by its tokenizer (checked 2026-11-10):
    thinking:     '<|im_start|>user\\n{q}<|im_end|>\\n<|im_start|>assistant\\n'
    non-thinking: the same + '<think>\\n\\n</think>\\n\\n'
    """
    base = f"<|im_start|>user\n{user_text}<|im_end|>\n<|im_start|>assistant\n"
    return base if enable_thinking else base + "<think>\n\n</think>\n\n"


def build_prompt(mode: str, problem: str) -> str:
    if mode == "Off":
        return chat(PROMPT_NO_THINKING.format(problem=problem), enable_thinking=False)
    if mode == "NoThinking":
        return chat(PROMPT_NO_THINKING.format(problem=problem), enable_thinking=True) + NOTHINKING_PREFILL
    return chat(PROMPT_THINKING.format(problem=problem), enable_thinking=True)


def select_questions(per_level: int):
    rows = [json.loads(x) for x in MATH500.read_text(encoding="utf-8").splitlines() if x.strip()]
    picked = []
    for level in range(1, 6):
        picked += [r for r in rows if r["level"] == level][:per_level]
    return picked


# ---------------------------------------------------------------- GPU memory

class VramPoller(threading.Thread):
    """Polls nvidia-smi once a second (as the plan says) and keeps a peak per question."""

    def __init__(self, csv_path: Path):
        super().__init__(daemon=True)
        self.csv = csv_path.open("w", encoding="utf-8")
        self.csv.write("unix_time,used_mib\n")
        self.peak = 0.0
        self.last = None
        self.stop_flag = threading.Event()

    def read(self):
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=3,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
            return float(out.strip().splitlines()[0])
        except Exception:
            return None

    def run(self):
        while not self.stop_flag.is_set():
            v = self.read()
            if v is not None:
                self.last = v
                self.peak = max(self.peak, v)
                self.csv.write(f"{now():.3f},{v:.0f}\n")
                self.csv.flush()
            self.stop_flag.wait(1.0)

    def reset_peak(self):
        self.peak = self.last or 0.0

    def stop(self):
        self.stop_flag.set()
        self.csv.close()


# ---------------------------------------------------------------- llama-server

class Server:
    def __init__(self, precision: str, port: int, log_path: Path):
        self.port, self.log_path, self.precision = port, log_path, precision
        self.proc = None

    def start(self):
        self.log = self.log_path.open("w", encoding="utf-8")
        cmd = [str(LLAMA), "-m", str(MODELS[self.precision]), "-ngl", "99", "-np", "1",
               "-c", str(CTX), "--port", str(self.port), "--host", "127.0.0.1"]
        self.cmd = cmd
        self.proc = subprocess.Popen(cmd, stdout=self.log, stderr=subprocess.STDOUT)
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

    def generate(self, prompt: str, n_predict: int, sampling: dict, stop: list, on_text):
        """Stream one completion. Calls on_text(piece) for each piece; returns (text, final_chunk)."""
        body = {"prompt": prompt, "n_predict": n_predict, "stream": True, "stop": stop,
                "seed": SEED, "presence_penalty": PRESENCE_PENALTY, **sampling}
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/completion",
                                     data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        pieces, final = [], None
        with urllib.request.urlopen(req, timeout=3600) as r:
            for raw in r:
                line = raw.decode("utf-8").strip()
                if not line.startswith("data: "):
                    continue
                chunk = json.loads(line[6:])
                piece = chunk.get("content", "")
                if piece:
                    pieces.append(piece)
                    on_text(piece)
                if chunk.get("stop"):
                    final = chunk
        if final is None:
            raise RuntimeError("stream ended without a final chunk")
        final = {k: v for k, v in final.items() if k not in ("content", "prompt", "generation_settings")}
        return "".join(pieces), final


# ---------------------------------------------------------------- grading

def _grade_worker(gold: str, answer_text: str):
    import logging
    logging.disable(logging.WARNING)  # hides Math-Verify's "timeout is disabled" notice (we time out ourselves)
    from math_verify import parse, verify  # imported inside the worker process
    g = parse(f"${gold}$", parsing_timeout=None)
    p = parse(answer_text, parsing_timeout=None)
    if not p:
        return "unparseable", None
    ok = bool(g) and verify(g, p, timeout_seconds=None)
    return ("correct" if ok else "wrong"), str(p[-1])


class Grader:
    """Math-Verify, run in a separate process with a 20 s limit (its own timeout
    uses a Unix-only signal and silently returns nothing on Windows)."""

    def __init__(self):
        self.pool = cf.ProcessPoolExecutor(max_workers=1)

    def grade(self, gold: str, answer_text: str):
        try:
            return self.pool.submit(_grade_worker, gold, answer_text).result(timeout=20)
        except cf.TimeoutError:
            self.pool.shutdown(wait=False, cancel_futures=True)
            self.pool = cf.ProcessPoolExecutor(max_workers=1)
            return "unparseable", "GRADER_TIMEOUT"

    def close(self):
        self.pool.shutdown(wait=False, cancel_futures=True)


# ---------------------------------------------------------------- budget

def nothinking_average(precision: str):
    """Average total tokens of the latest finished NoThinking run at this precision."""
    runs = sorted(RUNS.glob(f"pilot-{precision}-NoThinking-*"), key=lambda p: p.stat().st_mtime, reverse=True)
    for d in runs:
        res = d / "results.jsonl"
        cfg = d / "run_config.json"
        if not (res.exists() and cfg.exists()):
            continue
        rows = [json.loads(x) for x in res.read_text(encoding="utf-8").splitlines() if x.strip()]
        n_expected = json.loads(cfg.read_text(encoding="utf-8"))["n_questions"]
        if len(rows) == n_expected:
            return sum(r["total_tokens"] for r in rows) / len(rows), d.name
    return None, None


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description="Mini pilot runner (MATH-500).")
    ap.add_argument("--precision", choices=list(MODELS), required=True)
    ap.add_argument("--mode", choices=MODES, required=True)
    ap.add_argument("--port", type=int, default=8080)
    args = ap.parse_args()
    prec, mode = args.precision, args.mode

    budget, budget_source = None, None
    if mode == "Limited":
        avg, budget_source = nothinking_average(prec)
        if avg is None:
            print(f"Limited needs a finished NoThinking run at {prec} first (Ma's order). Run that, then retry.")
            return 1
        budget = int(math.floor(BUDGET_MARGIN * avg))
        print(f"Limited budget = floor(0.9 x {avg:.1f}) = {budget} thinking tokens  (from {budget_source})")
    think_cap = {"Limited": budget, "Extended": EXTENDED_CAP}.get(mode)

    questions = select_questions(PER_LEVEL)
    run_id = f"pilot-{prec}-{mode}-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}"
    run_dir = RUNS / run_id
    (run_dir / "live").mkdir(parents=True)

    sampling = SAMPLING[MODE_SAMPLING[mode]]
    config = {
        "run_id": run_id, "dataset": "math500", "precision": prec, "mode": mode,
        "model_file": MODELS[prec].name, "n_questions": len(questions),
        "question_selection": f"first {PER_LEVEL} per MATH level 1-5, in file order",
        "qids": [q["unique_id"] for q in questions],
        "sampling": sampling, "sampling_set": MODE_SAMPLING[mode], "presence_penalty": PRESENCE_PENALTY,
        "repeat_last_n": "llama.cpp default (64)", "seed": SEED,
        "thinking_cap": think_cap, "answer_cap": ANSWER_CAP, "server_ctx": CTX,
        "limited_budget_margin": BUDGET_MARGIN if mode == "Limited" else None,
        "limited_budget_source_run": budget_source,
        "prompt_template": PROMPT_THINKING if MODE_SAMPLING[mode] == "thinking" else PROMPT_NO_THINKING,
        "nothinking_prefill": NOTHINKING_PREFILL if mode == "NoThinking" else None,
        "force_answer_text": FORCE_ANSWER if think_cap else None, "stop_strings": STOP,
        "grader": "math-verify 0.9.0 (separate process, 20 s limit)",
        "llama_cpp_build": "b12110", "started": dt.datetime.now().isoformat(timespec="seconds"),
    }

    server = Server(prec, args.port, run_dir / "server.log")
    vram = VramPoller(run_dir / "vram.csv")
    grader = Grader()
    events = (run_dir / "events.jsonl").open("w", encoding="utf-8")
    results = (run_dir / "results.jsonl").open("w", encoding="utf-8")
    try:
        print(f"[{run_id}] starting llama-server ({prec}, ctx {CTX}) ...")
        server.start()
        vram.start()
        time.sleep(1.5)
        config["vram_after_load_mib"] = vram.last
        config["server_cmd"] = server.cmd
        config["server_fit_warning"] = server.fit_warning()
        if config["server_fit_warning"]:
            print(f"Note: llama.cpp's estimate leaves less than its preferred 1 GB of spare GPU memory "
                  f"(GPU now {vram.last:.0f} of 8188 MiB used). That's fine as long as tokens/s stays "
                  f"steady (~50) and 'peak' stays below 8188 MiB. Close other GPU apps if speed drops.")
        # warm-up before timing (plan: hygiene); not recorded as data
        server.generate(chat("Hello", False), 8, SAMPLING["non_thinking"], STOP, lambda _: None)
        config["warmup"] = "one 8-token request before the first question (not recorded)"
        (run_dir / "run_config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")

        jdump(events, {"type": "run_start", "run_id": run_id, "dataset": "math500", "precision": prec,
                       "mode": mode, "n_questions": len(questions), "ts": now(),
                       "settings": {"budget": think_cap, "answer_cap": ANSWER_CAP, "penalty": PRESENCE_PENALTY,
                                    "seed": SEED, "T": sampling["temperature"], "top_p": sampling["top_p"]}})
        walls = []
        for i, q in enumerate(questions):
            jdump(events, {"type": "question_start", "idx": i, "qid": q["unique_id"],
                           "question_text": q["problem"],
                           "meta": {"level": q["level"], "subject": q["subject"]}, "ts": now()})
            live = (run_dir / "live" / f"q{i}.jsonl").open("w", encoding="utf-8")
            prompt = build_prompt(mode, q["problem"])
            vram.reset_peak()
            t0 = time.perf_counter()

            think_text, think_final, appended, cap_hit = "", None, "", False
            if think_cap:
                think_text, think_final = server.generate(
                    prompt, think_cap, sampling, ["</think>"] + STOP,
                    lambda s: jdump(live, {"p": "thinking", "t": s}))
                stopped_on = think_final.get("stopping_word")
                if think_final.get("stop_type") == "limit":
                    cap_hit = True
                    appended = FORCE_ANSWER
                    jdump(live, {"cut": True, "at_tokens": think_final["tokens_predicted"], "appended": FORCE_ANSWER})
                elif stopped_on == "</think>":
                    appended = "</think>\n\n"
                else:  # ended the whole reply inside thinking (rare): no answer phase
                    appended = None
            if appended is None:
                ans_text, ans_final = "", None
            else:
                ans_prompt = prompt + think_text + appended if think_cap else prompt
                ans_text, ans_final = server.generate(
                    ans_prompt, ANSWER_CAP, sampling, STOP,
                    lambda s: jdump(live, {"p": "answer", "t": s}))
            wall = time.perf_counter() - t0
            live.close()

            think_tokens = think_final["tokens_predicted"] if think_final else 0
            ans_tokens = ans_final["tokens_predicted"] if ans_final else 0
            total = think_tokens + ans_tokens
            gen_ms = sum(f["timings"]["predicted_ms"] for f in (think_final, ans_final) if f)
            status, extracted = grader.grade(q["answer"], ans_text) if ans_text else ("unparseable", None)
            row = {
                "run_id": run_id, "idx": i, "qid": q["unique_id"], "level": q["level"], "subject": q["subject"],
                "precision": prec, "mode": mode, "gold": q["answer"], "status": status, "extracted": extracted,
                "thinking_tokens": think_tokens, "answer_tokens": ans_tokens, "total_tokens": total,
                "thinking_cap": think_cap, "cap_hit": cap_hit,
                "answer_cap_hit": bool(ans_final and ans_final.get("stop_type") == "limit"),
                "wall_s": wall, "tok_per_s": (total / (gen_ms / 1000)) if gen_ms else None,
                "peak_vram_mib": vram.peak, "kv_tokens_used": (ans_final or think_final or {}).get("tokens_cached"),
                "prompt": prompt, "appended": appended, "thinking_text": think_text, "answer_text": ans_text,
                "thinking_final": think_final, "answer_final": ans_final, "ts": now(),
            }
            jdump(results, row)
            jdump(events, {"type": "question_end", "idx": i, "status": status, "extracted": extracted,
                           "gold": q["answer"], "thinking_tokens": think_tokens, "answer_tokens": ans_tokens,
                           "total_tokens": total, "truncated": cap_hit, "wall_s": wall,
                           "tok_per_s": row["tok_per_s"], "peak_vram_mib": vram.peak,
                           "thinking_text": think_text, "answer_text": ans_text, "ts": now()})
            walls.append(wall)
            left = (len(questions) - i - 1) * (sum(walls) / len(walls))
            print(f"  q{i + 1}/{len(questions)} L{q['level']} {status:<11} think {think_tokens:>5} + "
                  f"answer {ans_tokens:>4} = {total:>5} tok  {wall:6.1f}s  "
                  f"{row['tok_per_s'] or 0:5.1f} tok/s  peak {vram.peak:.0f} MiB"
                  f"{'  [CUT]' if cap_hit else ''}   ~{left / 60:.1f} min left")
        jdump(events, {"type": "run_end", "ts": now()})
        print(f"Done. Results: {run_dir / 'results.jsonl'}")
        return 0
    except KeyboardInterrupt:
        print("Stopped by user. Partial results kept in", run_dir)
        return 130
    finally:
        events.close()
        results.close()
        vram.stop()
        grader.close()
        server.stop()


if __name__ == "__main__":
    sys.exit(main())
