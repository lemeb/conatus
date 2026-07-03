"""Configuration for tasks."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import TYPE_CHECKING

from conatus_common.common_constants import (
    DEFAULT_MAX_RESULT_REPR_LEN,
    DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE,
)

if sys.version_info >= (3, 11):
    from typing import NotRequired
else:  # pragma: no cover
    from typing_extensions import (
        NotRequired,  # pyright: ignore[reportUnreachable]
    )

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )

if TYPE_CHECKING:
    from conatus_common._types import ParamType
    from conatus_llm.base import BaseAIModel
    from conatus_llm.names import ModelName, ProviderName


class TaskConfig(TypedDict, total=False):
    """The configuration for a task, as passed by the user.

    This is a dictionary that can be passed to the [`Task`
    ][conatus_core.tasks.default.Task] constructor:

    ```python
    from conatus_core.tasks.default import Task

    task = Task(
        description="Actually, I don't want to do a task today.",
        name="no_task_for_you",
        config={
            "preferred_model": "openai:gpt-o1",
        }
    )
    ```

    Internally, this dictionary is consolidated with the default values,
    and the result is stored in the [`ConsolidatedTaskConfig`
    ][conatus_core.tasks.config.ConsolidatedTaskConfig] class. If you want to
    write
    your own [`Task`][conatus_core.tasks.default.Task] subclass, it is with
    __that__
    class that you will be dealing instead.
    """

    max_var_repr_len: NotRequired[int | None]
    """The maximum length of the string representation of a variable.

    This is used to limit the length of the string representation of a variable
    in the agent's output. Think of this as a way to prevent your AI bill from
    exploding. This is particularly useful when you're dealing with variables
    with verbose string representations, like lists or dictionaries.

    Possible values are:

    - `None`: No limit (dangerous!).
    - `0`: None, the variable will be represented as `...`.
    - `> 0`: Length of the string representation of the variable.

    If not passed, defaults to [`ConsolidatedTaskConfig.max_var_repr_len`
    ][conatus_core.tasks.config.ConsolidatedTaskConfig.max_var_repr_len], which
    is 300.
    """

    max_result_repr_len: NotRequired[int | None]
    """The maximum length of the string representation of a result.

    It differs from [`TaskConfig.max_var_repr_len`
    ][conatus_core.tasks.config.TaskConfig.max_var_repr_len] in a subtle but
    important way:

    *
    [`max_var_repr_len`][conatus_core.tasks.config.TaskConfig.max_var_repr_len]
    is
       all about ensuring that the quick repr of each variable in the state does
       not amount to a very lengthy text. In other words, it is designed for
       repetitive use in the conversation.

    * [`max_result_repr_len`
      ][conatus_core.tasks.config.TaskConfig.max_result_repr_len]
      focuses on communicating the result of a tool call. In general, such
      tool responses will only focus on one or two results at a time, allowing
      it to be much longer than the quick repr of a variable.
    """

    preferred_provider: NotRequired[ProviderName | str]
    """The preferred AI provider to use, if any.

    !!! info "You do NOT have to use this attribute"

        [`Task`][conatus_core.tasks.default.Task] and preloaded tasks never
        require
        this attribute, but figure it out on their own. This is purely meant
        for the user to specify which provider they want to use.

    Possible values are:

    - `"openai"`: OpenAI.

    In general, [`BaseTask`][conatus_core.tasks.base.BaseTask] and [`BaseAgent`
    ][conatus_core.agents.base.BaseAgent] implementations should strive to honor
    this attribute when deciding which provider to use, but it is not required.

    If not passed, defaults to [`ConsolidatedTaskConfig.preferred_provider`
    ][conatus_core.tasks.config.ConsolidatedTaskConfig.preferred_provider],
    which
    is `"openai"`.
    """

    preferred_model: NotRequired[BaseAIModel | ModelName | str]
    """The default model to use, if any.

    !!! info "You do NOT have to use this attribute"

        [`Task`][conatus_core.tasks.default.Task] and preloaded tasks never
        require
        this attribute, but figure it out on their own.

    This attribute is offered to the user so that they have the option to
    specify specifically which model they want to use. This is useful when,
    for instance, a new model is released and the user wants to use it.

    In general, [`BaseTask`][conatus_core.tasks.base.BaseTask] and [`BaseAgent`
    ][conatus_core.agents.base.BaseAgent] implementations should strive to honor
    this attribute when deciding which model to use, but it is not required.

    The ideal format is a string that can be parsed by the [`ModelName`
    ][conatus_llm.names.ModelName] type, which is something like
    `"openai:gpt-4o"`.

    The user can also pass an instance of a [`BaseAIModel`
    ][conatus_llm.base.BaseAIModel] if they want to instantiate a model
    with specific parameters.

    If not passed, defaults to [`ConsolidatedTaskConfig.preferred_model`
    ][conatus_core.tasks.config.ConsolidatedTaskConfig.preferred_model], which
    is `"openai:gpt-4o"`.
    """

    stream: NotRequired[bool]
    """Whether to stream the response or not.

    Note that this should be honored by the AI model, but it is not
    guaranteed.
    """

    max_turns: NotRequired[int]
    """The maximum number of turns to run.

    This is used to limit the number of turns that the agent can take. If the
    agent takes more turns than this, it will be stopped.

    If not passed, defaults to [`ConsolidatedTaskConfig.max_turns`
    ][conatus_core.tasks.config.ConsolidatedTaskConfig.max_turns], which is 10.
    """

    skip_planning: NotRequired[bool]
    """If True, skip the planning phase and go straight to execution.

    Faster and quieter for simple runs. Defaults to False. Only affects the
    default `Agent` (plan-then-execute).
    """


@dataclass
class ConsolidatedTaskConfig:
    """The configuration for a task, consolidated with defaults.

    The user can provide a [`TaskConfig`][conatus_core.tasks.config.TaskConfig]
    dictionary when instantiating a [`Task`][conatus_core.tasks.default.Task].
    This
    class consolidates the user-provided values with the default values.

    # Hierarchy of configuration values

    The hierarchy of configuration values is as follows (higher values override
    lower values):

    - User-provided values.
    - Defaults defined in the [`Task`][conatus_core.tasks.default.BaseTask]
    class.
    - Defaults defined in the [`Agent`][conatus_core.agents.base.BaseAgent]
    class.
    - Defaults defined in the [`AIInterface`
      ][conatus_core.agents.ai_interfaces.base.BaseAIInterface] class.
    - System-defined defaults.

    This hierarchy is used to determine the value of a configuration attribute.

    # How we handle the hierarchy

    This class contains the system default values for all configuration
    attributes. When the user provides a configuration dictionary, we
    consolidate the user-provided values with the default values.

    Crucially, this class keeps track of what the user actually provided. This
    means that, as it is passed from [`Task`][conatus_core.tasks.default.Task]
    to
    [`AIInterface`][conatus_core.agents.ai_interfaces.base.BaseAIInterface],
    the classes can send their defaults, and they will be properly handled:
    they will **not** override the user-provided values if the user has set
    them; but if the user hasn't, then the values will override the system
    defaults.

    # How to use this class

    This class is instantiated with a [`TaskConfig`
    ][conatus_core.tasks.config.TaskConfig] dictionary. This dictionary is then
    passed to the constructor of the [`Task`][conatus_core.tasks.default.Task]
    class.

    After that's done, you can use the instance of this class like a normal
    dataclass, and the confidence that you will get correctly typed values.

    Classes should use the `add_default_values` method to add the default
    values to the class:

    ```python
    from conatus_core.tasks.config import ConsolidatedTaskConfig

    class MyClass:
        # Imagine you want to add the default value for the preferred_model
        # attribute, but only set it if the user (or a class up the hierarchy)
        # hasn't provided a value.
        preferred_model: str = "openai:gpt-4o"

        config: ConsolidatedTaskConfig

        def __init__(self, config: ConsolidatedTaskConfig) -> None:
            self.config = config.add_default_values(
                preferred_model=self.preferred_model,
            )
    ```
    """

    user_provided: TaskConfig
    """Attributes provided by the user, at the top of the hierarchy."""

    class_provided: list[dict[str, ParamType]]
    """Attributes provided by the various classes in the hierarchy.

    This is a list of dictionaries, where each dictionary is the configuration
    for a class in the hierarchy.
    """

    max_var_repr_len: int | None = DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE
    """The maximum length of the string representation of a variable.

    For more information, see [`TaskConfig.max_var_repr_len`
    ][conatus_core.tasks.config.TaskConfig.max_var_repr_len].

    Default value: 300.
    """

    max_result_repr_len: int | None = DEFAULT_MAX_RESULT_REPR_LEN
    """The maximum length of the string representation of a result.

    For more information, see [`TaskConfig.max_result_repr_len`
    ][conatus_core.tasks.config.TaskConfig.max_result_repr_len].

    Default value: 2000.
    """

    preferred_provider: ProviderName | str = "openai"
    """The preferred AI provider to use, if any.

    For more information, see [`TaskConfig.preferred_provider`
    ][conatus_core.tasks.config.TaskConfig.preferred_provider].
    """

    preferred_model: BaseAIModel | ModelName | str = "openai:gpt-4o"
    """The default model to use, if any.

    For more information, see [`TaskConfig.preferred_model`
    ][conatus_core.tasks.config.TaskConfig.preferred_model].
    """

    stream: bool = True
    """Whether to stream the response or not.

    For more information, see [`TaskConfig.stream`
    """

    max_turns: int = 20
    """The maximum number of turns to run.

    For more information, see [`TaskConfig.max_turns`
    ][conatus_core.tasks.config.TaskConfig.max_turns].
    """

    skip_planning: bool = False
    """If True, skip the one-shot planning phase and go straight to execution.

    Planning emits a strategy first (helpful on complex tasks) but costs an
    extra model call and is verbose; disabling it makes simple runs faster and
    quieter. Only affects the default `Agent` (plan-then-execute).
    """

    def __init__(
        self,
        user_provided_config: TaskConfig | None = None,
    ) -> None:
        """Initialize the configuration.

        Initialize the configuration with the user-provided values.

        Args:
            user_provided_config: The user-provided configuration.
        """
        if user_provided_config is None:
            user_provided_config = {}
        for k, v in user_provided_config.items():
            setattr(self, k, v)
        self.user_provided = user_provided_config
        self.class_provided = []

    def add_default_values(self, **kwargs: ParamType) -> None:
        """Add default values to the configuration.

        Pass new default values to the configuration. These values will be
        added at the lowest level of the hierarchy.

        Args:
            kwargs: The new default values to add to the configuration.
        """
        self.class_provided.append(kwargs)

        for class_provided_attributes in reversed(self.class_provided):
            for k, v in class_provided_attributes.items():
                setattr(self, k, v)

        for k, v in self.user_provided.items():
            setattr(self, k, v)
