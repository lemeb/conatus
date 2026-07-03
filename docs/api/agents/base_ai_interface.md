# Base AI interface

!!! warning "For developers only"
    This section is addressed to developers who want to extend the
    [`BaseAIInterface`][conatus_core.agents.ai_interfaces.base.BaseAIInterface]
    class.

    End users should use classes such as [`PlanningAIInterface`
    ][conatus_core.agents.ai_interfaces.planning.PlanningAIInterface] or
    [`ExecutionAIInterface`
    ][conatus_core.agents.ai_interfaces.execution.ExecutionAIInterface] (see
    [AI interfaces](./ai_interfaces.md)).

## The Base AI Interface "contract"

<!-- markdownlint-disable MD052 -->
The general idea of an AI interface is to abstract the conversation between
the agent and the LLM. You give it a list of messages, and it will return a
[payload][conatus_core.agents.ai_interfaces.base.AIInterfacePayload] object, which
contains the response from the LLM, the cost, the finish reason, and potentially
a structured output. This is useful if you want to create a multi-step agent:
you can have an AI interface for the planning step, and another one for the
execution step.
<!-- markdownlint-enable MD052 -->

<!-- markdownlint-disable MD013 -->
### Anatomy of the [`run`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.run] method
<!-- markdownlint-enable MD013 -->

The [`BaseAIInterface`][conatus_core.agents.ai_interfaces.base.BaseAIInterface]
class exposes two methods:

* [`run`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.run]: This method
    takes a list of
    [`ConversationAIMessage`][conatus_llm.inputs_outputs.messages.ConversationAIMessage]
    objects, and returns an
    [`AIInterfacePayload`][conatus_core.agents.ai_interfaces.base.AIInterfacePayload]
    object.
* [`arun`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.arun]: This method
    is the asynchronous version of the
    [`run`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.run]
    method. It takes the same arguments as the
    [`run`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.run]
    method.

In practice, these two functions essentially follow a loop with (roughly) the following
steps:
<!-- markdownlint-disable MD052 -->
1. The interface makes a prompt with
   [`make_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_prompt].
   1. If this is the first turn of the conversation, the interface will use the
     [`make_first_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_first_prompt]
     method.
   2. Otherwise, it will use the
     [`make_new_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_new_prompt]
     method.
2. The interface calls the model with the
   [prompt][conatus_llm.inputs_outputs.prompt.AIPrompt], and gets a
   [response][conatus_llm.inputs_outputs.response.AIResponse].
3. That response is sent to the
   [`should_continue`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.should_continue]
   method to see if the conversation should continue.
4. If it should, the interface creates new conversation messages with
   [`make_new_messages`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_new_messages].
   This is particularly useful if you need to generate
   tool response messages. These new messages are added to the conversation
   history, and we are back to step 1.
5. If the conversation should not continue, the interface creates a payload
   with the response, the cost, and the finish reason.
   It uses the [`extract_result`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.extract_result]
   method to extract the structured output from the response, if any.
<!-- markdownlint-enable MD052 -->
### The methods to override

As you can see, as a developer, you can choose to override the following
methods:

* [**`make_prompt`**][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_prompt]:
    This method is tasked with assembling the prompt for the AI model.
* [**`make_first_prompt`**][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_first_prompt]:
    This method is tasked with assembling the prompt for the first turn of the conversation.
* [**`make_new_prompt`**][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_new_prompt]:
    This method is tasked with assembling the prompt for the new turn of the conversation.
* [**`make_new_messages`**][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_new_messages]:
    This method is tasked with assembling the new conversation messages.
* [**`should_continue`**][conatus_core.agents.ai_interfaces.base.BaseAIInterface.should_continue]:
    This method is tasked with deciding whether the conversation should continue.
* [**`extract_result`**][conatus_core.agents.ai_interfaces.base.BaseAIInterface.extract_result]:
    This method is tasked with extracting the structured output from the response.

!!! warning "Implement `make_prompt` or `make_first_prompt` + `make_new_prompt`"

    [`make_prompt`
    ][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_prompt], if not
    overridden, will call either [`make_first_prompt`
    ][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_first_prompt] or
    [`make_new_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_new_prompt],
    depending on whether this is the first turn of the conversation or not. By
    default, these two methods raise a [`NotImplementedError`
    ][NotImplementedError].

    This means you have a choice:

    * Implement
      [`make_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_prompt]
      and leave the other methods empty. This means that you will have to
      determine whether this is the first turn of the conversation or not,
      and assemble the prompt accordingly.
    * Implement [`make_first_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_first_prompt]
     and [`make_new_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_new_prompt]
     and leave [`make_prompt`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.make_prompt]
     empty.

## The AI Interface Payload

The [`AIInterfacePayload`][conatus_core.agents.ai_interfaces.base.AIInterfacePayload]
class is the class that contains the response from the LLM, the cost, and the
finish reason. Through its [`result`][conatus_core.agents.ai_interfaces.base.AIInterfacePayload.result]
attribute, it can also contain a specific structured output schema.

::: conatus_core.agents.ai_interfaces.base.AIInterfacePayload

## The AI Interface base class

::: conatus_core.agents.ai_interfaces.base.BaseAIInterface

## Hooking up the AI interface to a [`Task`][conatus_core.tasks.default.Task]

So far, we have seen the [`BaseAIInterface`][conatus_core.agents.ai_interfaces.base.BaseAIInterface]
class, which is the base class for all AI interfaces.
The [`BaseAIInterfaceWithTask`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask]
class is the base class for all AI interfaces that are linked to a
[`Task`][conatus_core.tasks.default.Task].

There are a few differences between the two classes:

* The [`BaseAIInterfaceWithTask`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask]
expects a
[`TaskDefinition`][conatus_core.tasks.definition.TaskDefinition] and a
[`TaskConfig`][conatus_core.tasks.config.TaskConfig] object.
* It exposes a long list of convenience methods to generate XML-like prompts.
This is very useful to communicate with the LLM about the task and the
variables. (See more below.)
* While the [`BaseAIInterface`][conatus_core.agents.ai_interfaces.base.BaseAIInterface]
  will stop the run if no tool calls are made, the
  [`BaseAIInterfaceWithTask`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask]
  will not stop the run by default, but essentially coerce the AI to properly
  call the `terminate` action.

### XML Convenience methods

The [`BaseAIInterfaceWithTask`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask]
class provides a few convenience methods to generate XML-like prompts.

!!! note "Not necessarily valid XML"
    These methods are not guaranteed to return valid XML. They are meant to
    be used as a guide to assemble the prompt.

These methods are:

* [**`get_docstrings_for_all_actions_xml`**][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_docstrings_for_all_actions_xml]:
    Get the docstrings for all actions in XML format.
* [**`get_task_inputs_xml`**][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_task_inputs_xml]:
    Get the task inputs in XML format.
* [**`get_task_outputs_xml`**][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_task_outputs_xml]:
    Get the task outputs in XML format.
* [**`get_task_description_xml`**][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_task_description_xml]:
    Get the task description in XML format.
* [**`get_task_definition_xml`**][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_task_definition_xml]:
    Get the task definition in XML format (which is really just the task
    description, the task inputs, and the task outputs).
* [**`get_all_variables_xml`**][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_all_variables_xml]:
    Get all variables in XML format.
* [**`get_steps_so_far_xml`**][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_steps_so_far_xml]:
    Get the steps so far in XML format (including pseudocode).
* [**`get_last_step_xml`**][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_last_step_xml]:
    Get the last step in XML format.

You can use the [`custom_xml`
][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.custom_xml]
method to generate XML-like prompts for your own needs.

### Other convenience methods

Other convenience methods are:

* [`get_one_variable_repr`][conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask.get_one_variable_repr]:
    Get a string representation of a single variable.
* [`get_tool_specifications`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.get_tool_specifications]:
    Get the tool specifications from the [`Runtime`][conatus_core.runtime.Runtime],
    with some filtering if `computer_use_mode` is enabled.

::: conatus_core.agents.ai_interfaces.base.BaseAIInterfaceWithTask
    options:
        inherited_members: false
