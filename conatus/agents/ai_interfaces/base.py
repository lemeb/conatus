"""Base class for AI interfaces."""

from abc import ABC, abstractmethod

from conatus._types import SimpleDict
from conatus.models.base import BaseAIModel
from conatus.models.config import ModelConfig
from conatus.models.messages import AIPrompt, AIResponse
from conatus.runtime.state import RuntimeState
from conatus.tasks.config import ConsolidatedTaskConfig
from conatus.tasks.definition import TaskDefinition

# End of imports


class BaseAIInterface(ABC):
    """Base class for AI interfaces."""

    # MODEL

    model_cls: type[BaseAIModel]
    """The class of the model to use for the AI interface."""

    model: BaseAIModel
    """The model to use for the AI interface."""

    # STATE

    runtime_state: RuntimeState
    """The runtime state of the agent."""

    task_definition: TaskDefinition
    """The task definition of the agent."""

    task_config: ConsolidatedTaskConfig
    """The task configuration of the agent."""

    def __init__(
        self,
        *,
        runtime_state: RuntimeState,
        task_definition: TaskDefinition,
        task_config: ConsolidatedTaskConfig,
        model_config: ModelConfig | SimpleDict | None = None,
    ) -> None:
        """Initialize the AI interface.

        Args:
            model_config: The configuration for the model.
            runtime_state: The runtime state of the agent.
            task_definition: The task definition of the agent.
            task_config: The task configuration of the agent.
        """
        self.model = self.model_cls(config=model_config)
        self.runtime_state = runtime_state
        self.task_definition = task_definition
        self.task_config = task_config

    def make_prompt(self) -> AIPrompt:
        """Make the prompt for the AI interface."""
        raise NotImplementedError

    def process_ai_response(self, raw_response: AIResponse) -> AIResponse:
        """Process the AI response."""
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


# class ExecutionAIInterface(BaseAIInterface):
#     """AI interface for execution."""

#     @override
#     def run(self) -> None:
#         """Run the AI interface."""
