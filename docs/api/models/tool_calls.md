# Tool call data structures

!!! note "You might be looking for..."
    * If you're looking for information on the [`AIPrompt`
      ][conatus.models.inputs_outputs.prompt.AIPrompt] and [`AIResponse`
      ][conatus.models.inputs_outputs.response.AIResponse] classes, see
      [AI inputs and outputs: an overview](./aiprompt_airesponse.md).
    * If you're looking for information on the different types of [`AIMessage`
      ][conatus.models.inputs_outputs.messages.AIMessage] objects, see [AI messages](./messages.md).

This section describes the main classes for tool calls:

- [`AIToolCall`][conatus.models.inputs_outputs.tool_calls.AIToolCall], which is
  a data structure representing a tool call.
- [`ComputerUseAction`][conatus.models.inputs_outputs.tool_calls.ComputerUseAction],
  which is a data structure representing a tool call that uses the computer.

## Visual explanation

As always, visualization should help you understand the class hierarchy of the
messages:

[![Message class hierarchy](../../NarrativeSlides/NarrativeSlides.037.jpeg)](../../NarrativeSlides/NarrativeSlides.037.jpeg)

!!! note
    To make this section more readable, we're not showing the full
    path of the classes, but they can also be imported from the
    `conatus.models.inputs_outputs.tool_calls` module.

## Tool call specifications


::: conatus.models.inputs_outputs.tool_calls.AIToolCall
    options:
        show_root_full_path: false

## Computer use actions



::: conatus.models.inputs_outputs.tool_calls.ComputerUseAction
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUAction
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CULeftMouseDown
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CULeftMouseUp
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CULeftMouseClick
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CULeftMouseDoubleClick
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CULeftMouseTripleClick
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUMiddleClick
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CURightClick
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUBackClick
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUForwardClick
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUDrag
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUKeypress
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUKeypressHold
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUMove
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUScreenshot
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUScroll
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUType
    options:
        inherited_members: false
        show_root_full_path: false
::: conatus.models.inputs_outputs.tool_calls.CUWait
    options:
        inherited_members: false
        show_root_full_path: false
