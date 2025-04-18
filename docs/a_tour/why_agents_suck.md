# A tour of Conatus (1/4): Why AI agents suck <!-- 🚧 -->

☝️ **This page is part of [A tour of Conatus](./index.md)**, which explains the
core concepts of Conatus.

- _If you're looking for a short tutorial, please go here:
  [Tutorial: Conatus in 5 minutes](../tutorials/intro.md)_
- _If you're looking for how-tos for some of the use cases we solve, please go
  here: [Conatus: How-To Guides](../how_tos/index.md)_
- _If you're looking for the API Reference, please go here:
  [Conatus API Reference](../api/index.md)_

Previous entry: [_A tour of Conatus: Index_](./index.md) Next entry:
[_A tour of Conatus: Recipes_](recipes.md)

---

_This document is adapted from
["Instructions is All You Need: When LLMs meet DSLs"](https://blog.lemeb.net/articles/24/Instructions-is-All-You-Need),
which was written by one of the creators of this library._

## The trouble with AI agents <!-- 🚧 -->

AI agents promise a future where repetitive tasks that are traditionally
performed manually are automated. But, in the present, these agents are slow,
clunky, and error-prone. Why is that?

Some believe the current failures of AI agents will disappear as LLMs increase
in size and reliability. We suspect that won’t be sufficient: AI agents, as
they’re designed today, are conceptually flawed.

### Choose Your Own Adventure (CYOA) agents <!-- ✅-->

For those familiar, there are two main types of AI agents. We refer to the first
type as a “Choose Your Own Adventure” agent. One seminal example would be
[natbot](https://github.com/nat/natbot) – which is a CYOA agent that controls
the web browser.

CYOA agents require the user, at the outset, to provide a series of actions,
such as clicking, scrolling, or typing, that the agent will use to accomplish
the prompted task. At each step, the agent chooses one of these actions until it
succeeds. For example, one could request the CYOA agent to book a flight between
San Francisco and Hawaii. The agent would work by selecting one of the
predefined actions at every step (in this case, on every page), until the plane
ticket is booked and the task is deemed accomplished.

If you're a visual thinker, this diagram might help you:

![CYOA Agents Diagram](../NarrativeSlides/NarrativeSlides.002.jpeg)

While these agents make for quite impressive demos, they have not proven to be
useful. Once again, some would say that we just need to wait for better LLMs,
and that everything will take care of itself. We think that a close scrutiny of
the failings of CYOA agents reveal a flaw in their design and architecture.

### Evaluating CYOA Agents against a real-world use case <!-- 🚧 -->

We'll evaluate these agents against a few different metrics in three buckets:
trustworthiness, performance, and cost. We'll also try, as much as we can, to
focus on the design of these CYOA agents, rather than the underlying LLMs they
leverage, since these LLMs will change and improve over time, but the overall
design will not.

To make things more concrete, we'll take a real-world use case: the **California
Reporting Project**. In California,
[since 2019](https://www.sandiego.gov/police/data-transparency/mandated-disclosures/sb16-sb1421-ab748),
police departments have to disclose any documents related to Officer-Involved
Shootings (or O.I.S). But, since the departments themselves have the
responsibility of publicizing these documents, they end up scattered across many
different websites. (There are 700 law enforcement agencies in California.) The
California Reporting Project aims at collecting all of these documents in a
single source of truth. To do that, they would need to scrape hundreds of
government websites on a frequent (e.g. daily) basis.

Writing and maintaining 700 scrapers is a tall order, to say the least. This is
where AI agents, in theory, could help. How do they fare on our three
aforementioned categories: trustworthiness, performance, and cost?

#### Trustworthiness <!-- ✅-->

It should be obvious why, for such a use case, trustworthiness is critical for
the AI agent to succeed. You want to make sure that the results yielded by the
agent are consistent, that its actions can be audited, and that it doesn't
present security issues. How do CYOA agents fare in this case?

- **Consistency of results**. CYOA agents perform poorly in this category. They
  start from a blank page every time, and tend to frequently come to different
  conclusions.
- **Transparency**. CYOA agents also perform poorly. While you can sometimes
  trace the actions that an agent has taken to arrive to a result, there's no
  standard, clear way of doing it.
- **Safety**. CYOA agents can only execute the actions that were given to them.
  This makes them relatively attractive in terms of safety, because one can have
  formal guarantees about the agent's behavior.

#### Performance <!-- 🚧 -->

Once again, here, we're trying to think about performance irrespectively of the
performance of the underlying LLM.

- **Ability to take on complex tasks.** CYOA agents are designed to mimic human
  behavior, and can thus only execute a sequence of actions. This means they
  don’t handle things like loops or control flow. This is very problematic for
  the California Reporting Project. Scraping government websites involves loops
  almost every timeXXXX
- **Speed.**

#### Cost <!-- 🪫 -->

To recap:

|                                       | CYOA Agents |
| ------------------------------------- | :---------: |
| 🙏 **Trustworthiness**                |             |
| Do we get consistent results?         |      -      |
| Do we know how we get the results?    |      -      |
| Is all of this safe?                  |      +      |
| 💪 **Performance**                    |             |
| Can we execute complex tasks?         |      -      |
| Fast to accomplish a task once?       |      +      |
| Fast to accomplish a task 1000 times? |      -      |
| 💰 **Cost**                           |             |
| Is the 1st execution cheap?           |      +      |
| Is it cheap to do 1000 executions?    |      -      |

XXXX TRANSITION XXXXX

### The perils of code-generating agents <!-- 🚧 -->

There is actually a second type of AI agents: those that generate code (e.g.
Python) before executing it. Currently, the most ubiquitous code-generating
agent is OpenAI’s Code Interpreter. Code Interpreter is generally used for math
and data analysis, but it can do many other tasks. Devin, by Cognition Labs, is
an obvious, and flashy, other example.

![Devin Agents Diagram](../NarrativeSlides/NarrativeSlides.005.jpeg)

Code-generating agents are theoretically more powerful than CYOA agents because
they are not limited to performing a series of predefined actions. But these
agents also present significant problems.

#### Trustworthiness <!-- 🚧 -->

First, **code-generating agents do not have enough formal guardrails**. Code
that is written and executed by AI with little human supervision presents the
possibility of a security disaster. While OpenAI’s Code Interpreter operates
within the confines of some guardrails, other code-generating agents might not
do so.

Guardrails around AI agents are essential for more than simply preventing a
rogue AI. For example, companies that wish to automate their customer service
systems will want to ensure that these agents comply with all of the company’s
internal policies. Code-generating agents will therefore not be widely adopted
without strong guarantees of formal guardrails. Agents that freestyle in Python
simply cannot promise these guarantees.

Thirdly, **bigger and better code-generating models might in fact create new
problems**. As AI code-generating agents advance, we may reach a point where
these agents produce so much code that manual review becomes all but impossible.
This problem will exist even if formal guardrails are implemented, and even if
these LLMs are able to produce safe, optimized code on the cheap. Traditional
programming languages might not be the right tool for agents to code in, as they
will produce code that is too long for human review.

#### Performance <!-- 🚧 --> <!-- markdownlint-disable no-duplicate-heading -->

Secondly, **code-generating agents, like CYOA agents, are inefficient**. Take
the example of web browsing. Code that is intended to scrape and crawl websites
usually consists of hundreds of lines or more. Large parts of that code are
boilerplate and unoptimized, not to mention unsafe. And because the first pass
of code is often rife with error, the process of correcting it through trial and
error becomes long and costly.

#### Cost <!-- 🪫 --> <!-- markdownlint-disable no-duplicate-heading -->

WIP

## The need for a third way <!-- 🪫 -->

If we recap, we get the following table:

|                                       | CYOA | Devin |
| ------------------------------------- | ---- | ----- |
| 🙏 **Trustworthiness**                |      |       |
| Do we get consistent results?         | -    | +     |
| Do we know how we get the results?    | -    | +/-   |
| Is all of this safe?                  | +    | -     |
| 💪 **Performance**                    |      |       |
| Can we execute complex tasks?         | -    | +     |
| Fast to accomplish a task once?       | +    | -     |
| Fast to accomplish a task 1000 times? | -    | +     |
| 💰 **Cost**                           |      |       |
| Is the 1st execution cheap?           | +    | -     |
| Is it cheap to do 1000 executions?    | -    | +     |

What jumps out is that both CYOA agents and code-generating agents like Devin
are far from perfect. What _also_ jumps out is that the categories where CYOA
agents perform poorly are categories where Devin performs well, and vice-versa.
Could there be a way to combine the strengths of both approaches? We think so,
and we think we found it.

---

Next entry: [_A tour of Conatus: Recipes_](recipes.md)
