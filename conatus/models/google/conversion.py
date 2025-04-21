"""Conversion functions for Google."""

import base64
import json
from collections.abc import Iterable
from typing import Literal

from google.genai import (  # type: ignore[import-untyped] # pyright: ignore[reportMissingTypeStubs]
    types,
)
from pydantic import TypeAdapter

from conatus._types import ParamType
from conatus.actions.json_schema import generate_openai_json_schema
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentReasoningPart,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    IncompleteAssistantAIMessageContentPart,
    IncompleteAssistantAIMessageContentReasoningPart,
    IncompleteAssistantAIMessageContentTextPart,
    IncompleteAssistantAIMessageContentToolCallPart,
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AssistantAIMessage,
    ConversationAIMessage,
    IncompleteAssistantAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, OutputSchemaType
from conatus.models.inputs_outputs.response import (
    IncompleteAIResponse,
)
from conatus.models.inputs_outputs.tool_calls import (
    IncompleteAIToolCall,
)
from conatus.models.inputs_outputs.usage import CompletionUsage


class GoogleConverters:
    """Conversion functions for Google GenAI."""

    @staticmethod
    def ai_prompt_to_google_messages(
        messages: Iterable[ConversationAIMessage],
    ) -> list[types.Content]:
        """Convert messages to the Google AI format.

        Args:
            messages: The messages to convert.

        Returns:
            The converted messages.
        """
        self_ = GoogleConverters
        google_messages: list[types.Content] = []
        for message in messages:
            match message:
                case UserAIMessage():
                    google_messages.append(
                        self_.user_ai_message_to_google_msg(message)
                    )
                case AssistantAIMessage():
                    google_messages.append(
                        self_.assistant_ai_message_to_google_msg(message)
                    )
                case ToolResponseAIMessage():  # pragma: no branch
                    google_messages.append(
                        types.Content(
                            role="user",
                            parts=[
                                types.Part(
                                    function_response=types.FunctionResponse(
                                        id=message.tool_call_id,
                                        name=message.tool_name,
                                        response=message.content,
                                    )
                                )
                            ],
                        )
                    )
        return google_messages

    @staticmethod
    def assistant_ai_message_to_google_msg(
        message: AssistantAIMessage,
    ) -> types.Content:
        """Convert an assistant message to the Google AI format.

        Args:
            message: The message to convert.

        Returns:
            The converted message.
        """
        parts: list[types.Part] = []
        for part in message.content:
            match part:
                case AssistantAIMessageContentTextPart():
                    parts.append(types.Part(text=part.text))
                case AssistantAIMessageContentToolCallPart():
                    parts.append(
                        types.Part(
                            function_call=types.FunctionCall(
                                id=part.tool_call.call_id,
                                name=part.tool_call.name,
                                args=part.tool_call.arguments_as_dict,
                            )
                        )
                    )
                case AssistantAIMessageContentReasoningPart():
                    parts.append(types.Part(text=part.reasoning, thought=True))
                case AssistantAIMessageContentRefusalPart():  # pragma: no branch # noqa: E501
                    pass
        return types.Content(
            role="model",
            parts=parts,
        )

    @staticmethod
    def user_ai_message_to_google_msg(
        message: UserAIMessage,
    ) -> types.Content:
        """Convert a user message to the Google AI format.

        Args:
            message: The message to convert.

        Returns:
            The converted message.
        """
        parts: list[types.Part] = []
        if isinstance(message.content, str):
            parts.append(types.Part(text=message.content))
        else:
            for part in message.content:
                match part:
                    case UserAIMessageContentTextPart():
                        parts.append(types.Part(text=part.text))
                    case UserAIMessageContentImagePart():  # pragma: no branch
                        parts.append(
                            types.Part.from_bytes(
                                data=base64.b64decode(part.image_data),
                                mime_type="image/jpeg",
                            )
                        )
        return types.Content(
            role="user",
            parts=parts,
        )

    @staticmethod
    def ai_prompt_tools_to_google_tools(
        prompt: AIPrompt,
    ) -> list[types.FunctionDeclarationDict] | None:
        """Convert tools to the Google AI format.

        Args:
            prompt: The prompt to convert.

        Returns:
            The converted tools.
        """
        if prompt.tools is None:
            return None
        function_tools: list[types.FunctionDeclarationDict] = []
        for tool in prompt.tools:
            function_definition = generate_openai_json_schema(
                json_schema_pydantic_model=tool.json_schema_pydantic_model,
                strict_mode=True,
                remove_refs=True,
            )
            del function_definition["parameters"]["additionalProperties"]
            function_tools.append(
                types.FunctionDeclarationDict(
                    name=function_definition["name"],
                    description=function_definition["description"],
                    parameters=function_definition["parameters"],  # pyright: ignore[reportArgumentType]
                )
            )
        return function_tools

    @staticmethod
    def convert_output_schema_to_google_tool(
        output_schema: TypeAdapter[ParamType] | None,
        *,
        strict_mode: bool = False,
    ) -> tuple[types.SchemaDict, bool] | tuple[None, Literal[False]]:
        """Convert an output schema to a Google AI tool.

        Args:
            output_schema: The output schema to convert.
            strict_mode: Whether to use strict mode.

        Returns:
            A tuple of the converted tool and a boolean indicating whether
                the conversion was necessary.
        """
        if output_schema is None:
            return None, False
        definition, conversion_was_necessary = generate_openai_json_schema(
            json_schema_pydantic_model=output_schema,
            strict_mode=strict_mode,
            convert_non_objects_to_objects=True,
            remove_refs=True,
        )
        return types.SchemaDict(
            **definition["parameters"]  # pyright: ignore[reportArgumentType]
        ), conversion_was_necessary

    @staticmethod
    def google_response_to_ai_response(
        response: types.GenerateContentResponse,
        prompt: AIPrompt[OutputSchemaType],
    ) -> IncompleteAIResponse[OutputSchemaType]:
        """Convert a Google response to an AI response.

        Args:
            response: The response to convert.
            prompt: The prompt used to generate the response.

        Returns:
            The converted response.

        Raises:
            ValueError: If the response is invalid (e.g. no candidates found,
                no content found in the candidate, no parts found in the
                content, or no content found in the candidate).
        """
        if response.candidates is None:
            msg = "No candidates found in the response"
            raise ValueError(msg)
        if len(response.candidates) != 1:
            msg = "Expected exactly one candidate in the response"
            raise ValueError(msg)
        candidate = response.candidates[0]
        if candidate.content is None:
            msg = "No content found in the candidate"
            raise ValueError(msg)
        if candidate.content.parts is None:
            msg = "No parts found in the content"
            raise ValueError(msg)
        message_received = GoogleConverters.goog_response_to_assistant_msg(
            candidate.content.parts
        )
        if response.prompt_feedback is not None:
            refusal_as_json = (
                response.prompt_feedback.model_dump_json(exclude_none=True),
            )
            message_received = IncompleteAssistantAIMessage(
                content=message_received.content,
                refusal=(f"As JSON: {refusal_as_json}\n"),
            )
        return IncompleteAIResponse[OutputSchemaType](
            prompt=prompt,
            uid=response.response_id,
            message_received=message_received,
            usage=GoogleConverters.google_response_usage_to_completion_usage(
                response.usage_metadata,
                model_name=response.model_version,
            ),
        )

    @staticmethod
    def goog_response_to_assistant_msg(
        parts: list[types.Part],
    ) -> IncompleteAssistantAIMessage:
        """Convert a Google content to an AI message.

        Args:
            parts: The parts to convert.

        Returns:
            The converted message.

        Raises:
            ValueError: If a function call name is missing.
        """
        new_parts: list[
            IncompleteAssistantAIMessageContentPart
            | AssistantAIMessageContentToolCallPart
        ] = []
        # NOTE: The Google API theoretically returns only attribute per part,
        # and this is how we're supposed to distinguish between the different
        # part types. I don't trust that guarantee, so we assume that multiple
        # attributes can be present.
        for part in parts:
            if part.text is not None:
                if part.thought is not None and part.thought:
                    new_parts.append(
                        IncompleteAssistantAIMessageContentReasoningPart(
                            reasoning=part.text
                        )
                    )
                else:
                    new_parts.append(
                        IncompleteAssistantAIMessageContentTextPart(
                            text=part.text
                        )
                    )
            if part.function_call is not None:
                if part.function_call.name is None:
                    msg = "Function call name is required"
                    raise ValueError(msg)
                new_parts.append(
                    IncompleteAssistantAIMessageContentToolCallPart(
                        tool_call=IncompleteAIToolCall(
                            call_id=part.function_call.id,
                            name=part.function_call.name or "",
                            returned_arguments=json.dumps(
                                part.function_call.args or {}
                            ),
                        )
                    )
                )
            if part.executable_code is not None:
                language = (
                    "python"
                    if part.executable_code.language is types.Language.PYTHON
                    else ""
                )
                new_parts.append(
                    IncompleteAssistantAIMessageContentTextPart(
                        text=(
                            f"```{language}\n{part.executable_code.code}\n```\n"
                        )
                    )
                )
            if part.code_execution_result is not None:
                new_parts.append(
                    IncompleteAssistantAIMessageContentTextPart(
                        text=(
                            f"```\n"
                            f"# Execution status: "
                            f"{part.code_execution_result.outcome}\n"
                            f"{part.code_execution_result.output}\n"
                            f"```\n"
                        )
                    )
                )
        return IncompleteAssistantAIMessage(content=new_parts)

    @staticmethod
    def google_response_usage_to_completion_usage(
        usage_metadata: types.GenerateContentResponseUsageMetadata | None,
        model_name: str | None = None,
    ) -> CompletionUsage | None:
        """Convert a Google response usage to a completion usage.

        Args:
            usage_metadata: The usage metadata to convert.
            model_name: The model name.

        Returns:
            The converted usage.
        """
        if usage_metadata is None:
            return None
        extra: dict[str, int | None] | None = None
        if usage_metadata.tool_use_prompt_token_count is not None:
            extra = extra or {}
            extra["tools_token_count"] = (
                usage_metadata.tool_use_prompt_token_count
            )
        return CompletionUsage(
            model_name=model_name,
            prompt_tokens=usage_metadata.prompt_token_count or 0,
            completion_tokens=usage_metadata.candidates_token_count or 0,
            total_tokens=usage_metadata.total_token_count or 0,
            cached_used_tokens=usage_metadata.cached_content_token_count
            or None,
            cached_created_tokens=None,
            extra_fields=extra,
            usage_was_never_given=False,
            always_override_previous_usage=True,
        )
