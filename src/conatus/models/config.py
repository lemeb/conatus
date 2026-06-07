"""Configuration for models."""

from __future__ import annotations

import sys
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, TypeVar, cast, overload

from conatus_common._types import CTUS_NOT_GIVEN, OptionalArg

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]

TDSpec = TypeVar("TDSpec")
"""Specification type.

This is a [`TypedDict`][typing.TypedDict] that matches the arguments
expected by the provider in the call method.
"""

# TODO(lemeb): Make this more like TaskConfig in terms of hierarchy of values.
# CTUS-67


class ModelConfigTD(TypedDict, total=False):
    """The specification for [`ModelConfig`][conatus.models.config.ModelConfig].

    This is a [`TypedDict`][typing.TypedDict] that matches the arguments
    expected by the provider in the call method.
    """

    api_key: str
    model_name: str
    max_tokens: int
    stdout_mode: Literal["normal", "preview", "silent"]
    temperature: float
    computer_use_mode: bool
    use_mock: bool
    only_pass_new_messages: bool
    previous_messages_id: str
    truncation: Literal["auto", "disabled"]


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

    Another method that might be useful is [`apply_config`
    ][conatus.models.config.ModelConfig.apply_config], which returns
    a new instance of the configuration with the new values applied.

    In both cases, because we use the [`not_given_sentinel`
    ][conatus.models.config.ModelConfig.not_given_sentinel] object to represent
    missing arguments, this method can be used to ensure that only arguments
    that are actually provided are included in the new configuration.
    """

    not_given_sentinel: object = CTUS_NOT_GIVEN
    """The sentinel object to use for missing arguments.

    This is used to represent a missing argument. If we encounter this
    sentinel object, we will not include it in the returned dictionary.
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

    stdout_mode: OptionalArg[Literal["normal", "preview", "silent"]] = (
        CTUS_NOT_GIVEN
    )
    """The mode to use for the standard output.

    - `'normal'`: Notify the user that we're waiting for a response, and then
        that we're receiving the response, displaying the number of chunks
        received so far.

    - `'preview'`: Preview the response with a fancy output that updates as the
        response chunks are received. Only works if the response is a stream. If
       `preview` is set and the response is not a stream, it will default
        to `'normal'`.

    - `'silent'`: Do not print anything to the standard output.

    Note that if we detect that we are running in a non TTY environment, we
    will use a special mode called `'non_tty'`, unless the user asked for
    `'silent'`.
    """

    temperature: OptionalArg[float] = CTUS_NOT_GIVEN
    """The temperature for the model."""

    computer_use_mode: OptionalArg[bool] = CTUS_NOT_GIVEN
    """Whether to use the computer use mode.

    If set to `True`, the model will be configured to use the computer use
    mode.
    """

    use_mock: OptionalArg[bool] = CTUS_NOT_GIVEN
    """Whether to use a mock client or not.

    This is useful for testing purposes.
    """

    only_pass_new_messages: OptionalArg[bool] = CTUS_NOT_GIVEN
    """Whether to only pass new messages to the model.

    If set to `True`, the model will only pass new messages to the model,
    and not the entire history. This is useful for "stateful" APIs, where
    the history is not needed.
    """

    previous_messages_id: OptionalArg[str] = CTUS_NOT_GIVEN
    """The ID of the previous messages.

    This is useful for "stateful" APIs, where the history is not needed.
    This should only be used if `only_pass_new_messages` is `True`.
    """

    truncation: OptionalArg[Literal["auto", "disabled"]] = CTUS_NOT_GIVEN
    """The truncation to use."""

    @overload
    def to_kwargs(
        self,
        specification: None = None,
        not_given_sentinel: object = CTUS_NOT_GIVEN,
        argument_mapping: dict[str, str] | None = None,
    ) -> ModelConfigTD: ...

    @overload
    def to_kwargs(
        self,
        specification: type[TDSpec],
        not_given_sentinel: object = CTUS_NOT_GIVEN,
        argument_mapping: dict[str, str] | None = None,
    ) -> TDSpec: ...

    def to_kwargs(
        self,
        specification: type[TDSpec] | None = None,
        not_given_sentinel: object = CTUS_NOT_GIVEN,
        argument_mapping: dict[str, str] | None = None,
    ) -> ModelConfigTD | TDSpec:
        """Return the configuration as a dictionary.

        You can provide a specification, which is a dictionary that
        matches the arguments expected by the provider. If a specification
        is provided, the method will return a dictionary that matches the
        specification (i.e. with only the keys that are expected by the
        provider).

        You can also provide a `not_given_sentinel`, which is an object
        that is used to represent a missing argument. If we encounter this
        sentinel object, we will not include it in the returned dictionary.

        # Example

        ## Using a specification

        ```python
        from conatus.models.open_ai import OpenAIModel, OpenAIModelCCSpec
        from openai import NOT_GIVEN

        model = OpenAIModel()

        args_to_pass = model.config.to_kwargs(
            specification=OpenAIModelCCSpec,
            not_given_sentinel=NOT_GIVEN,
        )

        assert args_to_pass == {'max_tokens': 4096}

        # And now you can do something like:
        # response = self.client.chat.completions.create(
        #         messages=messages,
        #         **args_to_pass
        #  )
        ```

        ## Using an argument mapping

        ```python
        from conatus.models.open_ai import OpenAIModel, OpenAIModelResponseSpec
        from openai import NOT_GIVEN

        model = OpenAIModel()

        args_to_pass = model.config.to_kwargs(
            specification=OpenAIModelResponseSpec,
            argument_mapping={"max_tokens": "max_output_tokens"},
            not_given_sentinel=NOT_GIVEN,
        )

        assert args_to_pass == {'max_output_tokens': 4096, 'truncation': 'auto'}
        ```

        Args:
            specification: The specification to use. This should be a
                [`TypedDict`][typing.TypedDict]; if it's not, the method will
                throw a `TypeError`. If no specification is provided, the
                method will return all the keys of the configuration.
            not_given_sentinel: The sentinel object to use.
            argument_mapping: A dictionary that maps the keys of the
                configuration to the keys of the provider. The mapping is
                of the form `{original_key: new_key, ...}`.

        Returns:
            The configuration as a dictionary.

        Raises:
            TypeError: If the specification is not a [`TypedDict`
                ][typing.TypedDict].
        """
        keys: list[str]
        not_given_sentinels = {
            CTUS_NOT_GIVEN,
            self.not_given_sentinel,
            not_given_sentinel,
        }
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
            keys = list[str](self.__dict__.keys())

        config_as_dict = dict(self.__dict__.items())
        if argument_mapping is not None:
            for k, v in argument_mapping.items():
                if k in config_as_dict:
                    config_as_dict[v] = config_as_dict[k]
                    del config_as_dict[k]

        return cast(
            "ModelConfigTD | TDSpec",
            {
                k: v
                for k, v in config_as_dict.items()  # pyright: ignore[reportAny]
                if v not in not_given_sentinels and k in keys
            },
        )

    @classmethod
    def from_dict(cls, config: ModelConfigTD) -> Self:
        """Create a new instance from a dictionary.

        Args:
            config: The configuration as a dictionary.

        Returns:
            The new instance.
        """
        return cls(**config)

    @classmethod
    def from_dict_instance_or_none(
        cls, config: Self | ModelConfigTD | None
    ) -> Self:
        """Create a new instance from a dictionary or an instance.

        Args:
            config: The configuration as a dictionary or an instance.

        Returns:
            The new instance.
        """
        if config is None:
            return cls()
        if isinstance(config, Mapping):
            return cls.from_dict(config)
        return config

    @overload
    def apply_config(
        self,
        new_config: Self | ModelConfigTD | None,
        *,
        inplace: Literal[True],
    ) -> None: ...

    @overload
    def apply_config(
        self,
        new_config: Self | ModelConfigTD | None,
        *,
        inplace: Literal[False] = False,
    ) -> Self: ...

    def apply_config(
        self, new_config: Self | ModelConfigTD | None, *, inplace: bool = False
    ) -> Self | None:
        """Copy the configuration and apply new values to it.

        This ensures that you can create a hierarchy of configurations.

        Args:
            new_config: The new configuration.
            inplace: Whether to update the instance in place, or return a new
                copy

        Returns:
            None if the modification happens in place; otherwise, return a new
                instance with the modified configuration
        """
        if new_config is None:
            return self
        if isinstance(new_config, Mapping):
            new_config_as_dict = new_config
        else:
            new_config_as_dict = new_config.to_kwargs()
        if inplace:
            self.__dict__.update(new_config_as_dict)
            return None
        new_config_as_dict = self.to_kwargs() | new_config_as_dict
        return type(self).from_dict(new_config_as_dict)
