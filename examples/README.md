# conatus examples

Runnable examples that show what conatus is for: an agent **authors** a typed,
by-reference workflow once, and conatus compiles that single run into plain,
standalone Python that re-runs **deterministically, with no model in the loop**.
The model is a one-time authoring cost, not a per-execution one.

Each example is a small package you can run directly, e.g.:

```bash
uv run python -m examples.edgar.list_filings
```

## `edgar/` — typed by-reference scraping + record→replay

Scrapes SEC EDGAR (a real regulatory site, no API contract) into **typed domain
objects** (`HTML`, `list[Filing]`) that flow between steps by reference rather
than as JSON blobs.

| File | Shows |
|---|---|
| `edgar.py` | Typed `@action`s and the `Filing` record (the building blocks). |
| `list_filings.py` | **Task A** — list a company's filings as typed records, passed by reference. |
| `resolve_document.py` | **Task B** — resolve the primary document of a filing *by node*. |
| `pipeline.py` | Compose Task A + Task B with ordinary Python — no orchestration layer. |
| `replay_demo.py` | **The centerpiece**: record once, replay forever. Free default path runs the checked-in recipe with zero LLM calls; `--live` re-authors it end to end. |
| `example_recipe.py` | A real `Recipe.to_code` output — the compiled, model-free recipe. |

## `github_radar/` — self-healing by regeneration

| File | Shows |
|---|---|
| `gh.py` | Typed GitHub release actions + the `Release` record. |
| `self_heal_regenerate.py` | A compiled recipe runs free until the site changes and it breaks; the agent is then automatically re-triggered to **re-author** the recipe — back to deterministic. |

## `browser/` — reaching what plain HTTP can't

| File | Shows |
|---|---|
| `hn.py` | A browser-driven read of Hacker News using the generic browser + HTML toolkit (`browser_page_html`, `html_select`, `get_text_from_list`, `inspect_at`) — no per-site code. The agent picks the selector; the recipe re-scrapes deterministically. |

> The `--live` and agent-authoring paths need an `OPENAI_API_KEY` and spend a
> small amount on tokens. The default `replay_demo.py` path needs neither.

> **TODO** (CTUS-77): these examples are intentionally minimal but could be
> simpler and clearer still.
