"""Variables in the runtime."""

from __future__ import annotations

import sys
from abc import abstractmethod
from typing import Protocol, runtime_checkable

# Necessary to import these types for Pydantic
from conatus._types import ParamType, TypeOfType  # noqa: TC001
from conatus.utils.common_types import ArbitraryBaseModel
from conatus.utils.errors import InvalidStepNumberError

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE = 300
"""The default maximum length of the repr of a variable."""

DEFAULT_MAX_RESULT_REPR_LEN = 2000
"""The default maximum length of the repr of a result."""


@runtime_checkable
class LLMReprProvider(Protocol):
    """Protocol for objects that can provide a custom repr for the LLM."""

    @abstractmethod
    def llm_repr(self) -> str:
        """Get the repr of the object for the LLM."""
        ...  # pragma: no cover


@runtime_checkable
class LLMImageReprProvider(Protocol):
    """Protocol for objects whose custom repr is an image and a text."""

    @abstractmethod
    def llm_image_repr(self) -> tuple[str, str]:
        """Get the repr of the object for the LLM.

        Returns:
            (str): The text caption.
            (str): The image data, encoded in base64.
        """
        ...  # pragma: no cover


def llm_repr(
    var: ParamType, max_var_repr_len: int | None = None
) -> tuple[str, str | None]:
    """Get the repr of the object for the LLM.

    If the variable has a [`llm_repr`
    ][conatus.runtime.variable.LLMReprProvider.llm_repr] or a [`llm_image_repr`
    ][conatus.runtime.variable.LLMImageReprProvider.llm_image_repr] method,
    we use that. Otherwise, we fallback to the default [`repr`][repr] function.

    Note that `max_var_repr_len` is honored only for the text value of the
    variable.

    Args:
        var: The variable to get the repr of.
        max_var_repr_len: The maximum length of the repr of the variable.

    Returns:
        str: The repr of the variable.
    """
    repr_txt: str
    repr_img: str | None
    if max_var_repr_len is None:
        max_var_repr_len = DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE
    if isinstance(var, LLMImageReprProvider):
        repr_txt, repr_img = var.llm_image_repr()
    elif isinstance(var, LLMReprProvider):
        repr_txt = var.llm_repr()
        repr_img = None
    else:
        repr_txt = repr(var)
        repr_img = None
    if len(repr_txt) <= max_var_repr_len:
        return repr_txt, repr_img
    return (
        f"{repr_txt[:max_var_repr_len]}... "
        f"(truncated after {max_var_repr_len} characters)"
    ), repr_img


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
       method. Note that reprs are a tuple of text and image reprs (see below).

    # Storing variable representations

    Variables can be represented in two ways: as text and as images.

    By default, we use Python's built-in [`repr`][repr] function to store the
    text representations of the variables. This is done both for historical
    tracking, and because we send text data to the LLM. In order to avoid
    prompts that are too long, we truncate the text representations of the
    variables to a maximum length of 300 characters by default. (This can be
    changed by setting the `max_var_repr_len` argument in the constructor.)

    Classes that want to provide a custom [`repr`][repr] method for the LLM
    should follow the [`LLMReprProvider`
    ][conatus.runtime.variable.LLMReprProvider] protocol by implementing the
    [`llm_repr`][conatus.runtime.variable.LLMReprProvider.llm_repr] method.

    Classes that want to provide a custom image and text repr for the LLM
    should follow the [`LLMImageReprProvider`
    ][conatus.runtime.variable.LLMImageReprProvider] protocol by implementing
    the [`llm_image_repr`
    ][conatus.runtime.variable.LLMImageReprProvider.llm_image_repr] method.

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
        (0, ("1", None)),
        (10, ("2", None)),
    ]
    assert var.repr_at_step(0) == ("1", None)
    assert var.repr_at_step(10) == ("2", None)
    assert var.repr_at_step(4) == ("1", None)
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
    assert var.value_repr == ("123... (truncated)", None)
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

    value_repr_history: list[tuple[int, tuple[str, str | None]]]
    """List of all of the values the variable has taken on.

    The list is of the following form:

    ```
    [(step_number, (value_repr_txt, optional_value_repr_img)), ...]
    ```

    To avoid memory issues, we only track the changes in the value of the
    variable. To find the value of the variable at a
    given step, we can use the [`repr_at_step`
    ][conatus.runtime.variable.RuntimeVariable.repr_at_step] method.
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
        llm_repr_txt, llm_repr_img = llm_repr(value, max_var_repr_len)
        data = {
            "name": name,
            "type_hint": type_hint or type(value),
            "value": value,
            "imported": imported,
            "value_repr_history": [
                (initial_step, (llm_repr_txt, llm_repr_img))
            ],
        }
        super().__init__(**data)

    def update(
        self,
        value: ParamType,
        step: int,
        *,
        skip_if_equal: bool = False,
        max_var_repr_len: int | None = None,
    ) -> bool:
        """Update the value of the variable.

        If you want to ensure that the history is not polluted by duplicates,
        you can use the `skip_if_equal` argument.

        We return a boolean indicating whether the variable was updated.

        ```python
        from conatus.runtime.variable import RuntimeVariable

        var0 = RuntimeVariable("var0", 0)
        var0.update(1, step=1)
        assert var0.value_repr_history == [(0, ("0", None)), (1, ("1", None))]

        # You can also ensure that the history is not polluted by duplicates
        var0.update(1, step=2, skip_if_equal=True)
        assert var0.value_repr_history == [(0, ("0", None)), (1, ("1", None))]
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
            max_var_repr_len: The maximum length of the repr of the variable.
                Note that since we only update if the repr has changed,
                changing this parameter over the lifetime of the variable
                might cause updates to happen when they otherwise wouldn't.

                If not provided, will eventually default to
                [`DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE`
                ][conatus.runtime.variable.DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE].

        Returns:
            bool: Whether the variable was updated.
        """
        llm_repr_txt, llm_repr_img = llm_repr(value, max_var_repr_len)
        if skip_if_equal and self.value_repr == (llm_repr_txt, llm_repr_img):
            return False
        self.value = value
        self.value_repr_history.append((step, (llm_repr_txt, llm_repr_img)))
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
    def value_repr(self) -> tuple[str, str | None]:
        """Get the repr of the value of the variable.

        The first element of the tuple is the text repr, and the second is
        the image repr.
        """
        return self.value_repr_history[-1][1]

    @override
    def __repr__(self) -> str:
        """Get the repr of the variable.

        Here, we hide the image repr for readability.

        Returns:
            str: The repr of the variable.
        """
        repr_value_repr_history = [
            f"({step}, {repr_txt}, {'<b64img_str>' if repr_img else 'None'})"
            for step, (repr_txt, repr_img) in self.value_repr_history
        ]
        return (
            "RuntimeVariable("
            f"name={self.name}, "
            f"value={self.value_repr[0]}, "
            f"type_hint={self.type_hint}, "
            f"imported={self.imported}, "
            f"value_repr_history={repr_value_repr_history}"
            ")"
        )
