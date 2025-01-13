"""Printing for Agents."""

import sys
from abc import abstractmethod
from collections.abc import Iterable
from typing import (
    Protocol,
    runtime_checkable,
)

from pydantic import BaseModel

from conatus._types import ParamType
from conatus.actions.utils.function_info_types import add_indentation

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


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
    if len(repr(var)) <= max_var_repr_len:
        return repr(var)
    return (
        f"{repr(var)[:max_var_repr_len]}... "
        f"(truncated after {max_var_repr_len} characters)"
    )


class XMLAbleBaseModel(BaseModel):
    """Base model that can be converted to XML."""

    xml_name: str = ""
    """The name of the XML tag.

    If not provided, the name of the model will be used.
    """

    indent: int = 0
    """The indentation of the model."""

    def __init__(self, **data: ParamType) -> None:
        """Initialize the model.

        Passthrough to the BaseModel class.

        Args:
            **data: The data to initialize the model with.
        """
        super().__init__(**data)

    @staticmethod
    def _parse_metadata(
        metadata: list[ParamType],
    ) -> tuple[str | None, dict[str, ParamType]]:
        """Parse the metadata of a field.

        The metadata is a list of strings and dictionaries. The first string
        is the description, and the rest are the attributes.

        Args:
            metadata: The metadata of the field.

        Returns:
            tuple[str | None, dict[str, ParamType]]: The description and
                attributes of the field.
        """
        description: str | None = None
        attributes: dict[str, ParamType] = {}
        for i, item in enumerate(metadata):
            match i:
                case 0:
                    description = str(item)
                case 1:
                    attributes = item if isinstance(item, dict) else {}
                case _:
                    break
        return description, attributes.copy()

    @staticmethod
    def attrs_to_str(attributes: dict[str, ParamType] | BaseModel) -> str:
        """Convert the attributes to a string.

        Args:
            attributes: The attributes to convert to a string.

        Returns:
            str: The attributes as a string.
        """
        if isinstance(attributes, BaseModel):
            attributes = attributes.model_dump()
        return (
            " " + " ".join(f'{k}="{v}"' for k, v in attributes.items())
            if attributes
            else ""
        )

    def repr_list_of_items(
        self,
        *,
        field_value: Iterable[ParamType],
        field_key: str,
        desc: str,
        attributes: dict[str, ParamType],
    ) -> str:
        """Get the repr of a list of items.

        Args:
            field_value: The value of the field.
            field_key: The key of the field.
            desc: The description of the field.
            attributes: The attributes of the field.

        Returns:
            str: The repr of the list of items.
        """
        items_reprs: list[str] = []
        item_tag = attributes.get("item_tag")
        for v in field_value:
            if isinstance(v, XMLAbleBaseModel):
                v.indent = self.indent + 4
                items_reprs.append(add_indentation(repr(v), 4))
                continue
            if item_tag:
                items_reprs.append(f"<{item_tag}>{v!r}</{item_tag}>")
            else:
                items_reprs.append(f"{v!r}")
        for i, item_repr in enumerate(items_reprs):
            if item_repr[-1] == "\n":
                items_reprs[i] = item_repr[:-1]
        value_str = "\n" + "\n".join(items_reprs) + "\n"
        _ = attributes.pop("item_tag", None)
        attrs = self.attrs_to_str(attributes)
        prepend = f"<{field_key}{desc}{attrs}>"
        append = f"</{field_key}>"
        return prepend + value_str + append

    @override
    def __repr__(self) -> str:
        """Get the repr of the model.

        Returns:
            str: The repr of the model.
        """
        xml_name = self.xml_name or self.__class__.__name__

        # Each field will be represented as an XML tag.
        field_reprs: list[str] = []
        reserved_fields = {"xml_name", "indent", "multiline"}
        for field_key, field_value in self:  # pyright: ignore[reportAny]
            field_info = self.model_fields[field_key]

            # Get the metadata of the field (in the case of `Annotated` fields)
            metadata: list[ParamType] = field_info.metadata or []
            description, attributes = self._parse_metadata(metadata)
            if field_key in reserved_fields or attributes.get(
                "skip_repr", False
            ):
                continue

            # If the field is an `XMLAbleBaseModel`, we defer to its repr.
            # We just need to increase the indentation of the field.
            if issubclass(field_value.__class__, XMLAbleBaseModel):  # pyright: ignore[reportAny]
                field_value.indent = self.indent + 4
                field_reprs.append(add_indentation(repr(field_value), 4))  # pyright: ignore[reportAny]
                continue

            # Get the description of the field (if not empty string or None)
            if field_info.description or description:
                desc_from_desc = (field_info.description or "").replace('"', "")
                desc_from_desc += " " if desc_from_desc else ""
                desc = f' description="{desc_from_desc}{description}"'
            else:
                desc = ""

            # If the field is a list, tuple, or set, we need to handle it
            # differently.
            if isinstance(field_value, (list | tuple | set)):
                field_reprs.append(
                    add_indentation(
                        self.repr_list_of_items(
                            field_value=field_value,  # pyright: ignore[reportUnknownArgumentType]
                            field_key=field_key,
                            desc=desc,
                            attributes=attributes,
                        ),
                        4,
                    )
                )
                continue

            # Handle attributes
            attrs = self.attrs_to_str(attributes)
            field_repr = repr(field_value).replace("\\n", "\n")  # pyright: ignore[reportAny]
            if attributes.get("multiline", False):
                field_repr = "\n" + add_indentation(field_repr, 4) + "\n"
            field_reprs.append(
                add_indentation(
                    f"<{field_key}{desc}{attrs}>{field_repr}</{field_key}>",
                    4,
                )
            )

        for i, field_repr in enumerate(field_reprs):
            if field_repr[-1] == "\n":
                field_reprs[i] = field_repr[:-1]
        prepend, append = f"<{xml_name}>\n", f"\n</{xml_name}>\n"
        return prepend + "\n".join(field_reprs) + append
