# Live dashboard

A local browser page for watching Qwen work through a dataset as it happens:
the current question, Qwen's thinking and answer appearing token by token, the
result of each question, a running scoreboard, and GPU memory.

The dashboard runs the model **never**. It only reads files that the runner
(built next) writes, and it polls `nvidia-smi` for the GPU panel.

## Start it

```
.venv\Scripts\python.exe dashboard\server.py
```

Then open http://127.0.0.1:8765 in your browser. It only listens on your own
machine (127.0.0.1), so nobody else on the network can open it. Stop it with
Ctrl+C.

It needs no extra packages. The only thing it loads from the internet is the
KaTeX library, which draws math formulas nicely. Without internet, formulas
show as plain LaTeX text.

## Test it without the model

```
.venv\Scripts\python.exe dashboard\demo.py
```

This writes a fake run to `runs\_demo-math500\`, and with `--gpqa` a fake
GPQA run to test the hiding. Demo text is generated nonsense: every demo run
is marked DEMO on the page and is never real data. Delete the demo runs with
`dashboard\demo.py --clean`.

## GPQA privacy

GPQA's terms forbid revealing its questions online, and screenshots go into
slides. For any run whose dataset is `gpqa`:

- The server removes the question text before sending it to the page, so it
  never reaches the browser.
- Qwen's thinking and answer are blurred by default, because the thinking
  often restates the question. A Reveal button unblurs them for you; don't
  screenshot while revealed.

## File format the runner writes (the contract)

Each run gets its own folder: `runs\<run_id>\`.

### `events.jsonl`: one JSON object per line, in order

| `type` | Fields | When |
|---|---|---|
| `run_start` | `run_id`, `dataset`, `precision` (e.g. `Q8_0`), `mode` (`Off`/`NoThinking`/`Limited`/`Extended`), `n_questions`, `settings` (object: budget, sampling, penalty, seed...), `demo` (true only for demo runs), `ts` | Once, first line |
| `question_start` | `idx` (0-based position in this run), `qid` (dataset's own id), `question_text`, `meta` (object, e.g. `{"level": 3, "subject": "Algebra"}`), `ts` | Before each question |
| `question_end` | `idx`, `status` (`correct`/`wrong`/`unparseable`), `extracted`, `gold`, `thinking_tokens`, `answer_tokens`, `total_tokens`, `truncated` (bool), `wall_s`, `tok_per_s`, `peak_vram_mib`, `thinking_text`, `answer_text`, `ts` | After each question |
| `run_end` | `ts` | Once, last line |

### `live\q<idx>.jsonl`: the token stream for question `idx`

One line per streamed piece of text, in order:

- `{"p": "thinking", "t": "..."}` for text inside the thinking block
- `{"p": "answer", "t": "..."}` for text of the final answer
- `{"cut": true, "at_tokens": N, "appended": "</think>\n\nFinal Answer:"}`
  when the budget stops thinking (Ma's budget forcing). Shown as a marker.

Live token counts on the page count streamed pieces. The exact counts come
from `question_end`, which the runner takes from llama-server.

The dashboard also reads runs that have already finished, so you can replay
them. If a `live\` file was deleted, the page falls back to the full text
stored in `question_end`.
