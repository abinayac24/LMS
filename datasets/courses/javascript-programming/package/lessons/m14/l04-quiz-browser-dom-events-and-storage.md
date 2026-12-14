## Learning objectives

- check your understanding of DOM selection, XSS-safe rendering, event bubbling/delegation, and `localStorage`.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Why should you set `el.textContent = userInput` instead of `el.innerHTML = userInput`?

- A. textContent runs faster animations
- B. innerHTML is deprecated
- C. textContent prevents HTML/script injection (XSS)
- D. textContent works in Node.js

**Q2.** *(True or false)* In event delegation, attaching one `click` listener on a parent `<ul>` lets you handle clicks on dynamically added `<li>` children via `event.target`.

- True
- False

**Q3.** *(Fill in the blank)* Which method on a form `submit` event stops the browser from reloading the page?

**Q4.** *(Multiple choice (one answer))* What data type does `localStorage.getItem(key)` return when a value exists?

- A. Object
- B. String
- C. Array
- D. Number

**Q5.** *(Find the bug)* Why does `document.querySelectorAll('li').map(el => el.textContent)` throw `TypeError: ...map is not a function`?

**Q6.** *(Multiple choice (one answer))* What is the difference between `event.target` and `event.currentTarget`?

- A. target is the clicked element; currentTarget is where the listener is attached
- B. They are always identical
- C. currentTarget is only for forms
- D. target is always document

**Q7.** *(Short answer)* How can you make browser `localStorage` persistence logic unit-testable inside Node.js?

**Q8.** *(Multiple choice (one answer))* Which method walks upward from `event.target` to find the nearest matching ancestor button or row in event delegation?

- A. event.target.parent()
- B. event.target.closest(selector)
- C. event.target.matchesAll()
- D. event.currentTarget.find()

---

## Answer key

Try every question before reading this part.

**Q1.** C (textContent prevents HTML/script injection (XSS))  
`innerHTML` parses HTML and can execute injected scripts (XSS), whereas `textContent` treats input strictly as literal text.

**Q2.** True  
Click events bubble up to parent elements, so one listener handles existing and future children.

**Q3.** `event.preventDefault()`  
Calling `event.preventDefault()` cancels the browser's default form navigation.

**Q4.** B (String)  
Web Storage always stores and returns strings; use `JSON.stringify` and `JSON.parse` for objects/arrays.

**Q5.** `querySelectorAll` returns a `NodeList`, not an `Array`. Convert it with `[...document.querySelectorAll('li')].map(...)` or `Array.from(...)`.  
NodeList supports `forEach` and `for...of`, not `Array.prototype.map`.

**Q6.** A (target is the clicked element; currentTarget is where the listener is attached)  
`event.target` is the innermost element clicked, whereas `event.currentTarget` is the element the listener is attached to.

**Q7.** Inject the storage object as a parameter (`storage = window.localStorage`) so tests can pass a tiny in-memory `{ getItem, setItem }` object.  
Dependency injection decouples business logic from browser globals.

**Q8.** B (event.target.closest(selector))  
`event.target.closest(selector)` matches the element itself or its nearest ancestor matching the CSS selector.
