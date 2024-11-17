# ARL: Actions 🪫

☝️ **This page explains `Action` as a concept**.

- _If you're looking for the API Reference, please go here:
  [`Action` API Reference](../api/action.md)_

---

🧱 **Basic bricks**: The essential building block of ARL is an `Action`: a
modular piece of code that is meant to be called by an AI agent.

- If you’ve dabbled with AI agents before, an action is similar to a function
  call or a tool.
- An `Action` == a function in ARL.

**Examples of actions** include:

- going to a URL,
- sending an email,
- extract data from a webpage
- etc. You can define your own `Action`!

💪 **Strongly typed**: Actions define their inputs and outputs with explicit
types: typical types like `str`, `int`, or Conatus-provided types like `HTML` or
`Browser`.

In Python, an action roughly looks like this:

```python
# NOTE: VERY simplified. If you want to make your own action,
# please refer to "How-To: Make your custom Action"

class GoTo(Action):
    pythonic_name: str = "goto"
    inputs: ActionIn = ActionIn(
        ActionParam(name="url", type=str, required=True),
        ActionParam(name="browser", type=Browser, required=True, implicit=True),
        ActionParam(name="expects_dl", type=bool, required=False)
    )
    outputs: ActionOut = ActionOut(
        ActionParam(name="browser", type=Browser, implicit=True)
    )

    def setup() -> None:
        # Setup code...

    def execute(self, inputs: ActionIn) -> ActionOut:
        browser = inputs.get("browser")
        browser.goto(inputs.get("url"))
        # We can also define StateUpdate (see later in the doc)
        return ActionOut(browser)
```

Or, to put it graphically:

![ARL Actions](../NarrativeSlides/NarrativeSlides.008.jpeg)

Let's look at this in detail!

## Why do we need Actions? ✅

One of the key design philosophies in Conatus is that the **behavior of AI**
**agents needs to be bounded and modularized**. Actions are a key element to
make this happen.

- Actions are supposed to be independent from one another. You should design
  them that way.

🎁 **Actions are essentially a wrapper** around a strongly-typed function. In
fact, actions are meant to be used as functions, not as classes.

- Unless you are debugging, an `Action` is not going to be called through the
  Python library, but either through ARL or an AI agent. Both think of `Action`s
  as functions.

The `Action` class (alongside `ActionParam`, `ActionIn`, and `ActionOut`) is
here to:

- Ensure that the action can be properly executed,
- Perform setup actions if need be,
- Verify the input and output parameters conform to the typing of the actions.

**Note**: Soon, a `Recipe` will be able to be an action.

## Defining parameters with `ActionParam` 🪫

💝 **More wrappers!** `ActionParam`, `ActionIn` and `ActionOut` act as wrappers
around the input and the output of the action.

- `ActionParam` checks that every parameter is properly defined;
- `ActionIn` checks that the parameters work well together (e.g. they don't have
  the same name);
- `ActionOut` checks that the Action actually returns the right parameters, and
  also communicates additional information to the LLM (see below).

😭 **Do we need these wrappers?** Yes, we do. We're essentially implementing a
programming language, and these constructs help us do the job of a compiler.

## What are Actions? 🪫

### Actions are (kind of) functional 🪫

`setup()` (and maybe `setup_all()` for all instances of a class)

A subtlety is that ActionIn ≠ List[ActionParam]. The reason for it is that we
want inputs and outputs to be declarative...

ActionIn and ActionOut

CPUExecute and AIExecute
