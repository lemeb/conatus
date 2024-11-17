"""Pre-loaded browsing actions."""

from conatus.actions import ActionIn, ActionOut, ActionParam, BaseAction
from conatus.utils.browser import SimpleBrowser


class StartBrowser(BaseAction):
    """Start the browser.

    This action starts the browser. It is a wrapper around the `SimpleBrowser`
    class.

    Attributes:
        pythonic_name: The name of the action in Pythonic form.
        inputs: The inputs to the action.
        outputs: The outputs of the action.
    """

    pythonic_name: str = "start_browser"
    inputs: ActionIn = ActionIn()
    outputs: ActionOut = ActionOut(
        ActionParam(name="browser", type_=SimpleBrowser)
    )

    def execute(self, inputs: ActionIn) -> ActionOut:
        """Execute the action.

        This method starts the browser.

        Args:
            inputs: The inputs to the action.

        Returns:
            The outputs of the action.
        """
        SimpleBrowser(headless=False)
        _ = inputs, self  # Make pyright and ruff happy
        return ActionOut()
