::: conatus_llm.base.ModelConfig

::: conatus_llm.base.AIModelCallArgs

## Retrieve an AI model from a name

<!-- markdownlint-disable MD052 -->

We offer a few utilities to make it easier to create an
[AI model instance][conatus_llm.base.BaseAIModel] from a model name
(as a string):

- [`get_model_from_name`][conatus_llm.retrieval.get_model_from_name], which
  takes a model name and returns an
  [AI model instance][conatus_llm.base.BaseAIModel].
- [`get_model_from_provider`][conatus_llm.retrieval.get_model_from_provider],
  which takes a provider name and a model name, and returns an
  [AI model instance][conatus_llm.base.BaseAIModel].

<!-- markdownlint-enable MD052 -->

We do this by storing a few common model names in the `conatus_llm.names`
module.

::: conatus_llm.names.ModelName
::: conatus_llm.names.ModelType
::: conatus_llm.names.ProviderName
::: conatus_llm.names.unclean_model_names_to_model_name

## Retrieve an AI model from a name or provider

::: conatus_llm.retrieval.get_model_from_name
::: conatus_llm.retrieval.get_model_from_provider

## Retrieve model prices

::: conatus_llm.prices.calculate_cost
::: conatus_llm.prices.PricingStrategy
::: conatus_llm.prices.FlatPrice
::: conatus_llm.prices.CachedAwarePrice
::: conatus_llm.prices.MultiCachedPrice
::: conatus_llm.prices.TieredPrice
::: conatus_llm.prices.Tier
::: conatus_llm.prices.REGISTRY
