"""Async utilities."""

import asyncio
from collections.abc import Coroutine
from typing import Any, TypeVar

T = TypeVar("T")


def run_async(
    coroutine: Coroutine[Any, Any, T],  # pyright: ignore[reportExplicitAny]
    loop: asyncio.AbstractEventLoop | None = None,
) -> T:
    """Run a coroutine until completion.

    We use this function to reduce boilerplate code when calling async
    functions.

    Since Playwright needs to be run in the same event loop as the one that
    created it, we offer the `loop` parameter to pass the event loop to the
    function.

    Similarly, if we need to create a new event loop, (presumably to create a
    new Playwright instance), that loop **cannot** be closed immediately after
    the coroutine is run, as the Playwright instance stores it into a `_loop`
    attribute, and we need to keep it alive for the duration of the Playwright
    instance's lifetime.

    In general, users that want to make use of this function should
    pass the event loop of the Playwright instance or the Playwright object,
    which, as said above, can generally be accessed via a `_loop` attribute
    available on many Playwright objects.

    Args:
        coroutine: The coroutine to run.
        loop: The event loop to use. This is very useful when running
            Playwright-related code; Playwright needs to be run in the same
            event loop as the one that created it.

    Returns:
        The result of the coroutine.
    """
    try:
        loop = loop or asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
    return loop.run_until_complete(coroutine)
