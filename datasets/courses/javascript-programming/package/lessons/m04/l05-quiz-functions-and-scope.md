## Learning objectives

- check your understanding of functions, arrow functions and scope.

## Questions

**Q1.** *(Predict the output)* What does this print?

```js
function f(x) { x * 2; }
console.log(f(3));
```

**Q2.** *(Multiple choice (one answer))* Which call uses the default value of `b` in `function f(a, b = 5)`?

- A. f(1, null)
- B. f(1, 0)
- C. f(1, undefined)
- D. f(1, "")

**Q3.** *(Predict the output)* What does this print?

```js
const make = (id) => ({ id });
console.log(make(7));
```

**Q4.** *(True or false)* Function declarations can be called before the line where they appear in the same scope.

- True
- False

**Q5.** *(Multiple choice (several answers))* Which statements about arrow functions are true?

- A. They do not have their own `this`
- B. They cannot be called with `new`
- C. They are hoisted like function declarations
- D. A concise body returns its expression

**Q6.** *(Fill in the blank)* A parameter written as `...items` is called a ______ parameter and must be the last one.

**Q7.** *(Find the bug)* Why does this print `undefined` and how do you fix it?

```js
const sq = (n) => { n * n };
console.log(sq(4));
```

**Q8.** *(Predict the output)* What does this print?

```js
function counter() {
  let count = 0;
  return () => ++count;
}
const a = counter();
const b = counter();
a();
console.log(a(), b());
```

**Q9.** *(Short answer)* What is a pure function and why is it easier to test?

**Q10.** *(Multiple choice (one answer))* What error does unbounded recursion produce?

- A. RangeError: Maximum call stack size exceeded
- B. TypeError: not a function
- C. SyntaxError
- D. It loops forever silently

---

## Answer key

Try every question before reading this part.

**Q1.** `undefined`  
A function without `return` returns `undefined`.

**Q2.** C (f(1, undefined))  
Defaults apply only when the argument is missing or `undefined`.

**Q3.** `{ id: 7 }`  
Parentheses make the object literal the returned expression.

**Q4.** True  
Function declarations are hoisted completely.

**Q5.** A (They do not have their own `this`), B (They cannot be called with `new`), D (A concise body returns its expression)  
Arrows have no own `this`, no `arguments`, cannot be used with `new`, and are expressions (not hoisted like declarations).

**Q6.** rest  
It collects the remaining arguments into an array.

**Q7.** The block body needs `return`: `(n) => { return n * n; }` or `(n) => n * n`.  
Braces after `=>` start a function body.

**Q8.** `2 1`  
Each call to `counter()` creates a separate `count`; `a` was called twice, `b` once.

**Q9.** Its result depends only on its arguments and it has no side effects, so a test only needs to call it with inputs and compare the returned value.  
No hidden state or external setup is involved.

**Q10.** A (RangeError: Maximum call stack size exceeded)  
Each call uses stack space until the limit is reached.
