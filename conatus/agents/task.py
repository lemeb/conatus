"""Representation of a task for an agent."""

from collections import OrderedDict
from dataclasses import dataclass

from conatus.actions.action import Action
from conatus.actions.utils.type_hint_handling import TypeOfType
from conatus.agents.state import AgentVariable
from conatus.agents.types_ import ExpectedInputType, ExpectedOutputType


@dataclass
class AgentTask:
    """The task of the agent.

    This class consolidates the information about the task that the agent
    should perform. (That way, we can relieve the main `Agent` class from
    overflowing with attributes.)

    This class contains:

    - The user prompt.
    - The actions available to the agent to perform the task.
    - The expected inputs of the task.
    - The expected outputs of the task.

    These attributes should remain constant over the lifetime of the agent,
    regardless of the state of the agent or the amount of runs.
    """

    user_prompt: str
    """The task to perform."""

    actions: list[Action]
    """The actions available to the agent to perform the task."""

    # INPUTS AND OUTPUTS

    inputs: OrderedDict[str, TypeOfType]
    """The inputs of the agent."""

    inputs_type: ExpectedInputType
    """The type of the inputs of the agent (singleton, list, or dict)."""

    inputs_are_predefined: bool
    """Whether the inputs are predefined or not.

    Set to `True` if `starting_variables` is provided in the constructor.
    Set to `False` if `inputs` is provided in the constructor.
    """

    predefined_inputs: OrderedDict[str, AgentVariable] | None
    """The predefined inputs (a.k.a. starting variables) of the agent.

    These are the inputs that are provided in the `starting_variables`
    parameter of the constructor.

    If the inputs are not predefined, this is set to `None`.
    """

    outputs: OrderedDict[str, TypeOfType]
    """The expected outputs of the agent."""

    outputs_type: ExpectedOutputType
    """The type of the outputs of the agent (singleton, list, or dict)."""
