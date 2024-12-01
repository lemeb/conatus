"""Utilities to extract schema information from a function."""

import logging
from collections import OrderedDict
from inspect import Signature, signature
from types import UnionType
from typing import (
    Any,
    Literal,
    Union,  # pyright: ignore[reportDeprecated] (We're not the one using them!)
    get_args,
    get_origin,
)
from typing import Literal as LiteralExt

from conatus.actions.utils._types import (
    AnnotatedPythonTypes,
    FunctionInfo,
    FunctionInfoFromDocstring,
    FunctionInfoFromSignature,
    FunctionType,
    ParamInfo,
    ParamInfoFromDocstring,
    ParamInfoFromSignature,
    ParamKind,
    ParamType,
    ReturnInfo,
    ReturnInfoFromDocstring,
    ReturnInfoFromSignature,
    TypeOfType,
    get_annotation,
    get_default_value,
    get_description_from_typehint,
    get_return_annotation,
)
from conatus.actions.utils.docstring import info_from_docstring

logger = logging.getLogger("conatus")


def generate_execute(
    func: FunctionType,
    *,
    override_type_hint_for_llm: bool,
    desc: str | None = None,
) -> FunctionType:
    """Generate the execute method for the action.

    Args:
        func: The function to be wrapped in the action.
        override_type_hint_for_llm: Whether to override the type hint passed to
            the LLM.
        desc: The description of the action. Defaults to None.

    Returns:
        The execute method for the action.
    """
    _ = extract_function_info(
        func, desc=desc, override_type_hint_for_llm=override_type_hint_for_llm
    )
    # NOTE: Where the type decomposition happens.
    # 1. We decompose the function's signature (type, description)
    # 2. We generate the pydantic model + JSON format
    # 3. We return the function, and I think that's it!
    return func


def info_from_signature(
    sig: Signature,
    *,
    remove_self: bool = False,
) -> FunctionInfoFromSignature:
    """Extract information from a function signature.

    This method extracts the schema of a function, including its
    parameters and return type.

    Args:
        sig: The signature of the function.
        remove_self: Whether to remove the first argument if it's `self`.

    Returns:
        The extracted information, which includes the function's parameters
            and return type.
    """
    params: OrderedDict[str, ParamInfoFromSignature] = OrderedDict()
    for param in sig.parameters.values():
        if remove_self and param.name == "self":
            continue
        kind = ParamKind(param.kind)
        raw_type_hint: TypeOfType = get_annotation(param)
        description = get_description_from_typehint(raw_type_hint)
        default_value = get_default_value(param)  # pyright: ignore[reportAny]
        is_required = (
            default_value == ...
            if kind
            in {
                ParamKind.POSITIONAL_ONLY,
                ParamKind.POSITIONAL_OR_KEYWORD,
                ParamKind.KEYWORD_ONLY,
            }
            else False
        )
        params[param.name] = ParamInfoFromSignature(
            raw_type_hint=raw_type_hint,
            kind=kind,
            description=description,
            default_value=default_value,
            is_required=is_required,
        )
    raw_type_hint = get_return_annotation(sig)
    description = get_description_from_typehint(raw_type_hint)
    return_value = ReturnInfoFromSignature(
        raw_type_hint=raw_type_hint,
        description=description,
    )
    return FunctionInfoFromSignature(
        parameters=params,
        returns=return_value,
    )


def reconcile_description(
    docstring: str | None, desc: str | None
) -> str | None:
    """Reconcile the description extracted from the docstring and the decorator.

    Args:
        docstring: The description extracted from the docstring.
        desc: The description passed in the decorator.

    Returns:
        The reconciled description.
    """
    if desc is not None:
        return desc
    return docstring


# This is a complex function, but it's fine, so we disable the Ruff checks.
def generate_typehint_for_llm(type_hint: ParamType) -> str:  # pyright: ignore[reportAny, reportExplicitAny] # noqa: C901, PLR0911, PLR0912
    """Generate the type hint for the LLM.

    We use a few tricks and rules to make the generated type hint more 'human-
    readable', which here means more likely to be understood by the LLM.

    Args:
        type_hint: The original type hint.

    Returns:
        The type hint for the LLM.
    """
    # Unpack some Annotated values
    type_hint_str: str = ""

    # If the type hint is Annotated, we unpack it
    if get_origin(type_hint) in AnnotatedPythonTypes:  # type: ignore[comparison-overlap] # pyright: ignore[reportAny]
        # new_args, devoid of the first string we find
        # we don't extract the string because it was done elsewhere.
        new_args: list[Any] = []  # pyright: ignore[reportExplicitAny]
        found_first_string = False
        for arg in get_args(type_hint):  # pyright: ignore[reportAny]
            if isinstance(arg, str) and not found_first_string:
                found_first_string = True
            else:
                new_args.append(arg)
        if len(new_args) == 1:
            return generate_typehint_for_llm(new_args[0])
        # If we have multiple arguments in the expression
        type_hint_str = "Annotated["
        for arg in new_args:  # pyright: ignore[reportAny]
            type_hint_str += f"{generate_typehint_for_llm(arg)}, "
        return (
            type_hint_str[:-2] + "]"
            if type_hint_str[-2:] == ", "
            else type_hint_str + "]"
        )

    # If the type hint is a Union, we unpack it
    if get_origin(type_hint) in {Union, UnionType}:  # pyright: ignore[reportAny, reportDeprecated]
        return " | ".join(
            [generate_typehint_for_llm(arg) for arg in get_args(type_hint)]  # pyright: ignore[reportAny]
        )

    # If the type is a Literal, we unpack it but without unpack it recursively
    if get_origin(type_hint) in {Literal, LiteralExt}:  # type: ignore[comparison-overlap] # pyright: ignore[reportAny]
        literal_values = [
            str(arg) if not isinstance(arg, str) else f"'{arg}'"  # pyright: ignore[reportAny]
            for arg in get_args(type_hint)  # pyright: ignore[reportAny]
        ]
        return f"Literal[{', '.join(literal_values)}]"

    # If there otherwise are arguments in the type_hint, we recursively
    # generate the LLM hint
    if len(get_args(type_hint)) > 0:
        type_hint_str = f"{get_origin(type_hint).__name__}["  # pyright: ignore[reportAny]
        type_hint_str += ", ".join(
            [generate_typehint_for_llm(arg) for arg in get_args(type_hint)]  # pyright: ignore[reportAny]
        )
        return type_hint_str + "]"

    if isinstance(type_hint, list | tuple) and len(type_hint) > 0:  # pyright: ignore[reportUnknownArgumentType]
        args_ = [generate_typehint_for_llm(arg) for arg in type_hint]  # pyright: ignore[reportUnknownVariableType]
        return f"[{", ".join(args_)}]"

    type_hint_str = str(type_hint)  # pyright: ignore[reportUnknownArgumentType]

    # If the type hint is a string, we add quotes around
    # NOTE: This is an issue with forwardRefs, which become quoted. I'm sure
    # there's a way to circumvent this, but it's probably a fair amount of
    # effort.
    if isinstance(type_hint, str):
        type_hint_str = f"'{type_hint}'"

    # Unpack types belonging to Typing
    if (
        getattr(type_hint, "__module__", None) == "typing"  # pyright: ignore[reportUnknownArgumentType]
        and "typing." in type_hint_str
    ):
        type_hint_str = type_hint_str.split("typing.")[1]

    # Remove the ugly <class '...'> from the string
    if type_hint_str.startswith("<class '") and type_hint_str.endswith("'>"):
        type_hint_str = str(type_hint)[8:-2]  # pyright: ignore[reportUnknownArgumentType]

    # If the type hint is None, we return "None"
    if type_hint_str == "NoneType":
        return "None"

    # Common other cases
    type_hint_simplifications = {
        "pandas.core.frame.DataFrame": "pandas.DataFrame",
    }
    if type_hint_str in type_hint_simplifications:
        return type_hint_simplifications[type_hint_str]

    return type_hint_str


def reconcile_params(
    params_sig: OrderedDict[str, ParamInfoFromSignature],
    params_doc: OrderedDict[str, ParamInfoFromDocstring],
    *,
    override_type_hint_for_llm: bool,
) -> OrderedDict[str, ParamInfo]:
    """Reconcile the parameters extracted from the signature and docstring.

    Args:
        params_sig: The parameters extracted from the function's signature.
        params_doc: The parameters extracted from the function's docstring.
        override_type_hint_for_llm: Whether to override the type hint passed to
            the LLM.

    Returns:
        The reconciled parameters.
    """
    logger.debug("Starting to reconcile parameters...")
    params: OrderedDict[str, ParamInfo] = OrderedDict()
    for param_name, param_info_sig in params_sig.items():
        param_info_doc: ParamInfoFromDocstring | None
        if param_name not in params_doc:
            logger.warning(
                "Parameter %s was not found in the docstring", param_name
            )
            param_info_doc = None
        else:
            param_info_doc = params_doc[param_name]
        logger.debug("Reconciling %s from signature and docstring", param_name)
        # We take the type hint from the signature. No exception.
        type_hint = param_info_sig.raw_type_hint  # pyright: ignore[reportAny]
        # We allow the user to override the type hint passed to the LLM.
        type_hint_for_llm = (
            generate_typehint_for_llm(param_info_doc.raw_type_hint)
            if override_type_hint_for_llm and param_info_doc
            else generate_typehint_for_llm(param_info_sig.raw_type_hint)  # pyright: ignore[reportAny]
        )
        # We take the description from the signature if it exists.
        # Otherwise, we take it from the docstring.
        description = (
            param_info_sig.description
            or (param_info_doc and param_info_doc.description)
            or None
        )
        default_value = param_info_sig.default_value  # pyright: ignore[reportAny]
        is_required = param_info_sig.is_required
        params[param_name] = ParamInfo(
            type_hint=type_hint,
            type_hint_for_llm=type_hint_for_llm,
            kind=param_info_sig.kind,
            description=description,
            default_value=default_value,
            is_required=is_required,
        )
        logger.debug("Parameters reconciled: \n%s", params[param_name])
    return params


def _flatten_return_info_docstring(
    return_doc: list[ReturnInfoFromDocstring],
) -> list[ReturnInfoFromDocstring]:
    return [
        ReturnInfoFromDocstring(
            raw_type_hint=None,
            description=" ".join(
                filter(None, [info.description for info in return_doc])
            ),
            name=None,
        )
    ]


def _reconcile_one_return(
    return_sig: ReturnInfoFromSignature,
    return_doc: ReturnInfoFromDocstring,
    *,
    override_type_hint_for_llm: bool,
    just_one_return: bool,
    i: int = 0,
) -> ReturnInfo:
    # Type hints: keep the signature
    if just_one_return:
        type_hint = return_sig.raw_type_hint  # pyright: ignore[reportAny]
    else:
        type_hint = get_args(return_sig.raw_type_hint)[i]  # pyright: ignore[reportAny]
    # Type hints for LLM: keep the signature unless overridden
    type_hint_for_llm = (
        str(return_doc.raw_type_hint)
        if override_type_hint_for_llm
        and return_doc.raw_type_hint not in {Any, None}
        else generate_typehint_for_llm(type_hint)
    )
    # Descriptions: signature over docstring
    if just_one_return:
        description = return_sig.description or return_doc.description or None
    else:
        description = return_doc.description or None
    # We can add the name of the return value if it exists in the docstring.
    if return_doc.name:
        description = f"{return_doc.name}: {description}"
    return ReturnInfo(
        type_hint=type_hint,
        type_hint_for_llm=type_hint_for_llm,
        description=description,
    )


def reconcile_return(
    return_sig: ReturnInfoFromSignature,
    return_doc: list[ReturnInfoFromDocstring],
    *,
    override_type_hint_for_llm: bool,
) -> ReturnInfo | list[ReturnInfo]:
    """Reconcile the return value extracted from the signature and docstring.

    Args:
        return_doc: The return value extracted from the docstring.
        return_sig: The return value extracted from the signature.
        override_type_hint_for_llm: Whether to override the type hint passed to
            the LLM.

    Returns:
        The reconciled return value.
    """
    logger.debug("Starting to reconcile return value...")
    if len(return_doc) > 1:
        logger.debug(
            "More than one return detected."
            " Let's see if the docstring mentions a Union..."
        )
        is_tuple = get_origin(return_sig.raw_type_hint) in {tuple, tuple}  # pyright: ignore[reportAny]
        same_length = len(get_args(return_sig.raw_type_hint)) == len(return_doc)  # pyright: ignore[reportAny]
        implied_sig_str = str(return_sig.raw_type_hint)  # pyright: ignore[reportAny]
        implied_doc_str = ", ".join(
            [str(return_info.raw_type_hint) for return_info in return_doc]
        )
        if not is_tuple or not same_length:
            logger.warning(
                "Inconsistent return values: %s in signature, %s in docstring",
                implied_sig_str,
                implied_doc_str,
            )
            logger.warning(
                "We are only relying on the signature "
                "and will concatenate the description in the docstring"
            )
            # Flatten the return info to a list of 1
            return_doc = _flatten_return_info_docstring(return_doc)
        else:
            logger.debug(
                "Consistent return values between the signature"
                "and the docstring: %s vs %s",
                implied_sig_str,
                implied_doc_str,
            )
            j = len(return_doc)
            return_infos: list[ReturnInfo] = [
                _reconcile_one_return(
                    return_sig,
                    return_doc[i],
                    override_type_hint_for_llm=override_type_hint_for_llm,
                    just_one_return=False,
                    i=i,
                )
                for i in range(j)
            ]
            return return_infos
    return _reconcile_one_return(
        return_sig,
        return_doc[0]
        if len(return_doc) > 0
        else ReturnInfoFromDocstring(
            name=None, raw_type_hint=Any, description=None
        ),
        override_type_hint_for_llm=override_type_hint_for_llm,
        just_one_return=True,
    )


def reconcile_info(
    func_info_sig: FunctionInfoFromSignature,
    func_info_doc: FunctionInfoFromDocstring,
    *,
    desc: str | None,
    override_type_hint_for_llm: bool,
) -> FunctionInfo:
    """Reconcile the information extracted from the signature and docstring.

    See the precise logic at the top of this file.

    Args:
        func: The function to extract the schema from.
        func_info_sig: The information extracted from the function's signature.
        func_info_doc: The information extracted from the function's docstring.
        desc: The description of the function as passed in `Action` or `action`.
        override_type_hint_for_llm: Whether to override the type

    Returns:
        The reconciled information, which includes the function's name and
        parameters.
    """
    # Description
    description = reconcile_description(func_info_doc.description, desc)
    # Params
    full_params = reconcile_params(
        func_info_sig.parameters,
        func_info_doc.parameters,
        override_type_hint_for_llm=override_type_hint_for_llm,
    )
    # Return values
    full_returns = reconcile_return(
        func_info_sig.returns,
        func_info_doc.returns,
        override_type_hint_for_llm=override_type_hint_for_llm,
    )
    return FunctionInfo(
        description=description,
        parameters=full_params,
        returns=full_returns,
    )


def extract_function_info(
    func: FunctionType,
    *,
    is_action_function: bool = False,
    override_type_hint_for_llm: bool = False,
    desc: str | None = None,
) -> FunctionInfo:
    """Extract information from a function.

    This method extracts the schema of a function, including its
    parameters and return type.

    Args:
        func: The function to extract the schema from.
        is_action_function: Whether the function is an action function. This
            will tell the schema extractor to remove `self` if it's the first
            argument in the signature.
        override_type_hint_for_llm: Whether to override the type hint passed to
            the LLM.
        desc: The description of the function. Defaults to None.

    Returns:
        The extracted information, which includes the function's name,
        parameters, and a Pydantic model representing the function's
        inputs.
    """
    sig = signature(func)
    func_info_sig = info_from_signature(sig, remove_self=is_action_function)
    func_info_doc = info_from_docstring(func, sig)
    return reconcile_info(
        func_info_sig,
        func_info_doc,
        desc=desc,
        override_type_hint_for_llm=override_type_hint_for_llm,
    )

    # TODO(lemeb): ForwardRefs to avoid circular import don't work.
    # CTUS-36
    #
    # TODO(lemeb): Callables are not checked by Pydantic. This is fine
    # at runtime, but slightly problematic for exposition to the LLM.
    # There should be a way to retrieve these parameters and filter
    # the functions that can be referenced by a LLM.
    # CTUS-37
