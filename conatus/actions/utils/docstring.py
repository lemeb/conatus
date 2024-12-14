"""Docstring utilities.

## Parsing logic

One core assumption of the `Action` function parser is that what is written
in the function signature (e.g. the type hints) takes at least partial
precedence over what is written in the docstring. If there are conflicts, the
information that is written in the docstring is ignored.

More precisely, the logic goes as follows:

### Parameters

- For each parameter in the function signature, we store the name, as well
  as the annotation and default value if we find any.
- If the parameter has a default value, we will infer that the argument
  is not required.
- If any of the parameters has a type hint of the form `Annotated[<type>,
  *<metadata>]`, we will look in the <metadata> arguments for a simple
  string. If we find one, we will use that as the description for the
  argument. We only use the first string we find.
- In the parameters section of the docstring, we only look for the
  description associated with the name of the parameter. Lines in the
  arguments section that do not have a parameter at the beginning will be
  discarded.
- We will use the type hint mentioned in the docstring if and only if there
  is no type hint for the same argument in the signature. (See below for
  the exception.) We will try to evaluate that type hint to create the `Action`.
- If there is a description for the argument in the docstring in addition to
  a description found in the type hint, we will concatenate the descriptions.

### Function description

- If `@action` is called with an argument called `desc`, we will use that
  description and nothing else. (We assume that this is intentional.)
- If there a docstring description, we will use that.
- If there no docstring description, but there's a one-line comment starting
  with a `#` below the function signature, we will use that.

### Return value

- If there is a return type hint in the function signature, we will use that.
- If the type hint is of the form `Annotated[<type>, *<metadata>]`, we will
  look for a simple string in the <metadata> arguments and use that as the
  description.
- If there is a return value description in the docstring, we will use that. If
  we have already detected a return type hint, we will concatenate the
  description to the type hint.
- If there is no return value description in the docstring, but there is a
  return type hint, we will use that.
- If the return value is a tuple, and Griffe finds multiple descriptions for
  the return value, AND the number of descriptions found by Griffe is equal to
  number of values is equal to the number of values in the tuple, we will use
  each description for each value in the tuple. If the number of descriptions
  is not equal to the number of values in the tuple, we will concatenate all
  of the lines, treating them as a single description.
- We will do this ONLY if the return type is a raw `tuple`. For instance,
  `Annotated[tuple[int, str], *metadata]` will not be treated as a tuple, but
  a single value.

### The `override_type_hint_for_llm` option

There is one exception to this logic. If you have a function whose type hints
become particularly too complicated for a LLM to understand, you can choose
to have the type hints written in the docstring become the type hints that will
be passed to the LLM:

```python
from typing import Dict, List, Union, TypeVar, Generic

T = TypeVar('T')
class Container(Generic[T]): pass

def complicated_function(
    x: Union[Dict[str, List[Container[T]]], Container[List[T]]]
) -> List[T]:
    \"\"\"Process a container of values.

    Args: # noqa: E501
        x (dict[str, list] | list): A simpler description of the input type.

    Returns: # noqa: E501
        list: The processed values.
    \"\"\"
    # Function implementation
    pass
```

In this case, you can import your function with
`@action(override_type_hint_for_llm=True)`. That way, the original type hint
will be preserved for type-checking, but if there's a type hint in the docstring
it will be that one that will be passed to the LLM. You cannot override type
hints per parameter; it will apply to every parameter that has a type hint in
the docstring. It will also apply to the return value.

## Limitations

Griffe parses docstrings in a way that is quite robust. We also do our best to
cross-reference the docstrings with what we can find in the signature.
Nevertheless, there are some limitations to be aware of:

1. The parsing of the `Returns` section generally requires a bit of care if
   the function returns more than one value, or if the function returns a value
   of different possible types. The way that Griffe (and other parsers)
   expect the `Returns` section to be formatted is quite at odds with the way
   type hints are supposed to be written. In general, if you return
   `tuple[int, str]` Griffe will expect you to write a section in two lines.
   But if you return `tuple[int, int] | tuple[str, str]`, then it needs to be
   one line. **This can create subtle bugs if you are not careful.**

2. If your function has both a `Yields` and a `Returns`, we will treat them
   as a Union.

3. The evaluation of type hints from docstrings is fickle. We provide a sort
   of type checking through docstrings, but this should be considered a hack.
   Please provide type hints in the signature instead.

### Backlinks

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
    DocstringYield,
)
from _griffe.enumerations import DocstringSectionKind
from _griffe.models import Docstring

from conatus.actions.utils.custom_types import (
    FunctionInfoFromDocstring,
    ParamInfoFromDocstring,
    ParamType,
    ReturnInfoFromDocstring,
    get_annotation,
    get_default_value,
)
from conatus.actions.utils.errors import DocstringParsingError

if TYPE_CHECKING:
    from _griffe.models import Object as GriffeObject


logger: Logger = getLogger("conatus")

DocstringStyle = Literal["google", "numpy", "sphinx"]


# from: https://github.com/mkdocstrings/griffe/issues/293
@contextmanager
def disable_logging():  # type: ignore[no-untyped-def] # noqa: ANN201
    """Temporarily disable logging."""
    old_level = logging.root.getEffectiveLevel()
    logging.root.setLevel(logging.CRITICAL + 1)
    yield
    logging.root.setLevel(old_level)


def info_from_docstring(  # noqa: C901
    func: Callable[..., ParamType],
    sig: Signature,
    *,
    style: DocstringStyle | None = None,
) -> FunctionInfoFromDocstring:
    """Extract function and parameter descriptions from a docstring.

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

    # see https://github.com/mkdocstrings/griffe/issues/293
    parent = cast("GriffeObject", sig)  # pyright: ignore[reportInvalidCast]

    docstring = Docstring(
        doc,
        lineno=1,
        parser=style or infer_docstring_style(doc),
        parent=parent,
    )
    with disable_logging():
        sections = docstring.parse()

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

    params: OrderedDict[str, ParamInfoFromDocstring] = OrderedDict()
    if parameters := next(
        (p for p in sections if p.kind == DocstringSectionKind.parameters), None
    ):
        for p in parameters.value:  # pyright: ignore[reportAny]
            if not (isinstance(p, DocstringParameter)):  # pragma: no cover
                msg = f"Expected a DocstringParameter, got {type(p)}"  # pyright: ignore[reportAny]
                raise DocstringParsingError(msg)
            annotation = get_annotation(p)
            default_value = get_default_value(p)
            params[p.name] = ParamInfoFromDocstring(
                raw_type_hint=annotation,
                description=p.description,
                default_value=default_value,
            )

    main_desc = ""
    if main := next(
        (p for p in sections if p.kind == DocstringSectionKind.text), None
    ):
        if not (isinstance(main.value, str)):  # pyright: ignore[reportAny] # pragma: no cover
            msg = f"Expected a str, got {type(main.value)}"  # pyright: ignore[reportAny]
            raise DocstringParsingError(msg)
        main_desc = main.value

    return_params: list[ReturnInfoFromDocstring] = []
    if returns := next(
        (
            p
            for p in sections
            if p.kind
            in {DocstringSectionKind.yields, DocstringSectionKind.returns}
        ),
        None,
    ):
        for p in returns.value:  # pyright: ignore[reportAny]
            if not (
                isinstance(p, DocstringReturn | DocstringYield)
            ):  # pragma: no cover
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

    return FunctionInfoFromDocstring(
        description=main_desc, parameters=params, returns=return_params
    )


def infer_docstring_style(doc: str) -> DocstringStyle | None:
    """Simplistic docstring style inference.

    The user is responsible for handling a None value.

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
