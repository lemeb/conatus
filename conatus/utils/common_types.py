"""Common types shared across the project."""

from pydantic import BaseModel, ConfigDict

cfg_all_types = ConfigDict(arbitrary_types_allowed=True)


class ArbitraryBaseModel(BaseModel):
    """Base model for arbitrary types.

    This model is used to allow arbitrary types in the models.
    """

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]


class NoExtraBaseModel(BaseModel):
    """Base model that forbids extra fields."""

    model_config = ConfigDict(extra="forbid")  # pyright: ignore[reportUnannotatedClassAttribute]


class IgnoreExtraBaseModel(BaseModel):
    """Base model that ignores extra fields."""

    model_config = ConfigDict(extra="ignore")  # pyright: ignore[reportUnannotatedClassAttribute]


class FrozenArbitraryBaseModel(BaseModel):
    """Base model that is frozen and allows arbitrary types."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)  # pyright: ignore[reportUnannotatedClassAttribute]


JSONPrimitives = str | int | float | bool | None
"""JSON primitives type alias."""

JSONLevel1 = (
    JSONPrimitives
    | dict[str, JSONPrimitives]
    | list[JSONPrimitives]
    | tuple[JSONPrimitives, ...]
)
"""JSON level with one level of nesting."""

JSONLevel2 = (
    JSONPrimitives
    | dict[str, JSONLevel1]
    | list[JSONLevel1]
    | tuple[JSONLevel1, ...]
)
"""JSON level with two levels of nesting."""

JSONLevel3 = (
    JSONPrimitives
    | dict[str, JSONLevel2]
    | list[JSONLevel2]
    | tuple[JSONLevel2, ...]
)
"""JSON level with three levels of nesting."""

JSONLevel4 = (
    JSONPrimitives
    | dict[str, JSONLevel3]
    | list[JSONLevel3]
    | tuple[JSONLevel3, ...]
)
"""JSON level with four levels of nesting."""

JSONLevel5 = (
    JSONPrimitives
    | dict[str, JSONLevel4]
    | list[JSONLevel4]
    | tuple[JSONLevel4, ...]
)
"""JSON level with five levels of nesting."""

JSONLevel6 = (
    JSONPrimitives
    | dict[str, JSONLevel5]
    | list[JSONLevel5]
    | tuple[JSONLevel5, ...]
)
"""JSON level with six levels of nesting."""

JSONLevel7 = (
    JSONPrimitives
    | dict[str, JSONLevel6]
    | list[JSONLevel6]
    | tuple[JSONLevel6, ...]
)
"""JSON level with seven levels of nesting."""

JSONLevel8 = (
    JSONPrimitives
    | dict[str, JSONLevel7]
    | list[JSONLevel7]
    | tuple[JSONLevel7, ...]
)
"""JSON level with eight levels of nesting."""

JSONLevel9 = (
    JSONPrimitives
    | dict[str, JSONLevel8]
    | list[JSONLevel8]
    | tuple[JSONLevel8, ...]
)
"""JSON level with nine levels of nesting."""

JSONLevel10 = (
    JSONPrimitives
    | dict[str, JSONLevel9]
    | list[JSONLevel9]
    | tuple[JSONLevel9, ...]
)
"""JSON levels with up to 10 levels of nesting."""
DeepConstJSONSchema = (
    JSONPrimitives | dict[str, JSONLevel10] | list[JSONLevel10]
)
"""JSON schema with a maximum of 10 levels of nesting."""
ConstJSONSchema = JSONPrimitives | dict[str, JSONLevel2] | list[JSONLevel2]
"""JSON schema with a maximum of 2 levels of nesting."""

JSONType = JSONLevel3
"""Default JSON type alias, with a maximum of 3 levels of nesting."""

InvariantJSONDict = (
    dict[str, float] | dict[str, str] | dict[str, bool] | dict[str, None]
)
"""Invariant JSON dictionary type alias."""
