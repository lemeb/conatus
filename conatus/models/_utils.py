"""Utility functions for the models."""

# pyright: reportUnknownVariableType=false, reportExplicitAny=false
# pyright: reportAny=false

from typing import Any

from pydantic import BaseModel


def recursive_dict(d: BaseModel) -> dict[str, Any]:
    """Convert a Pydantic model to a dictionary.

    Normally, with Pydantic models, we can use the `model_dump` method to
    convert the object to a dictionary. However, sometimes this fails (most
    likely because of recursive structures). This function provides a
    workaround.
    """
    new_d = {}
    for k, v in dict(d).items():
        if isinstance(v, list):
            new_d[k] = [
                recursive_dict(i) if isinstance(i, BaseModel) else i for i in v
            ]
        else:
            new_d[k] = recursive_dict(v) if isinstance(v, BaseModel) else v
    return new_d
