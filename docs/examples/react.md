<!-- markdownlint-disable MD041 -->

This is a simple example of a ReAct-style agent. The functionality is akin to a
"traditional" AI agent as offered by the traditional libraries: you can use
simple methods and assign them to an agent.

<!-- markdownlint-enable MD041 -->

Note here that we use the [`task`][conatus_core.tasks.decorator.task] construct to define the task
that we want the AI to accomplish.

## Dependencies <!-- 👍 -->

You will need to install the following dependencies:

```bash
pip/uv-add trafilatura duckduckgo_search currency_converter
```

## Example code <!-- 👍 -->

```python {title="ReAct agent"}
#! docs/examples/react_task.py
```
