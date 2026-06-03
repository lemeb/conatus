"""A browser-driven Hacker News read using the generic browsing toolkit.

The agent drives a real browser to the Hacker News front page and then extracts
the story titles deterministically: it grabs the rendered page HTML, selects the
story-title links with a CSS selector, and reads their text. No per-site code --
just the generic browsing bundle plus the HTML actions.

    uv run python examples/browser/hn.py
"""
# The @task body is intentionally empty: the agent supplies the implementation
# at run time from the docstring instructions.
# pyright: reportReturnType=false
# mypy: disable-error-code="empty-body"

from conatus import task, visible_browsing_actions
from conatus.actions.preloaded.html_actions import (
    get_text_from_list,
    html_select,
)


@task(
    actions=visible_browsing_actions + html_select + get_text_from_list,
    config={"preferred_model": "openai:gpt-5.5", "max_turns": 10},
)
def top_hacker_news_stories() -> list[str]:
    """List the current Hacker News front-page story titles.

    Steps:
        1. Open a browser and go to https://news.ycombinator.com/. It is a
           single page -- no navigation needed. `inspect_at(x, y)` can tell you
           what element is at a point if you want to confirm a selector.
        2. EXTRACT DETERMINISTICALLY so the recipe re-scrapes: call
           `browser_page_html` to get the page HTML, then `html_select` with a
           CSS selector matching the story-title links (the front-page story
           rows), then `get_text_from_list` to read their text.
        3. `terminate` by passing the resulting list VARIABLE -- never retype
           the stories as a literal list.
    """


if __name__ == "__main__":
    preview_count = 10
    stories = top_hacker_news_stories()
    print(f"\n=== Hacker News front page ({len(stories)} stories) ===")
    for s in stories[:preview_count]:
        print(f"  {s}")
    extra = len(stories) - preview_count
    print(f"  ... ({extra} more)" if extra > 0 else "")

    run = top_hacker_news_stories.task_runs[-1]
    if run.recipe is not None:
        print("\n=== the recipe the agent authored (runs with NO model) ===")
        print(run.recipe.to_code(top_hacker_news_stories.definition))
