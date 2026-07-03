## [`RuntimeState`][conatus_core.runtime.state.RuntimeState]

At its most basic level, this class essentially stores two things:

1. **A dictionary of the currently available variables.** Each variable is
    a [`RuntimeVariable`
    ][conatus_core.runtime.variable.RuntimeVariable] object,
    which acts as a wrapper around the real thing.
2. **Every step that has been executed.** Each step is a
    [`RuntimeStateStep`][conatus_core.runtime.state.RuntimeStateStep] object,
    which contains a list of
    [`RuntimeInstruction`][conatus_core.runtime.instruction.RuntimeInstruction]
    objects. [^1] Note that instructions and steps are two different things,
    since we can execute multiple instructions in a single step.

[^1]: Technically, the type hint is a list of either
[`RuntimeJSONInstruction`
][conatus_core.runtime.instruction.RuntimeJSONInstruction] or
[`RuntimePythonInstruction`
][conatus_core.runtime.instruction.RuntimePythonInstruction], because some of the
attributes shared by both of these subclasses (e.g. `stdout_output`) have
default values and cannot be expressed in the [`RuntimeInstruction`
][conatus_core.runtime.instruction.RuntimeInstruction] superclass.

!!! note "[`Action`][toolslurp.action.Action]s are not stored in the state"

    [`RuntimeState`][conatus_core.runtime.state.RuntimeState] does not
    keep track of [`Action`][toolslurp.action.Action]s. This has to do with
    avoiding circular imports.

    [`Action`][toolslurp.action.Action]s need to be able to access the
    [`RuntimeState`][conatus_core.runtime.state.RuntimeState] if they
    want to modify it. This means that we can't import [`Action`
    ][toolslurp.action.Action] in this module.

    Therefore, [`RuntimeState`][conatus_core.runtime.state.RuntimeState]
    is a class that exists independently of the [`Runtime`
    ][conatus_core.runtime.runtime.Runtime], which needs access to
    [`Action`][toolslurp.action.Action]s to use them.

### Handling starting and unnamed variables

[`RuntimeState`][conatus_core.runtime.state.RuntimeState] also contains a
significant amount of machinery to handle variables that are given by the
user. The [`process_unstructured_inputs_or_outputs`
][conatus_core.runtime.state.RuntimeState.process_unstructured_inputs_or_outputs]
method is key to this.

The general idea is that the user is free to provide inputs with or without
names. In the latter case, we generate names for the variables according to
the type of the variable.

For instance, if the user provides two integers as an input, they will be
named `int_0` and `int_1`. We also keep track of these variable names, in
case we need to create more variables without having explicit names
attached to them.

The tracking of this scheme is done with the [`vars_fallback_counter`
][conatus_core.runtime.state.RuntimeState.vars_fallback_counter] attribute,
which is a [`Counter`][collections.Counter] that keeps track of the number
of variables that have been given a fallback name.

::: conatus_core.runtime.state.RuntimeState
    options:
        parameter_headings: true
        summary: true

## [`RuntimeStateStep`][conatus_core.runtime.state.RuntimeStateStep]

::: conatus_core.runtime.state.RuntimeStateStep
