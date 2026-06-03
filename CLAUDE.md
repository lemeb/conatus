# CLAUDE.md

Guidance for AI assistants (and humans) working in this repo.

> This file is intentionally small and focused. Deeper architecture orientation
> may live in a separate doc; keep this one to durable, workflow-level rules.

## Running tasks & capturing logs

Agent/task runs print to **stdout via a `StreamHandler`** — nothing is persisted
to disk by default. The `runs/` directory is gitignored and is **not** populated
by ordinary task runs, so once a terminal scrolls, a run's output is gone.

**Always tee output to a file when a run's result might matter later** (cost
investigations, flaky behavior, demo captures):

```bash
# Verbose trace + persisted log
CTUS_LOG_LEVEL=DEBUG uv run python examples/edgar/list_filings.py 2>&1 \
  | tee "runs/$(date +%Y%m%d-%H%M%S).log"
```

- Verbosity is controlled by the **`CTUS_LOG_LEVEL`** env var (`DEBUG` | `INFO`
  | …; default `INFO`). `DEBUG` adds which-interface / which-action /
  browser-stability trace.
- `runs/` is gitignored, so tee-ing logs there is safe (won't pollute git).

### Important limitation: token usage is NOT logged

> **TODO** (CTUS-78): break out `reasoning_tokens` in `CompletionUsage` and emit
> per-call token counts at `DEBUG`, so cost forensics no longer require the
> OpenAI dashboard.

At **any** log level, the library logs only the final `Cost of the task: <usd>`
(INFO). It does **not** log per-call token counts, and `CompletionUsage`
(`conatus/models/inputs_outputs/usage.py`) only tracks `prompt_tokens` +
`completion_tokens` — **reasoning tokens are folded into `completion_tokens`**
and never broken out.

So for **cost/token forensics** (e.g. "why did this run cost $X?"), verbose logs
are not enough. Use one of:

1. **The OpenAI dashboard** (`platform.openai.com` → Usage / Logs) —
   authoritative per-request token counts, including the reasoning-token
   breakdown, by timestamp. This is the ground truth.
2. **Instrument the run** — capture the `CompletionUsage` / `RunData` objects in
   code and dump them, if you need the numbers programmatically.

Reasoning models (o-series) bill hidden reasoning tokens at the **completion**
rate (e.g. `o3` = $40/1M completion), so a run's cost can be dominated by tokens
that never appear in the visible output. Estimating from the price table
(`conatus/models/prices.py`) gives a consistent ballpark, but only the dashboard
gives the real split.

## Model selection

- Pin a model per task with `config={"preferred_model": "openai:<id>"}`. It is
  checked first and short-circuits the default model-type selection (so it
  overrides both planning and execution phases).
- `get_model_from_name` validates only the **provider prefix** (`openai:` /
  `anthropic:` / `google:`), so any `openai:<id>` string works — including
  models newer than the `ModelName` literal. The API validates the name at
  request time.
- A model missing from `conatus/models/prices.py` runs fine but reports a cost
  **sentinel** (e.g. `-27.0`) because the price table can't price it.
