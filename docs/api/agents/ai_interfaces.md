!!! info "For end-users"
    This section is addressed to end-users who want to use the AI interfaces.

    If you are a developer who wants to extend the AI interfaces, please refer
    to the [Base AI interface][conatus_core.agents.ai_interfaces.base.BaseAIInterface]
    section.

The AI interfaces are the classes that handle a conversation between the
[`Agent`][conatus_core.agents.base.Agent] and the LLM. Here, conversation can mean
a single turn, or multiple turns. This abstracted away by the [`run`
][conatus_core.agents.ai_interfaces.base.BaseAIInterface.run]
and [`arun`][conatus_core.agents.ai_interfaces.base.BaseAIInterface.arun] methods:
you just need to pass a list of messages, and the AI interface will take care
of the rest.

Ultimately, the AI interface will return an [`AIInterfacePayload`
][conatus_core.agents.ai_interfaces.base.AIInterfacePayload] object, which contains
the response from the LLM, the cost, and the finish reason. Through its
[`result`][conatus_core.agents.ai_interfaces.base.AIInterfacePayload.result]
attribute, it can also contain a specific structured output schema.

### Why is this useful?

When we need to create an [`Agent`][conatus_core.agents.base.Agent] that executes
a [`Task`][conatus_core.tasks.default.Task] in multiple steps, we need to use two
different prompts. For instance, you might want to start by planning the steps
of the task, and then execute them one by one. This requires two different
prompts; this is where the AI interfaces come in handy.

In this section, we will see the pre-loaded AI interfaces that come with
Conatus:

* [**`PlainAIInterface`**][conatus_core.agents.ai_interfaces.plain.PlainAIInterface],
which is a simple AI interface that can be used for very simple interactions.
* [**`ReactAIInterface`**][conatus_core.agents.ai_interfaces.react.ReactAIInterface],
which is a ReAct-style AI interface that can be used to execute a
[`Task`][conatus_core.tasks.default.Task].
* [**`PlanningAIInterface`**][conatus_core.agents.ai_interfaces.planning.PlanningAIInterface],
which connects to a [`Runtime`][conatus_core.runtime.Runtime] object, and is used
to plan the steps of a [`Task`][conatus_core.tasks.default.Task].
* [**`ExecutionAIInterface`**][conatus_core.agents.ai_interfaces.execution.ExecutionAIInterface],
which also connects to a [`Runtime`][conatus_core.runtime.Runtime] object,
and is used to execute the steps of a [`Task`][conatus_core.tasks.default.Task].
* [**`ComputerUseAIInterface`**
][conatus_core.agents.ai_interfaces.computer_use.ComputerUseAIInterface],
which is used to leverage the computer-use abilities of LLMs.

<!-- markdownlint-disable MD052 -->
If you need to create your own AI interface, you can extend the
[`BaseAIInterface`][conatus_core.agents.ai_interfaces.base.BaseAIInterface]
class. For more information, see the [Base AI interface API
][conatus_core.agents.ai_interfaces.base.BaseAIInterface] section, or the
[How-to on custom AI interfaces](../../how_tos/custom_ai_interface.md)
section.
<!-- markdownlint-enable MD052 -->

::: conatus_core.agents.ai_interfaces.plain.PlainAIInterface
    options:
        members:
            - arun
            - run

::: conatus_core.agents.ai_interfaces.react.ReactAIInterface
    options:
        members:
            - arun
            - run

::: conatus_core.agents.ai_interfaces.planning.PlanningAIInterface
    options:
        members:
            - arun
            - run

::: conatus_core.agents.ai_interfaces.execution.ExecutionAIInterface
    options:
        members:
            - instructions
            - arun
            - run

::: conatus_core.agents.ai_interfaces.computer_use.ComputerUseAIInterface
    options:
        members:
            - arun
            - run
