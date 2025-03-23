"""Decorators for the `Action` class."""
# ruff: noqa: SLF001
# pyright: reportPrivateUsage=false, reportUninitializedInstanceVariable=false
# pyright: reportExplicitAny=false

from __future__ import annotations

from collections import OrderedDict
from types import FunctionType as PyFunctionType
from types import MethodType
from typing import (
    TYPE_CHECKING,
    Concatenate,
    ParamSpec,
    TypeVar,
    cast,
    overload,
)

from conatus.actions.action import (
    Action,
    ActionBlueprint,
    TypedAction,
    determine_always_available,
)
from conatus.actions.exceptions import OpenAIStrictCastError
from conatus.actions.json_schema import generate_openai_json_schema
from conatus.actions.utils.function_info_types import ParamInfo, ParamKind
from conatus.actions.utils.schema_extraction import (
    extract_function_info,
    generate_pydantic_models,
)
from conatus.actions.utils.type_hint_handling import (
    is_json_serializable_type,
    process_typehint,
)
from conatus.utils.logger import logger

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Literal

    from conatus._types import FunctionType, TypeOfType

ACTION_BASE_CLASSES: set[str] = {"Action", "TypedAction", "UntypedAction"}

P = ParamSpec("P")
Ps = ParamSpec("Ps")
R = TypeVar("R")
X = TypeVar("X", bound="Action")
Y = TypeVar("Y", bound="Action")


@overload
def action() -> Callable[[Callable[P, R]], TypedAction[P, R]]: ...


@overload
def action(func: Callable[P, R], /) -> TypedAction[P, R]: ...


@overload
def action(
    func: Callable[P, R],
    /,
    *,
    as_passthrough: bool = False,
    desc: str | None = None,
    override_type_hint_for_llm: bool = False,
    suppress_strict_mode_warning: bool = False,
    passive: bool = False,
    hide_if_computer_use_mode: bool = False,
    force_update_on: str | list[str] | None = None,
) -> TypedAction[P, R]: ...


@overload
def action(
    *,
    as_passthrough: Literal[False] = False,
    override_type_hint_for_llm: bool = False,
    desc: str | None = None,
    suppress_strict_mode_warning: bool = False,
    passive: bool = False,
    hide_if_computer_use_mode: bool = False,
    force_update_on: str | list[str] | None = None,
) -> Callable[[Callable[P, R]], TypedAction[P, R]]: ...


@overload
def action(
    *,
    as_passthrough: Literal[True],
    desc: str | None = None,
    override_type_hint_for_llm: bool = False,
    suppress_strict_mode_warning: bool = False,
    passive: bool = False,
    hide_if_computer_use_mode: bool = False,
    force_update_on: str | list[str] | None = None,
) -> Callable[[Callable[P, R]], Callable[P, R]]: ...


def action(  # noqa: C901
    func: Callable[P, R] | None = None,
    /,
    *,
    as_passthrough: bool = False,
    desc: str | None = None,
    override_type_hint_for_llm: bool = False,
    suppress_strict_mode_warning: bool = False,
    passive: bool = False,
    hide_if_computer_use_mode: bool = False,
    force_update_on: str | list[str] | None = None,
) -> (
    TypedAction[P, R]
    | Callable[[Callable[P, R]], TypedAction[P, R]]
    | Callable[[Callable[P, R]], Callable[P, R]]
):
    """Decorator to create an `Action` subclass.

    This decorator takes a function and returns an `Action` in a somewhat
    transparent way. You can use it as a decorator or a function, with or
    without arguments.

    ```python
    from conatus.actions.decorators import action

    # You can use `action` as a decorator
    @action
    def multiply_by_two(x: int) -> int:
        return x * 2

    # It looks like a normal function, but you get things like type-checking,
    # meaning `multiply_by_two("five")` will not work
    assert multiply_by_two(5) == 10

    # You can also use `action` as a function
    def multiply_by_ten(x: int) -> int:
        return x * 10

    MultiplyByTen = action(multiply_by_ten)
    assert MultiplyByTen(5) == 50
    ```

    # Passthrough mode

    Passthrough mode is useful when you want to use the `action` decorator
    to transform an instance method into an `Action` subclass. Doing so is
    actually tricker than it appears. Consider this:

    ```python
    from dataclasses import dataclass

    @dataclass
    class MyClass:

        attribute: int = 10

        def my_fn(self, x: int) -> int:
            return x + self.attribute

    # You can call the function in two ways:
    assert MyClass.my_fn(MyClass(), 5) == 15
    assert MyClass(attribute=20).my_fn(5) == 25
    ```

    The problem is that `my_fn` has two different signatures based on the
    context in which it is called. Unfortunately, if we convert `my_fn` to
    an `Action`, the type-checker will lose the ability to understand that
    nuance. There's really no way around it.

    Which means that, if you want to use the `@action` decorator on an
    instance method, you have two choices:

    1. You can use `@action` as is, and the method will be transformed to
       a `TypedAction`. But this means that the type-checker will be demand
       that you pass an instance of your class as the first argument of your
       method, regardless of whether that method is attached to a live instance.
       Concretely:

       ```python
       from conatus.actions.action import TypedAction
       from conatus.actions.decorators import action

       @dataclass
       class MyClass:

            attribute: int = 10

            @action
            def my_fn(self, x: int) -> int:
                return x + self.attribute


       assert type(MyClass.my_fn) is TypedAction
       # Works fine with your type-checker
       assert MyClass.my_fn(MyClass(), 5) == 15

       # This works, but your type checker will want you to write instead:
       # MyClass().my_fn(attribute=20, 5)
       assert MyClass(attribute=20).my_fn(5) == 25
       ```


    2. You can use `@action(as_passthrough=True)`. This will tell the type
       checker that the function is returned without any changes, even though
       it is actually a `TypedAction`. This will solve the problem above. But
       it comes with one trade-off: you will not be able to access properties
       traditionally associated with an `Action`:

       ```python
       from conatus.actions.action import TypedAction
       from conatus.actions.decorators import action

       @dataclass
       class MyClass:

            attribute: int = 10

            @action(as_passthrough=True)
            def my_fn(self, x: int) -> int:
                return x + self.attribute

       assert type(MyClass.my_fn) is not TypedAction
       # Works fine now with your type-checker
       assert MyClass(attribute=20).my_fn(5) == 25
       # This will not work anymore, since MyClass is a callable
       assert getattr("_function_info", MyClass.my_fn, None) is None
       # But you can retrieve the underlying action as such:
       assert type(getattr("_action", MyClass.my_fn, None)) is TypedAction
       ```

    Because the passthrough mode approach forces us to return something that is
    not an `Action`, it is disabled by default, even when we detect that the
    `@action` decorator is being used on an instance method.

    Args:
        func: The function that the action will call.
        as_passthrough: If True, we will pretend we're returning a function.
            This is useful if you use the `action` decorator for an instance
            method and don't want to have type-checkers yelling at you.
        desc: Description of the action function. If None, the docstring of
            the function will be used.
        override_type_hint_for_llm: If True, the type hints of the function
            will be ignored and replaced by a more LLM-friendly version.
        suppress_strict_mode_warning: If True, the warning about strict mode
            will be suppressed.
        passive: If `True`, using the action during a run will not add it to
            the [`Recipe`][conatus.recipes.recipe.Recipe]. In other words,
            it's an action that is useful for the LLM to understand the state
            of the world, but useless for the runtime to execute. One
            characteristic of passive actions is that they cannot return
            anything; the only thing they can do is (optionally) print to
            the screen.
        hide_if_computer_use_mode: If `True`, the action will be hidden from
            the AI if it uses computer use mode. For more information, see
            [`Action.hide_if_computer_use_mode`
            ][conatus.actions.action.Action.hide_if_computer_use_mode].
        force_update_on: Name(s) of the input variable(s) that will be
            checked for changes. For instance, if you have an action that
            modifies a browser, but the browser is not explicitly returned by
            the action, the [`Runtime`][conatus.runtime.runtime.Runtime] will
            account for the fact that the browser has been modified.

    Returns:
        If `func` is not provided, a function that takes a function and
        returns an `Action` subclass. If `func` is provided, an `Action`
        subclass.

    Raises:
        TypeError: If the `func` argument is a non-function [`Callable`
            ][typing.Callable].
    """

    def wrapper(
        func: Callable[P, R],
        *,
        _privileged: bool = False,
    ) -> TypedAction[P, R]:
        if not isinstance(func, PyFunctionType | MethodType):
            msg = "The `action` decorator can only be used on functions."
            raise TypeError(msg)
        cls_ = TypedAction[P, R]  # type: ignore[valid-type]
        instance = cls_(direct_execute=False)
        instance._intercept_setattr = False
        super(TypedAction, instance).__init__()
        instance._action_function = func
        instance.retrievability_info = ActionBlueprint.process_retrievability(
            origin_type="decorator",
            origin_module=func.__module__,
            origin_qualname=func.__qualname__,
        )
        instance.passive = passive
        instance.runtime_state = None
        instance.hide_if_computer_use_mode = hide_if_computer_use_mode
        instance._function_info = extract_function_info(
            func,
            is_action_function=False,
            override_type_hint_for_llm=override_type_hint_for_llm,
            desc=desc,
        )
        instance.force_update_on = (
            [force_update_on]
            if isinstance(force_update_on, str)
            else force_update_on
            if force_update_on is not None
            else []
        )

        instance._privileged = _privileged
        if not _privileged:
            # This should trigger ActionBlueprint.check_name_is_not_reserved
            instance.name = func.__qualname__.replace(".", "-")
        else:
            instance._name = func.__qualname__.replace(".", "-")
        instance.always_available, instance.discriminator_keys = (
            determine_always_available(instance._function_info)
        )

        instance._pydantic_models = generate_pydantic_models(
            instance._function_info,
            use_test_variables_if_none=True,
        )
        try:
            _ = generate_openai_json_schema(
                instance.json_schema_pydantic_model,
                strict_mode=True,
            )
        except OpenAIStrictCastError as e:
            logger.debug(e)
            if not suppress_strict_mode_warning:
                logger.warning(
                    f"{func.__name__} cannot be represented in "
                    "OpenAI's strict mode, so it will be passed to OpenAI "
                    "in non-strict mode. For more information, set the "
                    "`strict_mode` keyword to `True` and read the errors."
                )
            instance.strict_mode = False
        else:
            instance.strict_mode = True

        instance._intercept_setattr = True
        instance._changes = OrderedDict()
        return instance

    if func:
        if isinstance(func, PyFunctionType | MethodType):
            return wrapper(func)
        msg = "The `action` decorator can only be used on functions."
        raise TypeError(msg)
    if as_passthrough:

        def passthrough_wrapper(func: Callable[P, R]) -> Callable[P, R]:
            typed_action = wrapper(func)

            def passthrough_exec(*args: P.args, **kwargs: P.kwargs) -> R:
                return typed_action.execute(*args, **kwargs)

            passthrough_exec.__action = typed_action  # type: ignore[attr-defined] # pyright: ignore[reportFunctionMemberAccess]

            return passthrough_exec

        return passthrough_wrapper
    return wrapper


@overload
def _privileged_action(  # pyright: ignore[reportUnusedFunction]
    *,
    desc: str | None = None,
    override_type_hint_for_llm: bool = False,
    suppress_strict_mode_warning: bool = False,
) -> Callable[[Callable[P, R]], TypedAction[P, R]]: ...


@overload
def _privileged_action(  # pyright: ignore[reportUnusedFunction]
    func: Callable[P, R] | None = None,
    /,
) -> TypedAction[P, R]: ...


def _privileged_action(  # pyright: ignore[reportUnusedFunction]
    func: Callable[P, R] | None = None,
    *,
    desc: str | None = None,
    override_type_hint_for_llm: bool = False,
    suppress_strict_mode_warning: bool = False,
) -> TypedAction[P, R] | Callable[[Callable[P, R]], TypedAction[P, R]]:
    """Decorator to create a privileged action.

    Privileged actions are actions that are always available and do not have
    their name checked for reserved names.

    This is a private function, and should not be used outside of the
    `preloaded` module.

    Either use it as a decorator or as a function.

    Args:
        func: The function to create an action from.
        desc: Description of the action function. If None, the docstring of
            the function will be used.
        override_type_hint_for_llm: If True, the type hints of the function
            will be ignored and replaced by a more LLM-friendly version.
        suppress_strict_mode_warning: If True, the warning about strict mode
            will be suppressed.

    Returns:
        The action.
    """

    def privileged_action_wrapper(func: Callable[P, R]) -> TypedAction[P, R]:
        wrapper = action(
            override_type_hint_for_llm=override_type_hint_for_llm,
            desc=desc,
            suppress_strict_mode_warning=suppress_strict_mode_warning,
        )
        return wrapper(
            func,
            _privileged=True,  # type: ignore[call-arg]  # pyright: ignore[reportCallIssue, reportUnknownVariableType]
        )

    if func:
        return privileged_action_wrapper(func)
    return privileged_action_wrapper


def typeify(
    func: Callable[Concatenate[X, Ps], R],
) -> TypedAction[Ps, R]:
    """Utility to tell mypy or pyright the type hints of an Action.

    This really should be used only if you are struggling or annoyed by type
    checkers not recognizing the type hints of your `Action`, and in particular
    not correctly inferring the return type of the action function.

    !!! note
        When to use this function:

        - For `pyright`: when you've defined a subclass of `Action`. If you've
        defined a subclass of `TypedAction`, this should not be necessary.

        - For `mypy`: when you've defined a subclass of `Action` or
        `TypedAction`.

    Why not the entire `Action` class, you may ask? This has to do with the
    type hinting. Only by passing the action function itself will mypy be able
    to see its arguments and return types. It's not something it can see from
    the class itself.

    ```python
    from conatus.actions.action import Action, TypedAction
    from conatus.actions.decorators import typeify
    from typing import Concatenate

    # The emojis indicate whether the type checkers recognize the right types

    class MyAction(Action):
        @Action.function
        def my_action(self, a: int, b: int) -> int:
            return a + b

    result = MyAction(1, 2) # Pyright: 👎, mypy: 👎
    typeified = typeify(MyAction.my_action)(1, 2) # Pyright: ✅, mypy: ✅

    class MyTypedAction(TypedAction[[int,int], int]):
        @Action.function
        def now_typed(self, a: int, b: int) -> int:
            return a + b

    result = MyTypedAction(1, 2) # Pyright: ✅, mypy: 👎
    typeified = typeify(MyTypedAction.now_typed)(1, 2) # Pyright: ✅, mypy: ✅
    ```

    !!! warning
        This function returns an *instance* of `TypedAction`, not a class.
        Most of the time, you won't notice or care, but this might be a
        cause for bugs.

    Args:
        func: The action function (not the class!)

    Returns:
        An instance of the `TypedAction` class with the correct
        type hints.

    Raises:
        TypeError: If the function is not part of an `Action` subclass.
        TypeError: If the callable is not a function.
    """
    if not isinstance(func, PyFunctionType):
        msg = f"The callable must be a function, not {type(func)}"
        raise TypeError(msg)

    qualname_list = func.__qualname__.split(".")
    if len(qualname_list) <= 1:
        msg = (
            "The function cannot be a top-level function."
            " `typeify` should be used only on methods of an `Action`"
            " subclass."
        )
        raise TypeError(msg)

    maybe_action = cast("type", func.__globals__[qualname_list[0]])
    if not issubclass(maybe_action, Action):
        msg = (
            f"The function must be part of an Action subclass, "
            f"not {maybe_action}"
        )
        raise TypeError(msg)
    return cast("TypedAction[Ps, R]", maybe_action(direct_execute=False))


def termination_action(
    action: Action,
    expected_outputs: OrderedDict[str, TypeOfType],
) -> Action:
    """Decorator to mark an action as a termination action.

    This means that we replace all of the input parameters of the action
    with the expected outputs of the run (or recipe).

    Note that at least one of the expected outputs must be a `bool` named
    "success".

    Args:
        action: The action to mark as a termination action.
        expected_outputs: The expected outputs of the run (or recipe). The
            keys are the names of the outputs, and the values are the types
            of the outputs. The inputs of the action will be replaced by these
            outputs.

    Returns:
        The action with the inputs replaced by the expected outputs.
    """
    new_params: OrderedDict[str, ParamInfo] = OrderedDict()
    expected_outputs = expected_outputs.copy()
    expected_outputs["success"] = bool
    for name, type_ in expected_outputs.items():
        is_json_serializable, json_serializable_subtype = (
            is_json_serializable_type(type_)
        )
        new_params[name] = ParamInfo(
            type_hint=type_,
            type_hint_for_llm=process_typehint(type_, return_type="str"),
            # TODO(lemeb): Add the ability to provide a description
            # and a default values for recipe / runs outputs.
            # CTUS-51
            description="",
            default_value=...,
            kind=ParamKind.POSITIONAL_OR_KEYWORD,
            is_required=True,
            is_json_serializable=is_json_serializable,
            json_serializable_subtype=json_serializable_subtype,
        )
    new_params["success"].description = (
        "(bool) Whether the execution was successful. This will not be "
        "passed to the user."
    )
    action.is_termination_action = True
    action._function_info.parameters = new_params
    action.always_available, action.discriminator_keys = (
        determine_always_available(action._function_info)
    )
    action._pydantic_models = generate_pydantic_models(
        action._function_info,
        use_test_variables_if_none=True,
    )
    try:
        _ = generate_openai_json_schema(
            action.json_schema_pydantic_model,
            strict_mode=True,
        )
    except OpenAIStrictCastError:
        action.strict_mode = False
    else:
        action.strict_mode = True
    return action


def convert_to_action(
    raw_action: Action | ActionBlueprint | FunctionType,
) -> Action:
    """Convert a raw action to an action.

    Args:
        raw_action: The raw action to convert.

    Returns:
        The action.
    """
    match Action.is_action(raw_action):
        case "instance":
            return cast("Action", raw_action)
        case "class":
            return cast("Action", raw_action(direct_execute=False))
        case "none":  # pragma: no branch
            return action(raw_action)
