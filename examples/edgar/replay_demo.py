"""Record once, replay forever — the conatus centerpiece.

An agent authors a typed, by-reference SOP **once**. conatus compiles that
single run into a plain, standalone Python function (`Recipe.to_code`). From
then on the function runs **deterministically, with zero LLM calls** — the
model is a one-time *authoring* cost, not a per-execution one.

There are two paths:

  • DEFAULT (free, no API key needed) — import the already-generated recipe
    `examples/edgar/example_recipe.py` and run it against a live SEC EDGAR
    page. No model is loaded; no token is spent. The SOP just runs.

        uv run python examples/edgar/replay_demo.py

  • --live (costs ~$0.30, opt-in) — actually run Task B
    (`resolve_document.py`) so the agent re-authors the SOP, then locate the
    freshly written `runs/<ts>/out/recipe.py` and execute *that* generated
    function standalone. This shows the full record→replay loop end to end,
    but it spends money and needs OPENAI_API_KEY, so it is strictly opt-in.

        uv run python examples/edgar/replay_demo.py --live
"""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path
from typing import TYPE_CHECKING, cast

from examples.edgar.example_recipe import primary_document as replay_recipe
from examples.edgar.resolve_document import primary_document as task_b

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

# Apple's latest 10-K filing index page (same fixture Task B uses).
LATEST_10K_INDEX = (
    "https://www.sec.gov/Archives/edgar/data/320193/"
    "000032019325000079/0000320193-25-000079-index.htm"
)

# Where conatus writes a recipe for every task run: cwd / runs / <ts> / out.
RUNS_DIR = Path.cwd() / "runs"


def _absolute(doc: object) -> str:
    """Make an EDGAR-relative href absolute, for a clickable line of output.

    Returns:
        The href as an absolute ``https://www.sec.gov`` URL when it is
        EDGAR-relative, otherwise the value unchanged.
    """
    text = str(doc)
    return f"https://www.sec.gov{text}" if text.startswith("/") else text


def replay_checked_in_recipe() -> Sequence[object]:
    """Run the checked-in, agent-authored recipe — no LLM (default path).

    `example_recipe.py` is the real `Recipe.to_code` output from one run of
    Task B (`ruff format` only — no logic edits). Importing and calling it does
    a plain HTTP fetch + HTML parse. No model, no API key, no tokens.

    Returns:
        The primary-document href(s) for the latest 10-K, as returned by the
        checked-in recipe.
    """
    print("=" * 72)
    print("REPLAY  ·  running the agent-authored SOP with ZERO LLM calls")
    print("=" * 72)
    print()
    print("Source : examples/edgar/example_recipe.py")
    print("         (real `Recipe.to_code` output from one Task B run,")
    print("          ruff-formatted — see the module docstring)")
    print(f"Input  : {LATEST_10K_INDEX}")
    print()
    print("This Python was authored ONCE by an agent and now runs")
    print("deterministically, forever, with no model in the loop. The only")
    print("cost the LLM ever incurred was authoring it; every execution after")
    print("that — including this one — is free, repeatable, and auditable.")
    print()

    result = cast("Sequence[object]", replay_recipe(LATEST_10K_INDEX))

    print("Primary document of Apple's latest 10-K:")
    for doc in result:
        print(f"  {_absolute(doc)}")
    print()
    print("No OPENAI_API_KEY was used. Run again — you get the same answer.")
    return result


def _newest_recipe() -> Path | None:
    """Return the most recent `runs/<ts>/out/recipe.py`, or None.

    Run folders are timestamped `YYYYMMDDHHMMSS`, so lexical max == newest.

    Returns:
        The path to the newest generated recipe, or ``None`` if no run folder
        exists yet.
    """
    if not RUNS_DIR.exists():
        return None
    recipes = sorted(RUNS_DIR.glob("*/out/recipe.py"))
    return recipes[-1] if recipes else None


def _load_function(recipe_path: Path, func_name: str) -> Callable[..., object]:
    """Import a generated recipe file and hand back its top-level function.

    Returns:
        The top-level function named ``func_name`` from the imported recipe.

    Raises:
        RuntimeError: If a module spec cannot be loaded from ``recipe_path``.
    """
    spec = importlib.util.spec_from_file_location(
        "generated_recipe", recipe_path
    )
    if spec is None or spec.loader is None:
        msg = f"could not load a module spec from {recipe_path}"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return cast("Callable[..., object]", getattr(module, func_name))


def record_then_replay() -> Sequence[object]:
    """Re-author the SOP via the agent, then replay the result (`--live`).

    Costs ~$0.30 and needs OPENAI_API_KEY. We:
      1. run Task B (the @task) — the agent authors the by-reference SOP and
         conatus writes it to `runs/<ts>/out/recipe.py`;
      2. find that freshly generated file;
      3. import and call its `primary_document` function STANDALONE (no agent,
         no model) to prove the generated code runs on its own.

    Returns:
        The primary-document href(s) produced by the freshly generated recipe,
        or an empty list if no recipe was written.
    """
    print("=" * 72)
    print("RECORD  ·  running Task B so the agent re-authors the SOP (~$0.30)")
    print("=" * 72)
    print()
    print("Running the @task — this is the one and only LLM spend...")
    agent_result = task_b(LATEST_10K_INDEX)
    print(f"Agent returned: {agent_result}")
    print()

    recipe_path = _newest_recipe()
    if recipe_path is None:
        print("No recipe was written under runs/. Nothing to replay.")
        return []

    print("=" * 72)
    print("REPLAY  ·  executing the freshly generated recipe with ZERO LLM")
    print("=" * 72)
    print()
    print(f"Generated file : {recipe_path}")
    print()
    print("This file was written by `Recipe.to_code` during the run above —")
    print("clean, standalone Python (`ruff format` aside). We run it")
    print("directly, with no agent and no model in the loop.")
    print()

    fn = _load_function(recipe_path, "primary_document")
    result: object = fn(LATEST_10K_INDEX)

    # Defensive: older codegen returned `(result, True)`; current codegen
    # returns just the result. Normalize either shape for display.
    raw: object = (
        cast("tuple[object, ...]", result)[0]
        if isinstance(result, tuple)
        else result
    )
    docs: list[object] = (
        list(cast("list[object] | tuple[object, ...]", raw))
        if isinstance(raw, (list, tuple))
        else [raw]
    )
    print("Primary document (from the standalone generated recipe):")
    for doc in docs:
        print(f"  {_absolute(doc)}")
    return docs


def main() -> None:
    """Parse args and run the free default path, or the opt-in `--live` path."""
    parser = argparse.ArgumentParser(
        description=(
            "Demonstrate conatus's record-once / replay-forever property. "
            "Default path is free and runs the checked-in recipe with no LLM."
        )
    )
    _ = parser.add_argument(
        "--live",
        action="store_true",
        help=(
            "Re-author the SOP by running Task B (costs ~$0.30, needs "
            "OPENAI_API_KEY), then replay the freshly generated recipe. "
            "Opt-in: the default path spends nothing."
        ),
    )
    args = parser.parse_args()

    if cast("bool", args.live):
        _ = record_then_replay()
    else:
        _ = replay_checked_in_recipe()
        print()
        print("Tip: `--live` re-authors the SOP via the agent (~$0.30) and")
        print("     replays the raw generated recipe end to end.")


if __name__ == "__main__":
    main()
