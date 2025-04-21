"""Tests the `Action` class."""
# pyright: reportPrivateUsage=false

import asyncio
import logging
from collections.abc import Awaitable
from typing import overload

import pandas as pd
import pytest

from conatus.actions.action import Action, TypedAction
from conatus.actions.decorators import (
    action,
    convert_to_action,
    typeify,
)
from conatus.actions.exceptions import (
    ActionFunctionInferenceFoundMultipleFunctionsError,
    ActionFunctionNotFoundError,
    ActionParamValidationError,
    MultipleActionFunctionsError,
)
from conatus.actions.retrievability import RetrievabilityInstructions
from tests.fixtures.raw_functions import (
    ActionTest3,
    action3_function_info,
)

logger = logging.getLogger("conatus")


@pytest.mark.asyncio
async def test_async_action() -> None:
    @action
    async def async_action(x: int) -> int:
        await asyncio.sleep(0.0001)
        return x

    x = 10

    assert await async_action(x) == x

    @action
    def sync_action_2(x: int) -> int:
        return x

    assert sync_action_2(x) == x


@pytest.mark.asyncio
async def test_async_action_as_class() -> None:
    class AsyncAction(TypedAction[[int], Awaitable[int]]):
        sleep_time: float = 0.0001

        @overload
        async def async_action(self, x: int) -> int: ...

        @overload
        async def async_action(self, x: int, y: int) -> int: ...

        async def async_action(self, x: int, y: int = 0) -> int:
            await asyncio.sleep(self.sleep_time)
            return x + y

    instance = AsyncAction(direct_execute=False)

    x = 10
    coroutine = instance(x)
    assert await coroutine == x


class ActionTest0(Action):
    """Test action class #0"""

    attr_0: str = "value at init"

    @Action.function
    def action_function_0(self, x: int, text_to_add: str) -> float:
        """Test action function #0

        Args:
            x: An integer
            text_to_add: A string

        Returns:
            the float of x
        """
        self.attr_0 += text_to_add
        return float(x)


def test_typeify() -> None:
    typeified = typeify(ActionTest0.action_function_0)
    assert typeified(10, "test") == float(10)
    # All type checkers should find the right value
    # if TYPE_CHECKING:
    #     reveal_type(typeified)
    #     reveal_type(typeified(10, "test"))


class ActionTest1(Action):
    """Test action class #1"""

    counter: int = 0

    @Action.function()
    def multiply_and_count(self, a: float, b: float) -> float:
        """Test action function that multiplies two numbers and tracks calls

        Args:
            a: First number to multiply
            b: Second number to multiply

        Returns:
            The product of a and b
        """
        self.counter += 1
        return a * b


# We don't annotate the type of `TypedAction` even though we should
class ActionTest2(TypedAction):  # type: ignore[type-arg] # pyright: ignore[reportMissingTypeArgument]
    """Test action class #2"""

    attr_2: str = "value at init for test2"

    @Action.function
    def action_function_2(self, x: int, text_to_add: str) -> float:
        """Test action function #2

        Args:
            x: An integer
            text_to_add: A string

        Returns:
            the float of x
        """
        self.attr_2 += text_to_add
        return float(x)


class ActionTest2Pandas(Action):
    """Test action class #2"""

    maybe_df: pd.DataFrame | None = None

    # We do the decorator differently to improve coverage :)
    @Action.function()
    def action_function_2(self, new_df: pd.DataFrame) -> pd.DataFrame:
        """Test action function #2.0

        Args:
            new_df: A pandas DataFrame

        Returns:
            The same DataFrame
        """
        self.maybe_df = new_df
        return new_df


def test_action_function_decorator() -> None:
    """Test the `Action.function` decorator"""
    action = ActionTest0(direct_execute=False)
    assert action.action_function_0(1, " test") == 1.0
    assert action.attr_0 == "value at init test"
    assert ActionTest0(1, "test") == 1.0  # type: ignore[comparison-overlap]
    assert ActionTest0(direct_execute=False).execute(1, "test") == 1.0


def test_action_origin_type() -> None:
    action = ActionTest0(direct_execute=False)
    assert action.retrievability_info.origin_type == "subclass"
    assert (
        action.retrievability_info.origin_module
        == "tests.action_core.test_action"
    )
    assert action.retrievability_info.origin_qualname == "ActionTest0"
    assert action.retrievability_info.recipe_retrievable is True
    assert action.retrievability_info.reason_why_not_retrievable is None


def test_action_fn_decorator_properly_sets_name() -> None:
    """Test that the decorator properly sets the name of the function"""
    action = ActionTest0(direct_execute=False)
    assert action.action_function_0.__is_action_function  # type: ignore[attr-defined] # pyright: ignore[reportFunctionMemberAccess, reportAny]
    assert ActionTest0.action_function_0.__is_action_function  # type: ignore[attr-defined] # pyright: ignore[reportFunctionMemberAccess, reportAny]


def test_action_function_decorator_with_parentheses() -> None:
    """Test the `Action.function` decorator with parentheses"""
    action = ActionTest1(direct_execute=False)
    a, b = 2.0, 3.0
    assert action.multiply_and_count(a, b) == a * b
    assert action.counter == 1


def test_action_different_ways_of_executing() -> None:
    """Test the execution in different ways."""
    a, b = 2.0, 3.0
    assert ActionTest1(a, b) == a * b  # type: ignore[comparison-overlap]
    assert ActionTest1(direct_execute=False).execute(a, b) == a * b
    assert ActionTest1(direct_execute=False)(a, b) == a * b


def test_action_changes_are_tracked() -> None:
    a, b = 2.0, 3.0
    act = ActionTest1(direct_execute=False)
    _ = act(a, b)
    assert act.counter == 1
    assert act._changes == {"counter": 1}


def test_action_fn_decorator_with_parentheses_properly_sets_name() -> None:
    """Test that the decorator properly sets the name of the function"""
    action = ActionTest1(direct_execute=False)
    assert action.multiply_and_count.__is_action_function  # type: ignore[attr-defined] # pyright: ignore[reportFunctionMemberAccess, reportAny]
    assert ActionTest1.multiply_and_count.__is_action_function  # type: ignore[attr-defined] # pyright: ignore[reportFunctionMemberAccess, reportAny]
    assert ActionTest1._action_function == ActionTest1.multiply_and_count


def test_typed_action_function_decorator() -> None:
    """Test the `Action.function` decorator for typed actions"""
    action = ActionTest2(direct_execute=False)
    assert action.execute(1, "test") == 1.0

    assert action.attr_2 == "value at init for test2test"


def test_typed_action_fn_decorator_properly_sets_name() -> None:
    """Test that the decorator properly sets the name of the function"""
    action = ActionTest2(direct_execute=False)
    assert action.action_function_2.__is_action_function  # type: ignore[attr-defined] # pyright: ignore[reportFunctionMemberAccess, reportAny]
    assert ActionTest2.action_function_2.__is_action_function  # type: ignore[attr-defined] # pyright: ignore[reportFunctionMemberAccess, reportAny]
    assert ActionTest2._action_function == ActionTest2.action_function_2  # type: ignore[misc]


def test_typed_action_different_ways_of_executing() -> None:
    """Test the execution in different ways."""
    a, b = 2.0, "mamma mia"
    assert ActionTest2(a, b) == a  # type: ignore[comparison-overlap]
    assert ActionTest2(direct_execute=False).execute(a, b) == a
    assert ActionTest2(direct_execute=False)(a, b) == a


def test_typed_action_changes_are_tracked() -> None:
    a, b = 2.0, "mamma mia"
    act = ActionTest2(direct_execute=False)
    _ = act(a, b)  # pyright: ignore[reportUnknownVariableType]
    assert act._changes == {"attr_2": "value at init for test2mamma mia"}


def test_changes_with_non_json_serializable() -> None:
    act = ActionTest2Pandas(direct_execute=False)
    assert act.retrievability_info.recipe_retrievable is True
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
    _ = act(df)
    assert act._changes == {"maybe_df": df}
    assert act.retrievability_info.recipe_retrievable is False
    assert (
        act.retrievability_info.reason_why_not_retrievable
        == "changes_not_json_serializable"
    )


def test_action_function_not_found() -> None:
    """Test the `ActionFunctionNotFoundError` exception"""
    with pytest.raises(
        ActionFunctionNotFoundError,
        match="No action function found in class TestAction3",
    ):

        class TestAction3(Action):  # pyright: ignore[reportUnusedClass]
            """Offending action (no action function)"""


def test_two_action_functions() -> None:
    """Test the `MultipleActionFunctionsError` exception.

    We also ensure that this works even with two different instantiations
    of the decorator.
    """
    with pytest.raises(
        MultipleActionFunctionsError,
        match="Multiple action functions found in class TestAction4",
    ):

        class TestAction4(Action):  # pyright: ignore[reportUnusedClass]
            """Offending action (two action functions)"""

            @Action.function
            def action_function_0(self) -> None:
                """Test action function"""

            @Action.function()
            def action_function_1(self) -> None:
                """Test action function"""


def test_schema_extraction() -> None:
    assert ActionTest3._function_info == action3_function_info["function_info"]


def test_schema_extraction_with_desc_in_decorator() -> None:
    """Test that if we pass a description to the decorator, it is used."""

    class ActionTest5(Action):
        """Test action class #5"""

        desc: str = "This is a test action"

        @Action.function()
        def action_function_5(self, x: int, i: str) -> float:
            """Conflicting description that shouldn't be passed.

            Returns:
                A float
            """
            _ = self.desc, i
            return float(x)

    assert ActionTest5._function_info.description == "This is a test action"
    assert ActionTest5(10, "will be ignored") == float(10)  # type: ignore[comparison-overlap]


def test_schema_extraction_with_desc_in_docstring() -> None:
    """Test that the docstring is used."""

    class ActionTest6(Action):
        """Test action class #6"""

        @Action.function
        def action_function_6(self, x: float, i: str) -> int:
            """This is a test action.

            Returns:
                An int
            """
            _ = self.desc, i
            return int(x)

    assert ActionTest6._function_info.description == "This is a test action."
    assert type(ActionTest6.desc) is str
    assert not ActionTest6.desc
    assert ActionTest6(10.0, "will be ignored") == int(10.0)  # type: ignore[comparison-overlap]


class NewAction2(TypedAction[[int], float]):
    """New action class."""

    @Action.function
    def my_new_action2(self, x: int) -> float:
        """My new action.

        Args:
            x: An integer

        Returns:
            A float
        """
        _ = self._function_info
        return float(x)


def test_subclass_action() -> None:
    class EmptySubclass(NewAction2):
        """Empty subclass of `NewAction2`. The action function is inherited."""

    assert EmptySubclass._action_function == NewAction2._action_function  # type: ignore[misc]

    assert EmptySubclass(10) == float(10)  # type: ignore[comparison-overlap]
    assert EmptySubclass._action_function.__name__ == "my_new_action2"  # type: ignore[misc]


def test_actions_in_locals_means_not_recipe_retrievable() -> None:
    class EmptySubclass2(NewAction2):
        """Empty subclass of `NewAction2`. The action function is inherited."""

    assert EmptySubclass2.retrievability_info.origin_type == "subclass"
    assert (
        EmptySubclass2.retrievability_info.origin_module
        == "tests.action_core.test_action"
    )
    assert (
        EmptySubclass2.retrievability_info.origin_qualname
        == "test_actions_in_locals_means_not_recipe_retrievable.<locals>.EmptySubclass2"  # noqa: E501
    )
    assert EmptySubclass2.retrievability_info.recipe_retrievable is False
    assert (
        EmptySubclass2.retrievability_info.reason_why_not_retrievable
        == "within_locals"
    )


def test_action_in_locals_fn_still_not_recipe_retrievable() -> None:
    def action_in_locals_fn() -> None: ...  # pragma: no branch

    a = action(action_in_locals_fn)
    assert a.retrievability_info.origin_type == "decorator"
    assert (
        a.retrievability_info.origin_module == "tests.action_core.test_action"
    )
    assert (
        a.retrievability_info.origin_qualname
        == "test_action_in_locals_fn_still_not_recipe_retrievable.<locals>.action_in_locals_fn"  # noqa: E501
    )
    assert a.retrievability_info.recipe_retrievable is False
    assert a.retrievability_info.reason_why_not_retrievable == "within_locals"


def test_high_effort_typed_action() -> None:
    assert NewAction2(10) == float(10)  # type: ignore[comparison-overlap]
    assert NewAction2._action_function.__name__ == "my_new_action2"  # type: ignore[misc]
    assert NewAction2(direct_execute=False).execute(30) == float(30)
    assert NewAction2(direct_execute=False)(40) == float(40)
    # Normally, pyright should find the right type,
    # but not mypy
    # if TYPE_CHECKING:
    #     reveal_type(NewAction2.my_new_action2)
    #     reveal_type(NewAction2(10))

    # A little hacky, but this should do the job to get mypy to recognize
    # the types. Typeify is what we want to use.
    typed_new_act2 = action(NewAction2(direct_execute=False).my_new_action2)
    # if TYPE_CHECKING:
    #     reveal_type(typed_new_act2)
    #     reveal_type(typed_new_act2(10))
    assert typed_new_act2(60) == float(60)


def test_high_effort_typed_action_with_typeify() -> None:
    """Test the `typeify` function."""
    # See above in reveal_type to see you would need this for mypy
    NewAction2b = typeify(NewAction2.my_new_action2)  # noqa: N806
    assert NewAction2b(90) == float(90)
    # Normally, pyright **and** mypy should find the right type and not
    # throw any errors
    # if TYPE_CHECKING:
    #     reveal_type(NewAction2b)
    #     reveal_type(NewAction2b(10))


def test_action_with_tuple_arg_can_do_strict() -> None:
    class ActionWithTupleArg(Action):
        """Action with tuple argument."""

        @Action.function
        def action_with_tuple_arg(
            self, x: tuple[int, str]
        ) -> tuple[int, str]:  # pragma: no cover
            """Action with tuple argument.

            Args:
                x: A tuple of an integer and a string

            Returns:
                The same tuple
            """
            _ = self
            return x

    assert ActionWithTupleArg.strict_mode is True


def test_action_with_generic_list_no_strict() -> None:
    class ActionWithGenericList(Action):
        """Action with generic list."""

        @Action.function
        def action_with_generic_list(self, x: list) -> list[int]:  # type: ignore[type-arg] # pyright: ignore[reportMissingTypeArgument, reportUnknownParameterType] # pragma: no cover
            """Action with generic list.

            Args:
                x: A list of integers, or maybe not.

            Returns:
                A different list
            """
            _ = x, self  # pyright: ignore[reportUnknownVariableType]
            return [1, 2]

    assert ActionWithGenericList.strict_mode is False


def test_action_execute_with_wrong_args() -> None:
    with pytest.raises(
        ActionParamValidationError,
        match="Pydantic rejected the input arguments",
    ):
        _ = ActionTest0("Hello", 2)


def test_typed_action_execute_with_wrong_args() -> None:
    with pytest.raises(
        ActionParamValidationError,
        match="Pydantic rejected the input arguments",
    ):
        _ = ActionTest2(2, 2)


def format() -> None: ...  # noqa: A001 # pragma: no branch


def terminate() -> None: ...  # pragma: no branch


def test_action_with_python_built_in_name() -> None:
    with pytest.raises(
        ValueError,
        match=(
            r"The name of this action \('format'\) "
            "overrides a Python built-in name"
        ),
    ):
        _ = action(format)


def test_action_with_conatus_reserved_name() -> None:
    with pytest.raises(
        ValueError,
        match=(
            r"The name of this action \('terminate'\)"
            r" overrides a Conatus reserved name\."
        ),
    ):
        _ = action(terminate)


def test_typeify_callable_not_fn() -> None:
    # Checking that passing a normal looking callable
    # that is not a function fails typeify
    class MyCallable:
        def __init__(self, message: str) -> None:
            self.message: str = message

        def __call__(
            self, action: Action, name: str
        ) -> None:  # pragma: no cover
            ...

    with pytest.raises(
        TypeError,
        match="The callable must be a function",
    ):
        _ = typeify(MyCallable("Hello"))


# We don't really need to add arguments here, it's just to make sure
# that typeify works with top-level functions
def my_fn2() -> None: ...  # pragma: no branch


def test_typeify_simple_callable() -> None:
    with pytest.raises(
        TypeError,
        match="The function cannot be a top-level function",
    ):
        _ = typeify(my_fn2)  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]


def test_action_is_action() -> None:
    assert Action.is_action(my_fn2) == "none"
    assert Action.is_action(ActionTest0) == "class"
    assert Action.is_action(ActionTest0(direct_execute=False)) == "instance"


def test_convert_to_action() -> None:
    callable_ = my_fn2
    class_ = ActionTest0
    instance = ActionTest0(direct_execute=False)
    assert Action.is_action(convert_to_action(callable_)) == "instance"
    assert Action.is_action(convert_to_action(class_)) == "instance"
    assert Action.is_action(convert_to_action(instance)) == "instance"


def test_get_maybe_recipe_retrievability_instructions_with_wrong_fn() -> None:
    """Test a non-recipe action is handled correctly."""

    @action
    def offending_action(x: int) -> int:  # pragma: no cover
        return x

    assert offending_action.retrievability_info.recipe_retrievable is False
    assert (
        offending_action.retrievability_info.reason_why_not_retrievable
        == "within_locals"
    )
    assert (
        offending_action.get_maybe_recipe_retrievability_instructions() is None
    )


@action
def ok_action(x: int) -> int:  # pragma: no cover
    return x


def test_get_maybe_recipe_retrievability_instructions() -> None:
    """Test a non-recipe action is handled correctly."""

    assert ok_action.retrievability_info.recipe_retrievable is True
    assert ok_action.retrievability_info.reason_why_not_retrievable is None
    instructions = ok_action.get_maybe_recipe_retrievability_instructions()
    assert instructions is not None
    assert instructions == (
        RetrievabilityInstructions(
            imports=["tests", "action_core", "test_action"],
            qualname="ok_action",
            changes="{}",
        )
    )
    assert instructions.to_python_lines() == (
        "from tests.action_core.test_action import ok_action",
        None,
    )


def test_get_maybe_recipe_retrievability_instructions_changes() -> None:
    """Test a non-recipe action is handled correctly."""

    new_action = Action.with_config(
        desc="A new description, a new hope",
    )(direct_execute=False)
    instructions = new_action.get_maybe_recipe_retrievability_instructions()
    assert instructions is not None
    assert instructions.to_python_lines() == (
        "from conatus.actions.action import Action",
        'Action = Action.with_config(desc="A new description, a new hope")',
    )


def test_get_maybe_recipe_retrievability_instructions_chaos() -> None:
    """Test a non-recipe action is handled correctly."""

    assert ok_action.retrievability_info.recipe_retrievable is True
    assert ok_action.retrievability_info.reason_why_not_retrievable is None
    ok_action._changes = {"chaos_df": pd.DataFrame()}  # type: ignore[assignment]  # pyright: ignore[reportAttributeAccessIssue]
    with pytest.raises(
        TypeError,
        match=(
            "Even though the action is marked as retrievable, "
            r"we were not able to serialize the changes. "
            r"This is a bug, please report it."
        ),
    ):
        _ = ok_action.get_maybe_recipe_retrievability_instructions()


def test_action_function_inference_found_multiple_functions() -> None:
    with pytest.raises(
        ActionFunctionInferenceFoundMultipleFunctionsError,
        match="We tried to infer the action function for the class",
    ):

        class ActionTestNoActionFunctionDecorator(Action):  # pyright: ignore[reportUnusedClass]
            """Test action class #3"""

            def action_function_3(self, x: int) -> int:
                """Test action function #3

                Args:
                    x: An integer

                Returns:
                    The same integer
                """
                _ = self  # pragma: no cover
                return x  # pragma: no cover

            def action_function_4(self, x: int) -> int:
                """Test action function #4

                Args:
                    x: An integer

                Returns:
                    The same integer
                """
                _ = self  # pragma: no cover
                return x  # pragma: no cover


def test_action_function_inference() -> None:
    class ActionTestNoActionFunctionDecorator(Action):
        """Test action class with no action function decorator."""

        def action_function_10(self, x: int) -> int:
            """Test action function #10

            Args:
                x: An integer

            Returns:
                The same integer
            """
            _ = self  # pragma: no cover
            return x  # pragma: no cover

    assert (
        ActionTestNoActionFunctionDecorator._action_function
        == ActionTestNoActionFunctionDecorator.action_function_10
    )


def test_action_input_model() -> None:
    class ActionTestInputModel(Action):
        """Test action class with input model."""

        @Action.function
        def action_function_11(self, x: int) -> int:
            """Test action function #11

            Returns:
                The same integer
            """
            _ = self  # pragma: no cover
            return x  # pragma: no cover

    assert (
        ActionTestInputModel(direct_execute=False).input_model
        == ActionTestInputModel(
            direct_execute=False
        )._pydantic_models.input_model
    )


def test_pydantic_models_property() -> None:
    assert ok_action.pydantic_models == ok_action._pydantic_models
