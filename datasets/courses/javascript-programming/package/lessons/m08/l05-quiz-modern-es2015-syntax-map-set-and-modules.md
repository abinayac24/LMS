## Learning objectives

- check your understanding of destructuring, spread, optional chaining, `Map`, `Set`, and ES modules.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Predict the output)* What does this print?

```js
const n = 0;
console.log(n ?? 42);
```

**Q2.** *(Multiple choice (one answer))* Why should you use `map.set(k, v)` instead of `map[k] = v` on a `new Map()`?

- A. map[k] throws a SyntaxError
- B. map[k] does not update map.size or map.get(k)
- C. map.set only accepts strings
- D. map[k] is slower

**Q3.** *(True or false)* Object spread `{ ...obj }` creates a deep clone of nested objects inside `obj`.

- True
- False

**Q4.** *(Multiple choice (one answer))* What happens when `user` is `{}` and you evaluate `user.profile?.email`?

- A. Throws TypeError
- B. Returns null
- C. Returns undefined
- D. Returns empty string

**Q5.** *(Fill in the blank)* To deep-clone a plain JSON-compatible object tree in modern JavaScript, call `______(obj)`.

**Q6.** *(Find the bug)* Why does `function show({ host }) { console.log(host); } show();` throw a TypeError?

```js
function show({ host }) { console.log(host); }
show();
```

**Q7.** *(Short answer)* Give two advantages of `Map` over plain objects `{}` for dynamic key-value dictionaries.

---

## Answer key

Try every question before reading this part.

**Q1.** `0`  
`??` only triggers for `null` or `undefined`, not `0`.

**Q2.** B (map[k] does not update map.size or map.get(k))  
`map[k] = v` sets an ordinary object property rather than adding an entry to the Map's key-value store.

**Q3.** False  
Spread only copies own enumerable properties one level deep; use `structuredClone` for deep cloning.

**Q4.** C (Returns undefined)  
Optional chaining stops when `user.profile` is `undefined` and returns `undefined` instead of throwing.

**Q5.** `structuredClone`  
`structuredClone` is a standard global in Node 17+ and all modern browsers.

**Q6.** Calling `show()` passes `undefined`, which cannot be destructured. Provide a default parameter `{ host = 'localhost' } = {}`.  
Always give an options object parameter a `= {}` fallback if callers may omit it.

**Q7.** `Map` allows any value type (not just strings) as keys, has $O(1)$ `.size`, and never collides with `Object.prototype` properties.  
Iteration order is also consistently preserved via `.entries()`.
