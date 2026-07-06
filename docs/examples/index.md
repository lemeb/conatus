<!-- markdownlint-disable MD041 -->

Here are some examples of how to use Conatus:

<!-- markdownlint-enable MD041 -->

- [**SEC EDGAR: record once, replay forever**](./edgar.md): Scrape a real
  regulatory site into typed records, then replay the agent-authored recipe with
  zero LLM calls. The flagship example.
- [**GitHub radar: self-healing recipes**](./github_radar.md): A compiled recipe
  breaks when the site changes; the agent is automatically re-triggered to
  re-author it.
- [**Hacker News: browser-driven scraping**](./hn.md): A real browser plus
  generic HTML actions — no per-site code — that compiles into a deterministic
  re-scrape.
- [**ReAct-style agent**](./react.md): A simple agent that uses the general
  patterns of the [ReAct](https://arxiv.org/abs/2210.03629) framework. In other
  words, this is a simple agent.
