"""Types for the [`BaseTask`][conatus_core.tasks.base.BaseTask] and subclasses."""  # noqa: E501

from typing import Literal, TypeAlias

# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53

ExpectedInputForm: TypeAlias = Literal["none", "singleton", "list", "dict"]
"""The form of the inputs of the agent.

Can be `"none"`, `"singleton"`, `"list"`, or `"dict"`.
"""

ExpectedOutputForm: TypeAlias = ExpectedInputForm
"""The form of the outputs of the agent.

Can be `"none"`, `"singleton"`, `"list"`, or `"dict"`.
"""
