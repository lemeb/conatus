"""Base class for AI interfaces."""

# pyright: reportImportCycles=false
# Fine to have methods that raise `NotImplementedError` even though they
# nominally have a return type
# ruff: noqa: DOC202

from __future__ import annotations

import json
import sys
from abc import ABC
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Generic, Literal, cast, overload

from conatus.actions.action import to_snake_case
from conatus.actions.utils.type_hint_handling import process_typehint
from conatus.io.file import FileWriter, OutputType
from conatus.models.config import ModelConfig, ModelConfigTD
from conatus.models.inputs_outputs.content_parts import (
    UserAIMessageContentImagePart,
    UserAIMessageContentPart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    ConversationAIMessage,
    SystemAIMessage,
    ToolResponseAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.retrieval import (
    get_model_from_name,
    get_model_from_provider,
)
from conatus.tasks.config import ConsolidatedTaskConfig
from conatus.utils.logger import logger
from conatus.utils.run_async import run_async

if TYPE_CHECKING:
    from collections.abc import Callable, Collection

    from conatus._types import ParamType
    from conatus.models.base import BaseAIModel
    from conatus.models.inputs_outputs.prompt import AIToolSpecification
    from conatus.models.inputs_outputs.response import AIResponse
    from conatus.models.names import ModelType, ProviderName
    from conatus.runtime.runtime import Runtime
    from conatus.runtime.state import RuntimeState
    from conatus.runtime.variable import RuntimeVariable
    from conatus.tasks.definition import TaskDefinition


# TypeVar(..., default=...) is only available in Python 3.13 and later.
if sys.version_info >= (3, 13):
    from typing import TypeVar  # pyright: ignore[reportUnreachable]
else:  # pragma: no cover
    from typing_extensions import TypeVar

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


THIS_FOLDER: Path = Path(__file__).parent
TASK_DEFINITION_ACTIONS_EXPLANATION = (
    THIS_FOLDER.parent / "prompts" / "task_def_actions_explanation.txt"
).read_text()
TASK_DEFINITION_PROMPT_EXPLANATION = (
    THIS_FOLDER.parent / "prompts" / "task_def_prompt_explanation.txt"
).read_text()
STEPS_SO_FAR_EXPLANATION = (
    THIS_FOLDER.parent / "prompts" / "steps_so_far_explanation.txt"
).read_text()
LAST_STEP_EXPLANATION = (
    THIS_FOLDER.parent / "prompts" / "last_step_explanation.txt"
).read_text()

Result = TypeVar("Result", default=str)
IntermediateResult = TypeVar("IntermediateResult", default=str)


@dataclass
class SimpleAIInterfacePayload(Generic[Result]):
    """The payload of a run of a simple AI interface."""

    cost: float
    """The cost of the run."""

    finish_reason: AIInterfaceRunFinishReason | None
    """The reason the run finished."""

    result: Result
    """The result of the run."""

    response: AIResponse[Result] | AIResponse
    """The response from the AI interface."""


@dataclass
class AIInterfacePayload(SimpleAIInterfacePayload[Result]):
    """The payload of a run of an AI interface.

    The only difference between this and the [`SimpleAIInterfacePayload`
    ][conatus.agents.ai_interfaces.base.SimpleAIInterfacePayload] is that
    this one contains the [`RuntimeState`][conatus.runtime.state.RuntimeState]
    object, which contains the state of the runtime.
    """

    state: RuntimeState
    """The state of the runtime."""


AIInterfaceRunFinishReason = Literal["max_turns", "terminated", "error"]
"""The reason the run finished."""


class SimpleBaseAIInterface(Generic[Result]):
    """Base class for AI interfaces that are not linked to tasks or runtimes."""

    ############################################################################
    # AI MODEL ATTRIBUTES
    ############################################################################

    model: BaseAIModel
    """The model to use for the AI interface."""

    model_type: ModelType | None
    """The type of model to use for the AI interface.

    If `None`, the model type will be inferred from the model class.
    """

    stream: bool
    """Whether the AI interface streams the response.

    If `True`, the AI interface will stream the response to the user.
    """

    ############################################################################
    # LOGGING ATTRIBUTES
    ############################################################################

    run_writer: FileWriter | None
    """The writer to use for the AI interface.

    If `None`, no logging will be done.
    """

    interface_name: str
    """The name of the AI interface as written in the log files. """

    ############################################################################
    # HISTORY HANDLING ATTRIBUTES
    ############################################################################

    prompt_history: list[AIPrompt[Result] | AIPrompt]
    """The history of prompts, which can be used to track the conversation."""

    response_history: list[AIResponse[Result] | AIResponse]
    """The history of responses, which can be used to track the conversation."""

    conversation_history: list[ConversationAIMessage]
    """The history of the conversation.

    Note that this can include messages generated outside of the instance, if
    the user wants to pass them to the AI interface.
    """

    conversation_history_id: str | None
    """The ID of the conversation history.

    This is used to link the conversation history to the response. Useful when
    calling stateful AI interfaces.
    """

    system_message: SystemAIMessage | None
    """The system message of the conversation.

    If the user passes a system message with [`run`
    ][conatus.agents.ai_interfaces.base.BaseAIInterface.run], it will be
    stored here. At every turn of the conversation, the system message will be
    updated based on what's in the generated prompt.
    """

    ############################################################################
    # RUN ATTRIBUTES
    ############################################################################

    turn_count: int
    """The number of turns so far. Starts at 0."""

    max_turns: int
    """The maximum number of turns the AI interface can take.

    Defaults to 1, but can be overridden by the subclass or the user in the
    constructor.
    """

    cost: float
    """The cost of the run so far."""

    finish_reason: AIInterfaceRunFinishReason | None
    """The reason the run finished.

    If `None`, the run is still ongoing.
    """

    ############################################################################
    # INITIALIZATION
    ############################################################################

    def __init__(
        self,
        *,
        task_config: ConsolidatedTaskConfig | None = None,
        run_writer: FileWriter | None = None,
        model_config: ModelConfig | ModelConfigTD | None = None,
        model_type: ModelType | None = None,
        interface_name: str | None = None,
        max_turns: int | None = None,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI interface.

        Args:
            task_config: The task configuration of the agent.
            run_writer: The writer used to log run information.
            model_config: The configuration for the model.
            model_type: The type of model to use for the AI interface. If
                `None`, we will attempt to retrieve it from a class attribute.
            computer_use_mode: Whether to use computer use mode.
            only_keep_one_computer_use_environment: Whether to only keep one
                computer use environment.
            interface_name: The name of the AI interface. Will otherwise be
                the snake case of the class name.
            max_turns: The maximum number of turns the AI interface can take.
                Defaults to 1, or whatever is the class attribute.
            kwargs: Additional parameters for the AI interface.
        """
        # We put kwargs in the function signature to allow subclasses to
        # define additional parameters as they see fit.
        _ = kwargs
        model_type = model_type or getattr(self, "model_type", None)
        task_config = task_config or ConsolidatedTaskConfig()
        cls_stream_val = getattr(self, "stream", None)
        self.stream = (
            cls_stream_val if cls_stream_val is not None else task_config.stream
        )
        self.model = self.retrieve_model(
            task_config=task_config,
            model_config=model_config,
            model_type=model_type,
        )
        self.run_writer = run_writer
        self.interface_name = (
            interface_name
            or getattr(self, "interface_name", None)
            or to_snake_case(self.__class__.__name__)
        )
        self.prompt_history = []
        self.response_history = []
        self.turn_count = 0
        self.max_turns = max_turns or int(getattr(self, "max_turns", 1))
        self.model_type = model_type
        self.finish_reason = None
        self.conversation_history = []
        self.conversation_history_id = None
        self.system_message = None
        self.cost = 0

    @staticmethod
    def retrieve_model(
        task_config: ConsolidatedTaskConfig,
        model_config: ModelConfig | ModelConfigTD | None = None,
        model_type: ModelType | None = None,
    ) -> BaseAIModel:
        """Retrieve the model for the AI interface.

        But a user may want to override this in the [`TaskConfig`
        ][conatus.tasks.config.TaskConfig] object, so that they can
        specify a different model for the AI interface.

        This method is tasked with retrieving the model, using the
        following order of precedence:

        - The model class retrieved from [`task_config.preferred_model`
          ][conatus.tasks.config.TaskConfig.preferred_model].
        - The model class retrieved from [`task_config.preferred_provider`
          ][conatus.tasks.config.TaskConfig.preferred_provider].

        It will then instantiate the model with the given configuration.

        Args:
            task_config: The task configuration of the agent.
            model_config: The configuration for the model.
            model_type: The type of model to use. This is useful if you need
                to differentiate between different types of models. Ignored
                if the user provides a preferred model.

        Returns:
            The model to use for the AI interface.
        """
        preferred_model = task_config.user_provided.get("preferred_model")
        if isinstance(preferred_model, str):
            return get_model_from_name(preferred_model, model_config)
        if isinstance(preferred_model, dict):
            return preferred_model.with_config(model_config)

        preferred_provider: str | None = task_config.user_provided.get(
            "preferred_provider"
        )
        if preferred_provider:
            return get_model_from_provider(
                provider_name=cast("ProviderName", preferred_provider),
                model_config=model_config,
                model_type=model_type,
            )

        attempt_model_name: str | None = None
        if isinstance(model_config, ModelConfig):
            attempt_model_name = getattr(model_config, "model_name", None)
        elif isinstance(model_config, dict):
            attempt_model_name = model_config.get("model_name")
        if attempt_model_name:
            return get_model_from_name(attempt_model_name, model_config)

        # If no model class is provided, we use the default model class.
        from conatus.models.open_ai import OpenAIModel

        return OpenAIModel(model_config=model_config, model_type=model_type)

    ############################################################################
    # ABSTRACT (AND ABSTRACT-LIKE) METHODS
    ############################################################################

    def make_prompt(
        self,
        *,
        conversation_history: Collection[ConversationAIMessage] = (),
        conversation_history_id: str | None = None,
        conversation_history_system_message: SystemAIMessage | None = None,
        previous_response: AIResponse[Result] | AIResponse | None = None,
        new_messages: list[ConversationAIMessage] | None = None,
    ) -> AIPrompt | AIPrompt[Result]:
        """Make the prompt for the AI interface.

        You should override this method. If you don't, you should then
        override the [`make_first_prompt`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.make_first_prompt]
        and [`make_new_prompt`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.make_new_prompt]
        methods.

        Args:
            conversation_history: The conversation history.
            conversation_history_id: The ID of the conversation history.
            conversation_history_system_message: The system message of the
                conversation history.
            previous_response: The previous response from the AI. Normally,
                if you just care about the conversation history, you can
                ignore this. It's useful to retrieve things like structured
                outputs, cost, etc.
            new_messages: The new messages to send to the AI. Similarly, they
                should be naturally be added to the conversation history, but
                if there is specific processing you need to do, that variable
                allows you to distinguish them specifically.

        Returns:
            The prompt for the AI interface.

        Raises:
            ValueError: If no previous response is found.
        """
        # IMPORTANT !!!
        #
        # NOTE: This code exists to call the two distinct methods below.
        # It is totally OK (in fact, for simpler cases, preferable) to
        # just implement scrap everything here and implement your own
        # logic.

        conversation_history_as_list: list[ConversationAIMessage] = (
            self.conversation_history or list(conversation_history)
        )

        if self.turn_count == 0:
            return self.make_first_prompt(
                conversation_history=conversation_history_as_list,
                conversation_history_id=conversation_history_id,
                conversation_history_system_message=conversation_history_system_message,
            )
        latest_response = self.latest_response or previous_response
        if latest_response is None:
            msg = "No previous response found."
            raise ValueError(msg)
        return self.make_new_prompt(
            conversation_history=conversation_history_as_list,
            conversation_history_id=conversation_history_id,
            conversation_history_system_message=latest_response.prompt.system_message,
            previous_response=latest_response,
            new_messages=new_messages or [],
        )

    def make_first_prompt(
        self,
        *,
        conversation_history: list[ConversationAIMessage],
        conversation_history_id: str | None,
        conversation_history_system_message: SystemAIMessage | None,
    ) -> AIPrompt | AIPrompt[Result]:  # pragma: no cover
        """Make the first prompt for the AI interface.

        This method is used to make the first prompt for the AI interface.
        It is called by the [`BaseAIInterface.run`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.run] method.

        Args:
            conversation_history: The conversation history.
            conversation_history_id: The ID of the conversation history.
            conversation_history_system_message: The system message of the
                conversation history.

        Returns:
            The first prompt for the AI interface.
        """
        _ = self, conversation_history, conversation_history_id
        _ = conversation_history_system_message
        msg = "You should implement this method."
        raise NotImplementedError(msg)

    def make_new_prompt(
        self,
        *,
        conversation_history: list[ConversationAIMessage],
        conversation_history_id: str | None,
        conversation_history_system_message: SystemAIMessage | None,
        previous_response: AIResponse[Result] | AIResponse,
        new_messages: list[ConversationAIMessage],
    ) -> AIPrompt | AIPrompt[Result]:  # pragma: no cover
        """Make a new prompt for the AI interface.

        This method is used to make a new prompt for the AI interface.
        It is called by the [`BaseAIInterface.run`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.run] method.

        Args:
            conversation_history: The conversation history.
            conversation_history_id: The ID of the conversation history.
            conversation_history_system_message: The system message of the
                conversation history.
            previous_response: The previous response received from the AI.
                Normally, if you just care about the conversation history, you
                can ignore this. It's useful to retrieve things like structured
                outputs, cost, etc.
            new_messages: The new messages to send to the AI. Similarly, they
                should be naturally be added to the conversation history, but
                if there is specific processing you need to do, that variable
                allows you to distinguish them specifically.

        Returns:
            The new prompt for the AI interface.
        """
        _ = self, conversation_history, conversation_history_id
        _ = conversation_history_system_message, previous_response
        _ = new_messages
        msg = "You should implement this method."
        raise NotImplementedError(msg)

    async def make_new_messages(
        self, response: AIResponse[Result] | AIResponse
    ) -> list[ConversationAIMessage]:
        """Make the new messages after a turn of the conversation.

        This is particularly useful when dealing with a [`Runtime`
        ][conatus.runtime.Runtime], as it allows the interface to generate
        tool response messages.

        Args:
            response: The response from the AI.

        Returns:
            The new messages after a turn of the conversation.
        """
        _ = self, response
        return []

    def extract_result(
        self,
        *,
        latest_response: AIResponse[Result] | AIResponse,
        latest_prompt: AIPrompt[Result] | AIPrompt,
        finish_reason: AIInterfaceRunFinishReason | None,
    ) -> Result:
        """Extract the result of the AI interface.

        Args:
            latest_response: The latest response received from the AI.
            latest_prompt: The latest prompt sent to the AI.
            finish_reason: The reason the run finished. Might be `None` if the
                run is not finished yet.

        Returns:
            The processed result.
        """
        _ = self, latest_prompt, finish_reason
        return cast("Result", latest_response.result)

    def should_continue(
        self, response: AIResponse[Result] | AIResponse
    ) -> bool:
        """Whether the AI interface should continue.

        By default, the AI interface will stop after one AI model call,
        but this method can be overridden to change this behavior.

        Args:
            response: The response from the AI.

        Returns:
            Whether the AI interface should continue.
        """
        _ = response
        if self.turn_count < self.max_turns:
            return True
        self.finish_reason = "max_turns"
        return False

    ############################################################################
    # RUN METHODS
    ############################################################################

    def run(
        self,
        *,
        conversation_history: Collection[ConversationAIMessage] = (),
        conversation_history_id: str | None = None,
        conversation_history_system_message: SystemAIMessage | None = None,
    ) -> SimpleAIInterfacePayload[Result]:
        """Run the AI interface.

        This method abstracts away the logic of interacting with the
        [AI models][conatus.models.base.BaseAIModel], and returns a
        [`SimpleAIInterfacePayload`
        ][conatus.agents.ai_interfaces.base.SimpleAIInterfacePayload]
        from which the [`Agent`][conatus.agents.base.Agent] can extract
        the result, the cost of the interactions, etc.

        If the user wishes to include a previous conversation, they can
        provide a list of [`ConversationAIMessage`
        ][conatus.models.inputs_outputs.messages.ConversationAIMessage]
        objects, and / or a string that will identify the conversation.

        Args:
            conversation_history: The conversation history, as a list of
                [`ConversationAIMessage`
                ][conatus.models.inputs_outputs.messages.ConversationAIMessage]
                objects.
            conversation_history_id: The ID of the conversation history. This
                should be used when dealing with stateful AI interfaces.
            conversation_history_system_message: The system message of the
                conversation history.

        Returns:
            The payload of the run.
        """
        return run_async(
            self.arun(
                conversation_history,
                conversation_history_id,
                conversation_history_system_message,
            )
        )

    async def arun(
        self,
        conversation_history: Collection[ConversationAIMessage] = (),
        conversation_history_id: str | None = None,
        conversation_history_system_message: SystemAIMessage | None = None,
    ) -> SimpleAIInterfacePayload[Result]:
        """Run the AI interface asynchronously.

        For more information, see [`BaseAIInterface.run`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.run].

        Args:
            conversation_history: The conversation history, as a list of
                [`ConversationAIMessage`
                ][conatus.models.inputs_outputs.messages.ConversationAIMessage]
                objects.
            conversation_history_id: The ID of the conversation history. This
                should be used when dealing with stateful AI interfaces.
            conversation_history_system_message: The system message of the
                conversation history.

        Returns:
            The response from the AI interface.
        """
        logger.debug("Running interface %s", self.interface_name)
        response: AIResponse[Result] | AIResponse | None = None
        prompt: AIPrompt[Result] | AIPrompt | None = None
        self.conversation_history = list(conversation_history)
        self.conversation_history_id = conversation_history_id
        self.system_message = conversation_history_system_message
        prompt, response = await self._run_first_turn(
            conversation_history=self.conversation_history,
            conversation_history_id=self.conversation_history_id,
            conversation_history_system_message=self.system_message,
        )
        while self.should_continue(response=response):
            new_messages = await self.make_new_messages(response=response)
            self.conversation_history.extend(new_messages)
            prompt, response = await self._run_new_turn(
                previous_response=response,
                new_messages=new_messages,
            )

        return SimpleAIInterfacePayload[Result](
            cost=self.cost,
            finish_reason=self.finish_reason,
            result=self.extract_result(
                latest_response=response,
                latest_prompt=prompt,
                finish_reason=self.finish_reason,
            ),
            response=response,
        )

    async def _run_first_turn(
        self,
        *,
        conversation_history: list[ConversationAIMessage],
        conversation_history_id: str | None,
        conversation_history_system_message: SystemAIMessage | None,
    ) -> tuple[AIPrompt[Result] | AIPrompt, AIResponse[Result] | AIResponse]:
        """Run the first turn of the AI interface.

        This method is used to run the first turn of the AI interface.

        Args:
            conversation_history: The conversation history.
            conversation_history_id: The conversation history ID.
            conversation_history_system_message: The conversation history's
                system message.

        Returns:
            The prompt and response for the first turn.
        """
        self.turn_count = 0
        prompt = self.make_prompt(
            conversation_history=conversation_history,
            conversation_history_id=conversation_history_id,
            conversation_history_system_message=conversation_history_system_message,
        )
        response = await self._call_model(prompt)
        self._post_process_turn(prompt=prompt, response=response)
        return prompt, response

    async def _run_new_turn(
        self,
        *,
        previous_response: AIResponse[Result] | AIResponse,
        new_messages: list[ConversationAIMessage],
    ) -> tuple[AIPrompt[Result] | AIPrompt, AIResponse[Result] | AIResponse]:
        """Run a new turn of the AI interface.

        This method is used to run a new turn of the AI interface.

        Args:
            previous_response: The previous response.
            new_messages: The new messages.

        Returns:
            The prompt and response for the new turn.
        """
        prompt = self.make_prompt(
            conversation_history=self.conversation_history,
            conversation_history_id=self.conversation_history_id,
            conversation_history_system_message=self.system_message,
            previous_response=previous_response,
            new_messages=new_messages,
        )
        response = await self._call_model(prompt)
        self._post_process_turn(prompt=prompt, response=response)
        return prompt, response

    async def _call_model(
        self, prompt: AIPrompt[Result] | AIPrompt
    ) -> AIResponse[Result] | AIResponse:
        """Call the model.

        This method is used to call the model. It is used to avoid code
        duplication between the `_run_first_turn` and the `_run_new_turn`
        methods.

        Args:
            prompt: The prompt to call the model with.

        Returns:
            The response from the model.
        """
        self.model.respawn_client()
        prompt_callback, response_callback_maybe_stream = (
            self.generate_prompt_response_callbacks(
                response_callback_expects_chunks=self.stream,
            )
        )
        self.model.respawn_client()
        if self.stream:
            response = await self.model.acall_stream(
                prompt=prompt,
                prompt_log_callback=prompt_callback,
                response_log_callback_stream=response_callback_maybe_stream,
            )
        else:
            response = await self.model.acall(
                prompt=prompt,
                prompt_log_callback=prompt_callback,
                response_log_callback=response_callback_maybe_stream,
            )

        if response.all_text:
            logger.info("Message received: %s", response.all_text)
        if response.code_snippets:
            logger.info("Code snippets: %s", response.code_snippets)
        if response.tool_calls:
            logger.info(
                "Tool calls: %s, ".join(
                    f"{tool_call.name}: {tool_call.arguments_as_str}"
                    for tool_call in response.tool_calls
                ),
            )
        return response

    def _post_process_turn(
        self,
        *,
        prompt: AIPrompt[Result] | AIPrompt,
        response: AIResponse[Result] | AIResponse,
    ) -> None:
        """Post-process the turn.

        Args:
            prompt: The prompt for the turn.
            response: The response for the turn.
        """
        self.turn_count += 1
        self.system_message = prompt.system_message
        self.conversation_history.append(response.message_received)
        self.conversation_history_id = response.uid
        self.prompt_history.append(prompt)
        self.response_history.append(response)
        self.cost += response.cost
        if self.run_writer:
            self.run_writer.write(
                data=response.to_markdown(),
                file_name=f"{self.interface_name}_{self.turn_count}.md",
                output_type=OutputType.LOG,
            )

    ############################################################################
    # CONVENIENCE METHODS
    ############################################################################

    def generate_prompt_response_callbacks(
        self,
        *,
        response_callback_expects_chunks: bool = False,
    ) -> tuple[Callable[[str], None], Callable[[str], None]]:
        """Generate the callbacks for the prompt and response.

        Args:
            response_callback_expects_chunks: Whether the response callback
                expects chunks.

        Returns:
            (Callable[[str], None]): The callback for the prompt.
            (Callable[[str], None]): The callback for the response. If
                `response_callback_expects_chunks` is `True`, the callback
                will receive chunks of the response. Otherwise, it will receive
                the final response.
        """

        def prompt_callback(raw_json_prompt: str) -> None:
            if self.run_writer:
                self.run_writer.write(
                    data=json.dumps(json.loads(raw_json_prompt), indent=2),
                    file_name=(
                        f"{self.interface_name}_{self.turn_count}_prompt.json"
                    ),
                    output_type=OutputType.DEBUG,
                )

        def response_callback(raw_json_response: str) -> None:
            ext = "jsonl" if response_callback_expects_chunks else "json"
            if self.run_writer:
                self.run_writer.write(
                    data=raw_json_response + "\n",
                    file_name=(
                        f"{self.interface_name}_{self.turn_count}_response.{ext}"
                    ),
                    output_type=OutputType.DEBUG,
                    append=response_callback_expects_chunks,
                )

        return prompt_callback, response_callback

    ############################################################################
    # PROPERTIES
    ############################################################################

    @property
    def latest_prompt(self) -> AIPrompt[Result] | AIPrompt | None:
        """The latest prompt."""
        return self.prompt_history[-1] if self.prompt_history else None

    @property
    def latest_response(self) -> AIResponse[Result] | AIResponse | None:
        """The latest response."""
        return self.response_history[-1] if self.response_history else None


class PlainAIInterface(SimpleBaseAIInterface[Result]):
    """An AI interface designed for very simple interactions."""

    interface_name: str = "plain"

    user_prompt: str
    """The user prompt for the AI interface."""

    system_prompt: str | None = None
    """The system prompt for the AI interface."""

    output_schema: type[Result] | None = None
    """The output schema for the AI interface."""

    def __init__(
        self,
        *,
        user_prompt: str,
        system_prompt: str | None = None,
        output_schema: type[Result] | None = None,
        task_config: ConsolidatedTaskConfig | None = None,
        run_writer: FileWriter | None = None,
        model_config: ModelConfig | ModelConfigTD | None = None,
        model_type: ModelType | None = None,
        interface_name: str | None = None,
        max_turns: int | None = None,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI interface.

        Args:
            user_prompt: The user prompt for the AI interface.
            system_prompt: The system prompt for the AI interface.
            output_schema: The output schema for the AI interface.
            task_config: The task configuration for the AI interface.
            run_writer: The writer used to log run information.
            model_config: The configuration for the model.
            model_type: The type of model to use for the AI interface. If
                `None`, we will attempt to retrieve it from a class attribute.
            interface_name: The name of the AI interface. Will otherwise be
                the snake case of the class name.
            max_turns: The maximum number of turns the AI interface can take.
                Defaults to 1, but can be overridden by the subclass or the
                user in the constructor.
            kwargs: Additional parameters for the AI interface.
        """
        super().__init__(
            task_config=task_config,
            run_writer=run_writer,
            model_config=model_config,
            model_type=model_type,
            interface_name=interface_name,
            max_turns=max_turns,
            **kwargs,
        )
        self.user_prompt = user_prompt
        self.system_prompt = system_prompt
        self.output_schema = output_schema

    @override
    def make_prompt(
        self,
        *,
        conversation_history: Collection[ConversationAIMessage] = (),
        conversation_history_id: str | None = None,
        conversation_history_system_message: SystemAIMessage | None = None,
        previous_response: AIResponse[Result] | AIResponse | None = None,
        new_messages: list[ConversationAIMessage] | None = None,
    ) -> AIPrompt | AIPrompt[Result]:
        return AIPrompt(
            system=self.system_prompt,
            user=self.user_prompt,
            output_schema=self.output_schema,
        )


class BaseAIInterface(SimpleBaseAIInterface[Result], ABC):
    """Base class for AI interfaces that are linked to tasks or runtimes."""

    ############################################################################
    # TASK AND RUNTIME ATTRIBUTES
    ############################################################################

    runtime: Runtime
    """The runtime state of the agent."""

    task_definition: TaskDefinition
    """The task definition of the agent."""

    task_config: ConsolidatedTaskConfig
    """The task configuration of the agent."""

    ############################################################################
    # COMPUTER USE MODE ATTRIBUTES
    ############################################################################

    computer_use_mode: bool
    """Whether the AI interface uses computer use actions.

    If this is `True`, the interface will do the following:

    * It will only show the tool calls that are compatible with the computer-use
      action.
    * It will use a computer use model (`openai:computer-use-preview` for now).
    * It will strive to keep the reasoning traces and pass it back to the
      conversation.
    """

    only_keep_one_computer_use_environment: bool
    """Whether to only keep one computer use environment.

    If this is `True`, the interface will only keep one computer use
    environment at a time. This means that, if for example, multiple browsers
    are open, the interface will only use the one that was created last.
    """

    ############################################################################
    # INITIALIZATION
    ############################################################################

    def __init__(
        self,
        *,
        runtime: Runtime,
        task_definition: TaskDefinition,
        task_config: ConsolidatedTaskConfig,
        run_writer: FileWriter | None = None,
        model_config: ModelConfig | ModelConfigTD | None = None,
        model_type: ModelType | None = None,
        computer_use_mode: bool | None = None,
        only_keep_one_computer_use_environment: bool | None = None,
        interface_name: str | None = None,
        max_turns: int | None = None,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI interface.

        Args:
            runtime: The runtime state of the agent.
            task_definition: The task definition of the agent.
            task_config: The task configuration of the agent.
            run_writer: The writer used to log run information. If `None`,
                no logging will be done.
            model_config: The configuration for the model.
            model_type: The type of model to use for the AI interface. If
                `None`, we will attempt to retrieve it from a class attribute.
            computer_use_mode: Whether to use computer use mode. Defaults to
                `False`, unless a subclass overrides this.
            only_keep_one_computer_use_environment: Whether to only keep one
                computer use environment. Defaults to `True`, unless a subclass
                overrides this.
            interface_name: The name of the AI interface. Will otherwise be
                the snake case of the class name.
            max_turns: The maximum number of turns the AI interface can take.
                Defaults to 1, but can be overridden by the subclass or the
                user in the constructor.
            kwargs: Additional parameters for the AI interface.
        """
        super().__init__(
            task_config=task_config,
            run_writer=run_writer,
            model_config=model_config,
            model_type=model_type,
            interface_name=interface_name,
            max_turns=max_turns,
            **kwargs,
        )
        self.runtime = runtime
        self.task_definition = task_definition
        self.task_config = task_config
        self.computer_use_mode = (
            computer_use_mode
            if computer_use_mode is not None
            else getattr(self, "computer_use_mode", False)
        )
        self.only_keep_one_computer_use_environment = (
            only_keep_one_computer_use_environment
            if only_keep_one_computer_use_environment is not None
            else getattr(self, "only_keep_one_computer_use_environment", True)
        )

    ############################################################################
    # OVERLOADING
    ############################################################################

    @override
    def run(
        self,
        *,
        conversation_history: Collection[ConversationAIMessage] = (),
        conversation_history_id: str | None = None,
        conversation_history_system_message: SystemAIMessage | None = None,
    ) -> AIInterfacePayload[Result]:
        """Run the AI interface.

        Args:
            conversation_history: The conversation history.
            conversation_history_id: The conversation history ID.
            conversation_history_system_message: The conversation history's
                system message.

        Returns:
            The payload of the run.
        """
        return run_async(
            self.arun(
                conversation_history=conversation_history,
                conversation_history_id=conversation_history_id,
                conversation_history_system_message=conversation_history_system_message,
            ),
        )

    @override
    async def arun(
        self,
        conversation_history: Collection[ConversationAIMessage] = (),
        conversation_history_id: str | None = None,
        conversation_history_system_message: SystemAIMessage | None = None,
    ) -> AIInterfacePayload[Result]:
        """Run the AI interface.

        Args:
            conversation_history: The conversation history.
            conversation_history_id: The conversation history ID.
            conversation_history_system_message: The conversation history's
                system message.

        Returns:
            The payload of the run.
        """
        simple_payload = await super().arun(
            conversation_history=conversation_history,
            conversation_history_id=conversation_history_id,
            conversation_history_system_message=conversation_history_system_message,
        )
        return AIInterfacePayload[Result](
            cost=simple_payload.cost,
            finish_reason=simple_payload.finish_reason,
            result=simple_payload.result,
            response=simple_payload.response,
            state=self.runtime.state,
        )

    ############################################################################
    # CONVENIENCE TOOL METHODS
    # These are used to create the tool specifications.
    ############################################################################

    def get_tool_specifications(
        self, *, computer_use_mode: bool | None = None
    ) -> list[AIToolSpecification]:
        """Get the tool specifications for the agent.

        The tool specifications are extracted from the available actions in
        the runtime.

        Note that if `computer_use_mode` is `True`, the tool specifications
        skip actions that conflict with the computer use mode, such as
        browser actions.

        Args:
            computer_use_mode: Whether to include the computer use actions.
                If `None`, the computer use mode will be determined by the
                [`computer_use_mode`
                ][conatus.agents.ai_interfaces.base.BaseAIInterface.computer_use_mode]
                attribute of the AI interface. If this set to `True`, we will
                skip actions that are not compatible with the computer use mode
                (e.g. browser actions).

        Returns:
            A list of tool specifications.
        """
        if computer_use_mode is None:
            computer_use_mode = self.computer_use_mode
        return self.runtime.get_tool_specifications(
            computer_use_mode=computer_use_mode
        )

    ############################################################################
    # OTHER CONVENIENCE METHODS
    ############################################################################

    def filter_modified_variables(
        self,
        new_messages: list[ConversationAIMessage] | None = None,
    ) -> list[str]:
        """From a list of messages, extract the names of the modified variables.

        Args:
            new_messages: The new messages.

        Returns:
            The names of the modified variables.
        """
        # We leave this here to offer the option to subclass this method
        # and use the `self` argument.
        _ = self
        modified_variables: list[str] = []
        if new_messages is None:
            return modified_variables
        for message in new_messages:
            if isinstance(message, ToolResponseAIMessage):
                modified_variables.extend(message.modified_variables or [])
        return modified_variables

    ############################################################################
    # CONVENIENCE XML METHODS
    # These are used to assemble a prompt.
    ############################################################################

    def get_docstrings_for_all_actions_xml(
        self,
        *,
        computer_use_mode: bool | None = None,
    ) -> str:
        """Get the docstrings for the actions in XML format.

        You should retrieve something of the like:

        ```plaintext
        <actions>
        Here all the actions that can be used to perform the task.

        [... More instructions ...]

        Name: 'print_hello'

        Description
        -----------
        Print hello.

        Parameters
        ----------
        user_name : str
            The name of the user to print hello to.

        [... More actions ...]
        </actions>
        ```

        Args:
            computer_use_mode: Whether to include the computer use actions.
                If `None`, the computer use mode will be determined by the
                [`computer_use_mode`
                ][conatus.agents.ai_interfaces.base.BaseAIInterface.computer_use_mode]
                attribute of the AI interface.

        Returns:
            The docstrings for the actions.
        """
        if computer_use_mode is None:
            computer_use_mode = self.computer_use_mode
        docstrings = "\n\n".join(
            action.get_docstring(include_name=True)
            for action in self.task_definition.actions.values()
            if not (action.hide_if_computer_use_mode and computer_use_mode)
        )
        return (
            "<actions>\n"
            + TASK_DEFINITION_ACTIONS_EXPLANATION
            + f"{docstrings}\n</actions>"
        )

    def get_task_inputs_xml(self) -> str:
        """Get the task definition inputs in XML format.

        Note that this is not the inputs of the task, but the expected
        inputs of the task. In other words, we're not displaying the actual
        inputs of the task, but the inputs that the task expects. The actual
        inputs should be displayed in the `variables` section.

        You should retrieve something of the like:

        ```plaintext
        <task_inputs>
        * 'user_name' of type '<class 'str'>' (The name of the user)
        [... More inputs ...]
        </task_inputs>
        ```

        Returns:
            The task inputs in XML format.
        """
        return (
            "<task_inputs>\n"
            + "\n".join(
                f"* '{name}' of type "
                f"'{process_typehint(type_hint, return_type='str')}'"
                f" ({description})"
                for name, (
                    type_hint,
                    _,
                    _,
                    description,
                ) in self.task_definition.inputs_with_positions.items()
            )
            + "\n</task_inputs>"
        )

    @overload
    def get_starting_variables_xml(
        self,
        *,
        include_images: Literal[False] = False,
    ) -> str: ...

    @overload
    def get_starting_variables_xml(
        self,
        *,
        include_images: Literal[True],
    ) -> list[UserAIMessageContentPart]: ...

    def get_starting_variables_xml(
        self,
        *,
        include_images: bool = False,
    ) -> str | list[UserAIMessageContentPart]:
        """Get the task definition inputs in XML format.

        Note that unlike [`get_task_inputs_xml`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.get_task_inputs_xml]
        this method will also include the starting variables in the
        representation.

        Returns:
            The task inputs in XML format.
        """
        starting_variables = self.runtime.state.starting_variables
        return self._generate_variables_xml(
            include_images=include_images,
            include_variables=list(starting_variables.values()),
            tag_name="user_inputs",
            get_earliest_value=True,
        )

    def get_task_outputs_xml(self) -> str:
        """Get the task definition outputs in XML format.

        You should retrieve something of the like:

        ```plaintext
        <task_outputs>
        * 'result' of type '<class 'str'>' (The result of the task)
        </task_outputs>
        ```

        Returns:
            The outputs for the task.
        """
        return (
            "<task_outputs>\n"
            + "\n".join(
                f"* '{name}' of type "
                f"'{process_typehint(type_hint, return_type='str')}'"
                f" ({description})"
                for name, (
                    type_hint,
                    description,
                ) in self.task_definition.outputs_with_positions.items()
            )
            + "\n</task_outputs>"
        )

    def get_task_description_xml(self) -> str:
        """Get the task description in XML format.

        You should retrieve something of the like:

        ```plaintext
        <task_description>
        This is the original task definition, as passed by the user...
        [... More preamble ...]
        Here is the task definition:
        [... Task definition ...]
        </task_description>
        ```

        Returns:
            The task description in XML format.
        """
        return (
            "<task_description>\n"
            + TASK_DEFINITION_PROMPT_EXPLANATION
            + "\n"
            + self.task_definition.user_prompt
            + "\n</task_description>"
        )

    def get_task_definition_xml(self) -> str:
        """Get the task definition in XML format.

        You should retrieve something of the like:

        ```plaintext
        <task_definition>
        <task_description>
        [... Task description ...]
        </task_description>
        <task_inputs>
        [... Task inputs ...]
        </task_inputs>
        <task_outputs>
        [... Task outputs ...]
        </task_outputs>
        </task_definition>
        ```

        Returns:
            The task definition in XML format.
        """
        return (
            "<task_definition>\n"
            + self.get_task_description_xml()
            + "\n"
            + self.get_task_inputs_xml()
            + "\n"
            + self.get_task_outputs_xml()
            + "\n</task_definition>"
        )

    @staticmethod
    def get_one_variable_repr(
        variable: RuntimeVariable, *, get_earliest_value: bool = False
    ) -> str:
        """Get the representation of a variable.

        We only return the text representation of the variable.

        You should retrieve something of the like:

        ```plaintext
        * 'user_name' of type '<class 'str'>'
        repr: 'John Doe'
        ```

        Args:
            variable: The variable to get the representation of.
            get_earliest_value: Whether to get the earliest value of the
                variable.

        Returns:
            The representation of the variable.
        """
        value = (
            variable.value_repr_history[0][1][0]
            if get_earliest_value
            else variable.value_repr[0]
        )
        return (
            f"* '{variable.name}' of type "
            f"'{process_typehint(variable.type_hint, return_type='str')}'\n"
            f"repr: {value}"
        )

    @overload
    def get_all_variables_xml(
        self,
        *,
        include_images: Literal[False] = False,
        exclude_variables: list[RuntimeVariable] | None = None,
    ) -> str: ...

    @overload
    def get_all_variables_xml(
        self,
        *,
        include_images: Literal[True],
        exclude_variables: list[RuntimeVariable] | None = None,
    ) -> list[UserAIMessageContentPart]: ...

    def get_all_variables_xml(
        self,
        *,
        include_images: bool = False,
        exclude_variables: list[RuntimeVariable] | None = None,
    ) -> str | list[UserAIMessageContentPart]:
        """Get the representation of all variables in XML format.

        You should retrieve something of the like:

        ```plaintext
        <variables>
        * 'user_name' of type '<class 'str'>'
        repr: 'John Doe'
        [... More variables ...]
        </variables>
        ```

        Args:
            include_images: Whether to include images in the representation.
                This means that the representation will be a list of
                [`UserAIMessageContentPart`][conatus.models.inputs_outputs.content_parts.UserAIMessageContentPart]
                objects, each containing a text part and an image part.
            exclude_variables: The variables to exclude from the representation.

        Returns:
            The representation of all variables in XML format.
        """
        return self._generate_variables_xml(
            include_images=include_images,
            exclude_variables=exclude_variables,
        )

    @overload
    def get_modified_variables_xml(
        self,
        *,
        modified_variables: list[RuntimeVariable] | list[str],
        include_images: Literal[False] = False,
    ) -> str: ...

    @overload
    def get_modified_variables_xml(
        self,
        *,
        modified_variables: list[RuntimeVariable] | list[str],
        include_images: Literal[True],
    ) -> list[UserAIMessageContentPart]: ...

    def get_modified_variables_xml(
        self,
        *,
        modified_variables: list[RuntimeVariable] | list[str],
        include_images: bool = False,
    ) -> str | list[UserAIMessageContentPart]:
        """Get the modified variables in XML format.

        You should retrieve something of the like:

        ```plaintext
        <modified_variables>
        * 'user_name' of type '<class 'str'>'
        repr: 'John Doe'
        [... More modified variables ...]
        </modified_variables>
        ```

        Args:
            modified_variables: The variables to include in the representation.
            include_images: Whether to include images in the representation.
                This means that the representation will be a list of
                [`UserAIMessageContentPart`][conatus.models.inputs_outputs.content_parts.UserAIMessageContentPart]
                objects, each containing a text part and an image part.

        Returns:
            The modified variables in XML format.
        """
        return self._generate_variables_xml(
            include_images=include_images,
            include_variables=modified_variables,
            tag_name="modified_variables",
        )

    @overload
    def _generate_variables_xml(
        self,
        *,
        include_images: bool = False,
        include_variables: None = None,
        exclude_variables: list[RuntimeVariable] | list[str] | None = None,
        tag_name: str | None = None,
        get_earliest_value: bool = False,
    ) -> str | list[UserAIMessageContentPart]: ...

    @overload
    def _generate_variables_xml(
        self,
        *,
        include_images: bool = False,
        include_variables: list[RuntimeVariable] | list[str],
        exclude_variables: None = None,
        tag_name: str | None = None,
        get_earliest_value: bool = False,
    ) -> str | list[UserAIMessageContentPart]: ...

    def _generate_variables_xml(
        self,
        *,
        include_images: bool = False,
        include_variables: list[RuntimeVariable] | list[str] | None = None,
        exclude_variables: list[RuntimeVariable] | list[str] | None = None,
        tag_name: str | None = None,
        get_earliest_value: bool = False,
    ) -> str | list[UserAIMessageContentPart]:
        """Generate the variables in XML format.

        Args:
            include_images: Whether to include images in the representation.
                This means that the representation will be a list of
                [`UserAIMessageContentPart`][conatus.models.inputs_outputs.content_parts.UserAIMessageContentPart]
                objects, each containing a text part and an image part.
            include_variables: The variables to include in the representation.
            exclude_variables: The variables to exclude from the representation.
            tag_name: The name of the tag to use for the XML representation.
            get_earliest_value: Whether to get the earliest value of the
                variable.

        Returns:
            The representation of all variables in XML format.

        Raises:
            ValueError: If `include_variables` and `exclude_variables` are both
                provided.
        """
        variables = list(self.runtime.variables.values())
        tag_name = tag_name or "variables"

        include_variables_values, exclude_variables_values = (
            self._convert_to_values(include_variables),
            self._convert_to_values(exclude_variables),
        )

        match include_variables_values, exclude_variables_values:
            case None, None:
                filtered_variables = variables
            case None, list():
                filtered_variables = [
                    v for v in variables if v not in exclude_variables_values
                ]
            case list(), None:
                filtered_variables = [
                    v for v in variables if v in include_variables_values
                ]
            case _, _:
                msg = "Cannot include and exclude variables at the same time."
                raise ValueError(msg)

        top_tag = f"<{tag_name}>\n"
        bottom_tag = f"\n</{tag_name}>"

        if not include_images:
            return (
                top_tag
                + "\n".join(
                    BaseAIInterface.get_one_variable_repr(
                        variable, get_earliest_value=get_earliest_value
                    )
                    for variable in filtered_variables
                )
                + bottom_tag
            )

        content_parts: list[UserAIMessageContentPart] = [
            UserAIMessageContentTextPart(text=top_tag),
        ]
        for variable in filtered_variables:
            content_parts.append(
                UserAIMessageContentTextPart(
                    text=BaseAIInterface.get_one_variable_repr(
                        variable, get_earliest_value=get_earliest_value
                    )
                    + "\n"
                )
            )
            image_repr = (
                variable.value_repr_history[0][1][1]
                if get_earliest_value
                else variable.value_repr[1]
            )
            if image_repr:
                content_parts.extend(
                    [
                        UserAIMessageContentTextPart(
                            text="image repr:",
                            linked_to_image=True,
                        ),
                        UserAIMessageContentImagePart(
                            image_data=image_repr,
                            is_base64=True,
                        ),
                        UserAIMessageContentTextPart(
                            text="\n", linked_to_image=True
                        ),
                    ]
                )
        content_parts.append(UserAIMessageContentTextPart(text=bottom_tag))
        return content_parts

    def _convert_to_values(
        self, variables: list[RuntimeVariable] | list[str] | None
    ) -> list[RuntimeVariable] | None:
        """Ensures that a list of variables is a list of RuntimeVariable.

        Args:
            variables: The variables to convert. Either a list of
                [`RuntimeVariable`][conatus.models.runtime.RuntimeVariable] or
                a list of variable names. Or even `None`.

        Returns:
            The list of RuntimeVariable.
        """
        if variables is None:
            return None
        if len(variables) == 0:
            return []
        if isinstance(variables[0], str):
            variables = cast("list[str]", variables)
            return [self.runtime.variables[name] for name in variables]
        return cast("list[RuntimeVariable]", variables)

    def get_steps_so_far_xml(self, *, include_failed: bool = False) -> str:
        """Get the steps so far in XML format.

        You should retrieve something of the like:

        ```plaintext
        <steps_so_far>
        These are the steps that have been executed so far.
        [... More preamble ...]
        Here are the steps so far:
        [... Steps so far ...]
        </steps_so_far>
        ```

        Args:
            include_failed: Whether to include failed steps.

        Returns:
            The steps so far in XML format.
        """
        code = self.runtime.state.code(include_failed=include_failed)
        return (
            "<steps_so_far>\n"
            + STEPS_SO_FAR_EXPLANATION
            + "\n"
            + "```python\n"
            + code
            + "\n```\n"
            + "\n</steps_so_far>"
        )

    def get_last_step_xml(self) -> str:
        """Get the last step in XML format.

        You should retrieve something of the like:

        ```plaintext
        <last_step>
        This is the latest step of the task.
        [... More preamble ...]
        Code
        -----
        [... Code ...]
        Messages
        --------
        stdout: [... stdout ...]
        stderr: [... stderr ...]
        </last_step>
        ```

        Returns:
            The last step in XML format.
        """
        stdout = self.runtime.state.last_step.stdout
        stdout = (
            f"stdout: {stdout}" if stdout else "-- nothing printed to stdout --"
        )

        stderr = self.runtime.state.last_step.stderr
        stderr = (
            f"stderr: {stderr}" if stderr else "-- nothing printed to stderr --"
        )
        return (
            "<last_step>\n"
            + LAST_STEP_EXPLANATION
            + "\n"
            + "Code\n-----\n"
            + "```python\n"
            + (self.runtime.state.last_step.code(include_failed=True) or "")
            + "\n```\n"
            + "\nMessages\n-----"
            + f"\n{stdout}\n{stderr}\n</last_step>"
        )

    @staticmethod
    def custom_xml(text: str, tag: str) -> str:
        """Get the text in XML format.

        If you pass `text="Hello, world!"` and `tag="greeting"`, you should
        retrieve something of the like:

        ```plaintext
        <greeting>
        Hello, world!
        </greeting>
        ```

        Args:
            text: The text to get the XML representation of.
            tag: The tag to use for the XML representation.

        Returns:
            The text in XML format.
        """
        return f"<{tag}>\n{text}\n</{tag}>"
