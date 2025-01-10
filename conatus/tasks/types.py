"""Types for the [`BaseTask`][conatus.tasks.base.BaseTask] and subclasses."""

from typing import Literal

# Unfortunately, `mkdocstrings` does not seem to play very well
# with `type` declarations, so we have to redefine them again and
# document the new attribute instead.
type _ExpectedInputForm = Literal["none", "singleton", "list", "dict"]
type _ExpectedOutputForm = _ExpectedInputForm

ExpectedInputForm = _ExpectedInputForm
"""The form of the inputs of the agent.

Can be `"none"`, `"singleton"`, `"list"`, or `"dict"`.
"""

ExpectedOutputForm = _ExpectedOutputForm
"""The form of the outputs of the agent.

Can be `"none"`, `"singleton"`, `"list"`, or `"dict"`.
"""
