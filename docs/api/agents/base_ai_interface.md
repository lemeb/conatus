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

Implementing the [`BaseAIInterface`][conatus.agents.ai_interfaces.base.BaseAIInterface]
class means implementing the following methods:

* [`run`][conatus.agents.ai_interfaces.base.BaseAIInterface.run]: This method
    is tasked with assembling the prompt, calling the model, and returning
    an AI response that can be processed by the agent.
* [`arun`][conatus.agents.ai_interfaces.base.BaseAIInterface.arun]: This method
    is the asynchronous version of the `run` method.

In practice, however, most AI interfaces rely on two additional methods when
implementing the `run` and `arun` methods:

* [`make_prompt`][conatus.agents.ai_interfaces.base.BaseAIInterface.make_prompt]:
    This method is tasked with assembling the prompt for the AI model.
* [`process_ai_response`][conatus.agents.ai_interfaces.base.BaseAIInterface.process_ai_response]:
    This method is tasked with processing the response from the AI model.

Implementing these two methods is optional, but encouraged. You might want
to look at the implementations of the pre-loaded AI interfaces (e.g.
[`PlanningAIInterface`][conatus.agents.ai_interfaces.planning.PlanningAIInterface]
and [`ExecutionAIInterface`
][conatus.agents.ai_interfaces.execution.ExecutionAIInterface]) for
inspiration.

Note that, because of the arguments of the `__init__` method, you will
have access to the following attributes:

* [`model`][conatus.agents.ai_interfaces.base.BaseAIInterface.model]: The
    model to use for the AI interface.
* [`runtime`][conatus.agents.ai_interfaces.base.BaseAIInterface.runtime]: The
    runtime state of the agent.
* [`task_definition`][conatus.agents.ai_interfaces.base.BaseAIInterface.task_definition]:
    The task definition of the agent.
* [`task_config`][conatus.agents.ai_interfaces.base.BaseAIInterface.task_config]:
    The task configuration of the agent.

## XML Convenience methods

The [`BaseAIInterface`][conatus.agents.ai_interfaces.base.BaseAIInterface]
class provides a few convenience methods to generate XML-like prompts.

!!! note "Not necessarily valid XML"
    These methods are not guaranteed to return valid XML. They are meant to
    be used as a guide to assemble the prompt.

These methods are:

* [`get_docstrings_for_all_actions_xml`][conatus.agents.ai_interfaces.base.BaseAIInterface.get_docstrings_for_all_actions_xml]
* [`get_task_inputs_xml`][conatus.agents.ai_interfaces.base.BaseAIInterface.get_task_inputs_xml]
* [`get_task_outputs_xml`][conatus.agents.ai_interfaces.base.BaseAIInterface.get_task_outputs_xml]
* [`get_task_definition_xml`][conatus.agents.ai_interfaces.base.BaseAIInterface.get_task_definition_xml]
* [`get_task_description_xml`][conatus.agents.ai_interfaces.base.BaseAIInterface.get_task_description_xml]
* [`get_all_variables_xml`][conatus.agents.ai_interfaces.base.BaseAIInterface.get_all_variables_xml]
* [`get_steps_so_far_xml`][conatus.agents.ai_interfaces.base.BaseAIInterface.get_steps_so_far_xml]
* [`get_last_step_xml`][conatus.agents.ai_interfaces.base.BaseAIInterface.get_last_step_xml]

You can use the [`custom_xml`
][conatus.agents.ai_interfaces.base.BaseAIInterface.custom_xml]
method to generate XML-like prompts for your own needs.

## Other convenience methods

Other convenience methods are:

* [`get_one_variable_repr`][conatus.agents.ai_interfaces.base.BaseAIInterface.get_one_variable_repr]:
    Get a string representation of a single variable.
* [`get_tool_specifications`][conatus.agents.ai_interfaces.base.BaseAIInterface.get_tool_specifications]:
    Get the tool specifications from the [`Runtime`][conatus.runtime.Runtime],
    with some filtering if `computer_use_mode` is enabled.

::: conatus.agents.ai_interfaces.base.BaseAIInterface
