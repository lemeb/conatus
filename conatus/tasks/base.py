"""Base abstract classes for [`Task`][conatus.tasks.default.Task]."""
# Fine to have to many arguments in function def
# ruff: noqa: PLR0913

from __future__ import annotations

import sys
from abc import ABC
from collections import OrderedDict
from types import NoneType
from typing import TYPE_CHECKING, Any, Generic, ParamSpec, cast, overload

from conatus._types import ParamType, RawAction, SimpleDict, TypeOfType
from conatus.actions.decorators import convert_to_action
from conatus.actions.preloaded.standard_actions import terminate
from conatus.actions.starter_packs import ActionStarterPack, convert_to_actions
from conatus.actions.utils.function_info_types import ParamKind
from conatus.actions.utils.schema_extraction import extract_function_info
from conatus.actions.utils.validation import validate_params
from conatus.agents.base import BaseAgent
from conatus.io.file import FileWriter
from conatus.runtime.runtime import Runtime
from conatus.runtime.state import RuntimeState
from conatus.runtime.variable import RuntimeVariable
from conatus.tasks.config import ConsolidatedTaskConfig, TaskConfig
from conatus.tasks.definition import TaskDefinition, UninitializedTaskArguments
from conatus.tasks.run import CompleteRunData
from conatus.utils.errors import EmptyActionListError, WrongArgsToAgentRunError
from conatus.utils.logger import logger

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from conatus.actions.action import Action
    from conatus.models.config import ModelConfig
    from conatus.models.inputs_outputs.response import AIResponse
    from conatus.tasks._types import ExpectedInputForm, ExpectedOutputForm
    from conatus.tasks.run import CompleteRunData, RunData

# TypeVar(..., default=...) is only available in Python 3.13 and later.
if sys.version_info >= (3, 13):
    from typing import TypeVar  # pyright: ignore[reportUnreachable]
else:  # pragma: no cover
    from typing_extensions import TypeVar

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )

# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53


class ProcessedInputsOutputs(TypedDict):
    """The processed inputs and outputs of a task.

    Convenience [`TypedDict`][typing.TypedDict] to simplify the handling of
    inputs and outputs in the constructor of [`BaseTask`
    ][conatus.tasks.base.BaseTask].
    """

    inputs_with_positions: OrderedDict[
        str, tuple[TypeOfType, ParamKind, bool, str]
    ]
    """The normalized inputs of the task.

    The structure of the dictionary is as follows:
    ```python
    {
        "input_name": (input_type, ParamKind, is_required, description),
    }
    ```
    Where `input_type` is the type of the input, `ParamKind` is the kind of
    the input (positional, keyword, or positional-only), `is_required` is
    a boolean indicating whether the input is required, and `description` is
    the description of the input.
    """

    inputs_are_predefined: bool
    """Whether the inputs are predefined."""

    inputs_form: ExpectedInputForm
    """The form of the inputs of the task (singleton, list, or dictionary)."""

    outputs_with_positions: OrderedDict[str, tuple[TypeOfType, str]]
    """The normalized outputs of the task.

    The structure of the dictionary is as follows:
    ```python
    {
        "output_name": (output_type, description),
    }
    ```
    Where `output_type` is the type of the output, and `description` is the
    description of the output.
    """

    outputs_form: ExpectedOutputForm
    """The form of the outputs of the task (singleton, list, or dictionary)."""

    predefined_inputs: OrderedDict[str, RuntimeVariable] | None
    """The predefined inputs of the task."""


Ps = ParamSpec("Ps")
"""Type variable for the task parameters (or inputs)."""

R = TypeVar("R", bound=ParamType)
"""Type variable for the task result."""

Ps2 = ParamSpec("Ps2")
"""Type variable for the task parameters (or inputs).

This type variable is used when the user creates a task with [`from_function`
][conatus.tasks.base.BaseTask.from_function], while [`Ps`
][conatus.tasks.base.Ps] is used when the user creates a task with the
constructor.
"""

R2 = TypeVar("R2", bound=ParamType)
"""Type variable for the task result.

This type variable is used when the user creates a task with [`from_function`
][conatus.tasks.base.BaseTask.from_function], while [`R`][conatus.tasks.base.R]
is used when the user creates a task with the constructor.
"""

# NOTE: I tried really hard to have BaseTask be a generic of the agent class,
# but it became inordinately complicated:
# * You basically had to define your type variable 'A' multiple times:
#   in the class MyTask(BaseTask[R, Ps, A]), then once again in the `agent_cls`
#   attribute, then again in the `agent` attribute.
# * Things like `@task` became absolutely unmanageable, since you had
#   to wrangle two sets of type variables, one for the generics of the agent,
#   and another for the `input` / `output` parameters of the function. (What
#   I'm taking about is different than the two sets of type variables in
#   `from_function`. Since this is a class method that yields a new instance,
#   it's OK to have two sets of type variables.)
# * Type-checking was meh at best.
# * All in all, I really wasn't sure of the usefulness of doing generics in the
#   first place. Would we manipulate the agent attribute that often anyway?
#   Do the differences between the agent classes really matter that much?

TypeCollection = dict[str, TypeOfType] | list[TypeOfType]
"""Type alias representing a dictionary or list of type hints."""


class BaseTask(ABC, Generic[R, Ps]):
    """Base class for [`Task`][conatus.tasks.default.Task] implementations.

    !!! warning "Not meant to be used directly"

        If you are an end-user, you should use the [`Task`
        ][conatus.tasks.default.Task] class instead. This class is
        meant for developers who want to create their own task classes.

    # The BaseTask 'contract'

    If we use the design-by-contract approach, we can define the contract of
    the `BaseTask` class as follows:
    """

    definition: TaskDefinition
    """The task definition.

    It contains information about the task, such as the user prompt,
    the actions that can be used to perform the task, and the expected
    inputs and outputs of the task. It should be set by the constructor
    of the [`BaseTask`][conatus.tasks.base.BaseTask] subclass.

    [`TaskDefinition`][conatus.tasks.definition.TaskDefinition] can be
    subclassed to add additional information to the task; the downside, of
    course, is that lower classes such as [`BaseAgent`
    ][conatus.agents.base.BaseAgent] will have to be updated to support the new
    information.
    """

    _uninitialized_args: UninitializedTaskArguments
    """The uninitialized task arguments.

    This is used when the task is not yet initialized, but this is not something
    that should be exposed to the user.
    """

    config: ConsolidatedTaskConfig
    """The task configuration.

    The user can provide a [`TaskConfig`][conatus.tasks.config.TaskConfig]
    dictionary when instantiating a [`Task`][conatus.tasks.default.Task].
    The [`config`][conatus.tasks.base.BaseTask.config] attribute is a
    [`ConsolidatedTaskConfig`][conatus.tasks.config.ConsolidatedTaskConfig]
    instance, which contains the user-provided values, as well as the default
    values.

    For more information, see [`ConsolidatedTaskConfig`
    ][conatus.tasks.config.ConsolidatedTaskConfig].
    """

    task_runs: list[RunData]
    """The runs of the task."""

    agent_cls: type[BaseAgent[R, Ps]]
    """The class of the agent to use for the task."""

    agent: BaseAgent[R, Ps]
    """The agent to use for the task."""

    # Internal attributes

    _two_step_initialization: bool
    """A internal flag to check if the task has finished initialization."""

    _imported_via_decorator: bool
    """Whether the task was imported via a decorator.

    This determines the way we check the parameters of the task.
    """

    # Class Variables

    accepts_empty_actions_parameter: bool = True
    """Whether the task accepts an empty list of actions.

    Set this to `True` if you're already providing some pre-defined
    actions in the constructor.
    """

    running: bool = False
    """Whether the task is currently running."""

    ############################################################################
    # INITIALIZATION
    ############################################################################

    # Overload 1: Task a decorator without arguments
    # @BaseTask
    # def my_task():
    #     ...

    @overload
    def __init__(self, func_or_description: Callable[Ps, R], /) -> None: ...

    # Overload 2: Task a decorator with arguments
    # @BaseTask(actions=[...])
    # def my_task():
    #     ...
    # or BaseTask(my_task, actions=[...])

    @overload
    def __init__(
        self,
        func_or_description: Callable[Ps, R] | None = None,
        /,
        *,
        actions: Sequence[RawAction] | ActionStarterPack | None = None,
        config: TaskConfig | None = None,
        model_config: ModelConfig | SimpleDict | None = None,
        agent_cls: type[BaseAgent[R, Ps]] | None = None,
        starting_variables: None = None,
        mock_responses: None = None,
        description: None = None,
        name: None = None,
        inputs: None = None,
        outputs: None = None,
    ) -> None: ...

    # Overload 3: Manual creation of the task with description first positional
    # task = BaseTask("...", [actions], name="..."), etc.

    @overload
    def __init__(
        self,
        func_or_description: str,
        /,
        actions: Sequence[RawAction] | ActionStarterPack | None = None,
        *,
        name: str,
        description: None = None,
        inputs: TypeCollection | TypeOfType | None = None,
        outputs: TypeCollection | type[R] | None = None,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | None = None,
        config: TaskConfig | None = None,
        model_config: ModelConfig | SimpleDict | None = None,
        agent_cls: type[BaseAgent[R, Ps]] | None = None,
        mock_responses: list[AIResponse] | None = None,
    ) -> None: ...

    # Overload 4: Manual creation of the task with description as keyword
    # task = BaseTask(description="...", actions=[actions], name="..."), etc.

    @overload
    def __init__(
        self,
        func_or_description: None = None,
        /,
        actions: Sequence[RawAction] | ActionStarterPack | None = None,
        *,
        name: str,
        description: str,
        inputs: TypeCollection | TypeOfType | None = None,
        outputs: TypeCollection | TypeOfType | type[R] | None = None,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | None = None,
        config: TaskConfig | None = None,
        model_config: ModelConfig | SimpleDict | None = None,
        agent_cls: type[BaseAgent[R, Ps]] | None = None,
        mock_responses: list[AIResponse] | None = None,
    ) -> None: ...

    def __init__(
        self,
        func_or_description: str | Callable[Ps, R] | None = None,
        /,
        actions: Sequence[RawAction] | ActionStarterPack | None = None,
        *,
        description: str | None = None,
        name: str | None = None,
        inputs: TypeCollection | TypeOfType | None = None,
        outputs: TypeCollection | TypeOfType | type[R] | None = None,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | None = None,
        config: TaskConfig | None = None,
        model_config: ModelConfig | SimpleDict | None = None,
        agent_cls: type[BaseAgent[R, Ps]] | None = None,
        mock_responses: list[AIResponse] | None = None,
    ) -> None:
        """Initialize the task.

        # Using generic parameters

        If you want to benefit from the generic parameters, you just need to
        specific a specific type in the `outputs` parameter.

        ```python
        from conatus import Task

        write_generics_poem = Task(
            description="Write me a poem about generics",
            name="write_generics_poem",
            outputs=str
        )
        # Type-checkers will infer 'result' to be of type 'str'
        # result = write_generics_poem()
        ```

        Args:
            func_or_description: The function to use as the task, or the
                description of the task. <br/> Note that if you pass a function,
                every other argument will be ignored, since we will use the
                function signature to infer the inputs and outputs of the task.
                <br/> If you pass a string, you cannot pass a `description`
                argument.
            actions: The actions that are available to the task.
            description: The description of the task. <br/> Note that if you
                a description in the `func_or_description` parameter, you
                cannot pass a `description` argument. We will throw an error
                if you do.
            name: The name of the task. Even though it is optional in type,
                it is required in practice and we will throw an error if you
                don't provide it.
            inputs: The inputs to the task. Can be a list of type hints, a
                dictionary of type hints, a single type hint,
                or None. If you don't provide any inputs, or pass None,
                you will not be able to pass any variables to the task,
                or the recipe that you will generate from it.
                If you want to specify specific variables instead of type
                hints, you can use the `starting_variables` parameter instead.
            outputs: The expected output of the task. It should either be a
                dictionary of format {output_name: output_type}, a list of
                output types, a single output type, or None. If None,
                it will be up to the LLM to determine the expected output.
                If you want the task to return `None`, you need to provide
                an empty list or dictionary. If you pass a singleton type,
                it will be considered as the expected output of the task.
            starting_variables: The variables to start with. Can be a list of
                variables, or a dictionary of variables, or None. This
                parameter is mutually exclusive with the `inputs` parameter.
                We don't allow single values for the starting variables in order
                to reduce ambiguity (e.g. if you pass a list of two items,
                should we consider it as a single variable or as two variables?)
            config: The task configuration, as a dictionary. Many other
                values can also be set in the keyword arguments, and will
                override the values set in the `config` dictionary.
            model_config: The model configuration, as a dictionary. This will
                override any model configuration set in the classes that will
                be used to generate the task.
            agent_cls: The class of the agent to use for the task.
            mock_responses: The mock responses to use for the task. Useful for
                testing.

        Raises:
            TypeError: If the `agent` parameter is an instance of the agent
                class, since what should be passed is the class itself.
            ValueError: If the `description` parameter is passed as a
                positional argument and as a keyword argument.
            ValueError: If the `name` parameter is not passed in circumstances
                where it is required.
        """
        # Overload 1: A decorator without arguments
        # We parse the callable and we move on
        if callable(func_or_description):
            self._two_step_initialization = False
            self._imported_via_decorator = True

        # Overload 2: Decorator with arguments
        # We assume that the user will feed a function later on and parse it
        elif (func_or_description, name, description) == (None, None, None):
            self._two_step_initialization = True
            self._imported_via_decorator = True
            self._uninitialized_args = UninitializedTaskArguments(
                actions=actions,
                config=config,
                model_config=model_config,
                agent_cls=agent_cls,  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
            )
            if any([inputs, outputs, starting_variables]):
                msg = (
                    "You cannot provide any of the following arguments "
                    "when using the `@Task` decorator: `inputs`, `outputs`, "
                    "`starting_variables`."
                )
                raise ValueError(msg)
            return

        # Overload 3: Manual definition of the task with a positional
        # description; we move on...
        elif isinstance(func_or_description, str):
            self._two_step_initialization = False
            self._imported_via_decorator = False
            if description is not None:
                msg = (
                    "You cannot pass a description as a positional argument "
                    "and as a keyword argument at the same time."
                )
                raise ValueError(msg)
            description = func_or_description

        # Overload 4: Manual definition of the task with description as a
        # keyword argument. We need both name and description here.
        else:
            self._two_step_initialization = False
            self._imported_via_decorator = False

        # Finish the initialization of the task for overload 1, 3, 4
        user_provided_config = config or {}
        self.config = ConsolidatedTaskConfig(user_provided_config)
        user_actions = self._process_user_provided_actions(actions or [])
        user_provided_actions_keys = [action.name for action in user_actions]
        all_actions = self.add_additional_and_default_actions(user_actions)

        # Overload 1
        if self._imported_via_decorator:
            if inputs is not None or outputs is not None:
                msg = (
                    "You cannot provide either `inputs` "
                    "or `outputs` to the `@Task` decorator"
                )
                raise ValueError(msg)
            name, description, inputs, outputs = parse_callable_for_task(
                cast("Callable[Ps, R]", func_or_description)
            )
            self.definition = self._init_definition_decorated(
                name=name,
                description=description,
                inputs=inputs,
                outputs=outputs,
                all_actions=all_actions,
                user_provided_actions_keys=user_provided_actions_keys,
            )

        # Overload 3 or 4
        else:
            if name is None or description is None:
                msg = (
                    "You must pass a name and a description for the task."
                    "By the way, you might find useful to use the `@Task` "
                    "decorator."
                )
                raise ValueError(msg)
            self.definition = self._init_definition_not_decorated(
                name=name,
                description=description,
                inputs=inputs,
                outputs=outputs,
                starting_variables=starting_variables,
                all_actions=all_actions,
                user_provided_actions_keys=user_provided_actions_keys,
            )

        if isinstance(agent_cls, BaseAgent):
            msg = (
                "The 'agent_cls' parameter must be a class, not an instance. "
                "In other words, instead of doing "
                "`task(..., agent_cls=MyAgent())`,"
                " you should do `task(..., agent_cls=MyAgent)`."
            )
            raise TypeError(msg)

        self.agent_cls = agent_cls or self.agent_cls

        self.agent = self.agent_cls(
            definition=self.definition,
            config=self.config,
            mock_responses=mock_responses,
        )
        self.task_runs = []

    ############################################################################
    # RUN METHOD
    ############################################################################

    def run(self, *args: Ps.args, **kwargs: Ps.kwargs) -> R:
        """Run the task.

        Just treat this is a normal function call.

        Args:
            *args: The arguments to pass to the task.
            **kwargs: The keyword arguments to pass to the task.

        Returns:
            The result of the task.
        """
        run_writer = FileWriter()
        logger.debug("Running task %s", self.definition.user_prompt)
        state, runtime = self.generate_state_and_runtime(*args, **kwargs)
        state, runtime = self.prepare_state_and_runtime(state, runtime)
        run_data = self.agent.run(runtime=runtime, run_writer=run_writer)
        run_data = self.postprocess_run_data(run_data)
        logger.info("Cost of the task: %s", run_data.cost)
        self.task_runs.append(run_data)
        return self.convert_to_output_form(run_data.result)

    def generate_state_and_runtime(
        self, *args: Ps.args, **kwargs: Ps.kwargs
    ) -> tuple[RuntimeState, Runtime]:
        """Generate the state and runtime for the task.

        This method can be overridden by the user in the task class. We split it
        from the [`run`][conatus.tasks.base.BaseTask.run] method mostly for
        testing purposes.

        Args:
            *args: The arguments to pass to the task.
            **kwargs: The keyword arguments to pass to the task.

        Returns:
            The state and runtime for the task.
        """
        extracted_starting_variables = (
            self.extract_starting_variables(*args, **kwargs)
            if not self.definition.inputs_are_predefined
            or not self.definition.predefined_inputs
            else self.definition.predefined_inputs
        )
        state = RuntimeState(
            starting_variables=extracted_starting_variables,
            config=self.config,
        )
        runtime = Runtime(
            state=state,
            actions=self.actions,
            config=self.config,
        )
        return state, runtime

    ############################################################################
    # OVERRIDE-ABLE METHODS
    # The task class is meant to be modular, so we provide a few methods that
    # can be overridden by the user to customize the task.
    #
    # To customize initialization:
    # * `additional_actions`
    #
    # To customize the run:
    # * `prepare_state_and_runtime`
    # * `postprocess_run_data`
    # * `convert_to_output_form`
    ############################################################################

    def additional_actions(self) -> list[RawAction] | ActionStarterPack:
        """The additional actions to add to the task.

        This method can be overridden by the user in the task class.

        Returns:
            The additional actions to add to the task.
        """
        _ = self
        return []

    def prepare_state_and_runtime(
        self, state: RuntimeState, runtime: Runtime
    ) -> tuple[RuntimeState, Runtime]:
        """Prepare the state and runtime for the task.

        This method can be overridden by the user in the task class.

        Args:
            state: The state of the agent.
            runtime: The runtime of the agent.

        Returns:
            The state and runtime of the agent.
        """
        _ = self
        return state, runtime

    def postprocess_run_data(
        self, run_data: CompleteRunData
    ) -> CompleteRunData:
        """Postprocess the run data.

        This method can be overridden by the user in the task class.

        Args:
            run_data: The run data to postprocess.

        Returns:
            The postprocessed run data.
        """
        _ = self
        return run_data

    def convert_to_output_form(self, results: dict[str, RuntimeVariable]) -> R:  # noqa: PLR0911
        """Convert the results to the output form.

        This method can be overridden by the user in the task class.

        Args:
            results: The results of the task.

        Returns:
            The results of the task in the output form.

        Raises:
            ValueError: If the output is not present in the results.
        """
        match self.definition.outputs_form:
            case "singleton":
                return cast("R", next(iter(results.values())).value)
            case "list":
                return cast("R", tuple(v.value for v in results.values()))
            case "dict":
                return cast("R", {k: v.value for k, v in results.items()})
            case "none":
                return cast("R", None)
            case None:
                # We need to make sure that the arguments match the output
                # format expected by the task.
                res: list[ParamType] = []
                for k in self.definition.outputs:
                    if k not in results:
                        msg = (
                            f"The output '{k}' is expected by the task, "
                            "but it is not present in the results."
                        )
                        raise ValueError(msg)
                    res.append(results[k].value)
                if len(res) == 0:
                    return cast("R", None)
                if len(res) == 1:
                    return cast("R", res[0])
                return cast("R", tuple(res))

    ############################################################################
    # INITIALIZATION HELPERS
    ############################################################################

    @overload
    def __call__(self, func: Callable[Ps2, R2], /) -> BaseTask[R2, Ps2]: ...

    @overload
    def __call__(self, *args: Ps.args, **kwargs: Ps.kwargs) -> R: ...

    def __call__(  # type: ignore[misc]  # pyright: ignore[reportInconsistentOverload]
        self,
        func: Callable[Ps2, R2] | None = None,
        *args: Ps.args,
        **kwargs: Ps.kwargs,
    ) -> BaseTask[R2, Ps2] | R:
        """Run the task.

        This is a convenience method to run the task.

        Args:
            func: The function to use as the task.
            *args: The arguments to pass to the task.
            **kwargs: The keyword arguments to pass to the task.

        Returns:
            The result of the task.
        """
        if func is not None:
            if callable(func):
                actions = None
                config = None
                model_config = None
                agent_cls = None
                if getattr(self, "_uninitialized_args", None) is not None:
                    actions = self._uninitialized_args.actions
                    config = self._uninitialized_args.config
                    model_config = self._uninitialized_args.model_config
                    agent_cls = self._uninitialized_args.agent_cls

                return self.from_function(
                    func,
                    actions=actions,
                    config=config,
                    model_config=model_config,
                    agent_cls=agent_cls,
                )
            args = (func, *args)  # pyright: ignore[reportUnreachable]
        return self.run(*args, **kwargs)

    def _init_definition_not_decorated(
        self,
        *,
        name: str,
        description: str,
        all_actions: list[Action],
        inputs: TypeCollection | TypeOfType | None,
        outputs: TypeCollection | TypeOfType | type[R] | None,
        starting_variables: list[ParamType] | dict[str, ParamType] | None,
        user_provided_actions_keys: list[str],
    ) -> TaskDefinition:
        """Initialize the task definition if not processed via a decorator.

        Args:
            name: The name of the task.
            description: The description of the task.
            all_actions: The list of actions to add to the task.
            inputs: The inputs of the task.
            outputs: The outputs of the task.
            starting_variables: The starting variables of the task.
            user_provided_actions_keys: The keys of the user-provided actions.

        Returns:
            The task definition.
        """
        processed_inputs_outputs = self._process_inputs_outputs(
            inputs=inputs,
            outputs=outputs,
            starting_variables=starting_variables,
        )
        all_actions = self._add_termination_action(
            existing_actions=all_actions,
            expected_outputs=processed_inputs_outputs["outputs_with_positions"],
        )
        return TaskDefinition(
            name=name,
            user_prompt=description,
            actions=OrderedDict(
                {action.name: action for action in all_actions}
            ),
            user_provided_actions_keys=user_provided_actions_keys,
            **processed_inputs_outputs,
        )

    def _init_definition_decorated(
        self,
        *,
        name: str,
        description: str,
        all_actions: list[Action],
        inputs: OrderedDict[str, tuple[TypeOfType, ParamKind, bool, str]],
        outputs: OrderedDict[str, tuple[TypeOfType, str]],
        user_provided_actions_keys: list[str],
    ) -> TaskDefinition:
        """Initialize the task definition if processed via a decorator.

        Args:
            name: The name of the task.
            description: The description of the task.
            all_actions: The list of actions to add to the task.
            inputs: The inputs of the task.
            outputs: The outputs of the task.
            user_provided_actions_keys: The keys of the user-provided actions.

        Returns:
            The task definition.
        """
        all_actions = self._add_termination_action(
            existing_actions=all_actions,
            expected_outputs=outputs,
        )
        return TaskDefinition(
            name=name,
            user_prompt=description,
            actions=OrderedDict(
                {action.name: action for action in all_actions}
            ),
            user_provided_actions_keys=user_provided_actions_keys,
            inputs_with_positions=inputs,
            inputs_form=None,
            inputs_are_predefined=False,
            predefined_inputs=None,
            outputs_with_positions=outputs,
            outputs_form=None,
        )

    def _process_inputs_outputs(
        self,
        inputs: dict[str, TypeOfType] | list[TypeOfType] | TypeOfType | None,
        outputs: dict[str, TypeOfType] | list[TypeOfType] | TypeOfType | None,
        starting_variables: list[ParamType] | dict[str, ParamType] | None,
    ) -> ProcessedInputsOutputs:
        """Process the inputs and outputs of the task.

        Args:
            inputs: The inputs to the task.
            outputs: The outputs of the task.
            starting_variables: The starting variables of the task.

        Returns:
            The normalized inputs and outputs of the task.

        Raises:
            ValueError: If both `inputs` and `starting_variables` are
                provided.
        """
        if inputs is not None and starting_variables is not None:
            msg = (
                "You provided both 'inputs' and 'starting_variables'. "
                "Please provide only one of them."
            )
            raise ValueError(msg)
        max_var_repr_len = self.config.max_var_repr_len
        if starting_variables is not None:
            inputs_are_predefined = True
            predefined_inputs, _, inputs_form = (
                RuntimeState.process_unstructured_inputs_or_outputs(
                    in_or_outputs=starting_variables,
                    kind_of_in_outputs="starting_variables",
                    max_var_repr_len=max_var_repr_len,
                )
            )
            normalized_inputs = OrderedDict(
                {
                    input_.name: input_.type_hint
                    for input_ in predefined_inputs.values()
                }
            )

        else:
            normalized_inputs, _, inputs_form = (
                RuntimeState.process_unstructured_inputs_or_outputs(
                    in_or_outputs=inputs,
                    kind_of_in_outputs="input_types",
                    max_var_repr_len=max_var_repr_len,
                )
            )
            inputs_are_predefined = False
            predefined_inputs = None
        normalized_outputs, _, outputs_form = (
            RuntimeState.process_unstructured_inputs_or_outputs(
                in_or_outputs=outputs,
                kind_of_in_outputs="output_types",
                max_var_repr_len=max_var_repr_len,
            )
        )
        inputs_with_positions = self._get_inputs_with_positions(
            inputs=normalized_inputs,
            inputs_form=inputs_form,
        )
        return ProcessedInputsOutputs(
            inputs_with_positions=inputs_with_positions,
            inputs_are_predefined=inputs_are_predefined,
            inputs_form=inputs_form,
            outputs_with_positions=OrderedDict(
                {
                    name: (output_type, "")
                    for name, output_type in normalized_outputs.items()
                }
            ),
            outputs_form=outputs_form,
            predefined_inputs=predefined_inputs,
        )

    @staticmethod
    def _get_inputs_with_positions(
        inputs: OrderedDict[str, TypeOfType],
        inputs_form: ExpectedInputForm,
    ) -> OrderedDict[str, tuple[TypeOfType, ParamKind, bool, str]]:
        """Get the inputs with their positions.

        Args:
            inputs: The inputs to the task.
            inputs_form: The form of the inputs.

        Returns:
            The inputs with their positions.
        """
        kind_mapping = {
            "none": ParamKind.VAR_POSITIONAL,
            "singleton": ParamKind.POSITIONAL_OR_KEYWORD,
            "list": ParamKind.VAR_POSITIONAL,
            "dict": ParamKind.VAR_KEYWORD,
        }
        return OrderedDict(
            {
                input_name: (input_type, kind_mapping[inputs_form], True, "")
                for input_name, input_type in inputs.items()
            }
        )

    def _process_user_provided_actions(
        self,
        user_provided_actions: Sequence[RawAction] | ActionStarterPack,
    ) -> list[Action]:
        """Normalize the values of the 'actions' parameter to a list of actions.

        Note that this function does **not** add the default actions to the
        list of actions.

        Args:
            user_provided_actions: The list of actions, or action-like objects
                that need to be cast to actions.

        Returns:
            The list of actions instances.

        Raises:
            EmptyActionListError: If the list of actions is empty and the task
                does not accept empty lists of actions.
        """
        new_actions_list: list[Action] = []

        # We prepare the groundwork for the warning message in case at least
        # one action is not retrievable.
        at_least_one_not_retrievable = False
        msg = ""

        maybe_actions = (
            user_provided_actions.actions
            if isinstance(user_provided_actions, ActionStarterPack)
            else user_provided_actions
        )

        if not self.accepts_empty_actions_parameter and len(maybe_actions) == 0:
            msg = (
                "You provided an empty list of actions. "
                "Please provide at least one action."
            )
            raise EmptyActionListError(msg)

        for i, maybe_action in enumerate(maybe_actions):
            # Adding starter packs to the list of actions
            if isinstance(maybe_action, ActionStarterPack):
                new_actions_list.extend(maybe_action.actions)
                continue

            # Convert the maybe_action to an action
            new_action = convert_to_action(maybe_action)
            new_actions_list.append(new_action)

            # We add the warnings to the message in case at least one action is
            # not retrievable.
            new_msg = new_action.get_maybe_recipe_retrievability_warnings(
                i=i, with_first_message=(i == 0)
            )
            logger.debug(new_msg)
            msg += new_msg if new_msg is not None else ""
            at_least_one_not_retrievable = (
                True if new_msg is not None else at_least_one_not_retrievable
            )

        if at_least_one_not_retrievable:
            logger.warning(msg + "\n")

        # Add default actions
        return new_actions_list

    def add_additional_and_default_actions(
        self,
        user_provided_actions: list[Action],
        *extra_actions: RawAction,
    ) -> list[Action]:
        """Add the additional and default actions to the list of actions.

        Args:
            user_provided_actions: The list of actions provided by the user.
            extra_actions: The extra actions to add to the list of actions. This
                is really a last resort, and should be used sparingly.

        Returns:
            The list of actions.
        """
        # Adding the actions defined in the task
        task_defined_actions: list[Action] = []
        raw_additional_actions = self.additional_actions()
        additional_actions = (
            raw_additional_actions.actions
            if isinstance(raw_additional_actions, ActionStarterPack)
            else raw_additional_actions
        )
        task_defined_actions.extend(convert_to_actions(additional_actions))
        task_defined_actions.extend(convert_to_actions(extra_actions))

        # Return all of that
        return [*user_provided_actions, *task_defined_actions]

    @staticmethod
    def _add_termination_action(
        existing_actions: list[Action],
        expected_outputs: OrderedDict[str, tuple[TypeOfType, str]],
    ) -> list[Action]:
        """Add the termination action to the list of actions.

        Args:
            existing_actions: The list of actions to which we will add the
                termination action.
            expected_outputs: The expected outputs of the task. The keys are
                the names of the outputs, and the values are a tuple
                containing the type of the output and its description.

        Returns:
            The list of actions with the termination action added.
        """
        termination_action = terminate(expected_outputs)
        return [*existing_actions, termination_action]

    def _extract_singleton_inputs(
        self, *args: ParamType, **kwargs: ParamType
    ) -> OrderedDict[str, RuntimeVariable]:
        """Extract the singleton inputs from the arguments passed Agent.run.

        See the documentation of [`Agent.extract_starting_variables`
        ][conatus.agents.default.Agent.extract_starting_variables]
        for more information.

        Args:
            args: The arguments.
            kwargs: The keyword arguments.

        Returns:
            The singleton inputs.

        Raises:
            WrongArgsToAgentRunError: If the arguments are not correct.
        """
        arg_key = next(iter(self.inputs.keys()))
        dict_of_param_type: OrderedDict[str, ParamType]
        if (len(args) + len(kwargs)) > 1:
            msg = (
                "You provided more than one input, but the agent "
                "expects only one input. Please provide only one input."
            )
            raise WrongArgsToAgentRunError(msg)
        if len(args) > 0:
            dict_of_param_type = OrderedDict({arg_key: args[0]})
        elif len(kwargs) > 0:
            if kwargs.keys() != self.inputs.keys():
                msg = (
                    "Your agent expects one input, "
                    f"whose auto-generated name is {arg_key}.\n"
                    "You provided an input with name"
                    f" {next(iter(kwargs.keys()))}.\n"
                    "Please provide the input with the correct name,"
                    " or just pass the input without the keyword."
                )
                raise WrongArgsToAgentRunError(msg)
            dict_of_param_type = OrderedDict(kwargs)
        else:
            msg = (
                "You provided no inputs, but the agent expects one input. "
                "Please provide the input."
            )
            raise WrongArgsToAgentRunError(msg)

        return OrderedDict(
            {
                k: RuntimeVariable(
                    name=k,
                    value=v,
                    type_hint=self.inputs[k],
                    imported=True,
                    max_var_repr_len=self.config.max_var_repr_len,
                    initial_step=0,
                )
                for k, v in dict_of_param_type.items()
            }
        )

    def extract_starting_variables(
        self, *args: ParamType, **kwargs: ParamType
    ) -> OrderedDict[str, RuntimeVariable]:
        """Extract the starting variables from the arguments passed Agent.run.

        We perform some checks to make sure that the arguments are correct:

        * No inputs:
          * If the agent expects no inputs, we check that the user did not
            provide any inputs.
        * Singleton inputs:
          * If the agent expects a single input, we check that the user
            provided only one input.
          * If the user provided a keyword argument, we check that the
            keyword argument is the same as the auto-generated name of the
            input.
        * List inputs:
          * If the agent expects a list of inputs, we check that the user
            provided the correct number of inputs.
          * If the user provided keyword arguments, we check that the
            keyword arguments are the same as the auto-generated names of
            the inputs.
        * Dictionary inputs:
          * If the agent expects a dictionary of inputs, we check that the
            user provided the correct number of inputs.
          * If the user provided keyword arguments, we check that the
            keyword arguments are the same as the auto-generated names of
            the inputs.

        !!! warning "No type checking"

            At this time, we do not perform any type checking on the inputs.

        Args:
            args: The arguments.
            kwargs: The keyword arguments.

        Returns:
            The starting variables.

        Raises:
            WrongArgsToAgentRunError: If the arguments are not correct.
        """
        # We use this variable in order to duplicate our code too much
        dict_of_param_type: OrderedDict[str, ParamType]

        match self.inputs_form:
            case "none":
                if len(args) > 0 or len(kwargs) > 0:
                    msg = (
                        "You provided inputs, but the agent does not expect "
                        "any inputs. Please remove the inputs."
                    )
                    raise WrongArgsToAgentRunError(msg)
                return OrderedDict()
            case "singleton":
                return self._extract_singleton_inputs(*args, **kwargs)
            case "list":
                if len(kwargs) > 0:
                    msg = (
                        "You provided keyword arguments, but the agent expects "
                        "a list of inputs. Please provide the inputs as a list."
                    )
                    raise WrongArgsToAgentRunError(msg)
                if len(args) != len(self.inputs):
                    msg = (
                        "The number of inputs you provided does not match the "
                        "expected number of inputs. Please provide the correct "
                        "number of inputs."
                    )
                    raise WrongArgsToAgentRunError(msg)
                dict_of_param_type = OrderedDict(
                    zip(self.inputs, args, strict=True)
                )
            case "dict":
                if set(self.inputs.keys()) != set(kwargs.keys()):
                    msg = (
                        "The inputs you provided do not match the expected "
                        "inputs. Please provide the inputs with the"
                        " correct names.\n"
                        f"Expected inputs: {list(self.inputs.keys())}\n"
                        f"Provided inputs: {list(kwargs.keys())}"
                    )
                    raise WrongArgsToAgentRunError(msg)
                dict_of_param_type = OrderedDict(kwargs)
            case _:
                param_prepared_list = [
                    (k, v[1], v[2])
                    for k, v in self.definition.inputs_with_positions.items()
                ]
                dict_of_param_type = validate_params(
                    param_prepared_list, args, kwargs
                )

        return OrderedDict(
            {
                k: RuntimeVariable(
                    name=k,
                    value=v,
                    type_hint=self.inputs[k],
                    imported=True,
                    max_var_repr_len=self.config.max_var_repr_len,
                    initial_step=0,
                )
                for k, v in dict_of_param_type.items()
            }
        )

    ############################################################################
    # PROPERTIES
    ############################################################################

    @property
    def actions(self) -> list[Action]:
        """The actions to perform the task.

        Note that you cannot modify this attribute while the task is running.
        """
        return self.definition.actions_list

    @actions.setter
    def actions(
        self,
        actions: list[RawAction] | ActionStarterPack,  # pyright: ignore[reportPropertyTypeMismatch]
    ) -> None:
        """Set the actions to perform the task.

        Args:
            actions: The actions to set. Can be a list of [`Action`
                ][conatus.actions.action.Action] instances or class instances,
                or functions that can be converted to an action, or
                [`ActionStarterPack`
                ][conatus.actions.starter_packs.ActionStarterPack]
                instances, or a combination of all of them.
                It can also be an [`ActionStarterPack`
                ][conatus.actions.starter_packs.ActionStarterPack] instance.

        Raises:
            AttributeError: If the task is running.
        """
        if self.running:
            msg = (
                "You cannot change the actions while the task is running. "
                "Please wait for the task to finish running before changing "
                "the actions."
            )
            raise AttributeError(msg)
        processed_user_provided_actions = self._process_user_provided_actions(
            actions
        )
        all_actions = self._add_termination_action(
            self.add_additional_and_default_actions(
                user_provided_actions=processed_user_provided_actions,
            ),
            expected_outputs=self.definition.outputs_with_positions,
        )
        actions_as_dict = OrderedDict(
            {action.name: action for action in all_actions}
        )
        self.definition.actions = actions_as_dict
        self.definition.user_provided_actions_keys = [
            action.name for action in processed_user_provided_actions
        ]

    @property
    def inputs(self) -> OrderedDict[str, TypeOfType]:
        """The inputs of the task.

        Note that you cannot modify this attribute.
        """
        return self.definition.inputs

    @inputs.setter
    def inputs(self, value: OrderedDict[str, TypeOfType]) -> None:
        _ = self, value
        msg = (
            "You cannot change the inputs. Please use the constructor instead."
        )
        raise AttributeError(msg)

    @property
    def inputs_form(self) -> ExpectedInputForm | None:
        """The form of the inputs of the task.

        Note that you cannot modify this attribute.
        """
        return self.definition.inputs_form

    @inputs_form.setter
    def inputs_form(self, value: ExpectedInputForm) -> None:
        _ = self, value
        msg = (
            "You cannot change the inputs form. "
            "Please use the constructor instead."
        )
        raise AttributeError(msg)

    @property
    def outputs(self) -> OrderedDict[str, TypeOfType]:
        """The outputs of the task.

        Note that you cannot modify this attribute while the task is running.
        """
        return self.definition.outputs

    @outputs.setter
    def outputs(self, outputs: OrderedDict[str, TypeOfType]) -> None:
        if self.running:
            msg = (
                "You cannot change the outputs while the task is running. "
                "Please wait for the task to finish running before changing "
                "the outputs."
            )
            raise AttributeError(msg)
        self.definition.outputs, _, self.definition.outputs_form = (
            RuntimeState.process_unstructured_inputs_or_outputs(
                in_or_outputs=outputs,
                kind_of_in_outputs="output_types",
                max_var_repr_len=self.config.max_var_repr_len,
            )
        )

    @property
    def outputs_form(self) -> ExpectedOutputForm | None:
        """The form of the outputs of the task.

        Note that you cannot modify this attribute.
        """
        return self.definition.outputs_form

    @outputs_form.setter
    def outputs_form(self, value: ExpectedOutputForm | None) -> None:
        _ = self, value
        msg = (
            "You cannot change the outputs form. "
            "Please use the constructor instead."
        )
        raise AttributeError(msg)

    @property
    def starting_variables(self) -> dict[str, RuntimeVariable] | None:
        """The starting variables of the task.

        If the inputs are not predefined, this is set to `None`.

        Note that you cannot modify this attribute.
        """
        return self.definition.predefined_inputs

    @property
    def description(self) -> str:
        """The description of the task."""
        return self.definition.user_prompt

    ############################################################################
    # CONVENIENCE METHODS
    ############################################################################

    @overload
    @classmethod
    def from_function(
        cls, /
    ) -> Callable[[Callable[Ps2, R2]], BaseTask[R2, Ps2]]: ...

    @overload
    @classmethod
    def from_function(
        cls,
        /,
        *,
        actions: Sequence[RawAction] | ActionStarterPack | None = None,
        agent_cls: type[BaseAgent] | None = None,
        config: TaskConfig | None = None,
        model_config: ModelConfig | SimpleDict | None = None,
    ) -> Callable[[Callable[Ps2, R2]], BaseTask[R2, Ps2]]: ...

    @overload
    @classmethod
    def from_function(cls, fn: Callable[Ps2, R2], /) -> BaseTask[R2, Ps2]: ...

    @overload
    @classmethod
    def from_function(
        cls,
        fn: Callable[Ps2, R2],
        /,
        *,
        actions: Sequence[RawAction] | ActionStarterPack | None = None,
        agent_cls: type[BaseAgent] | None = None,
        config: TaskConfig | None = None,
        model_config: ModelConfig | SimpleDict | None = None,
    ) -> BaseTask[R2, Ps2]: ...

    @classmethod
    def from_function(
        cls,
        fn: Callable[Ps2, R2] | None = None,
        /,
        *,
        actions: Sequence[RawAction] | ActionStarterPack | None = None,
        agent_cls: type[BaseAgent] | None = None,
        config: TaskConfig | None = None,
        model_config: ModelConfig | SimpleDict | None = None,
    ) -> BaseTask[R2, Ps2] | Callable[[Callable[Ps2, R2]], BaseTask[R2, Ps2]]:
        """Create a [`Task`][conatus.tasks.default.Task] from a function.

        Args:
            fn: The function to wrap in a task.
            actions: The actions to add to the task.
            agent_cls: The class of the agent to use for the task.
            config: The configuration for the task.
            model_config: The model configuration for the task.

        Returns:
            The [`BaseTask`][conatus.tasks.base.BaseTask] or a callable that
            returns a [`BaseTask`][conatus.tasks.base.BaseTask]. Note that a
            [`BaseTask`][conatus.tasks.base.BaseTask] will never actually be
            returned, since it's an abstract class; a subclass of
            [`BaseTask`][conatus.tasks.base.BaseTask] will always be returned.
        """

        def wrapper(fn: Callable[Ps2, R2]) -> BaseTask[R2, Ps2]:
            return cast(
                "BaseTask[R2, Ps2]",
                cls(
                    cast("Callable[Ps, R]", fn),
                    actions=actions,
                    agent_cls=agent_cls,
                    config=config,
                    model_config=model_config,
                ),
            )

        if fn is None:
            return wrapper
        return wrapper(fn)


class StrictlyTypedBaseTask(BaseTask[R, Ps], ABC):
    """A task that is strictly typed.

    This is a convenience class to make type-checkers happy, but it is
    equivalent in functionality to the non-generic [`BaseTask`
    ][conatus.tasks.base.BaseTask].
    """

    def __init__(
        self,
        description: str,
        name: str = "my_task",
        actions: Sequence[RawAction] | ActionStarterPack | None = None,
        *,
        inputs: TypeCollection | TypeOfType | None = None,
        outputs: TypeCollection | type[R] | None = None,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | None = None,
        config: TaskConfig | None = None,
        model_config: ModelConfig | SimpleDict | None = None,
        agent_cls: type[BaseAgent] | None = None,
        mock_responses: list[AIResponse] | None = None,
    ) -> None:
        """Initialize the task.

        The difference between this class and the [`BaseTask`
        ][conatus.tasks.base.BaseTask] class is purely for type-checking
        purposes: it expects the actions to be instances or class instances
        of the [`Action`][conatus.actions.action.Action] class. It will
        not raise an error if that happens, though.

        Args:
            description: The description of the task.
            name: The name of the task.
            actions: The actions to perform.
            inputs: The inputs to the task. Can be a list of type hints, a
                dictionary of type hints, a single type hint,
                or None. If you don't provide any inputs, or pass None,
                you will not be able to pass any variables to the task,
                or the recipe that you will generate from it.
                If you want to specify specific variables instead of type
                hints, you can use the `starting_variables` parameter instead.
            outputs: The expected output of the task. It should either be a
                dictionary of format {output_name: output_type}, a list of
                output types, a single output type, or None. If None,
                it will be up to the LLM to determine the expected output.
                If you want the task to return `None`, you need to provide
                an empty list or dictionary. If you pass a singleton type,
                it will be considered as the expected output of the task.
            starting_variables: The variables to start with. Can be a list of
                variables, or a dictionary of variables, or None. This
                parameter is mutually exclusive with the `inputs` parameter.
                We don't allow single values for the starting variables in order
                to reduce ambiguity (e.g. if you pass a list of two items,
                should we consider it as a single variable or as two variables?)
            config: The task configuration, as a dictionary. Many other
                values can also be set in the keyword arguments, and will
                override the values set in the `config` dictionary.
            model_config: The model configuration, as a dictionary. This will
                override any model configuration set in the classes that will
                be used to generate the task.
            agent_cls: The class of the agent to use for the task.
            mock_responses: The mock responses to use for the task. Useful for
                testing.
        """
        super().__init__(
            description=description,
            name=name,
            actions=actions,
            inputs=inputs,
            outputs=outputs,
            starting_variables=starting_variables,
            config=config,
            agent_cls=agent_cls,
            mock_responses=mock_responses,
            model_config=model_config,
        )


def parse_callable_for_task(
    fn: Callable[Ps, R],
) -> tuple[
    str,
    str,
    OrderedDict[str, tuple[TypeOfType, ParamKind, bool, str]],
    OrderedDict[str, tuple[TypeOfType, str]],
]:
    """Parse the callable for the task.

    Returns:
        (str): The name of the task.
        (str): The description of the task.
        (dict[str, tuple[TypeOfType, ParamKind, bool, str]]): The inputs of the
            task with their type, kind (positional, keyword, or
            positional-only), whether they are required, and the description
            of the parameter.
        (dict[str, TypeOfType]): The outputs of the task.
    """
    function_info = extract_function_info(fn)
    outputs: OrderedDict[str, tuple[TypeOfType, str]]
    if not isinstance(function_info.returns, list):
        if function_info.returns.type_hint in {None, NoneType}:
            outputs = OrderedDict[str, tuple[TypeOfType, str]]()
        elif function_info.returns.type_hint == Any:
            outputs = OrderedDict({"result": (Any, "The result of the task.")})
        else:
            outputs = OrderedDict(
                {
                    "result": (
                        function_info.returns.type_hint,
                        function_info.returns.description or "",
                    )
                }
            )
    else:
        raw_outputs = cast(
            "OrderedDict[str, TypeOfType]",
            RuntimeState._process_list(  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
                in_or_outputs=[
                    return_.type_hint for return_ in function_info.returns
                ],
                kind_of_in_outputs="output_types",
                max_var_repr_len=None,
                expected_input_types=None,
            )[0],
        )
        outputs = OrderedDict(
            {
                name: (output_type, return_info.description or "")
                for (name, output_type), return_info in zip(
                    raw_outputs.items(), function_info.returns, strict=True
                )
            }
        )
    inputs = OrderedDict(
        {
            param_name: (
                param_info.type_hint,
                param_info.kind,
                param_info.is_required,
                param_info.description or "<no description>",
            )
            for param_name, param_info in function_info.parameters.items()
        }
    )
    description = function_info.description or ""
    return fn.__name__, description, inputs, outputs
