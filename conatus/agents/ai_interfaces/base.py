"""Base class for AI interfaces."""

# pyright: reportImportCycles=false
# Fine to have a lot of methods in the `BaseAIInterface` class.
# ruff: noqa: PLR0904
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, Literal, LiteralString, cast, overload

from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from conatus.actions.utils.type_hint_handling import process_typehint
from conatus.io.file import FileWriter, OutputType
from conatus.models.config import ModelConfig, ModelConfigTD
from conatus.models.inputs_outputs.content_parts import (
    UserAIMessageContentImagePart,
    UserAIMessageContentPart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AIMessage,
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
    from conatus.models.names import ProviderName
    from conatus.runtime.runtime import Runtime
    from conatus.runtime.variable import RuntimeVariable
    from conatus.tasks.config import ConsolidatedTaskConfig
    from conatus.tasks.definition import TaskDefinition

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


class BaseAIInterface(ABC):
    """Base class for AI interfaces."""

    # AI MODEL

    model_cls: type[BaseAIModel]
    """The class of the model to use for the AI interface.

    This defaults to [`OpenAIModel`][conatus.models.open_ai.OpenAIModel].
    """

    model: BaseAIModel
    """The model to use for the AI interface."""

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

    # HISTORY HANDLING

    stores_history: bool
    """Whether the AI interface stores the history of the conversation.

    If this is `True`, the AI interface will store the history of the
    conversation and append it to the prompt every time [`run`
    ][conatus.agents.ai_interfaces.base.BaseAIInterface.run] is invoked.

    In other words, the AI Interface is **stateful** if this is `True`.
    Otherwise, it is **stateless**.

    In this case, the interface of [`run`
    ][conatus.agents.ai_interfaces.base.BaseAIInterface.run] should accept an
    argument called `new_messages` that is a list of [`AIMessage`
    ][conatus.models.inputs_outputs.messages.AIMessage] objects. These should
    be appended to the history. But if `new_messages` is None, the [`run`
    ][conatus.agents.ai_interfaces.base.BaseAIInterface.run] method should
    re-create a new, original prompt.

    If you write a new custom AI interface, and you omit to mention it in
    the constructor or the class body, it will default to `False`.
    """

    run_count: int
    """The number of times the AI interface has been run.

    This generally means the number of times the [`run`
    ][conatus.agents.ai_interfaces.base.BaseAIInterface.run] method has been
    called. If the history needs to be re-created, we reset this counter.
    """

    history: list[AIMessage] | None
    """Previous messages to prepend to the prompt.

    This is by no means a mandatory attribute, and is only used if the
    AI interface is stateful. (See [`stores_history`
    ][conatus.agents.ai_interfaces.base.BaseAIInterface.stores_history].)
    """

    tool_responses: list[ToolResponseAIMessage] | None
    """Tool responses to append to the prompt.

    This is by no means a mandatory attribute. In general, we try to design
    the conversation and the AI interfaces so that the history of the
    conversation is not needed.
    """

    # LOGGING

    run_writer: FileWriter
    """The writer to use for the AI interface."""

    interface_name: str
    """The name of the AI interface.

    This is used to name the log files that are written by the AI interface.
    """

    writes_debug_logs: bool
    """Whether the AI interface writes debug logs.

    If this is `True`, the AI interface will write debug logs to the
    `debug` folder of the run.
    """

    def retrieve_model(
        self,
        task_config: ConsolidatedTaskConfig,
        model_config: ModelConfig | ModelConfigTD | None = None,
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

    def __init__(  # noqa: PLR0913
        self,
        *,
        runtime: Runtime,
        task_definition: TaskDefinition,
        task_config: ConsolidatedTaskConfig,
        run_writer: FileWriter,
        model_config: ModelConfig | ModelConfigTD | None = None,
        computer_use_mode: bool = False,
        only_keep_one_computer_use_environment: bool = True,
        history: list[AIMessage] | None = None,
        tool_responses: list[ToolResponseAIMessage] | None = None,
        interface_name: str | None = None,
        stores_history: bool | None = None,
        interface_run_count: int = 0,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI interface.

        Args:
            runtime: The runtime state of the agent.
            task_definition: The task definition of the agent.
            task_config: The task configuration of the agent.
            run_writer: The writer used to log run information.
            model_config: The configuration for the model.
            computer_use_mode: Whether to use computer use mode.
            only_keep_one_computer_use_environment: Whether to only keep one
                computer use environment.
            history: Previous messages to prepend to the prompt.
            tool_responses: Tool responses to append to the prompt.
            interface_name: The name of the AI interface.
            stores_history: Whether to store the history of the conversation.
                This will override any default in this class or subclasses.
            interface_run_count: The run count of the AI interface.
                Defaults to 0.
            kwargs: Additional parameters for the AI interface.
        """
        # We put kwargs in the function signature to allow subclasses to
        # define additional parameters as they see fit.
        _ = kwargs
        self.model = self.retrieve_model(
            task_config=task_config, model_config=model_config
        )
        self.runtime = runtime
        self.task_definition = task_definition
        self.task_config = task_config
        self.computer_use_mode = computer_use_mode
        self.only_keep_one_computer_use_environment = (
            only_keep_one_computer_use_environment
        )
        self.tool_responses = tool_responses
        self.run_writer = run_writer
        self.interface_name = (
            interface_name
            or getattr(self, "interface_name", None)
            or "ai_interface"
        )
        # By default, the AI interface does not store the history.
        self.stores_history = (
            stores_history
            if stores_history is not None
            else getattr(self, "stores_history", False)
        )
        self.history = history if self.stores_history else None
        self.run_count = interface_run_count

    @overload
    def make_prompt(
        self,
        *,
        with_history: Literal[False] = False,
        new_messages: None = None,
        previous_response_id: str | None = None,
    ) -> AIPrompt: ...

    @overload
    def make_prompt(
        self,
        *,
        with_history: Literal[True],
        new_messages: list[AIMessage],
        previous_response_id: str | None = None,
    ) -> AIPrompt: ...

    @abstractmethod
    def make_prompt(
        self,
        *,
        with_history: bool = False,
        new_messages: list[AIMessage] | None = None,
        previous_response_id: str | None = None,
    ) -> AIPrompt:
        """Make the prompt for the AI interface.

        There are two cases:

        * If `with_history` is `False`, the prompt should not include the
          history.
        * If `with_history` is `True`, the prompt should include the history,
          and `new_messages` should be ignored.

        The `new_messages` argument should only be used if the AI interface
        is stateless. See [`stores_history`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.stores_history]
        for more information.

        If `previous_response_id` is provided, you should generally refrain
        from using history at all, but only focus on the new messages.
        """
        ...

    def process_ai_response(self, raw_response: AIResponse) -> AIResponse:
        """Process the AI response.

        This is not an abstract method, because we want to leave the option
        to not implement this method in subclasses. Nevertheless, if you
        do implement this method, you should return an [`AIResponse`
        ][conatus.models.inputs_outputs.response.AIResponse] object.
        """
        _ = self, raw_response
        raise NotImplementedError

    def run(
        self,
        *,
        new_messages: list[AIMessage] | None = None,
        previous_response_id: str | None = None,
    ) -> AIResponse:
        """Run the AI interface.

        The method is tasked to assemble the prompt, call the model, and
        return an AI response that can be processed by the agent.

        If the AI interface is stateless, the `new_messages` argument
        should be ignored. See [`stores_history`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.stores_history]
        for more information.

        !!! warning
            If the AI interface is stateful, the `new_messages` argument
            determines whether the history should be appended to the prompt
            or whether the original prompt should be re-created. If you pass
            `None` by accident, the history will be lost.

        Args:
            new_messages: The new messages to append to the prompt.
            previous_response_id: The ID of the last response.

        Returns:
            The response from the AI interface.
        """
        return run_async(
            self.arun(
                new_messages=new_messages,
                previous_response_id=previous_response_id,
            )
        )

    async def arun(
        self,
        new_messages: list[AIMessage] | None = None,
        previous_response_id: str | None = None,
    ) -> AIResponse:
        """Run the AI interface asynchronously.

        For more information, see [`BaseAIInterface.run`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.run].

        Args:
            new_messages: The new messages to append to the prompt.
            previous_response_id: The ID of the last response.

        Returns:
            The response from the AI interface.
        """
        logger.debug("Running interface %s", self.interface_name)
        if new_messages is None:
            logger.debug("Making full prompt...")
            prompt = self.make_prompt()
            if self.stores_history:
                logger.debug("Resetting run count and history")
                self.run_count = 0
                self.history = list(prompt.messages)
        else:
            logger.debug("Making prompt with history...")
            prompt = self.make_prompt(
                with_history=True,
                new_messages=new_messages,
                previous_response_id=previous_response_id,
            )
            self.history = (
                list(prompt.messages)
                if self.history is None
                else [*self.history, *new_messages]
            )
        prompt_callback, response_callback = (
            self.generate_prompt_response_callbacks(
                response_callback_expects_chunks=self.task_config.stream
            )
        )
        raw_response = (
            await self.model.acall_stream(
                prompt,
                prompt_log_callback=prompt_callback,
                response_log_callback_stream=response_callback,
            )
            if self.task_config.stream
            else await self.model.acall(
                prompt,
                prompt_log_callback=prompt_callback,
                response_log_callback=response_callback,
            )
        )
        self.run_writer.write(
            data=raw_response.to_markdown(),
            file_name=(
                f"{self.interface_name}_{self.get_run_count()}_interaction.md"
            ),
            output_type=OutputType.LOG,
        )
        if self.stores_history:
            self.history = self.history or list(prompt.messages)
            self.history.append(raw_response.message_received)

        if raw_response.message_received.all_text:
            logger.info(
                "Message received: %s",
                raw_response.message_received.all_text,
            )
        if raw_response.code_snippets:
            logger.info(
                "Code snippets: %s",
                raw_response.code_snippets,
            )
        if raw_response.tool_calls:
            logger.info(
                "Tool calls: %s",
                ", ".join(
                    f"{tool_call.name}: {tool_call.arguments_as_str}"
                    for tool_call in raw_response.tool_calls
                ),
            )

        self.run_count += 1
        logger.debug("new run count: %s", self.run_count)
        return raw_response
        # You can also use `self.process_ai_response(raw_response)` if you
        # want to process the AI response.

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

    # CONVENIENCE METHODS
    # These are methods that can be used to assemble the prompt.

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
    def get_one_variable_repr(variable: RuntimeVariable) -> str:
        """Get the representation of a variable.

        We only return the text representation of the variable.

        You should retrieve something of the like:

        ```plaintext
        * 'user_name' of type '<class 'str'>'
        repr: 'John Doe'
        ```

        Args:
            variable: The variable to get the representation of.

        Returns:
            The representation of the variable.
        """
        return (
            f"* '{variable.name}' of type "
            f"'{process_typehint(variable.type_hint, return_type='str')}'\n"
            f"repr: {variable.value_repr[0]}"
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
            mode="all",
        )

    @overload
    def get_modified_variables_xml(
        self,
        *,
        modified_variables: list[RuntimeVariable],
        include_images: Literal[False] = False,
    ) -> str: ...

    @overload
    def get_modified_variables_xml(
        self,
        *,
        modified_variables: list[RuntimeVariable],
        include_images: Literal[True],
    ) -> list[UserAIMessageContentPart]: ...

    def get_modified_variables_xml(
        self,
        *,
        modified_variables: list[RuntimeVariable],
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
            modified_variables=modified_variables,
            mode="modified",
        )

    @overload
    def _generate_variables_xml(
        self,
        *,
        include_images: bool = False,
        modified_variables: None = None,
        exclude_variables: list[RuntimeVariable] | None = None,
        mode: Literal["all"],
    ) -> str | list[UserAIMessageContentPart]: ...

    @overload
    def _generate_variables_xml(
        self,
        *,
        include_images: bool = False,
        modified_variables: list[RuntimeVariable],
        exclude_variables: None = None,
        mode: Literal["modified"],
    ) -> str | list[UserAIMessageContentPart]: ...

    def _generate_variables_xml(
        self,
        *,
        mode: Literal["all", "modified"],
        include_images: bool = False,
        modified_variables: list[RuntimeVariable] | None = None,
        exclude_variables: list[RuntimeVariable] | None = None,
    ) -> str | list[UserAIMessageContentPart]:
        """Generate the variables in XML format.

        Args:
            include_images: Whether to include images in the representation.
                This means that the representation will be a list of
                [`UserAIMessageContentPart`][conatus.models.inputs_outputs.content_parts.UserAIMessageContentPart]
                objects, each containing a text part and an image part.
            modified_variables: The variables to include in the representation.
                Note that this will only work if `mode` is `"modified"`.
            exclude_variables: The variables to exclude from the representation.
                Note that this will only work if `mode` is `"all"`.
            mode: The mode to use to generate the representation.

        Returns:
            The representation of all variables in XML format.

        Raises:
            ValueError: If the mode is `"all"` and `modified_variables` is not
                `None`.
            ValueError: If the mode is `"modified"` and `exclude_variables` is
                not `None`.
            ValueError: If the mode is `"modified"` and `modified_variables` is
                `None`.
        """
        if mode == "all" and modified_variables is not None:
            msg = "`modified_variables` must be `None` if `mode` is `'all'`"
            raise ValueError(msg)
        if mode == "modified" and exclude_variables is not None:
            msg = "`exclude_variables` must be `None` if `mode` is `'modified'`"
            raise ValueError(msg)
        if mode == "modified" and modified_variables is None:
            msg = "`modified_variables` must be a list if `'modified'`"
            raise ValueError(msg)

        variables = self.runtime.variables.values()

        if mode == "modified":
            filtered_variables = (
                (v for v in variables if v in modified_variables)
                if modified_variables is not None
                else variables
            )
        else:
            filtered_variables = (
                (v for v in variables if v not in exclude_variables)
                if exclude_variables is not None
                else variables
            )

        tag_name = "variables" if mode == "all" else "modified_variables"
        top_tag = f"<{tag_name}>\n"
        bottom_tag: LiteralString = f"\n</{tag_name}>"

        if not include_images:
            return (
                top_tag
                + "\n".join(
                    BaseAIInterface.get_one_variable_repr(variable)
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
                    text=BaseAIInterface.get_one_variable_repr(variable) + "\n"
                )
            )
            if variable.value_repr[1]:
                content_parts.extend(
                    [
                        UserAIMessageContentTextPart(
                            text="image repr:",
                            linked_to_image=True,
                        ),
                        UserAIMessageContentImagePart(
                            image_data=variable.value_repr[1],
                            is_base64=True,
                        ),
                        UserAIMessageContentTextPart(
                            text="\n", linked_to_image=True
                        ),
                    ]
                )
        content_parts.append(UserAIMessageContentTextPart(text=bottom_tag))
        return content_parts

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

    def get_tool_specifications(
        self,
        *,
        computer_use_mode: bool | None = None,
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
        tool_specifications: list[AIToolSpecification] = []
        available_actions = self.runtime.available_actions
        formatted_compatibility_matrix = (
            self.runtime.format_compatibility_matrix_for_json_schema()
        )
        for a in available_actions:
            if computer_use_mode and a.hide_if_computer_use_mode:
                continue
            a._pydantic_models.json_schema = (  # pyright: ignore[reportPrivateUsage] # noqa: SLF001
                generate_pydantic_json_schema_model(
                    a.function_info,
                    compatible_variables=formatted_compatibility_matrix.get(
                        a.name, {}
                    ),
                    all_variables=list(self.runtime.variables.keys()),
                )
            )
            tool_specifications.append(
                AIToolSpecification(
                    name=a.name,
                    json_schema_pydantic_model=a.json_schema_pydantic_model,
                    strict_mode=a.strict_mode,
                )
            )
        return tool_specifications

    def get_run_count(self) -> int:
        """Get the run count.

        Returns:
            The run count.
        """
        return self.run_count

    def filter_modified_variables(
        self,
        new_messages: list[AIMessage] | None = None,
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
