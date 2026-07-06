"""`Action` class."""

# Fine to have to many public methods in Action class
# ruff: noqa: PLR0904

from __future__ import annotations

import copy
import json
import re
import sys
from collections.abc import Callable
from typing import TYPE_CHECKING, Generic, ParamSpec, TypeVar, cast, overload

from conatus_common._types import FunctionDefinition, FunctionType, ParamType
from conatus_common.common_processing import check_name_is_not_reserved
from conatus_common.logger import logger
from pydantic import BaseModel, ValidationError

from toolslurp.exceptions import (
    ActionFunctionInferenceFoundMultipleFunctionsError,
    ActionFunctionNotFoundError,
    ActionParamValidationError,
    MultipleActionFunctionsError,
    OpenAIStrictCastError,
)
from toolslurp.json_schema import generate_openai_json_schema
from toolslurp.retrievability import (
    ActionOriginType,
    MaybeRetrievableActionInfo,
    NonRetrievableActionInfo,
    RetrievabilityInstructions,
    RetrievableActionInfo,
)
from toolslurp.utils.function_info_types import (
    FunctionInfo,
    FunctionPydanticModels,
    ReturnInfo,
)
from toolslurp.utils.schema_extraction import (
    extract_function_info,
    generate_pydantic_models,
)
from toolslurp.utils.type_hint_handling import (
    is_json_serializable_value,
)
from toolslurp.utils.validation import check_params

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections import OrderedDict
    from typing import Literal

    from conatus_common.runtime_protocols import RuntimeState

ACTION_BASE_CLASSES: set[str] = {"Action", "TypedAction", "UntypedAction"}

# ParamSpec for the `TypedAction` class that represents the input parameters
# of an action function.
P = ParamSpec("P")
Ps = ParamSpec("Ps")
# TypeVar for the return type of an action function.
R = TypeVar("R")

# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53


def is_action_function(func: Callable[Ps, ParamType]) -> bool:
    """Internal function to check if a function is an action function.

    To be used in conjunction with [`@Action.function`](
    ../api/action.md#toolslurp.action.Action.function) and
    [`mark_action_function`][toolslurp.action.mark_action_function]

    ```python
    from toolslurp.action import is_action_function, Action

    class MyAction(Action):

        @Action.function
        def my_action(self, a: int, b: int) -> int:
            return a + b

    assert is_action_function(MyAction.my_action)  # True
    ```

    Args:
        func: The function to check.

    Returns:
        True if the function is an action function, False otherwise.
    """
    return hasattr(func, "__is_action_function")


# We use this type variable to represent the type of the action function.
# This is used in `action_function` and `Action.function` to signify
# that they are passthrough functions.
F = TypeVar("F")


def mark_action_function(func: F) -> F:
    """Internal function to mark a method as an action function.

    Can be used in conjunction with [`is_action_function`](
    ../api/action.md#toolslurp.action.is_action_function) and
    [`@Action.function`][toolslurp.action.Action.function]

    ```python
    from toolslurp.action import mark_action_function, is_action_function

    def a_function(a: int, b: int) -> int:
        return a + b

    assert not is_action_function(a_function)  # False
    assert is_action_function(mark_action_function(a_function))  # True
    ```
    Args:
        func: The function that the action will call.

    Returns:
        The same function that was passed as an argument.
    """
    func.__is_action_function = True  # type: ignore[attr-defined] # pyright: ignore[reportAttributeAccessIssue]
    return func


def to_snake_case(name: str) -> str:
    """Convert a camel case string to snake case.

    See: https://stackoverflow.com/questions/1175208/

    Args:
        name: The camel case string to convert.

    Returns:
        The snake case string.
    """
    pattern = re.compile(r"(?<!^)(?=[A-Z])")
    return pattern.sub("_", name).lower()


def determine_always_available(
    function_info: FunctionInfo,
) -> tuple[bool, list[str]]:
    """Determine what the action needs to be available.

    Args:
        function_info: The function info.

    Returns:
        (bool): True if the action is always available, False otherwise.
        (list[str]): The discriminator keys if the action is sometimes
            available, an empty list otherwise.
    """
    always_available = True
    discriminator_keys: list[str] = []
    for param_name, param in function_info.parameters.items():
        is_discriminator = param.is_required and not param.is_json_serializable
        if is_discriminator:
            discriminator_keys.append(f"{function_info.fn_name}${param_name}")
            always_available = False
    return always_available, discriminator_keys


class ActionBlueprint(type):
    """Metaclass for the `Action` base classes.

    This metaclass will be called whenever an `Action` class (not an instance)
    will be defined. Note that this will be called even for subclasses at
    class creation time. (At class instantiation type, it's `Action.__new__`
    that should be called.)
    """

    # NOTE: This function does not check for the presence of the
    # `__is_action_function` in attributes of the base classes of the action
    # method. (This is different from the MRO, by the way: base classes are
    # just the classes that are passed as parameters when creating the
    # class.) This could be implemented later if need be, since we
    # obviously have access to the bases in `ActionBlueprint.__new__`.

    @staticmethod
    def identify_action_function(
        name: str,
        namespace: dict[str, ParamType],
    ) -> Callable[Ps, ParamType]:
        """Identify the action function in the class namespace.

        The rules are the following:
        1. If there's only one executable method defined, it's the action
           function.
        2. Otherwise, it there's one function marked as an action function,
           it's the action function.
        3. Otherwise, raise an error.

        We use the `__is_action_function` attribute to identify the action
        function. This attribute is added by the `@Action.function` decorator.

        Unfortunately, there's no easy way to implement this logic in the
        `@Action.function` decorator, since we're dealing at this stage with
        classes that haven't been fully created. So we have to wait until
        we are in the metaclass to do this check.

        Args:
            name: The class name. It can't be retrieved from namespace.
            namespace: The class namespace

        Returns:
            The action function.

        Raises:
            ActionFunctionNotFoundError: If no action function was found in the
                class namespace.
            MultipleActionFunctionsError: If multiple action functions were
                found in the class namespace.
            ActionFunctionInferenceFoundMultipleFunctionsError: If multiple
                functions were found in the class namespace, and none of them
                are marked as an action function.
        """
        action_functions: list[Callable[Ps, ParamType]] = []
        all_functions: list[Callable[Ps, ParamType]] = []

        for value in namespace.values():
            if isinstance(value, Callable):  # type: ignore[arg-type]
                cast_value = cast("Callable[Ps, ParamType]", value)
                if is_action_function(cast_value):
                    action_functions.append(cast_value)
                all_functions.append(cast_value)

        len_action_functions = len(action_functions)
        len_all_functions = len(all_functions)

        # First, only deal with action functions
        # If there's only one action function, return it
        if len_action_functions == 1:
            return action_functions[0]
        # If there's more than one action function, raise an error
        if len_action_functions > 1:
            raise MultipleActionFunctionsError(name, action_functions)

        # If there's only one function, return it
        if len_all_functions == 1:
            return all_functions[0]
        # If there's more than one function, raise an error
        if len_all_functions > 1:
            raise ActionFunctionInferenceFoundMultipleFunctionsError(
                name, all_functions
            )

        raise ActionFunctionNotFoundError(name)

    @staticmethod
    def process_retrievability(
        origin_type: ActionOriginType, origin_module: str, origin_qualname: str
    ) -> MaybeRetrievableActionInfo:
        """Process the retrievability of the action.

        This is used to determine if the action can be retrieved in recipes.
        Essentially, it asks the following question: if I were to run
        `from origin_module import origin_qualname`, would it work? This is
        necessary because if we were to run the recipe, we would need to import
        the action somehow.

        There are two reasons why it might not work:
        - The action is defined in a `<locals>` namespace.
        - The action is defined in a module that is not importable, such as
          the Python REPL or a Jupyter notebook.

        Args:
            origin_type: The origin of the action.
            origin_module: The module where the action was originally defined.
            origin_qualname: The fully qualified name of the action as
                originally defined.

        Returns:
            (MaybeRetrievableActionInfo): The retrievability info.
        """
        if "<locals>" in origin_qualname:
            return NonRetrievableActionInfo(
                origin_type=origin_type,
                recipe_retrievable=False,
                reason_why_not_retrievable="within_locals",
                origin_module=origin_module,
                origin_qualname=origin_qualname,
            )
        if origin_module == "__main__":
            return NonRetrievableActionInfo(
                origin_type=origin_type,
                recipe_retrievable=False,
                reason_why_not_retrievable="within_main",
                origin_module=origin_module,
                origin_qualname=origin_qualname,
            )
        return RetrievableActionInfo(
            origin_type=origin_type,
            recipe_retrievable=True,
            reason_why_not_retrievable=None,
            origin_module=origin_module,
            origin_qualname=origin_qualname,
        )

    @staticmethod
    def detect_action_function_in_bases(bases: tuple[type, ...]) -> bool:
        """Check if an action function is present in the base classes.

        To be clear, the check is very crude: we just look for the presence
        of the `_action_function` attribute in the base classes.

        Args:
            bases: Base classes of the class being created. Does not need
                to be only `Action` subclasses.

        Returns:
            True if an action function is found in the base classes, False
                otherwise.
        """
        return any(hasattr(base, "_action_function") for base in bases)

    def __new__(
        cls,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, ParamType],
    ) -> type:
        """Create a new Action class or subclass.

        As part of that process, the action function is identified and stored
        in the class dictionary, unless the class is a base class.

        Args:
            name: Name of the class
            bases: Base classes
            namespace: Class dictionary

        Returns:
            New Action class
        """
        origin_module = str(namespace.get("__module__")) or ""
        origin_qualname = str(namespace.get("__qualname__")) or ""
        retrievability_info = cls.process_retrievability(
            origin_type="subclass",
            origin_module=origin_module,
            origin_qualname=origin_qualname,
        )
        namespace["retrievability_info"] = retrievability_info
        namespace["_intercept_setattr"] = True
        namespace["_changes"] = namespace.get("_changes", {})
        # It's OK for a base class not to have an action function
        if name in ACTION_BASE_CLASSES:
            return super().__new__(cls, name, bases, namespace)
        # Skip all the validation steps if the action function is already there
        has_af_already = namespace.get("action_function") is not None
        inherits_action_function = cls.detect_action_function_in_bases(bases)
        if has_af_already or inherits_action_function:
            return super().__new__(cls, name, bases, namespace)

        func = cls.identify_action_function(name, namespace)  # type: ignore[var-annotated]
        namespace["_action_function"] = func
        override_th_raw = namespace.get("override_type_hint_for_llm")
        override_th = isinstance(override_th_raw, bool) and override_th_raw
        # Normally, this should defer to None if desc == ""
        desc: str | None = (
            str(raw_desc) if (raw_desc := namespace.get("desc")) else None
        )
        function_info = extract_function_info(
            func,
            is_action_function=True,
            override_type_hint_for_llm=override_th,
            desc=desc,
        )
        action_name = cast("str", namespace.get("name", to_snake_case(name)))
        if not namespace.get("_privileged"):
            check_name_is_not_reserved(action_name, kind="action")
        namespace["_name"] = action_name
        function_info.fn_name = action_name
        namespace["_function_info"] = function_info
        namespace["always_available"], namespace["discriminator_keys"] = (
            determine_always_available(function_info)
        )
        pyd_models = generate_pydantic_models(
            function_info=function_info,
            use_test_variables_if_none=True,
        )
        namespace["_pydantic_models"] = pyd_models
        namespace["passive"] = namespace.get("passive", False)
        namespace["runtime_state"] = namespace.get("runtime_state")
        namespace["hide_if_computer_use_mode"] = namespace.get(
            "hide_if_computer_use_mode", False
        )
        force_update_on = namespace.get("force_update_on")
        namespace["force_update_on"] = (
            [force_update_on]
            if isinstance(force_update_on, str)
            else force_update_on
            if force_update_on is not None
            else []
        )

        if namespace.get("strict_mode") is None:
            try:
                _ = generate_openai_json_schema(
                    pyd_models.json_schema,
                    strict_mode=True,
                )
            except OpenAIStrictCastError as e:
                logger.debug(e)
                logger.warning(
                    f"{getattr(func, '__name__', '<no name found>')}"
                    " cannot be represented in "
                    "OpenAI's strict mode, so it will be passed to OpenAI "
                    "in non-strict mode. For more information, set the "
                    "`strict_mode` keyword to `True` and read the errors."
                )
                namespace["strict_mode"] = False
            else:
                namespace["strict_mode"] = True
        else:
            namespace["strict_mode"] = namespace.get("strict_mode")
        # <> generate_pydantic_models(namespace["_function_info"])
        # <> generate_llm_friendly(namespace["_function_info"])
        # TODO(lemeb): Finish this, which means
        # 1. Writing the Pydantic schema for input + output
        # 2. The LLM-friendly version
        # 3. Testing that the I and O are correct with the inputs (thx pydantic)
        # 4. with_config / with_runtime
        # 6. We can move on to better things...
        # CTUS-40

        # Here, super().__new__(*args) is equivalent to type(*args)
        return super().__new__(cls, name, bases, namespace)


X = TypeVar("X", bound="Action")

Y = TypeVar("Y", bound="Action")


class WithConfigDescriptor(Generic[Ps]):
    """Descriptor to set configuration attributes on the class.

    This is not meant to be used directly, but through the `with_config`
    attribute of the `Action` class.
    """

    @staticmethod
    def config_set(instance_or_cls: type[Y] | Y, **kwargs: ParamType) -> None:
        """Set configuration attributes on the class or instance.

        Args:
            instance_or_cls: The class or instance
            **kwargs: Configuration attributes to set on the class or instance
        """
        for k, v in kwargs.items():
            setattr(instance_or_cls, k, v)
            instance_or_cls._changes[k] = v

    def __init__(
        self,
        config_function: Callable[Ps, None],
    ) -> None:
        """Initialize the descriptor and slurp the paramspec."""
        _ = config_function

    @overload
    def __get__(
        self, instance: None, owner: type[Y]
    ) -> Callable[Ps, type[Y]]: ...

    @overload
    def __get__(self, instance: Y, owner: type[Y]) -> Callable[Ps, Y]: ...

    def __get__(
        self, instance: Y | None, owner: type[Y]
    ) -> Callable[Ps, Y | type[Y]]:
        """Get the configuration attributes of the class.

        This method is called when the `with_config` attribute is accessed
        on the class or on an instance of the class. It returns
        a function that will set the configuration attributes on the class
        or on the instance.

        Note that the returned function does not look at the `args` at all.
        You need to pass the configuration attributes as keyword arguments.

        Args:
            instance: The instance of the class, or None if
                accessed on the class.
            owner: The class itself.

        Returns:
            A function that will set the configuration attributes on the
            class or on the instance.
        """

        # TODO(lemeb): Make ActionConfig an actual typed parameter to
        # constrain user behavior
        # CTUS-43
        # Returned when accessed via class: Action.with_config(...)
        def class_with_config(*_: Ps.args, **kwargs: Ps.kwargs) -> type[Y]:
            if "inplace" in kwargs and kwargs["inplace"] is True:
                __ = kwargs.pop("inplace")
                self.config_set(owner, **kwargs)
                return owner

            new_cls = cast(
                "type[Y]",
                type(
                    owner.__name__,
                    (owner,),
                    {**owner.__dict__, "__qualname__": owner.__qualname__},
                ),
            )
            # Removing the pointer to the original class's '_changes'
            # dictionary
            new_cls._changes = new_cls._changes.copy()
            # We manually set the `_changes` dictionary because it doesn't
            # seem like `setattr` triggers `Action.__setattr__`.
            self.config_set(new_cls, **kwargs)
            return new_cls

        if instance is None:
            return class_with_config

        # Returned when accessed via instance: Action().with_config(...)
        def instance_with_config(*_: Ps.args, **kwargs: Ps.kwargs) -> Y:
            if "inplace" not in kwargs or kwargs["inplace"] is False:
                instance_or_instance_copy = copy.deepcopy(instance)
            else:
                instance_or_instance_copy = instance
            # Removing the pointer to the original class's '_changes'
            # dictionary.
            instance_or_instance_copy._changes = (
                instance_or_instance_copy._changes.copy()
            )
            self.config_set(instance_or_instance_copy, **kwargs)
            return instance_or_instance_copy

        return instance_with_config


def _config_args(
    *,
    desc: str | None = None,
    custom_attr: str | None = None,
    inplace: bool = True,
    strict_mode: bool = False,
    override_type_hint_for_llm: bool = False,
) -> None:  # pragma: no cover
    """Dummy function to define configuration attributes.

    Will be slurped by the `with_config` descriptor.
    """
    _ = desc, custom_attr, inplace, strict_mode, override_type_hint_for_llm


class Action(metaclass=ActionBlueprint):
    """Base class for actions.

    !!! warning
        This class should not be instantiated directly. Instead, you should
        create a subclass of `Action` and define an action function within it.

    # Private attributes

    Attributes:
        _action_function: The function that the action will call. This
            function is created automatically if a method in a subclass
            is marked with the `@Action.function` decorator, or if an
            `Action` class is created through the `@action` decorator. This
            is a private attribute and should not be accessed directly.
    """

    # NOTE: The private attributes are not documented automatically. If you
    # want them to be documented, please modify the docstring above accordingly.

    retrievability_info: RetrievableActionInfo | NonRetrievableActionInfo
    """Information about the retrievability of the action.

    If the action is retrievable:
    - this attribute is a [`RetrievableActionInfo`
      ][toolslurp.action.RetrievableActionInfo] instance.
    - the information enables you to retrieve the original action or function
      when recipes are executed.
    - you can use the `get_retrievability_instructions` method to get the
      instructions needed to retrieve the action in a new session.

    If the action is not retrievable:
    - this attribute is a [`NonRetrievableActionInfo`
      ][toolslurp.action.NonRetrievableActionInfo] instance.
    - the information enables you to understand why the action is not
      retrievable.

    This is set automatically by the [`ActionBlueprint`
    ][toolslurp.action.ActionBlueprint] metaclass.
    """

    _intercept_setattr: bool
    """Whether to intercept attribute changes.

    This should be set to True when the instance finishes initialization.
    """

    _changes: OrderedDict[str, ParamType]
    """Changes made to the action."""

    _action_function: Callable[..., ParamType]
    _function_info: FunctionInfo
    _pydantic_models: FunctionPydanticModels

    always_available: bool
    """If True, the action is always available to the agent.

    We determine this automatically by checking if all the parameters of the
    action are either JSON-serializable or optional.

    !!! warning
        Please do not set this attribute manually. If you do so, you risk
        breaking the agent's behavior.
    """

    discriminator_keys: list[str]
    """Keys of the discriminator parameters

    If not empty, the action will be available only if the agent has access to
    variables compatible with the discriminator parameters.
    """

    with_config = WithConfigDescriptor(_config_args)  # pyright: ignore[reportUnannotatedClassAttribute]
    """Descriptor to set configuration attributes on the class.

    # How to use `with_config`

    This meant to be used like a function, and it allows you to set
    configuration attributes on the class.

    You can use it on the class itself, or on an instance of the class:

    ```python
    from toolslurp.action import Action, action_function

    class MyAction(Action):

        desc = "Old description"

        @Action.function
        def my_action(self, a: int, b: int) -> int:
            return a + b

    # Set the configuration attribute on the class
    new_action_class = MyAction.with_config(desc="New description")
    assert new_action_class.desc == "New description"

    # Set the configuration attribute on an instance of the class
    instance = MyAction(direct_execute=False)
    new_instance = instance.with_config(desc="New description")
    assert new_instance.desc == "New description"
    ```

    ??? note "Why is `with_config` an attribute?"

        We use an attribute here because we want to be able to set configuration
        attributes on the class or on an instance of the class. In situations
        like this (where there needs to be a single call that works on both
        the class and the instance), a common pattern is to use a
        **descriptor**. Descriptors essentially hijack attribute access and
        allow you to define custom behavior when an attribute is accessed.

    You can, for now, set any attribute you want on the class. We might
    restrict that functionality in the future, in order to make the behavior
    of `with_config`, and action configuration in general, more predictable.

    # Known issues

    One known issue with `with_config` is that its return type is either
    `Action` or `TypedAction`, depending on what is passed to it. This means
    that type checkers will not recognize your custom subclasses. This is not
    a problem if you don't define custom attributes in the class, but it you do,
    and try to access these attributes on your subclass or an instance thereof,
    the type checker might report attribute access issues. One work around is
    to override the `with_config` attribute in your subclass, like so:

    ```python
    from toolslurp.action import Action, WithConfigDescriptor

    class MyAction(Action):
        with_config: WithConfigDescriptor["MyAction"] = (
            WithConfigDescriptor["MyAction"]()
        )
    ```

    Args:
        inplace (bool): If True, the configuration attributes will be set on the
            class or instance directly, rather than creating a new class or
            instance. **Discouraged**. Defaults to False.
        **kwargs (Any): Configuration attributes to set on the class. For now,
            only the following attributes are supported:
            - `desc`: The description of the action.
            - `inplace`: Whether to set the configuration attributes on the
                class or instance directly, rather than creating a new class or
                instance.
            - `strict_mode`: Whether to use strict mode when passing the action
                to the API.
            - `override_type_hint_for_llm`: Whether to override the type hint
                for the LLM.

    Returns:
        (Action as class or instance): An instance of the class with the
            configuration attributes set, or the class itself if called on
            the class.
    """

    override_type_hint_for_llm: bool = False
    """If True, the type hints of the function will be ignored and replaced
    by a more LLM-friendly version.
    """

    desc: str = ""
    """A small, LLM-friendly description of the action."""

    strict_mode: bool
    """Whether to use strict mode when passing the action to the API.

    Mostly relevant for OpenAI.
    """

    passive: bool = False
    """Whether the action is passive.

    A passive action helps the LLM understand the state of the world mid-run
    (think of diagnostic helpers like `inspect_at`), but is useless for the
    runtime to replay. It may return a value, and that value is surfaced to
    the model like any other result. However, using the action during a run
    will not add it to the [`Recipe`][conatus_core.recipes.recipe.Recipe]:
    the step is excluded from the compiled, model-free code -- unless a
    recorded step references one of its result variables, in which case the
    step is kept so that the generated code stays runnable.
    """

    hide_if_computer_use_mode: bool = False
    """Hide this action if the AI uses computer use mode.

    This is meant so not as to confuse the AI by offering actions that
    conflict with the native capabilities of the computer use mode.
    """

    is_termination_action: bool = False
    """Flag to indicate if the action is a termination action.

    This is used to indicate that the action is a termination action, i.e. an
    action that generally doesn't execute anything, but rather signals the end
    of the conversation.
    """

    runtime_state: RuntimeState | None
    """Pointer to the runtime state, if available."""

    force_update_on: list[str]
    """Names of the input variables that will be checked for changes."""

    @property
    def function_info(self) -> FunctionInfo:
        """The function info of the action.

        ```python
        from conatus import action

        @action
        def double(x: int = 0) -> int:
            \"\"\"Double the input.

            Args:
                x: The input to double.

            Returns:
                The double of the input.
            \"\"\"
            return x * 2

        print(double.function_info.pretty_print())
        # Function info:
        # - Name: 'double'
        # - Description: 'Double the input.'
        # - Parameter x:
        #     - Description: The input to double.
        #     - Type hint: <class 'int'> (JSON OK)
        #     -- JSON-serializable subtype: <class 'int'>
        #     -- Type of type hint: <class 'type'>
        #     - Type hint shown to the LLM: 'int'
        #     - Required: True
        #     - Kind of parameter: POSITIONAL_OR_KEYWORD (1)
        #     - Default value: 0
        # - Returns:
        #     - Description: The double of the input.
        #     - Type hint: <class 'int'>
        #     -- Type of type hint: <class 'type'>
        #     - Type hint shown to the LLM: 'int'
        ```
        """  # noqa: D214
        return self._function_info

    @property
    def pydantic_models(self) -> FunctionPydanticModels:
        """The pydantic models of the action.

        The object returned is a [`FunctionPydanticModels`
        ][toolslurp.utils.function_info_types.FunctionPydanticModels]
        instance. From that, you can retrieve the following attributes:

        - [`input_model`
          ][toolslurp.utils.function_info_types.FunctionPydanticModels.input_model]:
          The Pydantic model for the parameters of the action.
        - [`output_model`
          ][toolslurp.utils.function_info_types.FunctionPydanticModels.output_model]:
          The Pydantic model for the output of the action.
        - [`json_schema`
          ][toolslurp.utils.function_info_types.FunctionPydanticModels.json_schema]:
          The Pydantic model for the JSON schema of the action.
        - [`all_fields`
          ][toolslurp.utils.function_info_types.FunctionPydanticModels.all_fields]:
          A dictionary containing all the fields of the action, with their
          name as the key and a tuple of the type and the [`FieldInfo`
          ][pydantic.fields.FieldInfo] instance as the value. This is mostly
          for internal use.
        """
        return self._pydantic_models

    # TODO(lemeb): We might be able to ditch this decorator of either:
    # * Say that `def run()` is the only way to define an action function
    # * Do `@Action.entrypoint` instead
    # * Auto-detect the action function if it's the only method in the class
    # CTUS-58

    @overload
    @classmethod
    def function(cls) -> Callable[[F], F]: ...

    @overload
    @classmethod
    def function(cls, func: None) -> Callable[[F], F]: ...

    @overload
    @classmethod
    def function(cls, func: F) -> F: ...

    @classmethod
    def function(cls, func: F | None = None) -> F | Callable[[F], F]:
        """Decorator to specify an action function within an `Action` subclass.

        This method is not meant to be called directly. This only adds a bit of
        metadata to the function so that the class can later find it and
        properly execute it.

        ```python
        from toolslurp.action import Action

        class MyAction(Action):

            attr0 = 999

            def useful_method(self, a: int) -> int:
                return a + self.attr0

            # Now we know this is the action function
            @Action.function
            def my_action(self, a: int, b: int) -> int:
                return self.useful_method(a) + b

        MyAction(1, 2)  # This will work and return 1002
        ```

        !!! note "Sync functions only"

            This decorator is meant to be used only with sync functions. We'll
            support async functions in the future.

        One of the effects of this decorator is that it will essentially ensure
        that the self argument is removed from the schema we build out of the
        signature and docstring of the function. This is fine 99.9% of the
        times, but if you have defined a static method whose first argument is
        somehow named self, you are going to get unexpected behavior.

        Args:
            func: The function that the action will call.

        Returns:
            The same function that was passed as an argument.
        """
        # NOTE: If we end up allowing users to pass arguments to this decorator,
        # we'll have to use a wrapper function here.
        if func is None:
            return mark_action_function
        return mark_action_function(func)

    @classmethod
    def is_action(
        cls, action: Self | ActionBlueprint | FunctionType
    ) -> Literal["class", "instance", "none"]:
        """Check if the action is an instance or class of `Action`.

        Returns:
            "class" if the action is a class of `Action`, "instance" if it is
                an instance of `Action`, and "none" if it is neither.
        """
        if isinstance(action, Action):
            return "instance"
        if isinstance(action, type) and issubclass(action, Action):
            return "class"
        return "none"

    def __deepcopy__(self: Self, memo: dict[int, Action]) -> Self:
        """Deepcopy the action.

        This method is called when a deep copy of the action is made.

        Args:
            memo: The memo dictionary.

        Returns:
            The deep copy of the action.
        """
        cls = self.__class__  # Extract the class of the object
        result = cls.__new__(cls, direct_execute=False)
        memo[id(self)] = result
        for k, v in self.__dict__.items():  # pyright: ignore[reportAny]
            setattr(
                result,
                k,
                copy.deepcopy(v, memo),  # pyright: ignore[reportAny]
            )
        return result

    def _pydantic_check_before_execution(
        self, *args: ParamType, **kwargs: ParamType
    ) -> dict[str, ParamType | list[ParamType] | dict[str, ParamType]]:
        """Check the parameters of the action function before execution.

        This method is used to check the parameters of the action function
        before execution.

        Args:
            *args: Positional arguments passed to the action function.
            **kwargs: Keyword arguments passed to the action function.

        Raises:
            ActionParamValidationError: If the parameters are not valid.

        Returns:
            The validated arguments.
        """
        logger.debug("Checking params of action %s", self._name)
        input_args_for_pydantic = check_params(
            self.function_info, *args, **kwargs
        )
        logger.debug("Input args for Pydantic: %s", input_args_for_pydantic)
        try:
            _ = self._pydantic_models.input_model(**input_args_for_pydantic)
        except ValidationError as e:
            msg = "Pydantic rejected the input arguments."
            msg += " The arguments are correctly passed, but the values"
            msg += " are not compatible with the expected types."
            msg += f"\n- Input arguments: {input_args_for_pydantic}"
            msg += f"\n- Errors: {e.errors()}"
            raise ActionParamValidationError(msg) from e
        logger.debug("Pydantic accepted the input arguments, executing...")
        # We remove the `self` argument from the input arguments.
        return {k: v for k, v in input_args_for_pydantic.items() if k != "self"}

    def _maybe_force_variable_update(
        self,
        **parsed_kwargs: ParamType | list[ParamType] | dict[str, ParamType],
    ) -> None:
        """Maybe force a variable update.

        Args:
            parsed_kwargs: The keyword arguments passed to the action
                function, meaning that positional arguments should be
                mapped to their name.
        """
        for var_name in self.force_update_on:
            logger.debug("Force updating variable '%s'", var_name)
            logger.debug("Parsed kwargs: %s", parsed_kwargs)
            if var_name in parsed_kwargs:
                self.force_variable_update(parsed_kwargs[var_name])
                logger.debug("Variable '%s' updated", var_name)
            else:
                logger.debug("Variable '%s' not found in kwargs", var_name)

    def _execute(
        self,
        *args: ParamType,
        **kwargs: ParamType,
    ) -> ParamType:
        """Wrapper for the action function.

        This wrapper is used to call the action function, and optionally
        perform pre- and post-processing on the arguments (e.g. type checking).

        Args:
            *args: Positional arguments passed to the action function.
            **kwargs: Keyword arguments passed to the action function.

        Returns:
            The result of the action function.
        """
        parsed_kwargs = self._pydantic_check_before_execution(*args, **kwargs)
        result = self._action_function(*args, **kwargs)
        self._maybe_force_variable_update(**parsed_kwargs)
        return result

    @overload
    def __new__(
        cls,
        *args: ParamType,
        direct_execute: Literal[False],
        **kwargs: ParamType,
    ) -> Self: ...

    @overload
    def __new__(  # type: ignore[misc]
        cls,
        *args: ParamType,
        direct_execute: Literal[True],
        **kwargs: ParamType,
    ) -> ParamType: ...

    @overload
    def __new__(  # type: ignore[misc]
        cls,
        *args: ParamType,
        direct_execute: bool = True,
        **kwargs: ParamType,
    ) -> ParamType: ...

    def __new__(  # type: ignore[misc]
        cls,
        *args: ParamType,
        direct_execute: bool = True,
        **kwargs: ParamType,
    ) -> ParamType | Self:
        """Create a new Action instance.

        This method is called when a new instance of an `Action` class is
        created. It will call the action function with the arguments passed and
        return the result, or the instance itself if `direct_execute` is set to
        False.

        Args:
            *args: Positional arguments passed to the action function.
            direct_execute: If True, the action function will be called with
                the arguments passed to the constructor. If False, the instance
                will be returned.
            **kwargs: Keyword arguments passed to the action function.

        Returns:
            The result of the action function if `direct_execute` is True, or
            the instance itself otherwise.
        """
        # Equivalent to calling `object.__new__(cls)`
        instance = super().__new__(cls)
        instance.__init__(*args, **kwargs)  # type: ignore[misc]
        if direct_execute:
            return cls._execute(instance, *args, **kwargs)
        return cast("Action", instance)

    def __call__(self, *args: ParamType, **kwargs: ParamType) -> ParamType:
        """Call the action function.

        This is a convenience method that allows you to call the action
        function directly on the instance of the `Action` class.

        This method does not check whether the underlying action function is
        async or not; you have to deal with that yourself.

        ```python
        from toolslurp.action import action

        @action
        async def async_action(x: int) -> int:
            return x

        x = 10

        assert await async_action(x) == x

        @action
        def sync_action_2(x: int) -> int:
            return x

        assert sync_action_2(x) == x
        ```

        Args:
            *args: Positional arguments passed to the action function.
            **kwargs: Keyword arguments passed to the action function.

        Returns:
            The result of the action function.
        """
        return type(self)._execute(self, *args, **kwargs)

    @override
    def __setattr__(self, name: str, value: ParamType) -> None:
        """Set an attribute on the instance.

        We use this function to intercept attribute changes.

        Args:
            name: The name of the attribute.
            value: The value of the attribute.
        """
        skip_intercept_for = [
            "_intercept_setattr",
            "_changes",
            "retrievability_info",
            "__orig_class__",
            "_action_function",
            "_function_info",
            "_pydantic_models",
            "runtime_state",
        ]
        if self._intercept_setattr and name not in skip_intercept_for:
            if not is_json_serializable_value(value) and isinstance(
                self.retrievability_info, RetrievableActionInfo
            ):
                self.retrievability_info = (
                    self.retrievability_info.change_to_non_retrievable(
                        "changes_not_json_serializable"
                    )
                )
            self._changes[name] = value
        super().__setattr__(name, value)

    def execute(self, *args: ParamType, **kwargs: ParamType) -> ParamType:
        """Explicit execution of the action function.

        This is useful if you've created an instance of an `Action` class with
        `direct_execute=False` and you want to execute the action function
        afterwards. This is also a way to make type checkers happy.

        ```python
        from toolslurp.action import Action

        class MyAction(Action):

            @Action.function
            def my_action(self, a: int, b: int) -> int:
                return a + b

        assert MyAction(1, 2) == 3  # This will work like a function call...

        # ... unless you want to separate it in two steps
        instance = MyAction(direct_execute=False)
        assert type(instance) == MyAction
        assert instance.execute(1, 2) == 3
        ```

        Args:
            *args: Positional arguments passed to the action function.
            **kwargs: Keyword arguments passed to the action function.

        Returns:
            The result of the action function.
        """
        return self._execute(*args, **kwargs)

    @property
    def name(self) -> str:
        """The name of the action function.

        It is automatically set at class creation time:
        - If the class is created through the `@action` decorator, the name will
        be the name of the function that was decorated.
        - If the class is created through the `Action` class, the name will be
        the snake case version of the class name.

        It can also be set manually, as long as it is not in the list of
        reserved action names.
        """
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        check_name_is_not_reserved(value, kind="action")
        self._name: str = value
        # Regenerate the Pydantic models
        self._function_info.fn_name = value
        self.always_available, self.discriminator_keys = (
            determine_always_available(self._function_info)
        )
        self._pydantic_models = generate_pydantic_models(
            self._function_info,
            use_test_variables_if_none=True,
        )

    def get_openai_schema(self, *, strict_mode: bool) -> FunctionDefinition:
        """The OpenAI schema of the action function.

        This method is meant to be used if you want to explicitly pass the
        `strict_mode` argument to the `get_openai_schema` method. Otherwise,
        you should use the `openai_schema` property. This is why `strict_mode`
        is a required argument.

        Args:
            strict_mode: If True, the schema will be generated in strict mode.
                If False, the schema will be generated in non-strict mode.

        Returns:
            The OpenAI schema of the action function.
        """
        return generate_openai_json_schema(
            self.json_schema,
            strict_mode=strict_mode,
        )

    @property
    def openai_schema(self) -> FunctionDefinition:
        """The OpenAI schema of the action function."""
        return self.get_openai_schema(strict_mode=self.strict_mode)

    @property
    def json_schema(self) -> type[BaseModel]:
        """The Pydantic model of the JSON schema of the action.

        To print it more fully, you can use Pydantic's `model_json_schema`
        method:

        ```python
        from conatus import action

        @action
        def my_action(x: int) -> int:
            return x

        print(my_action.json_schema.model_json_schema())
        ```
        """
        return self._pydantic_models.json_schema

    @property
    def input_model(self) -> type[BaseModel]:
        """The Pydantic model to validate the input arguments of the action."""
        return self._pydantic_models.input_model

    def pretty_function_info(self) -> None:  # pragma: no cover
        """Pretty-print the function information."""
        print(self._function_info.pretty_print(colors=True))  # noqa: T201

    @staticmethod
    def _to_ith(i: int) -> str:
        """Convert an integer to its ordinal form.

        Args:
            i: The integer to convert.

        Returns:
            The ordinal form of the integer.
        """
        suffixes = {1: "st", 2: "nd", 3: "rd"}
        return f"{i + 1}{suffixes.get(i + 1, 'th')}"

    def get_maybe_recipe_retrievability_warnings(
        self,
        i: int,
        *,
        with_first_message: bool = True,
    ) -> str | None:
        """Generate a warning message if the action is not retrievable.

        Useful when are creating an [`Agent`][conatus_core.agents.Agent]
        and want to display the warnings then.

        Args:
            i: The index of the action in the list of actions
            with_first_message: If True, the first message will be included.
                Defaults to True.

        Returns:
            The warning message if the action is not retrievable, or None
            otherwise.
        """
        msg = (
            (
                "\n⚠️IMPORTANT: You can run the agent, but you will NOT be"
                " able to write a recipe with it.\n"
                "This is because you have at least one action that cannot"
                " be retrieved:\n\n"
            )
            if with_first_message
            else ""
        )
        if isinstance(self.retrievability_info, NonRetrievableActionInfo):
            msg += f"- {self.retrievability_info.origin_qualname} "
            msg += f"({self._to_ith(i)} in your list)\n"
            match self.retrievability_info.reason_why_not_retrievable:
                case "within_locals":
                    msg += (
                        "  It is within the locals of a function. \n"
                        "  You will not be able to write a recipe with it "
                        "unless you move it outside of that function."
                    )
                case "within_main":  # pragma: no cover
                    msg += (
                        "  It is within the main block of a script. \n"
                        "  You will not be able to write a recipe with it "
                        "unless you move it to a file."
                    )
                case "changes_not_json_serializable":  # pragma: no branch
                    msg += (
                        "  Some of its attributes have changed, and "
                        "these new attributes are not JSON serializable.\n"
                        "  You will not be "
                        "able to write a recipe with it unless you: \n"
                        "    1. Do not perform any changes to the action's "
                        "attributes before passing it to the agent, \n"
                        "    2. If you do need to perform changes,"
                        " make sure "
                        "that the new values are JSON serializable."
                    )
            return msg
        return None

    def get_maybe_recipe_retrievability_instructions(
        self,
    ) -> RetrievabilityInstructions | None:
        """Get the retrievability instructions for the action.

        If the action is not retrievable, returns None.

        In general, there should be no surprises with this method. If you
        have established that the action is retrievable, (by asserting that
        [`action.retrievability_info`
        ][toolslurp.action.Action.retrievability_info] is an instance of
        [`RetrievableActionInfo`
        ][toolslurp.retrievability.RetrievableActionInfo]),
        then you should be sure that this method will the instructions.
        Nevertheless, if the JSON serialization of the changes fails,
        we will raise a `TypeError`.

        Returns:
            The retrievability instructions for the action, or None if the
            action is not retrievable.

        Raises:
            TypeError: If the changes are not JSON serializable.
        """
        if isinstance(self.retrievability_info, RetrievableActionInfo):
            try:
                changes_json = json.dumps(self._changes)
            except TypeError as e:
                msg = (
                    "Even though the action is marked as retrievable, "
                    "we were not able to serialize the changes. "
                    "This is a bug, please report it."
                )
                raise TypeError(msg) from e
            return self.retrievability_info.get_retrievability_instructions(
                changes_as_json=changes_json if changes_json != "{}" else None,
            )
        return None

    def get_docstring(self, *, include_name: bool = True) -> str:  # noqa: C901
        """Get the docstring of the action.

        This docstring is meant to be used in the AI interfaces.

        We convert it to Numpy style because we don't have to deal with
        the indentation of the parameters.

        Args:
            include_name (bool): Whether to include the name of the action in
                the docstring. Defaults to True.

        Returns:
            str: The docstring.
        """
        function_info = self.function_info
        lines: list[str] = []

        if include_name:
            lines.extend([f"Name: '{function_info.fn_name}'", ""])

        # Description section
        if function_info.description:
            lines.extend(
                ["Description", "-----------", function_info.description, ""]
            )

        # Parameters section
        if function_info.parameters:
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
                    lines.append(f"    Default: {dv!r}")
                lines.append("")

        # Returns section
        if isinstance(function_info.returns, ReturnInfo):
            lines.extend(
                [
                    "Returns",
                    "-------",
                    f"{function_info.returns.type_hint_for_llm}",
                ]
            )
            if function_info.returns.description:
                desc_lines = function_info.returns.description.strip().split(
                    "\n"
                )
                lines.extend(f"    {line}" for line in desc_lines)
        else:  # list[ReturnInfo]
            lines.extend(["Returns", "-------"])
            for i, return_info in enumerate(function_info.returns):
                lines.append(f"{i} : {return_info.type_hint_for_llm}")
                if return_info.description:
                    desc_lines = return_info.description.strip().split("\n")
                    lines.extend(f"    {line}" for line in desc_lines)

        # Join everything together into a single docstring
        return "\n".join(lines).rstrip()  # strip trailing whitespace/newlines

    def add_runtime_state(self, runtime_state: RuntimeState) -> None:
        """Add a pointer to the runtime state to the action.

        This is useful if you want to use the runtime state in the action.

        Args:
            runtime_state: The runtime state to add to the action.
        """
        self.runtime_state = runtime_state

    def force_variable_update(self, variable: ParamType) -> None:
        """Force a variable update.

        An [`Action`][toolslurp.action.Action], especially passive
        ones, can force a variable update.

        This is useful, for instance, if you want to ensure that a browser
        screenshot is saved at a given step.

        Note that we compare the variable object by checking its [`id`][id].
        If the variable object is present multiple times in the runtime state,
        it will be updated in all of them.

        Args:
            variable: The variable to update.
        """
        if self.runtime_state is None:
            return
        variable_id = id(variable)
        variable_exists = False
        for var in self.runtime_state.variables.values():
            if id(var.value) == variable_id:
                logger.debug(
                    "Updating variable %s with value %s",
                    var.name,
                    variable,
                )
                variable_exists = True
                _ = var.update(
                    value=variable,
                    step=self.runtime_state.step_count,
                    skip_if_equal=False,
                )
                self.runtime_state.pending_variable_updates.append(var.name)
        if not variable_exists:
            _ = self.runtime_state.add_result(result=variable)

    def check_params(
        self, *args: ParamType, **kwargs: ParamType
    ) -> dict[str, ParamType]:
        """Check the parameters of the action.

        This method is used to check the parameters of the action.

        Args:
            *args: Positional arguments passed to the action function.
            **kwargs: Keyword arguments passed to the action function.

        Returns:
            A dictionary with the parameters as keys and their values as values.
        """
        return check_params(self.function_info, *args, **kwargs)


# NOTE: Despite our best efforts, mypy will *not* recognize the outputs
# of `TypedAction.__new__()` as being typed correctly. It seems that this is
# because it cannot accept that `TypedAction.__new__()` can return anything
# other than a class instance. Pyright is cool with it, though.
# Other options that were considered:
#   - Abandon the whole __new__ hijacking, and stick to a classic model
#     of class instantiation. This would mean that the user would have
#     to write `NewAction()()` instead of `NewAction()`. Arf.
#   - A variety of other `TypedAction` classes (`ReturnTypedAction[..., R]`,
#     `OneInputTypedAction[I,R]`, etc.) which would alleviate the need to use
#     this unfortunate `TypedAction[Concatenate[x, y, ...], z]` syntax. But
#     it seems that sticking to a single `TypedAction`, and providing the
#     `typify_action` is a better compromise.


class TypedAction(Action, Generic[Ps, R]):
    """Base class for typed actions.

    !!! warning
        This class should not be instantiated directly. Instead, you should
        create a subclass of `TypedAction` and define an action function within
        it.

    Attributes:
        _action_function: The function that the action will call. See more in
            the `Action` class docstring. The difference with the equivalent
            `Action` attribute is that this one is typed.
    """

    with_config = WithConfigDescriptor(_config_args)  # pyright: ignore[reportUnannotatedClassAttribute]

    _action_function: Callable[Ps, R]
    _function_info: FunctionInfo
    _is_instance_method: bool = False
    strict_mode: bool

    @override
    def _execute(  # type: ignore[override] # pyright: ignore[reportIncompatibleMethodOverride]
        self, *args: Ps.args, **kwargs: Ps.kwargs
    ) -> R:
        """Wrapper for the action function.

        This wrapper is used to call the action function, and optionally
        perform pre- and post-processing on the arguments (e.g. type checking).

        Args:
            *args: Positional arguments passed to the action function.
            **kwargs: Keyword arguments passed to the action function.

        Returns:
            The result of the action function.
        """
        parsed_kwargs = self._pydantic_check_before_execution(*args, **kwargs)
        result = self._action_function(*args, **kwargs)
        self._maybe_force_variable_update(**parsed_kwargs)
        return result

    @overload
    def __new__(
        cls,
        direct_execute: Literal[False],
        *args: None,
        **kwargs: None,
    ) -> Self: ...

    @overload
    def __new__(  # type: ignore[misc]
        cls,
        *args: Ps.args,
        **kwargs: Ps.kwargs,
    ) -> R: ...

    def __new__(  # type: ignore[misc] # noqa: D417
        cls,
        *args: ParamType,
        **kwargs: ParamType,
    ) -> R | Self:
        """Create a new TypedAction instance.

        This method is called when a new instance of a `TypedAction` class is
        created. It will call the action function with the arguments passed and
        return the result, or the instance itself if `direct_execute` is set to
        False.

        Args:
            *args: Positional arguments passed to the action function.
           **kwargs: Keyword arguments passed to the action function.

        Other Parameters:
            direct_execute (bool): If [`True`][True], the action function will
                be called with the arguments passed to the constructor. If
                [`False`][False], the instance will be returned.

        Returns:
            The result of the action function if `direct_execute` is True, or
            the instance itself otherwise.
        """
        instance = super(Action, cls).__new__(cls)
        instance.__init__()  # type: ignore[misc]
        if kwargs.pop("direct_execute", True):
            return instance._execute(
                *args,  # type: ignore[arg-type]
                **kwargs,  # type: ignore[arg-type]
            )  # pyright: ignore[reportCallIssue]
        return instance

    @override
    def __call__(self, *args: Ps.args, **kwargs: Ps.kwargs) -> R:  # type: ignore[override] # pyright: ignore[reportIncompatibleMethodOverride]
        """Call the action function.

        This is a convenience method that allows you to call the action
        function directly on the instance of the `TypedAction` class.

        Args:
            *args: Positional arguments passed to the action function.
            **kwargs: Keyword arguments passed to the action function.

        Returns:
            The result of the action function.
        """
        return self._execute(*args, **kwargs)

    # TODO(lemeb): A quirk of the current implementation (this goes also with
    # the normal `Action` class) is that when you execute the action function
    # from the CLASS with the data of the INSTANCE. I think this is fine?
    # Maybe I need to think about it? Could there be situations where you would
    # want to change the method while forking the action? Also: forks have the
    # same __name__...
    # CTUS-42

    @override
    def execute(self, *args: Ps.args, **kwargs: Ps.kwargs) -> R:  # type: ignore[override] # pyright: ignore[reportIncompatibleMethodOverride]
        """Explicit execution of the action function.

        This is useful if you've created an instance of an `Action` class with
        `direct_execute=False` and you want to execute the action function
        afterwards. This is also a way to make type checkers happy.

        ```python
        from toolslurp.action import TypedAction, action_function
        from typing import Concatenate

        class MyTypedAction(TypedAction[Concatenate[int, int], int]):

            @Action.function
            def my_action(self, a: int, b: int) -> int:
                return a + b

        assert MyTypedAction(1, 2) == 3  # This will work like a function...

        # ... unless you want to separate it in two steps
        instance = MyTypedAction(direct_execute=False)
        assert type(instance) == MyTypedAction
        assert instance.execute(1, 2) == 3
        ```


        Args:
            *args: Positional arguments passed to the action function.
            **kwargs: Keyword arguments passed to the action function.

        Returns:
            The result of the action function.
        """
        return self._execute(*args, **kwargs)


class UntypedAction(
    TypedAction[
        P,
        ParamType,
    ]
):
    """Untyped action."""


# pyright: reportPrivateUsage=false, reportUninitializedInstanceVariable=false
# pyright: reportExplicitAny=false, reportImportCycles=false
#
# GENERAL NOTES:
#
# If you create the following class:
# ```python
# class SomeAction(Action):
#    @Action.function
#    def some_action(self) -> None:
#       pass
# ```
# The order of execution will be the following:
# - for class creation:
#    - @Action.function (which triggers _action_function)
#    - ActionBlueprint.__new__ (which triggers identify_action_function)
# - for class instantiation:
#   - Action.__new__:
#     - which will create a new instance
#     - and call Action.__init__

# TODO(lemeb): for now, the doc is in the explanation section. when the class
# is done, it should be also moved here.
# CTUS-35
