"""Base abstract classes for [`Task`][conatus_core.tasks.default.Task]."""
# Fine to have to many arguments in function def
# ruff: noqa: PLR0913

from __future__ import annotations

import sys
from abc import ABC
from collections import OrderedDict
from typing import TYPE_CHECKING, Generic, ParamSpec, cast, overload

from conatus_common._types import ParamType, SimpleDict, TypeOfType
from conatus_common.io.file import FileWriter, OutputType
from conatus_common.logger import logger

from conatus_core.agents.base import BaseAgent
from conatus_core.parsing.actions import (
    add_additional_and_default_actions,
    add_termination_action,
    process_user_provided_actions,
)
from conatus_core.runtime.state import RuntimeState
from conatus_core.tasks.callable_parsing import (
    parse_callable_for_task,
)
from conatus_core.tasks.callable_parsing.definition import (
    TypeCollection,
    init_definition_decorated,
    init_definition_not_decorated,
)
from conatus_core.tasks.callable_parsing.parse_outputs import (
    convert_to_output_form,
)
from conatus_core.tasks.callable_parsing.runtime import (
    generate_state_and_runtime,
)
from conatus_core.tasks.config import ConsolidatedTaskConfig, TaskConfig
from conatus_core.tasks.definition import (
    TaskDefinition,
    UninitializedTaskArguments,
)
from conatus_core.tasks.run import CompleteRunData

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from conatus_llm.config import ModelConfig
    from conatus_llm.inputs_outputs.response import AIResponse
    from toolslurp.action import Action
    from toolslurp.raw_action import RawAction
    from toolslurp.starter_packs import ActionStarterPack

    from conatus_core.runtime.runtime import Runtime
    from conatus_core.runtime.variable import RuntimeVariable
    from conatus_core.tasks._types import ExpectedInputForm, ExpectedOutputForm
    from conatus_core.tasks.run import CompleteRunData, RunData

# TypeVar(..., default=...) is only available in Python 3.13 and later.
if sys.version_info >= (3, 13):
    from typing import TypeVar  # pyright: ignore[reportUnreachable]
else:  # pragma: no cover
    from typing_extensions import TypeVar

# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53


Ps = ParamSpec("Ps")
"""Type variable for the task parameters (or inputs)."""

R = TypeVar("R", bound=ParamType)
"""Type variable for the task result."""

Ps2 = ParamSpec("Ps2")
"""Type variable for the task parameters (or inputs).

This type variable is used when the user creates a task with [`from_function`
][conatus_core.tasks.base.BaseTask.from_function], while [`Ps`
][conatus_core.tasks.base.Ps] is used when the user creates a task with the
constructor.
"""

R2 = TypeVar("R2", bound=ParamType)
"""Type variable for the task result.

This type variable is used when the user creates a task with [`from_function`
][conatus_core.tasks.base.BaseTask.from_function], while
[`R`][conatus_core.tasks.base.R]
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


class BaseTask(ABC, Generic[R, Ps]):
    """Base class for [`Task`][conatus_core.tasks.default.Task] implementations.

    !!! warning "Not meant to be used directly"

        If you are an end-user, you should use the [`Task`
        ][conatus_core.tasks.default.Task] class instead. This class is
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
    of the [`BaseTask`][conatus_core.tasks.base.BaseTask] subclass.

    [`TaskDefinition`][conatus_core.tasks.definition.TaskDefinition] can be
    subclassed to add additional information to the task; the downside, of
    course, is that lower classes such as [`BaseAgent`
    ][conatus_core.agents.base.BaseAgent] will have to be updated to support the
    new
    information.
    """

    config: ConsolidatedTaskConfig
    """The task configuration.

    The user can provide a [`TaskConfig`][conatus_core.tasks.config.TaskConfig]
    dictionary when instantiating a [`Task`][conatus_core.tasks.default.Task].
    The [`config`][conatus_core.tasks.base.BaseTask.config] attribute is a
    [`ConsolidatedTaskConfig`][conatus_core.tasks.config.ConsolidatedTaskConfig]
    instance, which contains the user-provided values, as well as the default
    values.

    For more information, see [`ConsolidatedTaskConfig`
    ][conatus_core.tasks.config.ConsolidatedTaskConfig].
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

    _uninitialized_args: UninitializedTaskArguments
    """The uninitialized task arguments.

    This is used when the task is not yet initialized, but this is not something
    that should be exposed to the user.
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
        from conatus_core.tasks.default import Task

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
        # Overload 1 (or 2): A decorator without arguments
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
        user_actions = process_user_provided_actions(
            actions or [],
            accepts_empty_actions_parameter=self.accepts_empty_actions_parameter,
        )
        user_provided_actions_keys = [action.name for action in user_actions]
        all_actions = add_additional_and_default_actions(
            user_actions, additional_actions=self.additional_actions()
        )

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
            self.definition = init_definition_decorated(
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
            self.definition = init_definition_not_decorated(
                name=name,
                description=description,
                inputs=inputs,
                outputs=outputs,
                starting_variables=starting_variables,
                all_actions=all_actions,
                user_provided_actions_keys=user_provided_actions_keys,
                max_var_repr_len=self.config.max_var_repr_len,
            )

        if isinstance(agent_cls, BaseAgent):
            msg = (  # type: ignore[unreachable]
                "The 'agent_cls' parameter must be a class, not an instance. "
                "In other words, instead of doing "
                "`task(..., agent_cls=MyAgent())`,"
                " you should do `task(..., agent_cls=MyAgent)`."
            )
            raise TypeError(msg)

        self.agent_cls = agent_cls or self.agent_cls

        self.agent = self.agent_cls(  # type: ignore[abstract]
            task=self,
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
        state, runtime = generate_state_and_runtime(
            task=cast("BaseTask[ParamType, ...]", self),
            args=cast("list[ParamType]", args),  # pyright: ignore[reportInvalidCast]
            **kwargs,  # type: ignore[arg-type]
        )
        state, runtime = self.prepare_state_and_runtime(state, runtime)
        run_data = self.agent.run(runtime=runtime, run_writer=run_writer)
        run_data = self.postprocess_run_data(run_data)
        self.write_recipe(run_data, run_writer)
        logger.info("Cost of the task: %s", run_data.cost)
        self.task_runs.append(run_data)
        return cast(
            "R", convert_to_output_form(self.definition, run_data.result)
        )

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

    def write_recipe(
        self, run_data: CompleteRunData, run_writer: FileWriter
    ) -> None:
        """Write the recipe to the run writer.

        This method can be overridden by the user in the task class.

        Args:
            run_data: The run data to write the recipe to.
            run_writer: The run writer to write the recipe to.
        """
        recipe_code = run_data.recipe.to_code(self.definition)
        if recipe_code is None:
            return
        run_writer.write(
            data=recipe_code,
            file_name="recipe.py",
            output_type=OutputType.OUT,
        )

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
                    agent_cls = cast(
                        "type[BaseAgent[R2, Ps2]]",
                        self._uninitialized_args.agent_cls,
                    )

                return self.from_function(
                    func,
                    actions=actions,
                    config=config,
                    model_config=model_config,
                    agent_cls=agent_cls,
                )
            args = (func, *args)  # type: ignore[unreachable]  # pyright: ignore[reportUnreachable]
        return self.run(*args, **kwargs)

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
                ][toolslurp.action.Action] instances or class instances,
                or functions that can be converted to an action, or
                [`ActionStarterPack`
                ][toolslurp.starter_packs.ActionStarterPack]
                instances, or a combination of all of them.
                It can also be an [`ActionStarterPack`
                ][toolslurp.starter_packs.ActionStarterPack] instance.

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
        processed_user_provided_actions = process_user_provided_actions(
            actions,
            accepts_empty_actions_parameter=self.accepts_empty_actions_parameter,
        )
        all_actions = add_additional_and_default_actions(
            user_provided_actions=processed_user_provided_actions,
        )
        all_actions = add_termination_action(
            all_actions,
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
        agent_cls: type[BaseAgent[R2, Ps2]] | None = None,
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
        agent_cls: type[BaseAgent[R2, Ps2]] | None = None,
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
        agent_cls: type[BaseAgent[R2, Ps2]] | None = None,
        config: TaskConfig | None = None,
        model_config: ModelConfig | SimpleDict | None = None,
    ) -> BaseTask[R2, Ps2] | Callable[[Callable[Ps2, R2]], BaseTask[R2, Ps2]]:
        """Create a [`Task`][conatus_core.tasks.default.Task] from a function.

        Args:
            fn: The function to wrap in a task.
            actions: The actions to add to the task.
            agent_cls: The class of the agent to use for the task.
            config: The configuration for the task.
            model_config: The model configuration for the task.

        Returns:
            The [`BaseTask`][conatus_core.tasks.base.BaseTask] or a callable
            that
                returns a [`BaseTask`][conatus_core.tasks.base.BaseTask]. Note
                that a
                [`BaseTask`][conatus_core.tasks.base.BaseTask] will never
                actually be
                returned, since it's an abstract class; a subclass of
                [`BaseTask`][conatus_core.tasks.base.BaseTask] will always be
                returned.
        """

        def wrapper(fn: Callable[Ps2, R2]) -> BaseTask[R2, Ps2]:
            return cast(
                "BaseTask[R2, Ps2]",
                cls(
                    cast("Callable[Ps, R]", fn),  # type: ignore[arg-type]
                    actions=actions,
                    agent_cls=agent_cls,  # pyright: ignore[reportArgumentType]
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
    ][conatus_core.tasks.base.BaseTask].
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
        agent_cls: type[BaseAgent[R, Ps]] | None = None,
        mock_responses: list[AIResponse] | None = None,
    ) -> None:
        """Initialize the task.

        The difference between this class and the [`BaseTask`
        ][conatus_core.tasks.base.BaseTask] class is purely for type-checking
        purposes: it expects the actions to be instances or class instances
        of the [`Action`][toolslurp.action.Action] class. It will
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
