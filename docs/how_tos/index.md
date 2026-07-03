# Conatus: How-To Guides <!-- 🪫 -->

WIP

## Customizing your agents <!-- 👍 -->

- [**Creating a custom AI interface / prompt**](custom_ai_interface.md): A
  step-by-step guide to create a custom [`AIInterface`
  ][conatus_core.agents.ai_interfaces.base.BaseAIInterface]. Think of this as a way
  to add a step to your agent. In this how-to, we'll see how to implement a
  reflection step in the agent that takes in the previous steps and the final
  answer, and decides whether the answer is correct or not.

## AI providers and models <!-- 👍 -->

- [**Adding a new AI provider**](add_ai_provider.md): A step-by-step guide to
  extend the [`BaseAIModel`][conatus_llm.base.BaseAIModel] class to support a
  new AI provider.
