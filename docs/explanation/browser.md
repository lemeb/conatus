# Browser 🪫

Conatus has a built-in, first-class browsing utility. We've built to make it trivially easy for developers to build actions that require web navigation. And, of course, to make it trivially easy for AI agents to browse the web as well 🙂.

Here's what to know:

**Part 1: Use [`SimpleBrowser`](../api/browser/browser.md) first**. Most actions in Conatus are developed with the SimpleBrowser class. SimpleBrowser exposes the basic functions of web browsing, and takes care of the rest.

**Part 2: You can customize browsers**. For that, you can pass a dictionary or a [`BrowserConfig`](../api/browser/config.md) instance.

**Part 3: The [`Browser`](../api/browser/full.md) class gives more flexibility**, such as opening multiple tabs at the same time. If you're curious about how it all works under the hood, look at the Browser class!

## The `Browser` class 🪫

![Browser hierarchy](../NarrativeSlides/NarrativeSlides.033.jpeg)

```python
from conatus.utils.browser import Browser
# Put headless=False to see the Chrome window on your device
browser = Browser(headless=False)
browser.goto("https://news.ycombinator.com")
```

You can also configure the browser with custom parameters. You can pass them
directly when you initialize it:

```python
from conatus.utils.browser import Browser
# Simulate a mobile device
# mobile_browser = Browser(viewport=(1100, 700))
# mobile_browser.goto("https://apple.com")
```

Putting everything together, we get this:

![Screenshot of the browser demo](../img/screenshot_browser_demo.png)



```python
# mobile_browser.viewport # 🚨 Will throw an error
# mobile_browser.config.viewport # ✅ Is accessible
```

```python
# Will write the log files at test_runs/<timestamp>/artifacts/log
browser_that_writes = Browser(writer=FileWriter("test_runs"))
# Will write the log files at test_runs_dump/
browser_that_writes = Browser(writer=FileWriter(log_folder="test_runs_dump"))
```

```python
browser.scroll("down", direction=100) # scroll down 100px
browser.scroll("up", relative_direction=0.1) # scroll up 10% of the screen height
```

```python
# Use with href
browser.click("a[href*='://']")
# Use with node_ref
node = NodeRef(type="a", attributes={"href": ("contains", "://")})
browser.click(node) # Will probably throw an error
# Use with node_ref, but relaxed
node = NodeRef(type="a", attributes={"href": ("contains", "://")})
browser.click(node, strict=False) # Will click the first node
# Use with text
browser.click("Select that configuration")
```

## BrowserConfig 🪫

### Logging outputs from the browser 🪫

## Browser Internals 🪫

### A primer on Playwright 🪫

### Our architecture 🪫
![Browser hierarachy](../NarrativeSlides/NarrativeSlides.032.jpeg)

![How the DOM is processed](../NarrativeSlides/NarrativeSlides.034.jpeg)
