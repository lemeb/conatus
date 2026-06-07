"""Utilities for validation and type-checking of Action input and output."""

from __future__ import annotations

from collections import OrderedDict
from typing import TYPE_CHECKING

from conatus.actions.exceptions import ActionWrongParamsError
from conatus.actions.utils.function_info_types import ParamKind

if TYPE_CHECKING:
    from conatus.actions.utils.function_info_types import FunctionInfo
    from conatus_common._types import ParamType


def check_params(
    function_info: FunctionInfo,
    *args: ParamType,
    **kwargs: ParamType,
) -> dict[str, ParamType | list[ParamType] | dict[str, ParamType]]:
    """Check the parameters of the action function.

    This method is used to check the parameters of the action function.

    Args:
        function_info: The function info of the action function.
        *args: Positional arguments passed to the action function.
        **kwargs: Keyword arguments passed to the action function.

    Returns:
        The inferred arguments.
    """
    params = [
        (k, p.kind, p.is_required) for k, p in function_info.parameters.items()
    ]
    return validate_params(params, args, kwargs)


def validate_params(  # noqa: C901, PLR0912, PLR0915
    params: list[tuple[str, ParamKind, bool]],
    args: tuple[ParamType, ...],
    kwargs: dict[str, ParamType],
) -> OrderedDict[str, ParamType]:
    """Validate the parameters of the action function.

    Args:
        params: The parameters of the action function. Need to be a list of
            tuples, where each tuple contains the name of the parameter, the
            kind of the parameter, and whether it is required.
        args: The positional arguments passed to the action function.
        kwargs: The keyword arguments passed to the action function.

    Returns:
        The inferred arguments.

    Raises:
        ActionWrongParamsError: If the parameters are not valid.
    """
    pos_par_i = 0  # Number of positional parameters processed so far
    kw_par_i = 0  # Number of keyword parameters processed so far
    errors: list[str] = []
    inferred_args_msgs: list[str] = []
    inferred_arguments: OrderedDict[str, ParamType] = OrderedDict()

    # Check positional arguments
    pos = list(filter(lambda p: p[1] == ParamKind.POSITIONAL_ONLY, params))
    pos_only_params_names = [p[0] for p in pos]
    kwp = list(
        filter(lambda p: p[1] == ParamKind.POSITIONAL_OR_KEYWORD, params)
    )
    has_var_pos = any(p[1] == ParamKind.VAR_POSITIONAL for p in params)
    pos_n, kwp_n = len(pos), len(kwp)
    if (len(args) > pos_n + kwp_n) and (not has_var_pos):
        msg = "Too many positional arguments. "
        msg += f"We expected {pos_n} to {pos_n + kwp_n} positional "
        msg += f"arguments, but we got {len(args)} positional arguments."
        errors = [msg]

    for param in params:
        if len(errors) > 0:
            break
        match param:
            # Positional only parameters
            # We expect to have all the positional arguments until we reach
            # the first non-required positional argument.
            case (name, ParamKind.POSITIONAL_ONLY, True):
                if pos_par_i >= len(args):
                    msg = f"Missing required positional argument: {name}"
                    if name in kwargs:
                        msg += " (seems like you passed it as a keyword"
                        msg += " argument instead)"
                    errors.append(msg)
                else:
                    inferred_arguments[name] = args[pos_par_i]
                    inferred_args_msgs.append(f"{name} = {args[pos_par_i]}")
                    pos_par_i += 1
            case (name, ParamKind.POSITIONAL_ONLY, _):
                if pos_par_i >= len(args):
                    continue
                inferred_arguments[name] = args[pos_par_i]
                inferred_args_msgs.append(f"{name} = {args[pos_par_i]}")
                pos_par_i += 1

            # Positional or keyword parameters
            # We expect to have all the positional arguments until we reach
            # the first non-required positional or keyword argument.
            case (pk, ParamKind.POSITIONAL_OR_KEYWORD, True):
                if pos_par_i >= len(args) and pk not in kwargs:
                    msg = "Missing required positional or"
                    msg += f" keyword argument: {pk}"
                    errors.append(msg)
                elif pos_par_i >= len(args) and pk in kwargs:
                    inferred_arguments[pk] = kwargs.pop(pk)
                    inferred_args_msgs.append(
                        f"{pk} = {inferred_arguments[pk]}"
                    )
                    kw_par_i += 1
                else:
                    inferred_arguments[pk] = args[pos_par_i]
                    inferred_args_msgs.append(f"{pk} = {args[pos_par_i]}")
                    pos_par_i += 1

            case (name, ParamKind.POSITIONAL_OR_KEYWORD, _):
                if pos_par_i >= len(args) and name not in kwargs:
                    continue
                if pos_par_i >= len(args) and name in kwargs:
                    inferred_arguments[name] = kwargs.pop(name)
                    inferred_args_msgs.append(
                        f"{name} = {inferred_arguments[name]}"
                    )
                    kw_par_i += 1
                else:
                    inferred_arguments[name] = args[pos_par_i]
                    inferred_args_msgs.append(f"{name} = {args[pos_par_i]}")
                    pos_par_i += 1

            # Var positional parameters (e.g., *args)
            # We put all of the unprocessed positional arguments there.
            case (name, ParamKind.VAR_POSITIONAL, _):
                if pos_par_i >= len(args):
                    continue
                inferred_arguments[name] = args[pos_par_i:]
                inferred_args_msgs.append(f"*{name} = {args[pos_par_i:]}")
                pos_par_i += len(args) - pos_par_i

            # Keyword only parameters
            # We expect to have all the keyword arguments that are required.
            case (name, ParamKind.KEYWORD_ONLY, True):
                if name not in kwargs:
                    msg = f"Missing required keyword-only argument: {name}"
                    errors.append(msg)
                else:
                    inferred_arguments[name] = kwargs.pop(name)
                    inferred_args_msgs.append(
                        f"{name} = {inferred_arguments[name]}"
                    )
                    kw_par_i += 1

            case (name, ParamKind.KEYWORD_ONLY, _):
                if name not in kwargs:
                    continue
                inferred_arguments[name] = kwargs.pop(name)
                inferred_args_msgs.append(
                    f"{name} = {inferred_arguments[name]}"
                )
                kw_par_i += 1

            # Var keyword parameters (e.g., **kwargs)
            # We put all of the unprocessed keyword arguments there.
            case (name, ParamKind.VAR_KEYWORD, _):  # pragma: no branch
                kwargs_dict: OrderedDict[str, ParamType] = OrderedDict()
                for kw_name, value in kwargs.items():
                    if (
                        kw_name in inferred_arguments
                        and kw_name not in pos_only_params_names
                    ):
                        msg = f"Duplicate argument: {kw_name}"
                        errors.append(msg)
                    else:
                        kwargs_dict[kw_name] = value
                        inferred_args_msgs.append(
                            f"**{name}.{kw_name} = {value}"
                        )
                if len(kwargs_dict) > 0:
                    kw_par_i += 1
                    inferred_arguments[name] = kwargs_dict

    if kw_par_i < len(kwargs) and not any(
        p[1] == ParamKind.VAR_KEYWORD for p in params
    ):
        msg = "Too many keyword arguments. "
        msg += f"We expected {kw_par_i} keyword arguments, "
        msg += f"but we got {len(kwargs)} keyword arguments."
        msg += " You can add `**kwargs` to capture the rest of the args."
        errors.append(msg)

    if len(errors) > 0:
        params_pretty_str = "\n" + "\n".join(
            [
                f"    - name: {p[0]}, kind: {p[1]}, is_required: {p[2]}"
                for p in params
            ]
        )
        msg = "Errors while parsing the arguments:"
        msg += f"\n- Expected parameters: {params_pretty_str}"
        msg += f"\n- Passed arguments: {args}, {kwargs}"
        msg += f"\n- Inferred arguments: {inferred_args_msgs}"
        msg += "\n- Errors:\n " + "\n ".join(errors)
        raise ActionWrongParamsError(msg)

    return inferred_arguments
