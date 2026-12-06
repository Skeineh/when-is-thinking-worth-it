"""Download every dataset (and the Qwen3-4B tokenizer) at a pinned revision.

Each source and revision was checked on Hugging Face on 2026-11-07; see
DATASETS.md for why each one was chosen. Files go to data/<name>/ (tokenizer
to models/tokenizer/). Writes data/manifest.json with each file's SHA-256 so
the exact inputs can be cited and re-checked later.

GPQA is gated: accept its terms on its Hugging Face page and log in
(`hf auth login`) yourself first. Without that, this script skips GPQA and
says so.

Run:  .venv\\Scripts\\python.exe scripts\\download_datasets.py
"""

import hashlib
import json
import sys
from pathlib import Path

from huggingface_hub import hf_hub_download
from huggingface_hub.errors import GatedRepoError, HfHubHTTPError

ROOT = Path(__file__).resolve().parent.parent

# (local name, repo id, repo type, pinned commit, files to fetch)
SOURCES = [
    ("math500", "HuggingFaceH4/MATH-500", "dataset",
     "6e4ed1a2a79af7d8630a6b768ec859cb5af4d3be", ["test.jsonl"]),
    ("amc23", "math-ai/amc23", "dataset",
     "80815d37005feb82cd7f8fbc6901d5d3eff43057", ["test-00000-of-00001.parquet"]),
    ("aime25", "MathArena/aime_2025", "dataset",
     "c94da77eb22bbd6439e62a323bec18493a421302", ["data/train-00000-of-00001.parquet"]),
    # Two more AIME 2025 copies, used only to cross-check MathArena's answers.
    ("aime25_check_opencompass", "opencompass/AIME2025", "dataset",
     "a6ad95f611d72cf628a80b58bd0432ef6638f958", ["aime2025-I.jsonl", "aime2025-II.jsonl"]),
    ("aime25_check_mathai", "math-ai/aime25", "dataset",
     "563bb8404243c5f09de6ec262f2db674fe5bce9b", ["test.jsonl"]),
    # release_v2 = test.jsonl + test2.jsonl (per the repo's own loader script).
    ("livecodebench_v2", "livecodebench/code_generation_lite", "dataset",
     "0fe84c3912ea0c4d4a78037083943e8f0c4dd505", ["test.jsonl", "test2.jsonl"]),
    ("gpqa", "Idavidrein/gpqa", "dataset",
     "83022cefff930aea54f654c0b282e74b9eeda5c6", ["gpqa_diamond.csv"]),
    # Tokenizer for counting thinking tokens, as in Qwen's thinking-budget example.
    ("tokenizer", "Qwen/Qwen3-4B", "model",
     "1cfa9a7208912126459214e8b04321603b3df60c",
     ["tokenizer.json", "tokenizer_config.json", "vocab.json", "merges.txt"]),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    manifest = {}
    skipped = []
    for name, repo, rtype, rev, files in SOURCES:
        out_dir = ROOT / ("models" if name == "tokenizer" else "data") / name
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            for fname in files:
                print(f"[{name}] {repo}@{rev[:8]} {fname}", flush=True)
                p = Path(hf_hub_download(repo_id=repo, repo_type=rtype, revision=rev,
                                         filename=fname, local_dir=out_dir))
                manifest[f"{name}/{fname}"] = {
                    "repo": repo, "revision": rev, "file": fname,
                    "local_path": str(p.relative_to(ROOT)), "sha256": sha256(p),
                    "bytes": p.stat().st_size,
                }
        except GatedRepoError:
            print(f"[{name}] SKIPPED: gated. Accept the terms on "
                  f"https://huggingface.co/datasets/{repo} and run `hf auth login`.")
            skipped.append(name)
        except HfHubHTTPError as e:
            print(f"[{name}] FAILED: {e}")
            skipped.append(name)

    mpath = ROOT / "data" / "manifest.json"
    old = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {}
    old.update(manifest)
    mpath.write_text(json.dumps(old, indent=2), encoding="utf-8")
    print(f"\nWrote {mpath.relative_to(ROOT)} ({len(old)} files).")
    if skipped:
        print("Not downloaded:", ", ".join(skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
