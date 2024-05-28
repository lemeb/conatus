# Browser 🪫

Conatus has a built-in, first-class browsing utility. We've built to make it trivially easy for developers to build actions that require web navigation. And, of course, to make it trivially easy for AI agents to browse the web as well 🙂.

Here's what to know:

**Part 1: Use [`SimpleBrowser`](../api/browser/simple.md) first**. Most actions in Conatus are developed with the SimpleBrowser class. SimpleBrowser exposes the basic functions of web browsing, and takes care of the rest.

**Part 2: You can customize browsers**. For that, you can pass a dictionary or a [`BrowserConfig`](../api/browser/config.md) instance.

**Part 3: The [`Browser`](../api/browser/browser.md) class gives more flexibility**, such as opening multiple tabs at the same time. If you're curious about how it all works under the hood, look at the Browser class!

## SimpleBrowser 🪫

![Browser hierarachy](../NarrativeSlides/NarrativeSlides.033.jpeg)

```python
from conatus.utils.browser import SimpleBrowser
# Put headless=False to see the Chrome window on your device
browser = SimpleBrowser(headless=False)
browser.goto("https://google.com")
```

## BrowserConfig 🪫

### Logging outputs from the browser 🪫

## Browser Internals 🪫

### A primer on Playwright 🪫

### Our architecture 🪫
![Browser hierarachy](../NarrativeSlides/NarrativeSlides.032.jpeg)
