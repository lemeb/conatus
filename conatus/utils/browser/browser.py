"""Browser utilities.

The original implementation of the browser was inspired by
[Globot](https://github.com/Globe-Engineer/globot) and
[WebVoyager](https://github.com/minorjerry/webvoyager). Thanks
to them.
"""


class Browser:
    """Browser instance class.

    Attributes:
    ----------
    headless: Whether the browser should be headless.
    """

    headless: bool
