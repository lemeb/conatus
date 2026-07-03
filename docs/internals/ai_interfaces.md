<!-- markdownlint-disable MD041 -->

!!! warning "Work in progress"

    This page is a work in progress. Generally speaking, you should be able
    to find most of the information you need in the following pages:

    * [**AI interfaces API reference**](../api/agents/ai_interfaces.md)
    * [**Base AI interfaces API reference**](../api/agents/base_ai_interface.md)
    * [**How-to: create a custom AI interface**](../how_tos/custom_ai_interface.md)
    * [**Concept page: AI interfaces**](../explanation/ai_interfaces.md)

<!-- markdownlint-enable MD041 -->

## Prompt assembly helpers and variable/image representation <!-- 👍 -->

A major feature of AI interfaces in Conatus is the ability to _precisely_
construct context-rich prompts—often in semi-structured XML—using helpers
provided by
[`BaseAIInterfaceWithTask`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask].

### The XML-construction methods <!-- 👍 -->

You frequently encounter `.get_*_xml()` methods, each returning structured text
or token-part representations describing some facet of the task or environment:

- [`get_task_definition_xml`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_task_definition_xml]:
  Wraps the full user-defined task, expected inputs/outputs, etc.
- [`get_all_variables_xml`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_all_variables_xml]:
  Lists all variables in the current runtime state, including optional image
  parts if `include_images=True`.
- [`get_steps_so_far_xml`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_steps_so_far_xml]:
  Returns a code-style log of execution history up to this point.
- [`get_last_step_xml`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_last_step_xml]:
  Information on the most recent step, including code and output.
- [`get_docstrings_for_all_actions_xml`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_docstrings_for_all_actions_xml]:
  Details every action available, formatted (by default) for XML.
- [`get_modified_variables_xml`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_modified_variables_xml]:
  Isolates only the variables recently modified (often after tool calls).

The choice of XML is motivated by the fact that AI labs have found it to be an
[effective way to structure LLM prompts](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/use-xml-tags).

For more detail on these methods, see their respective docstrings in
[`BaseAIInterfaceWithTask`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask].

<!-- markdownlint-disable MD013 -->

## Conversation loop: turn handling, streaming vs. non-streaming, logging <!-- 👍 -->

<!-- markdownlint-enable MD013 -->

Every AI interface follows a managed **turn-based loop** orchestrated primarily
via [`BaseAIInterface`][conatus_core.agents.ai_interfaces.base.BaseAIInterface].
This loop is embodied in the
[`arun`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.arun] and
[`run`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.run] methods.

### The conversation turn logic <!-- 👍 -->

At a high level, the loop operates as follows (see
[`BaseAIInterface.arun`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.arun]):

1. **Prompt construction:** The interface generates an
   [`AIPrompt`][conatus_llm.inputs_outputs.prompt.AIPrompt] via
   [`make_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_prompt].
   - On first turn: calls
     [`make_first_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_first_prompt].
   - On subsequent turns: calls
     [`make_new_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_new_prompt].
     (The decision on which method to call is made in
     [`make_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_prompt]
     based on the value of
     [`turn_count`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.turn_count].)
2. **Model call:** The prompt is synchronously or asynchronously passed to the
   LLM ([`model.call`](../explanation/models.md), [`model.acall`],
   [`model.acall_stream`], etc.).
   - Streaming (chunked) vs. non-streaming is controlled via the `stream`
     parameter (see
     [`stream`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.stream]).
3. **Step decision:** The interface uses
   [`should_continue`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.should_continue]
   to decide if another loop is necessary (e.g., did we reach `max_turns`? Did
   we see a termination tool call?).
4. **New message generation:** If continuing, the interface may use
   [`make_new_messages`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_new_messages]
   to generate new messages (e.g. tool response messages).
5. **Logging:** Prompts and responses are logged by default via the
   [`FileWriter`][conatus_common.io.file.FileWriter] infrastructure, and cost is
   tracked. (See also:
   [`generate_prompt_response_callbacks`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.generate_prompt_response_callbacks],
   which is used to write logs to disk.)
6. **Result extraction:** The result is extracted from the response using
   [`extract_result`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.extract_result].
   This is then bundled into an
   [`AIInterfacePayload`][conatus_core.agents.ai_interfaces.base.AIInterfacePayload]
   object, which is returned from the
   [`arun`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.arun] method.

<!-- markdownlint-disable MD013 -->

## Relationship with Runtime: new-message handling and tool-response buffering <!-- 👍 -->

<!-- markdownlint-enable MD013 -->

For interfaces that are tied to a [`Runtime`][conatus_core.runtime.Runtime],
message handling extends beyond pure conversation:

- **Tool call execution:** After LLM suggests tool calls and/or code snippets,
  the interface executes them via
  [`Runtime.run`][conatus_core.runtime.runtime.Runtime.run]. This is done in the
  [`should_continue`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.should_continue]
  method.
- **Buffering responses:** Responses from tool execution (e.g., instances of
  [`ToolResponseAIMessage`][conatus_llm.inputs_outputs.messages.ToolResponseAIMessage])
  are buffered in the interface during
  [`should_continue`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.should_continue],
  and then retrieved in
  [`make_new_messages`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_new_messages]
  for injecting into the next prompt's conversation history.

## Model selection: precedence and logic <!-- 👍 -->

Selecting which LLM is used for a given AI interface follows a clear (and
flexible) **precedence order**.

Precedence in
[`BaseAIInterface.retrieve_model`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.retrieve_model]:

1. Explicit model passed via `task_config.preferred_model` (**highest
   priority**)
2. Explicit provider via `task_config.preferred_provider`
3. Model name set in `model_config`
4. Otherwise, fallback to the default
   ([`OpenAIModel`][conatus_llm.open_ai.OpenAIModel])

## Computer-use interface quirks <!-- 👍 -->

[`ComputerUseAIInterface`][conatus_core.agents.ai_interfaces.computer_use.ComputerUseAIInterface]
extends
[`ExecutionAIInterface`][conatus_core.agents.ai_interfaces.execution.ExecutionAIInterface],
with adjustments tailored to models (currently OpenAI) that support _native
computer-use actions_ (browsing, clicking, scrolling, etc.).

## Notable specifics of `ComputerUseAIInterface` <!-- 👍 -->

- Uses a computer-use-specific system prompt (`execution_cu_dev_message.txt`),
  which contains extra machine-usable instructions (e.g., "You may only use one
  browser at a time"…)
- Sets `computer_use_mode=True` so:
  - Only computer-use compatible tools/actions are exposed (see
    [`get_tool_specifications`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.get_tool_specifications])
  - The prompt assembly includes richer _perception_ (images, environment state)
    in messages
- The computer use models require that only _one_ computer-use environment (e.g.
  browser) be available at a time, enforced by
  `only_keep_one_computer_use_environment=True`
