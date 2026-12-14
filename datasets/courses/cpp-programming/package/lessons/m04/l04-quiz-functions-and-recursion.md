## Learning objectives

- Check your understanding of functions, scope and recursion.

## Questions

**Q1.** *(Multiple choice (one answer))* What happens to the caller's variable when a function changes its by-value parameter?

- A. Nothing, it stays the same
- B. It changes too
- C. Compile error
- D. It becomes zero

**Q2.** *(True or false)* Two overloads may differ only in their return type.

- True
- False

**Q3.** *(Predict the output)* What does this print?

```cpp
int next() { static int n = 0; return ++n; }
int main() { std::cout << next() << next() << next(); }
```

**Q4.** *(Multiple choice (one answer))* What is the essential part missing in a recursion that overflows the stack?

- A. A loop
- B. A pointer
- C. A base case
- D. A global variable

**Q5.** *(Fill in the blank)* Complete the default argument: `void log(std::string msg, int level ___ 1);`

**Q6.** *(Multiple choice (several answers))* Which statements about `constexpr` functions are true?

- A. They can be evaluated at compile time
- B. They must be recursive
- C. They can also run at run time
- D. They cannot take parameters

**Q7.** *(Find the bug)* Why is this function dangerous?

```cpp
int& make() {
    int x = 42;
    return x;
}
```

**Q8.** *(Short answer)* Why is naive recursive Fibonacci slow and how do you fix it?

**Q9.** *(Multiple choice (one answer))* `int f(int a, int b = 2, int c);` is...

- A. valid
- B. invalid
- C. valid only in C
- D. valid with inline

---

## Answer key

Try every question before reading this part.

**Q1.** A (Nothing, it stays the same)  
The parameter is a copy; the original is unchanged.

**Q2.** False  
Overload resolution looks at the arguments, not at what the result is assigned to.

**Q3.** 123  
The static local keeps its value between calls: 1, 2, 3.

**Q4.** C (A base case)  
Without a reachable base case the calls never stop.

**Q5.** =  
A default value is written `int level = 1`.

**Q6.** A (They can be evaluated at compile time), C (They can also run at run time)  
They can be evaluated at compile time with constant arguments and may still be called at run time with ordinary values.

**Q7.** It returns a reference to a local variable that is destroyed when the function returns.  
Using such a reference is undefined behaviour. Return by value instead.

**Q8.** It recomputes the same sub-results exponentially often; store results (memoisation) or iterate.  
fib(n) calls fib(n-1) and fib(n-2), which overlap heavily.

**Q9.** B (invalid)  
Default arguments must be the rightmost parameters, so a non-default parameter cannot follow one with a default.
