## Learning objectives

Verify your understanding of PHP 8 strict types, named arguments, local function scope, `use (...)` captures, arrow functions, and recursion.

## Instructions

Complete each question independently before reviewing the Answer Key explanations.

## Questions

**Q1.** *(Multiple choice (one answer))* Where must `declare(strict_types=1);` appear in a PHP file?

- A. As the very first statement right after <?php
- B. Inside each function body
- C. In php.ini only
- D. Anywhere before calling a function

**Q2.** *(True or false)* An arrow function (`fn($x) => $x + $y`) captures outer `$y` automatically by value without requiring a `use ($y)` clause.

- True
- False

**Q3.** *(Short answer)* Why is using the `global $conn;` keyword inside PHP functions discouraged in modern applications?

**Q4.** *(Find the bug)* With `declare(strict_types=1);`, calling `add(int $a, int $b)` as `add('3', 4)` fails. What exception does PHP throw?

**Q5.** *(Multiple choice (one answer))* Which syntax defines a function parameter that accepts an `int`, a `float`, or `null`?

- A. ?int|float
- B. any<int,float>
- C. int|float|null
- D. mixed(int,float)

---

## Answer key

Try every question before reading this part.

**Q1.** A (As the very first statement right after <?php)  
`declare(strict_types=1);` must be the very first statement after `<?php` in the file where strict caller checking is desired.

**Q2.** True  
Arrow functions inherit outer variables automatically by value, whereas `function ($x)` closures require `use ($y)`.

**Q3.** It creates hidden dependencies on global mutable state, making functions unpredictable and hard to isolate in unit tests; pass `$conn` explicitly as a parameter instead.  
Dependency injection via explicit parameters keeps code modular and testable.

**Q4.** `TypeError`, because strict mode disables automatic string-to-int coercion at call sites.  
Strict types catch mismatched caller types immediately.

**Q5.** C (int|float|null)  
PHP 8 union types allow combining multiple types plus `null`, e.g. `int|float|null`.
