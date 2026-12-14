## Learning objectives

- check your understanding of declarations, types, conversions and operators.

## Questions

**Q1.** *(Multiple choice (one answer))* Which declaration should be your default choice for a value that is never reassigned?

- A. var
- B. let
- C. const
- D. static

**Q2.** *(Predict the output)* What does this print?

```js
console.log(typeof null);
```

**Q3.** *(Predict the output)* What does this print?

```js
const a = 2;
const b = "2";
console.log(`2 + 2 = ${a + b}`);
```

**Q4.** *(Multiple choice (several answers))* Which values are falsy?

- A. 0
- B. "0"
- C. ""
- D. []
- E. NaN

**Q5.** *(True or false)* `NaN === NaN` evaluates to true.

- True
- False

**Q6.** *(Fill in the blank)* To give `port` a default only when it is null or undefined, write `const p = port ______ 8080;`

**Q7.** *(Find the bug)* This program should print `Total: 15` but prints `Total: 105`. Why?

```js
const input = "10";
console.log("Total: " + (input + 5));
```

**Q8.** *(Multiple choice (one answer))* What happens when you run `const x = 1; x = 2;`?

- A. x becomes 2
- B. TypeError: Assignment to constant variable.
- C. x stays 1 silently
- D. SyntaxError at load time

**Q9.** *(Short answer)* Explain in one sentence why `0.1 + 0.2 === 0.3` is false.

**Q10.** *(Predict the output)* What does this print?

```js
console.log(0 == "", 0 === "");
```

---

## Answer key

Try every question before reading this part.

**Q1.** C (const)  
`const` documents that the binding never changes; switch to `let` only when you reassign.

**Q2.** `object`  
A historical quirk: `typeof null` is `"object"`.

**Q3.** `2 + 2 = 22`  
The template part is a string; `"2 + 2 = " + 2` would also concatenate. Inside `${}` the expression is `a + b` where `b` is the string "2", so `2 + "2"` is `"22"`.

**Q4.** A (0), C (""), E (NaN)  
The falsy values are false, 0, -0, 0n, "", null, undefined and NaN. `"0"` and `[]` are truthy.

**Q5.** False  
NaN is not equal to anything; use `Number.isNaN`.

**Q6.** `??`  
Nullish coalescing keeps valid falsy values such as 0.

**Q7.** `input` is a string, so `+` concatenates. Use `Number(input) + 5`.  
Values from input are strings; convert before arithmetic.

**Q8.** B (TypeError: Assignment to constant variable.)  
Reassigning a const binding throws at runtime.

**Q9.** Numbers are binary floating point, so 0.1 and 0.2 are stored as approximations and their sum is 0.30000000000000004.  
Compare with a tolerance or work in integers (e.g. cents).

**Q10.** `true false`  
`==` converts "" to 0; `===` sees different types.
