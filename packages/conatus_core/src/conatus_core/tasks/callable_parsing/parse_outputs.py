"""Module for parsing the outputs of a callable."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from conatus_common._types import ParamType

    from conatus_core.runtime.variable import RuntimeVariable
    from conatus_core.tasks.definition import TaskDefinition


def convert_to_output_form(  # noqa: PLR0911
    definition: TaskDefinition,
    results: dict[str, RuntimeVariable],
) -> object:
    """Convert the results to the output form.

    This method can be overridden by the user in the task class.

    Args:
        definition: The definition of the task.
        results: The results of the task.

    Returns:
        The results of the task in the output form.

    Raises:
        ValueError: If the output is not present in the results.
    """
    match definition.outputs_form:
        case "singleton":
            val = next(iter(results.values())).value
            return str(val) if definition.flatten_output_to_string else val
        case "list":
            return tuple(v.value for v in results.values())
        case "dict":
            return {k: v.value for k, v in results.items()}
        case "none":
            return None
        case None:
            # We need to make sure that the arguments match the output
            # format expected by the task.
            res: list[ParamType] = []
            for k in definition.outputs:
                if k not in results:
                    msg = (
                        f"The output '{k}' is expected by the task, "
                        "but it is not present in the results."
                    )
                    raise ValueError(msg)
                res.append(results[k].value)
            if len(res) == 0:
                return None
            if len(res) == 1:
                return res[0]
            return tuple(res)
