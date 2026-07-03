"""Testing the task, end-to-end."""

import os
from typing import Any, Literal, cast

import pytest

from conatus import action, task
from conatus_core.tasks.base import BaseTask
from conatus_core.tasks.default import Task

# pyright: reportReturnType=false
# ruff: noqa: DOC202

# This is important since the mock response fixture relies on it.
# Under the hood, the OpenAI responses will do the following:
# 1. Call the `get_weather` action with the given location and unit.
# 2. Call the `translate_to_language` action with the weather message, the
#    original language, and the country of origin.
# 3. Return the translated message.


FINAL_MSG = "esta soleado en san francisco y 20 C grados..."


@action
def get_weather(location: str, unit: Literal["c", "f"]) -> str:
    """Get the weather for a given location.

    Args:
        location: The location to get the weather for.
        unit: The unit of the weather.

    Returns:
        (str): The weather for the given location.
    """
    return f"It's sunny in {location} and 20 {unit} degrees"


@action
def translate_to_language(
    text: str, from_language: str, to_language: str
) -> str:
    """Translate a text to a given language.

    Args:
        text: The text to translate.
        from_language: The language of the text.
        to_language: The language to translate the text to.

    Returns:
        (str): The translated text.
    """
    _ = text, from_language, to_language
    return FINAL_MSG


@pytest.fixture
def give_me_the_weather_task() -> BaseTask[str, [str, str, str]]:
    """Fixture to wrap around the task.

    Otherwise, we get bugs.

    Returns:
        The task.
    """

    @task(actions=[get_weather, translate_to_language])
    def give_me_the_weather(  # type: ignore[return]
        location: str, language: str, country_of_origin: str
    ) -> str:
        """The LLM should try to answer in the right language.

        Args:
            location: The location to get the weather for.
            language: The language to answer in.
            country_of_origin: The country of origin to answer in.

        Returns:
            (str): The weather for the given location.
        """
        _ = location, language, country_of_origin  # pragma: no cover

    return give_me_the_weather


@pytest.fixture
def give_me_the_weather_task_with_cls_decorator() -> Task[str, [str, str, str]]:
    """Fixture to wrap around the task.

    Otherwise, we get bugs.

    Returns:
        The task.
    """

    @Task(actions=[get_weather, translate_to_language])
    def give_me_the_weather2(  # type: ignore[return]
        location: str, language: str, country_of_origin: str
    ) -> str:
        """The LLM should try to answer in the right language.

        Args:
            location: The location to get the weather for.
            language: The language to answer in.
            country_of_origin: The country of origin to answer in.

        Returns:
            (str): The weather for the given location.
        """
        _ = location, language, country_of_origin  # pragma: no cover

    return give_me_the_weather2


def test_task_end_to_end(
    give_me_the_weather_task: BaseTask[str, [str, str, str]],
) -> None:
    os.environ["ALWAYS_USE_MOCK"] = "true"
    os.environ["OPENAI_API_KEY"] = "fake"

    res = cast(  # type: ignore[redundant-cast]
        "str",
        give_me_the_weather_task.run(  # type: ignore[call-arg]
            location="San Francisco",  # pyright: ignore[reportCallIssue]
            language="Spanish",
            country_of_origin="USA",
        ),
    )
    assert res == FINAL_MSG

    del os.environ["OPENAI_API_KEY"]


def test_task_end_to_end_works_with__call__(
    give_me_the_weather_task: BaseTask[str, [str, str, str]],
) -> None:
    os.environ["ALWAYS_USE_MOCK"] = "true"
    os.environ["OPENAI_API_KEY"] = "fake"
    res = cast(
        "str",
        give_me_the_weather_task(  # type: ignore[call-overload]
            location="San Francisco",  # pyright: ignore[reportCallIssue]
            language="Spanish",
            country_of_origin="USA",
        ),
    )
    assert res == FINAL_MSG
    del os.environ["OPENAI_API_KEY"]


def test_task_end_to_end_works_with_cls_decorator(
    give_me_the_weather_task_with_cls_decorator: Task[str, [str, str, str]],
) -> None:
    os.environ["ALWAYS_USE_MOCK"] = "true"
    os.environ["OPENAI_API_KEY"] = "fake"
    res = cast(  # type: ignore[redundant-cast]
        "str",
        give_me_the_weather_task_with_cls_decorator.run(  # type: ignore[call-arg]
            location="San Francisco",  # pyright: ignore[reportCallIssue]
            language="Spanish",
            country_of_origin="USA",
        ),
    )
    assert res == FINAL_MSG
    del os.environ["OPENAI_API_KEY"]


def test_task_end_to_end_works_with_cls_decorator_and__call__(
    give_me_the_weather_task_with_cls_decorator: Task[str, [str, str, str]],
) -> None:
    os.environ["ALWAYS_USE_MOCK"] = "true"
    os.environ["OPENAI_API_KEY"] = "fake"
    res = cast(
        "str",
        give_me_the_weather_task_with_cls_decorator(  # type: ignore[call-overload]
            location="San Francisco",  # pyright: ignore[reportCallIssue]
            language="Spanish",
            country_of_origin="USA",
        ),
    )
    assert res == FINAL_MSG
    del os.environ["OPENAI_API_KEY"]


def test_task_end_to_end_no_decorator() -> None:
    os.environ["ALWAYS_USE_MOCK"] = "true"
    os.environ["OPENAI_API_KEY"] = "fake"
    give_me_the_weather = Task(  # type: ignore[var-annotated]
        description="the llm should try to answer in the right language",
        name="give_me_the_weather",
        inputs={"location": str, "language": str, "country_of_origin": str},
        outputs=str,
        actions=[get_weather, translate_to_language],
    )
    res = give_me_the_weather.run(
        location="San Francisco",
        language="Spanish",
        country_of_origin="USA",
    )
    assert res == FINAL_MSG
    del os.environ["OPENAI_API_KEY"]


def test_task_end_to_end_no_decorator_with_list() -> None:
    os.environ["ALWAYS_USE_MOCK"] = "true"
    os.environ["OPENAI_API_KEY"] = "fake"
    give_me_the_weather = Task(  # type: ignore[var-annotated] # pyright: ignore[reportUnknownVariableType]
        description="the llm should try to answer in the right language",
        name="give_me_the_weather",
        inputs={"location": str, "language": str, "country_of_origin": str},
        outputs=[str],
        actions=[get_weather, translate_to_language],
    )
    res = give_me_the_weather.run(  # pyright: ignore[reportUnknownVariableType]
        location="San Francisco",
        language="Spanish",
        country_of_origin="USA",
    )
    assert res == (FINAL_MSG,)
    del os.environ["OPENAI_API_KEY"]


def test_task_end_to_end_no_decorator_with_dict() -> None:
    os.environ["ALWAYS_USE_MOCK"] = "true"
    os.environ["OPENAI_API_KEY"] = "fake"
    # NOTE: We're cheating here a little bit because we stick to what we
    # get from the mock responses, but oh well...

    give_me_the_weather: Task[Any, ...] = Task(  # pyright: ignore[reportExplicitAny]
        description="the llm should try to answer in the right language",
        name="give_me_the_weather",
        inputs={"location": str, "language": str, "country_of_origin": str},
        outputs={"result": str},
        actions=[get_weather, translate_to_language],
    )
    res = give_me_the_weather.run(  # pyright: ignore[reportAny]
        location="San Francisco",
        language="Spanish",
        country_of_origin="USA",
    )
    assert res == {"result": FINAL_MSG}
    del os.environ["OPENAI_API_KEY"]


if __name__ == "__main__":
    test_task_end_to_end()  # type: ignore[call-arg] # pyright: ignore[reportCallIssue]
