"""Inspect the downloaded datasets without running the model.

Prints the row count and column names of each dataset, plus value counts for
a few label columns if they exist. It also cross-checks the AIME 2025 answers
across the three independent copies.

GPQA terms forbid revealing examples online, so for GPQA this prints only
counts and column names, never question text.

Run:  .venv\\Scripts\\python.exe scripts\\check_datasets.py
"""

import json
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"


def load(path: Path) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix == ".csv":
        return pd.read_csv(path)
    if path.suffix == ".jsonl":
        return pd.read_json(path, lines=True)
    raise ValueError(path)


def summarize(name: str, df: pd.DataFrame, show_example: bool = True) -> None:
    print(f"\n=== {name}: {len(df)} rows ===")
    print("columns:", list(df.columns))
    for col in ("level", "subject", "difficulty", "platform", "High-level domain"):
        if col in df.columns:
            print(f"{col} counts:", df[col].value_counts().sort_index().to_dict())
    if show_example and len(df):
        row = df.iloc[0].to_dict()
        short = {k: (str(v)[:120] + "...") if len(str(v)) > 120 else v for k, v in row.items()}
        print("first row (truncated):", short)


def main() -> None:
    files = {
        "MATH-500": DATA / "math500/test.jsonl",
        "AMC 2023": DATA / "amc23/test-00000-of-00001.parquet",
        "AIME 2025 (MathArena)": DATA / "aime25/data/train-00000-of-00001.parquet",
    }
    for name, path in files.items():
        if path.exists():
            summarize(name, load(path))
        else:
            print(f"\n=== {name}: MISSING ({path}) ===")

    # LiveCodeBench files are large because of their test cases, so read the
    # columns and counts but drop the test-case columns before printing.
    lcb = [DATA / "livecodebench_v2/test.jsonl", DATA / "livecodebench_v2/test2.jsonl"]
    if all(p.exists() for p in lcb):
        df = pd.concat([pd.read_json(p, lines=True) for p in lcb], ignore_index=True)
        print(f"\n=== LiveCodeBench release_v2: {len(df)} rows ===")
        print("columns:", list(df.columns))
        for col in ("platform", "difficulty"):
            if col in df.columns:
                print(f"{col} counts:", df[col].value_counts().to_dict())
        for col in ("public_test_cases", "private_test_cases"):
            if col in df.columns:
                print(f"{col}: present ({df[col].astype(str).str.len().median():.0f} chars median)")
    else:
        print("\n=== LiveCodeBench: MISSING ===")

    gpqa = DATA / "gpqa/gpqa_diamond.csv"
    if gpqa.exists():
        df = load(gpqa)
        print(f"\n=== GPQA-Diamond: {len(df)} rows (no examples printed, per GPQA terms) ===")
        print("columns:", list(df.columns))
        if "High-level domain" in df.columns:
            print("domain counts:", df["High-level domain"].value_counts().to_dict())
    else:
        print("\n=== GPQA-Diamond: MISSING (gated; accept terms and log in first) ===")

    # Cross-check the AIME 2025 answers across the three copies.
    ma_path = DATA / "aime25/data/train-00000-of-00001.parquet"
    oc = [DATA / "aime25_check_opencompass/aime2025-I.jsonl",
          DATA / "aime25_check_opencompass/aime2025-II.jsonl"]
    mai = DATA / "aime25_check_mathai/test.jsonl"
    if ma_path.exists() and all(p.exists() for p in oc) and mai.exists():
        ma = load(ma_path)
        ocd = pd.concat([load(p) for p in oc], ignore_index=True)
        mad = load(mai)
        print("\n=== AIME 2025 answer cross-check ===")
        print("opencompass columns:", list(ocd.columns), "| math-ai columns:", list(mad.columns))
        a = [str(x).strip() for x in ma["answer"]]
        b = [str(x).strip() for x in ocd["answer"]] if "answer" in ocd.columns else []
        c = [str(x).strip() for x in mad["answer"]] if "answer" in mad.columns else []
        print(f"counts: MathArena={len(a)} opencompass={len(b)} math-ai={len(c)}")
        n = min(len(a), len(b), len(c))
        mism = [i for i in range(n) if not (a[i] == b[i] == c[i])]
        print("answers agree in order for all rows" if not mism and n == len(a)
              else f"rows that differ (by position): {mism}")
        for i in mism:
            print(f"  row {i}: MathArena={a[i]} opencompass={b[i]} math-ai={c[i]}")

    mpath = DATA / "manifest.json"
    if mpath.exists():
        print(f"\nmanifest: {len(json.loads(mpath.read_text(encoding='utf-8')))} files recorded")


if __name__ == "__main__":
    main()
