"""Types for the Agent classes.

(also, it prevents circular imports)
"""

from typing import Literal

type ExpectedInputType = Literal["none", "singleton", "list", "dict"]
type ExpectedOutputType = ExpectedInputType
