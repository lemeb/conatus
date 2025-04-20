Various conversion classes and methods to convert between Conatus's standardized
output and the native format of the AI provider.

For more information, see the [Models internals page](../../internals/models.md).

!!! warning "Converters are not part of the public API"

    The converters are not part of the public API. They are subject to change
    without warning. Do not be surprised if you find this page particularly
    messy.

## OpenAI Converters

### Chat Completions API

::: conatus.models.open_ai.cc_conversion

### Responses API

::: conatus.models.open_ai.response_conversion

## Anthropic Converters

::: conatus.models.anthropic.conversion

## Google Converters

::: conatus.models.google.conversion
