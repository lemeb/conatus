# A tour of Conatus (2/4): Recipes 🚧

☝️ **This page is part of [A tour of Conatus](./index.md)**, which explains the
core concepts of Conatus.

- _If you're looking for a short tutorial, please go here:
  [Tutorial: Conatus in 5 minutes](../tutorials/intro.md)_
- _If you're looking for how-tos for some of the use cases we solve, please go
  here: [Conatus: How-To Guides](../how_tos/index.md)_
- _If you're looking for the API Reference, please go here:
  [Conatus API Reference](../api/index.md)_

Previous entry: [_A tour of Conatus: Why AI agents suck_](why_agents_suck.md)
Next entry: [_A tour of Conatus: Agent Routine Language (ARL)_](arl.md)

---

💡 **The core idea**: We think there should be a **distinction between _figuring
out how to do a task_ and _doing that task repeatedly_**.

- AI agents are designed to do both. We think that's a mistake. (For more
  details, [read the previous part](why_agents_suck.md).)
- The job of figuring out how do the task should be left to AI agents, and the
  job of executing the task to CPUs.

🤔 **Think about it**: Over the past decades, humans have written code, and
delegated the execution of that code to computers (and CPUs in particular). If
AI agents are supposed to be human-like, then they should just code.

- Code also ensures behavior of the computer is **consistent and easy to
  inspect**.
- **And then there's cost**: accomplishing a task on GPU is astronomically more
  expensive than on CPU, and that gap is not going to close for decades,
  possibly ever.

👁️ **The vision**: We need a format that AI can write, and that dumb CPUs can
execute. We also think humans should be able to review whatever AI agents have
produced.

This means we need **a common interface** that is:

1. easy for AI agents to write,
2. easy for CPU to execute, and
3. easy for the rest of us to review.

We call that interface a **Recipe**.

![_Recipes Overview_](../NarrativeSlides/NarrativeSlides.003.jpeg)

📁 **Recipes live in bog-normal, simple files.** A recipe should be contained in
a folder, and you shouldn't need more than that folder to run the recipe.

- You could zip the folder where the Recipefile is in and send it to a
  colleague. To run the recipe, only Conatus is necessary: no AI agent needed!

**A typical recipe folder** looks like this:

```console
recipes/malawi-central-bank-forex-rates
├── Recipefile.yaml
├── code.arl
└── runs
    └── 20240426095136
        ├── Runfile.yaml
        ├── out
        │   └── file.pdf
        └── log
            ├── page_1.html
            └── page_2.html
```

One file in particular is crucial: the **Recipefile**.

## The `Recipefile` ✅

**The Recipefile is the original source of truth for a recipe.** We take
inspiration from `Dockerfile`s: everything you need to know should be there.

**A Recipefile is written in YAML**. It looks like this:

```yaml
name: malawi-central-bank-forex-rates
description: |
  Downloads a PDF from the Reserve Bank of Malawi \
  to obtain the daily forex rates.
query: |
  Get me the latest Daily Foreign Exchange Bureaux Rates \
  from the reserve bank of malawi.
  https://www.rbm.mw/FinancialMarkets/DailyForeignBureauxRates/
  Download a file if need be.
executor:
  type: conatus.ARLExecutor
  entry: code.arl
  actions:
    - conatus.actions.browsing:all
outputs:
  file: conatus._types.File
```

Let’s look into the components:

- **`name`**: The short name of the recipe. This should be the name of the
  folder the Recipefile is in (see above).
- **`description`**: The description of the recipe. We think it’s good to
  specify what the recipe does, and so it’s mandatory.
- **`query`** _(optional)_: The query used by the AI agent to construct the
  recipe. If you want to write a recipe by hand, however, you can skip it.
- **`executor`**: This is the most important part of the file. It tells Conatus
  how to execute this recipe. Here, we use `ARLExecutor` (more on this in a
  moment) to execute a file called "code.arl". But this is meant to be
  extensible: `PythonExecutor` and `DockerExecutor` are on the roadmap.
- **`outputs`** _(optional)_: This tells us that the recipe should return a
  file. Recipes don’t have to return anything.

**👉 If you're interested in creating your own `Executor`:
[Tutorial: Create your own Executor](../tutorials/executor.md)**

**👉 Comprehensive information about Recipefiles:
[Anatomy of a Recipefile](../explanation/recipefile.md)**

## Recipe outputs: the `runs` folder ✅

**Anytime a recipe is executed, it performs a run.** The outputs of that run is
logged, by default, in the `runs` subfolder. Each run has its own subfolder with
a timestamp. That last subfolder looks like this:

```console
20240426095136
├── Runfile.yaml
├── out
│   └── file.pdf
└── log
    ├── page_1.html
    └── page_2.html
```

**The `Runfile` logs the metadata of each run.** It’s not meant to be modified
ever. It looks like this:

```yaml
mode: execute
output_info:
  file:
    original_name: "FXB_Daily_Rates- 22 April 2024.pdf"
```

- `mode` tells us whether the run comes from the process of _writing_ the recipe
  (more on that later), or the process of _executing_ the recipe.
- `output_info.file.original_name` tells us that `file.pdf` was originally
  called something else.

**The `out` folder stores the official output of the recipe.** If you look at
the Recipefile, you see that we have one output: `file`, which is a
`conatus._types.File`. By default, this means that when the recipe runs, it
stores a file called `file.pdf` in the run folder.

**The `log` folder stores the rest**. By default, recipes have the ability to
log data. Here, we log every HTML page we visited, because it might be good for
debugging.

**👉 If you want to customize the output behavior:
[Deep Dive: Handling inputs and outputs from recipes](../explanation/recipein_recipeout.md)**

## Executing recipes ✅

### Command line ✅

You can execute recipes via the command line like this:

```bash
conatus execute recipes/malawi-central-bank-forex-rates
```

### Python ✅

You can execute them via the Python library as well.

```python
import conatus
conatus.execute("recipes/malawi-central-bank-forex-rates")
```

```console
Loading the recipe...
Recipe "malawi-central-bank-forex-rates" loaded.
Executing recipe "malawi-central-bank-forex-rates"...
Run folder is "recipes/malawi-central-bank-forex-rates/runs/20240426095136/"
Output saved in run folder at "out/file.pdf"
```

**Pro tip**: If you want to check that the recipe is correctly written before
executing it, you can separate the two steps this way:

```python
import conatus
recipe = conatus.load("recipes/malawi-central-bank-forex-rates")
recipe.execute()
```

**👉 You can modify a recipe by hand:
[How-To: Manually change your recipe](../how_tos/manual_change.md)**

### \[Sidebar\] How environment-agnostic are recipes? ✅

As we said, we want recipes to be environment-agnostic:

- We want recipes to be very extensible and reusable.
- LLMs are external to your environment, and so they will probably perform
  better at writing code that is generic than code that is custom to your
  environment.

In an ideal world, we would want recipes to be runtime-agnostic. You could get a
JavaScript runtime to generate the recipe, and a Rust runtime to execute it,
without any issue.

For now, however, Conatus is only available as a Python library. Moreover, as
you'll see later, the underlying building blocks of many recipes are written in
pure Python, making it impossible for these recipes to be executed in another
programming language. What gives?

The simple answer: a polyglot Conatus would mean that all the blocks forming
recipes would have to communicate through a standard specification (e.g.
Protobuf). That would make the developer experience quite constraining.

- It’s possible it’s worth the trade-off. Let’s see!

## Writing Recipes 🚧

**Take a step back**: We've seen how to execute recipes, but that’s not the
entirety of the life cycle of a recipe.

![_Recipes Overview_](../NarrativeSlides/NarrativeSlides.004.jpeg)

To summarize the steps:

1. **Writing the recipe** (GPU): A `RecipeWriter` class creates the recipe with
   its method `.write()`. The recipe is created in its folder, potentially with
   run data. This is meant to be done once.
2. **Reviewing the recipe** (Human): The recipe can be reviewed manually.
3. **Loading the recipe** (CPU): A `Recipe` class loads the recipe files through
   `.load()` to ensure they are correct. This is meant to be done at scale.
4. **Executing the recipe** (CPU): That same class executes the recipe through
   `.execute()`. This might add more data in the `runs` subfolder. This is meant
   to be done at scale.

**Writing specialized recipes.** `RecipeWriter` are extensible classes that
write specialized recipe types. For instance:

- Our pre-installed `ExtractFromURL` recipe requires the user to provide a
  starting URL in the query, and features a hard-coded check that a URL is
  present in order to run.
- But we have an additional `FindWebPageAndExtract` recipe that does need not a
  URL, but will instead use Google to find the webpage itself. This means it
  takes longer to find the right sequence of actions, but you don't have to
  worry about the URL.

**Different `RecipeWriter`s in action**:

```python
from conatus.recipe_writers import ExtractFromURL
recipe = ExtractFromURL(
  "Give me the top models on the GAIA leaderboard at "
  "https://huggingface.co/spaces/gaia-benchmark/leaderboard"
)
recipe.write()
```

```python
from conatus.recipe_writers import FindWebPageAndExtract
for leaderboard in ["GAIA", "Chatbot Arena"]:
 recipe = FindWebPageAndExtract(
  f"Give me the top models on the {leaderboard} leaderboard"
 )
 recipe.write()
```

Because each recipe is suited to different problems, we offer them both. Their
internals differ; this is why extending `RecipeWriter` class is important.

**👉 For all the recipe writers present out of the box:
[conatus.recipewriters: Pre-loaded Recipe Writers reference](../api/preloaded_recipewriters.md)**

**👉 How-Tos with our out-of-the-box recipe writers:
[How-To: Make recipes](../how_tos/make_recipes.md)**

**👉 If you're wondering how to create your own recipe writer (using ARL):
[Tutorial: Creating a RecipeWriter (using ARL)](../tutorials/creating_recipewriter_arl.md)**

## Wait, are you reinventing Devin? ✅

🤔 **Why all this trouble?** If a `Recipe` can be run through any `Executor`,
why not go with Python? After all, there's a cottage industry of startups
promising to have AI generate Python code.

- **LLMs need to be modularized.** we think encapsulating the code generated by
  AI in a simple, modular framework is useful by itself, as it enables
  reproducibility and consistency.
- **Generating Python code might be a dead-end**, at least in many cases. This
  is what the next section is about, and why we created ARL.

---

Next entry: [_A tour of Conatus: Agent Routine Language (ARL)_](arl.md)
