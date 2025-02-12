"""Abstract base class for AI models.

For now, we're only supporting OpenAI models, but we can add support for other
models in the future.
"""

import os
import sys
from abc import ABC, abstractmethod
from typing import (
    Generic,
    Literal,
    TypeVar,
    overload,
)

from openai.types.chat import ChatCompletion, ChatCompletionMessageParam

from conatus._types import ParamType
from conatus.agents.prompt import AIPrompt, AIPromptWithToolSchemas
from conatus.utils.errors import AIModelAPIKeyMissingError

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (
        TypedDict,  # pyright: ignore[reportUnreachable]
    )

if sys.version_info >= (3, 11):
    from typing import NotRequired
else:  # pragma: no cover
    from typing_extensions import (
        NotRequired,  # pyright: ignore[reportUnreachable]
    )


class ModelDefaults(TypedDict):
    """The default argument values for a given model.

    We're only showing some of the available arguments; if you need more, you
    can always add them after instantiation. Or, even better, you can subclass
    this class and add them there.

    This class is a `TypedDict` so as to properly differentiate between an
    argument set to None and an argument not being present.
    """

    model: str
    """The model to use."""

    max_tokens: NotRequired[int]
    """The maximum number of tokens to generate."""

    stream: NotRequired[bool]
    """Whether to stream the response or not."""

    temperature: NotRequired[float]
    """The temperature for the model."""


C = TypeVar("C")
"""The type variable for the client."""

D = TypeVar("D", bound=ModelDefaults)
"""The type variable for the model defaults."""


class BaseAIModel(ABC):
    """Base class for AI models.

    This class is a wrapper around a client for an AI model. In general, there
    should one instantiation of the class **per model configuration**.
    """

    api_key: str | None
    """The API key for the model."""

    api_key_env_variable: str
    """The environment variable that contains the API key.

    You should set this as a class attribute in the subclass.
    """

    model_defaults: ModelDefaults
    """The default arguments to pass when calling the model."""

    name: str
    """The name of the model."""

    stdout_mode: Literal["normal", "preview", "silent"]
    """The mode to use for the standard output.

    - `'normal'`: Notify the user that we're waiting for a response, and then
        that we're receiving the response.

    - `'preview'`: Preview the response with a fancy output that updates as them
        response is received. Only works if the response is a stream. If
       `preview` is set and the response is not a stream, it will default
        to `'normal'`.

    - `'silent'`: Do not print anything to the standard output.
    """

    use_mock: bool = False
    """Whether to use a mock model or not. (For testing purposes.)"""

    def __init__(
        self,
        model: str,
        *,
        api_key: str | None = None,
        api_key_env_variable: str | None = None,
        stdout_mode: Literal["normal", "preview", "silent"] = "normal",
        use_mock: bool = False,
        **additional_kwargs: ParamType,
    ) -> None:
        """Initialize the model.

        Args:
            model: The model to use.
            api_key: The API key for the model.
            api_key_env_variable: The environment variable that contains the API
            stdout_mode: The mode to use for the standard output.
            use_mock: Whether to use a mock model or not.
            **additional_kwargs: Additional arguments to pass to the model.
        """
        self.name = model
        self.api_key_env_variable = (
            api_key_env_variable or self.api_key_env_variable
        )
        self.api_key = api_key or self.get_api_key()
        self.model_defaults = {"model": model}
        for key, value in additional_kwargs.items():
            self.model_defaults[key] = value  # type: ignore[literal-required]
        self.stdout_mode = stdout_mode
        self.use_mock = use_mock

    @overload
    @abstractmethod
    def call(
        self,
        prompt: AIPrompt | str,
        *,
        include_actions: Literal[False],
        stdout_mode: Literal["normal", "preview", "silent"] = "normal",
        stream: bool | None = None,
        **additional_kwargs: ParamType,
    ) -> tuple[list[ChatCompletionMessageParam], ChatCompletion]: ...

    @overload
    @abstractmethod
    def call(
        self,
        prompt: AIPromptWithToolSchemas,
        *,
        include_actions: Literal[True],
        stdout_mode: Literal["normal", "preview", "silent"] = "normal",
        stream: bool | None = None,
        **additional_kwargs: ParamType,
    ) -> tuple[list[ChatCompletionMessageParam], ChatCompletion]: ...

    @abstractmethod
    def call(
        self,
        prompt: AIPrompt | str,
        *,
        include_actions: bool = False,
        stdout_mode: Literal["normal", "preview", "silent"] = "normal",
        stream: bool | None = None,
        **additional_kwargs: ParamType,
    ) -> tuple[list[ChatCompletionMessageParam], ChatCompletion]:
        """Call the model.

        This assumes that the prompt is already formatted.

        Args:
            prompt: The prompt to send to the OpenAI API. If you pass a string,
                it will be converted to an `AIPrompt` object.
            include_actions: Whether to include tools in the call.
            stdout_mode: The mode to use for the standard output:
                - `'normal'`: Notify the user that we're waiting for a response,
                    and then that we're receiving the response.
                - `'preview'`: Preview the response with a fancy output that
                    updates as the response is received. Only works if the
                    response is a stream. If `preview` is set and the response
                    is not a stream, it will default to `'normal'`.
                - `'silent'`: Do not print anything to the standard output.
            stream: Whether to use the stream API. If `None`, it will be
                determined by `self.openai_arguments`.
            additional_kwargs: Additional keyword arguments to pass to the
                OpenAI API. They will be merged with the default arguments.

        Returns:
            (list[ChatCompletionMessageParam]): The messages sent to the LLM.
            (ChatCompletion): The response from the LLM.
        """
        raise NotImplementedError

    def get_api_key(self) -> str:
        """Get the API key for the model.

        This function should be implemented to retrieve environment variables.

        Returns:
            The API key.

        Raises:
            AIModelAPIKeyMissingError: If the API key is not found in the
                environment variables.
            ValueError: If the API key is not set in the class attribute.
        """
        if self.api_key_env_variable not in os.environ:
            msg = (
                f"You need to set the {self.api_key_env_variable} "
                "environment variable.\n"
            )
            raise AIModelAPIKeyMissingError(msg)
        if getattr(self, "api_key_env_variable", None) is None:
            msg = (
                "You need to set the `api_key_env_variable` class attribute "
                "in the subclass.\n"
            )
            raise ValueError(msg)
        return os.environ[self.api_key_env_variable]


class BaseGenericAIModel(ABC, Generic[C, D]):
    """Base class for AI models."""

    client: C
    """The client for the model."""

    model_defaults: D
    """The default arguments to pass when calling the model."""
