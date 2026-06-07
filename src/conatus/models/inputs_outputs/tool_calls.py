"""Data classes for tool calls."""
# Fine to override __add__ with the subtype
# pyright: reportIncompatibleMethodOverride=false

from __future__ import annotations

import ast
import json
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, cast

from conatus.models.inputs_outputs.common import Incomplete, merge_str_none_args
from conatus_common.logger import logger

if sys.version_info >= (3, 12):
    from typing import TypedDict, override
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
        override,
    )

if sys.version_info >= (3, 11):
    from typing import NotRequired, Self
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        NotRequired,
        Self,
    )

if TYPE_CHECKING:
    from collections.abc import Sequence

    from conatus_common.common_types import JSONType
    from conatus_common.runtime_protocols import RuntimeVariable

ComputerUseEnvironment = Literal["browser"]
"""Possible environments for the computer use mode.

For now, we only support the browser environment."""

DEFAULT_COMPUTER_USE_ENVIRONMENT: ComputerUseEnvironment = "browser"
"""The default environment for the computer use mode."""


class ComputerUseConfig(TypedDict):
    """The configuration for the computer use mode."""

    display_width: int
    """The width of the display in pixels."""

    display_height: int
    """The height of the display in pixels."""

    environment: ComputerUseEnvironment
    """The environment to be used for the computer use mode."""

    display_number: NotRequired[int]
    """The number of the display to use. Only used by Anthropic on X11."""

    environment_variable: RuntimeVariable
    """The name of the variable to execute the action on."""

    # NOTE: `Sequence`, not `list`, is load-bearing. `RuntimeVariable` here is
    # the structural Protocol, and `list` is invariant, so a `list[<concrete
    # RuntimeVariable>]` (what `runtime` actually builds) would NOT satisfy
    # `list[<Protocol>]`. Covariant `Sequence` accepts it. The value is
    # materialized back to a concrete `list` at the `agents` boundary (see
    # `ComputerUseAIInterface.make_first_prompt`). Do not "simplify" this to
    # `list` — it will break basedpyright.
    variables_to_hide: Sequence[RuntimeVariable]
    """The variables to hide from the AI, in case we want to expose only one
    computer use environment at a time."""


def try_parse_json_arguments(
    returned_arguments: str,
    *,
    suppress_warnings: bool = False,
    suppress_errors: bool = False,
) -> dict[str, JSONType]:
    """Try to parse the arguments as JSON.

    We try three different methods:

    * JSON parsing
    * Python dictionary parsing
    * String conversion (happens sometimes with Anthropic)

    Args:
        returned_arguments: The arguments to parse.
        suppress_warnings: Whether to suppress warnings.
        suppress_errors: Whether to suppress errors. If [`True`][True], we
            will also set `suppress_warnings` to [`True`][True]. This is only
            about the error messages, we still raise the errors if [`True`
            ][True].

    Returns:
        The arguments as a dictionary or a string.

    Raises:
        json.JSONDecodeError: If the arguments are not a valid JSON, either
            before or after we convert single quotes to double quotes.
    """
    if suppress_errors:
        suppress_warnings = True
    try:
        return cast("dict[str, JSONType]", json.loads(returned_arguments))
    except json.JSONDecodeError:
        if not suppress_warnings:
            logger.warning(
                "Could not parse arguments %s as JSON, trying as Python dict.",
                returned_arguments,
            )
        try:
            return cast(
                "dict[str, JSONType]", ast.literal_eval(returned_arguments)
            )
        except SyntaxError:
            if not suppress_warnings:  # pragma: no cover
                logger.warning(
                    "Could not parse arguments %s as Python dict."
                    "Trying by converting single to double quotes.",
                    returned_arguments,
                )
            try:
                return cast(
                    "dict[str, JSONType]",
                    json.loads(s=returned_arguments.replace(r"'", '"')),
                )
            except json.JSONDecodeError:
                if not suppress_errors:
                    logger.error(
                        "Could not parse arguments %s as JSON.",
                        returned_arguments,
                    )
                raise


@dataclass
class AIToolCall:
    """Tool call by the AI.

    This is contained in the [`AssistantAIMessage`
    ][conatus.models.inputs_outputs.messages.AssistantAIMessage].

    This is the tool call data returned by the AI provider. What's raw about it
    is the `arguments` field, which is a stringified JSON.

    We also provide properties to convert the `returned_arguments` field to a
    dictionary or a stringified JSON.

    For more information on its incomplete counterpart, see
    [`IncompleteAIToolCall`
    ][conatus.models.inputs_outputs.tool_calls.IncompleteAIToolCall].
    """

    name: str
    """The name of the tool called."""

    returned_arguments: dict[str, JSONType] | str
    """The arguments of the tool call, as returned by the AI.

    We do not apply any pre-processing to the arguments, so they can be either
    a dictionary or a stringified JSON.

    The [`arguments_as_dict`
    ][conatus.models.inputs_outputs.tool_calls.AIToolCall.arguments_as_dict]
    property converts the stringified JSON to a dictionary if necessary.

    The [`arguments_as_str`
    ][conatus.models.inputs_outputs.tool_calls.AIToolCall.arguments_as_str]
    property returns the stringified JSON.
    """

    call_id: str | None = None
    """The ID of the tool call, as given by the AI provider.

    This is the ID of the tool call as given by the AI provider. Some providers
    require that tool responses reference the ID of the tool call.
    """

    type: Literal["function"] = "function"
    """The type of the tool call. Always `"function"`."""

    requires_local_execution: bool = True
    """Whether the tool call requires local execution.

    If `False`, the tool calls is meant to be executed on the server side.
    """

    could_be_structured_output: bool = False
    """Whether the tool could be a structured output in disguise.

    Some AI providers (e.g. Anthropic) will return a structured output in
    the form of a tool call."""

    @property
    def arguments_as_dict(
        self,
    ) -> dict[str, JSONType]:
        """The arguments of the tool call as a dictionary.

        Returns:
            The arguments of the tool call as a dictionary.

        Raises:
            TypeError: If the returned arguments are not a dictionary.
        """
        if isinstance(self.returned_arguments, str):
            processed = try_parse_json_arguments(self.returned_arguments)
            if not isinstance(processed, dict):  # pyright: ignore[reportUnnecessaryIsInstance]
                msg = (
                    "The returned arguments are not a dictionary. "
                    "This is likely a bug in the AI provider."
                    "Arguments passed were: %s"
                    "The processed arguments are: %s",
                    self.returned_arguments,
                    processed,
                )
                raise TypeError(msg)
            return processed
        return self.returned_arguments

    @property
    def arguments_as_str(self) -> str:
        """The arguments of the tool call as a string.

        Converts the dictionary to a stringified JSON if necessary.

        Returns:
            The arguments of the tool call as a string.
        """
        if isinstance(self.returned_arguments, dict):
            return json.dumps(self.returned_arguments)
        return self.returned_arguments

    @override
    def __hash__(self) -> int:
        """Hash the tool call.

        Here, we use the arguments as a string.

        Returns:
            The hash of the tool call.
        """
        return hash((self.call_id, self.name, self.arguments_as_str))


@dataclass
class IncompleteAIToolCall(Incomplete[AIToolCall]):
    """Incomplete tool call.

    For more information on its complete counterpart, see
    [`AIToolCall`][conatus.models.inputs_outputs.tool_calls.AIToolCall].
    """

    call_id: str | None = None
    """The ID of the tool call.

    This is the ID of the tool call as given by the AI provider. Some providers
    require that tool responses reference the ID of the tool call.
    """

    name: str | None = None
    """The name of the tool call."""

    returned_arguments: str | None = None
    """The arguments of the tool call, as returned by the AI."""

    type: Literal["function"] = "function"
    """The type of the tool call. Always `"function"`."""

    index: int | str | None = None
    """The index of the tool call.

    We assume that in the case of additions, the index is the same between
    `self` and `other`. It's the responsibility of the caller to ensure that
    this is the case.
    """

    requires_local_execution: bool = True
    """Whether the tool call requires local execution.

    If `False`, the tool calls is meant to be executed on the server side.
    """

    could_be_structured_output: bool = False
    """Whether the tool could be a structured output in disguise.

    Some AI providers (e.g. Anthropic) will return a structured output in
    the form of a tool call."""

    @override
    def __add__(self, other: Self | None) -> Self:
        if other is None:
            return self
        return type(self)(
            index=self.index,
            call_id=merge_str_none_args(
                left=self.call_id,
                right=other.call_id,
                concatenate_if_equal=False,
            ),
            name=merge_str_none_args(
                left=self.name,
                right=other.name,
                concatenate_if_equal=True,
            ),
            returned_arguments=merge_str_none_args(
                left=self.returned_arguments,
                right=other.returned_arguments,
                concatenate_if_equal=True,
            ),
            could_be_structured_output=self.could_be_structured_output,
        )

    @override
    def complete(self) -> AIToolCall:
        """Create an AIToolCall from an incomplete tool call.

        Returns:
            The complete tool call.
        """
        return AIToolCall(
            call_id=self.call_id,
            name=self.name or "",
            returned_arguments=self.returned_arguments or "",
            type=self.type,
            requires_local_execution=self.requires_local_execution,
            could_be_structured_output=self.could_be_structured_output,
        )


@dataclass
class CUAction(ABC):
    """A computer use action.

    This common class defines a few properties that are common to all the
    computer use actions:

    * [`arguments_as_str`
      ][conatus.models.inputs_outputs.tool_calls.CUAction.arguments_as_str]
      and [`arguments_as_dict`
      ][conatus.models.inputs_outputs.tool_calls.CUAction.arguments_as_dict]
      ensure that the classes will be treated by other classes as if they
      were [`AIToolCall`][conatus.models.inputs_outputs.tool_calls.AIToolCall]
      instances.
    * Some attributes that are good for processing by the runtime:
       * [`name`
         ][conatus.models.inputs_outputs.tool_calls.CUAction.name],
       * [`requires_local_execution`
         ][conatus.models.inputs_outputs.tool_calls.CUAction.requires_local_execution],
       * [`call_id`
         ][conatus.models.inputs_outputs.tool_calls.CUAction.call_id],
       * [`returned_arguments`
         ][conatus.models.inputs_outputs.tool_calls.CUAction.returned_arguments],
    """

    environment: ComputerUseEnvironment
    """The environment in which the action is executed."""

    environment_variable: RuntimeVariable
    """The variable to execute the action on."""

    call_id: str | None
    """The ID of the tool call."""

    @abstractmethod
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        We do this in order not to use [`asdict`][dataclasses.asdict] on the
        action, which might fail if the action contains a field that is not
        JSON serializable (in our case, the [`environment_variable`
        ][conatus.models.inputs_outputs.tool_calls.CUAction.environment_variable]
        field).

        Returns:
            The arguments of the action as a dictionary.
        """

    @property
    def arguments_as_str(self) -> str:
        """The arguments of the action as a string."""
        return str(self.safe_asdict())

    @property
    def arguments_as_dict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary."""
        return self.safe_asdict() | {
            "environment": self.environment,
            "return": self.environment_variable.name,
        }

    @property
    def name(self) -> str:
        """The name of the action."""
        return "computer_use"

    @property
    def requires_local_execution(self) -> bool:
        """Whether the action requires local execution."""
        requires_local_execution = getattr(
            self, "_requires_local_execution", None
        )
        if requires_local_execution is None:
            self.requires_local_execution = True
        return self._requires_local_execution

    @requires_local_execution.setter
    def requires_local_execution(self, value: bool) -> None:
        """Set whether the action requires local execution."""
        self._requires_local_execution: bool = value

    @property
    def returned_arguments(self) -> str | None:
        """The returned arguments of the action."""
        return self.arguments_as_str


@dataclass
class CULeftMouseDown(CUAction):
    """A left mouse down action.

    Attributes:
        xy: The coordinates of the mouse down. <br/>
            If `None`, the mouse down is at the current mouse position.
        type: The type of the action. Always `"left_mouse_down"`.
    """

    xy: tuple[int, int] | None = None
    type: Literal["left_mouse_down"] = "left_mouse_down"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"xy": self.xy, "type": self.type}


@dataclass
class CULeftMouseUp(CUAction):
    """A left mouse up action.

    Attributes:
        xy: The coordinates of the mouse up. <br/>
            If `None`, the mouse up is at the current mouse position.
        type: The type of the action. Always `"left_mouse_up"`.
    """

    xy: tuple[int, int] | None = None
    type: Literal["left_mouse_up"] = "left_mouse_up"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"xy": self.xy, "type": self.type}


@dataclass
class CULeftMouseClick(CUAction):
    """A left mouse click action.

    Attributes:
        xy: The coordinates of the mouse click. <br/>
            If `None`, the mouse click is at the current mouse position.
        type: The type of the action. Always `"left_mouse_click"`.
    """

    xy: tuple[int, int] | None = None
    type: Literal["left_mouse_click"] = "left_mouse_click"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"xy": self.xy, "type": self.type}


@dataclass
class CULeftMouseDoubleClick(CUAction):
    """A left mouse double click action.

    Attributes:
        xy: The coordinates of the mouse double click. <br/>
            If `None`, the mouse double click is at the current mouse position.
        type: The type of the action. Always `"left_mouse_double_click"`.
    """

    xy: tuple[int, int] | None = None
    type: Literal["left_mouse_double_click"] = "left_mouse_double_click"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"xy": self.xy, "type": self.type}


@dataclass
class CULeftMouseTripleClick(CUAction):
    """A left mouse triple click action.

    Attributes:
        xy: The coordinates of the mouse triple click. <br/>
            If `None`, the mouse triple click is at the current mouse position.
        type: The type of the action. Always `"left_mouse_triple_click"`.
    """

    xy: tuple[int, int] | None = None
    type: Literal["left_mouse_triple_click"] = "left_mouse_triple_click"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"xy": self.xy, "type": self.type}


@dataclass
class CUMiddleClick(CUAction):
    """A middle click action.

    Attributes:
        xy: The coordinates of the middle click. <br/>
            If `None`, the middle click is at the current mouse position.
        type: The type of the action. Always `"middle_click"`.
    """

    xy: tuple[int, int] | None = None
    type: Literal["middle_click"] = "middle_click"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"xy": self.xy, "type": self.type}


@dataclass
class CURightClick(CUAction):
    """A right click action.

    Attributes:
        xy: The coordinates of the right click. <br/>
            If `None`, the right click is at the current mouse position.
        type: The type of the action. Always `"right_click"`.
    """

    xy: tuple[int, int] | None = None
    type: Literal["right_click"] = "right_click"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"xy": self.xy, "type": self.type}


@dataclass
class CUBackClick(CUAction):
    """A back click action.

    Attributes:
        xy: The coordinates of the back click. <br/>
            If `None`, the back click is at the current mouse position.
        type: The type of the action. Always `"back_click"`.
    """

    xy: tuple[int, int] | None = None
    type: Literal["back_click"] = "back_click"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"xy": self.xy, "type": self.type}


@dataclass
class CUForwardClick(CUAction):
    """A forward click action.

    Attributes:
        xy: The coordinates of the forward click. <br/>
            If `None`, the forward click is at the current mouse position.
        type: The type of the action. Always `"forward_click"`.
    """

    xy: tuple[int, int] | None = None
    type: Literal["forward_click"] = "forward_click"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"xy": self.xy, "type": self.type}


@dataclass
class CUDrag(CUAction):
    """A drag action.

    Attributes:
        xy: The coordinates of the drag. Some providers will provide only the
            coordinates of the drag end, and not the drag start. Sometimes they
            provide a full path of the drag, in which case the list might have
            more than two elements.
        type: The type of the action. Always `"drag"`.
    """

    xy: list[tuple[int, int]]
    type: Literal["drag"] = "drag"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"xy": self.xy, "type": self.type}  # type: ignore[dict-item] # pyright: ignore[reportReturnType]

    @override
    def __hash__(self) -> int:
        """Hash the drag action.

        Returns:
            The hash of the drag action.
        """
        return hash(tuple(self.xy))


@dataclass
class CUKeypress(CUAction):
    """A keypress action.

    Attributes:
        keys: The keys to press.
        type: The type of the action. Always `"keypress"`.
    """

    keys: list[str]
    type: Literal["keypress"] = "keypress"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"keys": self.keys, "type": self.type}  # type: ignore[dict-item] # pyright: ignore[reportReturnType]

    @override
    def __hash__(self) -> int:
        """Hash the keypress action.

        Returns:
            The hash of the keypress action.
        """
        return hash(tuple(self.keys))


@dataclass
class CUKeypressHold(CUAction):
    """A keypress hold action.

    Attributes:
        keys: The keys to press.
        duration: The duration of the keypress hold.
        type: The type of the action. Always `"keypress_hold"`.
    """

    keys: list[str]
    duration: float
    type: Literal["keypress_hold"] = "keypress_hold"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {
            "keys": self.keys,  # type: ignore[dict-item] # pyright: ignore[reportReturnType]
            "duration": self.duration,
            "type": self.type,
        }

    @override
    def __hash__(self) -> int:
        """Hash the keypress hold action.

        Returns:
            The hash of the keypress hold action.
        """
        return hash((tuple(self.keys), self.duration))


@dataclass
class CUMove(CUAction):
    """A mouse move action.

    Attributes:
        xy: The coordinates of the mouse move target.
        type: The type of the action. Always `"move"`.
    """

    xy: tuple[int, int]
    type: Literal["move"] = "move"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"xy": self.xy, "type": self.type}


@dataclass
class CUScreenshot(CUAction):
    """A screenshot action.

    Attributes:
        type: The type of the action. Always `"screenshot"`.
    """

    type: Literal["screenshot"] = "screenshot"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"type": self.type}


@dataclass
class CUScroll(CUAction):
    """A scroll action.

    Attributes:
        start_xy: The coordinates of the scroll start. <br/>
            If `None`, the scroll start is at the current mouse position.
        distance_xy: The distance to scroll. <br/>
            If `None`, you should rely on the magnitude.
        magnitude: The **relative** magnitude of the scroll. <br/>
            If `None`, you should rely on the distance.
        direction: The direction of the scroll. <br/>
            If `None`, you should rely on the distance or magnitude.
    """

    start_xy: tuple[int, int] | None = None
    distance_xy: tuple[int, int] | None = None
    magnitude: float | None = None
    direction: Literal["up", "down", "left", "right"] | None = None
    type: Literal["scroll"] = "scroll"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {
            "start_xy": self.start_xy,
            "distance_xy": self.distance_xy,
            "magnitude": self.magnitude,
            "direction": self.direction,
            "type": self.type,
        }


@dataclass
class CUType(CUAction):
    """A type action.

    Attributes:
        text: The text to type.
        type: The type of the action. Always `"type"`.
    """

    text: str
    type: Literal["type"] = "type"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"text": self.text, "type": self.type}


@dataclass
class CUWait(CUAction):
    """A wait action.

    Attributes:
        duration: The duration of the wait. <br/>
            Not always provided by the AI provider.
        type: The type of the action. Always `"wait"`.
    """

    duration: float | None = None
    type: Literal["wait"] = "wait"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"duration": self.duration, "type": self.type}


@dataclass
class CUCursorPosition(CUAction):
    """A cursor position action.

    Attributes:
        type: The type of the action. Always `"cursor_position"`.
    """

    type: Literal["cursor_position"] = "cursor_position"

    @override
    def safe_asdict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary.

        They can later be added to other; we're just making sure that the
        arguments that are passed here don't include ones that have issue
        with [`deepcopy`][copy.deepcopy].

        Returns:
            A dictionary of the arguments of the action.
        """
        return {"type": self.type}


ComputerUseAction = (
    CULeftMouseDown
    | CULeftMouseUp
    | CULeftMouseClick
    | CULeftMouseDoubleClick
    | CULeftMouseTripleClick
    | CUMiddleClick
    | CURightClick
    | CUBackClick
    | CUForwardClick
    | CUDrag
    | CUKeypress
    | CUKeypressHold
    | CUMove
    | CUScreenshot
    | CUScroll
    | CUType
    | CUWait
    | CUCursorPosition
)
"""Union type for all the computer use actions."""
