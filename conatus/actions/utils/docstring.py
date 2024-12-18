"""Docstring utilities.

More information can be found in the documentation about
[`Action` internals](../internals/action.md#parsing-docstrings).

#### Backlinks

Some of the code for these utilities comes from [Pydantic AI](https://github.com/pydantic/pydantic-ai/blob/4060f48dcdeb605d33984217496530f337c9a3db/pydantic_ai/_griffe.py).
"""

import logging
import re
from collections import OrderedDict
from collections.abc import Callable
from contextlib import contextmanager
from inspect import Signature
from logging import Logger, getLogger
from typing import TYPE_CHECKING, Literal, cast

from _griffe.docstrings.models import (
    DocstringParameter,
    DocstringReturn,
    DocstringSection,
    DocstringYield,
)
from _griffe.enumerations import DocstringSectionKind
from _griffe.models import Docstring

from conatus.actions.exceptions import DocstringParsingError
from conatus.actions.utils.function_info_types import (
    FunctionInfoFromDocstring,
    ParamInfoFromDocstring,
    ParamType,
    ReturnInfoFromDocstring,
)
from conatus.actions.utils.type_hint_handling import (
    get_annotation,
    get_default_value,
)

if TYPE_CHECKING:
    from _griffe.models import Object as GriffeObject


logger: Logger = getLogger("conatus")

DocstringStyle = Literal["google", "numpy", "sphinx"]
"""The supported docstring styles."""


def generate_docstring(
    doc: str,
    sig: Signature,
    style: DocstringStyle | None = None,
) -> list[DocstringSection]:
    """Generate a structured representation of the docstring from Griffe.

    Args:
        doc: The docstring to parse.
        sig: The function signature.
        style: The docstring style.

    Returns:
        A structured representation of the docstring as a list of Griffe
            `DocstringSection` objects.
    """
    # NOTE: There are a few workarounds used in this function to deal with
    # the fact that we're tapping into Griffe's internals.

    # from: https://github.com/mkdocstrings/griffe/issues/293
    @contextmanager
    def disable_logging():  # type: ignore[no-untyped-def] # noqa: ANN202
        """Temporarily disable logging."""
        old_level = logging.root.getEffectiveLevel()
        logging.root.setLevel(logging.CRITICAL + 1)
        yield
        logging.root.setLevel(old_level)

    # see https://github.com/mkdocstrings/griffe/issues/293
    parent = cast("GriffeObject", sig)  # pyright: ignore[reportInvalidCast]

    docstring = Docstring(
        doc,
        lineno=1,
        parser=style or infer_docstring_style(doc),
        parent=parent,
    )
    with disable_logging():
        return docstring.parse()


def _handle_parameters(
    parameters: DocstringSection,
) -> OrderedDict[str, ParamInfoFromDocstring]:
    params_dict: OrderedDict[str, ParamInfoFromDocstring] = OrderedDict()
    for param in parameters.value:  # pyright: ignore[reportAny]
        if not (isinstance(param, DocstringParameter)):  # pragma: no cover
            msg = f"Expected a DocstringParameter, got {type(param)}"  # pyright: ignore[reportAny]
            raise DocstringParsingError(msg)
        params_dict[param.name] = ParamInfoFromDocstring(
            raw_type_hint=get_annotation(param),
            description=param.description,
            default_value=get_default_value(param),
        )
    return params_dict


def _handle_returns(
    returns: DocstringSection,
) -> list[ReturnInfoFromDocstring]:
    return_params: list[ReturnInfoFromDocstring] = []
    ry_type = (DocstringReturn, DocstringYield)
    for p in returns.value:  # pyright: ignore[reportAny]
        if not (isinstance(p, ry_type)):  # pragma: no cover
            msg = f"Expected a DocstringReturn, got {type(p)}"  # pyright: ignore[reportAny]
            raise DocstringParsingError(msg)
        logger.debug(
            "Return value annotation: %s, %s",
            p.annotation,
            type(p.annotation),
        )
        if not isinstance(p.annotation, str | None):  # pragma: no cover
            msg = f"Expected a str or None, got {type(p.annotation)}"
            raise DocstringParsingError(msg)
        return_params.append(
            ReturnInfoFromDocstring(
                name=p.name,
                raw_type_hint=p.annotation,
                description=p.description,
            )
        )
    return return_params


def info_from_docstring(
    func: Callable[..., ParamType],
    sig: Signature,
    *,
    style: DocstringStyle | None = None,
) -> FunctionInfoFromDocstring:
    """Extract function and parameter descriptions from a docstring.

    Args:
        func: The function to extract the info from.
        sig: The function signature.
        style: The docstring style.

    Returns:
        A structured representation of the function info extracted from the
        docstring.

    Raises:
        DocstringParsingError: If the docstring could not be parsed.
    """
    doc = func.__doc__
    if doc is None:
        return FunctionInfoFromDocstring(
            description=None, parameters=OrderedDict(), returns=[]
        )
    sections = generate_docstring(doc, sig, style)
    # NOTE: As you can see from above, we're playing a little fast and
    # loose with Griffe's Docstring, since it expects a proper parent to
    # be passed to the Docstring initialization. This means that, internally,
    # Griffe might be confused. As of this writing, in particular, Griffe
    # silently throws an AttributeError in
    # _griffe/expressions.py(1200)get_expression() (commit 2a8078a)
    # because it expects `parent` to have a `module` attribute. This
    # cascades in such a way that what frequently gets returned as an
    # annotation is not of the type `str | Expr | None` as expected, but
    # simply the raw annotation from the signature. Therefore, we have to
    # make unevaluated_type_hint more lenient.

    parameters = next(
        (p for p in sections if p.kind == DocstringSectionKind.parameters), None
    )
    params_dict: OrderedDict[str, ParamInfoFromDocstring] = (
        _handle_parameters(parameters) if parameters else OrderedDict()
    )

    main_desc = ""
    if main := next(
        (p for p in sections if p.kind == DocstringSectionKind.text), None
    ):
        if not (isinstance(main.value, str)):  # pyright: ignore[reportAny] # pragma: no cover
            msg = f"Expected a str, got {type(main.value)}"  # pyright: ignore[reportAny]
            raise DocstringParsingError(msg)
        main_desc = main.value

    returns = next(
        (p for p in sections if p.kind == DocstringSectionKind.returns), None
    )
    return_params = _handle_returns(returns) if returns else []

    return FunctionInfoFromDocstring(
        description=main_desc, parameters=params_dict, returns=return_params
    )


def infer_docstring_style(doc: str) -> DocstringStyle | None:
    """Simplistic docstring style inference.

    The potential styles are Sphinx, Google, and Numpy. The user is
    responsible for handling a None value.

    Args:
        doc: The docstring to infer the style from.

    Returns:
        The inferred docstring style. None if no style was inferred.
    """
    for pattern, replacements, style in _docstring_style_patterns:
        matches = (
            re.search(
                pattern.format(replacement), doc, re.IGNORECASE | re.MULTILINE
            )
            for replacement in replacements
        )
        if any(matches):
            return style
    return None


# See https://github.com/mkdocstrings/griffe/issues/329#issuecomment-2425017804
_docstring_style_patterns: list[tuple[str, list[str], DocstringStyle]] = [
    (
        r"\n[ \t]*:{0}([ \t]+\w+)*:([ \t]+.+)?\n",
        [
            "param",
            "parameter",
            "arg",
            "argument",
            "key",
            "keyword",
            "type",
            "var",
            "ivar",
            "cvar",
            "vartype",
            "returns",
            "return",
            "rtype",
            "raises",
            "raise",
            "except",
            "exception",
        ],
        "sphinx",
    ),
    (
        r"\n[ \t]*{0}:([ \t]+.+)?\n[ \t]+.+",
        [
            "args",
            "arguments",
            "params",
            "parameters",
            "keyword args",
            "keyword arguments",
            "other args",
            "other arguments",
            "other params",
            "other parameters",
            "raises",
            "exceptions",
            "returns",
            "yields",
            "receives",
            "examples",
            "attributes",
            "functions",
            "methods",
            "classes",
            "modules",
            "warns",
            "warnings",
            "info",
            "note",
        ],
        "google",
    ),
    (
        r"\n[ \t]*{0}\n[ \t]*---+\n",
        [
            "deprecated",
            "parameters",
            "other parameters",
            "returns",
            "yields",
            "receives",
            "raises",
            "warns",
            "attributes",
            "functions",
            "methods",
            "classes",
            "modules",
            "warnings",
            "notes",
            "see also",
            "note",
            "examples",
        ],
        "numpy",
    ),
]
