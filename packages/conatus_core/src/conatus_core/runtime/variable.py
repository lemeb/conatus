"""Variables in the runtime."""

# Fine to have abstract method in a protocol
# pyright: reportInvalidAbstractMethod=false

from __future__ import annotations

import sys
from abc import abstractmethod
from typing import TYPE_CHECKING, Protocol, runtime_checkable

# Necessary to import these types for Pydantic (resolved at runtime for the
# model), so they cannot move into a TYPE_CHECKING block.
from conatus_common._types import ParamType, TypeOfType  # noqa: TC002
from conatus_common.common_constants import (
    DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE,
)
from conatus_common.common_types import ArbitraryBaseModel
from conatus_common.errors import InvalidStepNumberError

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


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

        !!! note "Only JPEG in base64 are allowed"

            We only support JPEG images in base64, but this might change in
            the future.

        Returns:
            (str): The text caption.
            (str): The image data, encoded in JPEG and in base64.
        """
        ...  # pragma: no cover


def llm_repr(
    var: ParamType, max_var_repr_len: int | None = None
) -> tuple[str, str | None]:
    """Get the repr of the object for the LLM.

    If the variable has a [`llm_repr`
    ][conatus_core.runtime.variable.LLMReprProvider.llm_repr] or a
    [`llm_image_repr`
    ][conatus_core.runtime.variable.LLMImageReprProvider.llm_image_repr] method,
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
    """Variable wrapper for the [`Runtime`][conatus_core.runtime.runtime.Runtime]."""  # noqa: E501

    name: str
    """The name of the variable."""

    type_hint: TypeOfType
    """The type hint of the variable."""

    value: ParamType
    """The value of the variable."""

    imported: bool
    """Whether the variable was imported.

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
    ][conatus_core.runtime.variable.RuntimeVariable.repr_at_step] method.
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
        """Initialize the RuntimeVariable.

        Args:
            name: The name of the variable.
            value: The value of the variable.
            type_hint: The type hint of the variable.
            initial_step: The step number at which the variable was initialized.
            imported: Whether the variable is imported.
            max_var_repr_len: The maximum length of the repr of the variable.

                If not provided, will eventually default to
                [`DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE`
                ][conatus_core.runtime.variable.DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE].
        """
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
        you can use the [`skip_if_equal`
        ][conatus_core.runtime.variable.RuntimeVariable.update(skip_if_equal)]
        argument.

        We return a boolean indicating whether the variable was updated.

        ```python
        from conatus_core.runtime.variable import RuntimeVariable

        var0 = RuntimeVariable("var0", 0)
        var0.update(1, step=1)
        assert var0.value_repr_history == [(0, ("0", None)), (1, ("1", None))]

        # You can also ensure that the history is not polluted by duplicates
        var0.update(1, step=2, skip_if_equal=True)
        assert var0.value_repr_history == [(0, ("0", None)), (1, ("1", None))]
        ```

        !!! warning

            The [`skip_if_equal`
            ][conatus_core.runtime.variable.RuntimeVariable.update(skip_if_equal)]
            argument does not compare the values themselves, but rather the
            representations of the values as returned by [`repr`][repr] or
            [`llm_repr`
            ][conatus_core.runtime.variable.LLMReprProvider.llm_repr]. We do
            this
            so that mutable variables can be tracked over time.

            This means, however, that using this argument will incur a
            performance cost, as we need to compute the repr of the value at
            each step.

        Args:
            value: The new value of the variable.
            step: The step number.
            skip_if_equal: If [`True`][True], the variable will not be updated
                if the new value is equal to the current value. Because the
                value can be mutable, we compare the representations of the
                values instead of the values themselves.
            max_var_repr_len: The maximum length of the repr of the variable.
                Note that since we only update if the repr has changed,
                changing this parameter over the lifetime of the variable
                might cause updates to happen when they otherwise wouldn't.

                If not provided, will eventually default to
                [`DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE`
                ][conatus_core.runtime.variable.DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE].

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
    def _convert_type_str_to_potential_var_name(type_str: str) -> str:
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
                step number in the
                [`value_repr_history`
                ][conatus_core.runtime.variable.RuntimeVariable.value_repr_history].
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
        """The latest repr (text, image) of the variable."""
        return self.value_repr_history[-1][1]

    @override
    def __repr__(self) -> str:
        """Override of the [`repr`][repr] method for printing outside of LLM calls.

        Note that we hide the image repr for readability.

        Returns:
            str: The repr of the variable.
        """  # noqa: E501
        repr_value_repr_history = (", ").join(
            [
                f"({step}, {repr_txt}, "
                f"{'<b64img_str>' if repr_img else 'None'})"
                for step, (repr_txt, repr_img) in self.value_repr_history
            ]
        )
        return (
            "RuntimeVariable("
            f"name={self.name}, "
            f"value={self.value_repr[0]}, "
            f"type_hint={self.type_hint}, "
            f"imported={self.imported}, "
            f"value_repr_history=[{repr_value_repr_history}]"
            ")"
        )


if TYPE_CHECKING:
    from conatus_common.runtime_protocols import (
        RuntimeVariable as _RuntimeVariableProto,
    )

    def _assert_runtime_variable_conformance(  # pyright: ignore[reportUnusedFunction]
        v: RuntimeVariable,
    ) -> _RuntimeVariableProto:
        return v  # basedpyright reportReturnType if the class drifts
