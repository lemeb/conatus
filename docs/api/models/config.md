::: conatus.models.base.ModelConfig

::: conatus.models.base.AIModelCallArgs

## Retrieve an AI model from a name

<!-- markdownlint-disable MD052 -->

We offer a few utilities to make it easier to create an
[AI model instance][conatus.models.base.BaseAIModel] from a model name
(as a string):

- [`get_model_from_name`][conatus.models.retrieval.get_model_from_name], which
  takes a model name and returns an
  [AI model instance][conatus.models.base.BaseAIModel].
- [`get_model_from_provider`][conatus.models.retrieval.get_model_from_provider],
  which takes a provider name and a model name, and returns an
  [AI model instance][conatus.models.base.BaseAIModel].

<!-- markdownlint-enable MD052 -->

We do this by storing a few common model names in the `conatus.models.names`
module.

::: conatus.models.names.ModelName
::: conatus.models.names.ProviderName
::: conatus.models.retrieval.get_model_from_name
::: conatus.models.retrieval.get_model_from_provider

## Retrieve model prices

::: conatus.models.prices.ModelPrice
::: conatus.models.prices.prices_dict
