"""Pick the wrong AIME 2025 answers for labelling by hand, and write one readable file per answer.

Decided by the user 2026-11-30: 56 wrong answers from the AIME 2025 pass@1 runs, 7 per configuration
(2 precisions x 4 modes), chosen at random with a fixed seed, AFTER the automatic failure labels exist
(scripts/failure_types.py). The point is to check the automatic labels by reading.

Seed 165396823 (drawn 2026-11-30 with secrets.randbelow(2**31), like the study's other seeds):
random.Random(seed).sample() on each configuration's wrong answers, in qid order.

Writes results/hand_labels/aime25/
  README.md                 how to label, and the label meanings
  labels.csv                one row per answer: the automatic label, and empty columns for yours
  NN-<precision>-<mode>-<qid>.md   the problem, the correct answer, Qwen's final answer, the automatic
                            label, then Qwen's full thinking and answer
AIME 2025 problems are public, so these files are safe to share (unlike GPQA).
Run:  .venv\\Scripts\\python.exe scripts\\pick_hand_labels.py
"""

import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED, PER_CONFIG = 165396823, 7
PRECISIONS = ("Q8_0", "Q4_K_M")
MODES = ("Off", "NoThinking", "Limited", "Extended")
OUT = ROOT / "results" / "hand_labels" / "aime25"
MEANING = {"cut_off": "cut off (Extended hit the 12,288 thinking cap, or the answer hit 4,096)",
           "loop": "loop (verbatim repetition)", "flip": "answer flip (a correct answer appeared earlier)",
           "plain": "plain error (none of the above)"}


def read_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").split("\n") if l.strip()]


def main():
    auto = {(a["precision"], a["mode"], a["qid"]): a
            for a in csv.DictReader((ROOT / "results" / "failures" / "failure_per_answer.csv").open(encoding="utf-8"))
            if a["dataset"] == "AIME 2025"}
    OUT.mkdir(parents=True, exist_ok=True)
    lf = OUT / "labels.csv"
    if lf.exists() and any(r.get("your_label") for r in csv.DictReader(lf.open(encoding="utf-8-sig"))):
        raise SystemExit("labels.csv already has labels filled in; refusing to overwrite it.")
    rng = random.Random(SEED)
    rows_out, n = [], 0
    for p in PRECISIONS:
        for m in MODES:
            rows = read_jsonl(ROOT / "runs" / f"main-aime25-{p}-{m}" / "results.jsonl")
            wrong = sorted((r for r in rows if r["status"] != "correct"), key=lambda r: int(r["qid"].split("-")[1]))
            for r in rng.sample(wrong, PER_CONFIG):
                n += 1
                a = auto[(p, m, r["qid"])]
                flags = [k for k in ("cut_off", "loop", "flip") if a[f"flag_{k}"] == "1"]
                fname = f"{n:02d}-{p}-{m}-{r['qid']}.md"
                text = [f"# {n:02d}. {r['qid']}, {p} {m}", "",
                        "| | |", "|---|---|",
                        f"| Correct answer | {r['gold']} |",
                        f"| Qwen's final answer | {r.get('extracted')} |",
                        f"| Automatic label | **{a['label']}**: {MEANING[a['label']]} |",
                        f"| All automatic flags | {', '.join(flags) or 'none'} |",
                        f"| Tokens | thinking {r['thinking_tokens']:,} + answer {r['answer_tokens']:,} = {r['total_tokens']:,} |",
                        f"| First correct answer at token | {a['first_correct_token'] or 'never'} |", "",
                        "## Prompt sent to Qwen", "", "```text", r["prompt"], "```", "",
                        "## Qwen's thinking", "", "```text", r.get("thinking_text") or "(none: this mode has no thinking)", "```", "",
                        f"## Added by budget forcing\n\n```text\n{r.get('appended') or '(nothing)'}\n```", "",
                        "## Qwen's answer", "", "```text", r.get("answer_text") or "", "```", ""]
                (OUT / fname).write_text("\n".join(text), encoding="utf-8")
                rows_out.append({"no": f"{n:02d}", "file": fname, "qid": r["qid"], "precision": p, "mode": m,
                                 "correct_answer": r["gold"], "qwen_answer": r.get("extracted"),
                                 "auto_label": a["label"], "auto_flags": " ".join(flags),
                                 "your_label": "", "agree_with_auto": "", "notes": ""})
    with (OUT / "labels.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0]))
        w.writeheader()
        w.writerows(rows_out)
    (OUT / "README.md").write_text("\n".join([
        "# Hand labelling: 56 wrong AIME 2025 answers", "",
        f"Picked by `scripts/pick_hand_labels.py`: 7 wrong answers per configuration, at random (seed {SEED}), "
        "from the pass@1 runs. One file per answer (`NN-...md`): the problem, the correct answer, Qwen's answer, "
        "the automatic label, then Qwen's full text.", "",
        "## What to do", "",
        "1. Open an answer file and read it (for long Extended answers, the END usually shows what went wrong).",
        "2. In `labels.csv` (opens in Excel), fill in `your_label`, `agree_with_auto` (yes / no) and any `notes`.", "",
        "## Labels", "",
        "| Label | Meaning |", "|---|---|",
        "| cut_off | Ran out of room: Extended hit the 12,288 thinking cap, or the answer hit 4,096 tokens |",
        "| loop | Repeats itself: the same text, or the same idea in new words, over and over |",
        "| flip | Had the right answer at some point, then changed it |",
        "| plain | A normal mistake: wrong method, wrong arithmetic, misread the problem |",
        "| other | None of these fits (say why in notes) |", "",
        "The automatic loop rule only catches word-for-word repetition. Going in circles in different words "
        "is something only reading can find, so mark it as `loop` if you see it, even when the automatic label "
        "says `cut_off`. One answer can show more than one thing: put the MAIN reason in `your_label` and the "
        "rest in `notes`.", ""]), encoding="utf-8")
    print(f"Wrote {n} answer files, labels.csv and README.md to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
