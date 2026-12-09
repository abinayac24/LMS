## Multiple choice

**Q1.** Which is a valid variable name?

- A. `2nd_place`
- B. `total-marks`
- C. `total_marks`
- D. `class`

**Q2.** What is the value of `"Python"[1:4]`?

- A. `"Pyt"`
- B. `"yth"`
- C. `"ytho"`
- D. `"Pyth"`

**Q3.** What does `type(3.0)` return?

- A. `<class 'int'>`
- B. `<class 'float'>`
- C. `<class 'str'>`
- D. `<class 'decimal'>`

**Q4.** What does `input()` always return?

- A. an integer
- B. a float
- C. a string
- D. whatever the user typed, in its natural type

**Q5.** What is the output of `print(int(9.99))`?

- A. `10`
- B. `9.99`
- C. `9`
- D. an error

**Q6.** Which expression produces `"ab12"`?

- A. `"ab" + 12`
- B. `"ab" + str(12)`
- C. `"ab", 12`
- D. `"ab" - "12"`

## True or false

**Q7.** Strings in Python can be changed in place with `word[0] = "X"`. (True / False)

**Q8.** `bool("False")` is `False`. (True / False)

## Short answer

**Q9.** Write an f-string expression that prints the variable `pi_value = 3.14159` with two
decimal places.

**Q10.** After `x = 4` and `x += 3`, what is `x`? Explain in one sentence.

## Answer key

1. **C.** Names cannot start with a digit, contain hyphens, or be keywords.
2. **B.** Index 1 up to but not including 4: `"yth"`.
3. **B.** `3.0` is a float.
4. **C.** `input()` returns a string, so convert it when you need a number.
5. **C.** `int()` truncates toward zero.
6. **B.** Convert the number to text before joining.
7. **False.** Strings are immutable; build a new string instead.
8. **False.** A non-empty string is true, including `"False"`.
9. `print(f"{pi_value:.2f}")` prints `3.14`.
10. `x` is 7, because `x += 3` means `x = x + 3`.
