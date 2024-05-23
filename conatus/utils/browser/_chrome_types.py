"""Various types to process Chrome DOM data.

## Why use the DOM?

The DOM is a representation of the page by the browser. We use it for basically
everything related to the processing of the page:

* Defining the clickable and inputable elements;
* Extracting the text from the page;
* Extracting the layout of the page and using it to draw nodes around the
  relevant elements;
* etc.

The DOM is _not_ HTML: it is a representation of the page that is more
structured and easier to process. Think of it like the internals of the browser
that are used to render the page.

## Chrome DOM Snapshots

To do so, we ask Chrome to give us a snapshot of the DOM when the page is
loaded. The specification of Chrome DOM snapshots is a little complex. We have
hardcoded that specification in Pydantic to ensure that what we get is stable.

The `ChromeDOM` class, as well as the other classes it relies on, theoretically
give a comprehensive overlook of the DOM snapshot structure.

In practice, however, a good way to understand the structure of the Chrome DOM
is to look at a simple DOM snapshot stored in JSON. You can find a few ones
in the `tests/fixtures` directory. If you want to retrieve a JSON file like
these from an arbitrary webpage, you can do this:

```python
from conatus.utils.browser import Browser
from conatus.utils.browser import crawling

url = "https://example.com"
file_name = "example.com_dom.json"

browser = Browser()
browser.start()
browser.goto(url)
dom = crawling.get_chrome_dom(browser.cdp_client)
browser.save_dom(dom, file_name=file_name)
```

## `ChromeDOM` is not the end of the story

The `ChromeDOM` class is a representation of the Chrome DOM snapshot, but we
tend not to use it directly. Instead, we use the `DOMNode` class, which is a
simplification of the `ChromeDOM` class. See [**DOMNode**](node_types.md) for
more information.

## A note on references and `-1`s

Anybody who has worked with the Chrome DevTools Protocol knows that the DOM
snapshot is full of references. These references are used to point to strings
in the `strings` attribute of the `ChromeDOM` class. This is a way to save space
and make the data more manageable.

We make the choice to not resolve these references in the `ChromeDOM` class. We
might implement this at a later date, but this might come with a significant
performance cost that might be hard to justify.

Furthermore, the `-1` references are used to indicate that a node does not have
a specific value. We keep these `-1`s in the `ChromeDOM` class to:

* Keep the data as close to the Chrome DevTools Protocol as possible;
* Ensure the data is processed in one pass, without additional checks later on.
  Right now, `Pydantic` offers us the ability to check the data in one pass, as
  long as the snapshot follows our predetermined structure. This means that
  users of the `ChromeDOM` class need to check for `-1`s themselves.

More information:

* [**Chrome DevTools Protocol**](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/)
* [**Nodes**](node_types.md)

"""
