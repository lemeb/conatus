"""Types for the Agent classes.

(also, it prevents circular imports)
"""

from typing import Literal, TypeAlias

# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53

ExpectedInputType: TypeAlias = Literal["none", "singleton", "list", "dict"]
ExpectedOutputType: TypeAlias = ExpectedInputType
