"""Prompt for the agent."""

from collections import OrderedDict
from pathlib import Path
from typing import Annotated, override

from pydantic.config import ConfigDict

from conatus.actions.action import Action
from conatus.actions.utils.function_info_types import (
    FunctionInfo,
    ReturnInfo,
    add_indentation,
)
from conatus.actions.utils.type_hint_handling import TypeOfType
from conatus.agents.print import XMLAbleBaseModel
from conatus.agents.state import AgentState, AgentStateStep, AgentVariable
from conatus.agents.task import AgentTask
from conatus.utils.common_types import cfg_all_types


class ActionXML(XMLAbleBaseModel):
    """XMLAble representation of an action."""

    xml_name: str = "action"

    name: Annotated[str, "The name of the action."]
    """The name of the action."""

    docstring: Annotated[str, "", {"multiline": True}]
    """The docstring of the action."""

    @staticmethod
    def function_info_to_docstring(function_info: FunctionInfo) -> str:
        """Convert a FunctionInfo object (with parameters, description, etc.).

        We convert it to Numpy style because we don't have to deal with
        the indentation of the parameters.

        Args:
            function_info (FunctionInfo): The function info to convert to a
                docstring.

        Returns:
            str: The docstring.
        """
        lines: list[str] = []

        # Description section
        lines.extend([function_info.description or "", ""])

        # Parameters section
        lines.extend(["Parameters", "----------"])
        for param_name, param_info in function_info.parameters.items():
            # Type hint
            lines.append(f"{param_name} : {param_info.type_hint_for_llm}")
            # Description
            if param_info.description:
                desc_lines = param_info.description.strip().split("\n")
                lines.extend(f"    {desc_line}" for desc_line in desc_lines)
            # Default value
            dv = param_info.default_value
            if dv is not None and dv is not Ellipsis:
                lines.append(f"    Default: {dv}")
            lines.append("")

        # Returns section
        match function_info.returns:
            case ReturnInfo(type_hint_for_llm=return_type, description=desc):
                lines.extend(["Returns", "-------", f"{return_type}"])
                if desc:
                    desc_lines = desc.strip().split("\n")
                    lines.extend(f"    {line}" for line in desc_lines)
            case _:  # list[ReturnInfo]
                lines.extend(["Returns", "-------"])
                for i, return_info in enumerate(function_info.returns):
                    lines.append(f"{i} : {return_info.type_hint_for_llm}")
                    if return_info.description:
                        desc_lines = return_info.description.strip().split("\n")
                        lines.extend(f"    {line}" for line in desc_lines)

        # Join everything together into a single docstring
        return "\n".join(lines).rstrip()  # strip trailing whitespace/newlines

    def __init__(self, action: Action) -> None:  # noqa: D107
        super().__init__(
            name=action.name,
            docstring=self.function_info_to_docstring(action._function_info),  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
        )

    @override
    def __repr__(self) -> str:
        return (
            f'<{self.xml_name} name="{self.name}">\n'
            f"{add_indentation(self.docstring, 4)}\n"
            f"</{self.xml_name}>"
        )


class VariableXML(XMLAbleBaseModel):
    """XMLAble representation of a variable."""

    xml_name: str = "variable"

    name: str
    """The name of the variable."""

    value: str
    """The value of the variable."""

    type_hint: str
    """The type hint of the variable."""

    def __init__(self, variable: AgentVariable) -> None:  # noqa: D107
        super().__init__(
            name=variable.name,
            value=variable.value_repr,
            type_hint=str(variable.type_hint),
        )

    @override
    def __repr__(self) -> str:
        return (
            f'<{self.xml_name} name="{self.name}" type="{self.type_hint}">\n'
            f"{add_indentation(self.value, 4)}\n"
            f"</{self.xml_name}>"
        )


class TaskContext(XMLAbleBaseModel):
    """Content of the task."""

    xml_name: str = "task_context"

    original_task: Annotated[str, "The task as passed by the user."]
    """The task for the agent."""

    expected_output: Annotated[
        str,
        "The expected output of the task.",
        {"multiline": True},
    ]
    """The expected output of the task."""

    @staticmethod
    def prettify_expected_output(
        expected_output: OrderedDict[str, TypeOfType],
    ) -> str:
        """Prettify the expected output.

        Args:
            expected_output: The expected output.

        Returns:
            The prettified expected output.
        """
        prettified_output: list[str] = []
        for k, v in expected_output.items():
            prettified_output.append(f"- {k} : {v}")
        return "\n".join(prettified_output)

    def __init__(self, task: AgentTask) -> None:
        """Initialize the task context.

        Args:
            task: The task for the agent.
        """
        super().__init__(
            original_task=task.user_prompt,
            expected_output=self.prettify_expected_output(task.expected_output),
        )


class AgentStateStepXML(XMLAbleBaseModel):
    """XMLAble representation of an agent state step."""

    xml_name: str = "steps_so_far"

    steps: OrderedDict[int, AgentStateStep]
    """The steps so far."""

    @override
    def __repr__(self) -> str:
        append, prepend = "\n<steps_so_far>\n", "\n</steps_so_far>\n"
        return (
            append
            + "\n".join(
                step.print_as_python_call() for step in self.steps.values()
            )
            + prepend
        )


class Prompt(XMLAbleBaseModel):
    """Prompt for the agent."""

    model_config: ConfigDict = cfg_all_types  # type: ignore[misc]  # pyright: ignore[reportIncompatibleVariableOverride]

    task_context: TaskContext
    """The task for the agent."""

    scratchpad: Annotated[
        list[str],
        "The scratchpad to keep track of the context.",
        {"multiline": True},
    ]
    """The scratchpad to keep track of the context."""

    steps_so_far: AgentStateStepXML
    """The steps so far."""

    available_actions: Annotated[list[ActionXML], "", {"item_tag": "action"}]
    """The actions for the agent."""

    unavailable_actions: Annotated[
        list[ActionXML],
        "",
        {"item_tag": "action"},
    ]
    """The actions that are not available to the agent."""

    variables: Annotated[
        list[VariableXML],
        "The variables you can use.",
        {"item_tag": "variable"},
    ]
    """The variables for the agent."""

    def __init__(
        self,
        *,
        task: AgentTask,
        available_actions: list[Action],
        unavailable_actions: list[Action],
        variables: OrderedDict[str, AgentVariable],
        state: AgentState,
    ) -> None:
        """Initialize the prompt.

        Args:
            task (AgentTask): The task for the agent.
            available_actions (list[Action]): The actions available to the
                agent.
            unavailable_actions (list[Action]): The actions unavailable to the
                agent.
            variables (OrderedDict[str, AgentVariable]): The variables for the
                agent.
            state (AgentState): The state of the agent.

        """
        data = {
            "task_context": TaskContext(
                task=task,
            ),
            "scratchpad": [
                f"<scratchpad_entry>{entry}</scratchpad_entry>"
                for entry in state.scratchpad
            ],
            "available_actions": [
                ActionXML(action) for action in available_actions
            ],
            "unavailable_actions": [
                ActionXML(action) for action in unavailable_actions
            ],
            "variables": [
                VariableXML(variable) for variable in variables.values()
            ],
            "steps_so_far": AgentStateStepXML(steps=state.steps),
            "skip_indent": True,
        }
        super().__init__(**data)


THIS_FOLDER = Path(__file__).parent
DEVELOPER_MESSAGE = (
    THIS_FOLDER / "prompts" / "developer_message.txt"
).read_text()
