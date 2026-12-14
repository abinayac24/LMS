## Multiple choice

**Q1.** Which keyword defines a function?

- A. `function`
- B. `define`
- C. `def`
- D. `func`

**Q2.** What does a function return if it has no `return` statement?

- A. `0`
- B. an empty string
- C. `None`
- D. an error is raised

**Q3.** What type does `*args` create inside the function?

- A. list
- B. tuple
- C. dictionary
- D. set

**Q4.** Given `def f(a, b=10): return a + b`, what is `f(5)`?

- A. `5`
- B. `10`
- C. `15`
- D. an error

**Q5.** What is the output of `print((lambda x: x + 1)(4))`?

- A. `4`
- B. `5`
- C. `x + 1`
- D. an error

**Q6.** What does every recursive function need?

- A. a global variable
- B. a `while` loop
- C. a base case
- D. `*args`

## True or false

**Q7.** A variable created inside a function can be used after the function has ended.
(True / False)

**Q8.** `def add(item, basket=[])` is a safe way to create an empty list for every call.
(True / False)

## Short answer

**Q9.** Write a function `cube(n)` that returns `n` cubed.

**Q10.** What is the difference between a parameter and an argument?

## Answer key

1. **C.** `def`.
2. **C.** `None`.
3. **B.** `*args` is a tuple.
4. **C.** `b` defaults to 10, so the result is 15.
5. **B.** The lambda adds 1 to 4.
6. **C.** A base case stops the recursion.
7. **False.** Local names disappear when the function returns.
8. **False.** The default list is created once and shared between calls; use `None` instead.
9. ```python
   def cube(n):
       return n ** 3
   ```
10. A parameter is the name in the function definition; an argument is the actual value passed
    when the function is called.
