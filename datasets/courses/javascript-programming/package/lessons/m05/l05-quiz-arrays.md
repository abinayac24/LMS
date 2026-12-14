## Learning objectives

- check your understanding of array methods.

## Questions

**Q1.** *(Predict the output)* What does this print?

```js
console.log([10, 2, 1].sort());
```

**Q2.** *(Multiple choice (one answer))* Which method returns a new array and does NOT change the original?

- A. splice
- B. push
- C. slice
- D. sort

**Q3.** *(Predict the output)* What does this print?

```js
console.log([1, 2, 3].reduce((acc, n) => acc + n, 0));
```

**Q4.** *(Multiple choice (several answers))* Which calls return `true`?

- A. [1, 2].includes(2)
- B. [1].includes("1")
- C. [].some((x) => true)
- D. [].every((x) => false)

**Q5.** *(True or false)* `[1, 2] === [1, 2]` is true.

- True
- False

**Q6.** *(Fill in the blank)* To sort numbers ascending, call `nums.sort((a, b) => ______)`.

**Q7.** *(Find the bug)* Why does this print `[ undefined, undefined ]`?

```js
console.log([1, 2].map((n) => { n + 1 }));
```

**Q8.** *(Predict the output)* What does this print?

```js
console.log([1, 3, 5].find((n) => n > 2), ["a", "b"].filter((s) => s === "b"));
```

**Q9.** *(Short answer)* Why is `Array(3).fill([])` a poor way to create three empty rows?

**Q10.** *(Multiple choice (one answer))* Which ES2023 method returns a sorted copy of an array without mutating the original array?

- A. sort()
- B. orderBy()
- C. toSorted()
- D. slice().push()

---

## Answer key

Try every question before reading this part.

**Q1.** `[ 1, 10, 2 ]`  
Without a comparator, elements are compared as strings.

**Q2.** C (slice)  
`slice` copies; `splice`, `push` and `sort` mutate.

**Q3.** `6`  
reduce adds 1 + 2 + 3 starting at 0.

**Q4.** A ([1, 2].includes(2)), D ([].every((x) => false))  
`includes` finds 2; `[1].includes("1")` is false (strict); `some` on empty is false; `every` on empty is true.

**Q5.** False  
Arrays are compared by identity, and these are two different arrays.

**Q6.** `a - b`  
A negative result puts `a` first.

**Q7.** The callback has a block body without `return`. Use `(n) => n + 1`.  
Braces make a function body.

**Q8.** `3 [ 'b' ]`  
`find` returns the element 3; `filter` keeps strings of length 1 equal to "b".

**Q9.** `fill` puts the same array object in every slot, so pushing into one row changes all rows. Use `Array.from({ length: 3 }, () => [])`.  
Each row must be a separate object.

**Q10.** C (toSorted())  
`toSorted()` returns a new sorted array, whereas `sort()` mutates the array in place.
