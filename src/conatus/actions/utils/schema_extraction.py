"""Utilities to extract schema information from a function."""
# pyright: reportInvalidCast=false, reportDeprecated=false
# We remove all of these Ruff errors because we have to dabble with older
# types for compatibility purposes (Optional, Tuple, Union, etc.)
# ruff: noqa: UP007, UP035, UP006

from collections import OrderedDict
from collections.abc import Callable
from enum import Enum
from inspect import Signature, signature
from types import NoneType
from typing import Any, Optional, Tuple, Union, cast, get_args, get_origin

from pydantic import BaseModel, Field, create_model
from pydantic.fields import FieldInfo

from conatus.actions.utils.docstring import info_from_docstring
from conatus.actions.utils.function_info_types import (
    NO_DESC,
    FunctionInfo,
    FunctionInfoFromDocstring,
    FunctionInfoFromSignature,
    FunctionPydanticModels,
    ParamInfo,
    ParamInfoFromDocstring,
    ParamInfoFromSignature,
    ParamKind,
    ReturnInfo,
    ReturnInfoFromDocstring,
    ReturnInfoFromSignature,
)
from conatus.actions.utils.type_hint_handling import (
    get_annotation,
    get_default_value,
    get_description_from_typehint,
    get_return_annotation,
    is_json_serializable_type,
    process_typehint,
)
from conatus_common._types import FunctionType, ParamType, TypeOfType
from conatus_common.common_types import cfg_all_types
from conatus_common.errors import (
    NoCompatibleVariablesFoundForNonJSONSerializableError,
    PassiveActionCannotReturnError,
)
from conatus_common.logger import logger


def info_from_signature(
    sig: Signature,
    func: FunctionType | None = None,
    *,
    remove_self: bool = False,
) -> FunctionInfoFromSignature:
    """Extract information from a function signature.

    This method extracts the schema of a function, including its
    parameters and return type.

    Args:
        sig: The signature of the function.
        func: The function to extract the schema from. (Optional, and only here
            as fallback for ForwardRefs.)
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
        raw_type_hint: TypeOfType = get_annotation(param, func)
        is_json_serializable, json_serializable_subtype = (
            is_json_serializable_type(raw_type_hint)
        )
        description = get_description_from_typehint(raw_type_hint)
        default_value = get_default_value(param)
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
            is_json_serializable=is_json_serializable,
            json_serializable_subtype=json_serializable_subtype,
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


def reconcile_params(
    params_sig: OrderedDict[str, ParamInfoFromSignature],
    params_doc: OrderedDict[str, ParamInfoFromDocstring],
    *,
    override_type_hint_for_llm: bool,
    fn_name: str,
) -> OrderedDict[str, ParamInfo]:
    """Reconcile the parameters extracted from the signature and docstring.

    Args:
        params_sig: The parameters extracted from the function's signature.
        params_doc: The parameters extracted from the function's docstring.
        override_type_hint_for_llm: Whether to override the type hint passed to
            the LLM.
        fn_name: The name of the function.

    Returns:
        The reconciled parameters.
    """
    logger.debug("Starting to reconcile parameters...")
    params: OrderedDict[str, ParamInfo] = OrderedDict()
    for param_name, param_info_sig in params_sig.items():
        param_info_doc: ParamInfoFromDocstring | None
        if param_name not in params_doc:
            msg = (
                f"{fn_name}: Parameter {param_name} was not "
                "found in the docstring."
            )
            logger.warning(msg)
            param_info_doc = None
        else:
            param_info_doc = params_doc[param_name]
        logger.debug("Reconciling %s from signature and docstring", param_name)
        # We take the type hint from the signature. No exception.
        type_hint = param_info_sig.raw_type_hint
        # We allow the user to override the type hint passed to the LLM.
        type_hint_for_llm = (
            process_typehint(param_info_doc.raw_type_hint, return_type="str")
            if override_type_hint_for_llm and param_info_doc
            else process_typehint(
                param_info_sig.raw_type_hint, return_type="str"
            )
        )
        # We take the description from the signature if it exists.
        # Otherwise, we take it from the docstring.
        description = (
            param_info_sig.description
            or (param_info_doc and param_info_doc.description)
            or None
        )
        default_value = param_info_sig.default_value
        is_required = param_info_sig.is_required
        params[param_name] = ParamInfo(
            type_hint=type_hint,
            type_hint_for_llm=type_hint_for_llm,
            kind=param_info_sig.kind,
            description=description,
            default_value=default_value,
            is_required=is_required,
            is_json_serializable=param_info_sig.is_json_serializable,
            json_serializable_subtype=param_info_sig.json_serializable_subtype,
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
        type_hint = return_sig.raw_type_hint
    else:
        type_hint = get_args(return_sig.raw_type_hint)[i]  # pyright: ignore[reportAny]
    type_hint = cast("ParamType", type_hint)  # type: ignore[redundant-cast]
    # Type hints for LLM: keep the signature unless overridden
    type_hint_for_llm = (
        process_typehint(return_doc.raw_type_hint, return_type="str")
        if override_type_hint_for_llm
        and return_doc.raw_type_hint not in {Any, None}
        else process_typehint(type_hint, return_type="str")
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


def check_docstring_signature_tuple_compatibility(
    return_sig: ReturnInfoFromSignature,
    return_doc: list[ReturnInfoFromDocstring],
) -> bool:
    """Check that a signature and a docstring have same return (tuple) values.

    If the signature of a function indicates that a tuple is returned (which
    means multiple values), we check that the docstring also indicates that
    a tuple is returned, and that the number of values is the same.

    In other words:

    ```python
    def fn() -> tuple[str, str]: ...
    ```

    should correspond to a docstring like this:

    ```
    Returns:
        (str): First value
        (str): Second value
    ```

    If that's the case, we can blend the information contained in both the
    signature and the docstring. Otherwise we can't.

    Args:
        return_sig: The signature of the function.
        return_doc: The docstring of the function.

    Returns:
        Whether the signature and the docstring are compatible.
    """
    if get_origin(return_sig.raw_type_hint) not in {tuple, tuple}:
        return False
    if len(return_doc) <= 1:
        return False

    return len(get_args(return_sig.raw_type_hint)) == len(return_doc)


def reconcile_return(
    return_sig: ReturnInfoFromSignature,
    return_doc: list[ReturnInfoFromDocstring],
    *,
    override_type_hint_for_llm: bool,
    passive: bool = False,
) -> ReturnInfo | list[ReturnInfo]:
    """Reconcile the return value extracted from the signature and docstring.

    Args:
        return_doc: The return value extracted from the docstring.
        return_sig: The return value extracted from the signature.
        override_type_hint_for_llm: Whether to override the type hint passed to
            the LLM.
        passive: Whether the function is passive. For more information, see
            [`Action.passive`][conatus.actions.action.Action.passive].

    Returns:
        The reconciled return value.

    Raises:
        PassiveActionCannotReturnError: If the function is passive and the
            return value is not `None` or `Any`.
    """
    logger.debug("Starting to reconcile return value...")
    is_tuple_in_signature: bool = get_origin(return_sig.raw_type_hint) in {
        tuple,
        tuple,
    }
    is_tuple_in_docstring = len(return_doc) > 1
    signature_docstring_compatible = (
        check_docstring_signature_tuple_compatibility(return_sig, return_doc)
    )
    implied_sig_str = str(return_sig.raw_type_hint)
    implied_doc_str = ", ".join(
        [str(return_info.raw_type_hint) for return_info in return_doc]
    )
    if passive and implied_sig_str not in {"None", "typing.Any", "Any"}:
        msg = (
            "Passive actions cannot return anything. "
            "The return value %s is incorrect"
            "Please return 'None' or 'Any' instead."
        )
        logger.error(msg, implied_sig_str)
        raise PassiveActionCannotReturnError(msg, implied_sig_str)

    if is_tuple_in_signature:
        logger.debug(
            "More than one return detected."
            " Let's see if the docstring mentions a Union..."
        )
        if signature_docstring_compatible:
            logger.debug(
                "Consistent return values between the signature"
                "and the docstring: %s vs %s",
                implied_sig_str,
                implied_doc_str,
            )
        else:
            return_doc = [
                ReturnInfoFromDocstring(
                    name=None, raw_type_hint=Any, description=None
                )
                for _ in range(len(get_args(return_sig.raw_type_hint)))
            ]
        j: int = len(return_doc)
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

    if is_tuple_in_docstring and not signature_docstring_compatible:
        logger.warning(
            "Inconsistent return values: %s in signature, %s in docstring",
            implied_sig_str,
            implied_doc_str,
        )
        logger.warning(
            "We are only relying on the signature "
            "and will concatenate the description in the docstring"
        )
        return_doc = _flatten_return_info_docstring(return_doc)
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
    func: Callable[..., ParamType],
    desc: str | None,
    override_type_hint_for_llm: bool,
    passive: bool = False,
) -> FunctionInfo:
    """Reconcile the information extracted from the signature and docstring.

    See the precise logic at the top of this file.

    Args:
        func_info_sig: The information extracted from the function's signature.
        func_info_doc: The information extracted from the function's docstring.
        func: The function to extract the schema from.
        desc: The description of the function as passed in `Action` or `action`.
        override_type_hint_for_llm: Whether to override the type
            hint passed to the LLM.
        passive: Whether the function is passive. For more information, see
            [`Action.passive`][conatus.actions.action.Action.passive].

    Returns:
        The reconciled information, which includes the function's name and
        parameters.
    """
    # Description
    description = reconcile_description(func_info_doc.description, desc)
    fn_name = func.__qualname__.replace(".", "-")
    # Params
    full_params = reconcile_params(
        func_info_sig.parameters,
        func_info_doc.parameters,
        override_type_hint_for_llm=override_type_hint_for_llm,
        fn_name=fn_name,
    )
    # Return values
    full_returns = reconcile_return(
        func_info_sig.returns,
        func_info_doc.returns,
        override_type_hint_for_llm=override_type_hint_for_llm,
        passive=passive,
    )
    return FunctionInfo(
        fn_name=fn_name,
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
    passive: bool = False,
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
        passive: Whether the function is passive. For more information, see
            [`Action.passive`][conatus.actions.action.Action.passive].

    Returns:
        The extracted information, which includes the function's name,
        parameters, and a Pydantic model representing the function's
        inputs.
    """
    sig = signature(func)
    func_info_sig = info_from_signature(
        sig, func=func, remove_self=is_action_function
    )
    func_info_doc = info_from_docstring(func, sig)
    return reconcile_info(
        func_info_sig,
        func_info_doc,
        func=func,
        desc=desc,
        override_type_hint_for_llm=override_type_hint_for_llm,
        passive=passive,
    )

    # TODO(lemeb): ForwardRefs to avoid circular import don't work.
    # CTUS-36
    #
    # TODO(lemeb): Callables are not checked by Pydantic. This is fine
    # at runtime, but slightly problematic for exposition to the LLM.
    # There should be a way to retrieve these parameters and filter
    # the functions that can be referenced by a LLM.
    # CTUS-37


def get_enhanced_annotation(
    annotation: TypeOfType, kind: ParamKind
) -> TypeOfType:
    """Take positional and keyword-only arguments into account.

    We also swap `None` for `NoneType` for Pydantic compatibility.

    Args:
        annotation: The original annotation.
        kind: The kind of parameter.

    Returns:
        The enhanced annotation.
    """
    if kind == ParamKind.VAR_POSITIONAL:
        # NOTE: This might fail for type aliases... If this breaks you
        # will know why :)
        # https://mypy.readthedocs.io/en/stable/common_issues.html#variables-vs-type-aliases
        return list[annotation]  # type: ignore[valid-type]
    if kind == ParamKind.VAR_KEYWORD:
        # NOTE: Ditto. See above.
        return dict[str, annotation]  # type: ignore[valid-type]
    annotation = annotation if annotation is not None else NoneType
    return cast("type", annotation)


def build_parameter_schema(
    parameter_name: str,
    parameter_info: ParamInfo,
    compatible_variables: dict[str, list[str]] | None,
    *,
    use_test_variables_if_none: bool = False,
) -> tuple[type, FieldInfo]:
    """Build the schema for a single parameter.

    Args:
        parameter_name: The name of the parameter.
        parameter_info: The parameter information.
        compatible_variables: Mapping of parameter names to variable names.
        use_test_variables_if_none: Whether to use the test variables if
            `compatible_variables` is `None`. If set to [`True`][True], this
            ensures that the function's JSON schema is valid even if some of
            its parameters are not JSON serializable.

    Returns:
        A tuple of the type annotation and field info for the parameter.

    Raises:
        NoCompatibleVariablesFoundForNonJSONSerializableError: If no
            compatible variables are found for a non-JSON serializable
            argument.
    """
    desc: str = parameter_info.description or NO_DESC
    if parameter_info.kind == ParamKind.VAR_POSITIONAL:
        th_llm = f"list[{parameter_info.type_hint_for_llm}]"
    elif parameter_info.kind == ParamKind.VAR_KEYWORD:
        th_llm = f"dict[str, {parameter_info.type_hint_for_llm}]"
    else:
        th_llm = parameter_info.type_hint_for_llm
    desc = f"(type: {th_llm}) {desc}"
    default_value = parameter_info.default_value

    annotation_lst: list[Enum | TypeOfType] = []

    # Allow variables to be passed by value if available.
    if parameter_info.is_json_serializable:
        annotation = parameter_info.json_serializable_subtype
        json_ser_enhanced_annotation = get_enhanced_annotation(
            annotation, parameter_info.kind
        )
        annotation_lst.append(json_ser_enhanced_annotation)

    # Allow variables to be passed by reference if available.
    use_test_variables = (
        compatible_variables is None and use_test_variables_if_none
    )
    compatible_variables_present = (
        compatible_variables is not None
        and parameter_name in compatible_variables
        and len(compatible_variables[parameter_name]) > 0
    )

    if use_test_variables or compatible_variables_present:
        variables = (
            ["test_var0"]
            if compatible_variables is None
            else compatible_variables[parameter_name]
        )
        formatted_variables = [(var, f"<<var:{var}>>") for var in variables]
        enum_name = f"{parameter_name}_possible_variables"
        var_enum = Enum(enum_name, formatted_variables)  # type: ignore[misc]
        var_enum.__doc__ = (
            f" You can pass '{parameter_name}' by reference with a formatted "
            "reference '<<var:{name}>>' to a variable compatible with type "
            f"'{parameter_info.type_hint_for_llm}' among {variables}"
        )
        annotation_lst.append(var_enum)

    if len(annotation_lst) == 0:
        msg = (
            f"Parameter {parameter_name} is not JSON serializable, and no "
            "compatible variables were found. If you are calling this "
            "function directly, it means you need to flesh out your "
            "compatible variables for this parameter. If you are calling "
            "this function indirectly, please report this bug."
        )
        raise NoCompatibleVariablesFoundForNonJSONSerializableError(msg)

    return (
        cast("type", cast("object", Union[tuple(annotation_lst)])),
        cast("FieldInfo", Field(default_value, description=desc)),
    )


def build_return_schema(
    function_info: FunctionInfo,
    all_variables: list[str] | None,
    *,
    use_test_variables_if_none: bool = False,
) -> dict[str, tuple[type, FieldInfo]]:
    """Build the return schema for the JSON model.

    Args:
        function_info: The function information.
        all_variables: A list of all available variable names.
        use_test_variables_if_none: Whether to use the test variables if
            `all_variables` is `None`. If set to [`True`][True], this ensures
            that the function's JSON schema is valid even if its return value
            is not JSON serializable.

    Returns:
        A dictionary with the key "return" mapping to a tuple containing the
            type annotation and field info for the return value.
    """
    # TODO(lemeb): Offer the possibility to mandate the model to return
    # a specific existing variable (ideally compatible with the type hint).
    # CTUS-72

    # Skip if the function has no return value.
    if (
        not isinstance(function_info.returns, list)
        and function_info.returns.type_hint is None
    ):
        return {}

    # If no variables are provided, use a default one.
    if all_variables is None:
        if use_test_variables_if_none:
            all_variables = ["test_var0"]
        else:
            return {}

    # If there are variables, build the return schema.
    if len(all_variables) > 0:
        n_of_returns = (
            len(function_info.returns)
            if isinstance(function_info.returns, list)
            else 1
        )
        all_variables_for_enum = [(var, var) for var in all_variables]
        if n_of_returns == 1:
            var_ref_type = Enum(  # type: ignore[misc]
                "possible_return_assignment", all_variables_for_enum
            )
            description_return = (
                "If you want this action to assign the return value to a "
                "variable, pass the name of the variable in this `return` "
                "parameter. If you pass a null value, we will create a new "
                "variable automatically.\n"
            )
        else:
            var_ref_type = Tuple[(str | None,) * n_of_returns]  # type: ignore[misc, assignment]
            description_return = (
                "For each of the values, you can optionally assign it to a "
                "variable by passing its name in the list of arguments. "
                "If you pass a null value, we will create a new variable "
                "automatically. For reference, the available variables are: ["
                + ", ".join(all_variables)
                + "]\n"
            )
        description_return += "This is OPTIONAL. Only use it if it makes sense."
        return {
            "return": (
                cast("type", Optional[var_ref_type]),
                cast("FieldInfo", Field(..., description=description_return)),
            )
        }
    return {}


def generate_pydantic_json_schema_model(
    function_info: FunctionInfo,
    compatible_variables: dict[str, list[str]] | None = None,
    all_variables: list[str] | None = None,
    *,
    args_without_variable_references: list[str] | None = None,
    use_test_variables_if_none: bool = False,
) -> type[BaseModel]:
    """Generate the Pydantic model representing the function's JSON schema.

    Unlike the action's [`input_model`
    ][conatus.actions.action.Action.input_model], which is used to validate the
    inputs and outputs of the action function, the [`json_schema`
    ][conatus.actions.action.Action.json_schema] is used to
    display the JSON schema of the action function in the LLM. The main
    difference here is that arguments whose types are not JSON serializable are
    converted to string references; the role of the LLM is to choose among the
    runtime variables that are compatible with the argument in question.

    This function is called when the [`Action`][conatus.actions.action.Action]
    is being created. It is also called after each LLM step, to update the
    JSON schema model with the latest compatible variables. The variables
    need to be passed to this function; otherwise, the [`Enum`][enum.Enum]s
    will be filled with test values.

    Args:
        function_info: The schema of the function.
        compatible_variables: The variables that are compatible with the
            function's arguments; of the format `{arg_name: [var_name]}`.
        all_variables: The names of all the available variables.
        args_without_variable_references: The names of the arguments for
            which we forbid variable references.
        use_test_variables_if_none: Whether to use the test variables if
            `compatible_variables` or `all_variables` are `None`. This ensures
            that the function's JSON schema is valid even if some of its
            parameters are not JSON serializable.

    Returns:
        The Pydantic model representing the function's JSON schema.
    """
    to_pass_to_create_model: dict[str, tuple[type, FieldInfo]] = {}

    args_without_variable_references = args_without_variable_references or []
    for parameter_name, parameter_info in function_info.parameters.items():
        # If we pass `None`, we'll end up with the test variable values.
        if parameter_name in args_without_variable_references:
            compatible_variables = {}
        to_pass_to_create_model[parameter_name] = build_parameter_schema(
            parameter_name=parameter_name,
            parameter_info=parameter_info,
            compatible_variables=compatible_variables,
            use_test_variables_if_none=use_test_variables_if_none,
        )

    return_schema = build_return_schema(
        function_info=function_info,
        all_variables=all_variables,
        use_test_variables_if_none=use_test_variables_if_none,
    )
    to_pass_to_create_model.update(return_schema)

    return cast(
        "type[BaseModel]",
        create_model(  # type: ignore[call-overload] # pyright: ignore[reportCallIssue]
            f"{function_info.fn_name}JSONSchema",
            __config__=cfg_all_types,
            __doc__=function_info.description,
            **to_pass_to_create_model,  # pyright: ignore[reportArgumentType]
        ),
    )


def generate_pydantic_models(
    function_info: FunctionInfo,
    *,
    use_test_variables_if_none: bool = False,
) -> FunctionPydanticModels:
    """Generate Pydantic models from a function's schema.

    Args:
        function_info: The schema of the function.
        use_test_variables_if_none: Whether to use the test variables if
            `compatible_variables` or `all_variables` are `None`. This ensures
            that the function's JSON schema is valid even if some of its
            parameters are not JSON serializable.

    Returns:
        The Pydantic models representing the function's inputs.
    """
    # Start with parameters
    all_fields: dict[str, tuple[type, FieldInfo]] = {}
    for name, param in function_info.parameters.items():
        desc: str = param.description or NO_DESC
        annotation = param.type_hint
        enhanced_annotation = get_enhanced_annotation(annotation, param.kind)
        all_fields[name] = (
            cast("type", enhanced_annotation),
            cast(
                "FieldInfo",
                Field(param.default_value, description=desc),
            ),
        )

    # Continue with return values
    returns = function_info.returns
    if not isinstance(returns, list) and returns.type_hint is None:
        output_model = None
    else:
        # TODO(lemeb): Use `tuple[*list(ret.type_hint for ret in returns)]`
        # once we drop Python 3.10 support.
        # CTUS-54
        returns_type = (
            tuple[tuple(ret.type_hint for ret in returns)]  # type: ignore[misc]
            if isinstance(returns, list)
            else returns.type_hint
        )
        output_model = create_model(
            f"{function_info.fn_name}OutputModel",
            __config__=cfg_all_types,
            returns=(returns_type, ...),  # pyright: ignore[reportAny]
        )

    input_model = cast(
        "type[BaseModel]",
        create_model(  # type: ignore[call-overload] # pyright: ignore[reportCallIssue]
            f"{function_info.fn_name}InputModel",
            __config__=cfg_all_types,
            __doc__=function_info.description,
            **all_fields,  # pyright: ignore[reportArgumentType]
        ),
    )

    json_schema = generate_pydantic_json_schema_model(
        function_info=function_info,
        use_test_variables_if_none=use_test_variables_if_none,
    )

    return FunctionPydanticModels(
        input_model=input_model,
        output_model=output_model,
        json_schema=json_schema,
        all_fields=all_fields,
    )
