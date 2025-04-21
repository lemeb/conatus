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

add_nodes_to_set_json_schema_with_refs = {
    "name": "add_nodes_to_set",
    "description": "Add nodes to a (potentially pre-existing) set.",
    "parameters": {
        "properties": {
            "browser": {"$ref": "#/$defs/browser_possible_variables"},
            "node_ids": {
                "title": "Node Ids",
                "description": "(type: set[int]) The ids of the nodes to add.",
                "anyOf": [
                    {
                        "description": (
                            "<No description> -- Items NEED to be distinct. "
                            "NO DUPLICATES."
                        ),
                        "items": {"type": "number"},
                        "type": "array",
                    },
                    {"$ref": "#/$defs/node_ids_possible_variables"},
                ],
            },
            "existing_set": {
                "description": (
                    "(type: set[conatus.utils.browser.dom.nodes.DOMNode] "
                    "(only existing variables) | None) The set to add the "
                    "nodes to. If not provided, a new set\nwill be created."
                ),
                "anyOf": [
                    {"$ref": "#/$defs/existing_set_possible_variables"},
                    {"type": "null"},
                ],
            },
            "return": {
                "description": (
                    "If you want this action to assign the return value to a "
                    "variable, pass the name of the variable in this `return` "
                    "parameter. If you pass a null value, we will create a "
                    "new variable automatically.\nThis is OPTIONAL. Only use "
                    "it if it makes sense."
                ),
                "anyOf": [
                    {"$ref": "#/$defs/possible_return_assignment"},
                    {"type": "null"},
                ],
            },
        },
        "required": ["browser", "node_ids", "existing_set", "return"],
        "type": "object",
        "$defs": {
            "browser_possible_variables": {
                "title": "browser_possible_variables",
                "description": (
                    "You can pass 'browser' by reference with a formatted "
                    "reference '<<var:{name}>>' to a variable compatible "
                    "with type 'conatus.utils.browser.simple.SimpleBrowser' "
                    "among ['test_var0'] -- Description for parameter "
                    "'browser': (type: conatus.utils.browser.simple."
                    "SimpleBrowser) The browser to use."
                ),
                "enum": ["<<var:test_var0>>"],
                "type": "string",
            },
            "existing_set_possible_variables": {
                "title": "existing_set_possible_variables",
                "description": (
                    "You can pass 'existing_set' by reference with a formatted "
                    "reference '<<var:{name}>>' to a variable compatible "
                    "with type 'set[conatus.utils.browser.dom.nodes.DOMNode] "
                    "(only existing variables) | None' among ['test_var0']"
                ),
                "enum": ["<<var:test_var0>>"],
                "type": "string",
            },
            "node_ids_possible_variables": {
                "title": "node_ids_possible_variables",
                "description": (
                    "You can pass 'node_ids' by reference with a formatted "
                    "reference '<<var:{name}>>' to a variable compatible "
                    "with type 'set[int]' among ['test_var0']"
                ),
                "enum": ["<<var:test_var0>>"],
                "type": "string",
            },
            "possible_return_assignment": {
                "title": "possible_return_assignment",
                "enum": ["test_var0"],
                "type": "string",
            },
        },
        "additionalProperties": False,
    },
    "strict": True,
}

add_nodes_to_set_json_schema_without_refs = {
    "name": "add_nodes_to_set",
    "description": "Add nodes to a (potentially pre-existing) set.",
    "parameters": {
        "properties": {
            "browser": {
                "title": "browser_possible_variables",
                "description": (
                    "You can pass 'browser' by reference with a formatted "
                    "reference '<<var:{name}>>' to a variable compatible "
                    "with type 'conatus.utils.browser.simple.SimpleBrowser' "
                    "among ['test_var0']"
                ),
                "enum": ["<<var:test_var0>>"],
                "type": "string",
            },
            "node_ids": {
                "title": "Node Ids",
                "description": "(type: set[int]) The ids of the nodes to add.",
                "anyOf": [
                    {
                        "items": {"type": "integer"},
                        "uniqueItems": True,
                        "type": "array",
                    },
                    {
                        "title": "node_ids_possible_variables",
                        "description": (
                            "You can pass 'node_ids' by reference with a "
                            "formatted reference '<<var:{name}>>' to a "
                            "variable compatible with type 'set[int]' "
                            "among ['test_var0']"
                        ),
                        "enum": ["<<var:test_var0>>"],
                        "type": "string",
                    },
                ],
            },
            "existing_set": {
                "description": (
                    "(type: set[conatus.utils.browser.dom.nodes.DOMNode] "
                    "(only existing variables) | None) The set to add the "
                    "nodes to. If not provided, a new set\nwill be created."
                ),
                "anyOf": [
                    {
                        "title": "existing_set_possible_variables",
                        "description": (
                            "You can pass 'existing_set' by reference with a "
                            "formatted reference '<<var:{name}>>' to a "
                            "variable compatible with type "
                            "'set[conatus.utils.browser.dom.nodes.DOMNode] "
                            "(only existing variables) | None' among "
                            "['test_var0']"
                        ),
                        "enum": ["<<var:test_var0>>"],
                        "type": "string",
                    },
                    {"type": "null"},
                ],
            },
            "return": {
                "description": (
                    "If you want this action to assign the return value to a "
                    "variable, pass the name of the variable in this `return` "
                    "parameter. If you pass a null value, we will create a "
                    "new variable automatically.\nThis is OPTIONAL. Only use "
                    "it if it makes sense."
                ),
                "anyOf": [
                    {
                        "title": "possible_return_assignment",
                        "enum": ["test_var0"],
                        "type": "string",
                    },
                    {"type": "null"},
                ],
            },
        },
        "required": ["browser", "node_ids", "return"],
        "type": "object",
    },
    "strict": False,
}

mock_fn_json_schema_with_refs = {
    "name": "mock_fn-<locals>-mock_fn",
    "description": "<No description>",
    "parameters": {
        "properties": {
            "x": {
                "title": "X",
                "description": (
                    "(type: tests.action_core.test_openai_schema."
                    "mock_fn.<locals>.TestTypedDict) "
                    "<No description>"
                ),
                "anyOf": [
                    {"$ref": "#/$defs/TestTypedDict"},
                    {"$ref": "#/$defs/x_possible_variables"},
                ],
            }
        },
        "required": ["x"],
        "type": "object",
        "$defs": {
            "TestTypedDict": {
                "title": "TestTypedDict",
                "type": "object",
                "properties": {
                    "x": {
                        "title": "X",
                        "items": {"type": "integer"},
                        "type": "array",
                    },
                    "y": {"title": "Y"},
                },
                "required": ["x", "y"],
            },
            "x_possible_variables": {
                "title": "x_possible_variables",
                "description": (
                    "You can pass 'x' by reference with a formatted reference "
                    "'<<var:{name}>>' to a variable compatible with type "
                    "'tests.action_core.test_openai_schema"
                    ".mock_fn.<locals>.TestTypedDict' "
                    "among ['test_var0']"
                ),
                "enum": ["<<var:test_var0>>"],
                "type": "string",
            },
        },
    },
    "strict": False,
}

mock_fn_json_schema_without_refs = {
    "name": "mock_fn-<locals>-mock_fn",
    "description": "<No description>",
    "parameters": {
        "properties": {
            "x": {
                "title": "X",
                "description": (
                    "(type: "
                    "tests.action_core.test_openai_schema"
                    ".mock_fn.<locals>.TestTypedDict) "
                    "<No description>"
                ),
                "anyOf": [
                    {
                        "title": "TestTypedDict",
                        "type": "object",
                        "properties": {
                            "x": {
                                "title": "X",
                                "items": {"type": "integer"},
                                "type": "array",
                            },
                            "y": {"title": "Y"},
                        },
                        "required": ["x", "y"],
                    },
                    {
                        "title": "x_possible_variables",
                        "description": (
                            "You can pass 'x' by reference with a formatted "
                            "reference '<<var:{name}>>' to a variable "
                            "compatible with type "
                            "'tests.action_core.test_openai_schema"
                            ".mock_fn.<locals>.TestTypedDict' "
                            "among ['test_var0']"
                        ),
                        "enum": ["<<var:test_var0>>"],
                        "type": "string",
                    },
                ],
            }
        },
        "required": ["x"],
        "type": "object",
    },
    "strict": False,
}
