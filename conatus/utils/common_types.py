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
