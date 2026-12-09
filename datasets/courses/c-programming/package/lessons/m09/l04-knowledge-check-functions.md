## Questions

1. What is a function prototype for?
2. What does "pass by value" mean?
3. What is the difference between a local variable and a `static` local variable?
4. What two things does a recursive function need?
5. What can happen if a recursive function has no base case?
6. Why write `int main(void)` rather than `int main()`?

## Answers

1. It declares the function's name, return type and parameters so it can be called before its definition.
2. The argument's value is copied into the parameter, so the function cannot change the caller's variable.
3. A local is created on each call and destroyed on return; a `static` local keeps its value for the whole run.
4. A base case that stops the recursion and a step that moves towards it.
5. It calls itself until the stack is exhausted and the program crashes (stack overflow).
6. `(void)` states that there are no parameters, so the compiler checks calls; `()` leaves the parameters unspecified.
