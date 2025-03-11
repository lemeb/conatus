"""Variables in the runtime."""

from abc import abstractmethod
from typing import Protocol, runtime_checkable

from conatus._types import ParamType, TypeOfType
from conatus.utils.common_types import ArbitraryBaseModel
from conatus.utils.errors import InvalidStepNumberError

DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE = 300


@runtime_checkable
class LLMReprProvider(Protocol):
    """Protocol for objects that can provide a custom repr for the LLM."""

    @abstractmethod
    def llm_repr(self) -> str:
        """Get the repr of the object for the LLM."""
        ...  # pragma: no cover


def llm_repr(var: ParamType, max_var_repr_len: int | None = None) -> str:
    """Get the repr of the object for the LLM.

    If the variable has a `llm_repr` method, we use that. Otherwise, we
    fallback to the default [`repr`][repr] function.

    Args:
        var: The variable to get the repr of.
        max_var_repr_len: The maximum length of the repr of the variable.

    Returns:
        str: The repr of the variable.
    """
    if max_var_repr_len is None:
        max_var_repr_len = DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE
    if isinstance(var, LLMReprProvider):
        return var.llm_repr()
    if len(repr(var)) <= max_var_repr_len:
        return repr(var)
    return (
        f"{repr(var)[:max_var_repr_len]}... "
        f"(truncated after {max_var_repr_len} characters)"
    )


class RuntimeVariable(ArbitraryBaseModel):
    """Variable wrapper for the runtime.

    This wrapper offers the following niceties:

    1. Automatic type-hinting of the variable. (Note that you can pass a
       `type_hint` to the constructor to override the type hint.)
    2. The variable can be updated over time through the [`update`
       method][conatus.runtime.variable.RuntimeVariable.update]. (Note that you
       need to specify the step number, as it is not tracked automatically.)
    3. The variable history is tracked in the [`value_repr_history`
       attribute][conatus.runtime.variable.RuntimeVariable.value_repr_history],
       and you can inspect the history of the variable over time through the
       [`repr_at_step`][conatus.runtime.variable.RuntimeVariable.repr_at_step]
       method.

    # Storing variable representations

    We make heavy use of Python's built-in [`repr`][repr] function to store the
    representations of the variables. This is done both for historical
    tracking, and because we send text data to the LLM.

    Classes that want to provide a custom [`repr`][repr] method for the LLM
    should follow the [`LLMReprProvider`
    ][conatus.runtime.variable.LLMReprProvider] protocol by implementing the
    [`llm_repr`][conatus.runtime.variable.LLMReprProvider.llm_repr] method.

    # Handling new variable values

    The [`update`][conatus.runtime.variable.RuntimeVariable.update] method
    allows you to update the value of the variable at a given step.

    If you are not sure about whether the variable has actually been updated,
    you can use the `skip_if_equal` argument.

    # Examples

    ## Handling a variable

    ```python
    from conatus.runtime.variable import RuntimeVariable

    # Equivalent to 'my_var = 1'
    var = RuntimeVariable("my_var", 1)
    var.update(2, step=10)

    # And now you can inspect the history of the variable over time
    assert var.value_repr_history == [
        (0, "1"),
        (10, "2"),
    ]
    assert var.repr_at_step(0) == "1"
    assert var.repr_at_step(10) == "2"
    assert var.repr_at_step(4) == "1"
    ```

    ## Providing a custom repr for the LLM

    ```python
    from conatus.runtime.variable import RuntimeVariable

    class AnonymizedAPIKey:

        api_key: str

        def __init__(self, api_key: str) -> None:
            self.api_key = api_key

        def llm_repr(self) -> str:
            return self.api_key[:3] + "... (truncated)"

    var = RuntimeVariable("my_var", AnonymizedAPIKey("1234567890"))
    assert var.value_repr == "123... (truncated)"
    ```
    """

    name: str
    """The name of the variable."""

    type_hint: TypeOfType
    """The type hint of the variable."""

    value: ParamType
    """The value of the variable."""

    imported: bool
    """Whether the variable is imported.

    "imported" here means that it was initialized at the start of the runtime,
    and that it was not initialized by an operation in the task run.
    """

    value_repr_history: list[tuple[int, str]]
    """Tuple of all of the values the variable has taken on.

    To avoid memory issues, we only track the changes in the value of the
    variable. This means that the value_repr_history is of the form
    [(step_number, value_repr), ...]. To find the value of the variable at a
    given step, we can use the value_at_step method.
    """

    def __init__(
        self,
        name: str,
        value: ParamType,
        type_hint: TypeOfType | None = None,
        *,
        initial_step: int = 0,
        imported: bool = False,
        max_var_repr_len: int | None = None,
    ) -> None:
        """Initialize the RuntimeVariable."""
        data = {
            "name": name,
            "type_hint": type_hint or type(value),
            "value": value,
            "imported": imported,
            "value_repr_history": [
                (initial_step, llm_repr(value, max_var_repr_len))
            ],
        }
        super().__init__(**data)

    def update(
        self,
        value: ParamType,
        step: int,
        *,
        skip_if_equal: bool = False,
    ) -> bool:
        """Update the value of the variable.

        If you want to ensure that the history is not polluted by duplicates,
        you can use the `skip_if_equal` argument.

        We return a boolean indicating whether the variable was updated.

        ```python
        from conatus.runtime.variable import RuntimeVariable

        var0 = RuntimeVariable("var0", 0)
        var0.update(1, step=1)
        assert var0.value_repr_history == [(0, "0"), (1, "1")]

        # You can also ensure that the history is not polluted by duplicates
        var0.update(1, step=2, skip_if_equal=True)
        assert var0.value_repr_history == [(0, "0"), (1, "1")]
        ```

        !!! warning

            The `skip_if_equal` argument does not compare the values
            themselves, but rather the representations of the values as
            returned by [`repr`][repr] or [`llm_repr`
            ][conatus.runtime.variable.LLMReprProvider.llm_repr]. We do this
            so that mutable variables can be tracked over time.

            This means, however, that using this argument will incur a
            performance cost, as we need to compute the repr of the value at
            each step.

        Args:
            value: The new value of the variable.
            step: The step number.
            skip_if_equal: If `True`, the variable will not be updated if the
                new value is equal to the current value. Because the value can
                be mutable, we compare the representations of the values
                instead of the values themselves.

        Returns:
            bool: Whether the variable was updated.
        """
        if skip_if_equal and self.value_repr == llm_repr(value):
            return False
        self.value = value
        self.value_repr_history.append((step, llm_repr(value)))
        return True

    @staticmethod
    def _convert_type_str_to_potential_var_name(
        type_str: str,
    ) -> str:
        """Convert a type string to a potential variable name.

        This is very much a belts-and-suspenders safety net in case one of
        the type identifiers contain something like a '[', but it's not
        clear that it's necessary in practice.

        Args:
            type_str: The type string.

        Returns:
            str: The potential variable name.
        """
        clean_type_str = ""
        for letter in type_str:
            if letter.isidentifier():
                clean_type_str += letter
            else:
                clean_type_str += "_"
        return clean_type_str

    def repr_at_step(self, step: int) -> tuple[str, str | None]:
        """Get the repr (text, image) of the variable at a given step.

        Args:
            step: The step number. Use -1 to get the latest value.

        Returns:
            str: The text repr of the value of the variable at the given step.
            str | None: The image repr of the value of the variable at the
                given step, if applicable.

        Raises:
            InvalidStepNumberError: If the step number is invalid, either
                because it is negative or because it is lower than the first
                step number in the value_repr_history.
        """
        # Start at the end of the list and work backwards until we find a step
        # number that is less than or equal to the given step.
        if step == -1:
            return self.value_repr
        if step < 0:
            msg = "Step number must be 0 or more, or -1 for the latest value."
            raise InvalidStepNumberError(msg)
        for step_number, value_repr in reversed(self.value_repr_history):
            if step_number <= step:
                return value_repr
        msg = f"The variable was not yet defined at step {step}."
        msg += "Variable history: \n"
        msg += str(self.value_repr_history)
        raise InvalidStepNumberError(msg)

    @property
    def value_repr(self) -> str:
        """Get the repr of the value of the variable."""
        return self.value_repr_history[-1][1]
