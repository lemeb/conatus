"""Base class for AI interfaces."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, Literal, cast, overload

from conatus._types import ParamType, SimpleDict
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from conatus.actions.utils.type_hint_handling import process_typehint
from conatus.models.base import BaseAIModel
from conatus.models.config import ModelConfig
from conatus.models.inputs_outputs.content_parts import (
    UserAIMessageContentImagePart,
    UserAIMessageContentPart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, AIToolSpecification
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.retrieval import (
    get_model_from_name,
    get_model_from_provider,
)
from conatus.runtime.runtime import Runtime
from conatus.runtime.variable import RuntimeVariable
from conatus.tasks.config import ConsolidatedTaskConfig
from conatus.tasks.definition import TaskDefinition

if TYPE_CHECKING:
    from conatus.models.names import ProviderName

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

    # MODEL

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

    def retrieve_model(
        self,
        task_config: ConsolidatedTaskConfig,
        model_config: ModelConfig | SimpleDict | None = None,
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
            return preferred_model.copy_with_new_config(model_config)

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

        # If no model class is provided, we use the default model class.
        from conatus.models.open_ai import OpenAIModel

        return OpenAIModel(model_config=model_config)

    def __init__(
        self,
        *,
        runtime: Runtime,
        task_definition: TaskDefinition,
        task_config: ConsolidatedTaskConfig,
        model_config: ModelConfig | SimpleDict | None = None,
        computer_use_mode: bool = False,
        only_keep_one_computer_use_environment: bool = True,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI interface.

        Args:
            runtime: The runtime state of the agent.
            task_definition: The task definition of the agent.
            task_config: The task configuration of the agent.
            model_config: The configuration for the model.
            computer_use_mode: Whether to use computer use mode.
            only_keep_one_computer_use_environment: Whether to only keep one
                computer use environment.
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

    def make_prompt(self) -> AIPrompt:
        """Make the prompt for the AI interface.

        This is not an abstract method, because we want to leave the option
        to not implement this method in subclasses. Nevertheless, if you
        do implement this method, you should return an [`AIPrompt`
        ][conatus.models.inputs_outputs.prompt.AIPrompt] object.
        """
        raise NotImplementedError

    def process_ai_response(self, raw_response: AIResponse) -> AIResponse:
        """Process the AI response.

        This is not an abstract method, because we want to leave the option
        to not implement this method in subclasses. Nevertheless, if you
        do implement this method, you should return an [`AIResponse`
        ][conatus.models.inputs_outputs.response.AIResponse] object.
        """
        _ = self, raw_response
        raise NotImplementedError

    @abstractmethod
    def run(self) -> AIResponse:
        """Run the AI interface.

        The method is tasked to assemble the prompt, call the model, and
        return an AI response that can be processed by the agent.

        Returns:
            The response from the AI interface.
        """
        # The following is an example implementation, but will not work
        # because the `run` method is abstract.
        prompt = self.make_prompt()
        raw_response = (
            self.model.call_stream(prompt)
            if self.task_config.stream
            else self.model.call(prompt)
        )
        return self.process_ai_response(raw_response)

    @abstractmethod
    async def arun(self) -> AIResponse:
        """Run the AI interface asynchronously.

        For more information, see [`BaseAIInterface.run`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.run].

        Returns:
            The response from the AI interface.
        """
        # The following is an example implementation, but will not work
        # because the `arun` method is abstract.
        prompt = self.make_prompt()
        raw_response = (
            await self.model.acall_stream(prompt)
            if self.task_config.stream
            else await self.model.acall(prompt)
        )
        return self.process_ai_response(raw_response)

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
            computer_use_variable: The computer use variable to include in the
                representation. If set to `True`

        Returns:
            The representation of all variables in XML format.
        """
        top_tag = "<variables>\n"
        bottom_tag = "\n</variables>"
        variables = self.runtime.variables.values()
        filtered_variables = (
            (v for v in variables if v not in exclude_variables)
            if exclude_variables is not None
            else variables
        )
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
            + code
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
            + (self.runtime.state.last_step.code(include_failed=True) or "")
            + "\n"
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
                )
            )
        return tool_specifications
