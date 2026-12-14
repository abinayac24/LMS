## Learning objectives

By the end of this lesson you will be able to:

- explain how a browser parses HTML into a live tree of nodes called the **Document Object Model (DOM)**,
- select elements safely with `document.querySelector` and `document.querySelectorAll`,
- update text (`textContent`), attributes, classes (`classList`), and build new elements with `document.createElement`,
- prevent Cross-Site Scripting (XSS) vulnerabilities by preferring `textContent` over `innerHTML` for user input.

## Navigating and updating the DOM

When a browser loads an HTML page, it builds an in-memory tree where every tag, attribute, and text node is a JavaScript object under `document`.

| Task | Modern DOM API | Notes |
|---|---|---|
| Find first match | `document.querySelector(".card")` | Returns `Element` or `null` |
| Find all matches | `document.querySelectorAll("li.item")` | Returns a static `NodeList` (use `for...of` or `[...list]`) |
| Safe text update | `el.textContent = userInput` | Never parses HTML tags — safe against XSS! |
| Toggle CSS class | `el.classList.toggle("active")` | Also `.add()`, `.remove()`, `.contains()` |
| Create & attach node | `const li = document.createElement("li"); parent.append(li);` | `append()` accepts multiple nodes or strings |

## Why `textContent` beats `innerHTML` for untrusted data

Setting `el.innerHTML = name` when `name` is `"<img src=x onerror=alert(1)>"` executes arbitrary JavaScript in your user's browser! Always construct elements with `document.createElement(...)` and set text via `.textContent`.

## Real-world application and common mistakes

Interactive tables, form validators, and dynamic task boards construct DOM elements cleanly using `document.createElement` and `DocumentFragment` so updates stay fast and immune to injection attacks.

- Running `document.querySelector(...)` in `<head>` before the `<body>` HTML has loaded (put `<script defer src="app.js">` in `<head>`, or wrap initialization in `DOMContentLoaded`).
- Calling `.map()` directly on `querySelectorAll(...)` (`NodeList` is iterable with `for...of`, not a full `Array`; spread `[...nodes].map(...)` first).
- Mutating layout properties (`offsetWidth`) inside a loop right after writing styles (`style.width = ...`), triggering expensive repeated browser layout reflows.

#### Example: Browser DOM: rendering a safe task list

```js
// Attach with <script defer src="app.js"></script>
const list = document.querySelector("#todo-list");
const tasks = ["Read MDN DOM docs", "<script>alert('xss')</script>"];

const fragment = document.createDocumentFragment();
for (const title of tasks) {
  const li = document.createElement("li");
  li.className = "todo-item";
  li.textContent = title; // Safely escaped as plain text!
  fragment.append(li);
}
list.replaceChildren(fragment);
```

- `DocumentFragment` batches DOM insertions into a single reflow/repaint.
- `li.textContent = title` renders the `<script>` string literally as harmless text instead of executing it.
