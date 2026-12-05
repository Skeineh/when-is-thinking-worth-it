"""GPQA-Diamond: the OFFICIAL loader, prompt and answer parser, plus one fallback.

Source: github.com/idavidrein/gpqa, commit 56686c06 (2024-09-30), MIT licence,
(c) 2022 I. David Rein. Copied verbatim:
  * load_examples         (baselines/utils.py)       read the CSV, random.seed(0),
                                                      shuffle [Incorrect 1-3, Correct] per row
  * base_prompt,
    zero_shot_prompt      (baselines/utils.py)
  * parse_sampled_answer  (baselines/run_baseline.py, AnswerPredictor)
  * correctness           (run_baseline.py main): LETTER_TO_INDEX[letter] == correct_index;
                          no letter found = wrong, still counted in the total

One addition, decided by the author (2026-11-08): when Ma's budget
forcing appends "Final Answer:", Qwen may answer with a bare letter
("Final Answer: B"), which the official patterns don't read. The addition runs
ONLY when the official parser finds nothing, so every answer the official
parser can read gets exactly the official result.

A second addition, decided by the user (2026-11-25): after "Final Answer:", Qwen
sometimes writes a boxed letter ("Final Answer: \\boxed{C}"), out of math habit.
It runs only when both the official parser and the bare-letter fallback find
nothing. Each grade records which parser found the letter.

GPQA's terms forbid revealing questions online: nothing here prints them.

Self-test (no model needed):  .venv\\Scripts\\python.exe scripts\\gpqa_grader.py --selftest
"""

import argparse
import random
import re
import sys
from collections import Counter, namedtuple
from pathlib import Path
from typing import List

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
GPQA_CSV = ROOT / "data" / "gpqa" / "gpqa_diamond.csv"
SHUFFLE_SEED = 0   # official default (run_baseline.py), decided by the author

# ============================== OFFICIAL (verbatim) ==============================

Example = namedtuple('Example', ['question', 'choice1', 'choice2', 'choice3', 'choice4', 'correct_index'])

LETTER_TO_INDEX = {'A': 0, 'B': 1, 'C': 2, 'D': 3}


def base_prompt(example: Example) -> str:
    """Creates a zero-shot prompt given a single example. Uses the prompt format from this paper on Scalable Oversight:
    https://arxiv.org/abs/2211.03540"""
    prompt = f"What is the correct answer to this question: {example.question}"
    prompt += f"\n\nChoices:\n(A) {example.choice1}\n(B) {example.choice2}\n(C) {example.choice3}\n(D) {example.choice4}"
    return prompt


def zero_shot_prompt(example: Example) -> str:
    """Creates a zero-shot prompt given a single example. Uses the prompt format from this paper on Scalable Oversight:
    https://arxiv.org/abs/2211.03540"""
    prompt = base_prompt(example)
    prompt += f"\n\nFormat your response as follows: \"The correct answer is (insert answer here)\""
    return prompt


def load_examples(path: str, seed: int) -> List[Example]:
    """Load questions from csv file and return a list of Example namedtuples."""
    question_df = pd.read_csv(path)
    random.seed(seed)

    def shuffle_choices_and_create_example(row) -> Example:
        list_choices = [row['Incorrect Answer 1'], row['Incorrect Answer 2'], row['Incorrect Answer 3'], row['Correct Answer']]
        random.shuffle(list_choices)
        example = Example(row.Question, list_choices[0], list_choices[1], list_choices[2], list_choices[3],
                          list_choices.index(row['Correct Answer']))
        return example

    return [shuffle_choices_and_create_example(row) for _, row in question_df.iterrows()]


def parse_sampled_answer(answer):
    patterns = [r'answer is \((.)\)', r'Answer: \((.)\)', r'answer: \((.)\)', r'answer \((.)\)', r'\((.)\)']
    for pattern in patterns:
        match = re.search(pattern, answer)
        if match and match.group(1) in LETTER_TO_INDEX:
            return match.group(1)
    return None

# ============================ end of OFFICIAL code ============================

# ADDITION (user decision): a bare letter after "Final Answer:", optionally
# in **bold**. Used only if parse_sampled_answer returns None.
FINAL_ANSWER_RE = re.compile(r'Final Answer:\s*\**\s*([ABCD])\b')
# SECOND ADDITION (user decision, 2026-11-25): a boxed letter after "Final Answer:",
# e.g. "Final Answer: \boxed{C}" or "$\boxed{(C)}$". Used only if both of the above fail.
FINAL_ANSWER_BOXED_RE = re.compile(r'Final Answer:\s*\**\s*\$*\s*\\boxed\{\s*\(?([ABCD])\)?\s*\}')


def extract_letter(answer_text: str):
    """Returns (letter or None, which parser found it:
    'official' / 'final_answer' / 'final_answer_boxed' / None).
    answer_text must include the appended "Final Answer:" when budget forcing was applied."""
    letter = parse_sampled_answer(answer_text)
    if letter is not None:
        return letter, "official"
    m = FINAL_ANSWER_RE.search(answer_text)
    if m:
        return m.group(1), "final_answer"
    m = FINAL_ANSWER_BOXED_RE.search(answer_text)
    if m:
        return m.group(1), "final_answer_boxed"
    return None, None


def grade(answer_text: str, example: Example) -> dict:
    letter, how = extract_letter(answer_text)
    if letter is None:
        return {"status": "unparseable", "passed": False, "extracted": None, "parser": None,
                "gold": "ABCD"[example.correct_index]}
    ok = LETTER_TO_INDEX[letter] == example.correct_index
    return {"status": "correct" if ok else "wrong", "passed": ok, "extracted": letter, "parser": how,
            "gold": "ABCD"[example.correct_index]}


def load() -> List[Example]:
    return load_examples(str(GPQA_CSV), SHUFFLE_SEED)


# ------------------------------------------------------------------ self-test

def _selftest():
    ex = load()
    print(f"GPQA-Diamond examples: {len(ex)} (expected 198)")
    print("correct letter after the official shuffle:",
          dict(sorted(Counter("ABCD"[e.correct_index] for e in ex).items())))
    again = load()
    print("shuffle repeats exactly on reload:", [e.correct_index for e in ex] == [e.correct_index for e in again])
    p = zero_shot_prompt(ex[0])
    print(f"prompt 0 is built: {len(p)} characters, ends with the official format line:",
          p.endswith('"The correct answer is (insert answer here)"'))

    fake = Example("q", "w", "x", "y", "z", 1)   # made-up example, correct = B
    cases = [
        ("The correct answer is (B)",                          "B", "official"),
        ("Some reasoning... The correct answer is (C)",        "C", "official"),
        ("Answer: (B)",                                        "B", "official"),
        ("Final Answer: (B)",                                  "B", "official"),   # official 'Answer: \(' matches
        ("Final Answer: B",                                    "B", "final_answer"),
        ("Final Answer: **D**",                                "D", "final_answer"),
        ("Final Answer: Because of symmetry",                  None, None),         # 'B' of 'Because' must not count
        ("Final Answer: \\boxed{C}",                           "C", "final_answer_boxed"),
        ("Final Answer: $\\boxed{(D)}$",                       "D", "official"),   # official '\((.)\)' matches first
        ("Final Answer: $\\boxed{A}$",                         "A", "final_answer_boxed"),
        ("\\boxed{C} without the Final Answer prefix",         None, None),         # only after "Final Answer:"
        ("I compare (A) and (B). The correct answer is (B)",   "B", "official"),   # first pattern wins
        ("I compare (A) and (B), so B.",                       "A", "official"),   # official fallback: first (X)
        ("no letter here",                                     None, None),
    ]
    bad = 0
    for text, want, want_how in cases:
        got, how = extract_letter(text)
        ok = (got, how) == (want, want_how)
        bad += not ok
        print(f"  [{'ok ' if ok else 'BAD'}] {text!r:<55} -> {got} ({how})")
    g = grade("The correct answer is (B)", fake)
    ok = g["status"] == "correct"
    bad += not ok
    print(f"  [{'ok ' if ok else 'BAD'}] grade on correct letter -> {g['status']}")
    print("\nSELF-TEST", "PASSED" if bad == 0 else f"FAILED ({bad})")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    sys.exit(_selftest() if a.selftest else ap.print_help())
