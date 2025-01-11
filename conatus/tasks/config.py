"""Configuration for tasks."""

import sys

if sys.version_info >= (3, 11):
    from typing import NotRequired
else:
    from typing_extensions import (
        NotRequired,  # pyright: ignore[reportUnreachable]
    )

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )


from conatus.models.names import ModelName, ProviderName

DEFAULT_MAX_VAR_REPR_LEN = 300
"""The default maximum length of the string representation of a variable."""


class TaskConfig(TypedDict, total=False):
    """The configuration for a task."""

    max_var_repr_len: NotRequired[int | None]
    """The maximum length of the string representation of a variable.

    This is used to limit the length of the string representation of a variable
    in the agent's output.

    Possible values are:

    - `None`: No limit (dangerous, can make your AI bill explode).
    - `0`: None.
    - `> 0`: The maximum length of the string representation of a variable.

    We provide a [`DEFAULT_MAX_VAR_REPR_LEN`
    ][conatus.tasks.config.DEFAULT_MAX_VAR_REPR_LEN] constant that subclasses
    can use as a default value.
    """

    preferred_provider: NotRequired[ProviderName | str]
    """The preferred AI provider to use, if any.

    !!! info "You do NOT have to use this attribute"

        [`Task`][conatus.tasks.default.Task] and preloaded tasks never require
        this attribute, but figure it out on their own. This is purely meant
        for the user to specify which provider they want to use.

    Possible values are:

    - `"openai"`: OpenAI.

    In general, [`BaseTask`][conatus.tasks.base.BaseTask] and [`BaseAgent`
    ][conatus.agents.base.BaseAgent] implementations should strive to honor
    this attribute when deciding which provider to use, but it is not required.
    """

    preferred_model: NotRequired[ModelName | str]
    """The default model to use, if any.

    !!! info "You do NOT have to use this attribute"

        [`Task`][conatus.tasks.default.Task] and preloaded tasks never require
        this attribute, but figure it out on their own.

    This attribute is offered to the user so that they have the option to
    specify specifically which model they want to use. This is useful when,
    for instance, a new model is released and the user wants to use it.

    In general, [`BaseTask`][conatus.tasks.base.BaseTask] and [`BaseAgent`
    ][conatus.agents.base.BaseAgent] implementations should strive to honor
    this attribute when deciding which model to use, but it is not required.

    The ideal format is a string that can be parsed by the [`ModelName`
    ][conatus.models.names.ModelName] type, which is something like
    `"openai:gpt-4o"`.
    """


DEFAULT_TASK_CONFIG: TaskConfig = {
    "max_var_repr_len": DEFAULT_MAX_VAR_REPR_LEN,
    "preferred_provider": "openai",
    "preferred_model": "openai:gpt-4o",
}
"""The default task configuration.

This can be used to generate a complete task configuration from a user-provided
one, like this:

```python
from conatus.tasks.config import DEFAULT_TASK_CONFIG, TaskConfig

user_provided_config: TaskConfig = {"preferred_model": "gpt-4o"}

config = DEFAULT_TASK_CONFIG | user_provided_config

config.get("preferred_model")
# "gpt-4o" (user provided value)

config.get("max_var_repr_len")
# 300 (default value)
```

# Attention, danger!

In order to prevent mayhem, you want to perform this operation as late
as possible.

Creating this new dictionary will remove any information about which arguments
were originally passed to the constructor and are meant to be overridden by the
user. This new dictionary, in essence, is communicating that the user wants to
set a value for every attribute.

Imagine, for instance, that you have designed an agent that relies on one
specific AI model. If the user passes a `preferred_model` value to the
constructor, it communicates that your agent should use that model. But if the
string you gets also happens to be the default value, how do you know if you
need to override your agent's default value?
"""
