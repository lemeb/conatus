"""Common interface for AI prompts."""
# OK to import `convert_to_actions` late to avoid import cycles
# ruff: noqa: PLC0415

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import (
    TYPE_CHECKING,
    Generic,
    overload,
)

from pydantic import TypeAdapter

from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from conatus.models.inputs_outputs.content_parts import (
    UserAIMessageContentImagePart,
    UserAIMessageContentPart,
)
from conatus.models.inputs_outputs.messages import (
    ConversationAIMessage,
    SystemAIMessage,
    UserAIMessage,
)

# TypeVar(..., default=...) is only available in Python 3.13 and later.
if sys.version_info >= (3, 13):  # pragma: no cover
    from typing import TypeVar  # pyright: ignore[reportUnreachable]
else:  # pragma: no cover
    from typing_extensions import TypeVar

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections.abc import Iterable

    from pydantic import BaseModel

    from conatus.actions.action import Action
    from conatus.actions.raw_action import RawAction
    from conatus.models.inputs_outputs.tool_calls import ComputerUseConfig
    from conatus_common._types import ParamType


@dataclass(frozen=True)
class AIToolSpecification:
    """Tool specification to be passed to the AI."""

    name: str
    """The name of the tool."""

    strict_mode: bool
    """Whether the tool can be represented through a strict JSON schema mode."""

    json_schema_pydantic_model: type[BaseModel]
    """The JSON schema of the tool, which is a Pydantic model."""

    @override
    def __eq__(self, other: object) -> bool:
        """Check if the tool specification is equal to another object.

        Returns:
            Whether the tool specification is equal to the other object.
        """
        if not isinstance(other, AIToolSpecification):
            return False
        return (
            self.name == other.name
            and self.strict_mode == other.strict_mode
            and self.json_schema_pydantic_model.model_json_schema()
            == other.json_schema_pydantic_model.model_json_schema()
        )

    @override
    def __hash__(self) -> int:
        """Hash the tool specification.

        Returns:
            The hash of the tool specification.
        """
        return (
            hash(self.name)
            ^ hash(str(self.json_schema_pydantic_model.model_json_schema()))
            ^ (1 if self.strict_mode else 0)
        )

    @property
    def json_schema(self) -> type[BaseModel]:
        """The JSON schema of the tool.

        Alias to the [`json_schema_pydantic_model`
        ][conatus.models.inputs_outputs.prompt.AIToolSpecification.json_schema_pydantic_model]
        property.

        Returns:
            The JSON schema of the tool.
        """
        return self.json_schema_pydantic_model


OutputSchemaType = TypeVar("OutputSchemaType", default=str)
"""The type of the payload of the AI prompt. Used for structured outputs.

Default to [`str`][str] because we can always extract the text from the
response.
"""


class AIPrompt(Generic[OutputSchemaType]):
    """Standardized structure for the AI prompt.

    Look at the documentation below for more information.

    Attributes:
        system_message: The system message for the AI prompt.
        previous_messages: The previous messages for the AI prompt. This is
            optional, and if not provided, the AI prompt will be considered
            to be in the initial state. Note that it does not include the
            system message.
        previous_messages_id: The ID of the last messages. Some AI providers
            like to have this ID in order to link to previous responses. If that
            is provided, [`BaseAIModel`][conatus.models.base.BaseAIModel]
            will generally ignore the `previous_messages` attribute.
        new_messages: The new messages for the AI prompt. If `previous_messages`
            is None, this is equivalent to the list of messages. Note that it
            does not include the system message.
        tools: The tools specifications to pass to the AI.
        computer_use_config: The configuration for the computer use mode. <br/>
            If this attribute is None, [`BaseAIModel`
            ][conatus.models.base.BaseAIModel] should avoid invoking computer
            tools, even if they are available. If the attribute is not None,
            the AI model will generally invoke the computer tools.
        output_schema: The (optional) schema of the payload of the AI prompt.
            If provided, the AI model will be encouraged to return a payload
            that matches the schema.
    """

    system_message: SystemAIMessage | None
    previous_messages: Iterable[ConversationAIMessage] | None
    previous_messages_id: str | None
    new_messages: Iterable[ConversationAIMessage]
    tools: Iterable[AIToolSpecification] | None
    computer_use_config: ComputerUseConfig | None
    output_schema: type[OutputSchemaType] | None
    output_schema_type_adapter: TypeAdapter[OutputSchemaType] | None

    ############################################################################
    # INITIALIZATION
    ############################################################################

    # Case 1: "Easy init", where the user can pass just a user prompt, and
    # optionally a system/developer message. In this case, the user does not
    # need to pass a list of messages (because we will just create one message),
    # and it cannot pass a previous response ID (because there is no history).

    @overload
    def __init__(
        self,
        user: str,
        *,
        system: str | SystemAIMessage | None = None,
        messages: None = None,
        previous_messages: None = None,
        new_messages: None = None,
        tools: Iterable[AIToolSpecification] | None = None,
        actions: Iterable[RawAction] | None = None,
        computer_use_config: ComputerUseConfig | None = None,
        previous_messages_id: None = None,
        output_schema: type[OutputSchemaType] | None = None,
    ) -> None: ...

    # Case 2: The user handles the previous messages themselves, and passes a
    # list of messages, and optionally a system/developer message.

    @overload
    def __init__(
        self,
        user: None = None,
        *,
        system: str | SystemAIMessage | None = None,
        messages: Iterable[ConversationAIMessage],
        previous_messages: None = None,
        new_messages: None = None,
        tools: Iterable[AIToolSpecification] | None = None,
        actions: Iterable[RawAction] | None = None,
        computer_use_config: ComputerUseConfig | None = None,
        previous_messages_id: None = None,
        output_schema: type[OutputSchemaType] | None = None,
    ) -> None: ...

    # Case 3: The user makes a distinction between history (previous messages)
    # and new messages.

    # Case 3a: The user passes a previous messages and new messages.

    @overload
    def __init__(
        self,
        user: None = None,
        *,
        system: str | SystemAIMessage | None = None,
        messages: None = None,
        previous_messages: Iterable[ConversationAIMessage],
        new_messages: Iterable[ConversationAIMessage],
        tools: Iterable[AIToolSpecification] | None = None,
        actions: Iterable[RawAction] | None = None,
        computer_use_config: ComputerUseConfig | None = None,
        previous_messages_id: str | None = None,
        output_schema: type[OutputSchemaType] | None = None,
    ) -> None: ...

    # Case 3b: The user does not pass a history, but mentions a previous
    # response ID.

    @overload
    def __init__(
        self,
        user: None = None,
        *,
        system: str | SystemAIMessage | None = None,
        messages: None = None,
        previous_messages: None = None,
        new_messages: Iterable[ConversationAIMessage],
        tools: Iterable[AIToolSpecification] | None = None,
        actions: Iterable[RawAction] | None = None,
        computer_use_config: ComputerUseConfig | None = None,
        previous_messages_id: str,
        output_schema: type[OutputSchemaType] | None = None,
    ) -> None: ...

    # Case 4: The user does not pass anything.
    @overload
    def __init__(self) -> None: ...

    def __init__(
        self,
        user: str | None = None,
        *,
        system: str | SystemAIMessage | None = None,
        messages: Iterable[ConversationAIMessage] | None = None,
        previous_messages: Iterable[ConversationAIMessage] | None = None,
        new_messages: Iterable[ConversationAIMessage] | None = None,
        tools: Iterable[AIToolSpecification] | None = None,
        actions: Iterable[RawAction] | None = None,
        computer_use_config: ComputerUseConfig | None = None,
        previous_messages_id: str | None = None,
        output_schema: type[OutputSchemaType] | None = None,
    ) -> None:
        """Initialize the AI prompt.

        There are three ways to initialize the AI prompt:

        1. **Simple, new conversation**: Pass a string to `user`. This will
           create a new conversation with a single message.
        2. **Conversation with multiple messages**: Pass a list of messages to
           `messages`. This will create a new conversation with the given
           messages.
        3. **Conversation with history**: You can make a distinction between
           previous and new messages. This is helpful because some AI providers
           (like OpenAI's Response API) allow to send only new messages, as
           long as you provide a previous messages ID. In this case, you need
           to pass(1) a list of `new_messages` as well as (2) a list of
           `previous_messages`, `previous_messages_id`, or both.

        In each case, you can optionally pass a system message with `system`,
        a list of tool specifications with `tools`, a list of actions with
        `actions`, and an output schema with `output_schema`.

        ## Using tools and actions

        There are two arguments here:

        * `tools`: This is a list of tool specifications, which is a data
           structure containing the name of the tool and the JSON schema of its
           specification.
        * `actions`: This is a list of actions (but it can be anything from an
           [`ActionStarterPack`][conatus.actions.starter_packs.ActionStarterPack]
           to normal functions). We handle the processing of converting these
           actions for you.

        The two arguments are not mutually exclusive. If you pass both, the
        actions will be converted to tools, and added to the list.

        ??? warning "`actions`, unlike `tools`, need to be JSON serializable"
            We assume that users that pass actions to [`AIPrompt`
            ][conatus.models.inputs_outputs.prompt.AIPrompt] are only passing
            actions that are JSON serializable. If you want to pass actions with
            variables to references, you need to manually create the
            [`AIToolSpecification`][conatus.models.inputs_outputs.prompt.AIToolSpecification]
            objects and pass them to the `tools` argument.

        ## Giving an output schema

        You can also pass an output schema with `output_schema`.
        This communicates to the AI provider that we want the response to follow
        that format.

        If such an output schema is provided, the [`BaseAIModel`
        ][conatus.models.base.BaseAIModel] will create an [`AIResponse`
        ][conatus.models.inputs_outputs.response.AIResponse] object with the
        output schema type as a generic.

        Under the hood, we use a [`TypeAdapter`][pydantic.TypeAdapter] to
        convert the output schema to a Pydantic model. Most JSON-serializable
        types (including [`TypedDict`][typing.TypedDict]s, [`BaseModel`
        ][pydantic.BaseModel]s, [`dataclass`][dataclasses.dataclass], etc.)
        should work flawlessly.

        There are limitations to what [`BaseAIModel`
        ][conatus.models.base.BaseAIModel] classes and [`AIResponse`
        ][conatus.models.inputs_outputs.response.AIResponse] deal with output
        schemas.

        # Examples

        ## Initialize from a simple string

        ```python
        from conatus import AIPrompt
        from conatus.models import OpenAIModel

        prompt = AIPrompt(
            "What did Kurt Gödel say about the US Constitution?"
        )
        response = OpenAIModel().call(prompt)
        ```

        ## Initialize from a list of messages

        ```python
        from conatus import AIPrompt
        from conatus.models import OpenAIModel
        from conatus.models.inputs_outputs.messages import (
            SystemAIMessage,
            UserAIMessage,
            AssistantAIMessage,
        )

        prompt = AIPrompt(
            system=SystemAIMessage(content="You answer very tersely."),
            messages=[
                UserAIMessage(content="quick, give me a number"),
                AssistantAIMessage(content="1234"),
            ]
        )
        response = OpenAIModel().call(prompt)
        ```

        ## Initialize with a list of actions

        ```python
        from conatus import action, AIPrompt
        from conatus.models import OpenAIModel

        @action
        def add_two_numbers(a: int, b: int) -> int:
            return a + b

        prompt = AIPrompt(
            user="what is the sum of 2222 and 3828?",
            system="Use the tools if necessary",
            actions=[add_two_numbers],
        )

        response = OpenAIModel().call(prompt)
        print(response.tool_calls)  # (1)!
        # {"name": "add_two_numbers", "arguments": {"a": 2222, "b": 3828}}
        ```

        1. The printing response will actually look a little different in
           the real world, but you get the idea.

        ## Initialize with an expected output schema

        ```python
        from typing import TypedDict
        from conatus import AIPrompt
        from conatus.models import OpenAIModel

        class CoffeeShopMenuItem(TypedDict):
            name: str
            price: float

        prompt = AIPrompt(
            user="generate a fake coffee shop menu",
            output_schema=list[CoffeeShopMenuItem],
        )

        response = OpenAIModel().call(prompt)
        print(response.structured_output)  # (1)!
        # > [{"name": "Latte", "price": 3.50}, ...]
        ```

        ## Make a distinction between previous and new messages

        ```python
        from conatus import AIPrompt
        from conatus.models import OpenAIModel, AnthropicAIModel

        prompt = AIPrompt(
            user="what is the sum of 2222 and 3828?",
            system="Use the tools if necessary",
            previous_messages=[
                UserAIMessage(content="quick, give me a number"),
                AssistantAIMessage(content="1234"),
            ],
            new_messages=[
                UserAIMessage(content="what is the sum of 2222 and 3828?"),
            ],
            previous_messages_id="rs_1234567890",
        )

        # In this case, because OpenAI's Response API allows to send only new
        # messages, we can use the previous messages ID to link to the previous
        # response.
        response = OpenAIModel().call(prompt)

        # But in the case of Anthropic, we have to send the previous messages
        # directly.
        response = AnthropicAIModel().call(prompt)
        ```

        Args:
            user: The user message. Note that if you also pass a list of
                `messages`, a [`ValueError`][ValueError] will be raised.
            system: The developer (or system) message. Note that it
                will be ignored if `messages` is also passed.
            messages: The messages. Note that it does not include the system
                message, which should be passed separately with the `system`
                argument.
            previous_messages: The previous messages, or conversation history.
            new_messages: The new messages.
            tools: The tool specifications.
            actions: The actions. If you pass both `actions` and `tools`,
                both will be converted to tools.
            computer_use_config: The configuration for the computer use mode.
            previous_messages_id: The ID of the last response.
            output_schema: The schema of the payload of the AI prompt.

        Raises:
            ValueError: If both a prompt and a list of messages are passed,
                if neither a prompt nor a list of messages are passed.
        """
        self.system_message = AIPrompt._make_system_message(system)
        self.computer_use_config = computer_use_config
        self.output_schema = output_schema
        self.output_schema_type_adapter = (
            TypeAdapter(output_schema) if output_schema else None
        )

        # Convert actions and tools
        converted_tools: list[AIToolSpecification] | None = None
        if actions is not None:
            from conatus.actions.starter_packs import convert_to_actions

            converted_actions = convert_to_actions(raw_actions=actions)
            converted_tools = AIPrompt._tools_from_actions(converted_actions)
        if tools is not None:
            converted_tools = (
                [*converted_tools, *tools] if converted_tools else list(tools)
            )
        self.tools = converted_tools

        # Handle case 1
        if user is not None:
            non_none_args = [
                (messages, "messages"),
                (new_messages, "new_messages"),
                (previous_messages, "previous_messages"),
                (previous_messages_id, "previous_messages_id"),
            ]
            self._assert_all_are_none("user", *non_none_args)
            self.new_messages = [UserAIMessage(content=user)]
            self.previous_messages, self.previous_messages_id = None, None

        # Handle case 2
        elif messages is not None:
            non_none_args = [
                (new_messages, "new_messages"),
                (previous_messages, "previous_messages"),
                (previous_messages_id, "previous_messages_id"),
            ]
            self._assert_all_are_none("messages", *non_none_args)
            self.previous_messages, self.previous_messages_id = None, None
            self.new_messages = messages

        # Handle case 3
        elif new_messages is not None:
            if previous_messages is None and previous_messages_id is None:
                msg = (
                    "Passing a `new_messages` argument implies passing a "
                    "`previous_messages` or `previous_messages_id` argument."
                )
                raise ValueError(msg)
            self.previous_messages = previous_messages
            self.previous_messages_id = previous_messages_id
            self.new_messages = new_messages

        # Case 4: The user does not pass anything.
        else:
            self.previous_messages, self.previous_messages_id = None, None
            self.new_messages = []

    @staticmethod
    def _assert_all_are_none(
        argument_non_none_name: str,
        *parameters: tuple[ParamType | None, str],
    ) -> None:
        error_msg: str = ""
        for arg, name in parameters:
            if arg is not None:
                error_msg += (
                    f"Cannot pass both a `{name}` argument and a "
                    f"`{argument_non_none_name}` argument. "
                    "Please pass either a "
                    f"`{name}` argument, or a `{argument_non_none_name}` "
                    "argument, but not both."
                )
        if error_msg:
            raise ValueError(error_msg)

    @staticmethod
    def _tools_from_actions(
        actions: Iterable[Action],
    ) -> list[AIToolSpecification]:
        """Convert a list of actions to a list of tools.

        Args:
            actions: The actions to convert.

        Returns:
            The list of tools.
        """
        return [
            AIToolSpecification(
                name=action.name,
                json_schema_pydantic_model=(
                    generate_pydantic_json_schema_model(
                        function_info=action.function_info,
                    )
                ),
                strict_mode=action.strict_mode,
            )
            for action in actions
        ]

    @overload
    @staticmethod
    def _make_system_message(
        system_message: str | SystemAIMessage,
    ) -> SystemAIMessage: ...

    @overload
    @staticmethod
    def _make_system_message(system_message: None) -> None: ...

    @staticmethod
    def _make_system_message(
        system_message: str | SystemAIMessage | None,
    ) -> SystemAIMessage | None:
        """Make a system prompt.

        Args:
            system_message: The system prompt.

        Returns:
            The system prompt.
        """
        if system_message is None:
            return None
        if isinstance(system_message, str):
            return SystemAIMessage(content=system_message)
        return system_message

    def tools_to_markdown(self) -> str:
        """Get the tools of the AI prompt in markdown format.

        Returns:
            The tools of the AI prompt in markdown format.
        """
        if self.tools is None:
            return ""
        return "\n\n## Tools\n\n" + "\n".join(
            f"### {tool.name}\n\n```json\n"
            + str(tool.json_schema_pydantic_model.model_json_schema())
            + "\n```\n\n"
            for tool in self.tools
        )

    def output_schema_to_markdown(self) -> str:
        """Get the output schema of the AI prompt in markdown format.

        Returns:
            The output schema of the AI prompt in markdown format.
        """
        if self.output_schema_type_adapter is None:
            return ""
        return "\n\n## Output schema\n\n" + str(
            self.output_schema_type_adapter.json_schema()
        )

    def to_markdown(self) -> str:
        """Get the text of the AI prompt.

        The expected output is a markdown formatted string, with the
        following structure:

        ```txt
        # AI prompt

        ## Developer message
        <text>
        ...

        ## User message
        <text>
        ...
        ```

        Returns:
            The text of the AI prompt.
        """
        messages = "\n\n".join(
            message.to_markdown() for message in self.messages
        )
        maybe_system_message = (
            self.system_message.to_markdown()
            if self.system_message
            else "<No system message>"
        ) + "\n\n"
        return (
            "# AI prompt\n\n"
            + maybe_system_message
            + messages
            + self.tools_to_markdown()
            + self.output_schema_to_markdown()
        )

    ############################################################################
    # PROPERTIES
    ############################################################################

    @property
    def requires_stateful_api(self) -> bool:
        """Whether the AI prompt requires a stateful API.

        This is the case if the AI prompt requires a previous messages ID, but
        does not require a list of previous messages.

        Returns:
            Whether the AI prompt requires a stateful API.
        """
        return (
            self.previous_messages_id is not None
            and self.previous_messages is None
        )

    @property
    def messages(self) -> Iterable[ConversationAIMessage]:
        """The messages of the AI prompt.

        Note that it does not include the system message.
        """
        return [*(self.previous_messages or []), *self.new_messages]

    @property
    def system_message_as_str(self) -> str | None:
        """The text of the system message.

        Returns:
            The text of the system message.
        """
        return self.system_message.content if self.system_message else None

    @staticmethod
    def remove_image_content_parts(
        messages: Iterable[ConversationAIMessage],
    ) -> list[ConversationAIMessage]:
        """Remove the image content parts from the messages.

        Returns:
            The list of messages without image content parts.
        """
        new_messages: list[ConversationAIMessage] = []
        for message in messages:
            # We only care about situations where the message is a user message
            # with content parts.
            if not isinstance(message, UserAIMessage) or isinstance(
                message.content, str
            ):
                new_messages.append(message)
            else:
                # We skip the image content parts or text parts that are linked
                # to an image.
                content_parts: list[UserAIMessageContentPart] = [
                    content_part
                    for content_part in message.content
                    if not (
                        isinstance(content_part, UserAIMessageContentImagePart)
                        or content_part.linked_to_image
                    )
                ]
                if len(content_parts) > 0:
                    new_messages.append(
                        UserAIMessage(content=content_parts, role=message.role)
                    )
        return new_messages

    @property
    def all_text(self) -> str:
        """Get all the text from the AI prompt.

        Returns:
            The text from the AI prompt.
        """
        all_messages = (
            self.messages
            if self.system_message is None
            else [self.system_message, *self.messages]  # type: ignore[list-item]
        )
        return "\n".join(
            message.all_text
            for message in all_messages
            if message.all_text is not None
        )

    ############################################################################
    # DOUBLE UNDERSCORE OVERRIDES
    ############################################################################

    @override
    def __eq__(self, value: object, /) -> bool:
        if not isinstance(value, AIPrompt):
            return False
        return self.messages == value.messages and self.tools == value.tools

    @override
    def __hash__(self) -> int:
        h = 0
        for message in self.messages:
            h ^= hash(message)
        if self.tools is not None:
            for tools in self.tools:
                h ^= hash(tools.name)
        return h
