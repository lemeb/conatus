"""Common types shared across the project."""

from pydantic.config import ConfigDict
from pydantic.main import BaseModel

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
JSONLevel1 = JSONPrimitives | dict[str, JSONPrimitives] | list[JSONPrimitives]
JSONLevel2 = JSONPrimitives | dict[str, JSONLevel1] | list[JSONLevel1]
JSONLevel3 = JSONPrimitives | dict[str, JSONLevel2] | list[JSONLevel2]
JSONLevel4 = JSONPrimitives | dict[str, JSONLevel3] | list[JSONLevel3]
JSONLevel5 = JSONPrimitives | dict[str, JSONLevel4] | list[JSONLevel4]
JSONLevel6 = JSONPrimitives | dict[str, JSONLevel5] | list[JSONLevel5]
JSONLevel7 = JSONPrimitives | dict[str, JSONLevel6] | list[JSONLevel6]
JSONLevel8 = JSONPrimitives | dict[str, JSONLevel7] | list[JSONLevel7]
JSONLevel9 = JSONPrimitives | dict[str, JSONLevel8] | list[JSONLevel8]
JSONLevel10 = JSONPrimitives | dict[str, JSONLevel9] | list[JSONLevel9]
DeepConstJSONSchema = (
    JSONPrimitives | dict[str, JSONLevel10] | list[JSONLevel10]
)
ConstJSONSchema = JSONPrimitives | dict[str, JSONLevel2] | list[JSONLevel2]

JSONType = JSONLevel3

InvariantJSONDict = (
    dict[str, float] | dict[str, str] | dict[str, bool] | dict[str, None]
)
