# Printing AI messages

The [`AIModelPrintingMixin`][conatus.models.printing.AIModelPrintingMixin]
class is a mixin that is used to print messages during the AI model call.

This class is **not** meant to display the final response to the user,
but just to serve as an indicator of what is going on. After the AI model
call, the terminal is cleaned up.

The mixin offers three modes:

* `normal`: The default value. If the response is streamed, it will indicate
  to the user that we're getting chunks without displaying the full response.
* `preview`: If the response is streamed, it will display the response
  from the AI model as it being received.
* `silent`: We don't display anything to the standard output. Useful in
  scripts.
* `non_tty`: If the standard output is not a terminal, we use this mode.

## Screen casts

These video examples should show you how the mixin is used by higher-level
classes.

!!! warning

    The screen casts are slightly out-of-date: `AIPrompt.from_str` has
    been removed, and you should use the `AIPrompt` constructor directly
    instead.

### Normal mode

![Demo of normal mode](../../assets/720_mixin_normal.mov)

### Preview mode

![Demo of preview mode](../../assets/720_mixin_preview.mov)

### Silent mode

![Demo of silent mode](../../assets/720_mixin_silent.mov)

::: conatus.models.printing.AIModelPrintingMixin
