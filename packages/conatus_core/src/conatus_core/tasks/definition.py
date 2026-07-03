"""[`BaseTask`][conatus_core.tasks.base.BaseTask] information."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from conatus_common._types import SimpleDict, TypeOfType
    from conatus_llm.config import ModelConfig
    from toolforge.action import Action
    from toolforge.raw_action import RawAction
    from toolforge.starter_packs import ActionStarterPack
    from toolforge.utils.function_info_types import ParamKind

    from conatus_core.agents.base import BaseAgent
    from conatus_core.runtime.variable import RuntimeVariable
    from conatus_core.tasks._types import ExpectedInputForm, ExpectedOutputForm
    from conatus_core.tasks.config import TaskConfig


@dataclass
class TaskDefinition:
    """Definition of a [`BaseTask`][conatus_core.tasks.base.BaseTask].

    Note that this information is invariant across runs. This means, in
    practice, that `inputs` and `outputs` are **types**, not values, because
    they describe the expected inputs and outputs of the task, not the actual
    inputs and outputs of the task.
    """

    name: str
    """The name of the task."""

    user_prompt: str
    """The user prompt of the task, as passed in the constructor."""

    actions: OrderedDict[str, Action]
    """The actions that can be used to perform the task."""

    user_provided_actions_keys: list[str]
    """The keys of the actions provided by the user in the constructor.

    This is essentially `actions.keys()`, minus:
      * any actions already included by the
      [`Task`][conatus_core.tasks.default.Task]
        subclass, or
      * any standard library actions such as [`terminate`
        ][conatus_actions.standard_actions.terminate].

    Use the [`user_provided_actions`
    ][conatus_core.tasks.definition.TaskDefinition.user_provided_actions]
    property to get the actions as an [`OrderedDict`][collections.OrderedDict].
    """

    inputs_with_positions: OrderedDict[
        str, tuple[TypeOfType, ParamKind, bool, str]
    ]
    """The input specifications of the task.

    We say "with positions" because the inputs are stored in an
    OrderedDict.

    The structure of the dictionary is as follows:
    ```python
    {
        "input_name": (input_type, ParamKind, is_required),
    }
    ```
    Where [`ParamKind`][toolforge.utils.function_info_types.ParamKind]
    is the kind of the input, `input_type` is the type of the input, and
    `is_required` is a boolean indicating whether the input is required.
    """

    inputs_form: ExpectedInputForm | None
    """The form of the inputs of the agent.

    Users can define the expected inputs in four ways:

    - `"none"`: no inputs are expected.
    - `"singleton"`: a single input is expected.
    - `"list"`: a list of inputs is expected.
    - `"dict"`: a dictionary of inputs is expected.

    Internally, we use this parameter to see how we parse inputs when they
    are given by the user during a run.

    Note that in the case where the task comes from a decorator, this
    parameter is set to `None`, since we can have both positional and
    keyword inputs.
    """

    inputs_are_predefined: bool
    """Whether the inputs are predefined or not.

    Set to `True` if `starting_variables` is provided in the constructor of
    the [`BaseTask`][conatus_core.tasks.base.BaseTask] subclass.

    Set to `False` if `inputs` is provided in the constructor of the
    [`BaseTask`][conatus_core.tasks.base.BaseTask] subclass.
    """

    predefined_inputs: OrderedDict[str, RuntimeVariable] | None
    """The predefined inputs (a.k.a. starting variables) of the agent.

    These are the inputs that are provided in the `starting_variables`
    parameter of the constructor of the [`BaseTask`
    ][conatus_core.tasks.base.BaseTask] subclass.

    If the inputs are not predefined, this is set to `None`.
    """

    outputs_with_positions: OrderedDict[str, tuple[TypeOfType, str]]
    """The outputs of the task.

    We say "with positions" because the outputs are stored in an
    OrderedDict.

    These are the outputs that are expected by the task, as passed in the
    constructor. We store the type of the output and the description of the
    output.
    """

    outputs_form: ExpectedOutputForm | None
    """The form of the outputs of the agent.

    Users can define the expected outputs in four ways:

    - `"none"`: no outputs are expected, the agent should decide what to
      return.
    - `"singleton"`: a single output is expected.
    - `"list"`: a list of outputs is expected.
    - `"dict"`: a dictionary of outputs is expected.

    Internally, we use this parameter to see how we parse outputs when they
    are given by the agent during a run.

    Note that in the case where the task comes from a decorator, this
    parameter is set to `None`, since we can have both positional and
    keyword outputs.
    """

    flatten_output_to_string: bool = False
    """Whether to flatten the output to a string.

    This is set to `True` if the user initializes an agent without decorating
    a function, and does not specify the `outputs` parameter in the
    constructor.
    """

    @property
    def inputs(self) -> OrderedDict[str, TypeOfType]:
        """The inputs of the task."""
        return OrderedDict(
            {
                key: self.inputs_with_positions[key][0]
                for key in self.inputs_with_positions
            }
        )

    @property
    def outputs(self) -> OrderedDict[str, TypeOfType]:
        """The outputs of the task."""
        return OrderedDict(
            {
                key: self.outputs_with_positions[key][0]
                for key in self.outputs_with_positions
            }
        )

    @outputs.setter
    def outputs(self, value: OrderedDict[str, TypeOfType]) -> None:
        self.outputs_with_positions = OrderedDict(
            {key: (value[key], "") for key in value}
        )

    @property
    def actions_list(self) -> list[Action]:
        """The actions as a list."""
        return list(self.actions.values())

    @property
    def user_provided_actions(self) -> OrderedDict[str, Action]:
        """The actions provided by the user."""
        return OrderedDict(
            {key: self.actions[key] for key in self.user_provided_actions_keys}
        )

    @property
    def task_provided_actions(self) -> OrderedDict[str, Action]:
        """The actions provided by the task or the standard library."""
        return OrderedDict(
            {
                key: self.actions[key]
                for key in self.actions
                if key not in self.user_provided_actions_keys
            }
        )


@dataclass
class UninitializedTaskArguments:
    """A data structure to store task decorator arguments.

    If a function is decorated with `@Task(actions=...)`, two operations needs
    to happen:

    1. We create an instance of [`BaseTask`][conatus_core.tasks.base.BaseTask].
    2. Immediately afterwards, that instance is called with the decorated
       function as the argument.

    We need to be able to store the arguments passed to the decorator so
    that we can use them to initialize the task.
    """

    actions: Sequence[RawAction] | ActionStarterPack | None = None
    config: TaskConfig | None = None
    model_config: ModelConfig | SimpleDict | None = None
    agent_cls: type[BaseAgent] | None = None
