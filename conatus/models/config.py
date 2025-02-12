"""Configuration for models."""

import sys
from dataclasses import dataclass
from typing import Literal, TypeVar, cast, overload

from conatus._types import CTUS_NOT_GIVEN, OptionalArg, SimpleDict

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]

TDSpec = TypeVar("TDSpec")
"""Specification type.

This is a [`TypedDict`][typing.TypedDict] that matches the arguments
expected by the provider in the call method.
"""


@dataclass
class ModelConfig:
    """The configuration for a [`BaseAIModel`][conatus.models.base.BaseAIModel].

    We're only showing some of the available arguments; if you need more, you
    can always add them after instantiation. Or, even better, you can subclass
    this class and add them there. See the [`OpenAIModelConfig`
    ][conatus.models.open_ai.OpenAIModelConfig] implementation for an example.

    One method that might be useful is [`to_kwargs`
    ][conatus.models.base.ModelConfig.to_kwargs], which returns a dictionary
    of the configuration. In that method, you can provide a specification,
    which is a [`TypedDict`][typing.TypedDict] that matches some of the
    arguments expected by the provider, as well as a not_given_sentinel,
    which is an object that is used to represent a missing argument. See the
    [`OpenAIModel`][conatus.models.open_ai.OpenAIModel] implementation for
    an example.
    """

    api_key: OptionalArg[str] = CTUS_NOT_GIVEN
    """The API key to use, if any.

    If not provided, the API key will be taken from the environment variable
    specified in the [`api_key_env_variable`
    ][conatus.models.base.BaseAIModel.api_key_env_variable]
    attribute of the model.
    """

    model_name: OptionalArg[str] = CTUS_NOT_GIVEN
    """The name of the model to use."""

    max_tokens: OptionalArg[int] = CTUS_NOT_GIVEN
    """The maximum number of tokens to generate."""

    stream: OptionalArg[bool] = CTUS_NOT_GIVEN
    """Whether to stream the response or not."""

    temperature: OptionalArg[float] = CTUS_NOT_GIVEN
    """The temperature for the model."""

    use_mock: bool = False
    """Whether to use a mock client or not.

    This is useful for testing purposes.
    """

    stdout_mode: Literal["normal", "preview", "silent"] = "normal"
    """The mode to use for the standard output.

    - `'normal'`: Notify the user that we're waiting for a response, and then
        that we're receiving the response.

    - `'preview'`: Preview the response with a fancy output that updates as them
        response is received. Only works if the response is a stream. If
       `preview` is set and the response is not a stream, it will default
        to `'normal'`.

    - `'silent'`: Do not print anything to the standard output.
    """

    @overload
    def to_kwargs(
        self,
        specification: None = None,
        not_given_sentinel: object = CTUS_NOT_GIVEN,
    ) -> SimpleDict: ...

    @overload
    def to_kwargs(
        self,
        specification: type[TDSpec],
        not_given_sentinel: object = CTUS_NOT_GIVEN,
    ) -> TDSpec: ...

    def to_kwargs(
        self,
        specification: type[TDSpec] | None = None,
        not_given_sentinel: object = CTUS_NOT_GIVEN,
    ) -> SimpleDict | TDSpec:
        """Return the configuration as a dictionary.

        The user can provide a specification, which is a dictionary that
        matches the arguments expected by the provider. If the user provides a
        specification, the method will return the configuration as a dictionary.

        The user can also provide a not_given_sentinel, which is an object
        that is used to represent a missing argument. If we encounter this
        sentinel object, we will not include it in the returned dictionary.

        If this confusing to you, look at the [`OpenAIModel`
        ][conatus.models.open_ai.OpenAIModel] implementation.

        This is useful for passing the configuration to the model.

        # Example

        ```python
        from conatus.models.open_ai import OpenAIModel, OpenAIModelCallFuncSpec
        from openai import NOT_GIVEN

        model = OpenAIModel()

        args_to_pass = model.config.to_kwargs(
            specification=OpenAIModelCallFuncSpec,
            not_given_sentinel=NOT_GIVEN,
        )

        assert args_to_pass == {'max_tokens': 4096}

        # And now you can do something like:
        # response = self.client.chat.completions.create(
        #         messages=messages,
        #         **args_to_pass
        #  )
        ```

        Args:
            specification: The specification to use. This should be a
                [`TypedDict`][typing.TypedDict]; if it's not, the method will
                throw a `TypeError`.
            not_given_sentinel: The sentinel object to use.

        Returns:
            The configuration as a dictionary.

        Raises:
            TypeError: If the specification is not a [`TypedDict`
                ][typing.TypedDict].
        """
        keys: list[str]
        # If a specification exists, we assume it's a TypedDict,
        # and extract the optional and required keys.
        if specification is not None:
            optional_keys = getattr(specification, "__optional_keys__", None)
            required_keys = getattr(specification, "__required_keys__", None)
            if optional_keys is None or required_keys is None:
                msg = "The specification must be a TypedDict."
                raise TypeError(msg)
            keys = [
                *(cast("frozenset[str]", required_keys)),
                *(cast("frozenset[str]", optional_keys)),
            ]
        # Otherwise, we just return all the keys.
        else:
            keys = list(self.__dict__.keys())
        return {
            k: cast("str | int | float | bool", v)
            for k, v in self.__dict__.items()  # pyright: ignore[reportAny]
            if v is not not_given_sentinel and k in keys
        }

    @classmethod
    def from_dict(cls, config: SimpleDict) -> Self:
        """Create a new instance from a dictionary.

        Args:
            config: The configuration as a dictionary.

        Returns:
            The new instance.
        """
        return cls(**config)  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
