## Learning objectives

- Check your understanding of types, initialisation, operators, input and conversions.

## Questions

**Q1.** *(Predict the output)* What does this print?

```cpp
std::cout << 7 / 2 << ' ' << 7 % 5 << ' ' << 7.0 / 2 << '\n';
```

**Q2.** *(Multiple choice (one answer))* Which declaration is rejected by the compiler?

- A. int a = 3.9;
- B. double b{3};
- C. int c{3.9};
- D. auto d = 3.9;

**Q3.** *(True or false)* `constexpr` values must be computable at compile time.

- True
- False

**Q4.** *(Predict the output)* What are `x` and `y` after this code?

```cpp
int x = 5;
int y = x++;
```

**Q5.** *(Multiple choice (several answers))* Which manipulators remain in effect for later output (are sticky)?

- A. std::fixed
- B. std::setprecision(2)
- C. std::setw(8)
- D. std::setfill('0')

**Q6.** *(Fill in the blank)* To convert `int total` to `double` explicitly, write `______<double>(total)`.

**Q7.** *(Find the bug)* The program should print the average 2.5 but prints 2. Fix it.

```cpp
int a = 2, b = 3;
double avg = (a + b) / 2;
std::cout << avg;
```

**Q8.** *(Short answer)* Why can `std::getline` return an empty string right after `std::cin >> number;`?

**Q9.** *(Multiple choice (one answer))* What is printed by `std::cout << (0 < 5 < 3);` with `std::boolalpha`?

- A. true
- B. false
- C. It does not compile
- D. 5

**Q10.** *(True or false)* Signed integer overflow wraps around exactly like unsigned overflow.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** `3 2 3.5`  
`7 / 2` is integer division (3), `7 % 5` is 2, and `7.0 / 2` is a real division (3.5).

**Q2.** C (int c{3.9};)  
Brace initialisation refuses narrowing from `double` to `int`; the copy-initialised version silently truncates.

**Q3.** True  
That is the difference from `const`, whose value may come from a run-time calculation.

**Q4.** `x` is 6 and `y` is 5.  
Post-increment yields the old value (5) and then increments `x` to 6.

**Q5.** A (std::fixed), B (std::setprecision(2)), D (std::setfill('0'))  
`fixed`, `setprecision` and `setfill` stay until changed; `setw` applies only to the next item.

**Q6.** static_cast  
`static_cast` is the C++ way to perform a well-defined conversion and make it visible.

**Q7.** Convert before dividing: `double avg = static_cast<double>(a + b) / 2;` (or divide by `2.0`).  
`(a + b) / 2` is integer division, performed before the result is stored in the `double`.

**Q8.** The newline typed after the number is still in the input; `getline` reads up to it and returns the empty remainder. Use `std::cin >> std::ws` first.  
`>>` leaves the delimiter in the stream; `getline` consumes up to and including the next newline.

**Q9.** A (true)  
`0 < 5` is `true` (1), and `1 < 3` is true. Chained comparisons do not work as in mathematics.

**Q10.** False  
Unsigned arithmetic wraps modulo 2^N; signed overflow is undefined behaviour.
