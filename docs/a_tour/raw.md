# A tour of Conatus (4/4): Recipe Auto Write (ARL) <!-- 🚧 -->

☝️ **This page is part of [A tour of Conatus](./index.md)**, which explains the
core concepts of Conatus.

- _If you're looking for a short tutorial, please go here:
  [Tutorial: Conatus in 5 minutes](../tutorials/intro.md)_
- _If you're looking for how-tos for some of the use cases we solve, please go
  here: [Conatus: How-To Guides](../how_tos/index.md)_
- _If you're looking for the API Reference, please go here:
  [Conatus API Reference](../api/index.md)_

Previous entry: [_A tour of Conatus: Agent Routine Language (ARL)_](arl.md)

---

So far, we've been discussing Recipes and ARL as if it was written manually and
completely disconnected from AI. How do you get LLMs to generate ARL code,
though? The simplest way is to use **our “batteries-included” Recipe Auto Write
(RAW) function**.

![Auto Write Overview](../NarrativeSlides/NarrativeSlides.010.jpeg)

## Using Recipe Auto Write <!-- 🚧 -->

The most basic way to use Auto Write is to pass it the task you want
accomplished and the actions you want the recipe to use, like this:

```python
from conatus.recipes import ARLRecipe
from conatus.actions.browsing import AllBrowserActions
from conatus.actions.data import ExtractData

task = """
I want to get a table of all the trending repositories on GitHub.
I want the table to contain the URL, the author, the name of the repository,
the number of stars and forks, as well as the programming language it's written
in.
"""

blank_arl_recipe = ARLRecipe()
github_repo_recipe = blank_arl_recipe.auto_write(
 task=task,
 actions=[
        AllBrowserActions,
        ExtractData(with_ai=True, input="html", output="table")
    ],
    interactive=False,
    verbose=False
)
```

```console
Writing the recipe...
Recipe successfully written.
Recipe saved to disk in 'recipes/github-trending'. The entry point is 'code.arl'
```

In this example, if all goes well, it should take a minute or so for the recipe
to be written.

```python
github_repo_recipe
```

```console
ARLRecipe
- short_name (AI-generated): github-trending
- original_query: I want to get a table of all the trending repositories on GitHub...
- is_executable: True
- saved_directory: recipes/github-trending
- saved_entry_file: recipes/github-trending/code.arl
```

And now you can see the code written:

```python
with open(github_repo_recipe.saved_entry_file, 'r') as file:
    file_content = file.read()
    print(file_content)
```

```python
goto("https://github.com/trending")
# Note: The following function needs at least one LLM call.
extract_data(
    with_ai=True,
    input="html",
    output="table",
    schema=[{
        "url": "string",
        "author": "string",
        "name": "string",
        "stars_number": "int",
        "forks_number": "int",
        "programming_language": "string"
    }]
)
save_data(file="output.csv")
```

There are many ways in which you pierce under the hood, see how Auto Write
works, and extend it the way you want. If you don't want to do that, though, you
can just use Auto Write.

## RAW and `RecipeWriter` <!-- 🚧 -->

RAW is bundled in every `RecipeWriter` implementing ARL, or any subclass of
`ARLRecipeWriter`. You just use it by calling `self.auto_write()`.

RAW really needs two things: a task, and a set of actions. XXXX

In many ways, `RecipeWriter` are here to prepare the task and the set of actions
to be the best possible for RAW.

Let's take a look at the `FindWebPageAndExtract` recipe writer, which takes a
natural language query, finds the URL on its own, and then goes on the webpage
and extracts data.

```python
# NOTE: VERY simplified. If you want to make your own RecipeWriter,
# please refer to "How-To: Make your custom RecipeWriter"

class FindWebPageAndExtract(ARLRecipeWriter):
    query: str
    actions: List[Action] = [
        AllBrowserActions,
        ExtractData
    ]

    def find_correct_url(query: str) -> str:
        # Custom function to find the right URL from a query
        # ....
        return url

    def refine_query(query: str) -> str:
        # Custom function to expand the query
        # ....
        return expanded_query

    def write(query: str) -> None:
        self.query = query
        url = find_correct_url(query)
        expanded_query = refine_query(query + f"-- at this url: {url}")
        self.auto_write(
            task=expanded_query,
            actions=self.actions
        )
```

Note that if you're writing your own `RecipeWriter`, you _don’t_ have to use RAW
and are free to define your own code-writing logic yourself within the
`.write()` function.

![Auto Write Overview](../NarrativeSlides/NarrativeSlides.011.jpeg)

Link AutoWrite to Recipe

## Auto Write under the hood <!-- 🪫 -->

We implement Auto Write XXXX

![Auto Write Overview](../NarrativeSlides/NarrativeSlides.012.jpeg)

### The basic loop <!-- 🪫 -->

Task, Actions, Variables, History (Actions + Messages), State

\> In depth: Active and Passive Actions

\> In depth: Implementing a custom `ARLAction`

### Active Actions and Passive Actions <!-- 🪫 -->

(Note: For those familiar, yes, this is a loose re-implementation of a
reinforcement learning loop.)

For now, you must pass the actions you want the LLM to use.

Helper actions are not meant to be logged. They’re here to help the AI think.

![Active and passive Actions](../NarrativeSlides/NarrativeSlides.013.jpeg)

#### Context <!-- 🪫 -->

![How RAW handles context](../NarrativeSlides/NarrativeSlides.014.jpeg)
