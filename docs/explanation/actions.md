# Actions <!-- 🪫 -->

## tl;dr <!-- 🪫 -->

[`Action`][conatus.actions.action.Action]s are at the core of Conatus. They are
essentially functions that are exposed to an AI to execute a [`Task`
][conatus.tasks.default.Task].

At its most basic level, an [`Action`][conatus.actions.action.Action] is a
function that is decorated with the
[`@action`][conatus.actions.decorators.action] decorator. While that function is
transformed into an `Action`, it is still possible to call it as a function:

```python
from conatus import action

@action
def get_square_root(x: int) -> int:
    return x ** 0.5

# This will work like a function!
assert get_square_root(4) == 2
```
