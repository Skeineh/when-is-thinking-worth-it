"""Live dashboard server: serves the page and streams run files to it.

It only READS files under runs/ (written by the runner) and polls nvidia-smi.
It never talks to the model. It listens on 127.0.0.1 only.

Run:  .venv\\Scripts\\python.exe dashboard\\server.py   (then open http://127.0.0.1:8765)
"""

import argparse
import json
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUNS = ROOT / "runs"
STATIC = HERE / "static"

# GPQA terms forbid revealing its questions online, so question text from
# these datasets is removed here and never reaches the browser.
HIDDEN_DATASETS = {"gpqa"}


# ---------- file reading ----------

def read_jsonl(path: Path, offset: int = 0):
    """Read complete JSON lines from `offset`. Returns (objects, new_offset).

    A line still being written (no trailing newline yet) is left for later.
    """
    try:
        with path.open("rb") as f:
            f.seek(offset)
            data = f.read()
    except FileNotFoundError:
        return [], offset
    end = data.rfind(b"\n")
    if end < 0:
        return [], offset
    out = []
    for line in data[:end].splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out, offset + end + 1


def first_event(path: Path) -> dict:
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.loads(f.readline())
    except (OSError, json.JSONDecodeError):
        return {}


def list_runs():
    runs = []
    if RUNS.exists():
        for d in RUNS.iterdir():
            p = d / "events.jsonl"
            if p.is_file():
                st = first_event(p)
                runs.append({
                    "id": d.name, "mtime": p.stat().st_mtime,
                    "dataset": st.get("dataset"), "precision": st.get("precision"),
                    "mode": st.get("mode"), "demo": bool(st.get("demo")),
                    "n_questions": st.get("n_questions"),
                })
    runs.sort(key=lambda r: r["mtime"], reverse=True)
    return runs


# ---------- scoreboard ----------

_summary_cache: dict = {}


def run_summary(events_path: Path) -> dict:
    size = events_path.stat().st_size
    cached = _summary_cache.get(events_path)
    if cached and cached[0] == size:
        return cached[1]
    events, _ = read_jsonl(events_path)
    start = next((e for e in events if e.get("type") == "run_start"), {})
    s = {"dataset": start.get("dataset"), "precision": start.get("precision"),
         "mode": start.get("mode"), "demo": bool(start.get("demo")),
         "sample": (start.get("settings") or {}).get("sample", 1),
         "n": 0, "correct": 0, "wrong": 0, "unparseable": 0,
         "total_tokens": 0, "thinking_tokens": 0, "truncated": 0, "wall_s": 0.0}
    for e in events:
        if e.get("type") != "question_end":
            continue
        s["n"] += 1
        if e.get("status") in ("correct", "wrong", "unparseable"):
            s[e["status"]] += 1
        s["total_tokens"] += e.get("total_tokens") or 0
        s["thinking_tokens"] += e.get("thinking_tokens") or 0
        s["truncated"] += 1 if e.get("truncated") else 0
        s["wall_s"] += e.get("wall_s") or 0.0
    _summary_cache[events_path] = (size, s)
    return s


def scoreboard():
    groups: dict = {}
    for r in list_runs():
        s = run_summary(RUNS / r["id"] / "events.jsonl")
        # keep pilot / test / main runs (and pass@2's second sample) apart: the
        # run folder's prefix says which kind it is (main-, test-, pilot-)
        kind = r["id"].split("-", 1)[0]
        label = str(s["dataset"]) + ("" if kind == "main" else f" ({kind})") + (f" sample {s.get('sample')}" if (s.get("sample") or 1) > 1 else "")
        key = (s["demo"], label, s["precision"], s["mode"])
        g = groups.setdefault(key, {k: 0 for k in
                                    ("n", "correct", "wrong", "unparseable", "total_tokens",
                                     "thinking_tokens", "truncated", "wall_s")})
        for k in g:
            g[k] += s[k]
    rows = []
    for (demo, ds, prec, mode), g in groups.items():
        n = g["n"]
        rows.append({
            "demo": demo, "dataset": ds, "precision": prec, "mode": mode, "n": n,
            "accuracy": g["correct"] / n if n else None,
            "unparseable_rate": g["unparseable"] / n if n else None,
            "avg_total_tokens": g["total_tokens"] / n if n else None,
            "avg_thinking_tokens": g["thinking_tokens"] / n if n else None,
            "truncation_rate": g["truncated"] / n if n else None,
            "avg_wall_s": g["wall_s"] / n if n else None,
        })
    order = {"Off": 0, "NoThinking": 1, "Limited": 2, "Extended": 3}
    rows.sort(key=lambda r: (r["demo"], str(r["dataset"]), str(r["precision"]),
                             order.get(r["mode"], 9)))
    return rows


# ---------- GPU ----------

_gpu = {"t": 0.0, "v": None}
_gpu_lock = threading.Lock()
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def gpu_status():
    with _gpu_lock:
        if time.time() - _gpu["t"] < 0.8 and _gpu["v"] is not None:
            return _gpu["v"]
        try:
            out = subprocess.run(
                ["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=3, creationflags=_NO_WINDOW,
            ).stdout.strip().splitlines()[0]
            used, total, util = (float(x) for x in out.split(","))
            v = {"used_mib": used, "total_mib": total, "util_pct": util}
        except Exception as e:  # nvidia-smi missing or busy
            v = {"error": str(e)}
        _gpu.update(t=time.time(), v=v)
        return v


# ---------- HTTP ----------

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            body = (STATIC / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif url.path == "/api/runs":
            self._json(list_runs())
        elif url.path == "/api/scoreboard":
            self._json(scoreboard())
        elif url.path == "/api/gpu":
            self._json(gpu_status())
        elif url.path == "/api/stream":
            run_id = parse_qs(url.query).get("run", [""])[0]
            self._stream(run_id)
        else:
            self._json({"error": "not found"}, 404)

    def _send(self, obj):
        self.wfile.write(b"data: " + json.dumps(obj).encode("utf-8") + b"\n\n")

    def _stream(self, run_id: str):
        run_dir = (RUNS / run_id).resolve()
        if RUNS.resolve() not in run_dir.parents or not (run_dir / "events.jsonl").is_file():
            self._json({"error": "unknown run"}, 404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

        ev_off, tok_off = 0, 0
        dataset, cur_idx = None, None
        last_beat = time.time()

        def flush_tokens():
            nonlocal tok_off
            if cur_idx is None:
                return
            toks, tok_off = read_jsonl(run_dir / "live" / f"q{cur_idx}.jsonl", tok_off)
            if toks:
                self._send({"type": "tokens", "idx": cur_idx, "items": toks})

        try:
            while True:
                events, ev_off = read_jsonl(run_dir / "events.jsonl", ev_off)
                for e in events:
                    t = e.get("type")
                    if t == "run_start":
                        dataset = e.get("dataset")
                    if t in ("question_start", "question_end", "run_end"):
                        flush_tokens()  # keep token text in order with events
                    if t == "question_start":
                        cur_idx, tok_off = e.get("idx"), 0
                        if dataset in HIDDEN_DATASETS:
                            e = {**e, "question_text": None, "hidden": True}
                    if t == "question_end" and dataset in HIDDEN_DATASETS:
                        e = {**e, "hidden": True}
                    self._send(e)
                flush_tokens()
                if time.time() - last_beat > 10:
                    self.wfile.write(b": ping\n\n")
                    last_beat = time.time()
                self.wfile.flush()
                time.sleep(0.1)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    RUNS.mkdir(exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.daemon_threads = True
    print(f"Dashboard: http://127.0.0.1:{args.port}   (reading {RUNS})   Ctrl+C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
