## Learning objectives

- Check your understanding of conditions, switch, loops and loop patterns.

## Questions

**Q1.** *(Multiple choice (one answer))* Which loop always executes its body at least once?

- A. while
- B. for
- C. do ... while
- D. range-based for

**Q2.** *(True or false)* In `a && b`, `b` is evaluated even when `a` is false.

- True
- False

**Q3.** *(Predict the output)* What does this print?

```cpp
for (int i = 0; i < 3; ++i) std::cout << i << ' ';
```

**Q4.** *(Predict the output)* What does this print?

```cpp
switch (1) {
  case 1: std::cout << "A ";
  case 2: std::cout << "B "; break;
  case 3: std::cout << "C ";
}
```

**Q5.** *(Multiple choice (several answers))* Which of these are valid ways to leave a loop early?

- A. break
- B. continue
- C. return inside the loop
- D. default

**Q6.** *(Fill in the blank)* Complete the range-based loop so that elements can be modified: `for (___ x : data) x *= 2;`

**Q7.** *(Find the bug)* The loop is meant to print 1 to 5 but never ends. Why?

```cpp
int i = 1;
while (i <= 5) {
    std::cout << i << ' ';
}
```

**Q8.** *(Multiple choice (one answer))* Why is `for (size_t i = n - 1; i >= 0; --i)` a bug?

- A. size_t is too small
- B. An unsigned value is always >= 0
- C. i is not initialised
- D. --i is not allowed

**Q9.** *(Short answer)* Why is testing divisors only up to sqrt(n) enough to decide primality?

---

## Answer key

Try every question before reading this part.

**Q1.** C (do ... while)  
`do ... while` tests the condition after the body.

**Q2.** False  
`&&` short-circuits: if `a` is false the result is already false and `b` is skipped.

**Q3.** 0 1 2   
The condition `i < 3` fails when i reaches 3, so the body runs for 0, 1 and 2.

**Q4.** A B   
Case 1 prints A and falls through into case 2, which prints B and breaks. Case 3 is not run.

**Q5.** A (break), C (return inside the loop)  
`break` leaves the innermost loop and `return` leaves the whole function. `continue` only skips to the next pass; `exit` is not a loop construct (and `std::exit` ends the program).

**Q6.** auto&  
A reference (`auto&`) binds to the element itself; plain `auto` would modify a copy.

**Q7.** `i` is never incremented, so `i <= 5` stays true forever.  
The condition variable must change inside the body (add `++i`).

**Q8.** B (An unsigned value is always >= 0)  
`size_t` is unsigned, so `i >= 0` is always true and the loop never terminates (it wraps around).

**Q9.** Any composite number has a divisor no larger than its square root, because its two co-factors cannot both exceed the square root.  
If n = a x b and both a and b were greater than sqrt(n), their product would exceed n.
