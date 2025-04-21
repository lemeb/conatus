"""Tests for the action retrievability."""

import pandas as pd

from conatus import action
from conatus.actions.action import Action

################################################################################
# FIXTURES
################################################################################


class ActionTestPandas(Action):
    """Test action class #2"""

    maybe_df: pd.DataFrame | None = None

    @Action.function
    def action_function_2(self, new_df: pd.DataFrame) -> pd.DataFrame:
        """Test action function #2.0

        Args:
            new_df: A pandas DataFrame

        Returns:
            The same DataFrame
        """
        self.maybe_df = new_df
        return new_df


################################################################################
# TESTS
################################################################################


def test_agent_non_recipe_action_locals() -> None:
    """Test a non-recipe action is handled correctly."""

    @action
    def offending_action(  # pragma: no cover
        x: int,  # pyright: ignore[reportUnusedParameter]
    ) -> None:
        pass

    assert offending_action.get_maybe_recipe_retrievability_warnings(0) == (
        "\n⚠️IMPORTANT: You can run the agent, but you will NOT be able to "
        "write a recipe with it.\nThis is because you have at least one action "
        "that cannot be retrieved:\n\n- test_agent_non_recipe_action_locals."
        "<locals>.offending_action (1st in your list)\n  It is within the "
        "locals of a function. \n  You will not be able to write a recipe "
        "with it unless you move it outside of that function."
    )


def test_agent_non_recipe_action() -> None:
    """Test a non-recipe action is handled correctly."""
    offending_action = ActionTestPandas(direct_execute=False)
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
    _ = offending_action(new_df=df)
    assert offending_action.get_maybe_recipe_retrievability_warnings(0) == (
        "\n⚠️IMPORTANT: You can run the agent, but you will NOT be able to "
        "write a recipe with it.\nThis is because you have at least one "
        "action that cannot be retrieved:\n\n- ActionTestPandas (1st in your "
        "list)\n  Some of its attributes have changed, and these new "
        "attributes are not JSON serializable.\n  You will not be able to "
        "write a recipe with it unless you: \n    1. Do not perform any "
        "changes to the action's attributes before passing it to the agent, "
        "\n    2. If you do need to perform changes, make sure that the new "
        "values are JSON serializable."
    )
