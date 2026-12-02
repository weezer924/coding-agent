# Nanocode Coding Agent with Different Models

My own build of a minimal coding agent, Here is the introduce for each files:

| File | Owns | Knows nothing about |
|---|---|---|
| `agent.py` | the conversation list and the loop; plan/act mode (filters the tool menu by `plan_safe`); compaction when `last_input_tokens` nears `context_limit` | HTTP, file I/O |
| `brain.py` | one class per LLM provider, normalised to a `Thought`; reports `last_input_tokens` and its `context_limit` | history, tools' internals, mode |
| `tools.py` | read/write/edit/list/search/run_command/save_memory/write_plan, the JSON Schema the model sees, and each tool's `plan_safe` flag | the model, the loop |
| `memory.py` | `Memory`: one markdown file read at startup, injected as system prompt, overwritten by `save_memory`; `ToolContext`: the bag handed to every tool | the model, the loop, HTTP |
| `main.py` | the Read-Eval-Print Loop(REPL) and wiring | everything else |

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # then put ANTHROPIC_API_KEY (and SARASHINA_API_KEY) in .env
```

## Run

```bash
.venv/bin/python main.py
```

Commands inside the Read-Eval-Print Loop: `/q` quits, `/switch` toggles between the brains in
`BRAINS` while keeping the conversation.

## Test

```bash
.venv/bin/pytest -q
```

`tests/test_main.py` It uses a `FakeBrain`, so no API key is needed. 
`scripts/probe_anthropic.py` and `scripts/probe_sarashina.py` are manual probes that hit the real APIs; 

## Test result

### ch05: read + write (Sarashina)

Prompt: `read tools.py and write a new file hello.text with "hello from sarashina"`

```sh
> read tools.py and write a new file hello.text with "hello from sarashina"
8 ['read_file']
  → Writing hello.text
10 ['write_file']

The file **`hello.text`** has been created with the content:

"hello from sarashina"
```

### ch07 + ch09: plan mode, then act mode with run_command (Claude)

Setup: a scratch folder with a broken `calc.py` (`add` subtracts, `average([])` divides by zero) and a `test_calc.py` that expects the right behaviour. Run from inside that folder so `run_command` and the file tools see it:

```sh
cd /path/to/scratch-task
source /path/to/mine/.venv/bin/activate
PYTHONPATH=/path/to/mine python /path/to/mine/main.py
```

Plan mode (default). The model has no `write_file`, `edit_file` or `run_command` on its menu, so it reads, writes `PLAN.md`, and stops:

```sh
[claude:plan] > The tests in test_calc.py fail. Fix calc.py so that pytest -q passes.
  → Writing PLAN

I found two bugs in `calc.py` and saved a plan to fix them. I haven't changed any files yet, because I'm in read-only plan mode.

- **`add`:** it returns `a - b`, so `test_add` fails. The fix is to return `a + b`.
- **`average`:** an empty list raises `ZeroDivisionError`, but `test_average_empty` expects `0`.

Switch to ACT mode (`/mode act`) and I'll make both edits and run `pytest -q` to confirm.
```

Act mode. Same prompt. The model runs the tests, reads the failure, edits, re-runs, and only then reports. One turn, three tool calls, no human in the middle:

```sh
[claude:plan] > /mode act
Switched to ACT MODE

[claude:act] > The tests in test_calc.py fail. Fix calc.py so that pytest -q passes. Run the tests to confirm.
  → Running: pytest -q 2>&1 | head -50
  → Writing calc.py
  → Running: pytest -q

I fixed two bugs in `calc.py`, and `pytest -q` now passes (2 passed).

- **`add`:** it returned `a - b`, so I changed it to `a + b`.
- **`average`:** it raised `ZeroDivisionError` on an empty list. It now returns `0` for an empty list.
```

Note the first command: the model added `| head -50` on its own, because the `run_command` description says output is truncated at 5000 characters.

## Eval

Two kinds of measurement, for two different questions.

| | `tests/` (pytest) | `eval/` (benchmark) |
|---|---|---|
| Question | Is my code correct? | Is the agent good at coding tasks? |
| Model | `FakeBrain`, no network | Real Claude / Sarashina |
| Output | pass / fail | a score table |
| Cost | 0.1 s | seconds to minutes per task, API tokens |

### Offline eval

One directory per task under `eval/tasks/`:

```
eval/tasks/01_fix_bug/
  calc.py            starting code (buggy)
  task.md            the prompt the agent gets
  hidden_tests/      the answer key; the agent never sees it
```

`eval/run.py` is a tiny SWE-bench-style harness. For each task and brain it copies the task
to a temp dir **without** `hidden_tests/`, runs an act-mode `Agent` on `task.md`, then copies
the hidden tests in and runs `pytest`. Each run records:

- `pass`: did the hidden tests pass
- `calls`: how many tool calls the agent made (shorter path = fewer wrong turns)
- `tokens`: input + output tokens summed over every API call (what the task costs)
- `sec`: wall time

```bash
PYTHONPATH=. python eval/run.py            # both brains
PYTHONPATH=. python eval/run.py claude     # one brain
```

Results are saved to `eval/results/<timestamp>.json` so a prompt or model change can be
compared against the previous run.

| task | brain | pass | calls | tokens | sec |
|---|---|---|---|---|---|
| 01_fix_bug | claude | True | 7 | 12066 | 9.1 |
| 01_fix_bug | sarashina | True | 12 | 22020 | 32.7 |
| 02_add_function | claude | True | 4 | 6404 | 6.0 |
| 02_add_function | sarashina | True | 3 | 4387 | 8.6 |
| 03_change_api | claude | True | 11 | 15804 | 9.1 |
| 03_change_api | sarashina | True | 16 | 37966 | 48.1 |
| 04_from_scratch | claude | True | 5 | 9747 | 7.9 |
| 04_from_scratch | sarashina | True | 10 | 23726 | 54.6 |
| 05_vague | claude | True | 7 | 13094 | 9.3 |
| 05_vague | sarashina | True | 4 | 5826 | 10.1 |

What each task checks:

| task | type | what it checks |
|---|---|---|
| 01_fix_bug | fix a bug | find and fix wrong behaviour in one file |
| 02_add_function | add a function | put the new function in the right one of two files |
| 03_change_api | change a signature | update the callers too, and keep the old calls working |
| 04_from_scratch | empty folder | build and check a module with nothing to copy from |
| 05_vague | vague request | follow the naming and return conventions already in the code |

Both brains pass all 5 (one run each), so the pass rate does not separate them; the cost
columns do. Sarashina uses 2 to 2.5 times the tokens on 01, 03 and 04, and fewer on 02 and 05.

Not built, but how it would connect: the official SWE-bench harness takes a JSONL of
`instance_id` + `model_patch`. A driver would clone each instance, run this `Agent` on
`problem_statement` with cwd in the clone, and collect `git diff` as the patch.

### Online eval (design only)

Hidden tests answer "does it run"; only users answer "is it good code". Nanocode has no
users, so this is the design, not code. Three layers, from fast-and-noisy to slow-and-true:

| Layer | Signal | Where it comes from |
|---|---|---|
| At task end | completion rate, tokens, tool calls, tool error rate | the agent's own log, same fields as `eval/run.py` |
| Minutes later | **acceptance rate** (user keeps the change), re-edit ratio, retry rate | `git diff` hash at task end vs. the user's next commit |
| Days later | revert rate, bugs traced back to agent commits | git history, agent commits tagged with a `Co-authored-by` trailer |

The collection point is git, not the agent: users vote with what they commit.

Comparing versions: every log line carries a version (prompt, model, tool descriptions).
Small user base: before/after plus a weekly hand review of 10 random transcripts.
Large user base: A/B by session, primary metric acceptance rate, guardrails token cost
and revert rate.

The loop back: tasks that users reverted or heavily re-edited become new entries in
`eval/tasks/`, with the user's final version as the basis for the hidden tests. Offline
passes that fail online mean the hidden tests are too loose. The two sides calibrate each other.

## Develop log

| Develop Step | State | What it added | What I Did |
|---|---|---|---|
| 01 | done | REPL: read, eval, print, loop | The outer loop never changes; every later chapter only changes `handle_input`. |
| 02 | done | One raw `requests.post` to Claude, one to Sarashina | `content` is a list of typed blocks. `stop_reason` drives the loop later. Two providers, two JSON shapes. |
| 03 | done | `Brain.think(conversation) -> Thought`, `Agent.conversation` | The API is stateless; the list in `Agent` is the only memory. A failed call must pop the user turn or the next call breaks. The model can return a `thinking` block first, so never index `content[0]`. |
| 04 | done | `Brain` base class, `BRAINS` registry, `/switch` | History is provider-neutral; only the brain converts. Roles are `user` / `assistant`, nothing else. |
| 05 | done | `ReadFile`, `WriteFile`, tool schemas, the agentic loop | Tool use is a protocol: send schemas, get back a structured call, run it, return a `tool_result` block. Assistant turns must be stored as raw blocks so ids line up. Tools return strings, never raise. Cap the loop. |
| 06 | done | `Memory` file, `ToolContext`, `SaveMemory` tool; memory goes into the system prompt | Memory is not inside the model: a file is read at startup and injected as the system prompt every call, and the model gets one tool to overwrite that file. Cross-session recall works only because the text is re-fed each time. `ToolContext` is a bag passed as the first argument to every tool so internal objects (memory) travel separately from the model's args |
| 07 | done | Plan mode: a read-only mode that blocks `write_file` until the user approves | Safety by menu, not by prompt: in plan mode the agent removes `write_file` from the tool list sent to the model and adds a `write_plan` tool, so the model physically cannot write code; `/mode act` restores the full menu. |
| 08 | done | Codebase context: `ListFiles`, `SearchCodebase`; context-window tracking via `usage.input_tokens` against a per-model limit, compaction when near the limit | `list_files` and `search_codebase` let the model find files itself; `last_input_tokens` from the API usage block is checked against `context_limit` and at 75% the history is summarized into one user message |
| 09 | done | `RunCommand` tool: run tests, feed stdout/stderr back into the loop | `run_command` returns STDOUT, STDERR and exit code (30s timeout, 5000-char truncation) so the model can run `pytest`, read the failure and fix it in one turn; `edit_file` replaces one exact match instead of rewriting the whole file; plan mode hides tools by a `plan_safe` flag; a failed compaction is caught and the turn continues. Live check: broken `calc.py` fixed and verified in 3 tool calls. |
| 10 | done | Eval: `eval/run.py` runs the agent on tasks with hidden tests and records pass, tool calls, tokens, time; online eval written as a design | Offline eval is a mini SWE-bench harness: copy the task without the answer key, run the agent, grade with the hidden tests. Pass rate alone can't separate two brains that both pass, so cost columns matter. Online eval collects from git, not from the agent: acceptance, re-edit and revert rates, with failed cases flowing back into the offline task set. |

## License

MIT. The test files reference under
[optimalone/build-your-own-coding-agent](https://github.com/optimalone/build-your-own-coding-agent),
Copyright (c) 2025 Owen Ou, MIT License. The full text is in [LICENSE](LICENSE)
and applies to this repository as well.
