## Multiple choice

**Q1.** What does `list(range(2, 8, 2))` produce?

- A. `[2, 4, 6, 8]`
- B. `[2, 4, 6]`
- C. `[2, 3, 4, 5, 6, 7]`
- D. `[4, 6, 8]`

**Q2.** What does `continue` do inside a loop?

- A. ends the loop
- B. skips the rest of this pass and starts the next one
- C. restarts the program
- D. does nothing

**Q3.** When does a loop's `else` block run?

- A. every time through the loop
- B. when the loop ends without `break`
- C. only when `break` is used
- D. when the loop never runs and when it breaks

**Q4.** What does this print?

```text
for i in range(3):
    print(i, end=" ")
```

- A. `1 2 3`
- B. `0 1 2`
- C. `0 1 2 3`
- D. `3`

**Q5.** Which loop is best when you do not know in advance how many repeats are needed?

- A. `for i in range(10)`
- B. `while condition`
- C. neither can do it
- D. `for` only

**Q6.** What function gives you both the position and the value of each item in a list?

- A. `zip`
- B. `range`
- C. `enumerate`
- D. `index`

## True or false

**Q7.** `range(5)` includes the number 5. (True / False)

**Q8.** `break` inside an inner loop also stops the outer loop. (True / False)

## Short answer

**Q9.** Write a loop that prints the numbers from 10 down to 1.

**Q10.** What makes a `while` loop run forever by mistake?

## Answer key

1. **B.** Start 2, stop before 8, step 2: `[2, 4, 6]`.
2. **B.** `continue` skips to the next pass.
3. **B.** The loop `else` runs when the loop finishes without a `break`.
4. **B.** `range(3)` gives 0, 1, 2.
5. **B.** A `while` loop repeats until its condition changes.
6. **C.** `enumerate`.
7. **False.** The stop value is excluded: 0 to 4.
8. **False.** `break` only leaves the innermost loop.
9. ```python
   for n in range(10, 0, -1):
       print(n)
   ```
10. The condition never becomes false, usually because the loop variable is never updated inside
    the loop.
