# Base AI interface

!!! warning "For developers only"
    This section is addressed to developers who want to extend the
    [`BaseAIInterface`][conatus.agents.ai_interfaces.base.BaseAIInterface]
    class.

    End users should use classes such as [`PlanningAIInterface`
    ][conatus.agents.ai_interfaces.planning.PlanningAIInterface] or
    [`ExecutionAIInterface`
    ][conatus.agents.ai_interfaces.execution.ExecutionAIInterface] (see
    [AI interfaces](./ai_interfaces.md)).

## The Base AI Interface "contract"

<!-- markdownlint-disable MD052 -->
The general idea of an AI interface is to abstract the conversation between
the agent and the LLM. You give it a list of messages, and it will return a
[payload][conatus.agents.ai_interfaces.base.AIInterfacePayload] object, which
contains the response from the LLM, the cost, the finish reason, and potentially
a structured output. This is useful if you want to create a multi-step agent:
you can have an AI interface for the planning step, and another one for the
execution step.
<!-- markdownlint-enable MD052 -->

<!-- markdownlint-disable MD013 -->
### Anatomy of the [`run`][conatus.agents.ai_interfaces.base.BaseAIInterface.run] method
<!-- markdownlint-enable MD013 -->

The [`BaseAIInterface`][conatus.agents.ai_interfaces.base.BaseAIInterface]
class exposes two methods:

* [`run`][conatus.agents.ai_interfaces.base.BaseAIInterface.run]: This method
    takes a list of
    [`ConversationAIMessage`][conatus.models.inputs_outputs.messages.ConversationAIMessage]
    objects, and returns an
    [`AIInterfacePayload`][conatus.agents.ai_interfaces.base.AIInterfacePayload]
    object.
* [`arun`][conatus.agents.ai_interfaces.base.BaseAIInterface.arun]: This method
    is the asynchronous version of the
    [`run`][conatus.agents.ai_interfaces.base.BaseAIInterface.run]
    method. It takes the same arguments as the
    [`run`][conatus.agents.ai_interfaces.base.BaseAIInterface.run]
    method.

In practice, these two functions essentially follow a loop with (roughly) the following
steps:
<!-- markdownlint-disable MD052 -->
1. The interface makes a prompt with
   [`make_prompt`][conatus.agents.ai_interfaces.base.BaseAIInterface.make_prompt].
   1. If this is the first turn of the conversation, the interface will use the
     [`make_first_prompt`][conatus.agents.ai_interfaces.base.BaseAIInterface.make_first_prompt]
     method.
   2. Otherwise, it will use the
     [`make_new_prompt`][conatus.agents.ai_interfaces.base.BaseAIInterface.make_new_prompt]
     method.
2. The interface calls the model with the
   [prompt][conatus.models.inputs_outputs.prompt.AIPrompt], and gets a
   [response][conatus.models.inputs_outputs.response.AIResponse].
3. That response is sent to the
   [`should_continue`][conatus.agents.ai_interfaces.base.BaseAIInterface.should_continue]
   method to see if the conversation should continue.
4. If it should, the interface creates new conversation messages with
   [`make_new_messages`][conatus.agents.ai_interfaces.base.BaseAIInterface.make_new_messages].
   This is particularly useful if you need to generate
   tool response messages. These new messages are added to the conversation
   history, and we are back to step 1.
5. If the conversation should not continue, the interface creates a payload
   with the response, the cost, and the finish reason.
   It uses the [`extract_result`][conatus.agents.ai_interfaces.base.BaseAIInterface.extract_result]
   method to extract the structured output from the response, if any.
<!-- markdownlint-enable MD052 -->
### The methods to override

As you can see, as a developer, you can choose to override the following
methods:

* [**`make_prompt`**][conatus.agents.ai_interfaces.base.BaseAIInterface.make_prompt]:
    This method is tasked with assembling the prompt for the AI model.
* [**`make_first_prompt`**][conatus.agents.ai_interfaces.base.BaseAIInterface.make_first_prompt]:
    This method is tasked with assembling the prompt for the first turn of the conversation.
* [**`make_new_prompt`**][conatus.agents.ai_interfaces.base.BaseAIInterface.make_new_prompt]:
    This method is tasked with assembling the prompt for the new turn of the conversation.
* [**`make_new_messages`**][conatus.agents.ai_interfaces.base.BaseAIInterface.make_new_messages]:
    This method is tasked with assembling the new conversation messages.
* [**`should_continue`**][conatus.agents.ai_interfaces.base.BaseAIInterface.should_continue]:
    This method is tasked with deciding whether the conversation should continue.
* [**`extract_result`**][conatus.agents.ai_interfaces.base.BaseAIInterface.extract_result]:
    This method is tasked with extracting the structured output from the response.

!!! warning "Implement `make_prompt` or `make_first_prompt` + `make_new_prompt`"

    [`make_prompt`
    ][conatus.agents.ai_interfaces.base.BaseAIInterface.make_prompt], if not
    overridden, will call either [`make_first_prompt`
    ][conatus.agents.ai_interfaces.base.BaseAIInterface.make_first_prompt] or
    [`make_new_prompt`][conatus.agents.ai_interfaces.base.BaseAIInterface.make_new_prompt],
    depending on whether this is the first turn of the conversation or not. By
    default, these two methods raise a [`NotImplementedError`
    ][NotImplementedError].

    This means you have a choice:

    * Implement
      [`make_prompt`][conatus.agents.ai_interfaces.base.BaseAIInterface.make_prompt]
      and leave the other methods empty. This means that you will have to
      determine whether this is the first turn of the conversation or not,
      and assemble the prompt accordingly.
    * Implement [`make_first_prompt`][conatus.agents.ai_interfaces.base.BaseAIInterface.make_first_prompt]
     and [`make_new_prompt`][conatus.agents.ai_interfaces.base.BaseAIInterface.make_new_prompt]
     and leave [`make_prompt`][conatus.agents.ai_interfaces.base.BaseAIInterface.make_prompt]
     empty.

## The AI Interface Payload

The [`AIInterfacePayload`][conatus.agents.ai_interfaces.base.AIInterfacePayload]
class is the class that contains the response from the LLM, the cost, and the
finish reason. Through its [`result`][conatus.agents.ai_interfaces.base.AIInterfacePayload.result]
attribute, it can also contain a specific structured output schema.

::: conatus.agents.ai_interfaces.base.AIInterfacePayload

## The AI Interface base class

::: conatus.agents.ai_interfaces.base.BaseAIInterface

## Hooking up the AI interface to a [`Runtime`][conatus.runtime.Runtime]

So far, we have seen the [`BaseAIInterface`][conatus.agents.ai_interfaces.base.BaseAIInterface]
class, which is the base class for all AI interfaces.
The [`BaseAIInterfaceWithRuntime`][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime]
class is the base class for all AI interfaces that are linked to a
[`Runtime`][conatus.runtime.Runtime].

There are a few differences between the two classes:

* The [`BaseAIInterfaceWithRuntime`][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime]
needs a [`Runtime`][conatus.runtime.Runtime] object, which is passed to the
constructor. It also expects a
[`TaskDefinition`][conatus.tasks.definition.TaskDefinition] and a
[`TaskConfig`][conatus.tasks.config.TaskConfig] object, since they are generally
used together.
* It exposes a long list of convenience methods to generate XML-like prompts.
This is very useful to communicate with the LLM about the task and the
variables. (See more below.)
* It returns a [`AIInterfaceWithRuntimePayload`][conatus.agents.ai_interfaces.base.AIInterfaceWithRuntimePayload]
object, which contains not only the response from the LLM, the cost,
the finish reason, and the structured output, but also the current state
of the [`Runtime`][conatus.runtime.Runtime].

<!-- markdownlint-disable MD013 -->
### The [`AIInterfaceWithRuntimePayload`][conatus.agents.ai_interfaces.base.AIInterfaceWithRuntimePayload] class
<!-- markdownlint-enable MD013 -->

::: conatus.agents.ai_interfaces.base.AIInterfaceWithRuntimePayload
    options:
        inherited_members: false

### XML Convenience methods

The [`BaseAIInterfaceWithRuntime`][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime]
class provides a few convenience methods to generate XML-like prompts.

!!! note "Not necessarily valid XML"
    These methods are not guaranteed to return valid XML. They are meant to
    be used as a guide to assemble the prompt.

These methods are:

* [**`get_docstrings_for_all_actions_xml`**][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime.get_docstrings_for_all_actions_xml]:
    Get the docstrings for all actions in XML format.
* [**`get_task_inputs_xml`**][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime.get_task_inputs_xml]:
    Get the task inputs in XML format.
* [**`get_task_outputs_xml`**][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime.get_task_outputs_xml]:
    Get the task outputs in XML format.
* [**`get_task_description_xml`**][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime.get_task_description_xml]:
    Get the task description in XML format.
* [**`get_task_definition_xml`**][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime.get_task_definition_xml]:
    Get the task definition in XML format (which is really just the task
    description, the task inputs, and the task outputs).
* [**`get_all_variables_xml`**][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime.get_all_variables_xml]:
    Get all variables in XML format.
* [**`get_steps_so_far_xml`**][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime.get_steps_so_far_xml]:
    Get the steps so far in XML format (including pseudocode).
* [**`get_last_step_xml`**][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime.get_last_step_xml]:
    Get the last step in XML format.

You can use the [`custom_xml`
][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime.custom_xml]
method to generate XML-like prompts for your own needs.

### Other convenience methods

Other convenience methods are:

* [`get_one_variable_repr`][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime.get_one_variable_repr]:
    Get a string representation of a single variable.
* [`get_tool_specifications`][conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime.get_tool_specifications]:
    Get the tool specifications from the [`Runtime`][conatus.runtime.Runtime],
    with some filtering if `computer_use_mode` is enabled.

::: conatus.agents.ai_interfaces.base.BaseAIInterfaceWithRuntime
    options:
        inherited_members: false
