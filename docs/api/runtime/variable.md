<!-- markdownlint-disable MD052 -->
## [`RuntimeVariable`][conatus_core.runtime.variable.RuntimeVariable]

[`RuntimeVariable`][conatus_core.runtime.variable.RuntimeVariable] is a wrapper
around a variable that offers the following niceties:

1. **Automatic type-hinting of the variable.** (Note that you can pass a
    [`type_hint`][conatus_core.runtime.variable.RuntimeVariable(type_hint)] to the
    constructor to override the type hint.)
2. **The variable can be updated over time** through the [`update`
    method][conatus_core.runtime.variable.RuntimeVariable.update]. (Note that you
    need to specify [the `step` argument
    ][conatus_core.runtime.variable.RuntimeVariable.update(step)], as it is not
    tracked automatically.)
3. **The variable history is tracked** in the [`value_repr_history`
    attribute][conatus_core.runtime.variable.RuntimeVariable.value_repr_history],
    and you can inspect the history of the variable over time through the
    [`repr_at_step`][conatus_core.runtime.variable.RuntimeVariable.repr_at_step]
    method. Note that this property returns a tuple of text and image
    representations. (See
    [Storing variable representations](#storing-variable-representations)
    for more details.)

### Storing variable representations

Variables can be represented in two ways: as text and as images.

By default, we use Python's built-in [`repr`][repr] function to store the
text representations of the variables. This is done both for historical
tracking, and because we send text data to the LLM. In order to avoid
prompts that are too long, we truncate the text representations of the
variables to a [maximum length of 300 characters
][conatus_core.runtime.variable.DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE]
by default. (This can be changed by setting the [`max_var_repr_len`
][conatus_core.runtime.variable.RuntimeVariable(max_var_repr_len)] argument in the
constructor.)

#### Customizing the repr of variables

Classes that want to provide a custom [`repr`][repr] method for the LLM
should follow the [`LLMReprProvider`
][conatus_core.runtime.variable.LLMReprProvider] protocol by implementing the
[`llm_repr`][conatus_core.runtime.variable.LLMReprProvider.llm_repr] method.

Classes that want to provide a custom image and text repr for the LLM
should follow the [`LLMImageReprProvider`
][conatus_core.runtime.variable.LLMImageReprProvider] protocol by implementing
the [`llm_image_repr`
][conatus_core.runtime.variable.LLMImageReprProvider.llm_image_repr] method.

### Handling new variable values

The [`update`][conatus_core.runtime.variable.RuntimeVariable.update] method
allows you to update the value of the variable at a given step.

If you are not sure about whether the variable has actually been updated,
you can use the [`skip_if_equal`
][conatus_core.runtime.variable.RuntimeVariable.update(skip_if_equal)]
argument.

### Examples

#### Handling a variable

```python
from conatus_core.runtime.variable import RuntimeVariable

# Equivalent to 'my_var = 1'
var = RuntimeVariable("my_var", 1)
var.update(2, step=10)

# And now you can inspect the history of the variable over time
assert var.value_repr_history == [
    (0, ("1", None)),
    (10, ("2", None)),
]
assert var.repr_at_step(0) == ("1", None)
assert var.repr_at_step(10) == ("2", None)
assert var.repr_at_step(4) == ("1", None)
```

#### Providing a custom repr for the LLM

```python
from conatus_core.runtime.variable import RuntimeVariable

class AnonymizedAPIKey:

    api_key: str

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def llm_repr(self) -> str:
        return self.api_key[:3] + "... (truncated)"

var = RuntimeVariable("my_var", AnonymizedAPIKey("1234567890"))
assert var.value_repr == ("123... (truncated)", None)
```

::: conatus_core.runtime.variable.RuntimeVariable
    options:
        parameter_headings: true
        summary: true

## Customized repr protocols

::: conatus_core.runtime.variable.LLMReprProvider

::: conatus_core.runtime.variable.LLMImageReprProvider

::: conatus_core.runtime.variable.llm_repr

## Default maximum lengths

::: conatus_common.common_constants.DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE

::: conatus_common.common_constants.DEFAULT_MAX_RESULT_REPR_LEN
