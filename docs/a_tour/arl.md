# A tour of Conatus (3/4): Agent Routine Language (ARL) <!-- 🚧 -->

**This page is part of [A tour of Conatus](./index.md)**, which explains the
core concepts of Conatus.

- _If you're looking for a short tutorial, please go here:
  [Tutorial: Conatus in 5 minutes](../tutorials/intro.md)_
- _If you're looking for how-tos for some of the use cases we solve, please go
  here: [Conatus: How-To Guides](../how_tos/index.md)_
- _If you're looking for the API Reference, please go here:
  [Conatus API Reference](../api/index.md)_

Previous entry: [_A tour of Conatus: Recipes_](recipes.md) Next entry:
[_A tour of Conatus: Recipe Auto Write (RAW)_](raw.md)

---

💡 **The core idea**: We think that **AI agents need their own programming
language**.

This is, in a way, what CYOA agents do when they try to choose from pre-defined
actions. We want to push that logic to its natural conclusion.

What should such a programming language look like? We can find our answer by
modifying our earlier graph:

![ARL Design Goals](../NarrativeSlides/NarrativeSlides.006.jpeg)

We can derive three design goals:

1. It should be **easy for AI agents to write** in this programming language.
2. It should be **easy for computers to execute** code written in this
   programming language.
3. It should be **easy for human beings to review** code written in this
   programming language.

We think we found it. We call it **Agent Recipe Language (ARL)**.

## The main features of ARL <!-- ✅-->

ARL looks like this:

![ARL Feature Overview](../NarrativeSlides/NarrativeSlides.007.jpeg)

Let's go through each feature depicted in this image:

- **Pythonic syntax**: ARL is not valid Python code. But it has valid syntax:
  ARL code is parsed and processed entirely through Python's AST library.
  - **Sugar around Python**: ARL is expanded to Python, and then executed.
- **Implicit variables**: When variables can be passed implicitly through the
  program (e.g. a reference to a browser instance), we hide it from the final
  code.
- **Easy to read**: The last two points make ARL programs much more concise than
  equivalent Python code.
- **Only pre-defined functions**: ARL can only call functions (or actions) that
  have been explicitly mentioned in the `Recipefile`. This gives formal security
  behavior.
- **Explicit, strongly typed outputs**: Outputs from ARL recipes are explicitly
  known at the end of file.
- **Automatic comments** _(optional)_: If enabled, AI can generate comments in
  ARL programs at write time.

**ARL is easy for AI agents to write**:

- AI agents only have pre-defined functions to choose from, and they can do so
  one step at a time.
- The syntax is simplified and modularized, so the complexity doesn't become
  overwhelming.
- The syntax is pythonic, which is great for LLMs trained on gobs of Python
  code.

**ARL is easy for computers to execute**:

- What’s executed is real Python code.
- Strong typing means fewer errors.

**ARL is easy for the rest of us to review**:

- Pre-defined functions means a higher level of abstraction and formal
  guarantees that the computer is not going to go rogue.
- ARL is designed for short, sequential workflows, not complex async spaghetti
  code.
- The simple, Pythonic syntax means it’s easy to modify. And it will run!
- AI niceties like automatic comments make it easier to read.

ARL tries to get closer to natural language, while keeping the formalism and
deterministic aspect of traditional programming languages.

## ARL, an implicit language <!-- ✅-->

ARL programs are meant to say as little as necessary:

- Imports are delegated to the `Recipefile`.
- Variable assignments are written only if they need to be explicit.
- Many context management niceties like starting and closing a browser are
  handled automatically.

This makes ARL an **implicit language**. We do it to improve readability, and so
that we can optimize things in the back-end. This is not new in programming
(think garbage collection). We push it to the next level.

In practice, we have a **ARL to Python expander** that takes care of making the
implicit explicit:

![ARL Implicit Features](../NarrativeSlides/NarrativeSlides.008.jpeg)

Here, you can see that:

- The actions that are called are properly imported, created, and executed
- All the variable assignments are done properly, including for global variables
  like a browser.
- The browser management code is put in place at the right time.

**Wanna see some Python?** If you want to see what ARL code looks like in
Python, use the `conatus expand` command:

```bash
conatus expand recipes/github_trending/code.arl
```

**Why is ARL implicit?**

- **Implicit is necessary for AI agents**. AI agents work best when context is
  summarized to them crisply. They work best as modularized little boxes.
- **Reality check**: A 1000-line ARL program would be harder to debug than a
  1000-line Python program. But ARL programs should never be 1000 lines long.
  This is why we’re comfortable with that trade-off.

**👉 For all the implicit features of ARL:
[`ARLExpander` Deep Dive](about:blank)**

## ARL Actions <!-- ✅-->

🧱 **Basic bricks**: The essential building block of ARL is an `Action`: a
modular piece of code that is meant to be called by an AI agent.

- If you’ve dabbled with AI agents before, an action is similar to a function
  call or a tool.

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

![ARL Actions](../NarrativeSlides/NarrativeSlides.009.jpeg)

We use `ActionParam`, `ActionIn` and `ActionOut` to ensure that the variables
are properly typed. This means more work for the programmer, but it creates more
stability.

**Note the use of the `implicit` keyword**. Here, `GoTo` will return a browser
instance, but it will be invisible to AI agents. If the agent needs to call
`GoTo` again, it doesn't have to mention the browser explicitly, and it will be
passed automatically.

**👉 More info: [Concepts: ARL Actions](../explanation/action.md)**

**👉 If you want to create your own actions:
[How-To: Make your custom `Action`](about:blank)**

## \[Sidebar\] Trade-offs and non-goals <!-- ✅-->

Over the past decades, as the need to understand the internal workings of the
computer has declined, computer programming has become far more abstract. We
went from zeros and ones to assembly to C to Python. Many settled on the latter
because it is a good choice for manually written code that is reviewable by
others. We see ARL as the first in a new category of programming languages, made
for the era where we need to optimize communications between AI and humans.

We’re therefore not claiming ARL can and should replace these traditional
programming languages. ARL is made for a new class of problems, the ones that
are uniquely enabled by AI agents. This means that using ARL has clear
trade-offs:

1. **You can't do as much as in, say, Python.** The fact that the execution only
   works with pre-defined functions limits what you can do with ARL programs.
   That's intentional. We want the AI agent to be limited in terms in what it
   generates. That way, the LLM can arrive to the answer faster. [^3] Also, as
   long as you've vetted the functions that the agent uses, you know you have
   strong, formal guarantees on its behavior. On the flip side, building super
   complex, bleeding-edge computer systems in ARL is probably not a good idea.
2. **A lot of ARL code is implicit**, as exemplified by the Implicit Variable
   Assignment (IVA) feature. While you will be, in the future, able to do write
   variable assignments manually, we intend to make it possible for scripts to
   rely on IVA, because it makes scripts more readable, especially to a
   non-technical eye. Furthermore, ARL takes care of managing some things that
   are always present in the background, such as the browser. We think it's a
   good trade-off. But it might make code harder to debug, and we'll keep an eye
   on that.
3. **Building custom ARL actions means upfront work.** In ARL, there are
   massively fewer lines of code than in other programming languages. This means
   that every line needs to be impeccable. ARL does this by aggressively
   modularizing the actions offered to the AI agent. Actions are meant to be
   functional, modular, and loosely coupled with the rest of the system. This
   effectively offloads work to the programmer building actions, because they
   need to build them so that they are isolated from the rest of the system. We
   think this makes it easier to scale, but there's a learning curve.

[^3]:
    If you think about it, showing only a few pre-defined functions is a form of
    prompt engineering to provide contextual information to the LLM. If the LLM
    is given only browser actions, it automatically knows better what's expected
    of it.

---

Next entry: [_A tour of Conatus: Recipe Auto Write (RAW)_](raw.md)
