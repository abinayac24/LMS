## Questions

1. What are the three things every variable has?
2. Which type would you use for a student's age, and which for a price with paise?
3. What is the difference between `'A'` and `"A"`?
4. What happens when a signed `int` goes past `INT_MAX`?
5. Which format specifier prints a `size_t` value?
6. Why is it risky to leave a local variable uninitialised?

## Answers

1. A type, a name and a value (stored at an address in memory).
2. `int` for the age and `double` for the price.
3. `'A'` is one character; `"A"` is a string of two bytes, the letter and a terminating zero.
4. It is undefined behaviour. Use a wider type or check before the calculation.
5. `%zu`.
6. It holds an unpredictable leftover value, and reading it is undefined behaviour.
