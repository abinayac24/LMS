## Multiple choice

**Q1.** Which of these is immutable?

- A. list
- B. dictionary
- C. tuple
- D. set

**Q2.** What does `[1, 2, 3, 4, 5][1:4]` return?

- A. `[1, 2, 3, 4]`
- B. `[2, 3, 4]`
- C. `[2, 3, 4, 5]`
- D. `[1, 2, 3]`

**Q3.** How do you create an empty set?

- A. `{}`
- B. `[]`
- C. `set()`
- D. `()`

**Q4.** What does `d.get("x", 0)` return if `"x"` is not a key of `d`?

- A. `None`
- B. `0`
- C. an error
- D. `"x"`

**Q5.** What is the length of `set([1, 1, 2, 2, 3])`?

- A. `5`
- B. `2`
- C. `3`
- D. `1`

**Q6.** Which method adds an item to the end of a list?

- A. `add`
- B. `append`
- C. `push`
- D. `insert_end`

## True or false

**Q7.** After `b = a` (where `a` is a list), changing `b` also changes `a`. (True / False)

**Q8.** A list can be used as a dictionary key. (True / False)

## Short answer

**Q9.** Write a list comprehension for the squares of the numbers 1 to 5.

**Q10.** Give one reason to choose a tuple instead of a list.

## Answer key

1. **C.** Tuples cannot be changed after creation.
2. **B.** Items at index 1, 2 and 3.
3. **C.** `{}` creates an empty dictionary, so use `set()`.
4. **B.** `get` returns the default value.
5. **C.** The set keeps only 1, 2 and 3.
6. **B.** `append`.
7. **True.** Both names refer to the same list; use `.copy()` for a separate list.
8. **False.** Keys must be immutable; lists are mutable. A tuple works.
9. `[n * n for n in range(1, 6)]`
10. A tuple signals fixed data, can be used as a dictionary key or set member, and is the
    natural way to return several values from a function.
