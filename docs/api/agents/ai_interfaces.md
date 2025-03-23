# AI Interfaces

!!! info "For end-users"
    This section is addressed to end-users who want to use the AI interfaces.

    If you are a developer who wants to extend the AI interfaces, please refer
    to the [Base AI interface][conatus.agents.ai_interfaces.base.BaseAIInterface]
    section.

The AI interfaces are the classes that handle the interaction between the
agent and the LLM. They are responsible for formatting the prompt and processing
the response, but not for executing the actions.

This is very useful when we need to create an [`Agent`
][conatus.agents.default.Agent] that executes a [`Task`
][conatus.tasks.default.Task] in multiple steps. For instance, you might want
to start by planning the steps of the task, and then execute them one by one.
This requires two different prompts; this is where the AI interfaces come in
handy.

In this section, we will see the pre-loaded AI interfaces that come with
Conatus. If you need to create your own AI interface, you can extend the
[`BaseAIInterface`][conatus.agents.ai_interfaces.base.BaseAIInterface]
class.

## Planning AI interface

::: conatus.agents.ai_interfaces.planning.PlanningAIInterface
    options:
        members:
            - arun
            - run
            - make_prompt

## Execution AI interface

::: conatus.agents.ai_interfaces.execution.ExecutionAIInterface
    options:
        members:
            - instructions
            - arun
            - run
            - make_prompt
