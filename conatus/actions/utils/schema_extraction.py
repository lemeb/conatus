"""Utilities to extract schema information from a function."""

import inspect
import sys
from collections import OrderedDict
from enum import StrEnum
from inspect import Signature, signature
from typing import (
    TYPE_CHECKING,
    Any,
    cast,
    get_args,
    get_origin,
    overload,
)

from openai.types.shared_params.function_definition import FunctionDefinition
from pydantic import BaseModel
from pydantic._internal._model_construction import ModelMetaclass
from pydantic.fields import Field
from pydantic.main import create_model

from conatus.actions.exceptions import OpenAIStrictCastError
from conatus.actions.utils.custom_types import (
    AnyOfOpenAIStrictJSON,
    AnyOfPydanticJSON,
    AnyPydanticJSON,
    ArrayOpenAIStrictJSON,
    ArrayPydanticJSON,
    BooleanOpenAIStrictJSON,
    BooleanPydanticJSON,
    FunctionInfo,
    FunctionInfoFromDocstring,
    FunctionInfoFromSignature,
    FunctionPydanticModels,
    NullOpenAIStrictJSON,
    NullPydanticJSON,
    NumberOpenAIStrictJSON,
    NumberPydanticJSON,
    ObjectOpenAIStrictJSON,
    ObjectPydanticJSON,
    OpenAIJSONSchema,
    OpenAIJSONSchemaParameters,
    OpenAIJSONStrictSchema,
    OpenAIJSONStrictSchemaParameters,
    ParamInfo,
    ParamInfoFromDocstring,
    ParamInfoFromSignature,
    ParamKind,
    ParamType,
    PropertyOpenAIStrictJSON,
    PropertyPydanticJSON,
    PydanticJSONSchema,
    RefOpenAIStrictJSON,
    RefPydanticJSON,
    ReturnInfo,
    ReturnInfoFromDocstring,
    ReturnInfoFromSignature,
    StringOpenAIStrictJSON,
    StringPydanticJSON,
)
from conatus.actions.utils.docstring import info_from_docstring
from conatus.actions.utils.type_hint_handling import (
    FunctionType,
    TypeOfType,
    generate_typehint_for_llm,
    get_annotation,
    get_default_value,
    get_description_from_typehint,
    get_return_annotation,
    is_json_serializable_type,
)
from conatus.utils.common_types import cfg_all_types
from conatus.utils.logger import logger

if TYPE_CHECKING:
    from pydantic.fields import FieldInfo


# Default values
NO_DESC = "<No description>"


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
        json_serializable = is_json_serializable_type(raw_type_hint)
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
            json_serializable=json_serializable,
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
            generate_typehint_for_llm(param_info_doc.raw_type_hint)
            if override_type_hint_for_llm and param_info_doc
            else generate_typehint_for_llm(param_info_sig.raw_type_hint)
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
            json_serializable=param_info_sig.json_serializable,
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
    type_hint = cast("ParamType", type_hint)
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
        is_tuple = get_origin(return_sig.raw_type_hint) in {tuple, tuple}
        same_length = len(get_args(return_sig.raw_type_hint)) == len(return_doc)
        implied_sig_str = str(return_sig.raw_type_hint)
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
    fn_name: str,
    desc: str | None,
    override_type_hint_for_llm: bool,
) -> FunctionInfo:
    """Reconcile the information extracted from the signature and docstring.

    See the precise logic at the top of this file.

    Args:
        func_info_sig: The information extracted from the function's signature.
        func_info_doc: The information extracted from the function's docstring.
        fn_name: The name of the function.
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
        fn_name=fn_name,
    )
    # Return values
    full_returns = reconcile_return(
        func_info_sig.returns,
        func_info_doc.returns,
        override_type_hint_for_llm=override_type_hint_for_llm,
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
        fn_name=func.__name__,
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


def get_enhanced_annotation(
    annotation: TypeOfType, kind: ParamKind
) -> TypeOfType:
    """Take positional and keyword-only arguments into account.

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
    return cast("type", annotation)


@overload
def _attempt_model_rebuild(
    __model: type[BaseModel], __func: FunctionType, /
) -> type[BaseModel]: ...


@overload
def _attempt_model_rebuild(__model: None, __func: FunctionType, /) -> None: ...


def _attempt_model_rebuild(
    __model: type[BaseModel] | None, __func: FunctionType, /
) -> type[BaseModel] | None:
    """Attempt to rebuild the model from the function.

    If the Pydantic create_model cannot resolve the types, presumably due
    to forward references, we trigger model_rebuild. We import the namespace
    of the module where the function is defined, because otherwise Pydantic
    will only consider the locals of the namespace where the _model_ was
    defined.

    See: https://docs.pydantic.dev/2.10/internals/resolving_annotations/

    Use as thus: `input_model = _attempt_model_rebuild(input_model, func)`

    Args:
        __model: The model to be rebuilt.
        __func: The function to extract the schema from.

    Returns:
        The rebuilt model (if successful), or the original model.
    """
    # If the model is already a dict, we don't need to rebuild it
    if __model is None or type(__model.__pydantic_core_schema__) is dict:  # pyright: ignore[reportUnnecessaryComparison]
        return __model

    # Thanks to: https://stackoverflow.com/questions/1450275/any-way-to-modify-locals-dictionary
    ___ns = sys.modules[__func.__module__].__dict__
    for ___var in ___ns:
        current_locals = inspect.currentframe().f_locals  # type: ignore[union-attr] # pyright: ignore[reportOptionalMemberAccess]
        if not ___var.startswith("__") and ___var not in current_locals:
            inspect.currentframe().f_locals[___var] = ___ns[___var]  # type: ignore[union-attr] # pyright: ignore[reportOptionalMemberAccess]
    _ = __model.model_rebuild()
    return __model


def generate_pydantic_json_schema_model(
    function_info: FunctionInfo,
    compatible_variables: dict[str, list[str]] | None = None,
) -> ModelMetaclass:
    """Generate the Pydantic model representing the function's JSON schema.

    Unlike the action's `input_model`, which is used to validate the inputs
    and outputs of the action function, the `json_schema_model` is used to
    display the JSON schema of the action function in the LLM. The main
    difference here is arguments whose types are not JSON serializable are
    converted to string references; the role of the LLM is to choose
    among the runtime variables that are compatible with the argument in
    question.

    This function is called when the `Action` is being created. It is also
    called after each LLM step, to update the JSON schema model with the
    latest compatible variables. The variables need to be passed to this
    function; otherwise, the `enum`s will be filled with test values.

    Args:
        function_info: The schema of the function.
        compatible_variables: The variables that are compatible with the
            function's arguments; of the format `{arg_name: [var_name]}`.

    Returns:
        The Pydantic model representing the function's JSON schema.
    """
    to_pass_to_create_model: dict[str, tuple[type, FieldInfo]] = {}
    for name, param in function_info.parameters.items():
        desc: str = param.description or NO_DESC
        if param.kind == ParamKind.VAR_POSITIONAL:
            th_llm = f"list[{param.type_hint_for_llm}]"
        elif param.kind == ParamKind.VAR_KEYWORD:
            th_llm = f"dict[str, {param.type_hint_for_llm}]"
        else:
            th_llm = param.type_hint_for_llm
        desc = f"(type: {th_llm}) {desc}"
        default_value = param.default_value
        if param.json_serializable:
            annotation = param.type_hint
            enhanced_annotation = get_enhanced_annotation(
                annotation,
                param.kind,
            )
        # Substitute non-JSON-serializable types with string enums
        else:
            enum_name = f"{name}_possible_variables"
            variables = (
                compatible_variables[name]
                if compatible_variables
                else ["test_var0"]
            )
            var_enum = StrEnum(enum_name, variables)  # type: ignore[misc]
            enhanced_annotation = var_enum
            desc += (
                " -- INTERNAL NOTE: You are passing a variable by reference."
                "You MUST pass a string that matches the name of the variable."
                f" The variable is of type '{param.type_hint_for_llm}'"
                " For your convenience, we have filtered compatible variables."
                f" Choose among the following: {variables}"
            )
            default_value = str(default_value) if default_value else None

        to_pass_to_create_model[name] = (
            cast("type", enhanced_annotation),
            cast(
                "FieldInfo",
                Field(default_value, description=desc),
            ),
        )
    return cast(
        "ModelMetaclass",
        create_model(  # type: ignore[call-overload] # pyright: ignore[reportCallIssue]
            f"{function_info.fn_name}JSONSchema",
            __config__=cfg_all_types,
            __doc__=function_info.description,
            **to_pass_to_create_model,  # pyright: ignore[reportArgumentType]
        ),
    )


def generate_pydantic_models(
    function_info: FunctionInfo, func: FunctionType
) -> FunctionPydanticModels:
    """Generate Pydantic models from a function's schema.

    Args:
        function_info: The schema of the function.
        func: The function to generate the models for.

    Returns:
        The Pydantic models representing the function's inputs.
    """
    # Start with parameters
    to_pass_to_create_model: dict[str, tuple[type, FieldInfo]] = {}
    for name, param in function_info.parameters.items():
        desc: str = param.description or NO_DESC
        annotation = param.type_hint
        enhanced_annotation = get_enhanced_annotation(annotation, param.kind)
        to_pass_to_create_model[name] = (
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
        returns_type = (
            tuple[*list(ret.type_hint for ret in returns)]  # type: ignore[misc]  # noqa: C400
            if isinstance(returns, list)
            else returns.type_hint
        )
        output_model = create_model(
            f"{function_info.fn_name}OutputModel",
            __config__=cfg_all_types,
            returns=(returns_type, ...),
        )

    input_model = cast(
        "ModelMetaclass",
        create_model(  # type: ignore[call-overload] # pyright: ignore[reportCallIssue]
            f"{function_info.fn_name}InputModel",
            __config__=cfg_all_types,
            __doc__=function_info.description,
            **to_pass_to_create_model,  # pyright: ignore[reportArgumentType]
        ),
    )

    json_schema = generate_pydantic_json_schema_model(function_info)

    _ = input_model.model_rebuild(_types_namespace=func.__globals__)  # type: ignore[attr-defined]  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType, reportAttributeAccessIssue]
    _ = json_schema.model_rebuild(_types_namespace=func.__globals__)  # type: ignore[attr-defined] # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType,  reportAttributeAccessIssue]
    if output_model:
        _ = output_model.model_rebuild(_types_namespace=func.__globals__)
    return FunctionPydanticModels(
        input_model=input_model,
        output_model=output_model,
        json_schema=json_schema,
    )


@overload
def cast_strict_prop(
    jsc: AnyOfPydanticJSON, key_reference: list[str]
) -> tuple[AnyOfOpenAIStrictJSON, list[str]]: ...


@overload
def cast_strict_prop(
    jsc: AnyPydanticJSON, key_reference: list[str]
) -> tuple[AnyPydanticJSON, list[str]]: ...


@overload
def cast_strict_prop(
    jsc: RefPydanticJSON, key_reference: list[str]
) -> tuple[RefOpenAIStrictJSON, list[str]]: ...


@overload
def cast_strict_prop(
    jsc: StringPydanticJSON, key_reference: list[str]
) -> tuple[StringOpenAIStrictJSON, list[str]]: ...


@overload
def cast_strict_prop(
    jsc: ObjectPydanticJSON, key_reference: list[str]
) -> tuple[ObjectOpenAIStrictJSON, list[str]]: ...


@overload
def cast_strict_prop(
    jsc: ArrayPydanticJSON, key_reference: list[str]
) -> tuple[ArrayOpenAIStrictJSON, list[str]]: ...


@overload
def cast_strict_prop(
    jsc: NumberPydanticJSON, key_reference: list[str]
) -> tuple[NumberOpenAIStrictJSON, list[str]]: ...


@overload
def cast_strict_prop(
    jsc: BooleanPydanticJSON, key_reference: list[str]
) -> tuple[BooleanOpenAIStrictJSON, list[str]]: ...


@overload
def cast_strict_prop(
    jsc: NullPydanticJSON, key_reference: list[str]
) -> tuple[NullOpenAIStrictJSON, list[str]]: ...


def cast_strict_prop(  # noqa: C901, PLR0911, PLR0912, PLR0915
    jsc: PropertyPydanticJSON, key_reference: list[str]
) -> tuple[PropertyOpenAIStrictJSON, list[str]]:
    """Cast a Pydantic JSON schema to a strict OpenAI-compatible one.

    Args:
        jsc: The Pydantic JSON schema.
        key_reference: The key reference.

    Returns:
        The OpenAI-compatible JSON schema and any errors.
    """
    errors: list[str] = []
    desc = jsc.description or NO_DESC
    if getattr(jsc, "default", None):
        desc += f" -- Default: {getattr(jsc, "default", None)}"

    match jsc:
        case AnyPydanticJSON():
            msg = "Missing 'type', '$ref', or 'anyOf' in "
            msg += f"{'.'.join(key_reference)}"
            msg += " This likely means you didn't specify a type."
            return jsc, [msg]

        case RefPydanticJSON():
            return RefOpenAIStrictJSON(**{"$ref": jsc.ref}), errors

        case AnyOfPydanticJSON():
            any_of_res = [
                cast_strict_prop(sub_jsc, [*key_reference, f"anyOf[{i}]"])
                for i, sub_jsc in enumerate(jsc.any_of)
            ]
            any_of = [res[0] for res in any_of_res]
            err_delta = [err for res in any_of_res for err in res[1]]
            errors.extend(err_delta)
            if jsc.default is not None and not any(
                isinstance(element, NullOpenAIStrictJSON) for element in any_of
            ):
                any_of.append(NullOpenAIStrictJSON(type="null"))
            return AnyOfOpenAIStrictJSON(
                anyOf=any_of,
                title=jsc.title,
                description=desc,
            ), errors

        case StringPydanticJSON():
            if jsc.format:
                desc += f" -- Format: {jsc.format}"
            if jsc.pattern:
                desc += f" -- Pattern: {jsc.pattern}"
            if jsc.min_length or jsc.max_length:
                desc += f" -- Length: {jsc.min_length or 0} to "
                desc += f"{jsc.max_length or 'infinity'}"
            return StringOpenAIStrictJSON(
                title=jsc.title,
                description=desc,
                enum=jsc.enum,
                type="string" if jsc.default is None else ("string", "null"),
            ), errors

        case ObjectPydanticJSON():
            properties: dict[str, PropertyOpenAIStrictJSON] = {}
            # Because Pydantic is relatively aggressive with 'defs', you
            # generally don't see nested properties. So this is fallback.
            if (
                isinstance(jsc.properties, dict) and len(jsc.properties) > 0
            ):  # pragma: no cover
                for arg_name, sub_jsc in jsc.properties.items():
                    properties[arg_name], err_delta = cast_strict_prop(
                        sub_jsc, [*key_reference, "properties", arg_name]
                    )
                    errors.extend(err_delta)
            else:
                msg = f"Empty 'properties' in {'.'.join(key_reference)}."
                msg += " This means you expect a dict with unspecified keys."
                msg += " But in strict mode, the LLM will return '{}'."
                errors.append(msg)
                properties = {}
            return ObjectOpenAIStrictJSON(
                title=jsc.title,
                description=desc,
                type="object" if jsc.default is None else ("object", "null"),
                properties=properties,
                required=list(properties.keys()),
                additionalProperties=False,
            ), errors

        case ArrayPydanticJSON():
            if jsc.unique_items:
                desc += " -- Items NEED to be distinct. NO DUPLICATES."
            if jsc.max_items or jsc.min_items:
                desc += f" -- Number of items: {jsc.min_items or 0}"
                desc += f" to {jsc.max_items or "infinity"}"
            if isinstance(jsc.items, AnyPydanticJSON) and jsc.prefix_items:
                jsc.items = AnyOfPydanticJSON(anyOf=jsc.prefix_items)
            items, err_delta = cast_strict_prop(
                jsc.items, [*key_reference, "items"]
            )
            errors.extend(err_delta)
            return ArrayOpenAIStrictJSON(
                title=jsc.title,
                description=desc,
                items=items,
                type="array" if jsc.default is None else ("array", "null"),
            ), errors

        case NumberPydanticJSON():
            display_range = any(
                [
                    jsc.minimum,
                    jsc.maximum,
                    jsc.exclusive_maximum,
                    jsc.exclusive_minimum,
                ]
            )
            if display_range:
                desc += " -- Range: "
                desc += f"{jsc.minimum or jsc.exclusive_minimum or 0} to "
                desc += f"{jsc.maximum or jsc.exclusive_maximum or 'infinity'}"
            return NumberOpenAIStrictJSON(
                title=jsc.title,
                description=desc,
                enum=jsc.enum,
                type="number" if jsc.default is None else ("number", "null"),
            ), errors

        case BooleanPydanticJSON():
            return BooleanOpenAIStrictJSON(
                title=jsc.title,
                description=desc,
                type="boolean" if jsc.default is None else ("boolean", "null"),
            ), errors

        # Should be comprehensive pattern matching
        case NullPydanticJSON():  # pragma: no branch
            return NullOpenAIStrictJSON(
                title=jsc.title,
                description=desc,
                type="null",
            ), errors


CAST_STRICT_ERR_MSG = """😰 Incorrect schema for strict mode.
Schema: """


def cast_strict_mode(oai_jsc: OpenAIJSONSchema) -> OpenAIJSONStrictSchema:  # noqa: C901
    """Cast the OpenAI JSON schema to strict mode.

    Args:
        oai_jsc: The OpenAI JSON schema.

    Returns:
        The OpenAI JSON schema in strict mode.

    Raises:
        ValueError: If the schema is incorrect.
    """
    errors: list[str] = []
    props = oai_jsc.parameters.properties
    defs = oai_jsc.parameters.defs

    new_props: dict[str, PropertyOpenAIStrictJSON] = {}
    for arg, arg_schema in props.items():
        # Process the properties
        new_props[arg], err_delta = cast_strict_prop(
            arg_schema, ["properties", arg]
        )
        errors.extend(err_delta)

    new_defs: dict[str, PropertyOpenAIStrictJSON] = {}
    oai_strict_jsc = OpenAIJSONStrictSchema(
        name=oai_jsc.name,
        description=oai_jsc.description,
        strict=True,
        parameters=OpenAIJSONStrictSchemaParameters(
            properties=new_props,
            required=list(new_props.keys()),
            additionalProperties=False,
            type="object",
            **{"$defs": None},
        ),
    )
    if not defs:
        if errors:
            msg = CAST_STRICT_ERR_MSG + str(oai_jsc) + "\n"
            msg += "\n".join(errors)
            raise OpenAIStrictCastError(msg)
        return oai_strict_jsc

    for arg_schema in props.values():
        # Transfer the description and title to the ref
        if (
            isinstance(arg_schema, RefPydanticJSON)
            and defs
            and ((arg_schema_ref := arg_schema.ref.split("/")[-1]) in defs)
        ):
            defs[arg_schema_ref].description = arg_schema.description
            defs[arg_schema_ref].title = arg_schema.title
    for def_key, def_ in defs.items():
        desc = def_.description or NO_DESC
        # Doesn't seem like there's ever a default for $defs, but keeping
        # this in case.
        if getattr(def_, "default", None):  # pragma: no cover
            desc += f" -- Default: {getattr(def_, "default", None)}"
        if isinstance(def_, ObjectPydanticJSON) and def_.properties:
            new_def_prop_dict: dict[str, PropertyOpenAIStrictJSON] = {}
            if isinstance(def_.properties, AnyPydanticJSON):
                msg = f"Empty 'properties' in '$defs.{def_key}'."
                msg += " This means you expect a dict with unspecified keys."
                msg += " But in strict mode, the LLM will return '{}'."
                errors.append(msg)
                continue
            for arg, arg_schema in def_.properties.items():
                new_def_prop_dict[arg], err_delta = cast_strict_prop(
                    arg_schema, ["$defs", def_key, "properties", arg]
                )
                errors.extend(err_delta)
            new_defs[def_key] = ObjectOpenAIStrictJSON(
                title=def_.title,
                description=def_.description,
                type="object",
                properties=new_def_prop_dict,
                required=list(new_def_prop_dict.keys()),
                additionalProperties=False,
            )
        else:
            new_defs[def_key], err_delta = cast_strict_prop(
                def_, ["$defs", def_key]
            )

    if errors:
        msg = CAST_STRICT_ERR_MSG + str(oai_jsc) + "\n"
        msg += "\n".join(errors)
        raise OpenAIStrictCastError(msg)

    oai_strict_jsc.parameters.defs = new_defs
    return oai_strict_jsc


def generate_openai_json_schema(
    pydantic_models: FunctionPydanticModels,
    *,
    strict_mode: bool = False,
) -> FunctionDefinition:
    """Transform the Pydantic JSON Schema into an OpenAI-compatible one.

    Args:
        pydantic_models: The Pydantic models representing the function's inputs.
        strict_mode: Whether to generate the schema in strict mode.

    Returns:
        The OpenAI-compatible JSON schema.
    """
    # Validation of the Pydantic model before the transformation to a dict
    pyd_jsc = PydanticJSONSchema(
        **pydantic_models.json_schema.model_json_schema()  # type: ignore[attr-defined]  # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType, reportUnknownArgumentType]
    )
    desc = pyd_jsc.description or NO_DESC
    name = pyd_jsc.title.split("JSONSchema")[0]

    oai_jsc = OpenAIJSONSchema(
        name=name,
        description=desc,
        parameters=OpenAIJSONSchemaParameters(
            **pyd_jsc.model_dump(by_alias=True)  # pyright: ignore[reportAny]
        ),
    )

    return cast(  # pyright: ignore[reportInvalidCast]
        "FunctionDefinition",
        (
            cast_strict_mode(oai_jsc).model_dump(
                by_alias=True, exclude_none=True
            )
            if strict_mode
            else oai_jsc.model_dump(by_alias=True, exclude_none=True)
        ),
    )
