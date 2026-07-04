"""Runtime for the agent."""

# Fine to have too many local variables in `run_json_instruction`
# ruff: noqa: PLR0914

from __future__ import annotations

import json
import traceback
from collections import OrderedDict
from collections.abc import Collection, Mapping, Sequence
from contextlib import (
    redirect_stderr,
    redirect_stdout,
)
from io import StringIO
from types import NoneType
from typing import TYPE_CHECKING, cast, get_args

from conatus_browser.browser import SimpleBrowser
from conatus_common.common_types import JSONType, cfg_all_types
from conatus_common.errors import (
    AvailableActionNotFoundError,
    NoCompatibleVariablesFoundForNonJSONSerializableError,
)
from conatus_common.logger import logger
from conatus_llm.inputs_outputs.messages import ToolResponseAIMessage
from conatus_llm.inputs_outputs.prompt import AIToolSpecification
from conatus_llm.inputs_outputs.tool_calls import (
    AIToolCall,
    ComputerUseAction,
    ComputerUseConfig,
    CUBackClick,
    CUCursorPosition,
    CUDrag,
    CUForwardClick,
    CUKeypress,
    CUKeypressHold,
    CULeftMouseClick,
    CULeftMouseDoubleClick,
    CULeftMouseDown,
    CULeftMouseTripleClick,
    CULeftMouseUp,
    CUMiddleClick,
    CUMove,
    CURightClick,
    CUScreenshot,
    CUScroll,
    CUType,
    CUWait,
)
from pydantic import (
    BaseModel,
    ValidationError,
    create_model,
)
from toolslurp.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)

from conatus_core.parsing.actions import process_user_provided_actions
from conatus_core.runtime.instruction import (
    RuntimeJSONInstruction,
    RuntimePythonInstruction,
)
from conatus_core.runtime.state import RuntimeState
from conatus_core.runtime.variable import RuntimeVariable, llm_repr
from conatus_core.tasks.config import ConsolidatedTaskConfig, TaskConfig

if TYPE_CHECKING:
    from conatus_common._types import ParamType, TypeOfType
    from pydantic.fields import FieldInfo
    from toolslurp.action import Action
    from toolslurp.raw_action import RawAction
    from toolslurp.starter_packs import ActionStarterPack

# NOTE: Maybe worth splitting into a general runtime for the agent and a
# sub-runtime that actions get access to?


class ActionAvailability(BaseModel):
    """Keys relating to the availability of actions."""

    always: list[str]
    """Keys of the actions that are always available to the agent."""

    sometimes: list[str]
    """Keys of the actions that are sometimes available to the agent."""

    now: list[str]
    """Keys of the actions that are currently available to the agent."""

    not_now: list[str]
    """Keys of the actions that are not currently available to the agent."""

    def __init__(
        self,
        actions_dict: dict[str, Action],
        compatible_variables_matrix: dict[str, set[str]],
    ) -> None:
        """Initialize the ActionAvailability.

        Args:
            actions_dict: The actions.
            compatible_variables_matrix: The matrix of compatible variables for
                each parameter.
        """
        always_actions: list[str] = []
        sometimes_actions: list[str] = []
        unavailable_actions: list[str] = []
        for action_name, action in actions_dict.items():
            if action.always_available:
                always_actions.append(action_name)
            else:
                sometimes_actions.append(action_name)
        available_actions = always_actions.copy()
        for action_name in sometimes_actions:
            if all(
                len(compatible_variables_matrix[key]) > 0
                for key in actions_dict[action_name].discriminator_keys
            ):
                available_actions.append(action_name)
            else:
                unavailable_actions.append(action_name)
        super().__init__(
            always=always_actions,
            sometimes=sometimes_actions,
            now=available_actions,
            not_now=unavailable_actions,
        )


class Runtime:
    """Runtime for [`Agent`][conatus_core.agents.Agent]s.

    A [`Runtime`][conatus_core.runtime.runtime.Runtime] is used to:

    * keep track of the state of the agent through its [`state`
      ][conatus_core.runtime.runtime.Runtime.state] attribute,
    * execute actions through its [`run`
      ][conatus_core.runtime.runtime.Runtime.run] method,
    * ensure that instructions are properly validated and executed,
    * keep track of the variables that are modified by each instruction, and
      return them to the LLM so that it can use them in subsequent
      instructions.
    """

    state: RuntimeState
    """State of the runtime.

    For more information, see [`RuntimeState`
    ][conatus_core.runtime.state.RuntimeState].
    """

    actions_dict: dict[str, Action]
    """Actions available to the runtime, as a dictionary.

    If you need to access the actions as a list, use the
    [`actions`][conatus_core.runtime.runtime.Runtime.actions] property.
    """

    action_availability: ActionAvailability
    """Data structure that contains information about the availability of
    actions.

    For more information, see [`ActionAvailability`
    ][conatus_core.runtime.runtime.ActionAvailability].
    """

    parameter_validation_model: type[BaseModel]
    """Model used to perform type checking of the input parameters.

    For more information, see [`create_parameter_validation_model`
    ][conatus_core.runtime.runtime.Runtime.create_parameter_validation_model].
    """

    compatible_variables_matrix: dict[str, set[str]]
    """Matrix of compatible variables for each parameter.

    For more information, see [`compute_compatible_variables_matrix`
    ][conatus_core.runtime.runtime.Runtime.compute_compatible_variables_matrix].
    """

    config: ConsolidatedTaskConfig
    """Configuration for the run.

    For more information, see [`ConsolidatedTaskConfig`
    ][conatus_core.tasks.config.ConsolidatedTaskConfig].
    """

    hide_from_ai: bool
    """Whether to hide the runtime from the AI.

    When a [`Task`][conatus_core.tasks.default.Task] is being accomplished, we
    want
    the AI to be able to see the state of the runtime, so that it can use the
    variables to accomplish the task.

    However, there are scenarios where you want to hide the runtime from the AI,
    for instance if you're building a simple ReAct-style agent, and you don't
    want to confuse the LLM with the variables.

    If `True`:

    * References to variables will be omitted whenever possible.
    * Tool responses will be more traditional, where no mentions of modified
      variables are made.
    * The JSON schemas for the actions will not offer the possibility to pass
      variable references as arguments.
    * Similarly, the AI will not be able to mention specific variables to return
      the results in the tool call to.

    !!! warning "Only works with JSON-serializable actions"

        This feature only works if no actions have any parameter or return type
        that cannot be serialized to JSON. This is very similar to "traditional"
        agent frameworks, where the tool calls are limited to JSON-serializable
        data.
    """

    def create_parameter_validation_model(
        self,
        actions: dict[str, Action],
    ) -> type[BaseModel]:
        """Create the parameter validation model.

        This model is used to perform duck-typing type checking of the input
        parameters. It contains all the parameters of all the actions. The
        model will be used, one variable at a time, to check which of the
        parameters are compatible with the variable.

        Args:
            actions: The actions to create the parameter validation model for.

        Returns:
            The parameter validation model.

        Raises:
            ValueError: If the parameter is not JSON-serializable and the
                runtime is configured to hide variables from the AI.
        """
        all_fields_all_actions: dict[str, tuple[type, FieldInfo]] = {}
        for action_name, action in actions.items():
            fields = action._pydantic_models.all_fields  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
            for field_name, (field_type, field_info) in fields.items():
                id_field = f"{action_name}${field_name}"
                all_fields_all_actions[id_field] = (field_type, field_info)
                if self.hide_from_ai and (
                    not action.function_info.parameters[
                        field_name
                    ].is_json_serializable
                ):
                    msg = (
                        f"The parameter '{field_name}' of the action "
                        f"'{action_name}' is not JSON-serializable, so it "
                        "cannot be hidden from the AI."
                    )
                    raise ValueError(msg)

        return create_model(
            "ParameterValidationModel",
            __config__=cfg_all_types,
            __doc__=None,
            __base__=None,
            __module__=__name__,
            __validators__=None,
            __cls_kwargs__=None,
            **all_fields_all_actions,
        )

    @staticmethod
    def compute_compatible_variables_matrix(
        variables: OrderedDict[str, RuntimeVariable],
        model: type[BaseModel],
        *,
        from_existing: dict[str, set[str]] | None = None,
    ) -> dict[str, set[str]]:
        """Create the compatible variables matrix.

        The matrix is a dictionary where each key is the name of an action
        parameter (of the form "action_name$parameter_name") and the value is a
        list of the names of the variables that are compatible with that
        parameter.

        We do so by passing every variable in a Pydantic model that has all the
        parameters of all the actions. If the variable is not compatible with
        a parameter, we remove it from the list of compatible variables for
        that parameter.

        # Example

        ```python
        from typing import OrderedDict

        from toolslurp.decorators import action
        from conatus_core.runtime import Runtime

        @action
        def action0(param0: int, param1: str) -> None:
            pass

        @action
        def action1(param0: bool, param1: int) -> None:
            pass


        runtime = Runtime(
            starting_variables=OrderedDict({
                "x": 1,
                "y": "hello",
                "z": True,
            }),
        )

        ActionParamModel = runtime.create_parameter_validation_model(
            actions={"action0": action0, "action1": action1},
        )

        matrix = Runtime.compute_compatible_variables_matrix(
            variables=runtime.variables,
            model=ActionParamModel,
        )
        assert matrix == {
            "action0$param0": {"x", "z"},
            "action0$param1": {"y"},
            "action1$param0": {"x", "z"},
            "action1$param1": {"x", "z"},
        }
        ```

        Args:
            variables: The initial variables.
            model: The parameter validation model.
            from_existing: The existing compatible variables matrix to update,
                if we are updating the matrix.

        Returns:
            The compatible variables matrix.
        """
        parameters = list(model.model_fields.keys())
        compatible_variables_matrix = (
            {param: cast("set[str]", set()) for param in parameters}
            if from_existing is None
            else from_existing
        )
        for var_name, var in variables.items():
            # We start by assuming all variables are compatible with all
            # parameters, and remove every time Pydantic tells us that the
            # variable is not compatible with a parameter.
            parameters_copy = parameters.copy()
            try:
                _ = model(**dict.fromkeys(parameters_copy, var.value))
            except ValidationError as error:
                for e in error.errors():
                    bad_param = str(e["loc"][0])
                    if bad_param in parameters_copy:  # pragma: no branch
                        parameters_copy.remove(bad_param)
                    # If the variable is not compatible with the parameter
                    # anymore, we remove it from the compatible variables
                    # matrix.
                    if (
                        from_existing is not None
                        and bad_param in compatible_variables_matrix
                        and var_name in compatible_variables_matrix[bad_param]
                    ):
                        compatible_variables_matrix[bad_param].remove(var_name)
            # If the variable is compatible with the parameter, we add it to
            # the compatible variables matrix.
            for param in parameters_copy:
                compatible_variables_matrix[param].add(var_name)
        return compatible_variables_matrix

    def format_compatibility_matrix_for_json_schema(
        self,
    ) -> dict[str, dict[str, list[str]]]:
        """Format the compatibility matrix for JSON schema.

        It basically makes the following transformations:

        1. It splits the keys of the matrix into action name and parameter
           name, since we will need to create one JSON schema per action.
        2. It ensures that the "success" parameter of the termination action
           cannot receive any variable reference, since we want the LLM to
           pass the success status as raw boolean value.

        This, in turn, is used to generate the OpenAI JSON schemas for the
        actions. For more information, see [`get_tool_specifications`
        ][conatus_core.agents.ai_interfaces.base.BaseAIInterface.get_tool_specifications].

        Returns:
            The formatted compatibility matrix.
        """
        formatted_matrix: dict[str, dict[str, list[str]]] = {}
        for k, v in self.compatible_variables_matrix.items():
            split = k.split("$")
            fn, param = split[0:2]
            if fn not in formatted_matrix:
                formatted_matrix[fn] = {}
            formatted_matrix[fn][param] = (
                [] if (fn, param) == ("terminate", "success") else list(v)
            )
        return formatted_matrix

    def resolve_var_or_ref(
        self, str_or_ref: str, action_name: str, param_name: str
    ) -> tuple[bool, str]:
        """Resolve a variable reference to its value.

        !!! abstract

            For more information on how this works, see the [Runtime
            internals](../../internals/runtime.md/#Enabling-the-LLM-to-pass-variables-by-reference).

        Note that this is little more complex than simply checking if the
        string is a reference to a variable, since we need to make sure that
        the reference is compatible with the parameter of the action.

        In other words, even if there is a variable with the [`str_or_ref`
        ][conatus_core.runtime.runtime.Runtime.resolve_var_or_ref(str_or_ref)]
        name in the [`Runtime`][conatus_core.runtime.runtime.Runtime], it will
        not be returned if it is not compatible with the parameter of the
        action.

        # Example

        ```python
        from toolslurp.decorators import action
        from conatus_core.runtime import Runtime

        @action
        def add_two_numbers(a: int, b: int) -> int:
            return a + b

        runtime = Runtime(
            starting_variables={"x": 1},
            actions=[add_two_numbers],
        )

        # Example 1: The variable 'x' is compatible with the parameter 'a' of
        # the action 'add_two_numbers'.
        assert runtime.resolve_var_or_ref(
            "<<var:x>>",
            "add_two_numbers",
            "a",
        ) == (True, "x")

        # Example 2: No variable named 'y' exists in the runtime.
        assert runtime.resolve_var_or_ref(
            "<<var:y>>",
            "add_two_numbers",
            "a",
        ) == (False, "<<var:y>>")

        # Example 3: The string 'other_string' is not a reference to a variable.
        assert runtime.resolve_var_or_ref(
            "other_string",
            "add_two_numbers",
            "b",
        ) == (False, "other_string")
        ```

        Args:
            str_or_ref: The argument to resolve, which is either a string or a
                reference to a variable.
            action_name: The name of the action.
            param_name: The name of the parameter.

        Returns:
            (bool): Whether the argument is a reference to a variable.
            (str): The name of the variable if it is a reference, or the
                argument itself if it is not.
        """
        var_ref_split = str_or_ref.split("<<var:")
        compatible_vars_for_this_param = self.compatible_variables_matrix[
            f"{action_name}${param_name}"
        ]
        # The conditions here are:
        # 1. There is more than one element in `var_ref_split`, which means
        #    that the string is a reference to a variable.
        # 2. The first element in `var_ref_split` is the string "<<var:",
        #    which is the prefix of a variable reference.
        # 3. The candidate reference is in the list of compatible variables
        #    for this parameter.
        if len(var_ref_split) == 1:
            return False, str_or_ref
        candidate_reference = var_ref_split[1].split(">>")[0]
        if candidate_reference in compatible_vars_for_this_param:
            return True, candidate_reference
        return False, str_or_ref

    def parameter_accepts_none_value(
        self, action_name: str, param_name: str
    ) -> bool:
        """Check if the parameter accepts a None value.

        We use this, in turn, to check whether we should remove the parameter
        from the arguments passed to the action.

        ```python
        from toolslurp.decorators import action
        from conatus_core.runtime import Runtime

        @action
        def add_two_numbers(a: int, b: int | None = None) -> int:
            return a + (b or 0)

        runtime = Runtime(actions=[add_two_numbers])
        assert not runtime.parameter_accepts_none_value(
            "add_two_numbers", "a"
        )
        assert runtime.parameter_accepts_none_value(
            "add_two_numbers", "b"
        )
        ```

        Args:
            action_name: The name of the action.
            param_name: The name of the parameter.

        Returns:
            Whether the parameter accepts a None value.
        """
        function_info = self.actions_dict[action_name].function_info
        param = function_info.parameters.get(param_name, None)
        return (param is not None) and (NoneType in get_args(param.type_hint))

    def process_json_instruction_arguments(
        self, action_name: str, arguments: dict[str, JSONType]
    ) -> tuple[
        dict[str, JSONType | RuntimeVariable],
        dict[str, ParamType],
    ]:
        """Process the arguments of a JSON instruction.

        This function processes the arguments of a JSON instruction and returns
        two dictionaries: one with the arguments that will be used to create
        a [`RuntimeJSONInstruction`
        ][conatus_core.runtime.instruction.RuntimeJSONInstruction], and the
        other
        with the arguments that will be used to execute the action.

        If the JSON instruction contains a "return" parameter, we will
        remove them from the arguments passed to the action (since, in Python,
        we can't have 'return' as a parameter anyway). But we will keep them
        for the instruction arguments, since it might indicate that we need
        to store the return value (or return values, if the [`Action`
        ][toolslurp.action.Action] returns a [tuple][tuple]) in a specific
        variable.

        Args:
            action_name: The name of the action.
            arguments: The arguments of the action.

        Returns:
            (dict[str, JSONType | RuntimeVariable]): The arguments that
                will be used to create a [`RuntimeJSONInstruction`
                ][conatus_core.runtime.instruction.RuntimeJSONInstruction].
            (dict[str, ParamType]): The arguments that will be used to execute
                the action.
        """
        instruction_arguments: dict[str, JSONType | RuntimeVariable] = cast(
            "dict[str, JSONType | RuntimeVariable]", arguments.copy()
        )

        action_arguments: dict[str, ParamType] = cast(
            "dict[str, ParamType]", arguments.copy()
        )

        for param_name, argument_value in arguments.items():
            if param_name == "return":
                del action_arguments[param_name]
                continue

            # Check whether the argument is a reference to a variable.
            # If so, we swap the reference with the variable's value.
            if isinstance(argument_value, str):
                argument_is_var_reference, var_name = self.resolve_var_or_ref(
                    str_or_ref=argument_value,
                    action_name=action_name,
                    param_name=param_name,
                )
                if argument_is_var_reference:
                    variable = self.state.variables[var_name]
                    instruction_arguments[param_name] = variable
                    action_arguments[param_name] = variable.value

            elif (
                argument_value is None
                and not self.parameter_accepts_none_value(
                    action_name, param_name
                )
            ):
                del instruction_arguments[param_name]
                del action_arguments[param_name]

        return instruction_arguments, action_arguments

    def retrieve_action(self, action_name: str) -> tuple[Action, bool]:
        """Retrieve an action and whether it is a termination action.

        # Example

        ```python
        from toolslurp.decorators import action
        from conatus_core.runtime import Runtime

        @action
        def add_two_numbers(a: int, b: int) -> int:
            return a + b

        runtime = Runtime(actions=[add_two_numbers])
        action, is_termination = runtime.retrieve_action("add_two_numbers")
        assert action == add_two_numbers
        assert not is_termination
        ```

        Args:
            action_name: The name of the action.

        Returns:
            (Action): The action.
            (bool): Whether the action is a termination action.

        Raises:
            AvailableActionNotFoundError: If the action is not found in the
                available actions.
        """
        try:
            action = self.available_actions_dict[action_name]
        except KeyError:
            msg = f"Action {action_name} not found in available actions."
            raise AvailableActionNotFoundError(msg) from None
        is_termination_action = action.is_termination_action
        return action, is_termination_action

    def execute_action(
        self, action: str | Action, arguments: dict[str, ParamType]
    ) -> Collection[ParamType]:
        """Execute an action.

        This function executes an action and returns the results.

        # Example

        ```python
        from toolslurp.decorators import action
        from conatus_core.runtime import Runtime

        @action
        def add_two_numbers(a: int, b: int) -> int:
            return a + b

        runtime = Runtime(actions=[add_two_numbers])
        result = runtime.execute_action(
            action="add_two_numbers",
            arguments={"a": 1, "b": 2},
        )

        assert result == [3]
        ```

        Args:
            action: The action, which can be either a string (the name of the
                action) or an [`Action`][toolslurp.action.Action]. If
                it is a string, we will retrieve the action from the
                available actions.
            arguments: The arguments of the action.

        Returns:
            The results of the action.

        Raises:
            TypeError: If the action returns a list of results, but the function
                does not return an iterable.
        """
        if isinstance(action, str):
            action, _ = self.retrieve_action(action)
        results = action(**arguments)
        returns = action._function_info.returns  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]

        # If we know we expect a tuple of results, we can safely assume that
        # the action returns a list of results.
        if isinstance(returns, list):
            if not isinstance(results, Collection):  # pragma: no cover
                msg = (
                    f"Action {action} should return a list of results, "
                    f"as indicated by {returns}, but it does not, since "
                    f"it returns {results}."
                    "This is a bug in the action implementation."
                    "Please report it."
                )
                raise TypeError(msg)
            results_as_list = results
        else:
            results_as_list = [results]

        return results_as_list

    @staticmethod
    def get_return_variable_names(
        instruction_arguments: dict[str, JSONType | RuntimeVariable],
        results: Collection[ParamType],
    ) -> list[str | None]:
        """Get the names of the variables to store the results in.

        LLMs can sometimes return a "return" parameter in the JSON instruction,
        which indicates that we should store the results of the action in a
        specific variable.

        This function checks if the return variable values can be used. If that
        is the case, then the results will be stored in the variables with
        the names provided in `instruction_arguments["return"]`. (If we
        encounter a [`None`][None] value, we will simply create a new variable
        to hold the result of the [`Action`][toolslurp.action.Action].)

        If that is the case, we return the names of the variables to store the
        results in. Otherwise, we return list of [`None`][None] values of the
        size of the number of results.

        Note that the result will always be a list, even if the action returns a
        single value.

        # Example

        ```python
        from conatus_core.runtime import Runtime

        # If the return variable names are provided, we will use them.
        return_variable_names = Runtime.get_return_variable_names(
            {"return": ["int_0", "int_1", "int_2"]},
            [10, 20, 30]
        )
        assert return_variable_names == ["int_0", "int_1", "int_2"]

        # If the return variable names are not provided, we will create new
        # variables for each result.
        return_variable_names = Runtime.get_return_variable_names(
            {},
            [10, 20, 30]
        )
        assert return_variable_names == [None, None, None]
        ```

        Args:
            instruction_arguments: The instruction arguments.
            results: The results from the execution of the [`Action`
                ][toolslurp.action.Action]

        Returns:
            A list of variable names to store the results in, with values being
                either [`str`][str] (if the return variable values can be used)
                or [`None`][None] (if we cannot use the return variable values,
                and need to create new variables).
        """
        return_arguments = instruction_arguments.get("return", -1)
        if return_arguments == -1:
            return [None] * len(results)
        if not isinstance(return_arguments, list):
            return_arguments = [return_arguments]  # type: ignore[list-item]
        if len(results) == 0 or (len(return_arguments) != len(results)):
            return [None] * len(results)
        return [
            arg for arg in return_arguments if isinstance(arg, (str | None))
        ]

    @staticmethod
    def _termination_return_line(
        instruction_arguments: dict[str, JSONType | RuntimeVariable],
    ) -> str:
        """Build the recipe `return ...` line for a `terminate` call.

        `success` is a control flag injected into every termination action's
        parameters (not an output value), so it must never leak into the
        generated `return` statement -- that was the `return result, True`
        bug. This is the load-bearing filter.

        `return` is the JSON-instruction variable-assignment directive. A
        `terminate` call returns `None`, so its schema never exposes a
        `return` key and it should not appear here; it is filtered purely as
        defense-in-depth. (`Recipe.replace_terminate` performs the equivalent
        `success` stripping on the stringified `terminate(...)` source line,
        though it does not filter `return`.)

        Args:
            instruction_arguments: The terminate call's arguments.

        Returns:
            The Python `return` statement for the recipe.
        """
        return_values: list[str] = [
            RuntimeJSONInstruction.argument_to_str(v)
            for k, v in instruction_arguments.items()
            if k not in {"success", "return"}
        ]
        if not return_values:
            return "return"
        return f"return {', '.join(return_values)}"

    def _run_json_termination_action(
        self,
        *,
        action: Action,
        action_arguments: dict[str, ParamType],
        instruction_arguments: dict[str, JSONType | RuntimeVariable],
        tool_call_id: str | None,
    ) -> tuple[bool, ToolResponseAIMessage]:
        _ = self.execute_action(action, action_arguments)
        self.state.add_instruction(
            RuntimePythonInstruction(
                self._termination_return_line(instruction_arguments),
                execution_successful=True,
                modified_variables=list(instruction_arguments.keys()),
            )
        )
        return True, ToolResponseAIMessage(
            tool_name=action.name,
            tool_call_id=tool_call_id,
            content={"success": True},
            success=True,
        )

    def generate_tool_response_content(
        self,
        *,
        json_instruction: RuntimeJSONInstruction,
        modified_variables: list[str],
        for_computer_use: bool,
    ) -> dict[str, JSONType]:
        """Generate the content of the tool response.

        If the instruction is for computer use, we will generate a tool
        response that contains the browser's image representation. Otherwise,
        we will generate a tool response that contains the JSON instruction
        results.

        Args:
            json_instruction: The JSON instruction.
            modified_variables: The modified variables.
            for_computer_use: Whether the instruction is for computer use.

        Returns:
            The content of the tool response.

        Raises:
            ValueError: If the browser is not found in the environment
                variables.
        """
        if for_computer_use:
            browser_variable, _ = self.filter_computer_use_environment_vars()
            if browser_variable is None:  # pragma: no cover
                msg = "Browser not found in the environment variables."
                raise ValueError(msg)
            browser = cast("SimpleBrowser", browser_variable.value)
            return {
                "computer_use_output": browser.llm_image_repr()[1],
                "success": True,
            }

        response_content: dict[str, JSONType] = {}
        response_content["success"] = json_instruction.execution_successful
        if json_instruction.stdout_output:
            response_content["stdout"] = json_instruction.stdout_output
        if json_instruction.stderr_output:
            response_content["stderr"] = json_instruction.stderr_output
        if self.hide_from_ai:
            return self._generate_classic_tool_response_content(
                json_instruction=json_instruction,
                response_content=response_content,
            )
        if len(modified_variables) > 0:
            response_content["modified_variables"] = [
                {
                    "name": var,
                    "value": self.variables[var].value_repr[0],
                }
                for var in modified_variables
            ]
        return response_content

    def _generate_classic_tool_response_content(
        self,
        *,
        json_instruction: RuntimeJSONInstruction,
        response_content: dict[str, JSONType],
    ) -> dict[str, JSONType]:
        """Generate the content of the tool response for classic tool calls.

        The end result should be a JSON object with the following structure:

        ```json
        {
            "success": bool,
            "result": {"href": "https://example.com", "text": "Example"},
        }
        ```

        Args:
            json_instruction: The JSON instruction.
            response_content: The response content.

        Returns:
            The content of the tool response.
        """
        results = [r[0] for r in json_instruction.returns]
        singleton = len(results) == 1
        key = "result" if singleton else "results"
        try:
            vars_values = [self.variables[result].value for result in results]
            response_content[key] = cast(
                "JSONType", vars_values[0] if singleton else vars_values
            )
            return cast(
                "dict[str, JSONType]", json.loads(json.dumps(response_content))
            )
        except (json.JSONDecodeError, TypeError):
            vars_reprs = [
                llm_repr(
                    self.variables[var].value,
                    max_var_repr_len=self.config.max_result_repr_len,
                )[0]
                for var in results
            ]
            response_content[key] = cast(
                "JSONType", vars_reprs[0] if singleton else vars_reprs
            )
            return cast(
                "dict[str, JSONType]", json.loads(json.dumps(response_content))
            )

    def run_json_instruction(
        self,
        action_name: str,
        arguments: dict[str, JSONType],
        tool_call_id: str | None = None,
        *,
        for_computer_use: bool = False,
    ) -> tuple[bool, ToolResponseAIMessage]:
        """Process one JSON instruction coming from the LLM.

        This function processes one JSON instruction coming from the LLM,
        executes the action, updates the state, and returns the names of the
        variables that are the results of the action.

        # Example

        ```python
        from toolslurp.decorators import action
        from conatus_core.runtime import Runtime

        @action
        def add_two_numbers(a: int, b: int) -> int:
            return a + b

        runtime = Runtime(actions=[add_two_numbers])
        success = runtime.run_json_instruction(
            action_name="add_two_numbers",
            arguments={"a": 1, "b": 2},
        )

        assert success
        assert runtime.variables["int_0"].value == 3
        ```

        Args:
            action_name: The name of the action.
            arguments: The arguments of the action.
            tool_call_id: The ID of the tool call.
            for_computer_use: Whether the action is being executed for a
                computer use instruction. Some providers will require a
                different format for the tool response.

        Returns:
            (bool): Whether the action executed successfully.
            (list[ToolResponseAIMessage]): The tool response messages.
        """
        # Create an empty JSON instruction that will be populated later.
        json_instruction = RuntimeJSONInstruction(
            action_name=action_name,
            arguments=dict(arguments),
            returns=[],
        )
        self.state.add_instruction(json_instruction)

        try:
            instruction_arguments, action_arguments = (
                self.process_json_instruction_arguments(action_name, arguments)
            )
            action, is_termination_action = self.retrieve_action(action_name)
        except Exception as e:  # noqa: BLE001
            msg = (
                f"Error processing JSON instruction: {e}.\n"
                f"Action: {action_name}\n"
                f"Arguments: {arguments}"
                f"Most likely, the action is not available in the runtime,"
                f"or the arguments are not compatible with the action."
            )
            return False, ToolResponseAIMessage(
                tool_name=action_name,
                tool_call_id=tool_call_id,
                content={"success": False, "error": msg},
                success=False,
            )
        else:
            json_instruction.arguments = instruction_arguments
            json_instruction.passive = action.passive

        # Specific logic for termination actions.
        if is_termination_action:
            return self._run_json_termination_action(
                action=action,
                action_arguments=action_arguments,
                instruction_arguments=instruction_arguments,
                tool_call_id=tool_call_id,
            )

        # Capture the stdout and stderr of the action.
        # That way, we can return them in the tool response.
        stdout_capture_device = StringIO()
        stderr_capture_device = StringIO()
        results: Collection[ParamType] = []
        with (
            redirect_stdout(stdout_capture_device),
            redirect_stderr(stderr_capture_device),
        ):
            try:
                results = self.execute_action(
                    action=action, arguments=action_arguments
                )
            except Exception as e:  # noqa: BLE001
                exception_info: str = (
                    "The action you provided raised the following "
                    "error:\n"
                    f"Action: {action_name}\n"
                    f"Arguments: {action_arguments}\n"
                    f"Error: {e}\n"
                    f"Traceback: {traceback.format_exc()}"
                )
                _ = stderr_capture_device.write(exception_info)
                json_instruction.execution_successful = False
                logger.warning("Error executing action: %s", e, exc_info=True)
            else:
                json_instruction.execution_successful = True

        instruction_results: list[tuple[str, TypeOfType]] = []
        modified_variables: set[str] = set()

        # Process the results of the action.
        return_variable_names = self.get_return_variable_names(
            instruction_arguments, results
        )
        for i, result in enumerate(results):
            if result is None:
                continue
            var = self.state.add_result(
                result, variable_name=return_variable_names[i]
            )
            modified_variables.add(var.name)
            instruction_results.append((var.name, var.type_hint))

        # The action might have told the runtime state that some variables
        # were modified. We need to add them to the modified variables.
        modified_variables.update(self.state.pending_variable_updates)
        self.state.pending_variable_updates = []

        # We sort the modified variables to make the tool response more
        # deterministic.
        modified_variables_sorted = sorted(modified_variables)

        # Populate the JSON instruction.
        json_instruction.stdout_output = stdout_capture_device.getvalue()
        json_instruction.stderr_output = stderr_capture_device.getvalue()
        json_instruction.modified_variables = modified_variables_sorted
        json_instruction.returns = instruction_results

        return json_instruction.execution_successful, ToolResponseAIMessage(
            tool_name=action_name,
            tool_call_id=tool_call_id,
            content=self.generate_tool_response_content(
                json_instruction=json_instruction,
                modified_variables=modified_variables_sorted,
                for_computer_use=for_computer_use,
            ),
            for_computer_use=for_computer_use,
            modified_variables=modified_variables_sorted,
            success=json_instruction.execution_successful,
        )

    def run_computer_use_instruction_click(
        self,
        tool_call: CULeftMouseClick
        | CURightClick
        | CUMiddleClick
        | CUBackClick
        | CUForwardClick
        | CULeftMouseDoubleClick
        | CULeftMouseTripleClick
        | CULeftMouseDown
        | CULeftMouseUp,
    ) -> tuple[bool, ToolResponseAIMessage]:
        """Process one computer use instruction coming from the LLM.

        Similar to [`run_computer_use_instruction`
        ][conatus_core.runtime.runtime.Runtime.run_computer_use_instruction],
        but for click actions.

        Args:
            tool_call: The computer use instruction.

        Returns:
            (bool): Whether the computer use executed successfully.
            (ToolResponseAIMessage): The tool response message.
        """
        env_var = tool_call.environment_variable
        x, y = self._get_current_mouse_position(tool_call)
        kwargs: dict[str, JSONType] = {
            "browser": f"<<var:{env_var.name}>>",
            "x": x,
            "y": y,
            "return": env_var.name,
        }
        # Unless proven otherwise, we assume that we will use 'browser_click'.
        action_name = "browser_click"
        match tool_call:
            case CULeftMouseClick():
                kwargs["button"] = "left"
            case CURightClick():
                kwargs["button"] = "right"
            case CUMiddleClick():
                kwargs["button"] = "middle"
            case CUBackClick():
                kwargs["button"] = "back"
            case CUForwardClick():
                kwargs["button"] = "forward"
            case CULeftMouseDoubleClick():
                kwargs["button"] = "left"
                kwargs["click_count"] = 2
            case CULeftMouseTripleClick():
                kwargs["button"] = "left"
                kwargs["click_count"] = 3
            case CULeftMouseDown():
                action_name = "browser_mousedown"
            case CULeftMouseUp():  # pragma: no branch
                action_name = "browser_mouseup"
        return self.run_json_instruction(
            action_name=action_name,
            arguments=kwargs,
            tool_call_id=tool_call.call_id,
            for_computer_use=True,
        )

    def run_scroll_instruction(
        self, tool_call: CUScroll
    ) -> tuple[bool, ToolResponseAIMessage]:
        """Process one scroll instruction coming from the LLM.

        Similar to [`run_computer_use_instruction`
        ][conatus_core.runtime.runtime.Runtime.run_computer_use_instruction],
        but for scroll actions.

        Args:
            tool_call: The scroll instruction.

        Returns:
            (bool): Whether the scroll executed successfully.
            (ToolResponseAIMessage): The tool response message.
        """
        env_var = tool_call.environment_variable
        b = cast("SimpleBrowser", env_var.value)
        current_x, current_y = b.current_mouse_position()
        start_x, start_y = tool_call.start_xy or (current_x, current_y)
        # If we have a distance, we use it.
        if tool_call.distance_xy is not None:
            delta_x, delta_y = tool_call.distance_xy
            return self.run_json_instruction(
                action_name="browser_scroll_precise",
                arguments={
                    "browser": f"<<var:{env_var.name}>>",
                    "delta_x": delta_x,
                    "delta_y": delta_y,
                    "start_x": start_x,
                    "start_y": start_y,
                    "return": env_var.name,
                },
                tool_call_id=tool_call.call_id,
                for_computer_use=True,
            )
        # Otherwise, we use the scroll action.
        direction = tool_call.direction
        magnitude = tool_call.magnitude
        return self.run_json_instruction(
            action_name="browser_scroll",
            arguments={
                "browser": f"<<var:{env_var.name}>>",
                "direction": direction,
                "magnitude_relative": magnitude,
                "return": env_var.name,
            },
            tool_call_id=tool_call.call_id,
            for_computer_use=True,
        )

    @staticmethod
    def _get_current_mouse_position(
        tool_call: CULeftMouseClick
        | CURightClick
        | CUMiddleClick
        | CUBackClick
        | CUForwardClick
        | CULeftMouseDoubleClick
        | CULeftMouseTripleClick
        | CULeftMouseDown
        | CULeftMouseUp
        | CUMove,
    ) -> tuple[float, float]:
        """Get the current mouse position.

        We use the environment variable (the browser) to get the current
        mouse position.

        Args:
            tool_call: The tool call.

        Returns:
            The current mouse position.
        """
        env_var = tool_call.environment_variable
        b = cast("SimpleBrowser", env_var.value)
        current_x, current_y = b.current_mouse_position()
        x, y = tool_call.xy or (current_x, current_y)
        return x, y

    def run_computer_use_instruction(  # noqa: PLR0911
        self, tool_call: ComputerUseAction
    ) -> tuple[bool, ToolResponseAIMessage]:
        """Process one computer use instruction coming from the LLM.

        This function processes one computer use instruction coming from the
        LLM, executes the computer use, updates the state, and returns the names
        of the variables that are the results of the computer use.

        Args:
            tool_call: The computer use instruction.

        Returns:
            (bool): Whether the computer use executed successfully.
            (list[ToolResponseAIMessage]): The tool response messages.
        """
        _ = self, tool_call
        env_var = tool_call.environment_variable
        match tool_call:
            case CUScreenshot() | CUWait():
                return self.run_json_instruction(
                    action_name="browser_do_nothing",
                    arguments={
                        "browser": f"<<var:{env_var.name}>>",
                        "seconds": tool_call.duration
                        if isinstance(tool_call, CUWait)
                        else None,
                    },
                    tool_call_id=tool_call.call_id,
                    for_computer_use=True,
                )
            case (
                CULeftMouseClick()
                | CURightClick()
                | CUMiddleClick()
                | CUBackClick()
                | CUForwardClick()
                | CULeftMouseDoubleClick()
                | CULeftMouseTripleClick()
                | CULeftMouseDown()
                | CULeftMouseUp()
            ):
                return self.run_computer_use_instruction_click(tool_call)
            case CUMove():
                x, y = self._get_current_mouse_position(tool_call)
                return self.run_json_instruction(
                    action_name="browser_mouse_move",
                    arguments={
                        "browser": f"<<var:{env_var.name}>>",
                        "x": x,
                        "y": y,
                        "return": env_var.name,
                    },
                    tool_call_id=tool_call.call_id,
                    for_computer_use=True,
                )
            case CUDrag():
                return self.run_json_instruction(
                    action_name="browser_drag",
                    arguments={
                        "browser": f"<<var:{env_var.name}>>",
                        "path": tool_call.xy,  # type: ignore[dict-item] # pyright: ignore[reportArgumentType]
                        "return": env_var.name,
                    },
                    tool_call_id=tool_call.call_id,
                    for_computer_use=True,
                )
            case CUScroll():
                return self.run_scroll_instruction(tool_call)
            case CUKeypress() | CUKeypressHold():
                return self.run_json_instruction(
                    action_name="browser_keypress",
                    arguments={
                        "browser": f"<<var:{env_var.name}>>",
                        "keys": tool_call.keys,  # type: ignore[dict-item]  # pyright: ignore[reportArgumentType]
                        "duration": tool_call.duration
                        if isinstance(tool_call, CUKeypressHold)
                        else 0,
                        "return": env_var.name,
                    },
                    tool_call_id=tool_call.call_id,
                    for_computer_use=True,
                )
            case CUType():
                return self.run_json_instruction(
                    action_name="browser_type",
                    arguments={
                        "browser": f"<<var:{env_var.name}>>",
                        "text": tool_call.text,
                        "return": env_var.name,
                    },
                    tool_call_id=tool_call.call_id,
                    for_computer_use=True,
                )
            case CUCursorPosition():  # pragma: no branch
                return self.run_json_instruction(
                    action_name="browser_cursor_position",
                    arguments={"browser": f"<<var:{env_var.name}>>"},
                    tool_call_id=tool_call.call_id,
                    for_computer_use=True,
                )

    def run_code_instruction(self, snippet: str) -> bool:
        r"""Process one code instruction coming from the LLM.

        This function processes one code instruction coming from the LLM,
        executes the code, updates the state, and returns the names of the
        variables that are the results of the code.

        # Example

        ```python
        from conatus_core.runtime import Runtime

        runtime = Runtime()
        success = runtime.run_code_instruction("print('Hello, world!')")

        assert success
        assert runtime.state.last_step.stdout == "Hello, world!\n"
        ```

        Args:
            snippet: The code to execute.

        Returns:
            Whether the code successfully executed.
        """
        variables = self.state.dump_variables()
        variables = {**variables, **self.actions_dict}

        # We make a static copy of the variables to be able to compare them
        # with the variables in the state after the execution of the code.
        variables_checkpoint = set(variables.keys())

        instruction = RuntimePythonInstruction(snippet)
        self.state.add_instruction(instruction)

        # Capture the stdout and stderr of the code, to return them in the
        # tool response.
        stdout_capture_device = StringIO()
        stderr_capture_device = StringIO()
        execution_successful = True
        with (
            redirect_stdout(stdout_capture_device),
            redirect_stderr(stderr_capture_device),
        ):
            try:
                exec(snippet, globals(), variables)  # noqa: S102
            except Exception as e:  # noqa: BLE001
                exception_info: str = (
                    "The code snippet you provided raised the following "
                    "error:\n"
                    f"Snippet: {snippet}\n"
                    f"Error: {e}\n"
                    f"Traceback: {traceback.format_exc()}"
                )
                _ = stderr_capture_device.write(exception_info)
                logger.warning("Error executing code: %s", e, exc_info=True)
                execution_successful = False

        instruction.stdout_output = stdout_capture_device.getvalue()
        instruction.stderr_output = stderr_capture_device.getvalue()
        instruction.execution_successful = execution_successful

        # Update the variables in the state:
        # - If the variable is new, we add it to the state.
        # - If the variable is not new, we update it in the state.
        # - We skip the update if the variable is the same as the one in the
        #   state (as determined by `repr`)
        modified_variables: set[str] = set()
        for var_name, var_value in variables.items():
            # We don't update the actions in the state.
            if var_name in self.actions_dict:
                continue
            if var_name not in variables_checkpoint:
                self.state.variables[var_name] = RuntimeVariable(
                    name=var_name,
                    value=var_value,
                    initial_step=self.state.step_count,
                )
                modified_variables.add(var_name)
            else:
                updated = self.state.variables[var_name].update(
                    value=var_value,
                    step=self.state.step_count,
                    skip_if_equal=True,
                )
                if updated:
                    modified_variables.add(var_name)

        modified_variables.update(self.state.pending_variable_updates)
        self.state.pending_variable_updates = []

        instruction.modified_variables = sorted(modified_variables)
        return execution_successful

    def update_action_availability_and_compatibility_matrix(
        self,
        *,
        use_existing_compatible_variables_matrix: bool = True,
    ) -> None:
        """Update the action availability and the compatibility matrix.

        This function updates the action availability and the compatibility
        matrix based on the current state of the variables and the actions.

        Args:
            use_existing_compatible_variables_matrix: Whether to use the
                existing compatible variables matrix. If `False`, we will
                compute a new one. This is useful if you are importing
                actions, as the compatible variables matrix may be invalid.
        """
        self.compatible_variables_matrix = (
            self.compute_compatible_variables_matrix(
                variables=self.state.variables,
                model=self.parameter_validation_model,
                from_existing=(
                    self.compatible_variables_matrix
                    if use_existing_compatible_variables_matrix
                    else None
                ),
            )
        )
        self.action_availability = ActionAvailability(
            actions_dict=self.actions_dict,
            compatible_variables_matrix=self.compatible_variables_matrix,
        )

    def import_variable(
        self, value: ParamType, name: str | None = None
    ) -> RuntimeVariable:
        """Add a variable to the state.

        Args:
            value: The value to add.
            name: The name of the variable. If not provided, we will
                generate a name for the variable.

        Returns:
            The variable that was added to the state.
        """
        new_var = self.state.add_result(
            result=value,
            variable_name=name,
            imported=True,
        )
        self.update_action_availability_and_compatibility_matrix()
        return new_var

    def import_actions(self, actions: Collection[Action]) -> None:
        """Import actions into the state.

        Args:
            actions: The actions to import.
        """
        self.actions_dict.update({action.name: action for action in actions})
        for action in actions:
            action.add_runtime_state(self.state)
        self.parameter_validation_model = (
            self.create_parameter_validation_model(self.actions_dict)
        )
        self.update_action_availability_and_compatibility_matrix(
            use_existing_compatible_variables_matrix=False
        )

    def run(
        self,
        code_snippets: Collection[str] = (),
        tool_calls: Collection[AIToolCall | ComputerUseAction] = (),
        *,
        increment_step_count: bool = True,
    ) -> tuple[bool, list[ToolResponseAIMessage]]:
        """Process the code snippets and the tool calls.

        We expect two lists of instructions provided by the LLM: one with
        the code snippets, and one with the tool calls. We execute the code
        snippets first, and then the tool calls.

        If all the code snippets and the tool calls execute successfully,
        we return `True` and a list of tool responses. Otherwise, we return
        `False` and a list of tool responses (with the error message). Note that
        the tool responses are returned only if tool calls are provided; if you
        provide code snippets only, the return value is `True` and an empty
        list. Information related to code snippets (e.g. stdout and stderr)
        should be passed in the next prompt, not the tool responses.

        # Examples

        ## Simple code snippet

        ```python
        from conatus_core.runtime import Runtime

        runtime = Runtime()
        success, tool_responses = runtime.run(code_snippets=["x = 10"])

        assert success is True
        assert runtime.variables["x"].value == 10
        assert len(tool_responses) == 0
        ```

        ## Handling variables

        ```python
        from toolslurp.decorators import action
        from conatus_core.runtime import Runtime
        from conatus_llm.inputs_outputs.tool_calls import AIToolCall

        @action
        def add_two_numbers(a: int, b: int) -> int:
            return a + b

        runtime = Runtime(actions=[add_two_numbers])
        success, tool_responses = runtime.run(
            code_snippets=["my_number = 10"],
            tool_calls=[
                AIToolCall(
                    name="add_two_numbers",
                    returned_arguments={
                        "a": "<<var:my_number>>",
                        "b": 2,
                        "return": "my_second_number",
                    },
                )
            ],
        )

        assert success is True
        assert tool_responses[0].content["success"] is True
        assert tool_responses[0].content["modified_variables"] == [
            {"name": "my_second_number", "value": '12'}
        ]
        assert runtime.variables["my_number"].value == 10
        assert runtime.variables["my_second_number"].value == 12
        ```

        Args:
            code_snippets: The code snippets to execute.
            tool_calls: The tool calls to execute.
            increment_step_count: Whether to increment the step count. This is
                useful when we want to execute a tool call that will be given
                as an instruction to the LLM.

        Returns:
            Whether the code snippets and the tool calls executed
                successfully.
        """
        self.state.step_count += 1 if increment_step_count else 0
        for snippet in code_snippets:
            success = self.run_code_instruction(snippet)
            if not success:
                return False, []
            self.update_action_availability_and_compatibility_matrix()
        responses: list[ToolResponseAIMessage] = []
        for tool_call in tool_calls:
            success, response = (
                self.run_json_instruction(
                    action_name=tool_call.name,
                    arguments=tool_call.arguments_as_dict,
                    tool_call_id=tool_call.call_id,
                )
                if isinstance(tool_call, AIToolCall)
                else self.run_computer_use_instruction(tool_call)
            )
            responses.append(response)
            if not success:
                return False, responses
            self.update_action_availability_and_compatibility_matrix()
        return True, responses

    def __init__(
        self,
        *,
        state: RuntimeState | None = None,
        starting_variables: Collection[ParamType]
        | Mapping[str, ParamType]
        | OrderedDict[str, RuntimeVariable]
        | None = None,
        actions: Collection[Action]
        | Sequence[RawAction]
        | ActionStarterPack = (),
        config: ConsolidatedTaskConfig | TaskConfig | None = None,
        expected_input_types: OrderedDict[str, TypeOfType]
        | Mapping[str, TypeOfType]
        | None = None,
        hide_from_ai: bool = False,
    ) -> None:
        """Initialize the Runtime.

        Args:
            state: The state of the agent. If provided, the starting variables
                will be ignored.
            starting_variables: The starting variables. If provided, and the
                state is not provided, the state will be created from these
                variables.
            actions: The actions.
            config: The configuration of the run. If the user provides a
                [`TaskConfig`][conatus_core.tasks.config.TaskConfig], we will
                consolidate it with the default values.
            expected_input_types: The expected input types, as a dictionary of
                variable names and their types. If provided, we will use this
                dictionary to compare the types of the starting variables with
                the expected input types.
            hide_from_ai: Whether to hide the runtime from the AI.
                Note that this only works if no actions have any parameter or
                return type that cannot be serialized to JSON.
        """
        self.hide_from_ai = hide_from_ai
        # Action names already warned about for being dropped from the AI's
        # schemas (non-JSON-serializable param while variables are hidden).
        # `get_action_json_schemas` runs every agent turn, so we warn once per
        # action to make the drop loud without spamming the log each turn.
        self._hidden_from_ai_skip_warned: set[str] = set()
        processed_actions = process_user_provided_actions(
            actions, accepts_empty_actions_parameter=True
        )
        actions_dict = {action.name: action for action in processed_actions}
        config = config or TaskConfig()
        if not isinstance(config, ConsolidatedTaskConfig):
            config = ConsolidatedTaskConfig(user_provided_config=config)
        state = state or RuntimeState(
            starting_variables=starting_variables,
            config=config,
            expected_input_types=(
                OrderedDict(expected_input_types)
                if expected_input_types is not None
                else None
            ),
        )
        for action in processed_actions:
            action.add_runtime_state(state)
        parameter_validation_model = self.create_parameter_validation_model(
            actions_dict
        )
        compatible_variables_matrix = self.compute_compatible_variables_matrix(
            state.variables, parameter_validation_model
        )
        action_availability = ActionAvailability(
            actions_dict=actions_dict,
            compatible_variables_matrix=compatible_variables_matrix,
        )
        self.state = state
        self.actions_dict = actions_dict
        self.action_availability = action_availability
        self.parameter_validation_model = parameter_validation_model
        self.compatible_variables_matrix = compatible_variables_matrix
        self.config = config

    @property
    def variables(self) -> OrderedDict[str, RuntimeVariable]:
        """Get the variables as an [`OrderedDict`][collections.OrderedDict]."""
        return self.state.variables

    @property
    def available_actions(self) -> list[Action]:
        """Get the available actions as a list."""
        return [
            self.actions_dict[name] for name in self.action_availability.now
        ]

    @property
    def unavailable_actions(self) -> list[Action]:
        """Get the unavailable actions as a list."""
        return [
            self.actions_dict[name] for name in self.action_availability.not_now
        ]

    @property
    def available_actions_dict(self) -> dict[str, Action]:
        """Get the available actions as a dictionary."""
        return {
            name: self.actions_dict[name]
            for name in self.action_availability.now
        }

    @property
    def actions(self) -> list[Action]:
        """Get the actions as a list."""
        return list(self.actions_dict.values())

    @property
    def is_terminated(self) -> bool:
        """Whether the run is terminated."""
        return self.state.termination_sentinel

    def filter_computer_use_environment_vars(
        self,
    ) -> tuple[RuntimeVariable | None, list[RuntimeVariable]]:
        """Filter the computer use environments.

        Returns:
            (RuntimeVariable | None): The variable to use for the computer
                use environment.
            (list[RuntimeVariable]): The variables that need to be hidden to
                the AI.
        """
        # TODO(lemeb): Implement a standard interface for CU environments;
        # right now we're only checking for SimpleBrowser.
        # CTUS-71
        var_to_use: RuntimeVariable | None = None
        vars_to_hide: list[RuntimeVariable] = []
        for var in reversed(list(self.variables.values())):
            if isinstance(var.value, SimpleBrowser):
                if var_to_use is not None:
                    vars_to_hide.append(var)
                else:
                    var_to_use = var
        return var_to_use, vars_to_hide

    def make_computer_use_config(self) -> ComputerUseConfig | None:
        """Make the computer use config for the AI interface.

        Returns:
            The computer use config for the AI interface.

        Raises:
            ValueError: If the browser display width and height are not set.
        """
        var_to_use, vars_to_hide = self.filter_computer_use_environment_vars()
        if var_to_use is None:
            return None
        browser = cast("SimpleBrowser", var_to_use.value)
        display_width = browser.display_width
        display_height = browser.display_height
        if display_width is None or display_height is None:
            msg = (
                "The browser display width and height are not set. "
                "This is likely a bug in the browser."
            )
            raise ValueError(msg)
        return ComputerUseConfig(
            environment="browser",
            display_width=display_width,
            display_height=display_height,
            environment_variable=var_to_use,
            variables_to_hide=vars_to_hide,
        )

    def get_action_json_schemas(
        self,
        *,
        computer_use_mode: bool = False,
        hide_from_ai: bool | None = None,
    ) -> dict[str, type[BaseModel]]:
        """Get the JSON schemas for the actions.

        Args:
            computer_use_mode: Flag to indicate whether we are in computer use
                mode. If this set to `True`, we will
                skip actions that are not compatible with the computer use mode
                (e.g. browser actions).
            hide_from_ai: Whether to hide the runtime from the AI.
                If `True`, we will skip [`Action`][toolslurp.action.Action]s
                that have a return type that cannot be serialized to JSON, and
                for the actions that can, we will disallow the use of
                variables in the parameters.

        Returns:
            A dictionary of action names and their JSON schemas.

        Raises:
            NoCompatibleVariablesFoundForNonJSONSerializableError: If an action
                has a non-JSON-serializable parameter that can only be passed by
                reference, but variables are visible to the AI (i.e.
                `hide_from_ai` is `False`). When variables are hidden, such
                actions are skipped (and logged once each) instead of raising.
        """
        available_actions = self.available_actions

        hide_from_ai = (
            hide_from_ai if hide_from_ai is not None else self.hide_from_ai
        )

        # When hiding from the AI we pass no variables to the LLM, so it
        # cannot see them. Gate on the resolved `hide_from_ai` (which honors
        # the parameter override) rather than `self.hide_from_ai` directly, so
        # that hiding the variables and the skip-vs-raise decision below stay
        # consistent for an explicit caller.
        compat_matrix = (
            {}
            if hide_from_ai
            else self.format_compatibility_matrix_for_json_schema()
        )
        all_variables = [] if hide_from_ai else list(self.variables.keys())

        json_schemas: dict[str, type[BaseModel]] = {}
        for a in available_actions:
            # Ensure LLMs can't pass a variable reference to the `success`
            # parameter of a termination action.
            args_without_variable_references = (
                ["success"] if a.is_termination_action else None
            )
            if computer_use_mode and a.hide_if_computer_use_mode:
                continue
            try:
                json_schemas[a.name] = generate_pydantic_json_schema_model(
                    a.function_info,
                    compatible_variables=compat_matrix.get(a.name, {}),
                    all_variables=all_variables,
                    args_without_variable_references=args_without_variable_references,
                )
            except NoCompatibleVariablesFoundForNonJSONSerializableError:
                # When variables are hidden from the AI, an action with a
                # non-JSON-serializable parameter cannot be called by
                # reference, so there is no valid schema to offer. We skip it
                # (mirroring how non-serializable return types are hidden)
                # rather than crashing the whole run -- but we warn so the drop
                # is never silent (the action simply won't be offered to the
                # model). When variables are *visible*, this is instead a
                # genuine error worth surfacing, so we re-raise.
                if hide_from_ai:
                    if a.name not in self._hidden_from_ai_skip_warned:
                        self._hidden_from_ai_skip_warned.add(a.name)
                        logger.warning(
                            "Action '%s' has a non-JSON-serializable "
                            "parameter and cannot be offered to the AI while "
                            "variables are hidden (hide_from_ai=True); it will "
                            "not be available to the model.",
                            a.name,
                        )
                    continue
                raise
        return json_schemas

    def get_tool_specifications(
        self,
        *,
        computer_use_mode: bool = False,
        hide_from_ai: bool | None = None,
    ) -> list[AIToolSpecification]:
        """Get the tool specifications for the actions.

        The tool specifications are extracted from the available actions in
        the runtime.

        Note that if `computer_use_mode` is `True`, the tool specifications
        skip actions that conflict with the computer use mode, such as
        browser actions.

        Args:
            computer_use_mode: Whether to include the computer use actions.
                If this set to `True`, we will
                skip actions that conflict with the computer use mode, such as
                browser actions.
            hide_from_ai: Whether to hide the runtime from the AI.
                If `True`, we will skip [`Action`][toolslurp.action.Action]s
                that have a return type that cannot be serialized to JSON, and
                for the actions that can, we will disallow the use of
                variables in the parameters.

        Returns:
            A list of tool specifications.
        """
        action_schemas = self.get_action_json_schemas(
            computer_use_mode=computer_use_mode,
            hide_from_ai=hide_from_ai,
        )
        tool_specifications: list[AIToolSpecification] = []
        actions_dict = self.actions_dict
        for action_name, action_schema in action_schemas.items():
            tool_specifications.append(
                AIToolSpecification(
                    name=action_name,
                    json_schema_pydantic_model=action_schema,
                    strict_mode=actions_dict[action_name].strict_mode,
                )
            )
        return tool_specifications
