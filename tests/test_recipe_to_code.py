"""Regression tests for `Recipe.to_code`.

These tests reproduce -- without any LLM -- two code-generation defects that
used to corrupt the standalone recipe emitted by
[`Recipe.to_code`][conatus_core.recipes.recipe.Recipe.to_code]:

1. Garbage / duplicate lines emitted *after* the terminating `return`
   statement (leftover lines from the terminate snippet, and entire steps
   recorded after termination).
2. The `success` control flag of the `terminate` action leaking into the
   generated return value (`return result, True` instead of `return result`).
"""

from collections import OrderedDict

from conatus_core.recipes.recipe import Recipe
from conatus_core.runtime.instruction import RuntimePythonInstruction
from conatus_core.runtime.state import RuntimeStateStep
from conatus_core.tasks.definition import TaskDefinition
from toolslurp.utils.function_info_types import ParamKind


def _make_task_definition() -> TaskDefinition:
    """Build a minimal task definition for a single-output recipe.

    Returns:
        A task definition with a single positional input and output.
    """
    return TaskDefinition(
        name="primary_document",
        user_prompt="Get the primary doc",
        actions=OrderedDict(),
        user_provided_actions_keys=[],
        inputs_with_positions=OrderedDict(
            {"index_url": (str, ParamKind.POSITIONAL_OR_KEYWORD, True, "")}
        ),
        inputs_form="singleton",
        inputs_are_predefined=False,
        predefined_inputs=None,
        outputs_with_positions=OrderedDict({"result": (list, "")}),
        outputs_form="singleton",
    )


def _python_instruction(
    snippet: str, *, ok: bool = True
) -> RuntimePythonInstruction:
    return RuntimePythonInstruction(snippet, execution_successful=ok)


def test_to_code_drops_garbage_tail_and_success_flag() -> None:
    """The recipe must end at the return, with no trailing junk or `, True`.

    This mirrors a real generated recipe that exhibited both defects at once:
    leftover lines from the terminate snippet, a duplicated terminating step,
    and a leaking `success=True` argument.
    """
    task_definition = _make_task_definition()

    step_2 = RuntimeStateStep(
        step_number=2,
        instructions=[
            _python_instruction("page = fetch_html(index_url)"),
            _python_instruction(
                "elements = html_find_all("
                "page, href='^/ix', treat_as_regex=['href'])"
            ),
            _python_instruction(
                "result = get_attributes_from_list(elements, attr='href')"
            ),
        ],
    )
    # The terminate snippet carries trailing junk lines from the LLM.
    step_3 = RuntimeStateStep(
        step_number=3,
        instructions=[
            _python_instruction(
                "terminate(result=result, success=True)\n"
                "treat_as_regex=['href']\n"
                "['/ixviewer/doc/action?...']"
            ),
        ],
    )
    # A duplicated step recorded *after* termination -- must not be emitted.
    step_3_dup = RuntimeStateStep(
        step_number=3,
        instructions=[
            _python_instruction("terminate(result=result, success=True)"),
        ],
    )

    recipe = Recipe(
        steps=[
            RuntimeStateStep(step_number=0, instructions=[]),
            step_2,
            step_3,
            step_3_dup,
        ],
        actions=[],
    )

    code = recipe.to_code(task_definition, skip_action_imports=True)

    expected = (
        # No action imports are emitted, leaving a leading blank line.
        "\n"
        "def primary_document(index_url: str):\n"
        '    """\n'
        "    Get the primary doc\n"
        '    """\n'
        "    # Step 2\n"
        "    page = fetch_html(index_url)\n"
        "    elements = html_find_all("
        "page, href='^/ix', treat_as_regex=['href'])\n"
        "    result = get_attributes_from_list(elements, attr='href')\n"
        "    # Step 3\n"
        "    return result\n"
    )
    assert code == expected

    # Defensive structural assertions on top of the exact-match above.
    assert "return result, True" not in code
    assert ", True" not in code
    # Nothing must follow the terminating return.
    assert code.rstrip().endswith("return result")


def test_replace_terminate_drops_success_only() -> None:
    """A `terminate` call carrying only `success` returns no value."""
    task_definition = _make_task_definition()
    assert (
        Recipe.replace_terminate("terminate(success=True)", task_definition)
        == "return "
    )


def test_replace_terminate_keeps_multiple_outputs_without_success() -> None:
    """Multiple outputs are preserved; only `success` is stripped."""
    task_definition = _make_task_definition()
    assert (
        Recipe.replace_terminate(
            "terminate(a=x, b=y, success=True)", task_definition
        )
        == "return x, y"
    )
