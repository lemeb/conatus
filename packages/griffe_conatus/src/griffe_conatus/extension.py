"""Conatus extension for MkDocs."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from griffe import (
    Class,
    Extension,
    Function,
    GriffeLoader,
    Inspector,
    Module,
    Object,
    Visitor,
)

if TYPE_CHECKING:
    import ast
    from collections.abc import Sequence

    from griffe import Class, Decorator, Function, ObjectNode

self_namespace = "conatus_pydantic"


def admonition(name: str) -> str:
    """Generate a Markdown admonition for a Conatus action.

    Args:
        name: The name of the action.

    Returns:
        A Markdown admonition.
    """
    return f"""
??? tip "This function is an [`Action`][conatus.actions.action.Action]"
    You can call `{name}` just like a regular function, but note that it is
    actually a [`Action`][conatus.actions.action.Action] object.

    This means that:

    - `{name}` has additional properties and methods that you can use (see
        the [`Action`][conatus.actions.action.Action] documentation for more
        information);
    - *but* it also means that operations like [`issubclass`][issubclass] and
      [`isinstance`][isinstance] will not work as expected.
"""


def common_process_function(
    func: Function, cls: Class, fields: Sequence[str]
) -> None:
    """Set metadata on a Pydantic validator.

    Parameters:
        cls: A Griffe function representing the Pydantic validator.
    """
    func.labels = {"pydantic-validator"}
    targets = [cls.members[field] for field in fields]

    func.extra[self_namespace].setdefault("targets", [])
    func.extra[self_namespace]["targets"].extend(targets)
    for target in targets:
        target.extra[self_namespace].setdefault("validators", [])
        target.extra[self_namespace]["validators"].append(func)


def dynamic_process_function(
    node: ObjectNode, func: Function, cls: Class
) -> None:
    """Handle Pydantic field validators."""
    if dec_info := getattr(node.obj, "decorator_info", None):
        common_process_function(func, cls, dec_info.fields)


class ConatusExtension(Extension):
    """Conatus extension for MkDocs."""

    def __init__(self, *, schema: bool = False) -> None:
        """Initialize the extension.

        Parameters:
            schema: Whether to compute and store the JSON schema of models.
        """
        super().__init__()
        self.schema = schema
        self.in_model: list[Class] = []
        self.processed: set[str] = set()

    @staticmethod
    def is_action(dec: Decorator) -> bool:
        """Check if a decorator makes the underlying function an Action.

        Args:
            dec: The decorator to check.

        Returns:
            True if the decorator makes the underlying function an Action.
        """
        return (
            # @action
            # def ...
            getattr(dec.value, "name", None)
            in [
                "action",
                "_privileged_action",
            ]
            # @action(...)
            # def ...
            or (
                getattr(getattr(dec.value, "function", None), "name", None)
                in ["action", "_privileged_action"]
            )
            # @Action.function
            # def ...
            or (
                any(
                    val.name in ["Action", "TypedAction"]
                    for val in getattr(dec.value, "values", [])
                )
            )
            or (
                any(
                    val.name in ["Action", "TypedAction"]
                    for val in getattr(
                        getattr(dec.value, "function", None), "values", []
                    )
                )
            )
        )

    def on_function_instance(
        self,
        *,
        node: ast.AST | ObjectNode,
        func: Function,
        **kwargs: Any,  # noqa: ANN401
    ) -> None:
        """Handle functions during Griffe processing."""
        _ = kwargs, node
        decorators = func.decorators
        is_action = False
        if len(decorators) > 0:
            for dec in decorators:
                is_action = self.is_action(dec)
                if is_action:
                    break
        if is_action:
            func.labels.add("conatus-action")
            # print(func.__dict__) can be used to debug the function
            if (docstring := getattr(func, "docstring", None)) is not None:
                docstring.value = (
                    f"{admonition(func.name)}\n\n{docstring.value}"
                )

    def on_class_instance(
        self,
        *,
        node: ast.AST | ObjectNode,
        cls: Class,
        agent: Visitor | Inspector,
        **kwargs: Any,  # noqa: ANN401
    ) -> None:
        """Run when a Class has been created.

        Parameters:
            node: The currently visited node.
            cls: The class instance.
            agent: The analysis agent currently running.
            **kwargs: For forward-compatibility.
        """
        """Handle classes during Griffe processing."""

    def on_package_loaded(
        self,
        *,
        pkg: Module,
        loader: GriffeLoader,
        **kwargs: Any,  # noqa: ANN401
    ) -> None:
        """Handle package loading."""
        # print(pkg.name) can be used to debug the package

    def on_instance(
        self,
        *,
        node: ast.AST | ObjectNode,
        obj: Object,
        agent: Visitor | Inspector,
        **kwargs: Any,  # noqa: ANN401
    ) -> None:
        """Run when an Object has been created.

        Parameters:
            node: The currently visited node.
            obj: The object instance.
            agent: The analysis agent currently running.
            **kwargs: For forward-compatibility.
        """
