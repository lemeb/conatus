"""Printing for Agents."""

from abc import abstractmethod
from typing import (
    Protocol,
    override,
    runtime_checkable,
)

from pydantic import BaseModel

from conatus.actions.utils.function_info_types import add_indentation
from conatus.actions.utils.type_hint_handling import ParamType

DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE = 300


@runtime_checkable
class LLMReprProvider(Protocol):
    """Protocol for an LLM repr provider."""

    @abstractmethod
    def llm_repr(self) -> str:
        """Get the repr of the variable for the LLM."""
        ...  # pragma: no cover


def llm_repr(var: ParamType, max_var_repr_len: int | None = None) -> str:
    """Get the repr of the variable for the LLM.

    If the variable has a llm_repr method, we use that. Otherwise, we
    fallback to the default repr.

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
    return (
        f"{repr(var)[:max_var_repr_len]}... "
        f"(truncated after {max_var_repr_len} characters)"
    )


class XMLAbleBaseModel(BaseModel):
    """Base model that can be converted to XML."""

    indent: int = 0
    """The indentation of the model."""

    @override
    def __repr__(self) -> str:
        """Get the repr of the model.

        Returns:
            str: The repr of the model.
        """
        prepend = "\n"
        msg: list[str] = []
        for key, value in self:  # pyright: ignore[reportAny]
            if key == "indent":
                continue
            if issubclass(value.__class__, XMLAbleBaseModel):  # pyright: ignore[reportAny]
                value.indent = self.indent + 4
            field_info = self.model_fields[key]
            if field_info.description or len(field_info.metadata) > 0:
                desc_from_desc = (field_info.description or "").replace('"', "")
                desc = (
                    f' description="{desc_from_desc}'
                    f'{" ".join(field_info.metadata)}"'
                )
            else:
                desc = ""
            msg.append(f"<{key}{desc}>{value!r}</{key}>")
        append = "\n"
        return add_indentation(prepend + "\n".join(msg) + append, self.indent)
