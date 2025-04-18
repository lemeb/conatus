"""Base class for AI interfaces."""

# pyright: reportImportCycles=false
# Fine to have a lot of methods in the `BaseAIInterface` class.
# ruff: noqa: PLR0904
from __future__ import annotations

import json
import sys
from abc import ABC, abstractmethod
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
    ToolResponseAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, AIToolSpecification
from conatus.models.retrieval import (
    get_model_from_name,
    get_model_from_provider,
)
from conatus.utils.logger import logger
from conatus.utils.run_async import run_async

if TYPE_CHECKING:
    from collections.abc import Callable

    from conatus._types import ParamType
    from conatus.models.base import BaseAIModel
    from conatus.models.inputs_outputs.response import AIResponse
    from conatus.models.names import ModelType, ProviderName
    from conatus.runtime.runtime import Runtime
    from conatus.runtime.state import RuntimeState
    from conatus.runtime.variable import RuntimeVariable
    from conatus.tasks.config import ConsolidatedTaskConfig
    from conatus.tasks.definition import TaskDefinition


# TypeVar(..., default=...) is only available in Python 3.13 and later.
if sys.version_info >= (3, 13):
    from typing import TypeVar  # pyright: ignore[reportUnreachable]
else:  # pragma: no cover
    from typing_extensions import TypeVar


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

Result = TypeVar("Result", default=None)


@dataclass
class AIInterfacePayload(Generic[Result]):
    """The payload of a run of an AI interface."""

    state: RuntimeState
    """The state of the runtime."""

    cost: float
    """The cost of the run."""

    finish_reason: AIInterfaceRunFinishReason
    """The reason the run finished."""

    result: Result
    """The result of the run."""


AIInterfaceRunFinishReason = Literal["max_turns", "terminated", "error"]
"""The reason the run finished."""


class BaseAIInterface(ABC, Generic[Result]):
    """Base class for AI interfaces."""

    # RESULT

    result: AIInterfacePayload[Result]
    """The result of the AI interface."""

    # AI MODEL

    model_cls: type[BaseAIModel]
    """The class of the model to use for the AI interface.

    This defaults to [`OpenAIModel`][conatus.models.open_ai.OpenAIModel].
    """

    model: BaseAIModel
    """The model to use for the AI interface."""

    model_type: ModelType | None
    """The type of model to use for the AI interface.

    If `None`, the model type will be inferred from the model class.
    """

    # STATE

    runtime: Runtime
    """The runtime state of the agent."""

    task_definition: TaskDefinition
    """The task definition of the agent."""

    task_config: ConsolidatedTaskConfig
    """The task configuration of the agent."""

    # COMPUTER USE MODE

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

    # LOGGING

    run_writer: FileWriter
    """The writer to use for the AI interface."""

    interface_name: str
    """The name of the AI interface as written in the log files. """

    writes_debug_logs: bool
    """Whether the AI interface writes debug logs.

    If this is `True`, the AI interface will write debug logs to the
    `debug` folder of the run.
    """

    # HISTORY HANDLING

    prompt_history: list[AIPrompt[ParamType] | AIPrompt[Result]]
    """The history of prompts, which can be used to track the conversation."""

    response_history: list[AIResponse]
    """The history of responses, which can be used to track the conversation."""

    run_count: int
    """The number of times the AI interface has been run."""

    ############################################################################
    # INITIALIZATION
    ############################################################################

    def __init__(
        self,
        *,
        runtime: Runtime,
        task_definition: TaskDefinition,
        task_config: ConsolidatedTaskConfig,
        run_writer: FileWriter,
        model_config: ModelConfig | ModelConfigTD | None = None,
        model_type: ModelType | None = None,
        computer_use_mode: bool = False,
        only_keep_one_computer_use_environment: bool = True,
        interface_name: str | None = None,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI interface.

        Args:
            runtime: The runtime state of the agent.
            task_definition: The task definition of the agent.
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
            kwargs: Additional parameters for the AI interface.
        """
        # We put kwargs in the function signature to allow subclasses to
        # define additional parameters as they see fit.
        _ = kwargs
        model_type = model_type or getattr(self, "model_type", None)
        self.model = self.retrieve_model(
            task_config=task_config,
            model_config=model_config,
            model_type=model_type,
        )
        self.runtime = runtime
        self.task_definition = task_definition
        self.task_config = task_config
        self.computer_use_mode = computer_use_mode
        self.only_keep_one_computer_use_environment = (
            only_keep_one_computer_use_environment
        )
        self.run_writer = run_writer
        self.interface_name = (
            interface_name
            or getattr(self, "interface_name", None)
            or to_snake_case(self.__class__.__name__)
        )
        self.prompt_history = []
        self.run_count = 0
        self.model_type = model_type

    def retrieve_model(
        self,
        task_config: ConsolidatedTaskConfig,
        model_config: ModelConfig | ModelConfigTD | None = None,
        model_type: ModelType | None = None,
    ) -> BaseAIModel:
        """Retrieve the model for the AI interface.

        By default, an AI interface will define a [`model_cls`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.model_cls]
        attribute, which should serve as the class of the model to use.

        But a user may want to override this in the [`TaskConfig`
        ][conatus.tasks.config.TaskConfig] object, so that they can
        specify a different model for the AI interface.

        This method is tasked with retrieving the model, using the
        following order of precedence:

        - The model class retrieved from [`task_config.preferred_model`
          ][conatus.tasks.config.TaskConfig.preferred_model].
        - The model class retrieved from [`task_config.preferred_provider`
          ][conatus.tasks.config.TaskConfig.preferred_provider].
        - The model class retrieved from [`self.model_cls`
          ][conatus.agents.ai_interfaces.base.BaseAIInterface.model_cls].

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

        if getattr(self, "model_cls", None):
            return self.model_cls(config=model_config)

        attempt_model_name: str | None = None
        if isinstance(model_config, ModelConfig):
            attempt_model_name = getattr(model_config, "model_name", None)
        elif isinstance(model_config, dict):
            attempt_model_name = model_config.get("model_name")
        if attempt_model_name:
            return get_model_from_name(attempt_model_name, model_config)

        # If no model class is provided, we use the default model class.
        from conatus.models.open_ai import OpenAIModel

        return OpenAIModel(model_config=model_config)

    ############################################################################
    # ABSTRACT METHODS
    ############################################################################

    @abstractmethod
    def make_prompt(
        self,
        *,
        previous_response: AIResponse | None = None,
        new_messages: list[ConversationAIMessage] | None = None,
        previous_messages_id: str | None = None,
    ) -> AIPrompt[Result]:
        """Make the prompt for the AI interface.

        Other classes can transmit three different arguments:

        * `previous_response`: The previous response received from the AI. It
            can be `None` if we are, say, at the beginning of the conversation.
            Note that since the response contains the prompt, we can extract
            the previous messages from the response.
        * `new_messages`: The new messages to append to the prompt. Similarly,
           this can be `None` if we are at the beginning of the conversation.
        * `previous_messages_id`: The ID of the previous messages. This can be
          `None` if we are at the beginning of the conversation, and is only
          supported with stateful AI interfaces.
        """
        ...

    @abstractmethod
    def extract_result(
        self,
        *,
        latest_response: AIResponse,
        latest_prompt: AIPrompt,
        cost: float,
        finish_reason: AIInterfaceRunFinishReason,
    ) -> Result:
        """Extract the result of the AI interface.

        This method will only be called if the AI interface is run until
        completion. We guarantee that you will get a non-`None` value for
        [`latest_response`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.extract_result(latest_response)]
        and [`latest_prompt`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.extract_result(latest_prompt)],
        although they are the same as [`BaseAIInterface.latest_response`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.latest_response]
        and [`BaseAIInterface.latest_prompt`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.latest_prompt].

        You can also rely on the attributes of the class, such as
        [`BaseAIInterface.runtime`][conatus.agents.ai_interfaces.base.BaseAIInterface.runtime]
        and [`BaseAIInterface.task_definition`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.task_definition].

        Args:
            latest_response: The latest response received from the AI.
            latest_prompt: The latest prompt sent to the AI.
            cost: The cost of the run.
            finish_reason: The reason the run finished.

        Returns:
            The processed result.
        """
        _ = self, latest_response, latest_prompt, cost, finish_reason
        return cast("Result", None)

    ############################################################################
    # RUN METHODS
    ############################################################################

    def run(
        self,
        *,
        previous_response: AIResponse | None = None,
        new_messages: list[ConversationAIMessage] | None = None,
        previous_messages_id: str | None = None,
    ) -> AIResponse[Result]:
        """Run the AI interface one time.

        The method is tasked to assemble the prompt, call the model, and
        return an AI response that can be processed by the agent.

        !!! note "Handling previous prompts"
            Note that the `previous_response` argument is optional. If not
            provided, the AI interface will make a new prompt from scratch.

            If you want the [`BaseAIInterface`
            ][conatus.agents.ai_interfaces.base.BaseAIInterface] to use its
            [`response_history`
            ][conatus.agents.ai_interfaces.base.BaseAIInterface.response_history]
            attribute automatically, you should use the [`send_new_messages`
            ][conatus.agents.ai_interfaces.base.BaseAIInterface.send_new_messages]
            method.

        Args:
            previous_response: The previous response.
            new_messages: The new messages to append to the prompt.
            previous_messages_id: The ID of the previous messages.

        Returns:
            The response from the AI interface.
        """
        return run_async(
            self.arun(
                previous_response=previous_response,
                new_messages=new_messages,
                previous_messages_id=previous_messages_id,
            )
        )

    async def arun(
        self,
        previous_response: AIResponse | None = None,
        new_messages: list[ConversationAIMessage] | None = None,
        previous_messages_id: str | None = None,
    ) -> AIResponse[Result]:
        """Run the AI interface asynchronously.

        For more information, see [`BaseAIInterface.run`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.run].

        Args:
            previous_response: The previous response.
            new_messages: The new messages to append to the prompt.
            previous_messages_id: The ID of the previous messages.

        Returns:
            The response from the AI interface.
        """
        stream = self.task_config.stream
        logger.debug("Running interface %s", self.interface_name)
        prompt = self.make_prompt(
            previous_response=previous_response,
            new_messages=new_messages,
            previous_messages_id=previous_messages_id,
        )
        self.prompt_history.append(prompt)
        prompt_callback, response_callback_maybe_stream = (
            self.generate_prompt_response_callbacks(
                response_callback_expects_chunks=stream,
            )
        )
        if stream:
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
        self.run_count += 1
        return response

    def send_new_messages(
        self,
        new_messages: list[ConversationAIMessage],
        previous_messages_id: str | None = None,
    ) -> AIResponse[Result]:
        """Send new messages to the AI interface.

        This method is used to send new messages to the AI interface. It is
        called by the [`BaseAIInterface.run`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.run] method.

        Args:
            new_messages: The new messages to send to the AI interface.
            previous_messages_id: The ID of the previous messages.

        Returns:
            The response from the AI interface.

        Raises:
            ValueError: If no previous prompt is found.
        """
        if not self.latest_prompt:
            msg = "No previous prompt found. Please provide a previous prompt."
            raise ValueError(msg)
        return self.run(
            previous_response=self.latest_response,
            new_messages=new_messages,
            previous_messages_id=previous_messages_id,
        )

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
        * 'user_name' of type '<class 'str'>'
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
                for name, type_hint in self.task_definition.inputs.items()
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
        * 'result' of type '<class 'str'>'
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
                for name, type_hint in self.task_definition.outputs.items()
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
                attribute of the AI interface.

        Returns:
            A list of tool specifications.
        """
        if computer_use_mode is None:
            computer_use_mode = self.computer_use_mode
        action_schemas = self.runtime.get_action_json_schemas(
            computer_use_mode=computer_use_mode
        )
        tool_specifications: list[AIToolSpecification] = []
        actions_dict = self.runtime.actions_dict
        for action_name, action_schema in action_schemas.items():
            tool_specifications.append(
                AIToolSpecification(
                    name=action_name,
                    json_schema_pydantic_model=action_schema,
                    strict_mode=actions_dict[action_name].strict_mode,
                )
            )
        return tool_specifications

    ############################################################################
    # OTHER CONVENIENCE METHODS
    ############################################################################

    def get_run_count(self) -> int:
        """Get the run count.

        Returns:
            The run count.
        """
        return self.run_count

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
            self.run_writer.write(
                data=json.dumps(json.loads(raw_json_prompt), indent=2),
                file_name=(
                    f"{self.interface_name}_{self.get_run_count()}_prompt.json"
                ),
                output_type=OutputType.DEBUG,
            )

        def response_callback(raw_json_response: str) -> None:
            ext = "jsonl" if response_callback_expects_chunks else "json"
            self.run_writer.write(
                data=raw_json_response + "\n",
                file_name=(
                    f"{self.interface_name}_"
                    f"{self.get_run_count()}_response.{ext}"
                ),
                output_type=OutputType.DEBUG,
                append=response_callback_expects_chunks,
            )

        return prompt_callback, response_callback

    ############################################################################
    # PROPERTIES
    ############################################################################

    @property
    def latest_prompt(self) -> AIPrompt[ParamType] | AIPrompt[Result] | None:
        """The latest prompt."""
        return self.prompt_history[-1] if self.prompt_history else None

    @property
    def latest_response(self) -> AIResponse | None:
        """The latest response."""
        return self.response_history[-1] if self.response_history else None
