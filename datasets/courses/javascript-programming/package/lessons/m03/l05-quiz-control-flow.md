## Learning objectives

- check your understanding of conditionals and loops.

## Questions

**Q1.** *(Predict the output)* What does this print?

```js
const score = 75;
if (score >= 80) console.log("A");
else if (score >= 70) console.log("B");
else console.log("C");
```

**Q2.** *(Multiple choice (one answer))* Which comparison does `switch` use to match cases?

- A. ==
- B. ===
- C. Object.is only for numbers
- D. <=

**Q3.** *(Predict the output)* What does this print?

```js
const out = [];
switch (2) {
  case 1: out.push("one");
  case 2: out.push("two");
  case 3: out.push("three");
}
console.log(out.join(" "));
```

**Q4.** *(True or false)* A `do...while` loop always executes its body at least once.

- True
- False

**Q5.** *(Multiple choice (several answers))* Which loops visit the VALUES of an array?

- A. for...of
- B. for...in
- C. for (let i = 0; i < arr.length; i++) with arr[i]
- D. none of them

**Q6.** *(Find the bug)* This loop should print 0, 1, 2 but never stops. Fix it.

```js
let i = 0;
while (i < 3) {
  console.log(i);
}
```

**Q7.** *(Fill in the blank)* To skip the rest of the current iteration and continue with the next one, use ______.

**Q8.** *(Predict the output)* How many lines does this print?

```js
for (let a = 0; a < 3; a++) {
  for (let b = 0; b < 2; b++) {
    console.log(a, b);
  }
}
```

**Q9.** *(Short answer)* Why does `if (1 <= x <= 10)` not test a range in JavaScript?

---

## Answer key

Try every question before reading this part.

**Q1.** `B`  
75 fails the first test and passes `score >= 70`.

**Q2.** B (===)  
switch uses strict equality.

**Q3.** `two three`  
Without `break`, execution falls through to the next case.

**Q4.** True  
The condition is tested after the body.

**Q5.** A (for...of), C (for (let i = 0; i < arr.length; i++) with arr[i])  
`for...of` gives values; an index-based `for` reaches values through `arr[i]`. `for...in` gives keys as strings.

**Q6.** Add `i++` inside the loop (or use a `for` loop).  
The loop variable never changes, so `i < 3` stays true.

**Q7.** `continue`  
`break` would leave the loop entirely.

**Q8.** 6  
The inner body runs 3 * 2 = 6 times.

**Q9.** It evaluates `(1 <= x)` to true/false first and then compares that boolean (1 or 0) with 10, which is always true. Write `x >= 1 && x <= 10`.  
Comparison operators are evaluated left to right, two operands at a time.
