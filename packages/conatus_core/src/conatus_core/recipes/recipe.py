"""Module defining the recipes."""

from dataclasses import dataclass, field
from typing import Literal, overload

from toolslurp.action import Action
from toolslurp.utils.type_hint_handling import process_typehint

from conatus_core.runtime.state import (
    RuntimeStateStep,
)
from conatus_core.tasks.definition import TaskDefinition


@dataclass
class Recipe:
    """A recipe."""

    steps: list[RuntimeStateStep] = field(default_factory=list)
    """The steps of the recipe."""

    actions: list[Action] = field(default_factory=list)
    """The actions of the recipe."""

    # NOTE: BEWARE MESSY CODE

    @overload
    def get_all_imports(self, *, skip_action_imports: Literal[True]) -> str: ...

    @overload
    def get_all_imports(
        self, *, skip_action_imports: bool = False
    ) -> str | None: ...

    def get_all_imports(  # noqa: C901, PLR0912
        self, *, skip_action_imports: bool = False
    ) -> str | None:
        """Get all the imports of the recipe.

        Args:
            skip_action_imports: Whether to skip the imports of the actions.

        Returns:
            The code of the imports of the recipe, or None if the recipe
                contains non-retrievable actions.
        """
        imports: dict[str, set[str]] = {}
        as_imports: list[tuple[str, str, str]] = []

        if not skip_action_imports:
            for action in self.actions:
                info = action.retrievability_info
                if not info.recipe_retrievable:
                    return None
                # statement like "from xxx import yyy as zzz"
                if info.origin_qualname != action.name:
                    as_imports.append(
                        (info.origin_module, info.origin_qualname, action.name)
                    )
                elif info.origin_module not in imports:
                    imports[info.origin_module] = {info.origin_qualname}
                else:
                    imports[info.origin_module].add(info.origin_qualname)

        for step in self.steps:
            for module, qualname in step.import_statements():
                if module not in imports:
                    imports[module] = {qualname}
                else:
                    imports[module].add(qualname)

        code = ""
        for module in sorted(imports.keys()):
            if module in imports:
                code += f"from {module} import {', '.join(imports[module])}\n"
        for module, qualname, name in as_imports:
            code += f"from {module} import {qualname} as {name}\n"
        return code

    @staticmethod
    def replace_terminate(line: str, task_definition: TaskDefinition) -> str:
        """Replace 'terminate(...)' statements with 'return ...' ones.

        Args:
            line: The Python statement to modify.
            task_definition: The definition of the task.

        Returns:
            The new statement, potentially modified to a return
                statement.

        Raises:
            ValueError: If the assignment in the terminate statement is
                manifestly incorrect.
        """
        outputs_form = task_definition.outputs_form
        inner: str = line[len("terminate(") : -1].strip()
        keys: list[str] = []
        values: list[str] = []
        for part in inner.split(",") if inner else []:
            part_stripped = part.strip()
            if "=" not in part_stripped:
                msg = f"Invalid argument assignment: {part_stripped}"
                raise ValueError(msg)
            key, value = part_stripped.split("=", 1)
            key_stripped = key.strip()
            # The `success` argument is a control flag for the `terminate`
            # action, not an output value. It must never leak into the
            # generated `return` statement (e.g. `return result, True`).
            if key_stripped == "success":
                continue
            keys.append(key_stripped)
            values.append(value.strip())

        if not values:
            if outputs_form == "dict":
                return "return {}"
            if outputs_form in {"none", None}:
                return "return None"
            return "return "

        if outputs_form == "dict":
            items = [f'"{k}": {v}' for k, v in zip(keys, values, strict=True)]
            return "return {" + ", ".join(items) + "}"
        return "return " + ", ".join(values)

    @overload
    def to_code(
        self,
        task_definition: TaskDefinition,
        *,
        skip_action_imports: Literal[True],
    ) -> str: ...

    @overload
    def to_code(
        self,
        task_definition: TaskDefinition,
        *,
        skip_action_imports: bool = False,
    ) -> str | None: ...

    def to_code(
        self,
        task_definition: TaskDefinition,
        *,
        skip_action_imports: bool = False,
    ) -> str | None:
        """Convert the recipe to code.

        Steps coming from passive actions (see [`Action.passive`
        ][toolslurp.action.Action.passive]) are omitted: they exist to inform
        the model mid-run and have no place in a deterministic replay script.
        A passive step is still emitted if one of its return variables is
        referenced by another recorded step, since dropping it would break
        the generated code.

        Args:
            task_definition: The definition of the task.
            skip_action_imports: Whether to skip the imports of the actions.

        Returns:
            The code of the recipe.
        """
        code = ""
        imports = self.get_all_imports(skip_action_imports=skip_action_imports)
        if imports is None:
            return None
        code += imports

        code += "\n"

        code += f"def {task_definition.name}("
        arguments: list[str] = []
        for input_name, input_type in task_definition.inputs.items():
            type_hint_str = process_typehint(
                type_hint=input_type,
                return_type="str",
                allow_qualified_names=False,
            )
            arguments.append(f"{input_name}: {type_hint_str}")
        code += ", ".join(arguments) + "):\n"
        # TODO(lemeb): Add outputs type hints to the recipe
        # CTUS-70
        code += (
            '    """\n'
            + "\n".join(
                [
                    f"    {line}"
                    for line in task_definition.user_prompt.split("\n")
                ]
            )
            + '\n    """\n'
        )

        referenced_variables = RuntimeStateStep.referenced_variable_names(
            self.steps
        )
        for step in self.steps:
            if step.step_number == 0:
                continue
            step_code = step.code(referenced_variables=referenced_variables)
            if not step_code:
                continue
            terminated = False
            for line in step_code.split("\n"):
                if line.startswith("terminate("):
                    return_line = self.replace_terminate(line, task_definition)
                    code += f"    {return_line}\n"
                    # The recipe terminates here. Anything that follows the
                    # `terminate(...)` call -- leftover lines from the same
                    # instruction snippet or any subsequent step -- is dead
                    # code, so we stop emitting entirely.
                    terminated = True
                    break
                code += f"    {line}\n"
            if terminated:
                break
        return code
