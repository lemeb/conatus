"""Fixtures for JSON Schema."""

browser_scroll_json_schema_with_refs = {
    "name": "browser_scroll",
    "description": (
        "Scroll the browser.\n\n"
        "Unless you know what you are doing, "
        "you should use the `magnitude_relative`\nargument."
    ),
    "parameters": {
        "properties": {
            "browser": {"$ref": "#/$defs/browser_possible_variables"},
            "direction": {
                "title": "Direction",
                "description": (
                    "(type: Literal['up', 'down', "
                    "'left', 'right']) The direction to scroll."
                ),
                "anyOf": [
                    {"enum": ["up", "down", "left", "right"], "type": "string"},
                    {"$ref": "#/$defs/direction_possible_variables"},
                ],
            },
            "magnitude_px": {
                "title": "Magnitude Px",
                "description": "(type: int | None) The magnitude to scroll.",
                "anyOf": [
                    {"type": "number"},
                    {"$ref": "#/$defs/magnitude_px_possible_variables"},
                    {"type": "null"},
                ],
            },
            "magnitude_relative": {
                "title": "Magnitude Relative",
                "description": (
                    "(type: float | None) The "
                    "magnitude to scroll relative to the current\n"
                    "viewport size."
                ),
                "anyOf": [
                    {"type": "number"},
                    {"$ref": "#/$defs/magnitude_relative_possible_variables"},
                    {"type": "null"},
                ],
            },
            "wait_for_load": {
                "title": "Wait For Load",
                "description": (
                    "(type: bool) Whether to wait for the page to load. "
                    "Defaults to `True`.\nIf you consider the scroll as an "
                    "significant event, put `True`. If\nyou consider the "
                    "scroll as a small event, put `False`. -- Default: True"
                ),
                "anyOf": [
                    {"type": "boolean"},
                    {"$ref": "#/$defs/wait_for_load_possible_variables"},
                    {"type": "null"},
                ],
            },
        },
        "required": [
            "browser",
            "direction",
            "magnitude_px",
            "magnitude_relative",
            "wait_for_load",
        ],
        "type": "object",
        "$defs": {
            "browser_possible_variables": {
                "title": "browser_possible_variables",
                "description": (
                    "You can pass 'browser' by reference with "
                    "a formatted reference '<<var:{name}>>' to a variable "
                    "compatible with type 'conatus.utils.browser.simple."
                    "SimpleBrowser' among ['test_var0'] -- Description for "
                    "parameter 'browser': (type: conatus.utils.browser.simple."
                    "SimpleBrowser) The browser to use."
                ),
                "enum": ["<<var:test_var0>>"],
                "type": "string",
            },
            "direction_possible_variables": {
                "title": "direction_possible_variables",
                "description": (
                    "You can pass 'direction' by reference with a formatted "
                    "reference '<<var:{name}>>' to a variable compatible "
                    "with type 'Literal['up', 'down', 'left', 'right']' "
                    "among ['test_var0']"
                ),
                "enum": ["<<var:test_var0>>"],
                "type": "string",
            },
            "magnitude_px_possible_variables": {
                "title": "magnitude_px_possible_variables",
                "description": (
                    "You can pass 'magnitude_px' by reference with a "
                    "formatted reference '<<var:{name}>>' to a variable "
                    "compatible with type 'int | None' among ['test_var0']"
                ),
                "enum": ["<<var:test_var0>>"],
                "type": "string",
            },
            "magnitude_relative_possible_variables": {
                "title": "magnitude_relative_possible_variables",
                "description": (
                    "You can pass 'magnitude_relative' by reference with a "
                    "formatted reference '<<var:{name}>>' to a variable "
                    "compatible with type 'float | None' among ['test_var0']"
                ),
                "enum": ["<<var:test_var0>>"],
                "type": "string",
            },
            "wait_for_load_possible_variables": {
                "title": "wait_for_load_possible_variables",
                "description": (
                    "You can pass 'wait_for_load' by reference with a "
                    "formatted reference '<<var:{name}>>' to a variable "
                    "compatible with type 'bool' among ['test_var0']"
                ),
                "enum": ["<<var:test_var0>>"],
                "type": "string",
            },
        },
        "additionalProperties": False,
    },
    "strict": True,
}

browser_scroll_json_schema_without_refs = {
    "name": "browser_scroll",
    "description": (
        "Scroll the browser.\n\n"
        "Unless you know what you are doing, "
        "you should use the `magnitude_relative`\nargument."
    ),
    "parameters": {
        "properties": {
            "browser": {
                "title": "browser_possible_variables",
                "description": (
                    "You can pass 'browser' by reference with "
                    "a formatted reference '<<var:{name}>>' to a variable "
                    "compatible with type 'conatus.utils.browser.simple."
                    "SimpleBrowser' among ['test_var0']"
                ),
                "enum": ["<<var:test_var0>>"],
                "type": "string",
            },
            "direction": {
                "title": "Direction",
                "description": (
                    "(type: Literal['up', 'down', 'left', 'right']) "
                    "The direction to scroll."
                ),
                "anyOf": [
                    {"enum": ["up", "down", "left", "right"], "type": "string"},
                    {
                        "title": "direction_possible_variables",
                        "description": (
                            "You can pass 'direction' by reference with "
                            "a formatted reference '<<var:{name}>>' to a "
                            "variable compatible with type "
                            "'Literal['up', 'down', 'left', 'right']' "
                            "among ['test_var0']"
                        ),
                        "enum": ["<<var:test_var0>>"],
                        "type": "string",
                    },
                ],
            },
            "magnitude_px": {
                "title": "Magnitude Px",
                "description": ("(type: int | None) The magnitude to scroll."),
                "anyOf": [
                    {"type": "number"},
                    {
                        "title": "magnitude_px_possible_variables",
                        "description": (
                            "You can pass 'magnitude_px' by reference with "
                            "a formatted reference '<<var:{name}>>' to a "
                            "variable compatible with type 'int | None' "
                            "among ['test_var0']"
                        ),
                        "enum": ["<<var:test_var0>>"],
                        "type": "string",
                    },
                    {"type": "null"},
                ],
            },
            "magnitude_relative": {
                "title": "Magnitude Relative",
                "description": (
                    "(type: float | None) The "
                    "magnitude to scroll relative to the current\n"
                    "viewport size."
                ),
                "anyOf": [
                    {"type": "number"},
                    {
                        "title": "magnitude_relative_possible_variables",
                        "description": (
                            "You can pass 'magnitude_relative' by reference "
                            "with a formatted reference '<<var:{name}>>' to a "
                            "variable compatible with type 'float | None' "
                            "among ['test_var0']"
                        ),
                        "enum": ["<<var:test_var0>>"],
                        "type": "string",
                    },
                    {"type": "null"},
                ],
            },
            "wait_for_load": {
                "title": "Wait For Load",
                "description": (
                    "(type: bool) Whether to wait for the page to load. "
                    "Defaults to `True`.\nIf you consider the scroll as an "
                    "significant event, put `True`. If\nyou consider the "
                    "scroll as a small event, put `False`. -- Default: True"
                ),
                "anyOf": [
                    {"type": "boolean"},
                    {
                        "title": "wait_for_load_possible_variables",
                        "description": (
                            "You can pass 'wait_for_load' by reference with "
                            "a formatted reference '<<var:{name}>>' to a "
                            "variable compatible with type 'bool' among "
                            "['test_var0']"
                        ),
                        "enum": ["<<var:test_var0>>"],
                        "type": "string",
                    },
                    {"type": "null"},
                ],
            },
        },
        "required": [
            "browser",
            "direction",
            "magnitude_px",
            "magnitude_relative",
            "wait_for_load",
        ],
        "type": "object",
        "additionalProperties": False,
    },
    "strict": True,
}
