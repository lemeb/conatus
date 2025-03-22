"""Testing the modification of the state of an action."""

from conatus.actions.action import Action
from conatus.runtime.runtime import Runtime


class JustModify(Action):
    """Do nothing."""

    @Action.function
    def just_modify(self, var: str) -> None:
        """Do nothing.

        Args:
            var: The variable to modify.
        """
        self.force_variable_update(var)
        # We also test without a variable
        self.force_variable_update("not_the_var")


def test_force_variable_update() -> None:
    runtime = Runtime(
        actions=[JustModify(direct_execute=False)],
        starting_variables={"var": "value"},
    )
    _ = runtime.run(code_snippets=["just_modify(var)"])
    assert runtime.variables["var"].value_repr_history == [
        (0, ("'value'", None)),
        (1, ("'value'", None)),
    ]
