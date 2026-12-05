"""Failure types and wasted tokens (decided by the user 2026-11-30). Logged data only.

Every WRONG answer (status wrong or unparseable) gets ONE main label, checked in this order:
  1. cut_off    Extended's thinking hit the 12,288 cap, or the answer hit the 4,096 cap (any mode),
                or (added 2026-12-02, user) Limited's thinking was cut at its budget AND the whole
                answer after the cut is 10 tokens or fewer, i.e. just a guess boxed straight after
                "Final Answer:". Other Limited budget cuts are NOT counted: the cut happens to every
                Limited answer by design, so counting it would label every wrong Limited answer and
                say nothing. (10 tokens = "just the box after the cut", as used for MATH-500 Limited.)
  2. loop       Verbatim repetition anywhere in thinking + answer: a line of at least 40 characters
                that appears 5 or more times, or a 25-word sequence that appears 5 or more times.
  3. flip       An earlier answer in the text was correct, but the final graded answer is not.
                Math (AMC, AIME, MATH-500): every \\boxed{...} and every "answer is ..." in the
                thinking and the answer, graded with the study's own Math-Verify grader.
                GPQA: every letter written as "answer is (X)", "answer is X", "Final Answer: X" or
                \\boxed{X}, compared with the correct letter. LiveCodeBench: not detectable (no
                intermediate answers to grade), so never labelled flip.
  4. plain      Wrong, and none of the above.
The flags (cut_off, loop, flip) are also stored separately, so overlaps are visible.

Wasted tokens (CORRECT answers, math datasets): the first place in the text where a correct answer
appears (same candidates and grader as for flips); wasted = total tokens generated after it.
Token positions come from the logged streaming pieces (`thinking_pieces` / `answer_pieces`,
[seconds, end character] per piece, about one token each).

Data: pass@1 runs runs/main-<ds>-<precision>-<mode>/results.jsonl. Only question ids are written
(no question text), so the outputs are safe for GPQA.
Writes results/failures/failure_types.md, failure_per_answer.csv.
Run:  .venv\\Scripts\\python.exe scripts\\failure_types.py      (takes a while: Math-Verify)
"""

import bisect
import csv
import json
import re
import statistics as st
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from math_grader import MathGrader  # noqa: E402

DATASETS = [("amc23", "AMC 2023", "math"), ("aime25", "AIME 2025", "math"), ("math500", "MATH-500", "math"),
            ("gpqa", "GPQA-Diamond", "gpqa"), ("lcb", "LiveCodeBench", "code")]
PRECISIONS = ("Q8_0", "Q4_K_M")
MODES = ("Off", "NoThinking", "Limited", "Extended")
LABELS = ("cut_off", "loop", "flip", "plain")
OUT = ROOT / "results" / "failures"

ANSWER_IS = re.compile(r"answer is[:\s]*([^\n]{1,120})", re.I)
GPQA_LETTER = [re.compile(r"answer is\s*\(?([ABCD])\)?(?![A-Za-z])"),
               re.compile(r"Final Answer:\s*\**\s*\(?([ABCD])\)?(?![A-Za-z])"),
               re.compile(r"\\boxed\{\s*\(?([ABCD])\)?\s*\}")]


def read_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").split("\n") if l.strip()]


def boxed_spans(text):
    """(end_char, content) for every \\boxed{...}, with balanced braces."""
    for m in re.finditer(r"\\boxed\s*\{", text):
        i, depth = m.end(), 1
        while i < len(text) and depth:
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        if depth == 0:
            yield i, text[m.end():i - 1]


def answer_is_spans(text):
    for m in ANSWER_IS.finditer(text):
        cand = m.group(1)
        if "\\boxed" in cand:          # already found as a \boxed candidate
            continue
        cand = re.split(r"\.\s|\.$", cand)[0]
        cand = cand.strip().strip("*").strip().strip("$").strip()
        cand = re.sub(r"^\\\(|\\\)$|^\\\[|\\\]$", "", cand).strip()
        if cand:
            yield m.start(1) + len(m.group(1)), cand


def math_candidates(r):
    """[(token_position_after_candidate, content)] in text order, thinking first then answer."""
    out = []
    for part, pieces, offset in (("thinking_text", r.get("thinking_pieces") or [], 0),
                                 ("answer_text", r.get("answer_pieces") or [], r["thinking_tokens"])):
        text = r.get(part) or ""
        ends = [p[1] for p in pieces]
        found = sorted(list(boxed_spans(text)) + list(answer_is_spans(text)))
        for end_char, cand in found:
            tok = offset + bisect.bisect_left(ends, end_char) + 1   # pieces needed to reach end_char
            out.append((min(tok, offset + len(ends)), cand))
    return out


def gpqa_letters(r):
    out = []
    for part, pieces, offset in (("thinking_text", r.get("thinking_pieces") or [], 0),
                                 ("answer_text", r.get("answer_pieces") or [], r["thinking_tokens"])):
        text = r.get(part) or ""
        ends = [p[1] for p in pieces]
        for rx in GPQA_LETTER:
            for m in rx.finditer(text):
                out.append((offset + bisect.bisect_left(ends, m.end()) + 1, m.group(1)))
    return sorted(out)


def has_loop(r):
    text = (r.get("thinking_text") or "") + "\n" + (r.get("answer_text") or "")
    lines = Counter(l.strip() for l in text.split("\n") if len(l.strip()) >= 40)
    if lines and max(lines.values()) >= 5:
        return True
    w = text.split()
    grams = Counter(tuple(w[i:i + 25]) for i in range(0, max(0, len(w) - 24)))
    return bool(grams) and max(grams.values()) >= 5


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    grader = MathGrader()
    cache = {}

    def correct_cand(gold, cand):
        k = (gold, cand)
        if k not in cache:
            cache[k] = grader.grade(gold, "\\boxed{" + cand + "}")[0] == "correct"
        return cache[k]

    per_answer = []
    try:
        for ds, name, kind in DATASETS:
            for p in PRECISIONS:
                for m in MODES:
                    rows = read_jsonl(ROOT / "runs" / f"main-{ds}-{p}-{m}" / "results.jsonl")
                    for r in rows:
                        ok = r["status"] == "correct"
                        first_correct = None
                        if kind == "math":
                            for tok, cand in math_candidates(r):
                                if correct_cand(r["gold"], cand):
                                    first_correct = tok
                                    break
                        elif kind == "gpqa":
                            for tok, letter in gpqa_letters(r):
                                if letter == r["gold"]:
                                    first_correct = tok
                                    break
                        cut = (bool(r["answer_cap_hit"]) or (m == "Extended" and bool(r["cap_hit"]))
                               or (m == "Limited" and bool(r["cap_hit"]) and r["answer_tokens"] <= 10))
                        loop = has_loop(r)
                        flip = (not ok) and first_correct is not None
                        label = "" if ok else ("cut_off" if cut else "loop" if loop else "flip" if flip else "plain")
                        wasted = (r["total_tokens"] - first_correct) if (ok and kind == "math" and first_correct) else None
                        # the part of it that is still THINKING (before </think>): the overthinking itself
                        wasted_think = (max(0, r["thinking_tokens"] - first_correct)
                                        if wasted is not None else None)
                        per_answer.append({"dataset": name, "precision": p, "mode": m, "qid": r["qid"],
                                           "status": r["status"], "label": label, "flag_cut_off": int(cut),
                                           "flag_loop": int(loop), "flag_flip": int(flip),
                                           "total_tokens": r["total_tokens"],
                                           "thinking_tokens": r["thinking_tokens"],
                                           "first_correct_token": first_correct, "wasted_tokens": wasted,
                                           "wasted_thinking_tokens": wasted_think})
                    print(f"{name} {p} {m}: done ({len(cache)} candidates graded so far)", flush=True)
    finally:
        grader.close()

    with (OUT / "failure_per_answer.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(per_answer[0]))
        w.writeheader()
        w.writerows(per_answer)

    L = ["# Why answers fail, and tokens spent after the right answer", "",
         "Built by `scripts/failure_types.py` from the pass@1 runs (definitions in the script's header). "
         "Each wrong answer has ONE main label, checked in the order cut off → loop → flip → plain error. "
         "Per-answer labels and flags: `failure_per_answer.csv` (question ids only).", "",
         "## Main label of each wrong answer", "",
         "| Dataset | Precision | Mode | Wrong | Cut off | Loop | Flip | Plain error |",
         "|---|---|---|---|---|---|---|---|"]
    for ds, name, kind in DATASETS:
        for p in PRECISIONS:
            for m in MODES:
                sub = [a for a in per_answer if a["dataset"] == name and a["precision"] == p and a["mode"] == m]
                wrong = [a for a in sub if a["status"] != "correct"]
                c = Counter(a["label"] for a in wrong)
                flip = "n/a" if kind == "code" else c["flip"]
                L.append(f"| {name} | {p} | {m} | {len(wrong)} | {c['cut_off']} | {c['loop']} | {flip} | {c['plain']} |")
    L += ["", "## Overlaps and checks", "",
          "Flags counted on their own, not only as the main label. 'Loop in correct answers' is a "
          "false-alarm check for the loop rule: a correct answer should rarely look like a loop.", "",
          "| Dataset | Precision | Mode | Wrong & cut off | ... of which also loop | ... of which also flip | "
          "Loop in correct answers |", "|---|---|---|---|---|---|---|"]
    for ds, name, kind in DATASETS:
        for p in PRECISIONS:
            for m in MODES:
                sub = [a for a in per_answer if a["dataset"] == name and a["precision"] == p and a["mode"] == m]
                wc = [a for a in sub if a["status"] != "correct" and a["flag_cut_off"]]
                cor = [a for a in sub if a["status"] == "correct"]
                L.append(f"| {name} | {p} | {m} | {len(wc)} | {sum(a['flag_loop'] for a in wc)} | "
                         f"{'n/a' if kind == 'code' else sum(a['flag_flip'] for a in wc)} | "
                         f"{sum(a['flag_loop'] for a in cor)} of {len(cor)} |")
    L += ["", "## Tokens spent after the first correct answer (correct answers, math datasets)", "",
          "For each correct answer: where the right answer first appears in the text (a \\boxed{} or "
          "'answer is ...' that the grader accepts), and how many tokens came after it. "
          "Share = wasted tokens ÷ total tokens of that answer, averaged. 'Still thinking' = the part "
          "of the wasted tokens before the end of thinking (`</think>`): the model had the answer but kept "
          "thinking. The rest is the written-out final answer, which every mode has to produce.", "",
          "| Dataset | Precision | Mode | Correct | Found | Mean tokens after first correct answer | Median | "
          "Mean share of the answer | Mean still thinking | Median still thinking |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for ds, name, kind in DATASETS:
        if kind != "math":
            continue
        for p in PRECISIONS:
            for m in MODES:
                cor = [a for a in per_answer if a["dataset"] == name and a["precision"] == p and a["mode"] == m
                       and a["status"] == "correct"]
                wv = [a for a in cor if a["wasted_tokens"] is not None]
                if wv:
                    share = st.mean(a["wasted_tokens"] / a["total_tokens"] for a in wv) * 100
                    th = [a["wasted_thinking_tokens"] for a in wv]
                    L.append(f"| {name} | {p} | {m} | {len(cor)} | {len(wv)} | {st.mean(a['wasted_tokens'] for a in wv):,.0f} | "
                             f"{st.median(a['wasted_tokens'] for a in wv):,.0f} | {share:.0f}% | "
                             f"{st.mean(th):,.0f} | {st.median(th):,.0f} |")
    (OUT / "failure_types.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("Wrote results/failures/failure_types.md and failure_per_answer.csv")


if __name__ == "__main__":
    main()
