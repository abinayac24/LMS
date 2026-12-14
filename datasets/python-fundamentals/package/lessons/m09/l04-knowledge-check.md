## Multiple choice

**Q1.** Which exception does `int("abc")` raise?

- A. `TypeError`
- B. `ValueError`
- C. `NameError`
- D. `KeyError`

**Q2.** Which block runs only when no exception occurred in the `try` block?

- A. `except`
- B. `else`
- C. `finally`
- D. `catch`

**Q3.** Which block always runs, whether or not an exception happened?

- A. `except`
- B. `else`
- C. `finally`
- D. `always`

**Q4.** Which statement raises an exception yourself?

- A. `throw ValueError("x")`
- B. `raise ValueError("x")`
- C. `error ValueError("x")`
- D. `except ValueError("x")`

**Q5.** What is the correct way to define a custom exception?

- A. `class MyError(Exception): pass`
- B. `def MyError(Exception): pass`
- C. `exception MyError: pass`
- D. `class MyError: raise`

**Q6.** What does `d["missing"]` raise when `d` is a dictionary without that key?

- A. `IndexError`
- B. `ValueError`
- C. `KeyError`
- D. `NameError`

## True or false

**Q7.** A bare `except:` is a good habit because it catches every possible problem. (True / False)

**Q8.** Code in a `finally` block runs even if the `try` block contains a `return`.
(True / False)

## Short answer

**Q9.** Write a `try`/`except` that prints `Not a number` when `int(text)` fails.

**Q10.** Why should a `try` block be as small as possible?

## Answer key

1. **B.** The type is right (a string) but the value is not a number.
2. **B.** `else`.
3. **C.** `finally`.
4. **B.** `raise`.
5. **A.** Inherit from `Exception`.
6. **C.** `KeyError`.
7. **False.** It hides bugs and even catches Ctrl+C; catch specific exceptions.
8. **True.** `finally` runs before the function actually returns.
9. ```python
   try:
       number = int(text)
   except ValueError:
       print("Not a number")
   ```
10. So that only the statement you expect to fail is protected; a larger block could hide
    unrelated errors behind the same handler.
