"""Common types shared across the project."""

from pydantic.config import ConfigDict
from pydantic.main import BaseModel

cfg_all_types = ConfigDict(arbitrary_types_allowed=True)


class ArbitraryBaseModel(BaseModel):
    """Base model for arbitrary types.

    This model is used to allow arbitrary types in the models.
    """

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
