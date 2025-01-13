"""Testing the `BrowserConfig` class.

We are particularly interested in how well the deserialization works.

We do test aggressively the presence or absence of keys, including with
the recursive function `check_recursively`. Why? Because Pydantic, as
far as we can tell, does not have a way to disable default values on
the fly.

We also test `DeviceConfig` and `Viewport` from `conatus.utils.browser.context`.
"""
# pyright: reportArgumentType=false, reportUnusedCallResult=false

import logging
import sys
from itertools import starmap
from pathlib import Path
from types import GenericAlias
from typing import cast, get_args

import pytest
from pydantic import BaseModel, ValidationError

from conatus._types import ParamType
from conatus.utils.browser.config import (
    DEFAULT_SCALE_F,
    BrowserConfig,
    BrowserConfigDict,
    BrowserContextConfigDict,
)
from conatus.utils.browser.context import (
    DEFAULT_USER_AGENT,
    DEFAULT_VIEWPORT_OBJ,
    DeviceConfig,
    Viewport,
)

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )

logger = logging.getLogger("conatus")


class BrowserCfg(TypedDict):
    headless: bool
    context: dict[str, tuple[int, int] | float | str]


class BrowserCfgFull(TypedDict):
    headless: bool
    writer: dict[str, Path | str]
    context: dict[str, tuple[int, int] | float | str]
    page: dict[str, float | int]
    step: dict[str, bool]


@pytest.fixture
def browser_config_dict() -> BrowserCfg:
    return {
        "headless": True,
        "context": {
            "initial_viewport": (1100, 700),
            "device_scale_factor": 1.0,
            "device_type": "Desktop Chrome HiDPI",
        },
    }


@pytest.fixture
def browser_config_dict_full() -> BrowserCfgFull:
    run_id = "20240523165243"
    return {
        "headless": True,
        "writer": {
            "base_folder": Path.cwd(),
            "run_folder": Path.cwd() / run_id,
            "log_folder": Path.cwd() / run_id / "log",
            "out_folder": Path.cwd() / run_id / "out",
            "run_id": run_id,
        },
        "context": {
            "initial_viewport": (1100, 700),
            "device_scale_factor": 1.0,
            "device_type": "Desktop Chrome HiDPI",
        },
        "page": {
            "hard_timeout": 20000,
            "soft_timeout": 10000,
            "time_delta": 0.5,
            "stability_threshold": 0.99,
        },
        "step": {
            "save_screenshot": True,
            "save_screenshot_b64": True,
            "save_html": True,
        },
    }


@pytest.fixture
def browser_config_missing_key(
    browser_config_dict_full: BrowserCfgFull,
) -> BrowserCfgFull:
    new_d = browser_config_dict_full.copy()
    _ = new_d["context"].pop("device_type")
    return new_d


@pytest.fixture
def browser_config_missing_a_list(
    browser_config_dict_full: BrowserCfgFull,
) -> BrowserCfgFull:
    new_d = browser_config_dict_full.copy()
    _ = new_d["context"]["initial_viewport"] = True
    return new_d


@pytest.fixture
def browser_config_wrong_arg_type(
    browser_config_dict_full: BrowserCfgFull,
) -> BrowserCfgFull:
    new_d = browser_config_dict_full.copy()
    _ = new_d["context"]["device_scale_factor"] = "blah"
    return new_d


@pytest.fixture
def browser_config_wrong_type_in_list(
    browser_config_dict_full: BrowserCfgFull,
) -> BrowserCfgFull:
    new_d = browser_config_dict_full.copy()
    _ = new_d["context"]["initial_viewport"] = ("yup", 700)  # type: ignore[assignment]
    return new_d


def test_config_browser_deserialization(
    browser_config_dict: BrowserConfigDict,
) -> None:
    cfg = BrowserConfig(browser_config_dict)
    assert cfg.headless == browser_config_dict["headless"]
    assert (
        cfg.context.initial_viewport
        == cast("BrowserContextConfigDict", browser_config_dict["context"])[
            "initial_viewport"
        ]
    )
    assert (
        cfg.context.device_scale_factor
        == cast("BrowserContextConfigDict", browser_config_dict["context"])[
            "device_scale_factor"
        ]
    )
    assert (
        cfg.context.device_type
        == cast("BrowserContextConfigDict", browser_config_dict["context"])[
            "device_type"
        ]
    )


def check_recursively(
    d: dict[str, ParamType],
    model: type[BaseModel],
) -> tuple[bool, str]:
    res, s = True, ""
    dict_keys, model_keys = d.keys(), model.__annotations__.keys()
    # Check if the keys are the same
    if dict_keys != model_keys:
        s += f"Mismatched keys: {dict_keys} != {model_keys}"
        return (False, s)
    for k, v in d.items():
        typ = model.__annotations__[k]  # pyright: ignore[reportAny]
        if isinstance(v, dict):
            res_, s_ = check_recursively(
                cast("dict[str, ParamType]", v), cast("type[BaseModel]", typ)
            )
            res &= res_
            s += s_
        elif isinstance(typ, GenericAlias) or typ is list or typ is tuple:
            type_args = get_args(typ)
            if not isinstance(v, list | tuple):
                return (False, s + f"Not a list {k}: {v} != {typ}")
            v = cast("list[ParamType] | tuple[ParamType, ...]", v)
            if len(v) == len(type_args):
                is_compatible = all(
                    starmap(isinstance, zip(v, type_args, strict=True))
                )
                if not is_compatible:
                    return (False, s + f"Wrong type in list {k}: {v} != {typ}")
            else:
                return False, s + f"Length mismatch for key {k}"
        elif not isinstance(v, typ):
            return (False, (s + f"Mismatched value for {k}: {v} != {typ}"))
    return res & True, s


######
# CHECKING KEYS
# Some with recursive check
# Some with just a good old Pydantic check
######


def test_config_browser_missing_key_with_recursive_check(
    browser_config_missing_key: BrowserCfgFull,
) -> None:
    res, s = check_recursively(browser_config_missing_key, BrowserConfig)  # type: ignore[arg-type]
    assert not res
    assert "Mismatched keys" in s


def test_config_browser_missing_key_with_pydantic_check(
    browser_config_missing_key: BrowserCfgFull,
) -> None:
    cfg = BrowserConfig(browser_config_missing_key)  # type: ignore[arg-type]
    assert cfg.context.device_type


def test_config_browser_missing_a_list_with_recursive_check(
    browser_config_missing_a_list: BrowserCfgFull,
) -> None:
    res, s = check_recursively(browser_config_missing_a_list, BrowserConfig)  # type: ignore[arg-type]
    assert not res
    assert "Not a list" in s


def test_config_browser_missing_a_list_with_pydantic_check(
    browser_config_missing_a_list: BrowserCfgFull,
) -> None:
    with pytest.raises(ValidationError):
        BrowserConfig(browser_config_missing_a_list)  # type: ignore[arg-type]


def test_config_browser_wrong_arg_type_with_recursive_check(
    browser_config_wrong_arg_type: BrowserCfgFull,
) -> None:
    res, s = check_recursively(browser_config_wrong_arg_type, BrowserConfig)  # type: ignore[arg-type]
    assert not res
    assert "Mismatched value" in s


def test_config_browser_wrong_arg_type_with_pydantic_check(
    browser_config_wrong_arg_type: BrowserCfgFull,
) -> None:
    with pytest.raises(ValidationError):
        BrowserConfig(browser_config_wrong_arg_type)  # type: ignore[arg-type]


def test_config_browser_wrong_type_in_list_with_recursive_check(
    browser_config_wrong_type_in_list: BrowserCfgFull,
) -> None:
    res, s = check_recursively(browser_config_wrong_type_in_list, BrowserConfig)  # type: ignore[arg-type]
    assert not res
    assert "Wrong type in list" in s


def test_config_browser_wrong_type_in_list_with_pydantic_check(
    browser_config_wrong_type_in_list: BrowserCfgFull,
) -> None:
    with pytest.raises(ValidationError):
        BrowserConfig(browser_config_wrong_type_in_list)  # type: ignore[arg-type]


def test_config_browser_wrong_size_of_list_with_recursive_check(
    browser_config_dict_full: BrowserCfgFull,
) -> None:
    new_d = browser_config_dict_full.copy()
    new_d["context"]["initial_viewport"] = (1100, 700, -1)  # type: ignore[assignment]
    res, s = check_recursively(new_d, BrowserConfig)  # type: ignore[arg-type]
    assert not res
    assert "Length mismatch for key" in s


def test_config_browser_full(
    browser_config_dict_full: BrowserCfgFull,
) -> None:
    res, s = check_recursively(browser_config_dict_full, BrowserConfig)  # type: ignore[arg-type]
    assert res
    assert not s


##########
# TEST VIEWPORT
##########

w, h = 1100, 700


def test_viewport_correct() -> None:
    vp = Viewport(width=w + 200, height=h + 300)
    assert vp.width == w + 200
    assert vp.height == h + 300


def test_empty_viewport() -> None:
    with pytest.raises(ValidationError):
        _ = Viewport()  # type: ignore[call-arg]  # pyright: ignore[reportCallIssue]


def test_viewport_incorrect_height() -> None:
    with pytest.raises(ValidationError):
        Viewport(width=w + 100, height=h * -1)


def test_viewport_incorrect_width() -> None:
    with pytest.raises(ValidationError):
        Viewport(width=50, height=h - 100)


def test_viewport_incorrect_type() -> None:
    with pytest.raises(ValidationError):
        Viewport(width="11x0", height="7x0")  # type: ignore[arg-type]


def test_viewport_incorrect_keys() -> None:
    with pytest.raises(ValidationError):
        Viewport(height=h * 0.5, depth=1)  # type: ignore[call-arg, arg-type]  # pyright: ignore[reportCallIssue]


##########
# TEST DEVICE CONFIG
##########


def test_empty_device_config() -> None:
    device_cfg = DeviceConfig()
    assert device_cfg.viewport == DEFAULT_VIEWPORT_OBJ
    assert device_cfg.device_scale_factor == DEFAULT_SCALE_F
    assert device_cfg.is_mobile is False
    assert device_cfg.has_touch is False
    assert device_cfg.default_browser_type == "chrome"
    assert device_cfg.user_agent == DEFAULT_USER_AGENT


# TODO(lemeb): More writer tests
# What happens with writer overrides (see utils/browser/browser.py:139)
# CTUS-18
