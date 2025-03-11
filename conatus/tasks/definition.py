"""[`BaseTask`][conatus.tasks.base.BaseTask] information."""

from collections import OrderedDict
from dataclasses import dataclass

from conatus._types import TypeOfType
from conatus.actions.action import Action
from conatus.runtime.variable import RuntimeVariable
from conatus.tasks._types import ExpectedInputForm, ExpectedOutputForm


@dataclass
class TaskDefinition:
    """Definition of a [`BaseTask`][conatus.tasks.base.BaseTask].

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
      * any actions already included by the [`Task`][conatus.tasks.default.Task]
        subclass, or
      * any standard library actions such as [`terminate`
        ][conatus.actions.preloaded.standard_actions.terminate].

    Use the [`user_provided_actions`
    ][conatus.tasks.definition.TaskDefinition.user_provided_actions]
    property to get the actions as an [`OrderedDict`][collections.OrderedDict].
    """

    inputs: OrderedDict[str, TypeOfType]
    """The input specifications of the task.

    These are the inputs that are expected by the task, as passed in the
    constructor.
    """

    inputs_form: ExpectedInputForm
    """The form of the inputs of the agent.

    Users can define the expected inputs in four ways:

    - `"none"`: no inputs are expected.
    - `"singleton"`: a single input is expected.
    - `"list"`: a list of inputs is expected.
    - `"dict"`: a dictionary of inputs is expected.

    Internally, we use this parameter to see how we parse inputs when they
    are given by the user during a run.
    """

    inputs_are_predefined: bool
    """Whether the inputs are predefined or not.

    Set to `True` if `starting_variables` is provided in the constructor of
    the [`BaseTask`][conatus.tasks.base.BaseTask] subclass.

    Set to `False` if `inputs` is provided in the constructor of the
    [`BaseTask`][conatus.tasks.base.BaseTask] subclass.
    """

    predefined_inputs: OrderedDict[str, RuntimeVariable] | None
    """The predefined inputs (a.k.a. starting variables) of the agent.

    These are the inputs that are provided in the `starting_variables`
    parameter of the constructor of the [`BaseTask`
    ][conatus.tasks.base.BaseTask] subclass.

    If the inputs are not predefined, this is set to `None`.
    """

    outputs: OrderedDict[str, TypeOfType]
    """The outputs of the task.

    These are the outputs that are expected by the task, as passed in the
    constructor.
    """

    outputs_form: ExpectedOutputForm
    """The form of the outputs of the agent.

    Users can define the expected outputs in four ways:

    - `"none"`: no outputs are expected, the agent should decide what to
      return.
    - `"singleton"`: a single output is expected.
    - `"list"`: a list of outputs is expected.
    - `"dict"`: a dictionary of outputs is expected.

    Internally, we use this parameter to see how we parse outputs when they
    are given by the agent during a run.
    """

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
