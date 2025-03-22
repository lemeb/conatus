# Starter packs 📦📦📦

These are curated collections of [`Action`][conatus.actions.action.Action]s
that you can use to build [`Task`][conatus.tasks.default.Task]s. You can pass
them in the [`Task`][conatus.tasks.default.Task] constructor like any other
[`Action`][conatus.actions.action.Action]:

```python
from conatus import Browser, action

# Let's define a simple action
@action
def print_page_title(browser: Browser) -> None:
    print(browser.page.title)

# Now let's import a starter pack
from conatus import browsing_actions, Task

task = Task(
    description="Go to Google and print the page title",
    name="get_google_title",
    # You can pass both a starter pack and a single action
    actions=[browsing_actions, print_page_title],
)

# And now we check that we have more than, say, 4 actions
assert len(task.actions) > 4
```

## Browsing starter packs

::: conatus.actions.starter_packs.browsing_actions
    options:
        show_root_full_path: false

::: conatus.actions.starter_packs.visible_browsing_actions
    options:
        show_root_full_path: false
