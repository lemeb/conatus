"""Prompt for the agent."""

from dataclasses import dataclass, field
from pathlib import Path

from openai.types.chat.chat_completion_developer_message_param import (
    ChatCompletionDeveloperMessageParam,
)
from openai.types.chat.chat_completion_message_param import (
    ChatCompletionMessageParam,
)
from openai.types.chat.chat_completion_system_message_param import (
    ChatCompletionSystemMessageParam,
)
from openai.types.shared_params.function_definition import FunctionDefinition

from conatus.actions.action import Action

THIS_FOLDER = Path(__file__).parent
DEVELOPER_MESSAGE = (
    THIS_FOLDER / "prompts" / "developer_message.txt"
).read_text()


@dataclass
class AIPrompt:
    """Base structure for the AI prompt."""

    messages: list[ChatCompletionMessageParam]
    """The formatted messages for the AI prompt."""

    def __init__(
        self,
        messages: list[ChatCompletionMessageParam],
        *,
        developer_message: ChatCompletionDeveloperMessageParam
        | str
        | None = None,
        system_message: ChatCompletionSystemMessageParam | str | None = None,
    ) -> None:
        """Initialize the AI prompt.

        Note:
            If `developer_message` is provided, it will be prepended to the
            `messages`. If `system_message` is provided, it will be prepended
            to the `messages`.

        Args:
            messages: The formatted messages for the AI prompt.
            developer_message: The developer message for the AI prompt.
            system_message: The system message for the AI prompt.
        """
        match dev_msg := (developer_message or system_message or None):
            case None:
                pass
            case str():
                messages = [
                    ChatCompletionDeveloperMessageParam(
                        content=dev_msg,
                        role="developer",
                    ),
                    *messages,
                ]
            case _:
                messages = [dev_msg, *messages]
        self.messages = messages


@dataclass
class AIPromptWithActions(AIPrompt):
    """Structure for the AI prompt with actions."""

    available_actions: list[Action] | None = None
    """The actions for the AI prompt."""

    def __init__(
        self,
        messages: list[ChatCompletionMessageParam],
        *,
        developer_message: ChatCompletionDeveloperMessageParam
        | str
        | None = None,
        system_message: ChatCompletionSystemMessageParam | str | None = None,
        available_actions: list[Action],
    ) -> None:
        """Initialize the AI prompt with actions.

        Note:
            If `developer_message` is provided, it will be prepended to the
            `messages`. If `system_message` is provided, it will be prepended
            to the `messages`.

        Args:
            messages: The formatted messages for the AI prompt.
            developer_message: The developer message for the AI prompt.
            system_message: The system message for the AI prompt.
            available_actions: The actions for the AI prompt.
        """
        super().__init__(
            messages,
            developer_message=developer_message,
            system_message=system_message,
        )
        self.available_actions = available_actions


@dataclass
class AIPromptWithToolSchemas(AIPrompt):
    """Structure for the AI prompt with tool schemas."""

    tools_schemas: list[FunctionDefinition] = field(default_factory=list)
    """The schemas for the OpenAI tools."""

    def __init__(
        self,
        messages: list[ChatCompletionMessageParam],
        *,
        developer_message: ChatCompletionDeveloperMessageParam
        | str
        | None = None,
        system_message: ChatCompletionSystemMessageParam | str | None = None,
        tools_schemas: list[FunctionDefinition],
    ) -> None:
        """Initialize the AI prompt with tool schemas.

        Note:
            If `developer_message` is provided, it will be prepended to the
            `messages`. If `system_message` is provided, it will be prepended
            to the `messages`.

        Args:
            messages: The formatted messages for the AI prompt.
            developer_message: The developer message for the AI prompt.
            system_message: The system message for the AI prompt.
            tools_schemas: The schemas for the OpenAI tools.
        """
        super().__init__(
            messages,
            developer_message=developer_message,
            system_message=system_message,
        )
        self.tools_schemas = tools_schemas
