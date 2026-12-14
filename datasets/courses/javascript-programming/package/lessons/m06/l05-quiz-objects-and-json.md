## Learning objectives

- check your understanding of objects and JSON.

## Questions

**Q1.** *(Predict the output)* What does this print?

```js
const o = { a: 1 };
const key = "a";
console.log(o.key, o[key]);
```

**Q2.** *(Multiple choice (one answer))* Which is valid JSON?

- A. {name: "Ana"}
- B. {'name': 'Ana'}
- C. {"name": "Ana"}
- D. {"name": "Ana",}

**Q3.** *(Predict the output)* What does this print?

```js
console.log(JSON.stringify({ a: 1, b: undefined }));
```

**Q4.** *(True or false)* `{ ...obj }` creates a deep copy of `obj`.

- True
- False

**Q5.** *(Multiple choice (several answers))* Which expressions safely return `undefined` when `user` is `{}`?

- A. user.address?.city
- B. user.address.city
- C. user?.address?.city
- D. user.address.city?.()

**Q6.** *(Fill in the blank)* To turn `[["a", 1], ["b", 2]]` into `{ a: 1, b: 2 }`, call `Object.______(pairs)`.

**Q7.** *(Find the bug)* This should print `Ravi` but prints `undefined`. Why?

```js
const p = { first: "Ravi", name: () => this.first };
console.log(p.name());
```

**Q8.** *(Short answer)* What happens when `JSON.parse` receives invalid text, and how should your code handle it?

**Q9.** *(Predict the output)* What does this print?

```js
console.log(Object.keys({ b: 1, a: 2, 1: 3 }));
```

**Q10.** *(Multiple choice (one answer))* Which method returns `[key, value]` pairs for every own enumerable string property of an object?

- A. Object.keys(obj)
- B. Object.entries(obj)
- C. Object.values(obj)
- D. Object.assign(obj)

---

## Answer key

Try every question before reading this part.

**Q1.** `undefined 1`  
`o.key` looks for a property named "key"; `o[key]` uses the variable.

**Q2.** C ({"name": "Ana"})  
JSON needs double-quoted keys and strings and no trailing commas.

**Q3.** `{"a":1}`  
Properties with `undefined` values are omitted.

**Q4.** False  
Spread copies one level; nested objects are shared.

**Q5.** A (user.address?.city), C (user?.address?.city)  
Optional chaining stops at `undefined`; `user.address.city` throws.

**Q6.** `fromEntries`  
`Object.entries` is the reverse.

**Q7.** Arrow functions do not have their own `this`; use method syntax `name() { return this.first; }`.  
In an arrow defined at the top level, `this` is not the object.

**Q8.** It throws a SyntaxError; wrap the call in try...catch and fall back or report the error.  
External input can always be malformed.

**Q9.** `[ '1', 'b', 'a' ]`  
Integer-like keys come first, then string keys in insertion order.

**Q10.** B (Object.entries(obj))  
`Object.entries(obj)` yields `[key, value]` arrays that pair naturally with `for...of` destructuring or `.map()`.
