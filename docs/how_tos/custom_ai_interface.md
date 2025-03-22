# Creating a custom AI interface 🪫

Conatus is designed to be extensible, and one way to extend it is to create a
custom [`BaseAIInterface`][conatus.agents.ai_interfaces.base.BaseAIInterface].

AI interfaces are the classes that handle the interaction between the agent and
the LLM. Another way to think of them is as a way to add a step to your agent.
In essence, they are a glorified prompt constructor.

Pre-loaded AI interfaces include:

- [`PlanningAIInterface`][conatus.agents.ai_interfaces.planning.PlanningAIInterface],
  which is used to plan the task.
- [`ExecutionAIInterface`][conatus.agents.ai_interfaces.execution.ExecutionAIInterface],
  which is used to execute the task.

But you can also create your own AI interfaces. This is useful if you want to
add a step to your agent that takes in the previous steps and the final answer,
and decides whether the answer is correct or not.

In this how-to, we'll see how to implement a reflection step in the agent that
takes in the previous steps and the current state, and decides whether the agent
should adjust.

<!-- markdownlint-disable MD013 -->

## The [`BaseAIInterface`][conatus.agents.ai_interfaces.base.BaseAIInterface] class 👍

<!-- markdownlint-enable MD013 -->

The [`BaseAIInterface`][conatus.agents.ai_interfaces.base.BaseAIInterface] class
is the abstract base class for all AI interfaces. It defines two methods that
you need to implement:

- [`run`][conatus.agents.ai_interfaces.base.BaseAIInterface.run]: This method
  takes no arguments, and returns an
  [`AIResponse`][conatus.models.inputs_outputs.response.AIResponse].
- [`arun`][conatus.agents.ai_interfaces.base.BaseAIInterface.arun]: This method
  takes no arguments, and returns an asynchronous [`AIResponse`
  ][conatus.models.inputs_outputs.response.AIResponse].

But this simplicity is somewhat deceptive.

<!-- markdownlint-disable MD013 -->

### The [`BaseAIInterface`][conatus.agents.ai_interfaces.base.BaseAIInterface] attributes 👍

<!-- markdownlint-enable MD013 -->

First, the two aforementioned methods heavily rely on the data passed to the
constructor of the AI interface. This constructor helps expose the following
attributes:

- [`task_definition`][conatus.agents.ai_interfaces.base.BaseAIInterface.task_definition]:
  The definition of the task, which is a
  [`TaskDefinition`][conatus.tasks.definition.TaskDefinition] object.
- [`task_config`][conatus.agents.ai_interfaces.base.BaseAIInterface.task_config]:
  The configuration of the task, which is a
  [`TaskConfig`][conatus.tasks.config.TaskConfig] object.
- [`model`][conatus.agents.ai_interfaces.base.BaseAIInterface.model]: The model
  to use for the AI interface, which is a
  [`BaseAIModel`][conatus.models.base.BaseAIModel] object.
- [`runtime`][conatus.agents.ai_interfaces.base.BaseAIInterface.runtime]: The
  runtime of the agent, which is a [`Runtime`][conatus.runtime.runtime.Runtime]
  object.

Together, these attributes allow the AI interface to access the necessary data
to make the prompt and process the response.

### The `make_prompt` and `process_ai_response` methods 👍

Second, even though
[`run`][conatus.agents.ai_interfaces.base.BaseAIInterface.run] and
[`arun`][conatus.agents.ai_interfaces.base.BaseAIInterface.arun] are abstract
methods, they have a "canonical" implementation that you can use as a template
to create your own AI interface. This canonical implementation is defined as
follows:

```python hl_lines="9-19"
# This code CANNOT be run as is, since it relies on the `make_prompt` and
# `process_ai_response` methods, which are not implemented.
from conatus.agents.ai_interfaces.base import BaseAIInterface
from conatus.models.inputs_outputs.response import AIResponse
from conatus.utils.run_async import run_async

class MyAIInterface(BaseAIInterface):

    def run(self) -> AIResponse:
        return run_async(self.arun())

    async def arun(self) -> AIResponse:
        prompt = self.make_prompt()
        raw_response = await (
            self.model.acall_stream(prompt)
            if self.task_config.stream
            else self.model.acall(prompt)
        )
        return self.process_ai_response(raw_response)
```

As you can see, the [`make_prompt`
][conatus.agents.ai_interfaces.base.BaseAIInterface.make_prompt] and the
[`process_ai_response`
][conatus.agents.ai_interfaces.base.BaseAIInterface.process_ai_response] methods
are used to make the prompt and process the response, respectively. These are
not technically abstract methods, but they will raise a
[`NotImplementedError`][NotImplementedError] if you don't override them.

## Preparing the prompt 👍

First, you need to prepare the prompt. This is done in the [`make_prompt`
][conatus.agents.ai_interfaces.base.BaseAIInterface.make_prompt] method.

This method should return an
[`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt] object. While the
structure of that class might seem daunting at first, it's actually quite simple
to instantiate:

```python
from conatus import AIPrompt

prompt = AIPrompt(
    system="This is a system (or developer) prompt.",
    user="This is a user message.",
)
```

Your only job is to prepare the two string parameters. Let's see how this is
done in practice.

### Creating a system message for a reflection step 👍

Let's say that you want to add a reflection step to your agent that does the
following:

- Takes in the previous steps and the current state.
- Decides whether the agent should continue or not.
- Adds instructions to the agent on how to adjust its behavior.

Let's say that we want to communicate this to the LLM. We could have a system
message that says something like:

```python
system_message = """
You are part of a state of the art multi-agent system that executes task for
the user. The distinctive feature of this system is that we control a secure
Python runtime. This means that you can use **Actions** (essentially functions),
and you can manipulate **variables** by passing them as references.

THINK OF THIS TASK LIKE A FUNCTION: you have inputs, and our goal is to return
the outputs as specified. Therefore, we want this task to be accomplished in a
way that is repeatable. The starting variables in the environment section are
essentially just an example of the inputs of the function.

Given the following steps and the current state, decide whether the agent should
continue or not. If it should continue, add instructions on how to adjust its
behavior.

Please respond in a JSON object with the following fields:
* `should_continue`: Whether the agent should continue or not. Should be a
  boolean.
* `instructions`: Instructions on how to adjust the agent's behavior. Should be
  a string.
"""
```

### Showing the previous steps and the current state 👍

Next, we need to prepare the user prompt. This will take the previous steps and
the current state, and format them in a way that is easy for the LLM to
understand.

Thankfully, the
[`BaseAIInterface`][conatus.agents.ai_interfaces.base.BaseAIInterface] class has
several methods that help with this.

For instance, the [`get_steps_so_far_xml`
][conatus.agents.ai_interfaces.base.BaseAIInterface.get_steps_so_far_xml] method
returns the previous steps in XML format, which is easy for the LLM to
understand.

We could do something like this:

```python hl_lines="9-16"
# This CANNOT be run as is.
from conatus import AIPrompt
from conatus.agents.ai_interfaces.base import BaseAIInterface

class ReflectionAIInterface(BaseAIInterface):

    # ...

    def make_prompt(self) -> AIPrompt:
        task_definition = self.get_task_definition_xml()
        steps_so_far = self.get_steps_so_far_xml()
        variables = self.get_all_variables_xml()
        return AIPrompt(
            system=system_message,
            user_prompt=f"{task_definition}\n\n{steps_so_far}\n\n{variables}",
        )
```

Now, `ReflectionAIInterface.make_prompt` will return an [`AIPrompt`
][conatus.models.inputs_outputs.prompt.AIPrompt] object with the system and user
prompts prepared. This can be safely passed to the LLM (e.g. [`OpenAIModel`
][conatus.models.open_ai.OpenAIModel]'s [`acall`
][conatus.models.open_ai.OpenAIModel.acall] or [`acall_stream`
][conatus.models.open_ai.OpenAIModel.acall_stream] methods).

## Processing the response 👍

Now, in this case, we have no guarantee that the response will be in the JSON
format we want. Therefore, we need to parse the response in the
`ReflectionAIInterface.process_ai_response` method.

```python hl_lines="9-22"
# This CANNOT be run as is.
from conatus.agents.ai_interfaces.base import BaseAIInterface
from conatus.models.inputs_outputs.response import AIResponse

class ReflectionAIInterface(BaseAIInterface):

    # ...

    def process_ai_response(self, raw_response: AIResponse) -> AIResponse:
        try:
            raw_instructions = json.loads(raw_response.message_received.all_text)
            instructions = {
                "should_continue": raw_instructions.get("should_continue", True),
                "instructions": raw_instructions.get("instructions", ""),
            }
        except json.JSONDecodeError:
            instructions = {"should_continue": True, "instructions": ""}

        raw_response.message_received = AIMessage.from_text(
            json.dumps(instructions)
        )
        return raw_response
```

As you can see, the [`process_ai_response`
][conatus.agents.ai_interfaces.base.BaseAIInterface.process_ai_response] checks
that the response is a valid JSON object. If it is not, it creates a default
response with the agent continuing to run. In any case, this guarantees that the
response is in the correct format. Classes that leverage this new AI interface
can thus assume that the response is in the correct format.

## Putting it all together 👍

Now, we can put it all together to create a new AI interface that takes in the
previous steps and the current state, and decides whether the agent should
continue or not.

```python
import json
import random

from conatus import task, action, AIPrompt
from conatus.agents.ai_interfaces.base import BaseAIInterface
from conatus.models.inputs_outputs.response import AIResponse
from conatus.utils.run_async import run_async

system_message = """
You are part of a state of the art multi-agent system that executes task for
the user. The distinctive feature of this system is that we control a secure
Python runtime. This means that you can use **Actions** (essentially functions),
and you can manipulate **variables** by passing them as references.

THINK OF THIS TASK LIKE A FUNCTION: you have inputs, and our goal is to return
the outputs as specified. Therefore, we want this task to be accomplished in a
way that is repeatable. The starting variables in the environment section are
essentially just an example of the inputs of the function.

Given the following steps and the current state, decide whether the agent should
continue or not. If it should continue, add instructions on how to adjust its
behavior.

Please respond in a JSON object with the following fields:
* `should_continue`: Whether the agent should continue or not. Should be a
  boolean.
* `instructions`: Instructions on how to adjust the agent's behavior. Should be
  a string.
"""

class ReflectionAIInterface(BaseAIInterface):

    def make_prompt(self) -> AIPrompt:
        task_definition = self.get_task_definition_xml()
        steps_so_far = self.get_steps_so_far_xml()
        variables = self.get_all_variables_xml()
        return AIPrompt(
            system=system_message,
            user=f"{task_definition}\n\n{steps_so_far}\n\n{variables}",
        )

    def process_ai_response(self, raw_response: AIResponse) -> AIResponse:
        try:
            raw_instructions = json.loads(raw_response.message_received.all_text)
            instructions = {
                "should_continue": raw_instructions.get("should_continue", True),
                "instructions": raw_instructions.get("instructions", ""),
            }
        except json.JSONDecodeError:
            instructions = {"should_continue": True, "instructions": ""}

        raw_response.message_received = AIMessage.from_text(
            json.dumps(instructions)
        )
        return raw_response

    def run(self) -> AIResponse:
        return run_async(self.arun())

    async def arun(self) -> AIResponse:
        prompt = self.make_prompt()
        raw_response = (
            await self.model.acall_stream(prompt)
            if self.task_config.stream
            else await self.model.acall(prompt)
        )
        return self.process_ai_response(raw_response)
```
