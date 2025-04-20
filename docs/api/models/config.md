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
::: conatus.models.names.ModelType
::: conatus.models.names.ProviderName
::: conatus.models.names.unclean_model_names_to_model_name

## Retrieve an AI model from a name or provider

::: conatus.models.retrieval.get_model_from_name
::: conatus.models.retrieval.get_model_from_provider

## Retrieve model prices

::: conatus.models.prices.calculate_cost
::: conatus.models.prices.PricingStrategy
::: conatus.models.prices.FlatPrice
::: conatus.models.prices.CachedAwarePrice
::: conatus.models.prices.MultiCachedPrice
::: conatus.models.prices.TieredPrice
::: conatus.models.prices.Tier
::: conatus.models.prices.REGISTRY
